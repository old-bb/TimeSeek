# -*- coding: utf-8 -*-
from __future__ import annotations

import shutil
import time

import pytest

from app.container import ServiceContainer
from app.errors import AppError
from app.services.queue import JobQueue
from app.services.uploads import UploadService, sha256_file
from tests.helpers import make_settings, make_tiny_mp4


class FakeQueue:
    def __init__(self):
        self.submitted: list[str] = []

    def submit(self, job_id: str) -> None:
        self.submitted.append(job_id)


class FakeModels:
    def __init__(self, asr: bool = True, ocr: bool = True, embed: bool = True):
        self.asr, self.ocr, self.embed = asr, ocr, embed

    def asr_ready(self) -> bool:
        return self.asr

    def ocr_ready(self) -> bool:
        return self.ocr

    def embed_ready(self) -> bool:
        return self.embed


def _fresh_tmp(tmp_path, name: str, with_audio: bool = True) -> "object":
    src = make_tiny_mp4(tmp_path / f"src_{name}.mp4", with_audio=with_audio, seconds=1.0)
    dst = tmp_path / "incoming" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    return dst


def test_queue_processes_jobs_in_fifo_order(tmp_path):
    settings = make_settings(tmp_path)
    container = ServiceContainer(settings, run_worker=False)
    db = container.db
    seen: list[str] = []

    class FakePipeline:
        def run_job(self, job_id: str) -> str:
            seen.append(job_id)
            db.update_job(job_id, state="processing", stage="asr")
            db.update_job(job_id, state="ready", stage="index", elapsed_ms=7)
            return "ready"

    q = JobQueue(settings, db, FakePipeline())
    j1 = db.insert_job(id="j1", video_id="v1", rev="r1", state="queued", stage="probe", config_hash="x")
    j2 = db.insert_job(id="j2", video_id="v2", rev="r1", state="queued", stage="probe", config_hash="x")
    q.start()
    try:
        q.submit(j1["id"])
        q.submit(j2["id"])
        assert q.wait_idle(timeout=10)
    finally:
        q.stop()
    assert seen == ["j1", "j2"]
    assert db.get_job("j1")["state"] == "ready" and db.get_job("j1")["elapsed_ms"] == 7
    assert db.get_job("j2")["state"] == "ready"


def test_recover_marks_interrupted_and_requeues(tmp_path):
    settings = make_settings(tmp_path)
    container = ServiceContainer(settings, run_worker=False)
    db = container.db
    db.insert_job(id="jp", video_id="v1", rev="r1", state="processing", stage="ocr", config_hash="x")
    db.insert_job(id="jq", video_id="v2", rev="r1", state="queued", stage="probe", config_hash="x")
    container.recover()
    jp = db.get_job("jp")
    assert jp["state"] == "interrupted"
    assert jp["error_code"] == "INTERRUPTED"
    assert jp["retryable"] is True
    assert "中断" in (jp["error_message"] or "") or "断开" in (jp["error_message"] or "")
    assert db.get_job("jq")["state"] == "queued"
    assert container.queue._q.qsize() == 1
    assert container.queue._q.get_nowait() == "jq"


def _make_service(tmp_path, **kw):
    settings = make_settings(tmp_path, **kw)
    container = ServiceContainer(settings, run_worker=False)
    fq = FakeQueue()
    fm = FakeModels()
    svc = UploadService(settings, container.db, fm, fq)
    return settings, container.db, svc, fq, fm


def test_upload_dedupe_retry_cache_flow(tmp_path):
    settings, db, svc, fq, fm = _make_service(tmp_path)
    p = _fresh_tmp(tmp_path, "demo.mp4")
    sha = sha256_file(p)
    code, payload = svc.accept_from_temp(p, "demo.mp4", sha)
    assert code == 202 and payload["cache_hit"] is False and len(fq.submitted) == 1
    vid, job1 = payload["video_id"], payload["job_id"]
    assert db.get_job(job1)["state"] == "queued"
    assert db.get_video(vid)["active_rev"] is None
    assert not p.exists(), "temp upload must be moved/removed"

    # same file while queued -> existing task, no new job
    p2 = _fresh_tmp(tmp_path, "again.mp4")
    code, payload = svc.accept_from_temp(p2, "again.mp4", sha)
    assert code == 200 and payload["job_id"] == job1 and payload["cache_hit"] is False
    assert len(fq.submitted) == 1

    # retry while active -> 409
    with pytest.raises(AppError) as ei:
        svc.retry(vid)
    assert ei.value.status == 409 and ei.value.code == "ALREADY_PROCESSING"

    # simulate failure -> duplicate upload points at the failed job (no auto retry)
    db.update_job(job1, state="failed", stage="asr", error_code="ASR_FAILED", error_message="boom", retryable=True, warnings=["no_audio"])
    p3 = _fresh_tmp(tmp_path, "after_fail.mp4")
    code, payload = svc.accept_from_temp(p3, "after_fail.mp4", sha)
    assert code == 200 and payload["job_id"] == job1
    assert db.get_job(job1)["state"] == "failed"

    # retry reuses the same revision (checkpoint resume) and creates a new job id
    rp = svc.retry(vid)
    job2 = rp["job_id"]
    assert job2 != job1
    assert db.get_job(job2)["rev"] == db.get_job(job1)["rev"] == "r1"
    assert db.get_job(job2)["state"] == "queued"
    assert db.get_job(job1)["state"] == "failed"

    # publish rev r1 -> job2 ready; same file now cache hit
    rev_dir = settings.videos_path / vid / "r1"
    rev_dir.mkdir(parents=True, exist_ok=True)
    (rev_dir / "manifest.json").write_text("{}", encoding="utf-8")
    units = [{"unit_id": "a1", "kind": "asr", "start_ms": 0, "end_ms": 1000, "text": "测试", "norm_text": "测试", "frame_id": None, "row_no": -1}]
    windows = [{"window_id": "w01", "start_ms": 0, "end_ms": 12000, "unit_ids": ["a1"]}]
    db.publish_revision(video_id=vid, rev="r1", config_hash=settings.config_hash, manifest_rel="x", channels=["asr"],
                        units=units, frames=[], windows=windows, job_id=job2, elapsed_ms=99, warnings=[])
    assert db.get_job(job2)["state"] == "ready"
    assert db.get_video(vid)["active_rev"] == "r1"
    p4 = _fresh_tmp(tmp_path, "cached.mp4")
    code, payload = svc.accept_from_temp(p4, "cached.mp4", sha)
    assert code == 200 and payload["cache_hit"] is True and payload["job_id"] == job2

    # retry while ready -> 409
    with pytest.raises(AppError) as ei:
        svc.retry(vid)
    assert ei.value.status == 409 and ei.value.code == "ALREADY_READY"

    # config change -> same file gets a new revision + new job
    settings.rank.strong_weight = 0.7
    assert settings.config_hash != db.get_job(job2)["config_hash"]
    p5 = _fresh_tmp(tmp_path, "newconfig.mp4")
    code, payload = svc.accept_from_temp(p5, "newconfig.mp4", sha)
    assert code == 202 and payload["cache_hit"] is False and payload["video_id"] == vid
    job3 = db.get_job(payload["job_id"])
    assert job3["rev"] == "r2" and job3["state"] == "queued"
    assert db.get_video(vid)["active_rev"] == "r1", "old revision stays active until the new one publishes"


def test_upload_rejections_and_silent_video(tmp_path):
    settings, db, svc, fq, fm = _make_service(tmp_path)
    bad = tmp_path / "bad.mp4"
    bad.write_text("not a video", encoding="utf-8")
    with pytest.raises(AppError) as ei:
        svc.accept_from_temp(bad, "bad.mp4", "0" * 64)
    assert ei.value.status == 415
    assert not bad.exists()
    assert db.list_videos() == []

    # too long
    settings2, db2, svc2, _, _ = _make_service(tmp_path / "long", max_duration_ms=500)
    tiny = _fresh_tmp(tmp_path / "long", "long.mp4")
    with pytest.raises(AppError) as ei:
        svc2.accept_from_temp(tiny, "long.mp4", sha256_file(tiny))
    assert ei.value.status == 413 and ei.value.code == "TOO_LONG"
    assert db2.list_videos() == [] and not tiny.exists()

    # models missing -> 503, nothing registered
    settings3, db3, svc3, _, fm3 = _make_service(tmp_path / "nomodel")
    fm3.ocr = False
    p = _fresh_tmp(tmp_path / "nomodel", "x.mp4")
    with pytest.raises(AppError) as ei:
        svc3.accept_from_temp(p, "x.mp4", sha256_file(p))
    assert ei.value.status == 503 and ei.value.code == "MODEL_NOT_READY"
    assert db3.list_videos() == [] and not p.exists()

    # silent video: ASR readiness is not required
    settings4, db4, svc4, fq4, fm4 = _make_service(tmp_path / "silent")
    fm4.asr = False
    p = _fresh_tmp(tmp_path / "silent", "silent.mp4", with_audio=False)
    code, payload = svc4.accept_from_temp(p, "silent.mp4", sha256_file(p))
    assert code == 202 and payload["video_id"]
    assert len(fq4.submitted) == 1


def test_retry_unknown_video(tmp_path):
    _, _, svc, _, _ = _make_service(tmp_path)
    with pytest.raises(AppError) as ei:
        svc.retry("00000000-0000-4000-8000-000000000000")
    assert ei.value.status == 404
