# -*- coding: utf-8 -*-
from __future__ import annotations

import json

import numpy as np
import pytest

from app.config import MODES
from app.container import ServiceContainer
from app.errors import AppError
from app.services.evaluation import (
    build_metric_rows,
    calibrate_thresholds,
    distance_to_intervals,
    in_intervals,
    percentile,
    run_calibration,
    run_frozen_test,
)
from app.services.reports import latest_experiment, list_runs
from app.services.search import load_calibration
from tests.helpers import install_fake_models, make_settings, seed_ready_video, write_synthetic_report

EMBED = {
    "qone": [1.0, 0.0, 0.0, 0.0],
    "qtwo": [0.0, 1.0, 0.0, 0.0],
    "qthree": [0.5, 0.5, 0.5, 0.5],
    "qfour": [0.0, 0.0, 0.0, 1.0],
}


def _pred(qid, mode, qtype, hit1, hit3, status, top, error, latency, intervals=None, anchor=None):
    return {
        "question_id": qid, "video": "demo", "video_alias": "demo", "type": qtype, "query": "x",
        "intervals_ms": intervals if intervals is not None else ([] if qtype == "absent" else [[0, 1000]]),
        "split": "test", "video_id": "v", "rev": "r1", "mode": mode, "status": status,
        "latency_ms": latency, "top_score": top, "top_anchor_ms": anchor if anchor is not None else (None if top is None else 100),
        "hit1": hit1, "hit3": hit3, "error_ms": error, "hits": [],
    }


def test_percentile_and_distance_boundaries():
    assert percentile([], 95) is None
    assert percentile([10], 95) == 10
    assert percentile([10, 20, 30, 40, 50], 95) == pytest.approx(48.0)
    assert percentile([0, 100], 50) == pytest.approx(50.0)

    # right-open intervals: anchor at right boundary is NOT a hit, error distance is 0
    assert in_intervals(1000, [[1000, 2000]]) is True
    assert in_intervals(1999, [[1000, 2000]]) is True
    assert in_intervals(2000, [[1000, 2000]]) is False
    assert in_intervals(None, [[1000, 2000]]) is False
    assert distance_to_intervals(2000, [[1000, 2000]]) == 0
    assert distance_to_intervals(500, [[1000, 2000]]) == 500
    assert distance_to_intervals(2500, [[1000, 2000]]) == 500
    assert distance_to_intervals(1500, [[1000, 2000]]) == 0
    assert distance_to_intervals(3000, [[1000, 2000], [4000, 5000]]) == 1000
    assert distance_to_intervals(None, [[1000, 2000]]) is None


def test_build_metric_rows_from_known_predictions():
    preds = [
        _pred("p1", "fusion", "exact", True, True, "ok", 0.9, 0, 10, [[1000, 2000]], 1500),
        _pred("p2", "fusion", "exact", False, True, "ok", 0.8, 100, 20, [[1000, 2000]], 2100),
        _pred("p3", "fusion", "screen", False, False, "empty", None, None, 30, [[3000, 4000]]),
        _pred("n1", "fusion", "absent", None, None, "weak", 0.4, None, 40),
        _pred("n2", "fusion", "absent", None, None, "ok", 0.8, None, 50),
    ]
    rows = build_metric_rows(preds, modes=("fusion",), groups=("all", "exact", "screen", "absent", "mixed"))
    allm = next(r for r in rows if r["group"] == "all")
    assert allm["n_positive"] == 3 and allm["n_absent"] == 2
    assert allm["hit_at_1"] == pytest.approx(1 / 3)
    assert allm["hit_at_3"] == pytest.approx(2 / 3)
    assert allm["false_accept"] == pytest.approx(1 / 2)
    assert allm["positive_reject"] == pytest.approx(1 / 3)
    assert allm["median_error_ms"] == pytest.approx(50.0)  # errors 0 and 100 among returned positives
    assert allm["missing"] == 1
    assert allm["median_ms"] == pytest.approx(30.0)
    assert allm["p95_ms"] == pytest.approx(48.0)

    exact = next(r for r in rows if r["group"] == "exact")
    assert exact["n_positive"] == 2 and exact["n_absent"] == 0
    assert exact["hit_at_1"] == pytest.approx(0.5) and exact["hit_at_3"] == pytest.approx(1.0)
    assert exact["false_accept"] is None
    assert exact["positive_reject"] == 0.0
    assert exact["median_error_ms"] == pytest.approx(50.0)

    absent = next(r for r in rows if r["group"] == "absent")
    assert absent["n_positive"] == 0 and absent["n_absent"] == 2
    assert absent["hit_at_1"] is None and absent["hit_at_3"] is None and absent["positive_reject"] is None
    assert absent["false_accept"] == pytest.approx(0.5)
    assert absent["median_error_ms"] is None and absent["missing"] == 0

    mixed = next(r for r in rows if r["group"] == "mixed")
    assert mixed["n_positive"] == 0 and mixed["hit_at_1"] is None and mixed["median_ms"] is None


def test_calibration_choice_and_ties():
    preds = []
    # fusion: p1 .9 hit, p2 .8 hit, p3 .7 miss; absent n1 .75, n2 None -> best threshold .8
    for qid, typ, top, hit1 in [("p1", "exact", 0.9, True), ("p2", "exact", 0.8, True), ("p3", "exact", 0.7, False), ("n1", "absent", 0.75, None), ("n2", "absent", None, None)]:
        preds.append(_pred(qid, "fusion", typ, hit1, hit1, "weak", top, None, 5))
    # keyword: only positives, no absent -> null
    for qid in ("p1", "p2"):
        preds.append(_pred(qid, "keyword", "exact", True, True, "weak", 0.5, 0, 5))
    cal = calibrate_thresholds(preds)
    assert cal["thresholds"]["fusion"] == pytest.approx(0.8)
    info = cal["modes"]["fusion"]
    assert info["objective"] == pytest.approx((2 / 3 + 1.0) / 2)
    assert info["positive_ok"] == pytest.approx(2 / 3) and info["negative_ok"] == pytest.approx(1.0)
    assert cal["thresholds"]["keyword"] is None
    assert cal["thresholds"]["asr"] is None and cal["thresholds"]["ocr"] is None

    # tie -> higher threshold. With only boundary candidates the highest extra band wins by rule.
    tie = []
    for qid, typ, top, hit1 in [("p1", "exact", 0.8, True), ("p2", "exact", 0.5, False), ("n1", "absent", 0.8, None), ("n2", "absent", None, None)]:
        tie.append(_pred(qid, "fusion", typ, hit1, hit1, "weak", top, None, 5))
    cal_tie = calibrate_thresholds(tie)
    objs = {c["threshold"]: c["objective"] for c in cal_tie["modes"]["fusion"]["candidates"]}
    assert objs[0.5] == pytest.approx(objs[0.8])
    assert cal_tie["thresholds"]["fusion"] == pytest.approx(0.801), "tie must choose the higher threshold"


def _write_questions(path):
    rows = [
        {"id": "qd1", "video": "demo", "split": "dev", "type": "exact", "query": "qone", "intervals_ms": [[0, 5000]]},
        {"id": "qd2", "video": "demo", "split": "dev", "type": "screen", "query": "qtwo", "intervals_ms": [[5000, 12000]]},
        {"id": "qd3", "video": "demo", "split": "dev", "type": "absent", "query": "qfour", "intervals_ms": []},
        {"id": "qt1", "video": "demo", "split": "test", "type": "exact", "query": "qone", "intervals_ms": [[0, 5000]]},
        {"id": "qt2", "video": "demo", "split": "test", "type": "screen", "query": "qtwo", "intervals_ms": [[5000, 12000]]},
        {"id": "qt3", "video": "demo", "split": "test", "type": "mixed", "query": "qthree", "intervals_ms": [[18000, 24000]]},
        {"id": "qt4", "video": "demo", "split": "test", "type": "absent", "query": "qfour", "intervals_ms": []},
    ]
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    return path


def test_calibrate_and_frozen_test_end_to_end(tmp_path):
    settings = make_settings(tmp_path)
    container = ServiceContainer(settings, run_worker=False)
    vid = seed_ready_video(settings, container.db)["video_id"]
    install_fake_models(container, embed_map=EMBED)
    (settings.data_path / "videos.json").write_text(
        json.dumps({"updated_at": "2026-12-22T00:00:00+00:00", "videos": {"demo": {"video_id": vid, "rev": "r1"}}}, ensure_ascii=False),
        encoding="utf-8",
    )
    qpath = _write_questions(tmp_path / "questions.jsonl")
    vpath = settings.data_path / "videos.json"

    cal = run_calibration(settings, container.search, container.db, questions_path=qpath, videos_path=vpath)
    assert cal["n_dev"] == 3 and cal["n_positive"] == 2 and cal["n_absent"] == 1
    assert cal["thresholds"]["fusion"] == pytest.approx(0.8)
    assert cal["thresholds"]["keyword"] is None
    dev_preds = cal.pop("dev_predictions")
    assert len(dev_preds) == 4 * 3
    (settings.reports_path / "calibration.json").write_text(json.dumps(cal, ensure_ascii=False, indent=2), encoding="utf-8")

    # frozen test
    result = run_frozen_test(settings, container.search, container.db, questions_path=qpath, videos_path=vpath, reports_dir=settings.reports_path, repeats=3)
    run_id = result["run_id"]
    out_dir = settings.reports_path / run_id
    for name in ("summary.json", "predictions.jsonl", "config.json"):
        assert (out_dir / name).exists(), name
    preds = [json.loads(l) for l in (out_dir / "predictions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(preds) == 4 * 4
    assert {p["mode"] for p in preds} == set(MODES)
    assert all(p["latency_ms"] >= 0 for p in preds)
    # thresholds actually applied on the online path
    p_ocr = next(p for p in preds if p["mode"] == "fusion" and p["question_id"] == "qt2")
    assert p_ocr["status"] == "ok" and p_ocr["hit1"] is True and p_ocr["top_anchor_ms"] == 6000
    p_abs = next(p for p in preds if p["mode"] == "fusion" and p["question_id"] == "qt4")
    assert p_abs["status"] == "weak" and p_abs["hit1"] is None and p_abs["top_score"] == pytest.approx(0.0)

    summary = result["summary"]
    metrics = summary["metrics"]
    assert len(metrics) == 4 * 6
    fusion_all = next(m for m in metrics if m["mode"] == "fusion" and m["group"] == "all")
    assert fusion_all["n_positive"] == 3 and fusion_all["n_absent"] == 1
    assert fusion_all["hit_at_1"] == pytest.approx(1.0) and fusion_all["hit_at_3"] == pytest.approx(1.0)
    assert fusion_all["false_accept"] == pytest.approx(0.0) and fusion_all["positive_reject"] == pytest.approx(0.0)
    assert fusion_all["median_error_ms"] == pytest.approx(0.0) and fusion_all["missing"] == 0
    assert fusion_all["median_ms"] is not None and fusion_all["p95_ms"] is not None
    asr_all = next(m for m in metrics if m["mode"] == "asr" and m["group"] == "all")
    assert asr_all["hit_at_1"] == pytest.approx(2 / 3)
    kw_all = next(m for m in metrics if m["mode"] == "keyword" and m["group"] == "all")
    assert kw_all["hit_at_1"] == pytest.approx(0.0)  # no lexical overlap for these synthetic queries

    # the API-facing loader sees the same run
    exp = latest_experiment(settings)
    assert exp["state"] == "ready" and exp["run_id"] == run_id
    assert exp["thresholds"] == summary["thresholds"]
    assert len(exp["trials"]) == 16 and len(exp["metrics"]) == 24
    assert exp["config"]["run_id"] == run_id and exp["split"] == "test"


def test_frozen_requires_matching_calibration(tmp_path):
    settings = make_settings(tmp_path)
    container = ServiceContainer(settings, run_worker=False)
    vid = seed_ready_video(settings, container.db)["video_id"]
    install_fake_models(container, embed_map=EMBED)
    qpath = _write_questions(tmp_path / "questions.jsonl")
    vpath = settings.data_path / "videos.json"
    vpath.write_text(json.dumps({"videos": {"demo": {"video_id": vid, "rev": "r1"}}}), encoding="utf-8")
    with pytest.raises(AppError) as ei:
        run_frozen_test(settings, container.search, container.db, questions_path=qpath, videos_path=vpath, reports_dir=settings.reports_path)
    assert ei.value.code == "NOT_CALIBRATED"

    settings.reports_path.mkdir(parents=True, exist_ok=True)
    (settings.reports_path / "calibration.json").write_text(
        json.dumps({"config_hash": "stalehash", "thresholds": {m: 0.5 for m in MODES}}), encoding="utf-8"
    )
    with pytest.raises(AppError) as ei:
        run_frozen_test(settings, container.search, container.db, questions_path=qpath, videos_path=vpath, reports_dir=settings.reports_path)
    assert ei.value.code == "CALIBRATION_VERSION_MISMATCH"

    # calibration for a different config must not leak thresholds into online search
    r = container.search.search(vid, "qtwo", "fusion")
    assert r["status"] == "weak", "mismatched calibration -> uncalibrated -> weak"


def test_latest_experiment_prefers_newest_complete_run(tmp_path):
    settings = make_settings(tmp_path)
    write_synthetic_report(settings, "run_a")
    write_synthetic_report(settings, "run_b")
    # incomplete dir is ignored
    (settings.reports_path / "run_c").mkdir(parents=True)
    (settings.reports_path / "run_c" / "summary.json").write_text("{}", encoding="utf-8")
    runs = list_runs(settings.reports_path)
    assert [r["summary"]["run_id"] for r in runs] == ["run_b", "run_a"]
    exp = latest_experiment(settings)
    assert exp["state"] == "ready" and exp["run_id"] == "run_b"
    assert load_calibration(settings.reports_path) is None
