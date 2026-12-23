# -*- coding: utf-8 -*-
"""Audit annotated questions against the real index (annotation QA, not a test set).

Checks per question:
- interval inside the video, type-specific sanity;
- what ASR / OCR evidence actually exists inside the annotated interval;
- for `exact`: the phrase should be found in ASR text (high overlap);
- for `screen`: extracted English/number tokens should NOT appear anywhere in ASR;
- for `mixed`: the interval should contain both ASR and OCR evidence;
- four-mode raw (unthresholded) hit@1 diagnostics for information only.

Usage:
    python -m scripts.question_audit
    python -m scripts.question_audit --questions data/questions.jsonl --out reports/question_audit.md
Exit code 1 only when --strict and there are flags.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import MODES, load_settings  # noqa: E402
from app.container import ServiceContainer  # noqa: E402
from app.services.evaluation import distance_to_intervals, in_intervals, load_questions, load_videos_map  # noqa: E402
from app.services.text import compact_text, normalize_text  # noqa: E402

_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+\-\.]*|\d+(?:\.\d+)?")


def _compact2(text: str) -> str:
    """Lowercase and drop whitespace/underscore/hyphen/middle-dot for term matching."""
    return re.sub(r"[\s_\-·]", "", normalize_text(text))


def screen_term_in_asr(term: str, asr_text: str) -> bool:
    """True if a screen-only term leaked into the ASR transcript (token aware for digits/single latin)."""
    t = (term or "").strip()
    if not t:
        return False
    if t.isdigit():
        return bool(re.search(rf"(?<![0-9.]){re.escape(t)}(?![0-9])", asr_text))
    if re.fullmatch(r"[A-Za-z]", t):
        return bool(re.search(rf"(?<![A-Za-z]){re.escape(t)}(?![A-Za-z])", asr_text, re.I))
    return _compact2(t) in _compact2(asr_text)


def extract_screen_terms(query: str) -> list[str]:
    """Latin words / numbers in a screen-only query: these are the terms checked against ASR."""
    terms = []
    for m in _TOKEN_RE.findall(query):
        t = m.strip(".-")
        if len(t) >= 2 or t.isdigit():
            terms.append(t)
    return terms


def main(argv=None) -> int:
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--questions", default=None)
    ap.add_argument("--videos", default=None)
    ap.add_argument("--out", default=None, help="markdown report path (default reports/question_audit.md)")
    ap.add_argument("--strict", action="store_true", help="exit 1 when flags are found")
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args(argv)

    settings = load_settings(root=Path(args.root).resolve())
    qpath = Path(args.questions) if args.questions else settings.data_path / "questions.jsonl"
    vpath = Path(args.videos) if args.videos else settings.data_path / "videos.json"
    out_path = Path(args.out) if args.out else settings.reports_path / "question_audit.md"
    questions = load_questions(qpath)
    videos = load_videos_map(vpath)
    container = ServiceContainer(settings, run_worker=False)

    lines: list[str] = []
    lines.append("# TimeSeek 题目标注核查（由真实 ASR/OCR/索引自动生成）\n")
    lines.append(f"- questions: `{qpath}` ({len(questions)} questions)")
    lines.append(f"- videos: `{vpath}`")
    lines.append(f"- config_hash: `{settings.config_hash}`")
    lines.append("- 说明：以下为**标注核查**（事实核对），不是正式测试结果；命中诊断不应用阈值。\n")

    flags: list[str] = []
    summary_rows: list[str] = []

    for q in questions:
        alias = q["video"]
        entry = videos.get(alias)
        if not entry:
            flags.append(f"{q['id']}: 别名 {alias!r} 不在 videos.json 中")
            continue
        vid, rev = entry["video_id"], entry.get("rev") or entry.get("active_rev")
        bundle = container.bundles.get(vid, rev)
        dur = bundle.duration_ms
        intervals = q["intervals_ms"]
        qflags: list[str] = []
        for a, b in intervals:
            if a < 0 or b > dur:
                qflags.append(f"区间 [{a},{b}) 超出视频时长 {dur}")

        # evidence inside annotated intervals
        def overlaps(u, a, b):
            return max(a, int(u["start_ms"])) < min(b, int(u["end_ms"]))

        asr_in = [u for u in bundle.units if u["kind"] == "asr" and any(overlaps(u, a, b) for a, b in intervals)]
        ocr_in = [u for u in bundle.units if u["kind"] == "ocr" and any(overlaps(u, a, b) for a, b in intervals)]
        all_asr_text = " ".join(u["text"] for u in bundle.units if u["kind"] == "asr")
        all_asr_compact = compact_text(all_asr_text)
        in_asr_text = " ".join(u["text"] for u in asr_in)
        in_ocr_text = "\n".join(u["text"] for u in ocr_in)

        if q["type"] == "exact":
            qc = compact_text(q["query"])
            if qc and qc in all_asr_compact:
                pass
            elif qc and qc in compact_text(in_asr_text):
                pass
            else:
                # allow small ASR errors: report bigram overlap ratio
                qg = {qc[i : i + 2] for i in range(max(0, len(qc) - 1))}
                tg = compact_text(in_asr_text)
                tg_set = {tg[i : i + 2] for i in range(max(0, len(tg) - 1))}
                ratio = len(qg & tg_set) / len(qg) if qg else 0.0
                qflags.append(f"exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 {ratio:.2f}），请核对 ASR 转写误差或改 query")
        elif q["type"] == "screen":
            terms = q.get("screen_terms") or extract_screen_terms(q["query"])
            leaked = [t for t in terms if screen_term_in_asr(t, all_asr_text)]
            if leaked:
                qflags.append(f"screen 关键词出现在 ASR 转写中: {leaked} —— 不再是“仅画面”题")
            if not ocr_in:
                qflags.append("screen 题的目标区间没有任何 OCR 证据")
            else:
                ocr_c = _compact2(in_ocr_text)
                missing_ocr = [t for t in terms if _compact2(t) not in ocr_c]
                if missing_ocr:
                    qflags.append(f"screen 关键词未在目标区间 OCR 文本中按规范化子串出现: {missing_ocr}（请核对 OCR 读法/改词）")
        elif q["type"] == "mixed":
            if not asr_in:
                qflags.append("mixed 题区间内没有 ASR 证据")
            if not ocr_in:
                qflags.append("mixed 题区间内没有 OCR 证据")
        elif q["type"] == "absent":
            if intervals:
                qflags.append("absent 题 intervals_ms 应为空")
            if asr_in or ocr_in:
                pass  # definition only: no correct interval exists

        # per-mode raw diagnostics (unthresholded)
        diag: dict[str, str] = {}
        for mode in MODES:
            try:
                res = container.search.search(vid, q["query"], mode, 3, rev, apply_thresholds=False)
            except Exception as exc:  # noqa: BLE001
                diag[mode] = f"ERR {exc}"
                continue
            hits = res["hits"]
            if not hits:
                diag[mode] = "empty"
                continue
            top = int(hits[0]["anchor_ms"])
            top_score = hits[0]["scores"]["final"]
            if q["type"] == "absent":
                diag[mode] = f"top={top/1000:.1f}s score={top_score:.3f} (no-answer)"
            else:
                hit = in_intervals(top, intervals)
                err = distance_to_intervals(top, intervals)
                hit3 = any(in_intervals(int(h["anchor_ms"]), intervals) for h in hits[:3])
                diag[mode] = f"top={top/1000:.1f}s score={top_score:.3f} hit1={'Y' if hit else 'N'} hit3={'Y' if hit3 else 'N'} err={err}ms"
            hist = hits if q["type"] == "absent" else hits
            if len(hist) > 1 and q["type"] == "absent":
                diag[mode] += f" | top3 scores " + ",".join(f"{h['scores']['final']:.3f}" for h in hist[:3])

        if q["type"] == "screen":
            # An OCR-only question should normally fail ASR-only top1 (soft diagnostic, not auto flag).
            pass

        lines.append(f"\n## {q['id']} · {q['video']} · {q['split']} · {q['type']}\n")
        lines.append(f"- **query**: {q['query']}")
        if q.get("screen_terms"):
            lines.append(f"- screen_terms（应只出现在画面、不出现在 ASR）: {q['screen_terms']}")
        lines.append(f"- **intervals_ms**: {intervals}  (target_slide: {q.get('target_slide', '—')})")
        lines.append(f"- ASR in interval: {in_asr_text or '—'}")
        ocr_short = in_ocr_text.replace('\n', ' / ')
        lines.append(f"- OCR in interval: {(ocr_short[:260] + '…') if len(ocr_short) > 260 else (ocr_short or '—')}")
        lines.append("- raw diagnostics: " + " ; ".join(f"**{m}** {v}" for m, v in diag.items()))
        if q.get("rationale"):
            lines.append(f"- rationale: {q['rationale']}")
        if qflags:
            lines.append("- **FLAGS**: " + "；".join(qflags))
            for f in qflags:
                flags.append(f"{q['id']}: {f}")
        elif q["type"] in ("exact", "screen", "mixed") and diag.get("fusion", "").startswith("top=") and "hit1=N" in diag.get("fusion", ""):
            # raw top1 miss is informative, not a hard flag if fusion may legitimately miss.
            pass
        summary_rows.append(
            f"| {q['id']} | {q['video']} | {q['split']} | {q['type']} | {q['query'][:34]} | {len(intervals)} | "
            f"{'Y' if not qflags else '⚠'} | {diag.get('fusion', '—')[:70]} |"
        )

    lines.append("\n## 汇总\n")
    lines.append("| id | video | split | type | query | intervals | 标注 | fusion 未加阈值诊断 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    lines.extend(summary_rows)
    lines.append(f"\n**flags: {len(flags)}**")
    for f in flags:
        lines.append(f"- {f}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"audit written: {out_path}")
    print(f"questions: {len(questions)}, flags: {len(flags)}")
    for f in flags:
        print("  FLAG", f)
    return 1 if (args.strict and flags) else 0


if __name__ == "__main__":
    raise SystemExit(main())
