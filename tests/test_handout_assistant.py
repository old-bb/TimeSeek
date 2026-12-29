# -*- coding: utf-8 -*-
"""Tests for the new extractive handout + local multi-agent review features."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.helpers import (
    install_fake_models,
    make_settings,
    seed_calibration,
    seed_ready_video,
)


@pytest.fixture
def env(tmp_path):
    settings = make_settings(tmp_path)
    app = create_app(settings, run_worker=False)
    container = app.state.container
    info = seed_ready_video(settings, container.db)
    install_fake_models(container, embed_map={"早停 Early Stopping": [0.0, 1.0, 0.0, 0.0]})
    seed_calibration(settings, {"keyword": 0.05, "asr": 0.5, "ocr": 0.5, "fusion": 0.5})
    with TestClient(app) as client:
        yield SimpleNamespace(client=client, settings=settings, container=container, db=container.db, info=info, app=app)


def test_handout_is_extractive_and_downloadable(env):
    c = env.client
    vid = env.info["video_id"]
    r = c.get(f"/api/videos/{vid}/handout")
    assert r.status_code == 200
    h = r.json()
    assert h["title"] == "《测试视频》配套讲义"
    assert "不含生成式改写" in h["disclaimer"]
    assert h["meta"]["n_pages"] == 1 and h["meta"]["n_asr"] == 2
    assert len(h["chapters"]) == 1
    ch = h["chapters"][0]
    assert ch["title"].startswith("早停")
    assert "早停 Early Stopping" in ch["ocr_lines"]
    assert ch["image_url"].endswith("/frames/f1?rev=r1")
    # ASR units do not overlap the only slide page -> shown as loose speech, not lost
    assert len(h["loose_asr"]) == 2
    assert h["loose_asr"][0]["text"].startswith("我们把一批样本")

    # self-contained HTML (base64 keyframe + print styles + attachment headers)
    rh = c.get(f"/api/videos/{vid}/handout/download", params={"format": "html"})
    assert rh.status_code == 200
    assert rh.headers["content-type"].startswith("text/html")
    assert "attachment" in rh.headers["content-disposition"]
    assert "%E9%85%8D%E5%A5%97%E8%AE%B2%E4%B9%89" in rh.headers["content-disposition"]
    html = rh.text
    assert "data:image/jpeg;base64," in html
    assert "编排声明" in html and "不含生成式改写" in html
    assert "@media print" in html

    rm = c.get(f"/api/videos/{vid}/handout/download", params={"format": "md"})
    assert rm.status_code == 200 and rm.text.startswith("# 《测试视频》配套讲义")
    assert "### 老师原话" in rm.text

    rd = c.get(f"/api/videos/{vid}/handout/download", params={"format": "docx"})
    assert rd.status_code == 200
    assert rd.content[:2] == b"PK"
    assert "wordprocessingml" in rd.headers["content-type"]

    assert c.get(f"/api/videos/{vid}/handout/download", params={"format": "pdf"}).status_code == 422
    assert c.get("/api/videos/nope/handout").status_code == 404


def test_qa_panel_is_extractive_and_has_five_local_agents(env):
    c = env.client
    vid = env.info["video_id"]
    r = c.post("/api/assistant/qa", json={"query": "早停 Early Stopping", "video_id": vid, "mode": "fusion"})
    assert r.status_code == 200
    qa = r.json()
    assert qa["mode"] == "qa" and qa["final"]["verdict"] == "pass"
    assert "证据充分" in qa["final"]["verdict_label"]
    assert "《测试视频》" in qa["final"]["answer"] and "早停 Early Stopping" in qa["final"]["answer"]
    assert len(qa["evidence"]) >= 1 and qa["evidence"][0]["evidence_id"] == "E1"
    assert qa["final"]["next_step"]["chapter"] == 1
    assert [a["name"] for a in qa["agents"]] == ["检索员", "课程助教", "事实核查员", "学习规划师", "评议主席"]
    assert qa["student_review"] is None
    assert "不调用外部大模型" in qa["policy"]


def test_qa_student_review_and_abstention(env):
    c = env.client
    vid = env.info["video_id"]
    good = "早停 Early Stopping：耐心值 5；连续 5 轮没有改善就停下来，保留验证表现最好的那个版本（见 00:06 的课件）。"
    r = c.post("/api/assistant/qa", json={"query": "早停 Early Stopping", "video_id": vid, "mode": "fusion", "student_answer": good})
    assert r.status_code == 200
    qa = r.json()
    assert qa["student_review"]["verdict"] == "supported"
    assert qa["student_review"]["has_citation"] is True
    assert qa["final"]["verdict"] == "supported"
    assert qa["agents"][2]["name"] == "事实核查员" and qa["agents"][2]["tone"] == "good"

    bad = "早停就是把所有数据都丢掉，然后随机选一个模型。"
    r2 = c.post("/api/assistant/qa", json={"query": "早停 Early Stopping", "video_id": vid, "mode": "fusion", "student_answer": bad})
    qa2 = r2.json()
    assert qa2["student_review"]["verdict"] in ("partial", "unsupported")
    assert qa2["final"]["tone"] in ("warn", "bad")
    assert qa2["student_review"]["has_citation"] is False

    # no evidence -> panel refuses to assert an answer (does not fabricate)
    r3 = c.post("/api/assistant/qa", json={"query": "火星天气怎么样", "video_id": vid, "mode": "keyword"})
    assert r3.status_code == 200
    qa3 = r3.json()
    assert qa3["final"]["verdict"] == "reject"
    assert "不乱猜" in qa3["final"]["answer"]
    assert "拒答" in qa3["final"]["verdict_label"]

    assert c.post("/api/assistant/qa", json={"query": "  "}).status_code == 422
    assert c.post("/api/assistant/qa", json={"query": "x", "video_id": "nope"}).status_code == 404


def test_study_plan_is_grounded_and_covers_all_chapters(env):
    c = env.client
    vid = env.info["video_id"]
    r = c.post("/api/assistant/plan", json={"video_id": vid, "days": 3, "minutes_per_day": 10, "goal": "期末速成"})
    assert r.status_code == 200
    pl = r.json()
    assert pl["mode"] == "plan" and pl["final"]["chapters"] == 1
    assert pl["final"]["budget_minutes"] == 30
    assert [d["kind"] for d in pl["schedule"]] == ["study", "review", "review"]
    assert pl["schedule"][0]["tasks"][0]["chapter"] == 1
    assert "00:06–00:12" in pl["schedule"][0]["tasks"][0]["time_range"]
    assert pl["schedule"][0]["tasks"][0]["est_minutes"] >= 3
    assert [a["name"] for a in pl["agents"]] == ["学习规划师", "课程助教", "事实核查员", "督学教练", "评议主席"]
    assert pl["final"]["verdict"] == "feasible"
    assert "不是教师官方安排" in " ".join(pl["caveats"])

    assert c.post("/api/assistant/plan", json={"video_id": vid, "days": 99, "minutes_per_day": 10}).status_code == 422
    assert c.post("/api/assistant/plan", json={"video_id": "nope", "days": 1, "minutes_per_day": 10}).status_code == 404
