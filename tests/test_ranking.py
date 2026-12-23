# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from app.services import rank
from app.services.rank import rank_fixture, select_hits

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "docs" / "handoff" / "ranking_cases.json").read_text(encoding="utf-8"))


def _reference(case):
    """Verbatim reference logic from the handoff check_ranking.py (independent check)."""
    candidates = []
    for w in case["windows"]:
        channels = []
        for kind in ("asr", "ocr"):
            if w.get(kind) is not None:
                uid, start, score = w[kind]
                channels.append((float(score), start, kind, uid))
        if not channels:
            continue
        channels.sort(key=lambda t: (-t[0], t[1], t[2], t[3]))
        score, start, kind, uid = channels[0]
        if len(channels) == 2:
            score = 0.8 * score + 0.2 * channels[1][0]
        anchor = start if kind == "asr" else max(start, w["start_ms"])
        candidates.append((score, anchor, w["start_ms"], uid, kind))
    candidates.sort(key=lambda t: (-t[0], t[1], t[2], t[3]))
    kept = []
    for score, anchor, _, uid, kind in candidates:
        if any(h["unit_id"] == uid or abs(h["anchor_ms"] - anchor) < 8000 for h in kept):
            continue
        kept.append(dict(unit_id=uid, source=kind, anchor_ms=anchor, seek_ms=max(0, anchor - 1000), final=score))
        if len(kept) == case["top_k"]:
            break
    threshold = case["threshold"]
    status = "empty" if not kept else ("ok" if threshold is not None and kept[0]["final"] >= threshold else "weak")
    return dict(status=status, hits=kept)


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_reference_cases(case):
    got = rank_fixture(case["input"])
    exp = _reference(case["input"])
    assert got["status"] == exp["status"]
    assert len(got["hits"]) == len(exp["hits"])
    for g, e in zip(got["hits"], exp["hits"]):
        assert g["unit_id"] == e["unit_id"]
        assert g["source"] == e["source"]
        assert g["anchor_ms"] == e["anchor_ms"]
        assert g["seek_ms"] == e["seek_ms"]
        assert abs(g["final"] - e["final"]) < 1e-9


def test_handoff_script_passes():
    """The exact reference script from the handoff package must report 10/10 for our module."""
    script = ROOT / "docs" / "handoff" / "check_ranking.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--module", "app.services.rank"],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "10/10 passed" in proc.stdout
    assert "FAIL" not in proc.stdout


def test_t03_fusion_score_and_seek():
    case = {
        "threshold": 0.7,
        "windows": [{"start_ms": 42000, "end_ms": 54000, "asr": ["a3", 46500, 0.42], "ocr": ["o3", 46000, 0.92]}],
        "top_k": 3,
    }
    out = rank_fixture(case)
    assert out["status"] == "ok"
    hit = out["hits"][0]
    assert hit["source"] == "ocr" and hit["unit_id"] == "o3"
    assert abs(hit["final"] - (0.8 * 0.92 + 0.2 * 0.42)) < 1e-6
    assert hit["anchor_ms"] == 46000 and hit["seek_ms"] == 45000


def _win(start, **kw):
    base = {"window_id": f"w{start}", "start_ms": start, "end_ms": start + 12000, "asr": None, "ocr": None}
    base.update(kw)
    return base


def test_t02_same_page_only_once():
    w = {"window_id": "w01", "start_ms": 42000, "end_ms": 54000, "asr": None, "ocr": {"unit_id": "o3", "start_ms": 46000, "score": 0.9}}
    windows = [w, {**w, "window_id": "w02", "start_ms": 48000, "end_ms": 60000}]
    status, kept = select_hits(windows, top_k=3, threshold=0.7)
    assert len(kept) == 1 and kept[0]["unit_id"] == "o3"


def test_t04_dedup_boundary_7999_vs_8000():
    windows = [
        _win(0, asr={"unit_id": "a", "start_ms": 4500, "score": 0.9}),
        _win(6000, asr={"unit_id": "b", "start_ms": 12499, "score": 0.85}),
        _win(12000, asr={"unit_id": "c", "start_ms": 12500, "score": 0.8}),
    ]
    _, kept = select_hits(windows, top_k=3, threshold=0.7)
    assert [k["unit_id"] for k in kept] == ["a", "c"]  # b is 7999ms from a -> skipped; c is 8000ms -> kept
    windows2 = [
        _win(0, asr={"unit_id": "a", "start_ms": 4500, "score": 0.9}),
        _win(6000, asr={"unit_id": "c", "start_ms": 12500, "score": 0.8}),
    ]
    _, kept2 = select_hits(windows2, top_k=3, threshold=0.7)
    assert [k["unit_id"] for k in kept2] == ["a", "c"]


def test_t05_single_channel_and_empty_and_threshold():
    # single channel 0.64, threshold 0.70 -> original score, weak
    status, kept = select_hits([_win(18000, asr={"unit_id": "a", "start_ms": 20000, "score": 0.64})], top_k=3, threshold=0.70)
    assert status == "weak" and kept[0]["final"] == pytest.approx(0.64)
    # fusion with only one channel keeps that channel's score unchanged
    status, kept = select_hits([_win(0, asr=None, ocr={"unit_id": "o", "start_ms": 1000, "score": 0.64})], top_k=3, threshold=0.70)
    assert status == "weak" and kept[0]["final"] == pytest.approx(0.64)
    # both empty -> empty
    status, kept = select_hits([_win(0)], top_k=3, threshold=0.70)
    assert status == "empty" and kept == []
    # uncalibrated -> weak even for high score
    status, _ = select_hits([_win(0, ocr={"unit_id": "p", "start_ms": 1500, "score": 0.99})], top_k=3, threshold=None)
    assert status == "weak"
    # exactly at threshold -> ok
    status, _ = select_hits([_win(0, asr={"unit_id": "a", "start_ms": 0, "score": 0.7})], top_k=3, threshold=0.7)
    assert status == "ok"


def test_t06_preroll_floor():
    status, kept = select_hits([_win(0, asr={"unit_id": "a", "start_ms": 500, "score": 0.9})], top_k=3, threshold=0.7)
    assert kept[0]["seek_ms"] == 0
    assert kept[0]["anchor_ms"] == 500


def test_ocr_anchor_not_before_window_start():
    # page shown from 16s; window starts at 18s -> anchor is the visible start, 18s
    _, kept = select_hits([_win(18000, ocr={"unit_id": "o4", "start_ms": 16000, "score": 0.75})], top_k=3, threshold=0.7)
    assert kept[0]["anchor_ms"] == 18000 and kept[0]["seek_ms"] == 17000


def test_tie_break_asr_first_and_early_anchor():
    _, kept = select_hits(
        [_win(0, asr={"unit_id": "b", "start_ms": 400, "score": 0.75}, ocr={"unit_id": "a", "start_ms": 400, "score": 0.75})],
        top_k=3, threshold=0.7,
    )
    assert kept[0]["unit_id"] == "b" and kept[0]["source"] == "asr"
    # same score, different start (>= dedup distance) -> earlier start first
    _, kept = select_hits(
        [
            _win(0, asr={"unit_id": "late", "start_ms": 12000, "score": 0.8}),
            _win(0, asr={"unit_id": "early", "start_ms": 1000, "score": 0.8}),
        ],
        top_k=3, threshold=0.7,
    )
    assert [k["unit_id"] for k in kept] == ["early", "late"]


def test_top_k_and_order():
    windows = [
        _win(0, asr={"unit_id": "a1", "start_ms": 1000, "score": 0.50}),
        _win(0, asr={"unit_id": "a2", "start_ms": 25000, "score": 0.90}),
        _win(0, asr={"unit_id": "a3", "start_ms": 50000, "score": 0.70}),
    ]
    _, kept = select_hits(windows, top_k=2, threshold=0.6)
    assert [k["unit_id"] for k in kept] == ["a2", "a3"]
    _, allkept = select_hits(windows, top_k=3, threshold=0.6)
    assert [k["unit_id"] for k in allkept] == ["a2", "a3", "a1"]
    assert allkept[0]["seek_ms"] == 24000
    assert abs(allkept[0]["final"] - 0.9) < 1e-12


def test_strong_weight_parameter():
    windows = [_win(42000, asr={"unit_id": "a", "start_ms": 46500, "score": 0.42}, ocr={"unit_id": "o", "start_ms": 46000, "score": 0.92})]
    _, kept = select_hits(windows, top_k=1, threshold=None, strong_weight=0.5)
    assert kept[0]["final"] == pytest.approx(0.5 * 0.92 + 0.5 * 0.42)
