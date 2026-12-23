# -*- coding: utf-8 -*-
"""Timeline alignment: long ASR segment splitting, evidence units and windows.

Everything here is integer milliseconds on the player timeline, intervals are
half-open [start_ms, end_ms).
"""
from __future__ import annotations

from .text import normalize_text


def build_windows(duration_ms: int, window_ms: int = 12000, step_ms: int = 6000) -> list[dict]:
    """Sliding windows of width `window_ms`, stride `step_ms`.

    First window starts at 0; stop as soon as the end reaches the duration.
    e.g. 90000 ms, 12000/6000 -> 14 windows, last [78000, 90000)  (acceptance T01).
    """
    duration_ms = int(duration_ms)
    if duration_ms <= 0:
        return []
    if window_ms <= 0 or step_ms <= 0:
        raise ValueError("window_ms and step_ms must be positive")
    out: list[dict] = []
    start = 0
    i = 1
    while start < duration_ms:
        end = min(start + window_ms, duration_ms)
        out.append({"window_id": f"w{i:02d}", "start_ms": int(start), "end_ms": int(end)})
        if end >= duration_ms:
            break
        start += step_ms
        i += 1
    return out


def split_long_asr_segments(segments: list[dict], max_seg_ms: int = 10000) -> list[dict]:
    """Shorten over-long ASR segments using model word timestamps.

    Long statements should not span several windows as one unit. If word times
    are unavailable (or fewer than two words), the original segment is kept.
    Output segments: {start_ms, end_ms, text}. Input segments may include
    `words: [{word, start_ms, end_ms}]`.
    """
    out: list[dict] = []
    for seg in segments:
        start = int(seg.get("start_ms", 0))
        end = int(seg.get("end_ms", start))
        text = (seg.get("text") or "").strip()
        words = seg.get("words") or []
        if end <= start:
            continue
        if end - start <= max_seg_ms or len(words) < 2:
            if text:
                out.append({"start_ms": start, "end_ms": end, "text": text})
            continue
        cur: list[dict] = []

        def flush() -> None:
            nonlocal cur
            if cur:
                ws = "".join(str(w.get("word", "")) for w in cur).strip()
                if ws:
                    out.append(
                        {
                            "start_ms": int(cur[0]["start_ms"]),
                            "end_ms": int(cur[-1]["end_ms"]),
                            "text": ws,
                        }
                    )
            cur = []

        for w in words:
            try:
                w_start = int(w["start_ms"])
                w_end = int(w["end_ms"])
            except (KeyError, TypeError, ValueError):
                continue
            if cur and w_end - int(cur[0]["start_ms"]) > max_seg_ms:
                flush()
            cur.append({"word": w.get("word", ""), "start_ms": w_start, "end_ms": w_end})
        flush()
    out.sort(key=lambda s: (s["start_ms"], s["end_ms"]))
    return out


def build_units(asr_segments: list[dict], frames: list[dict]) -> list[dict]:
    """Create evidence units: one per ASR statement, one per non-empty OCR page.

    ASR units: a1.. in time order; OCR units: o1.. in frame order.
    `row_no` is filled later by the embedding stage (first vector row, -1 if none).
    """
    units: list[dict] = []
    n = 0
    for seg in asr_segments:
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        start = int(seg["start_ms"])
        end = int(seg["end_ms"])
        if end <= start:
            continue
        n += 1
        units.append(
            {
                "unit_id": f"a{n}",
                "kind": "asr",
                "start_ms": start,
                "end_ms": end,
                "text": text,
                "norm_text": normalize_text(text),
                "frame_id": None,
                "row_no": -1,
            }
        )
    m = 0
    for fr in frames:
        text = (fr.get("text") or "").strip()
        norm = fr.get("norm_text") or normalize_text(text)
        if not text or not norm:
            continue
        m += 1
        units.append(
            {
                "unit_id": f"o{m}",
                "kind": "ocr",
                "start_ms": int(fr["pts_ms"]),
                "end_ms": int(fr["end_ms"]),
                "text": text,
                "norm_text": norm,
                "frame_id": fr.get("frame_id"),
                "row_no": -1,
            }
        )
    return units


def assign_window_units(windows: list[dict], units: list[dict]) -> list[dict]:
    """Attach evidence units to windows.

    - ASR unit: its midpoint belongs to the window: start <= mid < end.
    - OCR unit: its display interval has a positive-length overlap with the window.

    Windows with no evidence keep an empty `unit_ids` list (skipped at ranking).
    """
    asr = [u for u in units if u["kind"] == "asr"]
    ocr = [u for u in units if u["kind"] == "ocr"]
    for w in windows:
        ws, we = int(w["start_ms"]), int(w["end_ms"])
        ids: list[str] = []
        for u in asr:
            mid = (int(u["start_ms"]) + int(u["end_ms"])) / 2.0
            if ws <= mid < we:
                ids.append(u["unit_id"])
        for u in ocr:
            if max(ws, int(u["start_ms"])) < min(we, int(u["end_ms"])):
                ids.append(u["unit_id"])
        w["unit_ids"] = ids
    return windows
