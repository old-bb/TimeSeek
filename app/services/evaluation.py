# -*- coding: utf-8 -*-
"""Offline evaluation: threshold calibration on dev, frozen test runs, metrics.

The evaluation calls `SearchService.search` (the same function as the HTTP
endpoint), so reported numbers always describe the online retrieval path.
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..config import GROUPS, MODES, Settings
from ..errors import AppError
from .search import load_calibration

Q_TYPES = ("exact", "paraphrase", "screen", "mixed", "absent")
POSITIVE_TYPES = ("exact", "paraphrase", "screen", "mixed")


# ---------------------------------------------------------------------- utils
def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_questions(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"题目文件不存在：{p}")
    rows: list[dict] = []
    seen: set[str] = set()
    with p.open("r", encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                q = json.loads(line)
            except ValueError as exc:
                raise ValueError(f"{p}:{ln} 不是合法 JSON: {exc}") from exc
            for key in ("id", "video", "split", "type", "query", "intervals_ms"):
                if key not in q:
                    raise ValueError(f"{p}:{ln} 缺少字段 {key}")
            if q["id"] in seen:
                raise ValueError(f"{p}:{ln} 题目 id 重复: {q['id']}")
            seen.add(q["id"])
            if q["split"] not in ("dev", "test"):
                raise ValueError(f"{p}:{ln} split 必须是 dev 或 test")
            if q["type"] not in Q_TYPES:
                raise ValueError(f"{p}:{ln} type 不合法: {q['type']}")
            if not isinstance(q["query"], str) or not q["query"].strip():
                raise ValueError(f"{p}:{ln} query 不能为空")
            intervals = q["intervals_ms"]
            if not isinstance(intervals, list):
                raise ValueError(f"{p}:{ln} intervals_ms 必须是数组")
            clean: list[list[int]] = []
            for iv in intervals:
                if not isinstance(iv, (list, tuple)) or len(iv) != 2:
                    raise ValueError(f"{p}:{ln} intervals_ms 每项必须是 [start,end]")
                a, b = int(iv[0]), int(iv[1])
                if a < 0 or b <= a:
                    raise ValueError(f"{p}:{ln} 区间非法: {iv}")
                clean.append([a, b])
            if q["type"] == "absent" and clean:
                raise ValueError(f"{p}:{ln} absent 题的 intervals_ms 必须为空数组")
            if q["type"] != "absent" and not clean:
                raise ValueError(f"{p}:{ln} 正例题必须给出 intervals_ms")
            q["intervals_ms"] = clean
            rows.append(q)
    return rows


def load_videos_map(path: str | Path) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"视频别名映射不存在：{p}（请先运行 scripts.index_video 建立索引）")
    data = json.loads(p.read_text(encoding="utf-8"))
    videos = data.get("videos", data) if isinstance(data, dict) else {}
    if not isinstance(videos, dict):
        raise ValueError(f"视频映射格式错误：{p}")
    return videos


def median(values: list[float]) -> float | None:
    if not values:
        return None
    return float(statistics.median(values))


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    vals = sorted(float(v) for v in values)
    if len(vals) == 1:
        return vals[0]
    k = (len(vals) - 1) * p / 100.0
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return vals[int(k)]
    return vals[f] + (vals[c] - vals[f]) * (k - f)


def in_intervals(anchor_ms: int | None, intervals: list[list[int]]) -> bool:
    if anchor_ms is None:
        return False
    return any(int(a) <= int(anchor_ms) < int(b) for a, b in intervals)


def distance_to_intervals(anchor_ms: int | None, intervals: list[list[int]]) -> int | None:
    """Distance from the top anchor to the nearest annotated interval; inside -> 0."""
    if anchor_ms is None or not intervals:
        return None
    best: int | None = None
    for a, b in intervals:
        a, b = int(a), int(b)
        if a <= anchor_ms < b:
            d = 0
        else:
            d = min(abs(anchor_ms - a), abs(anchor_ms - b))
        best = d if best is None else min(best, d)
    return best


# ---------------------------------------------------------------------- metrics
def build_metric_rows(predictions: list[dict], *, modes=MODES, groups=GROUPS) -> list[dict]:
    """Compute the contract Metric rows from prediction records."""
    out: list[dict] = []
    for mode in modes:
        for group in groups:
            rows = [p for p in predictions if p["mode"] == mode and (group == "all" or p["type"] == group)]
            pos = [p for p in rows if p["type"] != "absent"]
            neg = [p for p in rows if p["type"] == "absent"]
            n_pos, n_neg = len(pos), len(neg)

            def rate(num: int, den: int) -> float | None:
                return round(num / den, 6) if den else None

            hit1 = rate(sum(1 for p in pos if p.get("hit1") is True), n_pos)
            hit3 = rate(sum(1 for p in pos if p.get("hit3") is True), n_pos)
            false_accept = rate(sum(1 for p in neg if p.get("status") == "ok"), n_neg)
            positive_reject = rate(sum(1 for p in pos if p.get("status") in ("weak", "empty")), n_pos)
            errs = [float(p["error_ms"]) for p in pos if p.get("error_ms") is not None]
            med_err = round(median(errs), 3) if errs else None
            missing = sum(1 for p in pos if p.get("top_anchor_ms") is None)
            lat = [float(p["latency_ms"]) for p in rows if p.get("latency_ms") is not None]
            out.append(
                {
                    "mode": mode,
                    "group": group,
                    "n_positive": n_pos,
                    "n_absent": n_neg,
                    "hit_at_1": hit1,
                    "hit_at_3": hit3,
                    "false_accept": false_accept,
                    "positive_reject": positive_reject,
                    "median_error_ms": med_err,
                    "missing": missing,
                    "median_ms": round(median(lat), 3) if lat else None,
                    "p95_ms": round(percentile(lat, 95), 3) if lat else None,
                }
            )
    return out


# ---------------------------------------------------------------------- calibration
def calibrate_thresholds(dev_predictions: list[dict]) -> dict:
    """Pick per-mode thresholds on the dev split (see design book §14).

    Candidates: distinct dev top scores + one band slightly above the maximum.
    Objective: mean of (positive top1-correct-and-over-threshold rate) and
    (absent under-threshold-or-empty rate). Tie -> higher threshold.
    A mode without both positive and absent dev samples stays uncalibrated (null).
    """
    result: dict[str, dict] = {}
    thresholds: dict[str, float | None] = {}
    for mode in MODES:
        rows = [p for p in dev_predictions if p["mode"] == mode]
        pos = [p for p in rows if p["type"] != "absent"]
        neg = [p for p in rows if p["type"] == "absent"]
        info: dict[str, Any] = {
            "n_positive": len(pos),
            "n_absent": len(neg),
            "threshold": None,
            "objective": None,
            "positive_ok": None,
            "negative_ok": None,
            "candidates": [],
            "note": "",
        }
        if not pos or not neg:
            info["note"] = "缺少正例或无答案开发样本，阈值保持未校准（null）"
            result[mode] = info
            thresholds[mode] = None
            continue
        tops = [round(float(p["top_score"]), 6) for p in rows if p.get("top_score") is not None]
        cands = sorted(set(tops))
        if cands:
            cands.append(round(max(cands) + 0.001, 6))
        if not cands:
            info["note"] = "所有开发题均为空结果，无可选阈值"
            result[mode] = info
            thresholds[mode] = None
            continue
        best = None
        for t in cands:
            pos_ok = sum(1 for p in pos if p.get("hit1") is True and p.get("top_score") is not None and float(p["top_score"]) >= t) / len(pos)
            neg_ok = sum(1 for p in neg if p.get("top_score") is None or float(p["top_score"]) < t) / len(neg)
            objective = (pos_ok + neg_ok) / 2.0
            cand = {"threshold": t, "objective": round(objective, 6), "positive_ok": round(pos_ok, 6), "negative_ok": round(neg_ok, 6)}
            info["candidates"].append(cand)
            if best is None or (objective, t) > (best["objective"], best["threshold"]):
                best = cand
        assert best is not None
        info.update(
            {
                "threshold": best["threshold"],
                "objective": best["objective"],
                "positive_ok": best["positive_ok"],
                "negative_ok": best["negative_ok"],
                "note": "在两侧比例均值最高者中取阈值较大者",
            }
        )
        thresholds[mode] = best["threshold"]
        result[mode] = info
    return {"thresholds": thresholds, "modes": result}


# ---------------------------------------------------------------------- running
def make_prediction(q: dict, entry: dict, mode: str, res: dict, latency_ms: int, split: str) -> dict:
    hits = res.get("hits") or []
    top = hits[0] if hits else None
    top_anchor = int(top["anchor_ms"]) if top else None
    intervals = q.get("intervals_ms") or []
    is_abs = q["type"] == "absent"
    hit1 = None if is_abs else bool(top is not None and in_intervals(top_anchor, intervals))
    hit3 = None if is_abs else any(in_intervals(int(h["anchor_ms"]), intervals) for h in hits[:3])
    error_ms = None if is_abs else distance_to_intervals(top_anchor, intervals)
    top_score = float(top["scores"]["final"]) if top else None
    compact_hits = [
        {
            "window_id": h.get("window_id"),
            "anchor_ms": h.get("anchor_ms"),
            "seek_ms": h.get("seek_ms"),
            "source": h.get("source"),
            "score": h["scores"].get("final") if h.get("scores") else None,
            "unit_id": h.get("unit_id"),
            "frame_id": h.get("frame_id"),
            "asr_text": h.get("asr_text"),
            "ocr_text": h.get("ocr_text"),
        }
        for h in hits[:3]
    ]
    return {
        "question_id": q["id"],
        "video": q["video"],
        "video_alias": q["video"],
        "split": split,
        "type": q["type"],
        "query": q["query"],
        "intervals_ms": intervals,
        "video_id": entry["video_id"],
        "rev": res["rev"],
        "mode": mode,
        "status": res["status"],
        "latency_ms": int(latency_ms),
        "top_score": top_score,
        "top_anchor_ms": top_anchor,
        "hit1": hit1,
        "hit3": hit3,
        "error_ms": error_ms,
        "hits": compact_hits,
    }


def _resolve_entry(alias: str, videos: dict, db: Any) -> dict:
    if alias not in videos:
        raise AppError("VIDEO_ALIAS_MISSING", f"题目引用的视频别名 {alias!r} 不在 data/videos.json 中", 422)
    entry = videos[alias]
    video = db.get_video(entry["video_id"])
    if not video:
        raise AppError("VIDEO_NOT_FOUND", f"别名 {alias} 对应的视频 {entry.get('video_id')} 不在数据库中", 404)
    rev = entry.get("rev") or video.get("active_rev")
    if not rev or not db.get_revision(entry["video_id"], rev):
        raise AppError("REV_NOT_FOUND", f"别名 {alias} 对应的版本 {rev} 不存在", 404)
    return {"video_id": entry["video_id"], "rev": rev, "alias": alias}


def _search_once(service: Any, video_id: str, q: str, mode: str, rev: str, top_k: int, apply_thresholds: bool) -> dict:
    return service.search(video_id, q, mode=mode, top_k=top_k, rev=rev, apply_thresholds=apply_thresholds)


def run_calibration(settings: Settings, service: Any, db: Any, *, questions_path: Path, videos_path: Path, top_k: int = 3, warmup: bool = True) -> dict:
    questions = [q for q in load_questions(questions_path) if q["split"] == "dev"]
    if not questions:
        raise AppError("NO_DEV_QUESTIONS", "questions 文件中没有 split=dev 的题", 422)
    videos = load_videos_map(videos_path)
    targets = {q["id"]: _resolve_entry(q["video"], videos, db) for q in questions}
    predictions: list[dict] = []
    for mode in MODES:
        # Warm-up (model loading / caches) is NOT measured.
        if warmup:
            for q in questions:
                t = targets[q["id"]]
                _search_once(service, t["video_id"], q["query"], mode, t["rev"], top_k, apply_thresholds=False)
        for q in questions:
            t = targets[q["id"]]
            t0 = time.perf_counter()
            res = _search_once(service, t["video_id"], q["query"], mode, t["rev"], top_k, apply_thresholds=False)
            lat = int(round((time.perf_counter() - t0) * 1000))
            predictions.append(make_prediction(q, t, mode, res, lat, "dev"))
    cal = calibrate_thresholds(predictions)
    out = {
        "created_at": now_iso(),
        "config_hash": settings.config_hash,
        "split": "dev",
        "pipeline_config": settings.pipeline_config(),
        "questions_path": str(questions_path),
        "questions_sha256": sha256_file(questions_path),
        "n_dev": len(questions),
        "n_positive": sum(1 for q in questions if q["type"] != "absent"),
        "n_absent": sum(1 for q in questions if q["type"] == "absent"),
        "counts_by_type": {t: sum(1 for q in questions if q["type"] == t) for t in Q_TYPES},
        "method": "候选阈值=各模式开发题首条最终分的去重值+略高于最大值一档；目标=正例(首条命中且过阈)比例与无答案(未过阈或空)比例的算术均值；同分取较高阈值。",
        "thresholds": cal["thresholds"],
        "modes": cal["modes"],
        "dev_predictions": predictions,
    }
    return out


def run_frozen_test(
    settings: Settings,
    service: Any,
    db: Any,
    *,
    questions_path: Path,
    videos_path: Path,
    reports_dir: Path,
    top_k: int = 3,
    repeats: int = 3,
    run_id: str | None = None,
    update_latest: bool = True,
) -> dict:
    cal = load_calibration(reports_dir)
    if not cal:
        raise AppError("NOT_CALIBRATED", "缺少 reports/calibration.json，请先运行 --split dev --calibrate", 422)
    if cal.get("config_hash") != settings.config_hash:
        raise AppError(
            "CALIBRATION_VERSION_MISMATCH",
            f"calibration 的 config_hash={cal.get('config_hash')} 与当前索引配置 {settings.config_hash} 不一致；请重新校准（开发集）后再冻结测试",
            409,
        )
    thresholds = {m: (float(cal["thresholds"][m]) if cal["thresholds"].get(m) is not None else None) for m in MODES}
    questions = [q for q in load_questions(questions_path) if q["split"] == "test"]
    if not questions:
        raise AppError("NO_TEST_QUESTIONS", "questions 文件中没有 split=test 的题", 422)
    videos = load_videos_map(videos_path)
    targets = {q["id"]: _resolve_entry(q["video"], videos, db) for q in questions}
    predictions: list[dict] = []
    for mode in MODES:
        # Warm-up pass (models + index load), not measured.
        for q in questions:
            t = targets[q["id"]]
            _search_once(service, t["video_id"], q["query"], mode, t["rev"], top_k, apply_thresholds=True)
        for q in questions:
            t = targets[q["id"]]
            lats: list[int] = []
            res: dict = {}
            for _ in range(max(1, repeats)):
                t0 = time.perf_counter()
                res = _search_once(service, t["video_id"], q["query"], mode, t["rev"], top_k, apply_thresholds=True)
                lats.append(int(round((time.perf_counter() - t0) * 1000)))
            latency = int(round(median(lats) or 0))
            predictions.append(make_prediction(q, t, mode, res, latency, "test"))

    created_at = now_iso()
    rid = run_id or ("test_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    out_dir = reports_dir / rid
    n = 1
    while out_dir.exists():
        n += 1
        out_dir = reports_dir / f"{rid}_{n}"
        rid = out_dir.name
    out_dir.mkdir(parents=True, exist_ok=True)
    metrics = build_metric_rows(predictions)
    summary = {
        "run_id": rid,
        "created_at": created_at,
        "split": "test",
        "config_hash": settings.config_hash,
        "thresholds": thresholds,
        "n_questions": len(questions),
        "n_positive": sum(1 for q in questions if q["type"] != "absent"),
        "n_absent": sum(1 for q in questions if q["type"] == "absent"),
        "counts_by_type": {t: sum(1 for q in questions if q["type"] == t) for t in Q_TYPES},
        "metrics": metrics,
        "calibration": {
            "created_at": cal.get("created_at"),
            "config_hash": cal.get("config_hash"),
            "n_dev": cal.get("n_dev"),
            "n_positive": cal.get("n_positive"),
            "n_absent": cal.get("n_absent"),
            "thresholds": thresholds,
            "method": cal.get("method"),
        },
        "timing": {"warmup": True, "repeats": repeats, "metric": "per-question latency = median of repeats; median_ms/p95_ms aggregate trials"},
        "notes": [
            "检索指标基于未拒答的原始排序（含 weak 候选）；空结果计未命中。",
            "无答案误报率 = absent 题中 status=ok 的比例；weak 与 empty 均不计为误报。",
            "首条定位误差仅在正例有返回时统计，missing 为正例空结果数。",
            "指标为真实运行结果，样本量有限，仅作趋势参考。",
        ],
    }
    config = {
        "run_id": rid,
        "created_at": created_at,
        "split": "test",
        "config_hash": settings.config_hash,
        "pipeline_config": settings.pipeline_config(),
        "rank": settings.rank.model_dump(),
        "thresholds": thresholds,
        "questions_path": str(questions_path),
        "questions_sha256": sha256_file(questions_path),
        "videos_path": str(videos_path),
        "videos_used": sorted({q["video"] for q in questions}),
        "top_k": top_k,
        "repeats": repeats,
        "python": "3.12",
        "notes": summary["notes"],
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out_dir / "predictions.jsonl").open("w", encoding="utf-8") as f:
        for row in predictions:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    if update_latest:
        _write_latest_pointer(reports_dir, rid)
    return {"run_id": rid, "dir": str(out_dir), "summary": summary, "predictions": predictions, "config": config}


def _write_latest_pointer(reports_dir: Path, run_id: str) -> None:
    try:
        (reports_dir / "latest.json").write_text(json.dumps({"run_id": run_id}, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def format_metrics_table(metrics: list[dict], group: str = "all") -> str:
    """Plain-text table for CLI output."""
    rows = [m for m in metrics if m["group"] == group]
    head = f"{'模式':<8}{'n+':>4}{'n-':>4}{'Hit@1':>9}{'Hit@3':>9}{'误报率':>9}{'拒答率':>9}{'误差ms':>9}{'中位ms':>9}{'P95ms':>9}"
    lines = [head, "-" * len(head)]

    def fmt(v: float | None, pct: bool = False) -> str:
        if v is None:
            return "—"
        return f"{v * 100:.1f}%" if pct else f"{v:.0f}"

    for m in rows:
        lines.append(
            f"{m['mode']:<8}{m['n_positive']:>4}{m['n_absent']:>4}"
            f"{fmt(m['hit_at_1'], True):>9}{fmt(m['hit_at_3'], True):>9}{fmt(m['false_accept'], True):>9}{fmt(m['positive_reject'], True):>9}"
            f"{fmt(m['median_error_ms']):>9}{fmt(m['median_ms']):>9}{fmt(m['p95_ms']):>9}"
        )
    return "\n".join(lines)
