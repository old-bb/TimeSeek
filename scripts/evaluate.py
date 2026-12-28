# -*- coding: utf-8 -*-
"""Offline evaluation CLI.

Usage:
    python -m scripts.evaluate --split dev --calibrate
    python -m scripts.evaluate --split test --frozen
    python -m scripts.evaluate --split test --frozen --run-id test_run1

Calibration writes reports/calibration.json (+ reports/dev_predictions.jsonl).
Frozen test writes reports/<run_id>/{config.json,predictions.jsonl,summary.json}.
Both use the same SearchService as the online API.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import MODES, load_settings  # noqa: E402
from app.container import ServiceContainer  # noqa: E402
from app.errors import AppError  # noqa: E402
from app.services.evaluation import (  # noqa: E402
    build_metric_rows,
    format_metrics_table,
    run_calibration,
    run_frozen_test,
)


def main(argv=None) -> int:
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--split", required=True, choices=["dev", "test"])
    ap.add_argument("--calibrate", action="store_true", help="calibrate thresholds on dev and save calibration.json")
    ap.add_argument("--frozen", action="store_true", help="run frozen test using reports/calibration.json")
    ap.add_argument("--questions", default=None, help="default: <data_dir>/questions.jsonl")
    ap.add_argument("--videos", default=None, help="default: <data_dir>/videos.json")
    ap.add_argument("--reports-dir", default=None, help="default: <reports_dir>")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--no-latest", action="store_true", help="不更新 reports/latest.json（真实素材外测等附加评测使用）")
    ap.add_argument("--repeats", type=int, default=3, help="test latency repeats per question after warm-up (default 3)")
    ap.add_argument("--top-k", type=int, default=3)
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args(argv)

    if args.calibrate == args.frozen:
        print("必须且只能指定 --calibrate 或 --frozen 之一。")
        return 2
    if args.calibrate and args.split != "dev":
        print("--calibrate 只能在 --split dev 上运行。")
        return 2
    if args.frozen and args.split != "test":
        print("--frozen 只能在 --split test 上运行。")
        return 2

    settings = load_settings(root=Path(args.root).resolve())
    questions_path = Path(args.questions) if args.questions else settings.data_path / "questions.jsonl"
    videos_path = Path(args.videos) if args.videos else settings.data_path / "videos.json"
    reports_dir = Path(args.reports_dir) if args.reports_dir else settings.reports_path
    reports_dir.mkdir(parents=True, exist_ok=True)

    container = ServiceContainer(settings, run_worker=False)
    try:
        if args.calibrate:
            print(f"== 开发集校准 (split=dev) ==\nquestions={questions_path}\nreports={reports_dir}")
            cal = run_calibration(settings, container.search, container.db, questions_path=questions_path, videos_path=videos_path, top_k=args.top_k)
            dev_predictions = cal.pop("dev_predictions", [])
            cal["modes"] = {
                m: {k: v for k, v in info.items() if k != "candidates"} | {"candidates": info.get("candidates", [])}
                for m, info in cal["modes"].items()
            }
            (reports_dir / "calibration.json").write_text(json.dumps(cal, ensure_ascii=False, indent=2), encoding="utf-8")
            with (reports_dir / "dev_predictions.jsonl").open("w", encoding="utf-8") as f:
                for row in dev_predictions:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"dev questions: {cal['n_dev']} (positive={cal['n_positive']}, absent={cal['n_absent']}); counts={cal['counts_by_type']}")
            print("thresholds:")
            for m in MODES:
                info = cal["modes"][m]
                print(f"  {m:<8} threshold={info['threshold']}  objective={info['objective']}  pos_ok={info['positive_ok']}  neg_ok={info['negative_ok']}  n={info['n_positive']}+/{info['n_absent']}-")
            dev_metrics = build_metric_rows(dev_predictions)
            print("\n开发集（阈值未应用，仅用于选阈值）逐模式 all 指标：")
            print(format_metrics_table(dev_metrics, "all"))
            print(f"\ncalibration written: {reports_dir / 'calibration.json'}")
            print(f"dev predictions written: {reports_dir / 'dev_predictions.jsonl'}")
            return 0

        print(f"== 冻结测试 (split=test, frozen thresholds) ==\nquestions={questions_path}\nreports={reports_dir}")
        result = run_frozen_test(
            settings,
            container.search,
            container.db,
            questions_path=questions_path,
            videos_path=videos_path,
            reports_dir=reports_dir,
            top_k=args.top_k,
            repeats=args.repeats,
            run_id=args.run_id,
            update_latest=not args.no_latest,
        )
        summary = result["summary"]
        print(f"run_id: {summary['run_id']}  dir: {result['dir']}")
        print(f"test questions: {summary['n_questions']} (positive={summary['n_positive']}, absent={summary['n_absent']}); counts={summary['counts_by_type']}")
        print(f"thresholds: {json.dumps(summary['thresholds'], ensure_ascii=False)}")
        print("\n全部题目 (group=all)：")
        print(format_metrics_table(summary["metrics"], "all"))
        print("\n分题型 Hit@1（行=模式，列=题型）：")
        types = ["exact", "paraphrase", "screen", "mixed", "absent"]
        head = f"{'模式':<8}" + "".join(f"{t:>12}" for t in types)
        print(head)
        print("-" * len(head))
        for m in MODES:
            vals = []
            for t in types:
                row = next((x for x in summary["metrics"] if x["mode"] == m and x["group"] == t), None)
                if not row or row["hit_at_1"] is None:
                    vals.append("—")
                else:
                    vals.append(f"{row['hit_at_1'] * 100:.1f}%")
            print(f"{m:<8}" + "".join(f"{v:>12}" for v in vals))
        print(f"\nreport written: {result['dir']}")
        return 0
    except AppError as exc:
        print(f"ERROR [{exc.code}] {exc.message}")
        return 1
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
