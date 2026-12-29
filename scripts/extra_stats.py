# -*- coding: utf-8 -*-
"""Supplementary statistics for the frozen test and the external real-material check.

Reads existing predictions.jsonl only (no re-run, no change to any metric), and writes
extra_stats.json next to the predictions. Computes:
  - MRR@3 (first anchor in any target interval among top-3)
  - oracle upper bound: asr|ocr, asr|ocr|keyword, all modes
  - fusion vs each baseline: win/loss counts + exact McNemar two-sided p
  - status counts and "ok precision" (among status=ok, fraction whose top1 is correct)
  - miss distances (top1 anchor outside target interval)
Run: python -m scripts.extra_stats
"""
from __future__ import annotations

import json
import math
import sys
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.evaluation import distance_to_intervals, in_intervals  # noqa: E402

MODES = ("keyword", "asr", "ocr", "fusion")


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar test (binomial, p=0.5), b/c = discordant counts."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = 2.0 * sum(math.comb(n, i) for i in range(0, k + 1)) / (2 ** n)
    return round(min(1.0, p), 6)


def mrr3(pred: dict) -> float:
    intervals = pred.get("intervals_ms") or []
    if not intervals:
        return 0.0
    for rank, hit in enumerate(pred.get("hits", [])[:3], start=1):
        a = hit.get("anchor_ms")
        if in_intervals(a, intervals):
            return 1.0 / rank
    return 0.0


def analyse(path: Path) -> dict:
    preds = [json.loads(l) for l in path.open(encoding="utf-8") if l.strip()]
    by = {m: {p["question_id"]: p for p in preds if p["mode"] == m} for m in MODES}
    positives = sorted({p["question_id"] for p in preds if p.get("type") != "absent"})
    absents = sorted({p["question_id"] for p in preds if p.get("type") == "absent"})
    npos, nabs = len(positives), len(absents)

    modes = {}
    for m in MODES:
        rows = [by[m][q] for q in positives if q in by[m]]
        hit = [bool(r.get("hit1")) for r in rows]
        ok_rows = [r for r in rows if r.get("status") == "ok"]
        mode = {
            "hit_at_1": round(sum(hit) / npos, 6) if npos else None,
            "hit_at_3": round(sum(1 for r in rows if r.get("hit3")) / npos, 6) if npos else None,
            "mrr_at_3": round(sum(mrr3(r) for r in rows) / npos, 6) if npos else None,
            "ok_count": len(ok_rows),
            "ok_top1_correct": sum(1 for r in ok_rows if r.get("hit1")),
            "ok_precision": round(sum(1 for r in ok_rows if r.get("hit1")) / len(ok_rows), 6) if ok_rows else None,
            "status_counts": {s: sum(1 for q in positives if by[m].get(q, {}).get("status") == s) for s in ("ok", "weak", "empty")},
        }
        misses = []
        for q in positives:
            r = by[m].get(q) or {}
            if r.get("hit1"):
                continue
            intervals = r.get("intervals_ms") or []
            a = r.get("top_anchor_ms")
            if intervals and a is not None and not in_intervals(a, intervals):
                # At an exclusive end the distance is zero, but the anchor still missed.
                dist, nearest = min((distance_to_intervals(a, [iv]), iv) for iv in intervals)
                misses.append({"question_id": q, "type": r.get("type"), "status": r.get("status"), "anchor_ms": a,
                               "interval_ms": nearest, "distance_ms": dist, "score": round(r.get("top_score") or 0.0, 4)})
        mode["misses"] = sorted(misses, key=lambda x: -x["distance_ms"])
        modes[m] = mode

    def oracle(modes_list):
        return round(sum(1 for q in positives if any(by[m].get(q, {}).get("hit1") for m in modes_list)) / npos, 6) if npos else None

    comparison = {}
    for base in ("keyword", "asr", "ocr"):
        wins = [q for q in positives if by["fusion"].get(q, {}).get("hit1") and not by[base].get(q, {}).get("hit1")]
        losses = [q for q in positives if not by["fusion"].get(q, {}).get("hit1") and by[base].get(q, {}).get("hit1")]
        comparison[base] = {"wins": len(wins), "win_ids": wins, "losses": len(losses), "loss_ids": losses,
                            "mcnemar_p": mcnemar_exact(len(wins), len(losses))}

    accepts = sum(1 for q in absents if by["fusion"].get(q, {}).get("status") == "ok")
    return {
        "predictions": str(path),
        "n_positive": npos,
        "n_absent": nabs,
        "modes": modes,
        "oracle": {
            "fusion": modes["fusion"]["hit_at_1"],
            "asr_or_ocr": oracle(("asr", "ocr")),
            "asr_or_ocr_or_keyword": oracle(("asr", "ocr", "keyword")),
            "all_four": oracle(MODES),
        },
        "fusion_minus_oracle_asr_ocr": round((oracle(("asr", "ocr")) or 0) - (modes["fusion"]["hit_at_1"] or 0), 6),
        "fusion_vs_baselines": comparison,
        "absent": {"n": nabs, "fusion_false_accept": accepts},
    }


def main():
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass
    targets = []
    if (ROOT / "reports" / "test_frozen_v1" / "predictions.jsonl").exists():
        targets.append(("test_frozen_v1", ROOT / "reports" / "test_frozen_v1" / "predictions.jsonl"))
    if (ROOT / "reports" / "real_ext_v1" / "predictions.jsonl").exists():
        targets.append(("real_ext_v1", ROOT / "reports" / "real_ext_v1" / "predictions.jsonl"))
    for name, path in targets:
        res = analyse(path)
        out = path.parent / "extra_stats.json"
        out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"== {name} ({path}) ==")
        print("MRR@3:", {m: res["modes"][m]["mrr_at_3"] for m in MODES})
        print("oracle:", res["oracle"], "fusion gap vs asr|ocr:", res["fusion_minus_oracle_asr_ocr"])
        print("fusion vs baselines:", {k: {kk: v[kk] for kk in ("wins", "losses", "mcnemar_p")} for k, v in res["fusion_vs_baselines"].items()})
        print("ok precision:", {m: (res["modes"][m]["ok_count"], res["modes"][m]["ok_top1_correct"], res["modes"][m]["ok_precision"]) for m in MODES})
        print("miss distances:", {m: [x["distance_ms"] for x in res["modes"][m]["misses"]] for m in ("fusion",)})
        print("written", out)


if __name__ == "__main__":
    main()
