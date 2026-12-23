# -*- coding: utf-8 -*-
"""In-memory index bundle, bundle cache and the shared search service.

Used by BOTH the HTTP endpoint and the offline evaluation / experiment scripts,
so the experiment always measures the real online retrieval path.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np

from ..config import MODES, Settings
from ..db import Database
from ..errors import AppError
from . import rank as rank_rules
from .text import jaccard_score, preview, query_gram_set


def load_calibration(reports_dir: str | Path) -> dict | None:
    p = Path(reports_dir) / "calibration.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def thresholds_for(config_hash: str, reports_dir: str | Path) -> dict[str, float | None] | None:
    """Thresholds apply only when calibration was produced for the same pipeline config."""
    cal = load_calibration(reports_dir)
    if not cal or cal.get("config_hash") != config_hash:
        return None
    raw = cal.get("thresholds") or {}
    out: dict[str, float | None] = {}
    for m in MODES:
        v = raw.get(m)
        out[m] = float(v) if v is not None else None
    return out


class IndexBundle:
    """Everything needed to answer queries for one (video_id, rev)."""

    def __init__(
        self,
        *,
        video_id: str,
        rev: str,
        config_hash: str,
        duration_ms: int,
        channels: list[str],
        units: list[dict],
        frames: list[dict],
        windows: list[dict],
        vectors: np.ndarray,
        row_ids: list[dict],
        manifest: dict,
    ):
        self.video_id = video_id
        self.rev = rev
        self.config_hash = config_hash
        self.duration_ms = int(duration_ms)
        self.channels = list(channels)
        self.units = units
        self.units_by_id = {u["unit_id"]: u for u in units}
        self.frames = frames
        self.frames_by_id = {f["frame_id"]: f for f in frames}
        self.windows = windows
        self.vectors = vectors
        self.row_ids = row_ids
        self.manifest = manifest
        self.unit_rows: dict[str, list[int]] = {}
        for r in row_ids:
            self.unit_rows.setdefault(str(r["unit_id"]), []).append(int(r["row"]))
        # window -> ids per kind
        self.window_kind_ids: list[tuple[dict, list[str], list[str]]] = []
        for w in windows:
            a_ids = [uid for uid in w["unit_ids"] if self.units_by_id.get(uid, {}).get("kind") == "asr"]
            o_ids = [uid for uid in w["unit_ids"] if self.units_by_id.get(uid, {}).get("kind") == "ocr"]
            self.window_kind_ids.append((w, a_ids, o_ids))


class BundleCache:
    def __init__(self, settings: Settings, db: Database):
        self.settings = settings
        self.db = db
        self._lock = threading.RLock()
        self._cache: dict[tuple[str, str], tuple[tuple[int, int], IndexBundle]] = {}

    def rev_dir(self, video_id: str, rev: str) -> Path:
        return self.settings.videos_path / video_id / rev

    def get(self, video_id: str, rev: str) -> IndexBundle:
        rev_row = self.db.get_revision(video_id, rev)
        if not rev_row:
            raise AppError("REV_NOT_FOUND", f"版本 {rev} 不存在", 404)
        manifest_path = self.rev_dir(video_id, rev) / "manifest.json"
        if not manifest_path.exists():
            raise AppError("NOT_READY", "该版本的索引文件不完整，请重新解析", 409, retryable=True)
        st = manifest_path.stat()
        key = (video_id, rev)
        with self._lock:
            ent = self._cache.get(key)
            if ent and ent[0] == (st.st_mtime_ns, st.st_size):
                return ent[1]
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        rev_dir = self.rev_dir(video_id, rev)
        try:
            vectors = np.load(rev_dir / "vectors.npy")
            row_ids = json.loads((rev_dir / "row_ids.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise AppError("NOT_READY", f"索引文件无法读取：{exc}", 409, retryable=True) from exc
        units = self.db.get_units(video_id, rev)
        frames = self.db.get_frames(video_id, rev)
        windows = self.db.get_windows(video_id, rev)
        if vectors.ndim != 2 or vectors.shape[0] != len(row_ids):
            raise AppError("NOT_READY", "向量行数与 ID 数不一致，索引拒绝加载", 409, retryable=True)
        bundle = IndexBundle(
            video_id=video_id,
            rev=rev,
            config_hash=str(manifest.get("config_hash") or rev_row.get("config_hash") or ""),
            duration_ms=int(manifest.get("duration_ms") or 0),
            channels=list(manifest.get("channels") or rev_row.get("channels") or []),
            units=units,
            frames=frames,
            windows=windows,
            vectors=vectors.astype(np.float32, copy=False),
            row_ids=row_ids,
            manifest=manifest,
        )
        with self._lock:
            self._cache[key] = ((st.st_mtime_ns, st.st_size), bundle)
        return bundle

    def invalidate(self, video_id: str, rev: str | None = None) -> None:
        with self._lock:
            if rev is None:
                for k in [k for k in self._cache if k[0] == video_id]:
                    self._cache.pop(k, None)
            else:
                self._cache.pop((video_id, rev), None)


def _best_unit(units: list[dict], scores: dict[str, float]) -> dict | None:
    best = None
    best_key = None
    for u in units:
        uid = u["unit_id"]
        if uid not in scores:
            continue
        key = (-float(scores[uid]), int(u["start_ms"]), 0 if u["kind"] == "asr" else 1, uid)
        if best_key is None or key < best_key:
            best_key = key
            best = u
    return best


class SearchService:
    def __init__(self, settings: Settings, db: Database, models: Any, bundles: BundleCache):
        self.settings = settings
        self.db = db
        self.models = models
        self.bundles = bundles

    # ------------------------------------------------------------------
    def resolve_target(self, video_id: str, rev: str | None) -> tuple[dict, str, IndexBundle]:
        video = self.db.get_video(video_id)
        if not video:
            raise AppError("VIDEO_NOT_FOUND", "视频不存在", 404)
        target = rev or video.get("active_rev")
        if not target:
            raise AppError("NOT_READY", "视频尚未解析完成，请等待就绪后再检索", 409, retryable=True)
        bundle = self.bundles.get(video_id, target)
        return video, target, bundle

    # ------------------------------------------------------------------
    def _channel_scores(self, bundle: IndexBundle, query: str, mode: str) -> tuple[dict[str, float] | None, dict[str, float] | None]:
        """Per-unit scores for ASR and OCR channels (may be None if channel has no units)."""
        asr_units = [u for u in bundle.units if u["kind"] == "asr"]
        ocr_units = [u for u in bundle.units if u["kind"] == "ocr"]
        if mode == "keyword":
            q_grams, single = query_gram_set(query)
            scores: dict[str, float] = {}
            for u in bundle.units:
                scores[u["unit_id"]] = float(jaccard_score(query, u.get("norm_text") or u.get("text"), q_grams=q_grams, single=single))
            asr_scores = {uid: s for uid, s in scores.items() if bundle.units_by_id[uid]["kind"] == "asr"} or None
            ocr_scores = {uid: s for uid, s in scores.items() if bundle.units_by_id[uid]["kind"] == "ocr"} or None
            return asr_scores, ocr_scores

        # dense retrieval (BGE cosine after L2 normalization)
        qvec = self.models.embed_texts([query], is_query=True)[0]
        sims = bundle.vectors @ qvec
        asr_scores = None
        ocr_scores = None
        if asr_units:
            asr_scores = {}
            for u in asr_units:
                rows = bundle.unit_rows.get(u["unit_id"], [])
                if rows:
                    asr_scores[u["unit_id"]] = float(np.max(sims[rows]))
        if ocr_units:
            ocr_scores = {}
            for u in ocr_units:
                rows = bundle.unit_rows.get(u["unit_id"], [])
                if rows:
                    ocr_scores[u["unit_id"]] = float(np.max(sims[rows]))
        return asr_scores, ocr_scores

    def search(
        self,
        video_id: str,
        query: str,
        mode: str = "fusion",
        top_k: int | None = None,
        rev: str | None = None,
        apply_thresholds: bool = True,
    ) -> dict:
        t0 = time.perf_counter()
        if mode not in MODES:
            raise AppError("VALIDATION_ERROR", f"未知检索模式: {mode}", 422)
        query = (query or "").strip()
        if not query or len(query) > 200:
            raise AppError("VALIDATION_ERROR", "query 去空白后须为 1–200 字符", 422)
        top_k = int(top_k or self.settings.rank.top_k)
        if top_k < 1 or top_k > 10:
            raise AppError("VALIDATION_ERROR", "top_k 须在 1–10 之间", 422)
        video, target, bundle = self.resolve_target(video_id, rev)
        if mode in ("asr", "ocr") and mode not in bundle.channels:
            label = "语音" if mode == "asr" else "画面"
            raise AppError("CHANNEL_UNAVAILABLE", f"该视频没有可用的{label}通道（仅含 {'/'.join(bundle.channels) or '无'}），请切换模式", 409)
        if mode != "keyword" and not self.models.embed_ready():
            raise AppError("MODEL_NOT_READY", "向量模型未就绪，无法进行语义检索", 503, retryable=True)

        asr_scores, ocr_scores = self._channel_scores(bundle, query, mode)
        thresholds = thresholds_for(bundle.config_hash, self.settings.reports_path)
        threshold = thresholds.get(mode) if (apply_thresholds and thresholds is not None) else None
        rcfg = self.settings.rank

        # Best unit per channel per window + context for every window.
        best_windows: list[dict] = []
        ctx: dict[str, dict[str, dict | None]] = {}
        for w, a_ids, o_ids in bundle.window_kind_ids:
            a_best = _best_unit([bundle.units_by_id[i] for i in a_ids], asr_scores or {})
            o_best = _best_unit([bundle.units_by_id[i] for i in o_ids], ocr_scores or {})
            ctx[w["window_id"]] = {"asr": a_best, "ocr": o_best}

            def ch(u: dict | None, scores: dict[str, float] | None) -> dict | None:
                if u is None or scores is None or u["unit_id"] not in scores:
                    return None
                return {"unit_id": u["unit_id"], "start_ms": int(u["start_ms"]), "score": float(scores[u["unit_id"]])}

            item: dict[str, Any] = {
                "window_id": w["window_id"],
                "start_ms": int(w["start_ms"]),
                "end_ms": int(w["end_ms"]),
                "asr": None,
                "ocr": None,
            }
            if mode == "keyword":
                cands = []
                for kind, u, sc in (("asr", a_best, asr_scores), ("ocr", o_best, ocr_scores)):
                    c = ch(u, sc)
                    if c is not None and c["score"] > 0.0:
                        cands.append((kind, c))
                if not cands:
                    continue
                # best unit across both channels; ties: earlier start, asr first, unit_id
                cands.sort(key=lambda kc: (-kc[1]["score"], kc[1]["start_ms"], 0 if kc[0] == "asr" else 1, kc[1]["unit_id"]))
                kind, c = cands[0]
                item[kind] = c
            elif mode == "asr":
                item["asr"] = ch(a_best, asr_scores)
                if item["asr"] is None:
                    continue
            elif mode == "ocr":
                item["ocr"] = ch(o_best, ocr_scores)
                if item["ocr"] is None:
                    continue
            else:  # fusion
                item["asr"] = ch(a_best, asr_scores)
                item["ocr"] = ch(o_best, ocr_scores)
                if item["asr"] is None and item["ocr"] is None:
                    continue
            best_windows.append(item)

        status, kept = rank_rules.select_hits(
            best_windows,
            top_k=top_k,
            threshold=threshold,
            dedup_ms=rcfg.dedup_ms,
            preroll_ms=rcfg.preroll_ms,
            strong_weight=rcfg.strong_weight,
        )

        hits: list[dict] = []
        for c in kept:
            w = c["window"]
            cctx = ctx[w["window_id"]]
            a_u = cctx["asr"]
            o_u = cctx["ocr"]
            a_score = asr_scores.get(a_u["unit_id"]) if (a_u is not None and asr_scores) else None
            o_score = ocr_scores.get(o_u["unit_id"]) if (o_u is not None and ocr_scores) else None
            if mode == "keyword":
                scores = {"asr": None, "ocr": None, "final": float(c["final"])}
            elif mode == "asr":
                scores = {"asr": float(c["final"]), "ocr": None, "final": float(c["final"])}
            elif mode == "ocr":
                scores = {"asr": None, "ocr": float(c["final"]), "final": float(c["final"])}
            else:
                scores = {
                    "asr": float(a_score) if a_score is not None else None,
                    "ocr": float(o_score) if o_score is not None else None,
                    "final": float(c["final"]),
                }
            hits.append(
                {
                    "window_id": w["window_id"],
                    "start_ms": int(w["start_ms"]),
                    "end_ms": int(w["end_ms"]),
                    "anchor_ms": int(c["anchor_ms"]),
                    "seek_ms": int(c["seek_ms"]),
                    "source": c["source"],
                    "unit_id": c["unit_id"],
                    "frame_id": o_u["frame_id"] if o_u is not None else None,
                    "asr_text": a_u["text"] if a_u is not None else None,
                    "ocr_text": o_u["text"] if o_u is not None else None,
                    "scores": scores,
                }
            )
        elapsed_ms = int(round((time.perf_counter() - t0) * 1000))
        return {"rev": target, "mode": mode, "status": status, "elapsed_ms": max(0, elapsed_ms), "hits": hits}
