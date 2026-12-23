# -*- coding: utf-8 -*-
from __future__ import annotations

from app.services.align import assign_window_units, build_units, build_windows, split_long_asr_segments
from app.services.text import compact_text, jaccard_score, normalize_text, query_gram_set


def test_t01_windows_exact():
    ws = build_windows(90000, 12000, 6000)
    assert len(ws) == 14, "T01: 90000ms/12000/6000 -> 14 windows"
    assert ws[0] == {"window_id": "w01", "start_ms": 0, "end_ms": 12000}
    assert ws[-1] == {"window_id": "w14", "start_ms": 78000, "end_ms": 90000}
    assert all(w["end_ms"] <= 90000 for w in ws)
    assert all(w["end_ms"] > w["start_ms"] for w in ws)
    assert [w["start_ms"] for w in ws] == list(range(0, 78001, 6000))


def test_windows_other_durations():
    assert build_windows(5000, 12000, 6000) == [{"window_id": "w01", "start_ms": 0, "end_ms": 5000}]
    ws = build_windows(30000, 12000, 6000)
    assert [(w["start_ms"], w["end_ms"]) for w in ws] == [(0, 12000), (6000, 18000), (12000, 24000), (18000, 30000)]
    assert build_windows(0) == []


def _seg(start, end, text, words=None):
    return {"start_ms": start, "end_ms": end, "text": text, "words": words or []}


def test_split_long_asr_segments_uses_word_times():
    words = [{"word": f"词{i}", "start_ms": i * 1000, "end_ms": (i + 1) * 1000} for i in range(15)]
    seg = _seg(0, 15000, "".join(w["word"] for w in words), words)
    out = split_long_asr_segments([seg], max_seg_ms=10000)
    assert len(out) >= 2
    assert all(s["end_ms"] - s["start_ms"] <= 10000 for s in out)
    assert all(out[i]["end_ms"] <= out[i + 1]["start_ms"] + 1000 for i in range(len(out) - 1))
    joined = "".join(s["text"] for s in out)
    assert joined == "".join(w["word"] for w in words)


def test_split_keeps_short_and_wordless_segments():
    short = _seg(0, 3000, "短句", [{"word": "短", "start_ms": 0, "end_ms": 1000}])
    long_no_words = _seg(3000, 20000, "没有词时间的长句")
    out = split_long_asr_segments([long_no_words, short], max_seg_ms=10000)
    assert len(out) == 2
    assert out[0]["start_ms"] == 0 and out[0]["text"] == "短句"
    assert out[1]["start_ms"] == 3000 and out[1]["end_ms"] == 20000


def test_build_units_ids_and_empty_skipped():
    asr = [_seg(1000, 3000, "第一句"), _seg(3000, 4000, "   "), _seg(21000, 24000, "第二句")]
    frames = [
        {"frame_id": "f1", "pts_ms": 6000, "end_ms": 12000, "text": "早停 Early Stopping", "norm_text": normalize_text("早停 Early Stopping")},
        {"frame_id": "f2", "pts_ms": 12000, "end_ms": 16000, "text": None, "norm_text": ""},
        {"frame_id": "f3", "pts_ms": 16000, "end_ms": 21000, "text": "耐心值 5", "norm_text": normalize_text("耐心值 5")},
    ]
    units = build_units(asr, frames)
    assert [u["unit_id"] for u in units] == ["a1", "a2", "o1", "o2"]
    assert [u["kind"] for u in units] == ["asr", "asr", "ocr", "ocr"]
    assert units[2]["frame_id"] == "f1" and units[3]["frame_id"] == "f3"
    assert all(u["row_no"] == -1 for u in units)
    assert units[2]["text"] == "早停 Early Stopping"
    assert units[2]["norm_text"] == "早停 early stopping"


def test_window_assignment_midpoint_and_overlap():
    units = [
        {"unit_id": "a1", "kind": "asr", "start_ms": 1000, "end_ms": 3000},
        {"unit_id": "o1", "kind": "ocr", "start_ms": 6000, "end_ms": 12000},
        {"unit_id": "a2", "kind": "asr", "start_ms": 20000, "end_ms": 24000},
        {"unit_id": "o2", "kind": "ocr", "start_ms": 0, "end_ms": 6000},
        {"unit_id": "a3", "kind": "asr", "start_ms": 6000, "end_ms": 12000},  # midpoint exactly 9000
        {"unit_id": "o3", "kind": "ocr", "start_ms": 12000, "end_ms": 18000},
    ]
    ws = assign_window_units(build_windows(30000, 12000, 6000), units)
    by_id = {w["window_id"]: w["unit_ids"] for w in ws}
    # w01 [0,12000)
    assert set(by_id["w01"]) == {"a1", "o1", "o2", "a3"}
    # w02 [6000,18000)
    assert set(by_id["w02"]) == {"o1", "a3", "o3"}
    # o2 ends exactly at window start -> no positive overlap; a3 midpoint 9000 only in w02/w03
    assert "o2" not in by_id["w02"]
    # a3 midpoint 9000 -> w01 and w02 only
    assert "a3" not in by_id["w03"]
    # w03 [12000,24000)
    assert set(by_id["w03"]) == {"a2", "o3"}
    assert set(by_id["w04"]) == {"a2"}


def test_window_assignment_skips_empty_windows():
    ws = assign_window_units(build_windows(24000, 12000, 6000), [{"unit_id": "a1", "kind": "asr", "start_ms": 0, "end_ms": 1000}])
    assert len(ws) == 3  # 0-12, 6-18, 12-24 (stop once the window reaches D)
    assert ws[0]["unit_ids"] == ["a1"]
    assert ws[1]["unit_ids"] == []
    assert ws[2]["unit_ids"] == []


# ---------------- text helpers ----------------
def test_normalize_text():
    assert normalize_text("  Ｅａｒｌｙ   Stopping\n耐心值　5 ") == "early stopping 耐心值 5"
    assert compact_text("Early Stopping") == "earlystopping"
    assert normalize_text(None) == ""


def test_jaccard_single_char_query():
    grams, single = query_gram_set("停")
    assert single is True
    assert grams == {"停"}
    # both sides compared as single-character sets: {停} vs {早,停}
    assert jaccard_score("停", "早停") == 0.5
    assert jaccard_score("停", "训练误差") == 0.0


def test_jaccard_bigram_and_spacing():
    # whitespace is collapsed/removed for n-gram overlap, so line breaks in OCR do not hurt
    q = "Early Stopping"
    ocr = "早停 Early Stopping\n耐心值 5"
    s = jaccard_score(q, ocr)
    assert 0.6 < s <= 1.0
    assert jaccard_score("训练误差", "训练误差还在下降") > 0.4
    assert jaccard_score("训练误差", "校园停车费") == 0.0
    assert jaccard_score("Early Stopping", "") == 0.0
