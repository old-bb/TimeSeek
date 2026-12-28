# -*- coding: utf-8 -*-
"""Evaluate the separate real-material external set (real_ext_v1).

Uses the same online SearchService + frozen thresholds, but writes its own run_id and does
NOT touch reports/latest.json or reports/test_frozen_v1/. Not part of the 54-question
calibration/frozen-test protocol; see data/real_ext_v1/meta.json and report §4.7.

Run:  python -m scripts.evaluate_real_ext
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.evaluate import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(
        main(
            [
                "--split",
                "test",
                "--frozen",
                "--questions",
                str(ROOT / "data" / "real_ext_v1" / "questions.jsonl"),
                "--videos",
                str(ROOT / "data" / "real_ext_v1" / "videos.json"),
                "--run-id",
                "real_ext_v1",
                "--no-latest",
            ]
        )
    )
