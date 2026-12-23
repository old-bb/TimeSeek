# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import uuid
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import load_settings  # noqa: F401
from app.db import now_iso
from app.main import create_app
from tests.helpers import (
    DEFAULT_FRAMES,
    DEFAULT_UNITS,
    DEFAULT_VECTORS,
    install_fake_models,
    make_settings,
    make_tiny_mp4,
    seed_calibration,
    seed_ready_video,
    write_synthetic_report,
)

EMBED_MAP = {
    "q_asr": [1.0, 0.0, 0.0, 0.0],
    "q_ocr": [0.0, 1.0, 0.0, 0.0],
    "q_mix": [0.5, 0.5, 0.5, 0.5],
}


@pytest.fixture
def env(tmp_path):
    settings = make_settings(tmp_path)
    app = create_app(settings, run_worker=False)
    container = app.state.container
    info = seed_ready_video(settings, container.db)
    install_fake_models(container, embed_map=EMBED_MAP)
    with TestClient(app) as client:
        yield SimpleNamespace(client=client, settings=settings, container=container, db=container.db, info=info, app=app)


def test_health_and_library(env):
    c = env.client
    r = c.get("/api/health")
    assert r.status_code == 200
    h = r.json()
    for key in ("version", "offline", "asr_ready", "ocr_ready", "embed_ready", "asr_device", "embed_device"):
        assert key in h
    assert h["version"] == "1.0.0" and h["offline"] is True
    assert h["asr_ready"] is True and h["ocr_ready"] is True and h["embed_ready"] is True
    assert h["asr_device"] == "cpu" and h["embed_device"] == "cpu"

    r = c.get("/api/videos")
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) == 1
    v = items[0]
    assert v["id"] == env.info["video_id"] and v["name"] == "测试视频"
    assert v["duration_ms"] == 30000 and v["active_rev"] == "r1"
    assert v["channels"] == ["asr", "ocr"]
    assert v["media_url"] == f"/api/videos/{v['id']}/media"
    assert v["latest_job"]["state"] == "ready" and v["latest_job"]["stage"] == "index"
    assert v["latest_job"]["elapsed_ms"] == 123
    assert v["latest_job"]["warnings"] == [] and v["latest_job"]["retryable"] is False

    assert c.get(f"/api/videos/{v['id']}").status_code == 200
    j = c.get(f"/api/jobs/{v['latest_job']['id']}")
    assert j.status_code == 200 and j.json()["id"] == env.info["job_id"]
    assert j.json()["elapsed_ms"] == 123

    for path in ("/api/videos/nope", "/api/jobs/nope"):
        r = c.get(path)
        assert r.status_code == 404
        assert set(r.json()) == {"code", "message", "retryable"}
        assert r.json()["retryable"] is False


def test_timeline_and_frames(env):
    c = env.client
    vid = env.info["video_id"]
    r = c.get(f"/api/videos/{vid}/timeline")
    assert r.status_code == 200
    t = r.json()
    assert t["rev"] == "r1"
    assert [u["unit_id"] for u in t["utterances"]] == ["a1", "a2"]
    assert t["utterances"][0]["start_ms"] == 1000 and t["utterances"][1]["text"].startswith("训练误差")
    assert len(t["frames"]) == 1
    f = t["frames"][0]
    assert f["frame_id"] == "f1" and f["pts_ms"] == 6000 and f["end_ms"] == 12000
    assert f["ocr_text"].startswith("早停 Early Stopping")
    assert f["image_url"] == f"/api/videos/{vid}/frames/f1?rev=r1"

    r = c.get(f"/api/videos/{vid}/frames/f1", params={"rev": "r1"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/jpeg")
    assert r.content[:2] == b"\xff\xd8"
    # rev is required
    assert c.get(f"/api/videos/{vid}/frames/f1").status_code == 422
    # unknown frame/rev/video
    assert c.get(f"/api/videos/{vid}/frames/f9", params={"rev": "r1"}).status_code == 404
    assert c.get(f"/api/videos/{vid}/frames/f1", params={"rev": "r9"}).status_code == 404
    assert c.get(f"/api/videos/{vid}/timeline", params={"rev": "r9"}).status_code == 404
    assert c.get("/api/videos/nope/timeline").status_code == 404
    # explicit valid rev works
    assert c.get(f"/api/videos/{vid}/timeline", params={"rev": "r1"}).json()["rev"] == "r1"


def test_media_range_requests(env):
    c = env.client
    vid = env.info["video_id"]
    video = env.db.get_video(vid)
    data = (env.settings.data_path / video["source_rel"]).read_bytes()
    size = len(data)

    r = c.get(f"/api/videos/{vid}/media")
    assert r.status_code == 200 and r.content == data
    assert r.headers["accept-ranges"] == "bytes"
    assert int(r.headers["content-length"]) == size
    assert r.headers["content-type"] == "video/mp4"

    r = c.get(f"/api/videos/{vid}/media", headers={"Range": "bytes=0-99"})
    assert r.status_code == 206 and r.content == data[:100]
    assert r.headers["content-range"] == f"bytes 0-99/{size}"
    assert int(r.headers["content-length"]) == 100

    r = c.get(f"/api/videos/{vid}/media", headers={"Range": "bytes=-50"})
    assert r.status_code == 206 and r.content == data[-50:]
    assert r.headers["content-range"] == f"bytes {size - 50}-{size - 1}/{size}"

    r = c.get(f"/api/videos/{vid}/media", headers={"Range": "bytes=100-"})
    assert r.status_code == 206 and r.content == data[100:]

    r = c.get(f"/api/videos/{vid}/media", headers={"Range": f"bytes={size}-"})
    assert r.status_code == 416
    assert r.headers["content-range"] == f"bytes */{size}"
    assert r.json()["code"] == "RANGE_NOT_SATISFIABLE"

    r = c.get(f"/api/videos/{vid}/media", headers={"Range": "bytes=10-5"})
    assert r.status_code == 416

    assert c.get("/api/videos/nope/media").status_code == 404


def test_search_keyword_states_and_threshold(env):
    c = env.client
    vid = env.info["video_id"]
    r = c.post(f"/api/videos/{vid}/search", json={"query": "Early Stopping", "mode": "keyword"})
    assert r.status_code == 200
    res = r.json()
    assert res["rev"] == "r1" and res["mode"] == "keyword"
    assert res["status"] == "weak", "no calibration for this config -> weak even for a high score"
    assert isinstance(res["elapsed_ms"], int) and res["elapsed_ms"] >= 0
    assert len(res["hits"]) == 1
    h = res["hits"][0]
    assert h["source"] == "ocr" and h["unit_id"] == "o1" and h["window_id"] == "w01"
    assert h["anchor_ms"] == 6000 and h["seek_ms"] == 5000
    assert h["frame_id"] == "f1"
    assert h["scores"]["asr"] is None and h["scores"]["ocr"] is None
    assert 0.6 < h["scores"]["final"] < 0.8
    assert h["asr_text"].startswith("我们把一批样本")
    assert h["ocr_text"].startswith("早停 Early Stopping")

    # calibrate keyword threshold -> same query becomes ok
    seed_calibration(env.settings, {"keyword": 0.5, "asr": 0.7, "ocr": 0.7, "fusion": 0.75})
    r = c.post(f"/api/videos/{vid}/search", json={"query": "Early Stopping", "mode": "keyword"})
    assert r.json()["status"] == "ok"

    # absent query -> no lexical overlap -> empty
    r = c.post(f"/api/videos/{vid}/search", json={"query": "校园停车费是多少", "mode": "keyword"})
    assert r.status_code == 200 and r.json()["status"] == "empty" and r.json()["hits"] == []

    # ASR evidence
    r = c.post(f"/api/videos/{vid}/search", json={"query": "训练误差", "mode": "keyword"})
    h = r.json()["hits"][0]
    assert h["source"] == "asr" and h["unit_id"] == "a2" and h["anchor_ms"] == 20000
    assert h["window_id"] == "w03" and h["seek_ms"] == 19000


def test_search_validation_errors(env):
    c = env.client
    vid = env.info["video_id"]
    cases = [
        ({"query": "   "}, 422),
        ({"query": "x" * 201}, 422),
        ({"query": "ok", "top_k": 11}, 422),
        ({"query": "ok", "top_k": 0}, 422),
        ({"query": "ok", "mode": "bogus"}, 422),
        ({}, 422),
    ]
    for body, code in cases:
        r = c.post(f"/api/videos/{vid}/search", json=body)
        assert r.status_code == code, body
        assert r.json()["code"] == "VALIDATION_ERROR"
    r = c.post(f"/api/videos/{vid}/search", json={"query": "ok", "rev": "r9"})
    assert r.status_code == 404 and r.json()["code"] == "REV_NOT_FOUND"
    r = c.post("/api/videos/no-such-video/search", json={"query": "ok"})
    assert r.status_code == 404 and r.json()["code"] == "VIDEO_NOT_FOUND"


def test_search_dense_modes_and_fusion(env):
    c = env.client
    vid = env.info["video_id"]
    seed_calibration(env.settings, {"keyword": 0.5, "asr": 0.7, "ocr": 0.7, "fusion": 0.75})

    # q_ocr: w02 has ONLY the OCR page (a1/a2 midpoints fall outside [6s,18s)),
    # so fusion keeps the single-channel score 1.0; w01 is fused but deduped by o1.
    r = c.post(f"/api/videos/{vid}/search", json={"query": "q_ocr", "mode": "fusion", "top_k": 3})
    assert r.status_code == 200
    res = r.json()
    assert res["status"] == "ok"
    assert len(res["hits"]) == 2, res
    h0, h1 = res["hits"]
    assert h0["source"] == "ocr" and h0["unit_id"] == "o1" and h0["window_id"] == "w02"
    assert h0["anchor_ms"] == 6000 and h0["seek_ms"] == 5000
    assert h0["scores"]["ocr"] == pytest.approx(1.0)
    assert h0["scores"]["asr"] is None
    assert h0["scores"]["final"] == pytest.approx(1.0)
    assert h0["frame_id"] == "f1" and h0["ocr_text"].startswith("早停")
    assert h0["asr_text"] is None  # window w02 contains no ASR unit
    # second hit: single-channel ASR window (no OCR page in w03) -> score unchanged
    assert h1["source"] == "asr" and h1["unit_id"] == "a2" and h1["anchor_ms"] == 20000
    assert h1["scores"]["ocr"] is None and h1["scores"]["asr"] is not None
    assert h1["scores"]["final"] == pytest.approx(h1["scores"]["asr"])
    assert h1["frame_id"] is None and h1["ocr_text"] is None

    # q_mix: w01 contains BOTH channels with equal scores -> 0.8*0.5+0.2*0.5=0.5
    r = c.post(f"/api/videos/{vid}/search", json={"query": "q_mix", "mode": "fusion"})
    res = r.json()
    assert r.status_code == 200 and len(res["hits"]) == 2
    assert res["hits"][0]["unit_id"] == "a2" and res["hits"][0]["anchor_ms"] == 20000
    hm = res["hits"][1]
    assert hm["window_id"] == "w01" and hm["source"] == "asr" and hm["unit_id"] == "a1"
    assert hm["anchor_ms"] == 1000 and hm["seek_ms"] == 0 and hm["frame_id"] == "f1"
    assert hm["scores"]["asr"] == pytest.approx(0.5) and hm["scores"]["ocr"] == pytest.approx(0.5)
    assert hm["scores"]["final"] == pytest.approx(0.8 * 0.5 + 0.2 * 0.5)
    assert hm["asr_text"].startswith("我们把一批样本") and hm["ocr_text"].startswith("早停")

    # ASR-only mode
    r = c.post(f"/api/videos/{vid}/search", json={"query": "q_asr", "mode": "asr"})
    res = r.json()
    assert r.status_code == 200 and res["status"] == "ok"
    assert res["hits"][0]["source"] == "asr" and res["hits"][0]["unit_id"] == "a1"
    assert res["hits"][0]["scores"]["asr"] == pytest.approx(1.0)
    assert res["hits"][0]["scores"]["ocr"] is None
    assert res["hits"][0]["scores"]["final"] == pytest.approx(1.0)
    assert res["hits"][0]["anchor_ms"] == 1000 and res["hits"][0]["seek_ms"] == 0
    # context from the other channel is still shown for the same window
    assert res["hits"][0]["frame_id"] == "f1" and res["hits"][0]["ocr_text"].startswith("早停")
    assert len(res["hits"]) == 2  # w03 a2 0.6396

    # OCR-only mode, weak result (score 0 below threshold but still returned)
    r = c.post(f"/api/videos/{vid}/search", json={"query": "q_asr", "mode": "ocr"})
    res = r.json()
    assert r.status_code == 200 and res["status"] == "weak"
    assert len(res["hits"]) == 1 and res["hits"][0]["source"] == "ocr"
    assert res["hits"][0]["scores"]["ocr"] == pytest.approx(0.0)
    assert res["hits"][0]["scores"]["asr"] is None

    # top_k on keyword mode
    r = c.post(f"/api/videos/{vid}/search", json={"query": "训练", "mode": "keyword", "top_k": 1})
    assert r.status_code == 200 and len(r.json()["hits"]) <= 1


def test_channel_unavailable_and_single_channel_fusion(env):
    c = env.client
    settings, db = env.settings, env.db
    units = [
        {"unit_id": "a1", "kind": "asr", "start_ms": 1000, "end_ms": 3000, "text": "只有语音的内容",
         "norm_text": "只有语音的内容", "frame_id": None, "row_no": 0}
    ]
    vectors = np.asarray([[1.0, 0.0, 0.0, 0.0]], dtype=np.float32)
    info = seed_ready_video(
        settings, db, name="纯口播视频", units=units, frames=[], vectors=vectors,
        row_ids=[{"row": 0, "unit_id": "a1", "chunk": 0}],
    )
    vid = info["video_id"]
    v = c.get(f"/api/videos/{vid}").json()
    assert v["channels"] == ["asr"]
    r = c.post(f"/api/videos/{vid}/search", json={"query": "q_asr", "mode": "ocr"})
    assert r.status_code == 409 and r.json()["code"] == "CHANNEL_UNAVAILABLE"
    r = c.post(f"/api/videos/{vid}/search", json={"query": "q_asr", "mode": "fusion"})
    assert r.status_code == 200
    res = r.json()
    assert res["status"] == "weak"  # no calibration for this config yet
    h = res["hits"][0]
    assert h["source"] == "asr" and h["scores"]["asr"] == pytest.approx(1.0) and h["scores"]["ocr"] is None
    assert h["scores"]["final"] == pytest.approx(1.0)
    # timeline has empty frames for oral-only video
    t = c.get(f"/api/videos/{vid}/timeline").json()
    assert t["frames"] == [] and len(t["utterances"]) == 1


def test_not_ready_and_retry_flow(tmp_path):
    settings = make_settings(tmp_path)
    app = create_app(settings, run_worker=False)
    c = TestClient(app)
    container = app.state.container
    install_fake_models(container)
    db = container.db
    vid = str(uuid.uuid4())
    src = settings.data_path / "videos" / vid / "source.mp4"
    make_tiny_mp4(src, with_audio=True, seconds=1.0)
    db.insert_video(id=vid, name="排队中.mp4", sha256="a" * 64, duration_ms=1000, source_rel=f"videos/{vid}/source.mp4")
    job = db.insert_job(id=str(uuid.uuid4()), video_id=vid, rev="r1", state="queued", stage="probe", config_hash=settings.config_hash)

    v = c.get(f"/api/videos/{vid}").json()
    assert v["active_rev"] is None and v["channels"] == [] and v["latest_job"]["state"] == "queued"
    r = c.post(f"/api/videos/{vid}/search", json={"query": "测试"})
    assert r.status_code == 409 and r.json()["code"] == "NOT_READY"
    r = c.get(f"/api/videos/{vid}/timeline")
    assert r.status_code == 409 and r.json()["code"] == "NOT_READY"
    r = c.post(f"/api/videos/{vid}/retry")
    assert r.status_code == 409 and r.json()["code"] == "ALREADY_PROCESSING"

    # failed job surfaces error_code + error_message + warnings
    db.update_job(job["id"], state="failed", stage="asr", error_code="ASR_FAILED", error_message="语音转写失败：测试", warnings=["no_audio"], retryable=True)
    j = c.get(f"/api/jobs/{job['id']}").json()
    assert j["state"] == "failed" and j["error_code"] == "ASR_FAILED"
    assert j["error_message"] == "语音转写失败：测试" and j["warnings"] == ["no_audio"] and j["retryable"] is True
    assert c.get(f"/api/videos/{vid}").json()["latest_job"]["error_message"].startswith("语音转写")

    r = c.post(f"/api/videos/{vid}/retry")
    assert r.status_code == 202 and r.json()["cache_hit"] is False
    jid2 = r.json()["job_id"]
    assert jid2 != job["id"]
    j2 = c.get(f"/api/jobs/{jid2}").json()
    assert j2["state"] == "queued" and j2["rev"] == "r1" and j2["stage"] == "probe"
    assert c.get(f"/api/videos/{vid}").json()["latest_job"]["id"] == jid2


def test_upload_api_flow(tmp_path):
    settings = make_settings(tmp_path)
    app = create_app(settings, run_worker=False)
    container = app.state.container
    install_fake_models(container)
    with TestClient(app) as c:
        p = make_tiny_mp4(tmp_path / "up.mp4", with_audio=True, seconds=1.0)
        data = p.read_bytes()
        r = c.post("/api/videos", files={"file": ("课堂 视频.mp4", data, "video/mp4")})
        assert r.status_code == 202, r.text
        payload = r.json()
        assert set(payload) == {"video_id", "job_id", "cache_hit"} and payload["cache_hit"] is False
        vid, jid = payload["video_id"], payload["job_id"]
        v = c.get(f"/api/videos/{vid}").json()
        assert v["name"] == "课堂 视频.mp4" and v["duration_ms"] == 1000
        assert v["latest_job"]["state"] == "queued" and v["active_rev"] is None and v["channels"] == []
        assert c.get(f"/api/videos/{vid}/media").status_code == 200
        assert c.get(f"/api/jobs/{jid}").json()["state"] == "queued"
        # duplicate upload while queued -> 200 same job, no new job
        r2 = c.post("/api/videos", files={"file": ("另一个名字.mp4", data, "video/mp4")})
        assert r2.status_code == 200
        assert r2.json()["job_id"] == jid and r2.json()["cache_hit"] is False
        assert c.get(f"/api/videos/{vid}").json()["name"] == "课堂 视频.mp4"
        # retry active -> 409
        assert c.post(f"/api/videos/{vid}/retry").status_code == 409
        # garbage upload -> 415 JSON error
        r3 = c.post("/api/videos", files={"file": ("bad.mp4", b"definitely not a video", "video/mp4")})
        assert r3.status_code == 415
        assert r3.json()["code"] == "UNSUPPORTED_MEDIA" and r3.json()["retryable"] is False
        assert len(c.get("/api/videos").json()["items"]) == 1
        # missing file field -> 422
        r4 = c.post("/api/videos", data={"x": "y"})
        assert r4.status_code == 422 and r4.json()["code"] == "VALIDATION_ERROR"


def test_upload_size_limit(tmp_path):
    settings = make_settings(tmp_path, max_upload_bytes=1024)
    app = create_app(settings, run_worker=False)
    install_fake_models(app.state.container)
    with TestClient(app) as c:
        r = c.post("/api/videos", files={"file": ("big.mp4", b"x" * 4096, "video/mp4")})
        assert r.status_code == 413
        assert r.json()["code"] == "FILE_TOO_LARGE"
        assert c.get("/api/videos").json()["items"] == []


def test_experiments_empty_then_ready(env):
    c = env.client
    r = c.get("/api/experiments/latest")
    assert r.status_code == 200
    e = r.json()
    assert e["state"] == "empty" and e["run_id"] is None and e["created_at"] is None
    assert e["metrics"] == [] and e["trials"] == []

    write_synthetic_report(env.settings, "test_fixture")
    r = c.get("/api/experiments/latest")
    e = r.json()
    assert e["state"] == "ready" and e["run_id"] == "test_fixture"
    assert len(e["metrics"]) == 4 * 6
    groups = {m["group"] for m in e["metrics"]}
    assert groups == {"all", "exact", "paraphrase", "screen", "mixed", "absent"}
    fusion_all = next(m for m in e["metrics"] if m["mode"] == "fusion" and m["group"] == "all")
    assert fusion_all["n_positive"] == 2 and fusion_all["n_absent"] == 1
    assert fusion_all["hit_at_1"] == 1.0 and fusion_all["hit_at_3"] == 1.0
    assert fusion_all["false_accept"] == 0.0 and fusion_all["positive_reject"] == 0.0
    assert fusion_all["median_error_ms"] == 0.0 and fusion_all["missing"] == 0
    assert e["thresholds"]["fusion"] == 0.7 and e["split"] == "test"
    assert e["config"]["split"] == "test" and e["notes"] == ["synthetic test fixture"]
    assert len(e["trials"]) == 4 * 3
    tr = next(t for t in e["trials"] if t["mode"] == "fusion" and t["question_id"] == "q0")
    assert tr["type"] == "exact" and tr["hit1"] is True and tr["top_anchor_ms"] == 2000
    assert tr["intervals_ms"] == [[1000, 5000]] and tr["error_ms"] == 0 and tr["latency_ms"] == 10
    assert tr["hits"][0]["unit_id"] == "a1" and tr["video_alias"] == "demo"


def test_spa_and_openapi_contract(tmp_path):
    settings = make_settings(tmp_path)
    dist = settings.web_dist_path
    (dist / "assets").mkdir(parents=True, exist_ok=True)
    (dist / "index.html").write_text("<!doctype html><div id='app'>TIMESEEK_SPA</div>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")
    app = create_app(settings, run_worker=False)
    with TestClient(app) as c:
        for path in ("/", "/watch/abc", "/experiments"):
            r = c.get(path)
            assert r.status_code == 200 and "TIMESEEK_SPA" in r.text
        assert c.get("/assets/app.js").status_code == 200
        r = c.get("/api/unknown")
        assert r.status_code == 404 and r.json()["code"] == "NOT_FOUND"
        r = c.get("/openapi.json")
        paths = r.json()["paths"]
        expected = [
            ("get", "/api/health"),
            ("post", "/api/videos"),
            ("get", "/api/videos"),
            ("get", "/api/videos/{v}"),
            ("get", "/api/jobs/{j}"),
            ("post", "/api/videos/{v}/retry"),
            ("get", "/api/videos/{v}/media"),
            ("get", "/api/videos/{v}/timeline"),
            ("get", "/api/videos/{v}/frames/{f}"),
            ("post", "/api/videos/{v}/search"),
            ("get", "/api/experiments/latest"),
        ]
        for method, path in expected:
            assert path in paths and method in paths[path], f"missing {method} {path}"
