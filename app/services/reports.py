# -*- coding: utf-8 -*-
"""Read the latest complete experiment run for the /experiments page."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import Settings

REQUIRED = ("summary.json", "predictions.jsonl", "config.json")


def empty_experiment() -> dict:
    return {
        "state": "empty",
        "run_id": None,
        "created_at": None,
        "metrics": [],
        "trials": [],
        "thresholds": None,
        "config": None,
        "calibration": None,
        "split": None,
        "notes": [],
    }


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def list_runs(reports_dir: Path) -> list[dict]:
    """Return complete run dirs sorted newest first."""
    out: list[dict] = []
    if not reports_dir.exists():
        return out
    for d in reports_dir.iterdir():
        if not d.is_dir():
            continue
        if not all((d / name).exists() for name in REQUIRED):
            continue
        summary = _read_json(d / "summary.json")
        if not isinstance(summary, dict) or not summary.get("metrics"):
            continue
        out.append({"dir": d, "summary": summary, "created_at": str(summary.get("created_at") or ""), "mtime": (d / "summary.json").stat().st_mtime})
    out.sort(key=lambda r: (r["created_at"], r["mtime"], r["dir"].name), reverse=True)
    return out


def load_experiment(run_dir: Path) -> dict:
    summary = _read_json(run_dir / "summary.json") or {}
    config = _read_json(run_dir / "config.json") or {}
    predictions: list[dict] = []
    p = run_dir / "predictions.jsonl"
    if p.exists():
        with p.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    predictions.append(json.loads(line))
                except ValueError:
                    continue
    trials: list[dict] = []
    for r in predictions:
        trials.append(
            {
                "question_id": r.get("question_id", ""),
                "query": r.get("query", ""),
                "video_id": r.get("video_id", ""),
                "rev": r.get("rev", ""),
                "mode": r.get("mode", "fusion"),
                "hit1": r.get("hit1"),
                "hit3": r.get("hit3"),
                "top_anchor_ms": r.get("top_anchor_ms"),
                "status": r.get("status", "empty"),
                "type": r.get("type"),
                "intervals_ms": r.get("intervals_ms"),
                "error_ms": r.get("error_ms"),
                "latency_ms": r.get("latency_ms"),
                "hits": r.get("hits") or [],
                "video_alias": r.get("video_alias") or r.get("video"),
            }
        )
    return {
        "state": "ready",
        "run_id": summary.get("run_id") or run_dir.name,
        "created_at": summary.get("created_at"),
        "metrics": summary.get("metrics") or [],
        "trials": trials,
        "thresholds": summary.get("thresholds"),
        "config": config,
        "calibration": summary.get("calibration"),
        "split": summary.get("split"),
        "notes": summary.get("notes") or [],
    }


def latest_experiment(settings: Settings) -> dict:
    runs = list_runs(settings.reports_path)
    if not runs:
        return empty_experiment()
    # Explicit pointer wins: the frozen test run writes reports/latest.json only when
    # `--no-latest` is NOT passed. Auxiliary runs (real_ext_v1, ASR ablations, ...) must
    # not silently replace the official /experiments report merely by being newer.
    pointer = _read_json(settings.reports_path / "latest.json")
    rid = pointer.get("run_id") if isinstance(pointer, dict) else None
    if rid:
        matched = [r for r in runs if r["dir"].name == rid or str(r["summary"].get("run_id")) == rid]
        if matched:
            runs = matched
    try:
        return load_experiment(runs[0]["dir"])
    except Exception:  # noqa: BLE001 - an incomplete run must never break the endpoint
        return empty_experiment()
