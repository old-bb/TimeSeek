# -*- coding: utf-8 -*-
"""HTTP API routes (all under /api)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterator

from fastapi import APIRouter, File, Header, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

from ..config import Settings
from ..container import ServiceContainer
from ..db import now_iso
from ..errors import AppError
from ..schemas import (
    AssistantPlanRequest,
    AssistantQARequest,
    Experiment,
    Health,
    Job,
    Library,
    PracticeExtensionRequest,
    SearchRequest,
    SearchResult,
    Timeline,
    Upload,
    Video,
)
from ..serializers import job_dict, video_dict
from ..services.reports import latest_experiment

_RANGE_RE = re.compile(r"^\s*bytes\s*=\s*(\d*)\s*-\s*(\d*)\s*$")


def parse_range(header: str, size: int) -> tuple[int, int] | None:
    """Parse a single byte range. Returns inclusive (start, end) or None if unsatisfiable."""
    m = _RANGE_RE.match(header or "")
    if not m or size <= 0:
        return None
    start_s, end_s = m.group(1), m.group(2)
    if start_s == "" and end_s == "":
        return None
    if start_s == "":
        # suffix range: last N bytes
        suffix = int(end_s)
        if suffix <= 0:
            return None
        start = max(0, size - suffix)
        end = size - 1
        return start, end
    start = int(start_s)
    if start >= size:
        return None
    end = int(end_s) if end_s != "" else size - 1
    if end < start:
        return None
    end = min(end, size - 1)
    return start, end


def iter_file(path: Path, start: int, end: int, chunk_size: int = 1024 * 256) -> Iterator[bytes]:
    remaining = end - start + 1
    with open(path, "rb") as f:
        f.seek(start)
        while remaining > 0:
            data = f.read(min(chunk_size, remaining))
            if not data:
                break
            remaining -= len(data)
            yield data


def make_router(c: ServiceContainer) -> APIRouter:
    r = APIRouter()
    s: Settings = c.settings

    # ------------------------------------------------------------------ health
    @r.get("/health", response_model=Health)
    def health() -> dict:
        ready = c.models.readiness()
        return {
            "version": s.version,
            "offline": bool(s.offline),
            "asr_ready": bool(ready["asr_ready"]),
            "ocr_ready": bool(ready["ocr_ready"]),
            "embed_ready": bool(ready["embed_ready"]),
            "asr_device": s.asr.device,
            "embed_device": s.embedding.device,
        }

    # ------------------------------------------------------------------ videos
    @r.post("/videos", response_model=Upload)
    async def upload_video(response: Response, file: UploadFile = File(...)) -> dict:
        try:
            code, payload = await c.uploads.accept_upload(file, file.filename)
        finally:
            try:
                await file.close()
            except Exception:  # noqa: BLE001
                pass
        response.status_code = code
        return payload

    @r.get("/videos", response_model=Library)
    def list_videos() -> dict:
        items = [video_dict(v, c.db, s) for v in c.db.list_videos()]
        return {"items": items}

    @r.get("/videos/{v}", response_model=Video)
    def get_video(v: str) -> dict:
        video = c.db.get_video(v)
        if not video:
            raise AppError("VIDEO_NOT_FOUND", "视频不存在", 404)
        return video_dict(video, c.db, s)

    @r.get("/jobs/{j}", response_model=Job)
    def get_job(j: str) -> dict:
        job = c.db.get_job(j)
        if not job:
            raise AppError("JOB_NOT_FOUND", "任务不存在", 404)
        return job_dict(job)

    @r.post("/videos/{v}/retry", response_model=Upload)
    def retry_video(v: str, response: Response) -> dict:
        payload = c.uploads.retry(v)
        response.status_code = 202
        return payload

    # ------------------------------------------------------------------ media
    @r.get("/videos/{v}/media")
    def get_media(v: str, range: str | None = Header(default=None, alias="Range")) -> Response:
        video = c.db.get_video(v)
        if not video:
            raise AppError("VIDEO_NOT_FOUND", "视频不存在", 404)
        path = s.data_path / video["source_rel"]
        if not path.exists():
            raise AppError("MEDIA_NOT_FOUND", "源视频文件不存在", 404)
        size = path.stat().st_size
        common = {"Accept-Ranges": "bytes", "Cache-Control": "no-store"}
        if range is not None:
            parsed = parse_range(range, size)
            if parsed is None:
                return JSONResponse(
                    status_code=416,
                    content={"code": "RANGE_NOT_SATISFIABLE", "message": "请求的字节范围无效", "retryable": False},
                    headers={**common, "Content-Range": f"bytes */{size}"},
                )
            start, end = parsed
            headers = {
                **common,
                "Content-Range": f"bytes {start}-{end}/{size}",
                "Content-Length": str(end - start + 1),
                "Content-Type": "video/mp4",
            }
            return StreamingResponse(iter_file(path, start, end), status_code=206, headers=headers, media_type="video/mp4")
        headers = {**common, "Content-Length": str(size), "Content-Type": "video/mp4"}
        return StreamingResponse(iter_file(path, 0, size - 1), status_code=200, headers=headers, media_type="video/mp4")

    # ------------------------------------------------------------------ timeline
    @r.get("/videos/{v}/timeline", response_model=Timeline)
    def get_timeline(v: str, rev: str | None = Query(default=None, min_length=1)) -> dict:
        video = c.db.get_video(v)
        if not video:
            raise AppError("VIDEO_NOT_FOUND", "视频不存在", 404)
        target = rev or video.get("active_rev")
        if not target:
            raise AppError("NOT_READY", "视频尚未解析完成，请等待就绪", 409, retryable=True)
        rev_row = c.db.get_revision(v, target)
        if not rev_row:
            raise AppError("REV_NOT_FOUND", f"版本 {target} 不存在", 404)
        units = c.db.get_units(v, target, kind="asr")
        frames = c.db.get_frames(v, target)
        utterances = [
            {"unit_id": u["unit_id"], "start_ms": int(u["start_ms"]), "end_ms": int(u["end_ms"]), "text": u["text"]}
            for u in units
        ]
        frame_items = [
            {
                "frame_id": f["frame_id"],
                "pts_ms": int(f["pts_ms"]),
                "end_ms": int(f["end_ms"]),
                "image_url": f"/api/videos/{v}/frames/{f['frame_id']}?rev={target}",
                "ocr_text": f.get("text") if (f.get("text") or "").strip() else None,
            }
            for f in frames
        ]
        return {"rev": target, "utterances": utterances, "frames": frame_items}

    @r.get("/videos/{v}/frames/{f}")
    def get_frame(v: str, f: str, rev: str = Query(..., min_length=1)) -> Response:
        video = c.db.get_video(v)
        if not video:
            raise AppError("VIDEO_NOT_FOUND", "视频不存在", 404)
        if not c.db.get_revision(v, rev):
            raise AppError("REV_NOT_FOUND", f"版本 {rev} 不存在", 404)
        frame = c.db.get_frame(v, rev, f)
        if not frame:
            raise AppError("FRAME_NOT_FOUND", "关键帧不存在", 404)
        # Only registered relative image paths are served; no arbitrary paths.
        rel = str(frame.get("image_rel") or "")
        if not rel.startswith("frames/") or ".." in rel:
            raise AppError("FRAME_NOT_FOUND", "关键帧路径非法", 404)
        path = (s.videos_path / v / rev / rel).resolve()
        base = (s.videos_path / v / rev / "frames").resolve()
        try:
            path.relative_to(base)
        except ValueError:
            raise AppError("FRAME_NOT_FOUND", "关键帧路径非法", 404)
        if not path.exists():
            raise AppError("FRAME_NOT_FOUND", "关键帧文件不存在", 404)
        return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=3600"})

    # ------------------------------------------------------------------ search
    @r.post("/videos/{v}/search", response_model=SearchResult)
    def search_video(v: str, body: SearchRequest) -> dict:
        return c.search.search(v, body.query, body.mode, body.top_k, body.rev)

    # ------------------------------------------------------------------ handout / 配套讲义
    @r.get("/videos/{v}/handout")
    def get_handout(v: str, rev: str | None = Query(default=None, min_length=1)) -> dict:
        """Extractive study handout ("video → book") built only from OCR + ASR text."""
        return c.handout.build(v, rev)

    @r.get("/videos/{v}/handout/download")
    def download_handout(
        v: str,
        format: str = Query(default="html", pattern="^(html|md|docx)$"),
        rev: str | None = Query(default=None, min_length=1),
    ) -> Response:
        """Download the handout as self-contained HTML (printable to PDF), Markdown or Word."""
        content, media_type, filename = c.handout.download(v, format, rev)
        ext = {"html": "html", "md": "md", "docx": "docx"}[format]
        return Response(
            content=content,
            media_type=media_type,
            headers={
                "Content-Disposition": c.handout.content_disposition(filename, ext),
                "Cache-Control": "no-store",
            },
        )

    # ------------------------------------------------------------------ knowledge-point practice
    @r.get("/videos/{v}/practice")
    def get_practice(v: str, rev: str | None = Query(default=None, min_length=1)) -> dict:
        """Knowledge-point practice: local base questions + optional external-API extension."""
        return c.practice.build(v, rev)

    @r.post("/videos/{v}/practice/extension")
    def practice_extension(v: str, body: PracticeExtensionRequest) -> dict:
        """Optional extension question generated by the configured external LLM API."""
        return c.practice.extension(v, body.chapter)

    # ------------------------------------------------------------------ multi-agent study assistant
    @r.post("/assistant/qa")
    def assistant_qa(body: AssistantQARequest) -> dict:
        """Local multi-agent evidence review for a student question (optionally review a student answer)."""
        return c.assistant.qa(
            query=body.query,
            video_id=body.video_id,
            student_answer=body.student_answer,
            mode=body.mode,
            top_k=body.top_k,
        )

    @r.post("/assistant/plan")
    def assistant_plan(body: AssistantPlanRequest) -> dict:
        """Local multi-agent study plan grounded in the video's chapters and question bank."""
        return c.assistant.plan(
            video_id=body.video_id,
            days=body.days,
            minutes_per_day=body.minutes_per_day,
            goal=body.goal,
        )

    # ------------------------------------------------------------------ experiments
    @r.get("/experiments/latest", response_model=Experiment)
    def latest() -> dict:
        return latest_experiment(s)

    return r
