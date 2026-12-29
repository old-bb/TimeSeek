# -*- coding: utf-8 -*-
"""Extractive "video → handout/book" service.

The handout is composed ONLY from the video's own evidence: OCR text of the slide
keyframes and the ASR transcript.  No generative model, no external text, no rewriting
of the lesson content.  The only transformations are display-level tidying of OCR
noise (pure page numbers, isolated 0/1 tokens) and layout/ordering.
"""
from __future__ import annotations

import base64
import html
import io
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from ..errors import AppError
from .text import preview

ROOT = Path(__file__).resolve().parents[2]
TYPE_CN = {
    "exact": "原词",
    "paraphrase": "改述",
    "screen": "仅画面",
    "mixed": "两路上下文",
    "absent": "无答案",
}
_CHANNEL_CN = {"asr": "语音", "ocr": "画面"}
_PAGE_RE = re.compile(r"^\s*(?:第\s*)?\d+\s*(?:/\s*\d+|页)?\s*$")
_CJK_RE = re.compile(r"[\u3400-\u9fff]")
_SYMBOL_ONLY_RE = re.compile(r"^[\s\d0OoIl|.,;:'\"`~_\-–—=+*/\\()[\]{}<>%·•]+$")
_SHORT_LATIN_RE = re.compile(r"^[A-Za-z]{1,2}$")


def fmt_time(ms: int | float | None) -> str:
    if ms is None:
        return "—"
    sec = max(0, int(round(float(ms) / 1000)))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def fmt_range(a: int, b: int) -> str:
    return f"{fmt_time(a)}–{fmt_time(b)}"


def tidy_ocr_lines(raw: str | None) -> list[str]:
    """Display-only tidy: drop page-number lines, pure symbols and isolated 0/1 tokens.

    Words are not rewritten.  Raw OCR text in the database is never modified.
    """
    lines = [re.sub(r"\s+", " ", x).strip() for x in (raw or "").splitlines()]
    seen: set[str] = set()
    kept: list[str] = []
    for line in lines:
        if not line:
            continue
        compact = re.sub(r"\s+", "", line)
        if not compact or _PAGE_RE.match(compact):
            continue
        if _SYMBOL_ONLY_RE.match(compact):
            continue
        if not _CJK_RE.search(compact) and len(compact) <= 2:
            continue
        if _SHORT_LATIN_RE.match(compact):
            continue
        has_letters = bool(re.search(r"[A-Za-z\u3400-\u9fff]", compact))
        digit_ratio = sum(ch.isdigit() for ch in compact) / len(compact)
        if not has_letters and digit_ratio > 0.5:
            continue
        key = compact.lower()
        if key in seen:
            continue
        seen.add(key)
        kept.append(line)
    return kept


def _heading(lines: list[str], idx: int) -> str:
    for ln in lines:
        s = re.sub(r"^[\s•·▪‣\-–—*]+", "", ln).strip()
        if s and len(s) >= 2:
            s = re.sub(r"\s+", " ", s)
            return preview(s, 26)
    return f"第 {idx} 页课件"


def _display_question_type(t: str | None) -> str:
    return TYPE_CN.get(t or "", t or "自测")


class HandoutService:
    def __init__(self, settings: Any, db: Any, bundles: Any):
        self.settings = settings
        self.db = db
        self.bundles = bundles

    # ------------------------------------------------------------------ data
    def _alias_map(self) -> dict[str, str]:
        try:
            vj = json.loads((ROOT / "data" / "videos.json").read_text(encoding="utf-8"))
            out = {}
            for alias, v in (vj.get("videos") or {}).items():
                vid = v.get("video_id") if isinstance(v, dict) else None
                if vid:
                    out[str(vid)] = str(alias)
            return out
        except (OSError, ValueError):
            return {}

    def _self_test(self, video_id: str) -> list[dict]:
        alias = self._alias_map().get(video_id)
        if not alias:
            return []
        try:
            rows = [json.loads(line) for line in (ROOT / "data" / "questions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        except (OSError, ValueError):
            return []
        out = []
        for q in rows:
            if q.get("video") != alias:
                continue
            # "No answer in the video" questions belong to the evaluation set, not to
            # the book's exercises: a textbook appendix should only ask about this lesson.
            if q.get("type") == "absent" or q.get("target_slide") is None:
                continue
            intervals = q.get("intervals_ms") or []
            hints = [fmt_range(int(a), int(b)) for a, b in intervals if isinstance(a, (int, float)) and isinstance(b, (int, float))]
            out.append(
                {
                    "id": q.get("id"),
                    "type": q.get("type"),
                    "type_cn": _display_question_type(q.get("type")),
                    "query": q.get("query"),
                    "time_hints": hints,
                    "target_slide": q.get("target_slide"),
                    "screen_terms": q.get("screen_terms") or [],
                }
            )
        return out

    def build(self, video_id: str, rev: str | None = None) -> dict:
        video = self.db.get_video(video_id)
        if not video:
            raise AppError("VIDEO_NOT_FOUND", "视频不存在", 404)
        target = rev or video.get("active_rev")
        if not target:
            raise AppError("NOT_READY", "视频尚未解析完成，请等待就绪后再生成讲义", 409, retryable=True)
        bundle = self.bundles.get(video_id, target)
        duration_ms = int(bundle.duration_ms or video.get("duration_ms") or 0)
        frames = sorted(bundle.frames, key=lambda f: (int(f["pts_ms"]), f["frame_id"]))
        asr_units = sorted([u for u in bundle.units if u["kind"] == "asr"], key=lambda u: (int(u["start_ms"]), u["unit_id"]))

        pages: list[dict] = []
        for i, f in enumerate(frames):
            s = int(f["pts_ms"])
            e = int(f.get("end_ms") or 0)
            if e <= s:
                e = int(frames[i + 1]["pts_ms"]) if i + 1 < len(frames) else duration_ms
            if e <= s:
                e = min(duration_ms, s + 1)
            lines = tidy_ocr_lines(f.get("text"))
            pages.append(
                {
                    "index": i + 1,
                    "title": _heading(lines, i + 1),
                    "start_ms": s,
                    "end_ms": e,
                    "time_range": fmt_range(s, e),
                    "page": i + 1,
                    "frame_id": f["frame_id"],
                    "image_rel": f.get("image_rel"),
                    "ocr_lines": lines,
                    "ocr_raw_line_count": len((f.get("text") or "").splitlines()),
                    "asr": [],
                    "_span": [s, e],
                }
            )

        assign: dict[int, list[dict]] = {i: [] for i in range(len(pages))}
        loose_asr: list[dict] = []
        for u in asr_units:
            us, ue = int(u["start_ms"]), int(u["end_ms"])
            best_idx, best_ov = None, 0
            for i, pg in enumerate(pages):
                ov = min(ue, pg["end_ms"]) - max(us, pg["start_ms"])
                if ov > best_ov:
                    best_idx, best_ov = i, ov
            item = {"unit_id": u["unit_id"], "start_ms": us, "end_ms": ue, "time": fmt_time(us), "text": (u["text"] or "").strip()}
            if best_idx is not None:
                assign[best_idx].append(item)
            else:
                loose_asr.append(item)

        chapters: list[dict] = []
        for i, pg in enumerate(pages):
            quotes = sorted(assign.get(i, []), key=lambda x: (x["start_ms"], x["unit_id"]))
            chapters.append(
                {
                    "index": pg["index"],
                    "title": pg["title"],
                    "time_range": pg["time_range"],
                    "start_ms": pg["start_ms"],
                    "end_ms": pg["end_ms"],
                    "page": pg["page"],
                    "frame_id": pg["frame_id"],
                    "image_rel": pg["image_rel"],
                    "image_url": f"/api/videos/{video_id}/frames/{pg['frame_id']}?rev={target}",
                    "ocr_lines": pg["ocr_lines"],
                    "asr": quotes,
                    "quote_count": len(quotes),
                    "session_note": ("本页时间范围内没有识别到老师口播（可能是纯展示/静音页）。" if not quotes else ""),
                }
            )

        # Audio-only fallback: if no OCR page was preserved, show the transcript as one chapter.
        if not chapters:
            quotes = [{"unit_id": u["unit_id"], "start_ms": int(u["start_ms"]), "end_ms": int(u["end_ms"]), "time": fmt_time(int(u["start_ms"])), "text": (u["text"] or "").strip()} for u in asr_units]
            chapters.append(
                {
                    "index": 1,
                    "title": "全片老师原话",
                    "time_range": fmt_range(0, duration_ms),
                    "start_ms": 0,
                    "end_ms": duration_ms,
                    "page": 1,
                    "frame_id": None,
                    "image_rel": None,
                    "image_url": None,
                    "ocr_lines": [],
                    "asr": quotes,
                    "quote_count": len(quotes),
                    "session_note": "本视频没有可用的课件关键帧，按全片顺序整理老师原话。",
                }
            )

        self_test = self._self_test(video_id)
        now = datetime.now().astimezone()
        alias = self._alias_map().get(video_id, "")
        return {
            "video": {
                "id": video_id,
                "name": video.get("name") or video_id,
                "duration_ms": duration_ms,
                "rev": target,
                "config_hash": bundle.config_hash,
                "channels": list(bundle.channels),
                "alias": alias,
            },
            "title": f"《{video.get('name') or video_id}》配套讲义",
            "kicker": "TimeSeek 课堂配套讲义 · 视频 → 一本书",
            "subtitle": "严格依据老师原话与课件原文自动编排",
            "generated_at": now.isoformat(timespec="seconds"),
            "generated_label": now.strftime("%Y-%m-%d %H:%M"),
            "disclaimer": "本讲义只从本视频的 ASR 原话与 OCR 课件原文抽取编排，不含生成式改写、不含外部补充内容；OCR/ASR 可能存在识别错字，展示层仅去除纯页码与 0/1 噪声；一切以原片为准。",
            "meta": {
                "n_pages": len(frames),
                "n_asr": len(asr_units),
                "n_questions": len(self_test),
                "duration_ms": duration_ms,
                "rev": target,
                "config_hash": bundle.config_hash,
                "channels": list(bundle.channels),
            },
            "toc": [{"index": c["index"], "title": c["title"], "time_range": c["time_range"], "start_ms": c["start_ms"]} for c in chapters if c["frame_id"] is not None],
            "chapters": chapters,
            "loose_asr": loose_asr,
            "self_test": self_test,
            "source_note": "原始数据：本视频的 OCR 课件页（关键帧 OCR 文本，纯页码/0-1 噪声仅在展示层剔除）+ ASR 语音识别原句（保留识别原文，不改写）。",
        }

    # ------------------------------------------------------------------ downloads
    def _image_bytes(self, data: dict, chapter: dict) -> bytes | None:
        rel = chapter.get("image_rel")
        if not rel:
            return None
        p = self.settings.videos_path / data["video"]["id"] / data["video"]["rev"] / rel
        try:
            return p.read_bytes() if p.exists() else None
        except OSError:
            return None

    def download_filename(self, data: dict, fmt: str) -> str:
        name = re.sub(r"[\\/:*?\"<>|\r\n]+", "_", str(data["video"].get("name") or "video")).strip() or "video"
        name = name[:48]
        ext = {"html": "html", "md": "md", "docx": "docx"}[fmt]
        return f"TimeSeek_配套讲义_{name}.{ext}"

    def render_html(self, data: dict) -> str:
        esc = html.escape
        v = data["video"]
        parts: list[str] = []
        toc = "".join(
            f'<li><a href="#ch{c["index"]}"><span class="toc-no">{c["index"]:02d}</span><span>{esc(c["title"])}</span><em>{esc(c["time_range"])}</em></a></li>'
            for c in data["toc"]
        )
        chapters: list[str] = []
        for c in data["chapters"]:
            img = self._image_bytes(data, c)
            img_html = ""
            if img:
                b64 = base64.b64encode(img).decode("ascii")
                img_html = f'<figure><img src="data:image/jpeg;base64,{b64}" alt="第 {c["page"]} 页课件关键帧"><figcaption>课件关键帧 · {esc(c["time_range"])} · 第 {c["page"]} 页</figcaption></figure>'
            ocr = "".join(f"<p>{esc(x)}</p>" for x in c["ocr_lines"]) or '<p class="empty">（本页未识别到课件文字）</p>'
            if c["asr"]:
                asr = "".join(f'<div class="quote"><span class="t">{esc(q["time"])}</span><p>{esc(q["text"])}</p></div>' for q in c["asr"])
            else:
                asr = f'<p class="empty">{esc(c.get("session_note") or "本页没有识别到老师口播。")}</p>'
            chapters.append(
                f'''<article class="chapter" id="ch{c["index"]}">
  <div class="ch-head"><span class="ch-no">第 {c["index"]} 章</span><span class="ch-time">{esc(c["time_range"])}</span></div>
  <h2>{esc(c["title"])}</h2>
  {img_html}
  <div class="block"><h3>课件原文 <small>OCR · 幻灯片上写了什么</small></h3><div class="ocr">{ocr}</div></div>
  <div class="block"><h3>老师原话 <small>ASR · 按时间顺序，保留识别原文</small></h3><div class="asr">{asr}</div></div>
</article>'''
            )
        loose = ""
        if data["loose_asr"]:
            loose = '<article class="chapter" id="loose"><div class="ch-head"><span class="ch-no">附</span><span class="ch-time">未能归入课件页</span></div><h2>衔接与补充口播</h2>' + "".join(f'<div class="quote"><span class="t">{esc(q["time"])}</span><p>{esc(q["text"])}</p></div>' for q in data["loose_asr"]) + "</article>"
        self_test = ""
        if data["self_test"]:
            rows = "".join(
                f'<li><b>{esc(q["id"])} · {esc(q["type_cn"])}</b><span>{esc(q["query"])}</span><em>{" / ".join(esc(x) for x in q["time_hints"]) or "—"}</em></li>'
                for q in data["self_test"]
            )
            self_test = f'<section class="appendix"><h2>附录 A　配套自测</h2><p class="note">题目来自本项目题库（由视频内容编写）；不给答案，先合上讲义作答，再回原片 <code>mm:ss</code> 核对。</p><ul class="quiz">{rows}</ul></section>'
        m = data["meta"]
        meta_rows = "".join(
            f"<tr><th>{esc(k)}</th><td>{esc(str(val))}</td></tr>"
            for k, val in [
                ("视频 ID", v["id"]),
                ("索引版本", v["rev"]),
                ("配置指纹 config_hash", v["config_hash"]),
                ("视频时长", fmt_time(v["duration_ms"])),
                ("课件页 / 老师原话", f'{m["n_pages"]} 页 / {m["n_asr"]} 条'),
                ("生成时间", data["generated_label"]),
                ("编排方式", "确定性抽取：OCR 原文 + ASR 原句；无生成式模型"),
            ]
        )
        return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(data["title"])} · TimeSeek</title>
<style>
:root{{--paper:#f3eee4;--surface:#fbf9f4;--ink:#1f1c17;--muted:#6e6657;--rule:#d8cebb;--verm:#b5452c;--soft:#f6e8e1}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--paper);color:var(--ink);font-family:"Microsoft YaHei","Noto Sans SC",sans-serif;font-size:15px;line-height:1.75}}
.book{{max-width:860px;margin:0 auto;padding:52px 42px 70px}}
.cover{{min-height:82vh;display:flex;flex-direction:column;justify-content:center;border-bottom:1px solid var(--rule);page-break-after:always}}
.kicker{{color:var(--verm);font-size:13px;font-weight:700;letter-spacing:.08em}}.cover h1{{font-family:"Source Han Serif SC Heavy","SimSun",serif;font-size:44px;line-height:1.22;margin:18px 0 8px}}
.cover .sub{{font-size:18px;color:var(--muted);margin:0 0 28px}} .cover .by{{border-top:2px solid var(--ink);padding-top:16px;font-size:13px;color:var(--muted);max-width:540px}}
.notice{{background:var(--soft);border-left:4px solid var(--verm);padding:14px 18px;margin:26px 0;font-size:13.5px}} .notice b{{color:var(--ink)}}
h2{{font-family:"Source Han Serif SC Heavy","SimSun",serif;font-size:27px;margin:10px 0 10px;line-height:1.3}} h3{{font-size:15px;margin:0 0 8px;color:var(--verm)}} h3 small{{font-weight:400;color:var(--muted);margin-left:8px;font-size:11.5px}}
.toc h2{{margin-top:38px}} .toc ol{{list-style:none;margin:0;padding:0}} .toc li{{border-bottom:1px solid var(--rule)}} .toc a{{display:flex;gap:12px;align-items:baseline;color:var(--ink);text-decoration:none;padding:9px 0;font-size:14px}} .toc-no{{font-family:Georgia,serif;color:var(--verm);font-size:12px;min-width:26px}} .toc em{{margin-left:auto;color:var(--muted);font-style:normal;font-family:Consolas,monospace;font-size:12px}}
.chapter{{padding:42px 0 20px;border-top:2px solid var(--ink);page-break-before:always}} .ch-head{{display:flex;justify-content:space-between;color:var(--verm);font-size:12px;font-weight:700;letter-spacing:.08em}} .ch-time{{color:var(--muted);font-family:Consolas,monospace;font-weight:400}}
figure{{margin:16px 0 22px}} figure img{{width:100%;display:block;border:1px solid var(--rule);background:#fff}} figcaption{{text-align:center;color:var(--muted);font-size:11.5px;margin-top:6px}}
.block{{margin:18px 0 22px}} .ocr p{{margin:3px 0;padding:4px 10px;background:var(--surface);border-left:3px solid var(--rule)}} .asr .quote{{display:flex;gap:12px;align-items:baseline;padding:5px 0;border-bottom:1px dashed var(--rule)}} .asr .t{{font-family:Consolas,monospace;color:var(--verm);font-size:12px;min-width:42px}} .asr p{{margin:0}} .empty{{color:var(--muted);font-size:13px}}
.appendix{{padding-top:30px;border-top:2px solid var(--ink);page-break-before:always}} .note{{font-size:12.5px;color:var(--muted)}} .quiz{{list-style:none;padding:0;margin:10px 0 0}} .quiz li{{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline;padding:8px 0;border-bottom:1px solid var(--rule);font-size:13.5px}} .quiz b{{color:var(--verm);font-weight:700;min-width:112px}} .quiz em{{margin-left:auto;color:var(--muted);font-style:normal;font-family:Consolas,monospace;font-size:11.5px}}
table.meta{{border-collapse:collapse;width:100%;font-size:12.5px;margin-top:14px}} table.meta th{{text-align:left;width:210px;color:var(--muted);font-weight:400;padding:5px 0;vertical-align:top}} table.meta td{{padding:5px 0;word-break:break-all}}
.foot{{margin-top:42px;padding-top:14px;border-top:1px solid var(--rule);color:var(--muted);font-size:11.5px;text-align:center}}
@media print{{body{{background:#fff;font-size:10.5pt}} .book{{max-width:none;padding:0}} .chapter,.appendix,.cover{{page-break-before:always}} .notice{{break-inside:avoid}} a{{color:inherit;text-decoration:none}} figure img{{max-height:80vh;object-fit:contain}}}}
</style></head><body><div class="book">
<section class="cover"><div class="kicker">{esc(data["kicker"])}</div><h1>{esc(data["title"])}</h1><p class="sub">{esc(data["subtitle"])}</p><div class="by">TimeSeek 知识时光机 · 课堂配套讲义<br>生成于 {esc(data["generated_label"])}　·　{esc(v["name"])}　·　{esc(fmt_time(v["duration_ms"]))}</div></section>
<section class="notice"><b>编排声明：</b>{esc(data["disclaimer"])}</section>
<nav class="toc"><h2>目录</h2><ol>{toc}</ol></nav>
{"".join(chapters)}{loose}{self_test}
<section class="appendix" id="meta"><h2>附录 B　原始记录与生成说明</h2><table class="meta">{meta_rows}</table><p class="note">{esc(data["source_note"])}</p></section>
<div class="foot">TimeSeek 知识时光机 · 把长视频，变成可以回看的证据 · 本讲义仅供课程学习使用</div>
</div></body></html>'''

    def render_markdown(self, data: dict) -> str:
        v = data["video"]
        out = [f'# {data["title"]}', "", f'> {data["subtitle"]}', f'> 生成于 {data["generated_label"]} · {v["name"]} · {fmt_time(v["duration_ms"])}', "", f'**编排声明：** {data["disclaimer"]}', "", "## 目录", ""]
        for c in data["toc"]:
            out.append(f'{c["index"]}. {c["title"]}（{c["time_range"]}）')
        for c in data["chapters"]:
            out += ["", "---", "", f'## 第 {c["index"]} 章　{c["title"]}', "", f'*时间：{c["time_range"]} · 第 {c["page"]} 页*', "", "### 课件原文（OCR）", ""]
            if c["ocr_lines"]:
                out += [f"- {x}" for x in c["ocr_lines"]]
            else:
                out.append("（本页未识别到课件文字）")
            out += ["", "### 老师原话（ASR，按时间顺序）", ""]
            if c["asr"]:
                for q in c["asr"]:
                    out.append(f'- **{q["time"]}**　{q["text"]}')
            else:
                out.append(c.get("session_note") or "（本页没有识别到老师口播）")
        if data["loose_asr"]:
            out += ["", "---", "", "## 附　衔接与补充口播", ""]
            out += [f'- **{q["time"]}**　{q["text"]}' for q in data["loose_asr"]]
        if data["self_test"]:
            out += ["", "---", "", "## 附录 A　配套自测", "", "> 题目来自本项目题库；不给答案，先合上讲义作答，再回原片核对。", ""]
            for q in data["self_test"]:
                out.append(f'- **{q["id"]} · {q["type_cn"]}**　{q["query"]}　（回看 {" / ".join(q["time_hints"]) or "—"}）')
        out += ["", "---", "", "## 附录 B　原始记录与生成说明", ""]
        m = data["meta"]
        out += [
            f'- 视频 ID：`{v["id"]}`',
            f'- 索引版本：`{v["rev"]}`　·　config_hash：`{v["config_hash"]}`',
            f'- 视频时长：{fmt_time(v["duration_ms"])}；课件 {m["n_pages"]} 页 / 老师原话 {m["n_asr"]} 条',
            f'- 生成时间：{data["generated_label"]}',
            "- 编排方式：确定性抽取（OCR 原文 + ASR 原句）；无生成式模型、无外部补充。",
            f'- {data["source_note"]}',
            "",
        ]
        return "\n".join(out) + "\n"

    def render_docx(self, data: dict) -> bytes:
        try:
            from docx import Document
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from docx.oxml.ns import qn
            from docx.shared import Cm, Pt, RGBColor
        except Exception as exc:  # noqa: BLE001
            raise AppError("EXPORT_UNAVAILABLE", "Word 导出组件未安装，请改用 HTML / Markdown 下载", 503) from exc
        d = Document()
        sec = d.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.top_margin = sec.bottom_margin = Cm(2.2)
        sec.left_margin = sec.right_margin = Cm(2.3)
        ink = RGBColor(0x1F, 0x1C, 0x17)
        verm = RGBColor(0xB5, 0x45, 0x2C)
        muted = RGBColor(0x6E, 0x66, 0x57)
        for name, east, size in (("Normal", "宋体", 10.5), ("Heading 1", "黑体", 20), ("Heading 2", "黑体", 16), ("Heading 3", "黑体", 12)):
            st = d.styles[name]
            st.font.name = "Times New Roman"
            st.font.size = Pt(size)
            st.font.color.rgb = ink
            st.element.rPr.rFonts.set(qn("w:eastAsia"), east)

        def para(text="", *, size=10.5, bold=False, color=ink, align=None, east="宋体", before=0, after=4, line=1.35):
            p = d.add_paragraph()
            p.paragraph_format.space_before = Pt(before)
            p.paragraph_format.space_after = Pt(after)
            p.paragraph_format.line_spacing = line
            if align == "center":
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(text)
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.color.rgb = color
            r.font.name = "Times New Roman"
            r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), east)
            return p

        def heading(text, level=2):
            p = d.add_heading(level=level)
            p.paragraph_format.space_before = Pt(14 if level == 2 else 10)
            p.paragraph_format.space_after = Pt(5)
            r = p.add_run(text)
            r.font.color.rgb = ink if level == 2 else verm
            r.font.name = "Times New Roman"
            r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "黑体")
            return p

        # cover
        para("", after=80)
        para(data["kicker"], size=10.5, bold=True, color=verm, east="微软雅黑")
        para(data["title"], size=30, bold=True, east="黑体", before=12, after=8)
        para(data["subtitle"], size=14, color=muted, after=22)
        para(f'生成于 {data["generated_label"]}　·　{data["video"]["name"]}　·　{fmt_time(data["video"]["duration_ms"])}', size=10, color=muted)
        para("TimeSeek 知识时光机 · 课堂配套讲义", size=10, color=muted, before=10)
        d.add_page_break()
        heading("编排声明", 2)
        para(data["disclaimer"], size=10.5)
        heading("目录", 2)
        for c in data["toc"]:
            para(f'{c["index"]:02d}　{c["title"]}　（{c["time_range"]}）', size=11, after=2)

        for c in data["chapters"]:
            d.add_page_break()
            heading(f'第 {c["index"]} 章　{c["title"]}', 2)
            para(f'时间：{c["time_range"]}　·　第 {c["page"]} 页', size=9.5, color=muted, after=6)
            img = self._image_bytes(data, c)
            if img:
                try:
                    from io import BytesIO
                    p = d.add_paragraph()
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p.add_run().add_picture(BytesIO(img), width=Cm(15.6))
                    para(f'课件关键帧 · {c["time_range"]} · 第 {c["page"]} 页', size=8.5, color=muted, align="center", after=8)
                except Exception:  # noqa: BLE001
                    pass
            heading("课件原文（OCR）", 3)
            if c["ocr_lines"]:
                for x in c["ocr_lines"]:
                    para("• " + x, size=10.5, after=2)
            else:
                para("（本页未识别到课件文字）", size=10, color=muted)
            heading("老师原话（ASR，按时间顺序）", 3)
            if c["asr"]:
                for q in c["asr"]:
                    p = d.add_paragraph()
                    p.paragraph_format.space_after = Pt(3)
                    p.paragraph_format.line_spacing = 1.35
                    r = p.add_run(f'{q["time"]}　')
                    r.font.size = Pt(10)
                    r.font.bold = True
                    r.font.color.rgb = verm
                    r.font.name = "Consolas"
                    r2 = p.add_run(q["text"])
                    r2.font.size = Pt(10.5)
                    r2.font.name = "Times New Roman"
                    r2._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
            else:
                para(c.get("session_note") or "（本页没有识别到老师口播）", size=10, color=muted)

        if data["loose_asr"]:
            d.add_page_break()
            heading("附　衔接与补充口播", 2)
            for q in data["loose_asr"]:
                para(f'{q["time"]}　{q["text"]}', size=10.5, after=3)
        if data["self_test"]:
            d.add_page_break()
            heading("附录 A　配套自测", 2)
            para("题目来自本项目题库；不给答案，先合上讲义作答，再回原片核对。", size=9.5, color=muted)
            for q in data["self_test"]:
                para(f'{q["id"]} · {q["type_cn"]}　{q["query"]}　（回看 {" / ".join(q["time_hints"]) or "—"}）', size=10.5, after=4)
        d.add_page_break()
        heading("附录 B　原始记录与生成说明", 2)
        m = data["meta"]
        for k, val in [
            ("视频 ID", data["video"]["id"]),
            ("索引版本", data["video"]["rev"]),
            ("config_hash", data["video"]["config_hash"]),
            ("视频时长", fmt_time(data["video"]["duration_ms"])),
            ("课件页 / 老师原话", f'{m["n_pages"]} 页 / {m["n_asr"]} 条'),
            ("生成时间", data["generated_label"]),
            ("编排方式", "确定性抽取：OCR 原文 + ASR 原句；无生成式模型、无外部补充"),
        ]:
            para(f"{k}：{val}", size=10, after=2)
        para(data["source_note"], size=9.5, color=muted, before=8)
        bio = io.BytesIO()
        d.save(bio)
        return bio.getvalue()

    def download(self, video_id: str, fmt: str = "html", rev: str | None = None) -> tuple[bytes, str, str]:
        if fmt not in ("html", "md", "docx"):
            raise AppError("VALIDATION_ERROR", "format 须为 html / md / docx", 422)
        data = self.build(video_id, rev)
        if fmt == "html":
            content = self.render_html(data).encode("utf-8")
            media = "text/html; charset=utf-8"
        elif fmt == "md":
            content = self.render_markdown(data).encode("utf-8")
            media = "text/markdown; charset=utf-8"
        else:
            content = self.render_docx(data)
            media = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        return content, media, self.download_filename(data, fmt)

    @staticmethod
    def content_disposition(filename: str, ext: str) -> str:
        ascii_name = f"TimeSeek_handout.{ext}"
        return f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(filename)}"
