# -*- coding: utf-8 -*-
"""Ingestion pipeline: probe -> asr -> ocr -> index, with stage checkpoints.

Each stage writes its artifact plus a small meta file into the per-revision
directory. A retry with the same rev/config reuses verified checkpoints; a
changed config starts a fresh revision. The revision is only published (active
revision switched + rows replaced + job marked ready) in one DB transaction
after the manifest and vector/ID counts validate.
"""
from __future__ import annotations

import json
import shutil
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..config import Settings
from ..db import Database, now_iso
from ..errors import AppError
from .align import assign_window_units, build_units, build_windows, split_long_asr_segments
from .asr import transcribe_audio
from .embed import build_embeddings
from .media import decode_audio_16k, probe_media
from .ocr import extract_pages
from .search import BundleCache


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(path)


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows


def _elapsed_ms(created_at: str) -> int:
    try:
        dt = datetime.fromisoformat(created_at)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0, int((datetime.now(timezone.utc) - dt).total_seconds() * 1000))
    except (ValueError, TypeError):
        return 0


class Pipeline:
    def __init__(self, settings: Settings, db: Database, models: Any, bundles: BundleCache):
        self.settings = settings
        self.db = db
        self.models = models
        self.bundles = bundles
        self.log_path = settings.logs_path / "pipeline.log"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    def _log(self, msg: str) -> None:
        line = f"[{now_iso()}] {msg}"
        try:
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass
        print(line, flush=True)

    def _fail(self, job: dict, stage: str | None, code: str, message: str, retryable: bool, rev_dir: Path, tb: str | None = None) -> None:
        elapsed = _elapsed_ms(job["created_at"])
        try:
            if rev_dir.exists():
                (rev_dir / "error.json").write_text(
                    json.dumps(
                        {"at": now_iso(), "job_id": job["id"], "stage": stage, "code": code, "message": message, "traceback": tb},
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )
        except OSError:
            pass
        self.db.update_job(
            job["id"],
            state="failed",
            stage=stage if stage in ("probe", "asr", "ocr", "index") else job.get("stage"),
            elapsed_ms=elapsed,
            error_code=code,
            error_message=message[:1000],
            retryable=retryable,
        )
        self._log(f"job {job['id']} FAILED stage={stage} code={code}: {message}")

    # ------------------------------------------------------------------
    def run_job(self, job_id: str) -> str:
        job = self.db.get_job(job_id)
        if not job:
            return "missing"
        if job["state"] != "queued":
            return job["state"]
        video = self.db.get_video(job["video_id"])
        if not video:
            self.db.update_job(job_id, state="failed", error_code="VIDEO_NOT_FOUND", error_message="视频记录不存在", retryable=False)
            return "failed"
        settings = self.settings
        rev = job["rev"]
        video_id = job["video_id"]
        rev_dir = settings.videos_path / video_id / rev
        rev_dir.mkdir(parents=True, exist_ok=True)
        source_path = settings.data_path / video["source_rel"]
        config_hash = settings.config_hash
        sha = video["sha256"]
        stage: str | None = "probe"
        current = job

        def set_stage(name: str) -> None:
            nonlocal stage
            stage = name
            self.db.update_job(job_id, state="processing", stage=name, elapsed_ms=_elapsed_ms(job["created_at"]))
            self._log(f"job {job_id} video={video_id} rev={rev} stage={name}")

        try:
            self.db.update_job(job_id, state="processing", stage="probe", elapsed_ms=_elapsed_ms(job["created_at"]), error_code=None, error_message=None)
            current = self.db.get_job(job_id) or job
            t_start = time.perf_counter()
            timings: dict[str, int] = {}

            # ---------------- probe ----------------
            set_stage("probe")
            t0 = time.perf_counter()
            info = probe_media(source_path)
            duration_ms = int(info["duration_ms"])
            if duration_ms > int(settings.max_duration_ms):
                raise AppError("TOO_LONG", f"视频时长 {duration_ms} ms 超过上限 {settings.max_duration_ms} ms", 413)
            _write_json(rev_dir / "probe.json", {**info, "sha256": sha, "name": video["name"]})
            timings["probe"] = int(round((time.perf_counter() - t0) * 1000))

            # ---------------- asr ----------------
            set_stage("asr")
            t0 = time.perf_counter()
            asr_meta = _read_json(rev_dir / "asr.meta.json")
            asr_ok = (
                isinstance(asr_meta, dict)
                and asr_meta.get("done") is True
                and asr_meta.get("config_hash") == config_hash
                and asr_meta.get("sha256") == sha
                and (rev_dir / "asr.jsonl").exists()
            )
            if asr_ok:
                segments = _read_jsonl(rev_dir / "asr.jsonl")
                asr_warnings = list(asr_meta.get("warnings") or [])
                asr_info = asr_meta.get("info") or {}
                timings["asr"] = int(asr_meta.get("elapsed_ms") or 0)
                self._log(f"job {job_id} asr checkpoint reused ({len(segments)} segments)")
            else:
                audio, offset_ms = decode_audio_16k(source_path)
                asr_warnings = []
                if audio is None or len(audio) == 0:
                    segments = []
                    asr_info = {"empty": True, "reason": "no_audio", "offset_ms": offset_ms}
                    asr_warnings.append("no_audio")
                else:
                    segments, asr_info = transcribe_audio(self.models, audio, duration_ms, settings.asr, offset_ms=offset_ms)
                    asr_info["offset_ms"] = offset_ms
                    if not segments:
                        asr_warnings.append("asr_empty")
                _write_jsonl(rev_dir / "asr.jsonl", segments)
                elapsed_asr = int(round((time.perf_counter() - t0) * 1000))
                _write_json(
                    rev_dir / "asr.meta.json",
                    {"done": True, "config_hash": config_hash, "sha256": sha, "warnings": asr_warnings, "info": asr_info, "elapsed_ms": elapsed_asr},
                )
                timings["asr"] = elapsed_asr
                self._log(f"job {job_id} asr done: {len(segments)} segments in {elapsed_asr} ms")

            # ---------------- ocr ----------------
            set_stage("ocr")
            t0 = time.perf_counter()
            ocr_meta = _read_json(rev_dir / "ocr.meta.json")
            ocr_pages = _read_jsonl(rev_dir / "ocr.jsonl") if (rev_dir / "ocr.jsonl").exists() else []
            ocr_ok = (
                isinstance(ocr_meta, dict)
                and ocr_meta.get("done") is True
                and ocr_meta.get("config_hash") == config_hash
                and ocr_meta.get("sha256") == sha
                and (rev_dir / "ocr.jsonl").exists()
                and all((rev_dir / p.get("image_rel", "")).exists() for p in ocr_pages if p.get("image_rel"))
            )
            if ocr_ok:
                frames = ocr_pages
                ocr_warnings = list(ocr_meta.get("warnings") or [])
                ocr_info = ocr_meta.get("meta") or {}
                timings["ocr"] = int(ocr_meta.get("elapsed_ms") or 0)
                self._log(f"job {job_id} ocr checkpoint reused ({len(frames)} pages)")
            else:
                # Fresh OCR run: clear stale frames so old images cannot leak into the new rev.
                frames_dir = rev_dir / "frames"
                if frames_dir.exists():
                    shutil.rmtree(frames_dir, ignore_errors=True)
                if (rev_dir / "ocr.jsonl").exists():
                    (rev_dir / "ocr.jsonl").unlink()
                engine = self.models.get_ocr()
                frames, ocr_info = extract_pages(source_path, rev_dir, duration_ms, settings.ocr, engine)
                ocr_warnings = []
                if not frames:
                    ocr_warnings.append("no_frames")
                elif not any((p.get("text") or "").strip() for p in frames):
                    ocr_warnings.append("no_screen_text")
                _write_jsonl(rev_dir / "ocr.jsonl", frames)
                elapsed_ocr = int(round((time.perf_counter() - t0) * 1000))
                _write_json(
                    rev_dir / "ocr.meta.json",
                    {"done": True, "config_hash": config_hash, "sha256": sha, "warnings": ocr_warnings, "meta": ocr_info, "elapsed_ms": elapsed_ocr},
                )
                timings["ocr"] = elapsed_ocr
                self._log(f"job {job_id} ocr done: {len(frames)} pages, {ocr_info.get('with_text', 0)} with text in {elapsed_ocr} ms")

            # ---------------- index ----------------
            set_stage("index")
            t0 = time.perf_counter()
            warnings: list[str] = []
            for w in asr_warnings + ocr_warnings:
                if w not in warnings:
                    warnings.append(w)
            max_seg_ms = max(4000, min(10000, int(settings.rank.window_ms) - 2000))
            split_segments = split_long_asr_segments(segments, max_seg_ms=max_seg_ms)
            units = build_units(split_segments, frames)
            asr_units = [u for u in units if u["kind"] == "asr"]
            ocr_units = [u for u in units if u["kind"] == "ocr"]
            channels = [c for c, has in (("asr", bool(asr_units)), ("ocr", bool(ocr_units))) if has]
            if not channels:
                raise AppError("NO_TEXT_CHANNELS", "语音转写与画面识别都没有得到可用文字，无法建立索引；请更换素材或检查模型", 422, retryable=False)

            windows = build_windows(duration_ms, settings.rank.window_ms, settings.rank.step_ms)
            windows = assign_window_units(windows, units)
            vectors, row_ids = build_embeddings(self.models, units, settings.embedding)
            if vectors.shape[0] != len(row_ids) or vectors.shape[0] == 0:
                raise AppError("INDEX_FAILED", f"向量索引无效：vectors={getattr(vectors, 'shape', None)} row_ids={len(row_ids)}", 500, retryable=True)
            if vectors.shape[0] != len(units) and sum(1 for u in units if u["row_no"] >= 0) == 0:
                raise AppError("INDEX_FAILED", "没有单元被编码成向量", 500, retryable=True)

            import numpy as np

            np.save(rev_dir / "vectors.npy", vectors.astype(np.float32))
            _write_json(rev_dir / "row_ids.json", row_ids)
            _write_jsonl(rev_dir / "units.jsonl", units)
            _write_jsonl(rev_dir / "windows.jsonl", windows)
            elapsed_index = int(round((time.perf_counter() - t0) * 1000))
            timings["index"] = elapsed_index
            timings["total"] = int(round((time.perf_counter() - t_start) * 1000))
            manifest = {
                "schema": 1,
                "video_id": video_id,
                "rev": rev,
                "name": video["name"],
                "sha256": sha,
                "created_at": now_iso(),
                "duration_ms": duration_ms,
                "channels": channels,
                "config_hash": config_hash,
                "pipeline_config": settings.pipeline_config(),
                "models": settings.model_revisions(),
                "counts": {
                    "asr_segments_raw": len(segments),
                    "asr_units": len(asr_units),
                    "ocr_units": len(ocr_units),
                    "frames": len(frames),
                    "windows": len(windows),
                    "rows": int(vectors.shape[0]),
                    "vector_dim": int(vectors.shape[1]) if vectors.ndim == 2 else 0,
                },
                "timings_ms": timings,
                "warnings": warnings,
                "media": info,
                "asr": asr_info,
                "ocr": ocr_info,
            }
            _write_json(rev_dir / "manifest.json", manifest)
            # Validate artifacts before publishing.
            for name in ("manifest.json", "vectors.npy", "row_ids.json", "asr.jsonl", "ocr.jsonl"):
                if not (rev_dir / name).exists():
                    raise AppError("INDEX_FAILED", f"发布前校验失败：缺少 {name}", 500, retryable=True)
            elapsed_all = _elapsed_ms(job["created_at"])
            self.db.publish_revision(
                video_id=video_id,
                rev=rev,
                config_hash=config_hash,
                manifest_rel=f"videos/{video_id}/{rev}/manifest.json",
                channels=channels,
                units=units,
                frames=frames,
                windows=windows,
                job_id=job_id,
                elapsed_ms=elapsed_all,
                warnings=warnings,
            )
            self.bundles.invalidate(video_id, rev)
            self._log(f"job {job_id} READY rev={rev} channels={channels} rows={vectors.shape[0]} windows={len(windows)} total={elapsed_all} ms")
            return "ready"
        except AppError as exc:
            self._fail(current, stage, exc.code, exc.message, exc.retryable, rev_dir, tb=traceback.format_exc())
            return "failed"
        except Exception as exc:  # noqa: BLE001
            tb = traceback.format_exc()
            self._fail(current, stage, "INTERNAL_ERROR", f"内部错误：{type(exc).__name__}: {exc}", True, rev_dir, tb=tb)
            return "failed"
