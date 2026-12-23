# -*- coding: utf-8 -*-
"""Upload intake, dedupe/cache rules and retry creation."""
from __future__ import annotations

import hashlib
import shutil
import uuid
from pathlib import Path
from typing import Any

from ..config import Settings
from ..db import Database, now_iso
from ..errors import AppError
from .media import probe_media

CHUNK = 1024 * 1024


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def sanitize_name(filename: str | None) -> str:
    name = (filename or "").replace("\\", "/").split("/")[-1].strip()
    name = "".join(ch for ch in name if ch >= " " and ch not in '<>:"|?*')
    if not name:
        name = "video.mp4"
    if len(name) > 200:
        stem, dot, ext = name.rpartition(".")
        name = (stem[: 200 - len(ext) - 1] + "." + ext) if dot else name[:200]
    return name


class UploadService:
    def __init__(self, settings: Settings, db: Database, models: Any, queue: Any):
        self.settings = settings
        self.db = db
        self.models = models
        self.queue = queue
        settings.uploads_path.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    def _require_models(self, has_audio: bool) -> None:
        missing: list[str] = []
        if not self.models.ocr_ready():
            missing.append("OCR")
        if not self.models.embed_ready():
            missing.append("向量模型")
        if has_audio and not self.models.asr_ready():
            missing.append("语音模型")
        if missing:
            raise AppError(
                "MODEL_NOT_READY",
                "模型未就绪：" + "、".join(missing) + "。请先运行 python -m scripts.prepare_models --root models 并检查 models/models.json",
                503,
                retryable=True,
            )

    def _new_job(self, video_id: str, rev: str, warnings: list[str] | None = None) -> dict:
        job = self.db.insert_job(
            id=str(uuid.uuid4()),
            video_id=video_id,
            rev=rev,
            state="queued",
            stage="probe",
            config_hash=self.settings.config_hash,
            warnings=warnings,
        )
        self.queue.submit(job["id"])
        return job

    # ------------------------------------------------------------------
    def accept_from_temp(self, tmp_path: Path, name: str, sha: str) -> tuple[int, dict]:
        """Validate a fully-received temp file then register/dedupe/queue it."""
        tmp_path = Path(tmp_path)
        moved = False
        try:
            info = probe_media(tmp_path)
            duration_ms = int(info["duration_ms"])
            if duration_ms > int(self.settings.max_duration_ms):
                raise AppError("TOO_LONG", f"视频时长 {duration_ms / 1000:.1f}s 超过上限 {self.settings.max_duration_ms / 1000:.0f}s", 413)
            existing = self.db.get_video_by_sha(sha)
            if existing is not None:
                vid = existing["id"]
                active = self.db.active_job(vid)
                if active is not None:
                    return 200, {"video_id": vid, "job_id": active["id"], "cache_hit": False}
                latest = self.db.latest_job(vid)
                if latest is not None and latest["state"] == "ready":
                    manifest_ok = (self.settings.videos_path / vid / latest["rev"] / "manifest.json").exists()
                    if latest.get("config_hash") == self.settings.config_hash and existing.get("active_rev") == latest["rev"] and manifest_ok:
                        return 200, {"video_id": vid, "job_id": latest["id"], "cache_hit": True}
                    self._require_models(bool(info.get("has_audio")))
                    rev = self.db.next_rev(vid)
                    job = self._new_job(vid, rev)
                    return 202, {"video_id": vid, "job_id": job["id"], "cache_hit": False}
                if latest is not None and latest["state"] in ("failed", "interrupted"):
                    # Duplicate import points to the retry entry instead of silently retrying.
                    return 200, {"video_id": vid, "job_id": latest["id"], "cache_hit": False}
                # No job exists yet (e.g. previous crash right after registration) -> queue one.
                self._require_models(bool(info.get("has_audio")))
                job = self._new_job(vid, "r1")
                return 202, {"video_id": vid, "job_id": job["id"], "cache_hit": False}

            # New video
            self._require_models(bool(info.get("has_audio")))
            vid = str(uuid.uuid4())
            dest_dir = self.settings.videos_path / vid
            dest_dir.mkdir(parents=True, exist_ok=True)
            source = dest_dir / "source.mp4"
            shutil.move(str(tmp_path), str(source))
            moved = True
            try:
                self.db.insert_video(
                    id=vid,
                    name=sanitize_name(name),
                    sha256=sha,
                    duration_ms=duration_ms,
                    source_rel=f"videos/{vid}/source.mp4",
                )
            except Exception:
                # Recover from a concurrent identical upload / unique conflict.
                again = self.db.get_video_by_sha(sha)
                if again is not None:
                    self.db.delete_video(vid)
                    latest = self.db.latest_job(again["id"])
                    if latest is not None:
                        return 200, {"video_id": again["id"], "job_id": latest["id"], "cache_hit": False}
                raise
            job = self._new_job(vid, "r1")
            return 202, {"video_id": vid, "job_id": job["id"], "cache_hit": False}
        finally:
            if not moved:
                try:
                    tmp_path.unlink(missing_ok=True)
                except OSError:
                    pass

    # ------------------------------------------------------------------
    async def accept_upload(self, upload: Any, filename: str | None) -> tuple[int, dict]:
        """Consume a FastAPI UploadFile into a temp file then register it."""
        tmp = self.settings.uploads_path / f"{uuid.uuid4().hex}.part"
        h = hashlib.sha256()
        total = 0
        try:
            with open(tmp, "wb") as out:
                while True:
                    chunk = await upload.read(CHUNK)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > int(self.settings.max_upload_bytes):
                        raise AppError(
                            "FILE_TOO_LARGE",
                            f"文件超过上传上限 {self.settings.max_upload_bytes / 1024 / 1024:.0f} MB",
                            413,
                        )
                    h.update(chunk)
                    out.write(chunk)
            if total == 0:
                raise AppError("VALIDATION_ERROR", "上传的文件为空", 422)
            return self.accept_from_temp(tmp, sanitize_name(filename), h.hexdigest())
        except Exception:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
            raise

    # ------------------------------------------------------------------
    def accept_path(self, path: str | Path, name: str | None = None) -> tuple[int, dict]:
        """CLI helper: import a local file through the same registration logic."""
        src = Path(path)
        if not src.exists() or not src.is_file():
            raise AppError("FILE_NOT_FOUND", f"文件不存在：{src}", 404)
        if src.stat().st_size == 0:
            raise AppError("VALIDATION_ERROR", "文件为空", 422)
        if src.stat().st_size > int(self.settings.max_upload_bytes):
            raise AppError("FILE_TOO_LARGE", "文件超过上传上限", 413)
        tmp = self.settings.uploads_path / f"{uuid.uuid4().hex}.part"
        shutil.copyfile(src, tmp)
        return self.accept_from_temp(tmp, name or src.name, sha256_file(src))

    # ------------------------------------------------------------------
    def retry(self, video_id: str) -> dict:
        video = self.db.get_video(video_id)
        if not video:
            raise AppError("VIDEO_NOT_FOUND", "视频不存在", 404)
        if self.db.active_job(video_id) is not None:
            raise AppError("ALREADY_PROCESSING", "该视频已有排队或处理中的任务，请等待完成", 409)
        latest = self.db.latest_job(video_id)
        if latest is not None and latest["state"] == "ready":
            raise AppError("ALREADY_READY", "该视频已就绪，无需重试", 409)
        source = self.settings.data_path / video["source_rel"]
        info = probe_media(source)
        self._require_models(bool(info.get("has_audio")))
        rev = "r1"
        if latest is not None and latest.get("rev"):
            if not video.get("active_rev") or latest["rev"] != video["active_rev"]:
                rev = latest["rev"]
            else:
                rev = self.db.next_rev(video_id)
        else:
            rev = self.db.next_rev(video_id) if video.get("active_rev") else "r1"
        job = self._new_job(video_id, rev)
        return {"video_id": video_id, "job_id": job["id"], "cache_hit": False}
