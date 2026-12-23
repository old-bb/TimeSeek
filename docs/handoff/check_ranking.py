"""TimeSeek reference tests. Only uses the Python standard library.

python check_ranking.py
python check_ranking.py --module app.services.rank
The second form calls rank_fixture(case) in your app. It should adapt the input
to the real ranker and return the same reduced output as reference() below.
"""
import argparse
import importlib
import json
import math
from pathlib import Path
import sys

def reference(case):
    # The fixture injects the strongest ASR/OCR unit in each window.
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
        if any(h["unit_id"] == uid or abs(h["anchor_ms"]-anchor) < 8000 for h in kept):
            continue
        kept.append(dict(unit_id=uid, source=kind, anchor_ms=anchor,
                         seek_ms=max(0, anchor-1000), final=score))
        if len(kept) == case["top_k"]:
            break
    threshold = case["threshold"]
    status = "empty" if not kept else (
        "ok" if threshold is not None and kept[0]["final"] >= threshold else "weak")
    return dict(status=status, hits=kept)

def compare(actual, expected):
    if not isinstance(actual, dict) or actual.get("status") != expected["status"]:
        raise ValueError("status")
    hits = actual["hits"]
    if len(hits) != len(expected["hits"]):
        raise ValueError("hit count")
    for i,(item, gold) in enumerate(zip(hits, expected["hits"])):
        for field, target in gold.items():
            v = item[field]
            if field=="final":
                if math.isclose(v, target, rel_tol=0.0, abs_tol=1e-6):
                    continue
            elif v == target:
                continue
            raise ValueError(f"hit {i} {field}: got {v!r}, want {target!r}")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--module", help="importable module providing rank_fixture(case)")
    args=parser.parse_args()
    fn=reference
    if args.module:
        sys.path.insert(0,str(Path.cwd()))
        fn=importlib.import_module(args.module).rank_fixture
    cases=json.loads(Path(__file__).with_name("ranking_cases.json").read_text(encoding="utf-8"))
    errors=0
    for row in cases:
        try:
            compare(fn(row["input"]), row["expected"])
            print("PASS",row["id"])
        except Exception as exc:
            errors+=1
            print("FAIL",row["id"],repr(exc))
    print(f"{len(cases)-errors}/{len(cases)} passed. {args.module or 'REFERENCE ONLY'}")
    return int(errors>0)

if __name__=="__main__":
    raise SystemExit(main())

