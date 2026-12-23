# -*- coding: utf-8 -*-
"""DB rows -> API contract dictionaries."""
from __future__ import annotations

from typing import Any

from .db import Database
from .config import Settings


def job_dict(job: dict) -> dict:
    return {
        "id": job["id"],
        "video_id": job["video_id"],
        "rev": job["rev"],
        "state": job["state"],
        "stage": job.get("stage"),
        "elapsed_ms": int(job.get("elapsed_ms") or 0),
        "error_code": job.get("error_code"),
        "error_message": job.get("error_message"),
        "warnings": list(job.get("warnings") or []),
        "retryable": bool(job.get("retryable")),
        "updated_at": job["updated_at"],
    }


def video_dict(video: dict, db: Database, settings: Settings) -> dict:
    latest = db.latest_job(video["id"])
    if latest is None:  # defensive: every registered video has a job
        latest = {
            "id": "",
            "video_id": video["id"],
            "rev": "r1",
            "state": "interrupted",
            "stage": "probe",
            "elapsed_ms": 0,
            "error_code": "NO_JOB",
            "error_message": "未找到任务记录",
            "warnings": [],
            "retryable": True,
            "updated_at": video["created_at"],
        }
    channels: list[str] = []
    if video.get("active_rev"):
        rev = db.get_revision(video["id"], video["active_rev"])
        if rev:
            channels = [c for c in rev.get("channels", []) if c in ("asr", "ocr")]
    return {
        "id": video["id"],
        "name": video["name"],
        "duration_ms": int(video["duration_ms"]),
        "active_rev": video.get("active_rev"),
        "channels": channels,
        "media_url": f"/api/videos/{video['id']}/media",
        "latest_job": job_dict(latest),
        "created_at": video["created_at"],
    }
