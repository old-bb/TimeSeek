# -*- coding: utf-8 -*-
"""Pure ranking rules shared by online search, experiments and the reference fixture.

Input is a list of windows where each channel already holds its *best* unit:

    {"window_id": "w07", "start_ms": 42000, "end_ms": 54000,
     "asr": {"unit_id": "a3", "start_ms": 46500, "score": 0.42} | None,
     "ocr": {"unit_id": "o3", "start_ms": 46000, "score": 0.92} | None}

The rules are exactly those in the design book §09 / §14 and the reference
`ranking_cases.json` / `check_ranking.py` supplied in the handoff package.
"""
from __future__ import annotations

from typing import Any

STRONG_WEIGHT = 0.8


def _channel_order(kind: str) -> int:
    return 0 if kind == "asr" else 1


def select_hits(
    windows: list[dict[str, Any]],
    *,
    top_k: int = 3,
    threshold: float | None = None,
    dedup_ms: int = 8000,
    preroll_ms: int = 1000,
    strong_weight: float = STRONG_WEIGHT,
) -> tuple[str, list[dict[str, Any]]]:
    """Fuse, sort, dedupe and threshold already-scored window candidates.

    Returns (status, kept). `status` is one of ok | weak | empty.
    Every kept item keeps the whole window context plus the chosen main
    evidence, fused score, anchor and pre-roll seek point.
    """
    candidates: list[dict[str, Any]] = []
    for w in windows:
        channels: list[dict[str, Any]] = []
        for kind in ("asr", "ocr"):
            u = w.get(kind)
            if u is None:
                continue
            channels.append(
                {
                    "kind": kind,
                    "unit_id": str(u["unit_id"]),
                    "start_ms": int(u["start_ms"]),
                    "score": float(u["score"]),
                }
            )
        if not channels:
            continue
        channels.sort(key=lambda c: (-c["score"], c["start_ms"], _channel_order(c["kind"]), c["unit_id"]))
        best = channels[0]
        other = channels[1] if len(channels) == 2 else None
        if other is not None:
            final = strong_weight * best["score"] + (1.0 - strong_weight) * other["score"]
        else:
            final = best["score"]
        anchor = best["start_ms"] if best["kind"] == "asr" else max(best["start_ms"], int(w["start_ms"]))
        candidates.append(
            {
                "window": w,
                "best": best,
                "other": other,
                "final": final,
                "anchor_ms": anchor,
                "source": best["kind"],
                "unit_id": best["unit_id"],
            }
        )

    candidates.sort(
        key=lambda c: (
            -c["final"],
            c["anchor_ms"],
            int(c["window"]["start_ms"]),
            c["unit_id"],
            _channel_order(c["source"]),
        )
    )
    kept: list[dict[str, Any]] = []
    for cand in candidates:
        if any(k["unit_id"] == cand["unit_id"] or abs(k["anchor_ms"] - cand["anchor_ms"]) < dedup_ms for k in kept):
            continue
        cand["seek_ms"] = max(0, cand["anchor_ms"] - preroll_ms)
        kept.append(cand)
        if len(kept) == top_k:
            break

    if not kept:
        status = "empty"
    elif threshold is not None and kept[0]["final"] >= threshold:
        status = "ok"
    else:
        status = "weak"
    return status, kept


def rank_fixture(case: dict[str, Any]) -> dict[str, Any]:
    """Adapter required by the handoff `check_ranking.py --module app.services.rank`.

    Injects the fixture's strongest unit per channel per window into the real
    `select_hits` implementation and projects the result onto the reference fields.
    It must not hard-code answers.
    """
    windows: list[dict[str, Any]] = []
    for i, w in enumerate(case["windows"]):
        item: dict[str, Any] = {
            "window_id": f"w{i}",
            "start_ms": int(w["start_ms"]),
            "end_ms": int(w.get("end_ms", w["start_ms"])),
            "asr": None,
            "ocr": None,
        }
        for kind in ("asr", "ocr"):
            val = w.get(kind)
            if val is not None:
                uid, start, score = val
                item[kind] = {"unit_id": uid, "start_ms": int(start), "score": float(score)}
        windows.append(item)
    status, kept = select_hits(
        windows,
        top_k=int(case["top_k"]),
        threshold=case.get("threshold"),
        dedup_ms=8000,
        preroll_ms=1000,
        strong_weight=STRONG_WEIGHT,
    )
    return {
        "status": status,
        "hits": [
            {
                "unit_id": c["unit_id"],
                "source": c["source"],
                "anchor_ms": c["anchor_ms"],
                "seek_ms": c["seek_ms"],
                "final": c["final"],
            }
            for c in kept
        ],
    }
