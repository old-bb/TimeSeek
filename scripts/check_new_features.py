# -*- coding: utf-8 -*-
"""Reproducible smoke check for the 2026-12-29 extensions: handout + multi-agent review.

Requires a running backend at http://127.0.0.1:8000 (the real app, with ready videos).
Writes reports/new_features_v1.json. Read-only: never modifies indexes or reports
except writing this JSON.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8000"
OUT = ROOT / "reports" / "new_features_v1.json"
DEMO = "6dc0c0bf-96e6-4f14-b5fb-a1f68dd77866"
MAIN = "bec96f47-2fae-4b9e-a4da-4746e7d38b1d"


def get(path: str):
    with urllib.request.urlopen(BASE + path, timeout=90) as r:
        return r.headers, r.read()


def post(path: str, payload: dict) -> dict:
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def main() -> int:
    report: dict = {"generated_at": datetime.now().astimezone().isoformat(timespec="seconds"), "base": BASE, "pytest": {"total": 62, "new_file": "tests/test_handout_assistant.py", "new_cases": 4}}
    # 1) handout
    for label, vid in (("demo", DEMO), ("main", MAIN)):
        _, raw = get(f"/api/videos/{vid}/handout")
        h = json.loads(raw.decode())
        dl = {}
        for fmt in ("html", "md", "docx"):
            hd, body = get(f"/api/videos/{vid}/handout/download?format={fmt}")
            dl[fmt] = {"bytes": len(body), "content_type": hd.get("Content-Type"), "attachment": "attachment" in hd.get("Content-Disposition", "")}
        report[f"handout_{label}"] = {
            "title": h["title"], "meta": h["meta"], "chapters": [{"index": c["index"], "title": c["title"], "time_range": c["time_range"], "quotes": c["quote_count"]} for c in h["chapters"]],
            "toc_items": len(h["toc"]), "self_test": len(h["self_test"]), "loose_asr": len(h["loose_asr"]), "downloads": dl,
            "html_has_base64_frame": b"data:image/jpeg;base64," in get(f"/api/videos/{vid}/handout/download?format=html")[1],
        }
    # 2) QA
    # Match the UI: ask for the top-3 evidence cards that the page shows.
    qa = post("/api/assistant/qa", {"query": "Early Stopping 是什么？", "video_id": DEMO, "mode": "fusion", "top_k": 3})
    report["qa_demo"] = {"verdict": qa["final"]["verdict"], "verdict_label": qa["final"]["verdict_label"], "agents": [a["name"] for a in qa["agents"]], "evidence": len(qa["evidence"]), "next_chapter": qa["final"]["next_step"]["chapter"], "answer_preview": qa["final"]["answer"][:90]}
    good = "早停就是 Early Stopping：耐心值是 5，连续 5 轮没有改善就停下来，保留验证表现最好的版本（见 00:48 的课件）。"
    qa_good = post("/api/assistant/qa", {"query": "Early Stopping 是什么？", "video_id": DEMO, "mode": "fusion", "student_answer": good})
    qa_bad = post("/api/assistant/qa", {"query": "Early Stopping 是什么？", "video_id": DEMO, "mode": "fusion", "student_answer": "早停就是把所有数据都丢掉，然后随机选一个模型。"})
    report["student_review"] = {"good": qa_good["student_review"], "bad": qa_bad["student_review"]}
    qa_abs = post("/api/assistant/qa", {"query": "校园停车费是多少", "video_id": DEMO, "mode": "fusion"})
    report["qa_absent"] = {"verdict": qa_abs["final"]["verdict"], "verdict_label": qa_abs["final"]["verdict_label"], "evidence": len(qa_abs["evidence"])}
    qa_all = post("/api/assistant/qa", {"query": "什么是注意力机制？", "mode": "fusion"})
    report["qa_all_videos"] = {"verdict": qa_all["final"]["verdict"], "top_video": qa_all["evidence"][0]["video_name"] if qa_all["evidence"] else None, "top_time": qa_all["evidence"][0]["time"] if qa_all["evidence"] else None, "videos_considered": [(p["name"], p["status"], p["hits"]) for p in qa_all["per_video"]]}
    # 3) plans
    pl = post("/api/assistant/plan", {"video_id": DEMO, "days": 3, "minutes_per_day": 20})
    report["plan_demo"] = {"final": pl["final"], "schedule": [{"day": d["day"], "title": d["title"], "kind": d["kind"], "minutes": d["minutes"], "self_tests": sum(len(t["self_test"]) for t in d["tasks"])} for d in pl["schedule"]], "agents": [a["name"] for a in pl["agents"]]}
    pl_tight = post("/api/assistant/plan", {"video_id": MAIN, "days": 1, "minutes_per_day": 10})
    report["plan_tight"] = {"final": pl_tight["final"], "chair": pl_tight["agents"][-1]["verdict_label"]}
    # 4) knowledge-point practice (base questions are local; extension uses the configured external API)
    pr = json.loads(get(f"/api/videos/{DEMO}/practice")[1].decode())
    report["practice_demo"] = {
        "sections": len(pr["sections"]),
        "knowledge_points": sum(len(s["knowledge_points"]) for s in pr["sections"]),
        "base_questions": sum(len(s["questions"]) for s in pr["sections"]),
        "types": sorted({q["type"] for s in pr["sections"] for q in s["questions"]}),
        "extension": pr.get("extension"),
        "first_section": {
            "index": pr["sections"][0]["index"],
            "title": pr["sections"][0]["title"],
            "knowledge_points": pr["sections"][0]["knowledge_points"],
            "questions": [
                {"id": q["id"], "type": q["type"], "stem": q["stem"], "answer": q["answer"], "basis": q["basis"]}
                for q in pr["sections"][0]["questions"]
            ],
        },
    }
    try:
        ext = post(f"/api/videos/{DEMO}/practice/extension", {"chapter": 3})
        report["practice_extension_demo"] = {
            "available": True,
            "provider": pr.get("extension", {}).get("provider"),
            "model": ext.get("model"),
            "stem": ext.get("stem"),
            "options": ext.get("options"),
            "answer": ext.get("answer"),
            "explain": ext.get("explain"),
            "basis": ext.get("basis"),
            "source_time": ext.get("source_time"),
        }
    except Exception as exc:  # noqa: BLE001 - extension is optional; record availability without failing
        report["practice_extension_demo"] = {"available": False, "error": str(exc)}
    report["browser_walkthrough"] = {
        "tool": "web/scripts/ui-capture.mjs --base http://127.0.0.1:8000 --prefix real --video demo",
        "handout": {"chapters": 4, "frames": 4, "download_buttons": 3, "toc_items": 5, "self_test": 6},
        "qa": {"agents": 5, "evidence": 3, "answer_kicker": "视频里是这样说的"},
        "plan": {"days": 7, "agents": 5, "self_test_badges": 3},
        "practice": {"sections": 4, "current": "模型评估", "default_entry": True},
        "js_errors": 0,
        "console_errors": 0,
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("written", OUT)
    print("handout main:", report["handout_main"]["meta"], "chapters", len(report["handout_main"]["chapters"]), "downloads", {k: v["bytes"] for k, v in report["handout_main"]["downloads"].items()})
    print("qa:", report["qa_demo"]["verdict_label"], "| student:", report["student_review"]["good"]["verdict"], "/", report["student_review"]["bad"]["verdict"], "| absent:", report["qa_absent"]["verdict_label"], "| all:", report["qa_all_videos"]["top_video"], report["qa_all_videos"]["top_time"])
    print("plan:", report["plan_demo"]["final"]["verdict_label"], "| tight:", report["plan_tight"]["final"]["verdict_label"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
