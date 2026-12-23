# -*- coding: utf-8 -*-
"""Shared test fixtures/builders (no real models needed)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / "docs" / "handoff"


def make_tiny_mp4(path: str | Path, *, with_audio: bool = True, seconds: float = 1.0, color: str = "0x334155") -> Path:
    """Create a real H.264/AAC MP4 with the bundled ffmpeg binary for probe/API tests."""
    import imageio_ffmpeg

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        exe, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"color=c={color}:s=320x180:d={seconds}:r=10",
    ]
    if with_audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=16000:duration={seconds}"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast", "-profile:v", "baseline"]
    if with_audio:
        cmd += ["-c:a", "aac", "-b:a", "64k", "-shortest"]
    cmd += ["-movflags", "+faststart", str(path)]
    subprocess.run(cmd, check=True, capture_output=True)
    return path


def make_settings(tmp_path: Path, **overrides):
    """Settings rooted at tmp_path with all defaults; model files are NOT required for unit tests."""
    from app.config import DEFAULT_CONFIG, Settings

    data = json.loads(json.dumps(DEFAULT_CONFIG))
    for k, v in overrides.items():
        if isinstance(v, dict) and isinstance(data.get(k), dict):
            base = dict(data[k])
            base.update(v)
            data[k] = base
        else:
            data[k] = v
    data["root_dir"] = str(tmp_path)
    return Settings.model_validate(data)


def fake_embed_map(pairs: dict[str, list[float]]):
    """Return an embed_texts function that maps exact strings to vectors (query prefix ignored)."""
    from app.config import DEFAULT_CONFIG

    prefix = DEFAULT_CONFIG["embedding"]["query_prefix"]

    def _embed(texts, is_query=False):
        out = []
        for t in texts:
            key = t
            if is_query and key.startswith(prefix):
                key = key[len(prefix):]
            if key not in pairs:
                raise KeyError(f"fake embed has no vector for {key!r}")
            out.append(pairs[key])
        arr = np.asarray(out, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return arr / np.maximum(norms, 1e-12)

    return _embed


def install_fake_models(container, *, embed_map: dict[str, list[float]] | None = None):
    """Monkeypatch readiness + embeddings on a container's ModelManager (keyword tests need none)."""
    container.models.asr_ready = lambda: True  # type: ignore[method-assign]
    container.models.ocr_ready = lambda: True  # type: ignore[method-assign]
    container.models.embed_ready = lambda: True  # type: ignore[method-assign]
    if embed_map is not None:
        container.models.embed_texts = fake_embed_map(embed_map)  # type: ignore[method-assign]


DEFAULT_UNITS = [
    {"unit_id": "a1", "kind": "asr", "start_ms": 1000, "end_ms": 3000, "text": "我们把一批样本留出来，不参与训练。",
     "norm_text": "我们把一批样本留出来,不参与训练。", "frame_id": None, "row_no": 0},
    {"unit_id": "o1", "kind": "ocr", "start_ms": 6000, "end_ms": 12000, "text": "早停 Early Stopping\n耐心值 5",
     "norm_text": "早停 early stopping 耐心值 5", "frame_id": "f1", "row_no": 1},
    {"unit_id": "a2", "kind": "asr", "start_ms": 20000, "end_ms": 24000, "text": "训练误差还在下降，可换一批样本后误差却升高了。",
     "norm_text": "训练误差还在下降,可换一批样本后误差却升高了。", "frame_id": None, "row_no": 2},
]

DEFAULT_FRAMES = [
    {"frame_id": "f1", "pts_ms": 6000, "end_ms": 12000, "text": "早停 Early Stopping\n耐心值 5",
     "norm_text": "早停 early stopping 耐心值 5", "image_rel": "frames/f1.jpg", "lines_doc": {"lines": [], "low": []}},
]

DEFAULT_VECTORS = np.asarray(
    [
        [1.0, 0.0, 0.0, 0.0],   # a1
        [0.0, 1.0, 0.0, 0.0],   # o1
        [0.6, 0.6, 0.4, 0.0],   # a2  (norm ~0.938 -> normalised below)
    ],
    dtype=np.float32,
)
DEFAULT_VECTORS = DEFAULT_VECTORS / np.linalg.norm(DEFAULT_VECTORS, axis=1, keepdims=True)


def seed_ready_video(
    settings,
    db,
    *,
    video_id: str | None = None,
    rev: str = "r1",
    name: str = "测试视频",
    duration_ms: int = 30000,
    units: list[dict] | None = None,
    frames: list[dict] | None = None,
    windows: list[dict] | None = None,
    vectors: np.ndarray | None = None,
    row_ids: list[dict] | None = None,
    make_source: bool = True,
    sha: str | None = None,
) -> dict:
    """Insert a fully indexed video (DB rows + rev artifacts) without running models."""
    from app.db import now_iso
    from app.services.align import assign_window_units, build_windows

    video_id = video_id or str(uuid.uuid4())
    units = [dict(u) for u in (units if units is not None else DEFAULT_UNITS)]
    frames = [dict(f) for f in (frames if frames is not None else DEFAULT_FRAMES)]
    if windows is None:
        windows = assign_window_units(build_windows(duration_ms, settings.rank.window_ms, settings.rank.step_ms), units)
    if vectors is None:
        if len(units) == len(DEFAULT_VECTORS):
            vectors = DEFAULT_VECTORS.copy()
        else:
            vectors = np.eye(len(units), max(1, len(units)), dtype=np.float32)
    if row_ids is None:
        row_ids = [{"row": i, "unit_id": u["unit_id"], "chunk": 0} for i, u in enumerate(units)]
        for i, u in enumerate(units):
            u["row_no"] = i

    data_dir = settings.data_path
    vid_dir = data_dir / "videos" / video_id
    rev_dir = vid_dir / rev
    frames_dir = rev_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    (rev_dir / "vectors.npy").parent.mkdir(parents=True, exist_ok=True)
    np.save(rev_dir / "vectors.npy", np.asarray(vectors, dtype=np.float32))
    (rev_dir / "row_ids.json").write_text(json.dumps(row_ids, ensure_ascii=False), encoding="utf-8")
    # frame images (tiny JPEGs)
    from PIL import Image

    for f in frames:
        rel = f.get("image_rel") or f"frames/{f['frame_id']}.jpg"
        f["image_rel"] = rel
        target = rev_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            Image.new("RGB", (320, 180), (245, 246, 250)).save(target, "JPEG")
    # source video
    source_rel = f"videos/{video_id}/source.mp4"
    source_path = data_dir / source_rel
    if make_source and not source_path.exists():
        make_tiny_mp4(source_path, with_audio=False, seconds=1.0)
    sha = sha or (video_id.replace("-", "") * 2)[:64]
    created_at = now_iso()
    db.insert_video(id=video_id, name=name, sha256=sha, duration_ms=duration_ms, source_rel=source_rel, created_at=created_at)
    job_id = str(uuid.uuid4())
    db.insert_job(id=job_id, video_id=video_id, rev=rev, state="queued", stage="probe", config_hash=settings.config_hash)
    channels = [c for c in ("asr", "ocr") if any(u["kind"] == c for u in units)]
    manifest = {
        "schema": 1,
        "video_id": video_id,
        "rev": rev,
        "name": name,
        "sha256": sha,
        "created_at": created_at,
        "duration_ms": duration_ms,
        "channels": channels,
        "config_hash": settings.config_hash,
        "pipeline_config": settings.pipeline_config(),
        "counts": {"asr_units": sum(1 for u in units if u["kind"] == "asr"), "ocr_units": sum(1 for u in units if u["kind"] == "ocr"),
                   "frames": len(frames), "windows": len(windows), "rows": int(len(row_ids))},
        "timings_ms": {"probe": 1, "asr": 1, "ocr": 1, "index": 1, "total": 4},
        "warnings": [],
    }
    (rev_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    db.publish_revision(
        video_id=video_id,
        rev=rev,
        config_hash=settings.config_hash,
        manifest_rel=f"videos/{video_id}/{rev}/manifest.json",
        channels=channels,
        units=units,
        frames=frames,
        windows=windows,
        job_id=job_id,
        elapsed_ms=123,
        warnings=[],
    )
    return {"video_id": video_id, "rev": rev, "job_id": job_id, "units": units, "frames": frames, "windows": windows}


def seed_calibration(settings, thresholds: dict[str, float | None], *, config_hash: str | None = None):
    settings.reports_path.mkdir(parents=True, exist_ok=True)
    cal = {
        "created_at": "2026-12-22T00:00:00+00:00",
        "config_hash": config_hash or settings.config_hash,
        "split": "dev",
        "n_dev": 8,
        "n_positive": 6,
        "n_absent": 2,
        "method": "test fixture",
        "thresholds": {m: thresholds.get(m) for m in ("keyword", "asr", "ocr", "fusion")},
        "modes": {},
    }
    (settings.reports_path / "calibration.json").write_text(json.dumps(cal, ensure_ascii=False, indent=2), encoding="utf-8")
    return cal


def write_synthetic_report(settings, run_id: str = "test_fixture", *, n_pos: int = 2, n_absent: int = 1):
    """Write a complete, minimal experiment run directory for /experiments/latest tests."""
    from app.services.evaluation import build_metric_rows

    out = settings.reports_path / run_id
    out.mkdir(parents=True, exist_ok=True)
    qid = str(uuid.uuid4())
    preds = []
    for mode in ("keyword", "asr", "ocr", "fusion"):
        for i in range(n_pos):
            preds.append({
                "question_id": f"q{i}", "video": "demo", "video_alias": "demo", "split": "test", "type": "exact",
                "query": f"问题{i}", "intervals_ms": [[1000, 5000]], "video_id": qid, "rev": "r1", "mode": mode,
                "status": "ok" if mode == "fusion" else "weak", "latency_ms": 10 + i,
                "top_score": 0.9 if mode == "fusion" else 0.4, "top_anchor_ms": 2000 if mode == "fusion" else None,
                "hit1": mode == "fusion", "hit3": mode == "fusion", "error_ms": 0 if mode == "fusion" else None,
                "hits": [{"window_id": "w01", "anchor_ms": 2000, "seek_ms": 1000, "source": "asr", "score": 0.9,
                          "unit_id": "a1", "frame_id": None, "asr_text": "x", "ocr_text": None}],
            })
        for i in range(n_absent):
            preds.append({
                "question_id": f"q{n_pos + i}", "video": "demo", "video_alias": "demo", "split": "test", "type": "absent",
                "query": f"无关{i}", "intervals_ms": [], "video_id": qid, "rev": "r1", "mode": mode,
                "status": "empty", "latency_ms": 12 + i, "top_score": None, "top_anchor_ms": None,
                "hit1": None, "hit3": None, "error_ms": None, "hits": [],
            })
    metrics = build_metric_rows(preds)
    summary = {
        "run_id": run_id, "created_at": "2026-12-22T12:00:00+00:00", "split": "test",
        "config_hash": settings.config_hash, "thresholds": {"keyword": 0.3, "asr": 0.7, "ocr": 0.7, "fusion": 0.7},
        "n_questions": n_pos + n_absent, "n_positive": n_pos, "n_absent": n_absent,
        "counts_by_type": {"exact": n_pos, "paraphrase": 0, "screen": 0, "mixed": 0, "absent": n_absent},
        "metrics": metrics,
        "calibration": {"created_at": "2026-12-22T00:00:00+00:00", "config_hash": settings.config_hash},
        "notes": ["synthetic test fixture"],
    }
    config = {"run_id": run_id, "split": "test", "config_hash": settings.config_hash, "thresholds": summary["thresholds"]}
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "predictions.jsonl").open("w", encoding="utf-8") as f:
        for row in preds:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return out
