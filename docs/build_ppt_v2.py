# -*- coding: utf-8 -*-
"""Build the redesigned 19-slide product-story editorial deck (PPTX).

v3 (2026-12-28): more weight on design background, design thinking, product features and
innovation; client-facing narrative. 18 main slides + 1 backup slide; PPT talk 8.5 min
+ 3 min demo = 12 min (backup slide is untimed for Q&A).

Previous 14-slide version is preserved in _analysis/backup_build_ppt_v2_14页.py.

Original docstring:

Warm paper / ink / vermilion visual language matching the 2026-12-27 web UI and the v2
project document. Includes the new analyses: MRR/oracle/McNemar, real-material external
check (real_ext_v1), and the dev-only ASR prompt ablation.

Run:  python docs/build_ppt_v2.py
Output: 交付材料/XX组_TimeSeek知识时光机_项目展示.pptx
"""
from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "交付材料"
FIG = ROOT / "docs" / "figures_v2"
SHOT = ROOT / "web" / "screenshots"
ASR_DIR = ROOT / "reports" / "asr_prompt_ablation"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- data
S = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))
CAL = json.loads((ROOT / "reports" / "calibration.json").read_text(encoding="utf-8"))
EXT = json.loads((ROOT / "reports" / "real_ext_v1" / "summary.json").read_text(encoding="utf-8"))
XS = json.loads((ROOT / "reports" / "test_frozen_v1" / "extra_stats.json").read_text(encoding="utf-8"))
XSE = json.loads((ROOT / "reports" / "real_ext_v1" / "extra_stats.json").read_text(encoding="utf-8"))
ASR = json.loads((ASR_DIR / "summary.json").read_text(encoding="utf-8")) if (ASR_DIR / "summary.json").exists() else None
MODES = ["keyword", "asr", "ocr", "fusion"]
MODE_CN = {"keyword": "关键词 keyword", "asr": "仅语音 asr", "ocr": "仅画面 ocr", "fusion": "语音+画面 fusion"}


def M(mode, group="all", s=S):
    return next(x for x in s["metrics"] if x["mode"] == mode and x["group"] == group)


def pct(v, d=1):
    return "—" if v is None else f"{v * 100:.{d}f}%"


# ---------------------------------------------------------------- palette & fonts
PAPER = RGBColor(0xF3, 0xEE, 0xE4)
SURFACE = RGBColor(0xFB, 0xF9, 0xF4)
CREAM = RGBColor(0xF7, 0xF2, 0xE8)
INK = RGBColor(0x1F, 0x1C, 0x17)
INK2 = RGBColor(0x38, 0x33, 0x2A)
MUTED = RGBColor(0x6E, 0x66, 0x57)
RULE = RGBColor(0xD8, 0xCE, 0xBB)
VERM = RGBColor(0xB5, 0x45, 0x2C)
VERM_D = RGBColor(0x93, 0x33, 0x1F)
VERM_SOFT = RGBColor(0xF6, 0xE8, 0xE1)
GREEN = RGBColor(0x3F, 0x6B, 0x4E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SERIF = "Source Han Serif SC Heavy"
SANS = "Microsoft YaHei"
NUM = "Georgia"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5


# ---------------------------------------------------------------- primitives
def _solid(shape, color, line=None, line_w=0.75):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)


def rect(slide, x, y, w, h, fill, line=None, *, rounded=False, radius=0.08, line_w=0.75):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                                 Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    _solid(shp, fill, line, line_w)
    shp.shadow.inherit = False
    return shp


def line(slide, x1, y1, x2, y2, color=RULE, width=0.75):
    from pptx.enum.shapes import MSO_CONNECTOR
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    return ln


def _style_run(run, *, size, bold=False, color=INK, font=SANS, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = font
    try:
        rpr = run._r.get_or_add_rPr()
        rpr.get_or_add_latin().set("typeface", font)
        rpr.get_or_add_ea().set("typeface", font)
    except Exception:
        pass


def txt(slide, x, y, w, h, text="", *, size=14, bold=False, color=INK, font=SANS,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.12, space_after=2,
        margins=(0.02, 0.02, 0.02, 0.02), italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margins[0])
    tf.margin_top = tf.margin_bottom = Inches(margins[1])
    tf.vertical_anchor = anchor
    lines = str(text).split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        # inline bold with **...**
        import re
        for part in re.split(r"(\*\*.*?\*\*)", ln):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**"):
                r = p.add_run(); r.text = part[2:-2]; _style_run(r, size=size, bold=True, color=color, font=font, italic=italic)
            else:
                r = p.add_run(); r.text = part; _style_run(r, size=size, bold=bold, color=color, font=font, italic=italic)
    return box


def pic(slide, path, x, y, w, h, *, border=False, bg=None):
    path = Path(path)
    if not path.exists():
        rect(slide, x, y, w, h, CREAM, line=RULE)
        txt(slide, x, y + h / 2 - 0.2, w, 0.4, f"[缺图：{path.name}]", size=11, color=MUTED, align=PP_ALIGN.CENTER)
        return None
    if bg:
        rect(slide, x - 0.08, y - 0.08, w + 0.16, h + 0.16, bg, line=RULE)
    shp = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    if border:
        shp.line.color.rgb = RULE
        shp.line.width = Pt(0.75)
    return shp


def set_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def base(num, section="", *, dark=False):
    slide = prs.slides.add_slide(BLANK)
    rect(slide, 0, 0, SW, SH, INK if dark else PAPER)
    txt(slide, 0.72, 0.28, 6.0, 0.26, "TimeSeek 知识时光机", size=9.5, bold=True, color=VERM if not dark else VERM_SOFT, font=SANS)
    txt(slide, 8.2, 0.28, 4.42, 0.26, "《深度学习实践》期末项目 · 2026 年 12 月", size=8.5, color=MUTED if not dark else RULE, font=SANS, align=PP_ALIGN.RIGHT)
    line(slide, 0.72, 0.62, 12.61, 0.62, RULE if not dark else RGBColor(0x5B, 0x55, 0x49), 0.75)
    line(slide, 0.72, 7.08, 12.61, 7.08, RULE if not dark else RGBColor(0x5B, 0x55, 0x49), 0.75)
    txt(slide, 0.72, 7.16, 8.0, 0.22, "XX组 · 成员A / B / C / D（姓名、学号待填）", size=8, color=MUTED if not dark else RULE, font=SANS)
    txt(slide, 11.65, 7.14, 0.96, 0.24, f"{num:02d} / 19", size=8.5, color=MUTED if not dark else RULE, font=NUM, align=PP_ALIGN.RIGHT)
    if section:
        txt(slide, 0.72, 0.88, 8.0, 0.26, section, size=10, bold=True, color=VERM, font=SANS)
    return slide


def title(slide, text, *, size=32, y=1.14, w=11.9, color=INK, serif=True):
    return txt(slide, 0.72, y, w, 0.72, text, size=size, bold=True, color=color, font=SERIF if serif else SANS, line_spacing=1.05)


def subtitle(slide, text, *, y=1.95, color=MUTED, size=12.5, w=11.9):
    return txt(slide, 0.72, y, w, 0.42, text, size=size, color=color, font=SANS)


def card(slide, x, y, w, h, *, fill=SURFACE, edge=RULE, accent=None, radius=0.035):
    rect(slide, x, y, w, h, fill, line=edge, rounded=True, radius=radius, line_w=0.75)
    if accent:
        rect(slide, x + 0.18, y + 0.2, 0.055, 0.36, accent)


def grid(slide, x, y, widths, headers, rows, *, row_h=0.42, header_h=0.38, font=10.5, header_font=9.5,
         highlight=None, highlight_fill=VERM_SOFT, aligns=None, header_color=MUTED, pad=0.08):
    """Editorial table drawn with text boxes and rules (no PowerPoint table style)."""
    total = sum(widths)
    xs = [x]
    for w in widths:
        xs.append(xs[-1] + w)
    # top rule
    line(slide, x, y, x + total, y, INK, 1.1)
    yy = y
    # header
    for j, htext in enumerate(headers):
        al = PP_ALIGN.LEFT if (aligns is None or aligns[j] == "l") else PP_ALIGN.CENTER
        txt(slide, xs[j] + pad, yy + 0.06, widths[j] - 2 * pad, header_h - 0.06, htext, size=header_font, bold=True, color=header_color, align=al, font=SANS)
    yy += header_h
    line(slide, x, yy, x + total, yy, RULE, 0.9)
    for i, row in enumerate(rows):
        is_hi = highlight is not None and i == highlight
        if is_hi:
            rect(slide, x, yy, total, row_h, highlight_fill)
        for j, val in enumerate(row):
            al = PP_ALIGN.LEFT if (aligns is None or aligns[j] == "l") else PP_ALIGN.CENTER
            first = j == 0
            txt(slide, xs[j] + pad, yy + 0.045, widths[j] - 2 * pad, row_h - 0.05, str(val),
                size=font, bold=first or is_hi, color=INK if not first else INK2, align=al, font=SANS, anchor=MSO_ANCHOR.MIDDLE)
        yy += row_h
        line(slide, x, yy, x + total, yy, RULE, 0.65)
    return yy


def stat(slide, x, y, w, number, label, *, color=INK, num_size=25, label_size=9.2, align=PP_ALIGN.LEFT):
    txt(slide, x, y, w, 0.48, number, size=num_size, bold=False, color=color, font=NUM, align=align, line_spacing=1.0)
    txt(slide, x, y + 0.45, w, 0.4, label, size=label_size, color=MUTED, font=SANS, align=align, line_spacing=1.1)


def set_meta():
    prs.core_properties.title = "TimeSeek 知识时光机：把长视频，变成可以回看的证据"
    prs.core_properties.subject = "《深度学习实践》期末项目 · 项目展示"
    prs.core_properties.author = "XX组（成员A–D，姓名待填）"
    prs.core_properties.keywords = "TimeSeek, 长视频检索, 多模态, 证据回看, Whisper, RapidOCR, BGE"




def _delta_cer(base, v):
    if base is None or v is None:
        return "—"
    return f"{(v - base) * 100:+.1f} pp"


# ================================================================ 01 cover
def s01():
    sl = base(1)
    line(sl, 0.72, 0.62, 12.61, 0.62, RULE, 0.75)
    txt(sl, 0.78, 1.02, 7.0, 0.3, "TimeSeek 知识时光机 · 产品讲解", size=10.5, bold=True, color=VERM, font=SANS)
    txt(sl, 0.74, 1.50, 7.1, 0.8, "把长视频，", size=46, bold=True, color=INK, font=SERIF, line_spacing=1.02)
    txt(sl, 0.74, 2.34, 7.3, 0.8, "变成可以回看的证据", size=46, bold=True, color=INK, font=SERIF, line_spacing=1.02)
    txt(sl, 0.78, 3.46, 6.5, 0.82, "TimeSeek 知识时光机 —— 长视频学习的“证据检索层”\n用你记得的一句话，找到那一分钟、那一页、那一句。", size=12.5, color=INK2, font=SANS, line_spacing=1.38)
    line(sl, 0.78, 4.56, 6.55, 4.56, INK, 1.1)
    txt(sl, 0.78, 4.72, 6.0, 0.32, "《深度学习实践》期末项目 · 产品讲解版", size=10.5, bold=True, color=INK2, font=SANS)
    txt(sl, 0.78, 5.07, 6.2, 0.3, "XX组　成员A / B / C / D（姓名、学号待填）", size=9.6, color=MUTED, font=SANS)
    txt(sl, 0.78, 5.38, 6.0, 0.3, "2026 年 12 月", size=9.6, color=MUTED, font=SANS)
    rect(sl, 7.55, 1.02, 5.14, 3.02, SURFACE, line=RULE)
    pic(sl, SHOT / "real-watch.png", 7.64, 1.11, 4.96, 2.84)
    txt(sl, 7.60, 4.12, 5.05, 0.26, "真实后端截图：证据工作台（2026-12-27）", size=7.8, color=MUTED, font=SANS)
    for i, (n, l) in enumerate([("83.3%", "fusion Hit@1 · 冻结 test"), ("100%", "Hit@3 · 24 正例"), ("0 / 6", "无答案误报")]):
        xx = 7.6 + i * 1.72
        stat(sl, xx, 4.62, 1.68, n, l, color=VERM if i == 0 else INK, num_size=23, label_size=8.0)
    txt(sl, 7.6, 5.62, 5.0, 0.3, "54 题人工标注 · 4 种检索模式 · 3 个本地模型 · 核心 100% 离线", size=8.5, color=MUTED, font=SANS)
    line(sl, 7.6, 6.02, 12.45, 6.02, RULE, 0.75)
    txt(sl, 7.6, 6.14, 5.0, 0.3, "证据优先 · 检索与生成分离", size=9, bold=True, color=VERM, font=SANS)
    txt(sl, 0.78, 6.3, 6.3, 0.3, "不生成答案。只把原话、画面、时间找出来，点一下回到原片。", size=10, color=MUTED, font=SANS)
    set_notes(sl, "【约 10 秒 · 汇报人一 · 开场】\n各位老师好，我们是 XX组，项目是 TimeSeek 知识时光机。今天按“给客户讲产品”的方式：先讲我们为什么做、怎么想、产品能做什么，再给证据、创新点与边界。\n一句话：把长视频变成可以回看的证据——用你记得的一句话，找到那一分钟、那一页、那一句。")


# ================================================================ 02 background 1
def s02():
    sl = base(2, "01　设计背景")
    title(sl, "复习时，最怕的不是“没学过”，而是“回不去”。", size=30)
    subtitle(sl, "长视频越来越常用，但“记得内容、忘了时间”仍是每天发生的摩擦。", y=1.86)
    card(sl, 0.72, 2.34, 5.45, 2.68, fill=SURFACE, accent=VERM)
    txt(sl, 1.02, 2.54, 4.8, 0.28, "一个真实的复习瞬间", size=9.5, bold=True, color=VERM, font=SANS)
    txt(sl, 1.02, 2.94, 4.85, 1.2, "“训练集表现越来越好，\n换一批数据却变差。”", size=25.5, bold=True, color=INK, font=SERIF, line_spacing=1.28)
    txt(sl, 1.02, 4.18, 4.85, 0.34, "—— 这句话，在视频第几分钟？", size=12, color=MUTED, font=SANS)
    txt(sl, 1.02, 4.56, 4.85, 0.26, "来自 demo《模型评估与早停》的改述题 q02", size=7.8, color=MUTED, font=SANS)
    pains = [
        ("找不回", "12 分钟主片、十几页课件；拖进度条来回猜，复习节奏被打断。"),
        ("搜不到", "只搜字幕会漏：Early Stopping、√d_k、64 neurons 只写在画面上，老师没有念。"),
        ("不敢信", "直接问大模型：答案读着顺，却难精确回到第几秒、哪一页去核对。"),
    ]
    for i, (h, b) in enumerate(pains):
        yy = 2.34 + i * 0.93
        txt(sl, 6.45, yy + 0.02, 0.42, 0.36, f"0{i+1}", size=16, bold=True, color=VERM, font=NUM)
        txt(sl, 6.95, yy, 5.4, 0.34, h, size=15.5, bold=True, color=INK, font=SANS)
        txt(sl, 6.95, yy + 0.37, 5.65, 0.48, b, size=10.2, color=MUTED, font=SANS, line_spacing=1.22)
    rect(sl, 0.72, 5.72, 11.89, 0.95, VERM_SOFT)
    txt(sl, 0.98, 5.86, 11.4, 0.68, "**理想的一步**：说一句记得的话 → 几秒内看到证据 → 一次点击回到原片。\n不是又一个聊天窗口，而是一条回得去、可核对的证据链。", size=11.2, color=INK2, font=SANS, line_spacing=1.42)
    set_notes(sl, "【约 40 秒 · 汇报人一 · 设计背景】\n先从一个真实场景开始。复习《模型评估与早停》时，你可能记得“训练集表现越来越好，换一批数据却变差”，但想回看时，这句话在第几分钟？\n这就是学习中最常见的摩擦，我们把它拆成三重断点：第一，找不回——拖进度条；第二，搜不到——Early Stopping、√d_k、64 neurons 只在画面上，没有念出来，字幕搜不到；第三，不敢信——问大模型虽然顺，但答案可能编造，不能精确回到原片核对。\n我们真正想做的，是让学习者“说一句记得的话，几秒看到证据，一次点击回到原片”。")


# ================================================================ 03 background 2
def s03():
    sl = base(3, "01　设计背景")
    title(sl, "现有三种解法，各差一块", size=30)
    subtitle(sl, "不是没人解决，而是每一类都只覆盖了复习链路的一段。", y=1.86)
    cols = [
        ("01", "拖进度条", "能回到原片，但只能靠记忆猜位置。",
         ["能：回到原片、看上下文", "缺：12 分钟 / 14 页来回找，效率低", "缺：复习节奏被打断，越找越烦"],
         "只解决“大概在哪”"),
        ("02", "只搜字幕", "能搜老师念过的词，画面上的字搜不到。",
         ["能：口播原词、跳时间", "缺：Early Stopping / √d_k / 64 neurons 搜不到", "缺：没有画面上下文，改述题弱"],
         "只覆盖“老师念过的”"),
        ("03", "通用 AI 问答 / RAG", "回答流畅、会总结，但可能编造、难回原片。",
         ["能：自然语言总结、连续追问", "缺：答案不一定能回到第几秒、哪一页", "缺：证据不可核，学习者只能“相信”"],
         "读着顺，不一定能信"),
    ]
    for i, (num, h, one, rows, foot) in enumerate(cols):
        x = 0.72 + i * 4.04
        card(sl, x, 2.3, 3.82, 3.0, fill=SURFACE)
        txt(sl, x + 0.24, 2.44, 3.3, 0.24, "现有解法 " + num, size=8.8, bold=True, color=VERM, font=SANS)
        txt(sl, x + 0.24, 2.74, 3.35, 0.38, h, size=17.5, bold=True, color=INK, font=SANS)
        txt(sl, x + 0.24, 3.15, 3.35, 0.46, one, size=9.2, color=MUTED, font=SANS, line_spacing=1.25)
        yy = 3.68
        for r in rows:
            txt(sl, x + 0.24, yy, 3.36, 0.42, "· " + r, size=8.3, color=INK2, font=SANS, line_spacing=1.18)
            yy += 0.44
        txt(sl, x + 0.24, 4.98, 3.35, 0.24, foot, size=8.0, bold=True, color=VERM, font=SANS)
    rect(sl, 0.72, 5.62, 11.89, 1.15, INK)
    txt(sl, 0.98, 5.76, 6.0, 0.28, "我们的机会窗口", size=8.8, bold=True, color=VERM_SOFT, font=SANS)
    txt(sl, 0.98, 6.04, 11.3, 0.6, "把“给答案”换成“给可核对的证据”：不做另一个聊天机器人，做长视频学习的“证据层”。\n**不生成答案；把时间、原文、关键帧、回到原片做成一等公民。**", size=11.2, color=PAPER, font=SANS, line_spacing=1.36)
    set_notes(sl, "【约 40 秒 · 汇报人一 · 设计背景】\n再看现有解法，为什么它们不够。\n拖进度条能回到原片，但只能靠记忆猜位置；字幕搜索能搜老师念过的词，但画面上的字搜不到，时间戳也粗；通用 AI 问答很流畅，但答案可能被编造，难以精确回到第几秒、哪一页。\n所以我们的机会不是“再做一个聊天机器人”，而是做长视频学习的“证据层”：把给答案换成给可核对的证据，不生成答案，把时间、原文、关键帧和回看入口做成一等公民。")


# ================================================================ 04 design principles
def s04():
    sl = base(4, "02　设计思路")
    title(sl, "先证据，后答案：四条产品原则", size=32)
    subtitle(sl, "每一条原则，都直接回应上一页的一个痛点或缺口。", y=1.86)
    items = [
        ("01", "证据优先", "先给时间、原文、画面原文、关键帧，而不是一句结论。", "证据卡四元组；核心不接生成模型，不编答案；拓展题除外。"),
        ("02", "双路看见", "语音说过的、画面写过的，都要能搜到。", "Whisper + RapidOCR 双索引；四模式对照。"),
        ("03", "时间回看", "每条结论都必须能 1 次点击回到原片。", "统一毫秒时间轴；锚点 48s、预播 47s；seek 误差 0 ms。"),
        ("04", "不确定可见", "不知道就说不知道；弱证据只供核对。", "ok / weak / empty 三态；相似度只用于排序，不是概率。"),
    ]
    for i, (n, h, p, d) in enumerate(items):
        col, row = i % 2, i // 2
        x = 0.72 + col * 5.95
        y = 2.26 + row * 1.75
        card(sl, x, y, 5.7, 1.58, fill=SURFACE)
        txt(sl, x + 0.22, y + 0.14, 0.5, 0.38, n, size=19, bold=True, color=VERM, font=NUM)
        txt(sl, x + 0.78, y + 0.14, 4.6, 0.36, h, size=16.5, bold=True, color=INK, font=SANS)
        txt(sl, x + 0.22, y + 0.58, 5.25, 0.34, p, size=10.8, bold=True, color=INK2, font=SANS, line_spacing=1.2)
        txt(sl, x + 0.22, y + 1.0, 5.25, 0.46, "→ " + d, size=8.8, color=MUTED, font=SANS, line_spacing=1.2)
    line(sl, 0.72, 6.03, 12.61, 6.03, RULE, 0.75)
    txt(sl, 0.78, 6.15, 11.8, 0.6, "设计取舍：**核心链路不接生成模型**——生成答案无法保证“可回到原片”；AI 助教仅选做拓展题按需接外接 API，并校验原文依据。\n用户不需要相信我们；用户只需要能自己核对。", size=10.2, color=INK2, font=SANS, line_spacing=1.36)
    set_notes(sl, "【约 45 秒 · 汇报人一 · 设计思路】\n对应这些痛点，我们定了四条产品原则。\n第一，证据优先：先给时间、原文、画面原文、关键帧，而不是一句结论；第二，双路看见：语音和画面各建证据链，四模式可对照；第三，时间回看：每个结论都要能一次点击回到原片，锚点和预播分开；第四，不确定可见：ok、weak、empty 三态，弱证据只供核对，空结果就说没找到。\n这里有个关键取舍：核心链路有意不接生成模型。因为生成答案无法保证能回到原片；AI 助教仅在过关后的选做拓展题按需接外接 DeepSeek API（需联网与本地 Key），并校验原文依据，不参与证据回答。")


# ================================================================ 05 product loop + architecture
def s05():
    sl = base(5, "02　设计思路")
    title(sl, "从一句话，到回到原片：一条四步闭环", size=31)
    subtitle(sl, "用户只做一件事：问。系统负责把证据链走完。", y=1.84)
    flow = [
        ("01", "问", "输入你记得的话；默认“语音+画面”，可切四模式。"),
        ("02", "找", "语音句 + 画面页双路；按 12 s 窗检索，取 top-k。"),
        ("03", "看", "证据卡：时间窗 + 原文 + 同窗上下文 + 关键帧。"),
        ("04", "回", "点击才 seek；预播 1 s；回到 00:47（误差 0 ms）。"),
    ]
    for i, (n, h, b) in enumerate(flow):
        x = 0.72 + i * 3.06
        card(sl, x, 2.22, 2.62, 1.28, fill=SURFACE)
        txt(sl, x + 0.16, 2.32, 0.42, 0.28, n, size=10.5, bold=True, color=VERM, font=NUM)
        txt(sl, x + 0.56, 2.29, 0.6, 0.4, h, size=21, bold=True, color=INK, font=SERIF)
        txt(sl, x + 0.16, 2.74, 2.32, 0.66, b, size=8.5, color=INK2, font=SANS, line_spacing=1.25)
        if i < 3:
            txt(sl, x + 2.64, 2.64, 0.42, 0.4, "→", size=20, bold=True, color=VERM, font=SANS)
    txt(sl, 0.78, 3.68, 8.0, 0.28, "支撑这条闭环的三层架构", size=9.4, bold=True, color=VERM, font=SANS)
    layers = [
        ("L0　输入", "视频 / 样片\n16k 音频 · 采样帧 · 真实 PTS", RULE),
        ("L1　双路证据", "Whisper 听 → 语音句 aN\nRapidOCR 看 → 页面 oN", VERM),
        ("L2　统一索引", "整数毫秒 · 左闭右开 · 12s 窗 / 6s 步\nBGE 512 维 · 四模式打分", RULE),
        ("L3　产品", "证据卡 · 三态 · 回原片 · 实验报告\nFastAPI + SQLite + Vue3", VERM),
    ]
    for i, (h, b, c) in enumerate(layers):
        x = 0.72 + i * 3.06
        rect(sl, x, 4.02, 2.62, 1.48, SURFACE, line=RULE)
        rect(sl, x, 4.02, 2.62, 0.07, c)
        txt(sl, x + 0.16, 4.17, 2.3, 0.28, h, size=9.5, bold=True, color=INK, font=SANS)
        txt(sl, x + 0.16, 4.5, 2.34, 0.82, b, size=8.2, color=INK2, font=SANS, line_spacing=1.3)
        if i < 3:
            txt(sl, x + 2.64, 4.48, 0.42, 0.34, "→", size=17, bold=True, color=VERM, font=SANS)
    rect(sl, 0.72, 5.82, 11.89, 0.92, VERM_SOFT)
    txt(sl, 0.96, 5.94, 11.35, 0.68, "**一个 SearchService 同时服务网页和离线评测**：展示与复算同源，避免“展示一套、评测另一套”。\n模型、索引、页面与核心流程都在本机：127.0.0.1 · 断网可演示 · 无需账号；仅选做拓展题按需接外接 API。", size=9.4, color=INK2, font=SANS, line_spacing=1.36)
    set_notes(sl, "【约 45 秒 · 汇报人一 · 设计思路】\n设计思路落到产品上，是一条四步闭环：用户问一句话；系统双路找证据、按窗口取 top-k；用户看证据卡，看到时间、原文、同窗上下文、关键帧；最后点一下回到原片。\n支撑它的是三层：输入层拿音频和采样帧；证据层 Whisper 听、RapidOCR 看；索引层把两路统一到毫秒时间轴、12 秒窗 6 秒步、BGE 512 维；产品层是证据卡、三态、回看和实验报告。\n很重要的一点：网页与离线评测共用同一个 SearchService；模型、索引、页面与核心流程都在本机，断网也可以演示；只有 AI 助教选做拓展题按需接外接 API。")


# ================================================================ 06 feature landscape
def s06():
    sl = base(6, "03　产品功能")
    title(sl, "产品功能全景：三大页面，一条证据链", size=31)
    subtitle(sl, "不是一堆功能，而是把“从提问到核对”做成一个完整流程。", y=1.84)
    cols = [
        ("01", "视频库", "导入 / 就绪 / 来源", "real-library.png",
         ["拖入 MP4，自动解析为可检索视频", "5 条就绪视频：真实首帧 + 时长 + 通道", "排序、刷新、去重、缓存、断网复用"]),
        ("02", "证据工作台", "提问 / 四模式 / 回看", "real-watch.png",
         ["一句话检索，四种找法并列可切换", "证据卡三态：充分 / 弱 / 空", "字幕与关键画面两个页签，点击回到原片"]),
        ("03", "实验报告", "可信 / 复算 / 失败", "real-experiments.png",
         ["冻结测试主表与分题型热图", "30 题 × 4 模式 = 120 条逐题明细", "失败行展开，一键“查看视频”回工作台"]),
    ]
    for i, (n, h, tag, img, bullets) in enumerate(cols):
        x = 0.72 + i * 4.04
        pic(sl, SHOT / img, x, 2.24, 3.78, 2.13, bg=SURFACE)
        txt(sl, x + 0.02, 4.47, 3.6, 0.25, f"{n}　{h}　|　{tag}", size=10.2, bold=True, color=VERM, font=SANS)
        txt(sl, x + 0.02, 4.78, 3.72, 0.96, "\n".join("· " + b for b in bullets), size=8.7, color=INK2, font=SANS, line_spacing=1.34)
    line(sl, 0.72, 5.93, 12.61, 5.93, RULE, 0.75)
    txt(sl, 0.78, 6.05, 11.8, 0.3, "体验主线：看到视频　→　问一句话　→　拿到证据　→　回到原片　→　用实验报告复核", size=12.2, bold=True, color=INK, font=SANS)
    txt(sl, 0.78, 6.48, 11.8, 0.3, "后面五页，逐个讲透“视频库、工作台、证据卡、实验报告”四件核心产品，再加配套讲义与 AI 助教。", size=8.8, color=MUTED, font=SANS)
    set_notes(sl, "【约 25 秒 · 汇报人一 · 产品功能】\n先看产品全貌：三大页面，一条证据链。\n视频库负责导入和就绪：拖入 MP4，自动解析，5 条就绪视频有真实首帧、时长和通道标记；证据工作台负责提问和回看：一句话、四种找法、三态证据卡、字幕和关键画面、一键回到原片；实验报告负责可信和复算：冻结主表、分题型、120 条逐题明细，失败行还能一键查看视频。\n主线就是：看到视频、问一句话、拿到证据、回到原片、用报告复核。")


# ================================================================ 07 feature library
def s07():
    sl = base(7, "03　产品功能 · 视频库")
    title(sl, "视频库：先让每一条证据都有来源", size=31)
    subtitle(sl, "本地教学视频的入口：看得见处理到哪、能不能用、从哪来。", y=1.84)
    pic(sl, SHOT / "real-library.png", 0.72, 2.26, 7.35, 4.13, bg=SURFACE)
    txt(sl, 0.78, 6.49, 7.3, 0.26, "真实后端截图：视频库（5 条就绪视频，真实首帧；4 段自制样片 + 1 段公开课节选）", size=7.8, color=MUTED, font=SANS)
    bullets = [
        ("01　进来就能用", "拖入 MP4 或在首页选择；probe → ASR → OCR → index 四阶段进度与失败原因都可见；失败可重试。"),
        ("02　来源可核对", "真实首帧封面、时长、语音/画面通道标记；每条证据都指向具体视频、具体版本。"),
        ("03　不重复劳动", "同文件 SHA-256 去重、解析结果缓存；服务重启后仍复用已建好的索引。"),
        ("04　核心离线", "模型、页面与索引都在本机；核心流程断网可用，仅选做拓展题可接外接 API。"),
    ]
    yy = 2.28
    for h, b in bullets:
        txt(sl, 8.35, yy, 4.25, 0.28, h, size=10.5, bold=True, color=INK, font=SANS)
        txt(sl, 8.35, yy + 0.3, 4.2, 0.66, b, size=8.5, color=MUTED, font=SANS, line_spacing=1.25)
        yy += 0.96
    txt(sl, 8.35, 6.1, 4.2, 0.5, "5 条就绪视频：demo 90 s · lecture_main 12:37 · blind_test 8:56 · new_demo 40 s · 真实公开课 10:00。", size=7.6, color=MUTED, font=SANS, line_spacing=1.25)
    set_notes(sl, "【约 25 秒 · 汇报人一 · 视频库】\n视频库是入口。拖入 MP4 就会自动走 probe、ASR、OCR、index 四个阶段，失败原因看得见；5 条就绪视频都有真实首帧、时长、语音和画面通道标记。\n它还有两个好处：同文件按 SHA-256 去重、结果缓存，服务重启后仍复用索引；模型只从本地 models 加载，断网也能演示。")


# ================================================================ 08 feature workbench
def s08():
    sl = base(8, "03　产品功能 · 证据工作台")
    title(sl, "工作台：一句记得的话，四种找法", size=31)
    subtitle(sl, "把“搜索框”做成一个可比较、可核对的工作台，而不是黑盒问答。", y=1.84)
    pic(sl, SHOT / "real-watch.png", 0.72, 2.26, 7.35, 4.13, bg=SURFACE)
    txt(sl, 0.78, 6.49, 7.3, 0.26, "真实后端截图：工作台（左播放器 + 字幕/关键画面；右提问与证据卡；当前为“语音+画面”）", size=7.8, color=MUTED, font=SANS)
    bullets = [
        ("四种模式，按证据来源切换", "关键词（无模型基线）/ 仅语音 / 仅画面 / 语音+画面（默认 fusion）；top-k 可选 1–10。"),
        ("同一问题，看见答案从哪来", "仅画面题：ASR 16.7% → OCR 100% → fusion 83.3%；改述题：OCR 83.3% > fusion 66.7%——融合不是每题最好。"),
        ("读屏友好的双通道", "左侧“字幕 / 关键画面”两个页签；关键帧可看 OCR 原文与同窗上下文，不必来回切窗。"),
        ("交互防错", "过期响应丢弃、IME 防误触；时间更新只做高亮，只有点击卡片/“回到原片”才 seek。"),
    ]
    yy = 2.28
    for h, b in bullets:
        txt(sl, 8.35, yy, 4.25, 0.28, h, size=10.5, bold=True, color=INK, font=SANS)
        txt(sl, 8.35, yy + 0.3, 4.2, 0.62, b, size=8.3, color=MUTED, font=SANS, line_spacing=1.22)
        yy += 0.98
    set_notes(sl, "【约 35 秒 · 汇报人一 · 证据工作台】\n工作台是整个产品的核心。左边是播放器，字幕和关键画面两个页签；右边是提问和证据卡。\n用户可以在四种模式间切换——关键词、仅语音、仅画面、语音+画面；这不是花哨的按钮，而是让用户看到“答案从哪来”。仅画面题，ASR 只有 16.7%，OCR 是 100%，融合 83.3%；改述题 OCR 反而高于融合——融合不是每题最好，我们如实展示。\n交互上，过期响应会丢弃、中文输入法不会误触发；只有点击才 seek，timeupdate 只做高亮。")


# ================================================================ 09 feature evidence card
def s09():
    sl = base(9, "03　产品功能 · 证据卡")
    title(sl, "一张证据卡，回答“凭什么信它”", size=32)
    subtitle(sl, "证据卡 = 时间 + 原文 + 同窗上下文 + 关键帧；再加一键回到原片。", y=1.84)
    pic(sl, SHOT / "real-watch-seek.png", 0.72, 2.26, 7.35, 4.13, bg=SURFACE)
    txt(sl, 0.78, 6.49, 7.3, 0.26, "真实截图：点击首条证据后回到 00:47（锚点 48.0 s，实测 seeked 误差 0 ms；目标页 00:46 首见）", size=7.7, color=MUTED, font=SANS)
    items = [
        ("01", "时间窗 + 锚点", "12 s 窗 / 6 s 步；ASR 取句首，OCR 取首见真实 PTS（2 s 延迟保留）。"),
        ("02", "原文 + 关键帧", "语音给 ASR 原句、画面给 OCR 原文；详情可看关键帧与三路分数。"),
        ("03", "同窗另一路上下文", "语音旁列同窗画面、画面旁列同窗语音；过长 3 行折叠。"),
        ("04", "一键回原片", "锚点 48.0 s、预播 47.0 s；点击才 seek，误差 0 ms；timeupdate 只高亮。"),
    ]
    for i, (n, h, b) in enumerate(items):
        yy = 2.28 + i * 0.86
        txt(sl, 8.42, yy, 0.38, 0.3, n, size=12.0, bold=True, color=VERM, font=NUM)
        txt(sl, 8.82, yy, 3.75, 0.28, h, size=11.2, bold=True, color=INK, font=SANS)
        txt(sl, 8.82, yy + 0.28, 3.72, 0.52, b, size=8.3, color=MUTED, font=SANS, line_spacing=1.2)
    line(sl, 8.42, 5.92, 12.55, 5.92, RULE, 0.75)
    txt(sl, 8.42, 6.0, 4.1, 0.7, "三态：证据充分 ok · 弱证据 weak · 未找到 empty。\n相似度只用于排序，**不是正确概率**；弱证据只供核对。", size=8.3, color=INK2, font=SANS, line_spacing=1.28)
    set_notes(sl, "【约 40 秒 · 汇报人一 · 证据卡】\n这张截图是真实的“点击之后”：播放器停在 00:47，来自 48.0 秒锚点的 1 秒预播，实测误差 0 毫秒。\n一张证据卡给四样东西：第一，时间窗和锚点；第二，原文和关键帧——语音给原句、画面给课件原文；第三，同窗的另一路上下文；第四，一键回到原片。\n我们还有三种状态：证据充分、弱证据、未找到。相似度只用于排序，不是正确概率；弱证据只供核对，空结果就直接说没找到。用户不需要相信我们，只需要能自己核对。")


# ================================================================ 10 feature report
def s10():
    sl = base(10, "03　产品功能 · 实验报告")
    title(sl, "实验报告：把“可信”做成可用的功能", size=31)
    subtitle(sl, "不是截图装饰，而是可以逐题点开、复算、回到原片的验收面板。", y=1.84)
    pic(sl, SHOT / "real-experiments.png", 0.72, 2.26, 7.35, 4.13, bg=SURFACE)
    txt(sl, 0.78, 6.49, 7.3, 0.26, "真实后端截图：实验报告（test_frozen_v1 主表；下方还有分题型与 120 条逐题明细）", size=7.8, color=MUTED, font=SANS)
    bullets = [
        ("一眼看懂", "test_frozen_v1 主表：Hit@1 / Hit@3、无答案误报、正例拒答、延迟；阈值与 config_hash 同屏。"),
        ("逐题可复算", "30 题 × 4 模式 = 120 条明细：锚点、标注区间、分数、命中；可筛选、可展开、可看 hits。"),
        ("失败不隐藏", "3 道 ok 但首条错、1 道 weak 正例；错题标注偏离距离并“查看视频”回工作台，带原 query 与 mode。"),
        ("版本可追溯", "run_id / config_hash / 阈值 / 生成时间；冻结后只报告一次，外测另账不改 latest。"),
    ]
    yy = 2.28
    for h, b in bullets:
        txt(sl, 8.35, yy, 4.25, 0.28, h, size=10.5, bold=True, color=INK, font=SANS)
        txt(sl, 8.35, yy + 0.3, 4.2, 0.66, b, size=8.3, color=MUTED, font=SANS, line_spacing=1.22)
        yy += 0.98
    rect(sl, 8.35, 6.28, 4.2, 0.5, VERM_SOFT)
    txt(sl, 8.5, 6.34, 3.92, 0.38, "老师可以用它验收，我们用它自查——这就是“可复算”的产品形态。", size=7.7, color=INK2, font=SANS, line_spacing=1.2)
    set_notes(sl, "【约 25 秒 · 汇报人一 · 实验报告】\n第三块产品功能是实验报告。它不是截图装饰，而是验收面板：主表一眼看懂 hit 率、误报、拒答和延迟；下面可以展开 120 条逐题明细，看到锚点、标注区间、分数和命中。\n失败不隐藏：3 道 status=ok 但首条错、1 道弱证据正例；错题能看到偏离距离，并一键“查看视频”回到工作台，带着原来的 query 和模式。版本、阈值、config_hash 都可追溯。")


# ================================================================ 11 new: handout + AI assistant
def s_new():
    sl = base(11, "03　产品功能 · 新增")
    title(sl, "再加两块：把视频变成一本书，把复习变成一条闯关路", size=27)
    subtitle(sl, "配套讲义 + AI 助教 · 知识点闯关——查到之后，还要能一关一关学完。", y=1.82)

    # left: handout
    card(sl, 0.72, 2.16, 5.78, 4.38, fill=SURFACE)
    txt(sl, 0.94, 2.28, 5.3, 0.3, "新增 01　配套讲义 · 视频 → 一本书", size=12.8, bold=True, color=VERM, font=SANS)
    txt(sl, 0.94, 2.6, 5.35, 0.3, "严格抽取：按课件页成章；课件原文 + 老师原话 + 关键帧；不生成、不改写。", size=8.0, color=MUTED, font=SANS)
    pic(sl, SHOT / "real-handout.png", 0.95, 2.92, 4.95, 2.78, bg=None)
    txt(sl, 0.95, 5.73, 5.3, 0.22, "真实后端 /handout/demo：4 章 · 4 张关键帧 · 6 道配套自测", size=7.2, color=MUTED, font=SANS)
    txt(sl, 0.95, 5.98, 5.32, 0.5, "· 下载 HTML（自包含，可打印 PDF）/ Word / Markdown\n· 书末 6 道自测；所有原文可回原片核对", size=8.0, color=INK2, font=SANS, line_spacing=1.28)

    # right: multi-agent assistant
    card(sl, 6.66, 2.16, 5.78, 4.38, fill=SURFACE)
    txt(sl, 6.88, 2.28, 5.3, 0.3, "新增 02　AI 助教 · 知识点闯关", size=12.8, bold=True, color=VERM, font=SANS)
    txt(sl, 6.88, 2.6, 5.38, 0.3, "基础题由本地规则出题；大模型只出选做的“拓展”；一次全对才解锁下一章。", size=7.8, color=MUTED, font=SANS)
    pic(sl, SHOT / "real-assistant.png", 6.89, 2.92, 4.95, 2.78, bg=None)
    txt(sl, 6.89, 5.73, 5.3, 0.22, "真实后端 /assistant：按章闯关 · 先看知识点再答题 · 一次全对解锁下一章", size=7.2, color=MUTED, font=SANS)
    txt(sl, 6.89, 5.98, 5.34, 0.5, "· 答错先回原文，再练一轮；一次全对才过关、解锁下一章\n· 过关后可做 1 道「拓展」（外接 API，标注原文依据）；问一句/计划在二级入口", size=7.5, color=INK2, font=SANS, line_spacing=1.25)

    txt(sl, 0.78, 6.66, 11.8, 0.26, "边界：讲义、基础题、问一句、计划均为本地规则；仅选做拓展题走外接 API（需联网/Key）；以原文为准。", size=8.4, color=MUTED, font=SANS)
    set_notes(sl, "【约 35 秒 · 汇报人一 · 产品功能 · 新增】\n查到之后，还要能学完：我们加了两个扩展功能。\n第一，配套讲义：把视频按课件页编排成一本“书”——封面、目录、章节扉页、课件原页、原文段落，书末有 6 道配套自测；可下载 HTML（可打印 PDF）/ Word / Markdown；严格抽取、不生成、不改写。\n第二，AI 助教改成“知识点闯关”：按讲义章节依次解锁；每章先看 2–4 个知识点，再做 2 道基础题；答错先给原文依据、再练一轮，一次全对才过关并解锁下一章。基础题由本地规则从课件原文生成；每章过关后还可以做一道选做的“拓展题”，由外接 DeepSeek API（OpenAI 兼容）根据本章知识点生成，并标注原文依据；密钥只存本地 .env，需联网。原来的“问一句 / 排个计划”收进右上角二级入口；五个本地角色和同学回答评议保留在二级页面，默认不显示。\n边界：讲义、基础题、问一句、计划是本地规则；只有可选的拓展题调用外接 API（需联网与本地 Key）；基础闯关断网也能玩；讲义是原文编排，不是教师官方教材。")


# ================================================================ 11 demo (now page 12)
def s11():
    sl = base(12, "04　现场演示")
    title(sl, "3 分钟，走一遍真实产品链路", size=32)
    subtitle(sl, "演示人：汇报人二　|　备用：截图回放 + 预置链接 + 启动演示.bat", y=1.84)
    steps = [
        ("01", "视频库", "5 条就绪视频（4 段自制 + 李宏毅公开课）；看真实首帧封面、时长、语音/画面通道。"),
        ("02", "搜 “Early Stopping”", "fusion → 证据充分；首条 48.0 s 画面证据；点“回到原片”跳 47 s，误差 0 ms。"),
        ("03", "切仅画面 / 仅语音", "仅画面 46.0 s 证据充分；仅语音 45.4 s 弱证据——同一题，两路证据的差别一目了然。"),
        ("04", "搜无答案", "“校园停车费是多少” → 弱证据（0.371 < 0.483），不编答案。"),
        ("05", "实验报告", "test_frozen_v1 主表、分题型、失败行；点“查看视频”带 query 回工作台。"),
        ("06", "可选：真实公开课", "搜 receptive field → 首条 05:12 ASR；同窗关键画面已清理成一行 RF 文案。"),
    ]
    for i, (n, h, b) in enumerate(steps):
        yy = 2.28 + i * 0.72
        txt(sl, 0.78, yy + 0.01, 0.42, 0.34, n, size=13.5, bold=True, color=VERM, font=NUM)
        txt(sl, 1.25, yy, 2.8, 0.3, h, size=12.2, bold=True, color=INK, font=SANS)
        txt(sl, 4.15, yy + 0.01, 5.55, 0.54, b, size=8.8, color=MUTED, font=SANS, line_spacing=1.2)
    line(sl, 0.78, 6.63, 9.9, 6.63, RULE, 0.75)
    txt(sl, 0.78, 6.7, 9.0, 0.26, "演示前 5 分钟：启动演示.bat → 确认“服务在线 · 离线” → 打开 demo 工作台预热一次。", size=8.2, color=MUTED, font=SANS)
    card(sl, 10.15, 2.28, 2.48, 3.9, fill=SURFACE)
    txt(sl, 10.36, 2.42, 2.05, 0.3, "演示保底", size=11, bold=True, color=VERM, font=SANS)
    txt(sl, 10.36, 2.78, 2.08, 3.1,
        "· 启动演示.bat\n   自检模型/端口，起服务并开浏览器\n· 预置 6 条链接\n   Early Stopping / 仅语音 / 改述 / 无答案 / 实验页 / 真实片段\n· 备用回放（截图+字幕 49 s）\n· 操作卡一页纸\n· 真实片段搜 receptive field",
        size=8.0, color=INK2, font=SANS, line_spacing=1.3)
    txt(sl, 10.36, 5.58, 2.05, 0.5, "若检索变慢：等预热或切 demo；先讲证据再操作。", size=7.6, color=MUTED, font=SANS, line_spacing=1.2)
    set_notes(sl, "【约 3 分钟 · 汇报人二 · 现场演示】\n1）打开视频库：5 条就绪视频，点 demo 的“打开工作台”。\n2）搜索框输入 Early Stopping，模式 fusion，点检索。结果“证据充分”，首条是第 3 页画面证据，锚点 48.0 s；点“回到原片”，视频从 47 s 播放（预播 1 s），实测误差 0 ms。\n3）切“仅画面”再搜，首条 46.0 s，证据充分；“仅语音”只有 0.323 的弱证据，45.4 s。说明画面信息有用。\n4）输入“校园停车费是多少”，得到弱证据 0.371，系统不编答案。\n5）打开实验报告：看 test_frozen_v1 主表与分题型；点 bt06 展开，能看到锚点与区间；点“查看视频”回到工作台。\n6）可选：打开李宏毅公开课，搜 receptive field，展示“同窗画面”已清理为一行。\n备用：如果现场网络/服务异常，直接播 docs/演示备用_截图回放.mp4（约 49 秒，截图+字幕）；启动演示.bat 自检模型与端口。")


# ================================================================ 12 proof 1: protocol + main results
def s12():
    sl = base(13, "05　可信度")
    title(sl, "可信不是自说自话：先定规矩，再只跑一次", size=29)
    subtitle(sl, "开发集选阈值，冻结测试只报告一次；真实素材另账、不参与调参。", y=1.82)
    blocks = [
        ("01　开发集 dev · 24 题", "demo 8 + lecture_main 16｜正例 18 / 无答案 6", "只用于选阈值与错误诊断", INK),
        ("02　冻结测试 test · 30 题", "blind_test（独立主题）｜每题型 6 题｜正例 24 / 无答案 6", "冻结后只跑一次：test_frozen_v1", VERM),
        ("03　真实外测 · 24 题", "李宏毅 CNN 10 分钟节选｜正例 18 / 无答案 6", "另账：事后标注、非独立盲标、不计主指标", MUTED),
    ]
    for i, (h, d, use, c) in enumerate(blocks):
        y = 2.22 + i * 0.92
        rect(sl, 0.72, y, 4.28, 0.82, SURFACE, line=RULE)
        rect(sl, 0.72, y, 0.06, 0.82, c)
        txt(sl, 0.92, y + 0.08, 3.9, 0.26, h, size=9.2, bold=True, color=INK, font=SANS)
        txt(sl, 0.92, y + 0.34, 3.95, 0.24, d, size=7.8, color=MUTED, font=SANS)
        txt(sl, 0.92, y + 0.57, 3.95, 0.22, use, size=8.0, bold=True, color=c if c != INK else INK2, font=SANS)
    txt(sl, 0.78, 5.08, 4.2, 0.24, "阈值（dev 选定）与配置身份", size=8.4, bold=True, color=VERM, font=SANS)
    txt(sl, 0.78, 5.36, 4.2, 0.5, "keyword 0.0909 · asr 0.6261\nocr 0.4602 · fusion 0.4828", size=9.0, color=INK2, font=SANS, line_spacing=1.35)
    txt(sl, 0.78, 5.98, 4.2, 0.6, "config_hash 9381f982d2a9bddb\npipeline_version 1.1；配置不一致 → 一律 weak", size=7.6, color=MUTED, font=SANS, line_spacing=1.3)
    # right main table
    order = ["keyword", "asr", "ocr", "fusion"]
    rows = []
    for m in order:
        r = M(m)
        x = XS["modes"][m]
        rows.append([MODE_CN[m], pct(r["hit_at_1"]), pct(r["hit_at_3"]), f"{x['mrr_at_3']:.3f}",
                     pct(r["false_accept"]), pct(r["positive_reject"]), f"{r['median_ms']:.0f} ms"])
    grid(sl, 5.2, 2.22, [1.62, 0.88, 0.88, 0.86, 0.78, 0.78, 0.9],
         ["模式", "Hit@1", "Hit@3", "MRR@3", "误报", "拒答", "延迟"], rows,
         row_h=0.4, header_h=0.34, font=9.4, header_font=8.2, highlight=3, aligns=["l", "c", "c", "c", "c", "c", "c"], pad=0.04)
    txt(sl, 5.2, 4.2, 7.2, 0.24, "test_frozen_v1 · 24 正例 + 6 无答案 · 延迟为服务端热身后的中位", size=7.8, color=MUTED, font=SANS)
    cards = [
        ("oracle 上界", "24/24 vs 20/24", "asr∨ocr 取优 24/24，fusion 20/24 → 还有 4 题、约 16.7 pp 的空间；瓶颈在融合/排序。"),
        ("McNemar 配对", "p = .625 / .375 / 1.000", "fusion vs keyword / asr / ocr：3胜1负、4胜1负、4胜3负；样本小，差异不显著。"),
        ("分题型的一个信号", "16.7% → 100%", "仅画面题：ASR 16.7% → OCR 100% → fusion 83.3%；改述题 OCR 83.3% > fusion 66.7%。"),
    ]
    big_sizes = [15.2, 12.6, 15.2]
    for i, (h, big, b) in enumerate(cards):
        x = 5.2 + i * 2.44
        card(sl, x, 4.58, 2.32, 1.55, fill=SURFACE)
        txt(sl, x + 0.16, 4.68, 2.05, 0.24, h, size=7.9, bold=True, color=VERM, font=SANS)
        txt(sl, x + 0.16, 4.92, 2.06, 0.44, big, size=big_sizes[i], bold=True, color=INK, font=NUM, line_spacing=1.02)
        txt(sl, x + 0.16, 5.4, 2.06, 0.7, b, size=7.1, color=MUTED, font=SANS, line_spacing=1.2)
    txt(sl, 5.2, 6.28, 7.3, 0.36, "“证据充分”不等于“首条正确”：3 道题 status=ok 但首条错；正例拒答 1/24；MRR 0.910 也是四模式最高；全部 120 条明细保留。", size=7.8, color=MUTED, font=SANS, line_spacing=1.2)
    set_notes(sl, "【约 30 秒 · 汇报人一 · 可信度】\n产品要可信，先看评测规矩：dev 24 题只选阈值；blind_test 30 题冻结后只跑一次；真实外测 24 题另账，不参与调参。\n主结果：fusion Hit@1 83.3%、Hit@3 100%、MRR 0.910、无答案误报 0/6、正例拒答 1/24、延迟 37 毫秒；keyword 75.0、asr 70.8、ocr 79.2。\n但别只看 Hit@1：oracle（asr 或 ocr 取优）24/24，fusion 20/24，还有 4 题空间；McNemar p 值都不显著，所以我们只说趋势；仅画面题 ASR 16.7% → OCR 100%，画面价值很直接。\n3 道 ok 但首条错，全部保留——status 只表示证据强弱，不是正确率。")


# ================================================================ 13 proof 2: real ext + ablation + self-check
def s13():
    sl = base(14, "05　可信度")
    title(sl, "走出白底课件：真实素材外测，以及我们主动拆台", size=28)
    subtitle(sl, "真实公开课 24 题另账；oracle 差距与 ASR 领域提示只用于诊断，不碰 test。", y=1.82)
    # real ext table
    txt(sl, 0.72, 2.18, 6.0, 0.26, "真实公开课外测 real_ext_v1 · 李宏毅 CNN 10 分钟节选（600 s）", size=8.8, bold=True, color=INK, font=SANS)
    rows = []
    for m in ["keyword", "asr", "ocr", "fusion"]:
        r = M(m, "all", EXT)
        ex = XSE["modes"][m]
        rows.append([MODE_CN[m], pct(r["hit_at_1"]), pct(r["hit_at_3"]), f"{ex['mrr_at_3']:.3f}", pct(r["false_accept"])])
    grid(sl, 0.72, 2.5, [1.75, 0.85, 0.85, 0.86, 1.0],
         ["模式", "Hit@1", "Hit@3", "MRR@3", "误报"], rows,
         row_h=0.34, header_h=0.3, font=8.8, header_font=7.8, highlight=3, aligns=["l", "c", "c", "c", "c"], pad=0.04)
    txt(sl, 0.78, 4.22, 5.82, 0.58, "24 题 = 18 正例 + 6 无答案；项目组事后标注、非独立盲标；不计入 54 题主结果、不参与调参。\nfusion vs keyword 9 胜 0 负（p=.0039）；mixed 2/4；rx07/rx15 被 OCR 单路反超；rx17 三路首条均未中。", size=7.2, color=MUTED, font=SANS, line_spacing=1.2)
    # ASR table
    if ASR:
        def total_cer(d):
            vals = [v for v in d.values() if isinstance(v, dict) and "cer" in v]
            num = sum(v["cer"] * v["ref_chars"] for v in vals)
            den = sum(v["ref_chars"] for v in vals)
            return num / den if den else None
        def hit_str(r):
            return f"{r['asr']['hit_at_1']*100:.1f}% / {r['fusion']['hit_at_1']*100:.1f}%"
        base_cer = total_cer(ASR["baseline"])
        rows2 = [["baseline", f"{base_cer*100:.1f}%", hit_str(ASR["baseline"]["retrieval"]), "—"]]
        for vn, label in (("prompt", "initial_prompt"), ("hotwords", "hotwords")):
            if vn in ASR["variants"]:
                vv = ASR["variants"][vn]
                rows2.append([label, f"{total_cer(vv['videos'])*100:.1f}%", hit_str(vv["retrieval"]), _delta_cer(base_cer, total_cer(vv["videos"]))])
        txt(sl, 0.72, 4.78, 6.0, 0.26, "Whisper 领域提示消融（dev-only；demo + lecture_main；不改主配置）", size=8.6, bold=True, color=INK, font=SANS)
        grid(sl, 0.72, 5.08, [1.25, 0.72, 1.7, 0.75],
             ["设置", "CER", "asr / fusion Hit@1", "ΔCER"], rows2,
             row_h=0.28, header_h=0.28, font=8.2, header_font=7.2, aligns=["l", "c", "c", "c"], pad=0.04)
        txt(sl, 0.78, 6.37, 5.75, 0.4, "hotwords 把 fusion 推到 88.9% 但 CER 5.5%→19.7%（转写退化）→ 不采用、不改主配置。", size=7.5, color=MUTED, font=SANS, line_spacing=1.2)
    # right: oracle gap + self-check
    card(sl, 6.95, 2.2, 5.65, 1.45, fill=SURFACE)
    txt(sl, 7.15, 2.32, 5.2, 0.24, "oracle 差距：下一步该往哪走", size=8.8, bold=True, color=VERM, font=SANS)
    txt(sl, 7.15, 2.58, 1.55, 0.48, "24/24", size=27, bold=True, color=INK, font=SERIF)
    txt(sl, 8.72, 2.6, 3.7, 0.54, "asr∨ocr 的 oracle；fusion 20/24\n还有 4 题空间 → 瓶颈在“怎么合”", size=9.6, color=INK2, font=SANS, line_spacing=1.28)
    txt(sl, 7.15, 3.22, 5.1, 0.32, "候选：cross-encoder 重排 / 学习式融合 / 查询路由——只在 dev 与新外部外测验证。", size=7.6, color=MUTED, font=SANS)
    txt(sl, 6.95, 3.86, 5.6, 0.26, "自我检查：不让自己骗自己", size=8.8, bold=True, color=VERM, font=SANS)
    checks = [
        "test 未参与调参；阈值用 dev；配置不一致一律 weak。",
        "oracle 只作诊断上界，不当作可实现成绩；不拿它替换主指标。",
        "置信区间、McNemar、失败样例、阈值敏感性全公开。",
        "真实外测另账；hotwords 未采用；失败样例全部保留。",
    ]
    txt(sl, 6.95, 4.18, 5.55, 1.45, "\n".join("· " + c for c in checks), size=8.7, color=INK2, font=SANS, line_spacing=1.36)
    rect(sl, 6.95, 5.75, 5.65, 0.86, VERM_SOFT)
    txt(sl, 7.13, 5.84, 5.3, 0.68, "**真实噪声也如实记录**：ASR 把 kernel 念成 carnal、neuron 成 NewRoll；OCR 的 0/1 网格产生 452 个孤立 token，公式/上下标不稳。", size=7.6, color=INK2, font=SANS, line_spacing=1.25)
    set_notes(sl, "【约 30 秒 · 汇报人一 · 可信度】\n受控样片都是合成白底课件，真实课堂到底行不行？我们拿李宏毅 CNN 10 分钟节选，事后标 24 题：fusion Hit@1 83.3%、Hit@3 94.4%、MRR .880、无答案误报 0/6；keyword 只有 33.3%；fusion 对 keyword 9 胜 0 负，p=.0039。边界要讲清：项目组事后标注、非独立盲标、不参与调参。\n再看我们怎么避免自欺：oracle 24/24 对 fusion 20/24，说明单路不弱，瓶颈在怎么合；下一步做重排/学习融合，只在 dev 和外测验证。\nWhisper 领域提示消融：baseline CER 5.5%；initial_prompt 6.3%、asr Hit@1 61.1→72.2；hotwords 19.7%、fusion 虽到 88.9% 但转写退化——所以不采用、不改主配置。\n真实噪声、失败样例、CI 和 McNemar 全公开。")


# ================================================================ 14 innovation 1
def s14():
    sl = base(15, "06　创新点")
    title(sl, "创新点（一）：让“找得到”变成“信得过”", size=31)
    subtitle(sl, "不是又训练一个模型——三条产品级创新，直接改变用户拿到的东西。", y=1.84)
    rows = [
        ("01", "证据式检索", "从“给答案”到“给证据”",
         "给一段总结或生成答案；用户只能选择相信。",
         "证据四元组：时间 + 原文 + 同窗上下文 + 关键帧；不生成答案；点击回原片。",
         "每个结论都能核对；敢用、能学会。"),
        ("02", "双路证据 · 四模式", "从“只搜字幕”到“听 + 看”",
         "只搜字幕或单一文本向量；画面术语、改述题容易漏。",
         "Whisper 语音 + RapidOCR 画面各自建索引；四模式并列可对照；0.8/0.2 融合。",
         "只在画面出现的词也搜得到；看见证据来源。"),
        ("03", "校准–冻结评测协议", "从“自报分数”到“可复算”",
         "自己报一个最好分数；失败不公开，外界无法复核。",
         "dev 24 选阈值；test 30 冻结只跑一次；config_hash 绑定；失败不删；实验报告逐题可复算。",
         "分数可验证、失败敢公开；老师可验收。"),
    ]
    for i, (n, h, tag, old, new, value) in enumerate(rows):
        y = 2.24 + i * 1.38
        card(sl, 0.72, y, 11.89, 1.22, fill=SURFACE)
        txt(sl, 0.94, y + 0.12, 0.42, 0.32, n, size=15, bold=True, color=VERM, font=NUM)
        txt(sl, 1.4, y + 0.1, 2.35, 0.32, h, size=14.2, bold=True, color=INK, font=SANS)
        txt(sl, 1.4, y + 0.46, 2.35, 0.24, tag, size=8.0, bold=True, color=VERM, font=SANS)
        txt(sl, 1.4, y + 0.78, 2.3, 0.3, "用户价值：" + value, size=7.2, color=MUTED, font=SANS, line_spacing=1.2)
        line(sl, 3.86, y + 0.14, 3.86, y + 1.07, RULE, 0.65)
        txt(sl, 4.04, y + 0.12, 2.85, 0.24, "常见做法", size=7.6, bold=True, color=MUTED, font=SANS)
        txt(sl, 4.04, y + 0.4, 2.85, 0.72, old, size=8.3, color=MUTED, font=SANS, line_spacing=1.24)
        line(sl, 7.0, y + 0.14, 7.0, y + 1.07, RULE, 0.65)
        txt(sl, 7.18, y + 0.12, 2.5, 0.24, "TimeSeek 的做法", size=7.6, bold=True, color=VERM, font=SANS)
        txt(sl, 7.18, y + 0.4, 5.2, 0.74, new, size=8.5, color=INK, font=SANS, line_spacing=1.26)
    line(sl, 0.72, 6.56, 12.61, 6.56, RULE, 0.75)
    txt(sl, 0.78, 6.67, 11.8, 0.3, "一句话：别人给答案，我们给能回到原片的证据。——创新不夸大：不新造模型，把组合、评测与交互做成产品能力。", size=9.8, color=INK2, font=SANS)
    set_notes(sl, "【约 30 秒 · 汇报人一 · 创新点】\n创新点分两页讲。先声明：我们没有提出新模型，也没有重训/微调；创新在设计、评测与交互。\n第一，证据式检索：从给答案到给证据，证据四元组加一键回原片；用户得到的是可核对，而不是只能相信。\n第二，双路证据与四模式：语音和画面各自建索引，四种模式并列对照；只在画面上出现的词也搜得到，还能看到答案从哪来。\n第三，校准–冻结评测协议：dev 选阈值、test 冻结只跑一次、config_hash 绑定、失败不删、逐题可复算。这把“自报分数”变成“可验收的产品能力”。")


# ================================================================ 15 innovation 2 + compare
def s15():
    sl = base(16, "06　创新点")
    title(sl, "创新点（二）：藏在体验背后的三条工程创新", size=30)
    subtitle(sl, "用户不一定看见它们，但每一次“找得到、对得上、敢相信”都靠它们。", y=1.84)
    cards = [
        ("04", "实测优先时间轴", "OCR 首见 46 s 就记 46 s，不把锚点挪进标注区间；锚点 48.0 s、预播 47.0 s；seek 误差 0 ms；46→48 s 的窗口效应也保留。"),
        ("05", "长视频 OCR 采样取舍", "2 s 采样 + 0.04 判页 + 10 s 强制 + 同页合并 + 页码过滤；主片 18,925 帧 → 14 次 OCR；真实课 300 候选 → 25 次。"),
        ("06", "证据式交互与不确定性", "ok / weak / empty；弱证据说明；过期响应丢弃；IME 防误触；OCR 展示清理；相似度不是概率；真实外测另账。"),
    ]
    for i, (n, h, b) in enumerate(cards):
        x = 0.72 + i * 4.04
        card(sl, x, 2.2, 3.82, 1.66, fill=SURFACE)
        txt(sl, x + 0.2, 2.31, 0.42, 0.3, n, size=13.5, bold=True, color=VERM, font=NUM)
        txt(sl, x + 0.66, 2.3, 3.0, 0.32, h, size=11.8, bold=True, color=INK, font=SANS)
        txt(sl, x + 0.2, 2.72, 3.4, 1.02, b, size=8.2, color=INK2, font=SANS, line_spacing=1.28)
    txt(sl, 0.78, 4.06, 8.0, 0.27, "与常见方案比，TimeSeek 的区别在哪里", size=9.4, bold=True, color=VERM, font=SANS)
    rows = [
        ["通用 RAG / 问答", "难精确到片段", "以文本为主", "少见失败公开", "可能编造；证据难回原片"],
        ["纯字幕搜索", "能跳时间", "搜不到画面字", "仅搜索词统计", "漏术语；改述/语义弱"],
        ["纯文本向量检索", "部分可跳", "搜不到画面字", "相似度可算", "没有证据卡与回看闭环"],
        ["TimeSeek", "能（锚点+预播）", "能（RapidOCR）", "能（冻结+逐题）", "小样本；融合/排序仍可改进"],
    ]
    grid(sl, 0.72, 4.36, [1.55, 1.55, 1.5, 1.5, 2.2, 3.59],
         ["方案", "能给原片证据", "能搜画面文字", "评测可复算", "主要局限"], rows,
         row_h=0.34, header_h=0.32, font=8.6, header_font=8.0, highlight=3, aligns=["l", "c", "c", "c", "l", "l"], pad=0.05)
    txt(sl, 0.78, 6.5, 11.8, 0.28, "六条创新 = 01 证据式检索 · 02 双路四模式 · 03 校准-冻结协议 · 04 实测优先时间轴 · 05 长视频 OCR 采样 · 06 证据式交互与不确定性。", size=8.0, color=MUTED, font=SANS)
    set_notes(sl, "【约 30 秒 · 汇报人一 · 创新点】\n另外三条工程创新藏在体验背后。\n第四，实测优先时间轴：OCR 第一次看到是 46 秒，就记 46 秒，不把锚点挪进标注区间；锚点和预播点分开，所以 48 秒锚点、47 秒起播，实测误差 0 毫秒。\n第五，长视频 OCR 采样取舍：2 秒采样、判页、10 秒强制、同页合并、页码过滤；主片 18,925 帧只触发 14 次 OCR；真实课 300 个候选只保留 25 次。\n第六，证据式交互与不确定性：三态、弱证据说明、过期响应丢弃、IME 防误触、OCR 展示清理。\n和 RAG、字幕搜索、纯文本向量检索相比，区别在最后一列：小样本与融合仍是我们的局限，但“能回原片、能搜画面字、评测可复算”是实打实的不同。")


# ================================================================ 16 limits + next
def s16():
    sl = base(17, "07　边界与下一步")
    title(sl, "主动说清边界，比藏起来更可信", size=31)
    subtitle(sl, "这些边界写在项目文档 §4.9 与每一份材料里；不夸大，是产品的一部分。", y=1.84)
    txt(sl, 0.78, 2.26, 5.7, 0.28, "还没做好的", size=9.4, bold=True, color=VERM, font=SANS)
    limits = [
        ("样片仍以合成为主", "受控 dev/test 是白底课件 + 合成语音；真实外测只有 1 段 10 分钟公开课、24 题，事后标注、非独立盲标。"),
        ("样本量小", "dev 24 / test 30 / 外测 24；1 题≈4.2 pp，95% CI 宽；无答案仅 6 题分母，0/6 不等于真实误报率 0。"),
        ("模型与融合误差", "ASR 对英文术语/口音会错字；OCR 对公式、上下标、0/1 网格不稳；固定 0.8/0.2 有窗口效应；阈值迁移偏保守。"),
        ("没有重训 / 核心不做生成式", "三个模型均为预训练推理，未重训/微调；核心问答不做生成式，RAG/Agent 未做；只有选做拓展题按需接外接 API。CPU 解析 10 分钟需 6–10 分钟。"),
    ]
    yy = 2.62
    for h, b in limits:
        rect(sl, 0.78, yy + 0.02, 0.055, 0.36, VERM)
        txt(sl, 0.98, yy, 5.45, 0.28, h, size=10.2, bold=True, color=INK, font=SANS)
        txt(sl, 0.98, yy + 0.3, 5.45, 0.62, b, size=8.2, color=MUTED, font=SANS, line_spacing=1.26)
        yy += 0.96
    line(sl, 6.9, 2.24, 6.9, 6.1, RULE, 0.75)
    txt(sl, 7.15, 2.26, 5.3, 0.28, "下一步（按优先级）", size=9.4, bold=True, color=VERM, font=SANS)
    nexts = [
        ("①", "扩大真实外测", "第二段不同讲者 + 独立盲标；把单片段外测变成可重复的评测集。"),
        ("②", "重排 / 学习式融合", "oracle 24/24 vs fusion 20/24 的 4 题空间；cross-encoder、查询路由，只在 dev + 新外测验证。"),
        ("③", "ASR 领域纠错", "更细的术语表与条件；继续不碰 test，领域提示只在 dev/外测做消融。"),
        ("④", "拓展题质量评测", "外接 API 只出选做拓展题，已校验原文依据；下一步做人工抽检与离线评测，不参与证据回答。"),
        ("⑤", "工程与体验", "证据导出、移动端、多浏览器；跨机从零复建与压力测试。"),
    ]
    yy = 2.63
    for n, h, b in nexts:
        txt(sl, 7.15, yy, 0.3, 0.28, n, size=12.5, bold=True, color=VERM, font=SANS)
        txt(sl, 7.5, yy, 5.0, 0.28, h, size=10.2, bold=True, color=INK, font=SANS)
        txt(sl, 7.5, yy + 0.29, 5.05, 0.38, b, size=8.1, color=MUTED, font=SANS, line_spacing=1.22)
        yy += 0.69
    rect(sl, 0.72, 6.26, 11.89, 0.58, VERM_SOFT)
    txt(sl, 0.96, 6.35, 11.4, 0.4, "**我们的底线**：不拿 test 调参；oracle 不当可实现成绩；失败样例全部保留；真实外测另账；所有补丁都写进 PROGRESS。", size=9.2, color=INK2, font=SANS)
    set_notes(sl, "【约 15 秒 · 汇报人一 · 边界】\n这一页主动说局限：样片以合成白底课件为主；真实外测只有一段 10 分钟公开课、24 题，事后标注、非独立盲标；样本小，1 题约 4.2 个百分点，CI 很宽。\n三个模型都是预训练推理，没有重训/微调，核心问答也没有做生成式；只有过关后的选做拓展题接外接 API，并校验原文依据；CPU 解析 10 分钟要 6–10 分钟。\n下一步：扩大真实外测、做 cross-encoder 重排或学习式融合（只在 dev 和外测验证）、ASR 纠错、拓展题抽检评测。底线：不拿 test 调参，失败全保留。")


# ================================================================ 17 team & close
def s17():
    sl = base(18, "08　团队")
    title(sl, "四个人，一条证据链", size=32)
    subtitle(sl, "XX组 · 成员A / B / C / D（姓名、学号待填）｜任务见《小组任务分工表》，个人贡献见四份《个人贡献说明》", y=1.8)
    team = [
        ("A", "组长 / 项目负责人", "总体方案、检索与评测主线、真实外测、统计复核、文档统稿与答辩", "方案 · 评测 · 统稿"),
        ("B", "语音与画面证据管线", "Whisper / RapidOCR、抽帧判页、时间对齐、样片与题库、真实素材整理", "管线 · 数据"),
        ("C", "前端与证据交互", "五页面（三核心 + 配套讲义 + AI 助教）、播放器联动、证据卡、实验报告、OCR 清理与 e2e", "前端 · 交互"),
        ("D", "测试、运行与材料复核", "pytest / e2e / doctor、运行说明、启动演示、材料清单与数字一致性", "验收 · 运行"),
    ]
    for i, (k, role, work, tag) in enumerate(team):
        x = 0.72 + i * 3.02
        card(sl, x, 2.24, 2.82, 2.12, fill=SURFACE)
        txt(sl, x + 0.2, 2.38, 0.42, 0.42, k, size=26, bold=True, color=VERM, font=SERIF)
        txt(sl, x + 0.68, 2.46, 2.0, 0.5, role, size=9.6, bold=True, color=INK, font=SANS, line_spacing=1.15)
        txt(sl, x + 0.2, 2.98, 2.47, 0.96, work, size=8.0, color=INK2, font=SANS, line_spacing=1.28)
        txt(sl, x + 0.2, 3.96, 2.4, 0.24, tag, size=7.8, bold=True, color=MUTED, font=SANS)
        txt(sl, x + 0.2, 4.14, 2.4, 0.2, "成员" + k + " · 姓名待填", size=7.6, color=MUTED, font=SANS)
    line(sl, 0.72, 4.62, 12.6, 4.62, INK, 1.1)
    txt(sl, 0.78, 4.76, 11.7, 0.8, "把“记得内容、找不到时间”，\n变成可以回看的证据。", size=27, bold=True, color=INK, font=SERIF, line_spacing=1.18)
    txt(sl, 0.78, 5.86, 7.2, 0.32, "谢谢，欢迎各位老师提问。", size=13, color=VERM, font=SANS)
    txt(sl, 0.78, 6.3, 8.0, 0.28, "开发中使用 AI 编程助手辅助实现与排版；选题、方案、标注、结果确认与提交由项目组负责。", size=7.8, color=MUTED, font=SANS)
    txt(sl, 8.4, 6.3, 4.2, 0.28, "TimeSeek 知识时光机 · XX组", size=9, color=MUTED, font=SANS, align=PP_ALIGN.RIGHT)
    set_notes(sl, "【约 10 秒 · 汇报人一 / 二 · 收束】\n最后介绍团队：成员 A 是组长/项目负责人，负责总体方案、检索与评测主线、真实外测与文档统稿；成员 B 负责语音与画面证据管线；成员 C 负责前端与证据交互；成员 D 负责测试、运行与材料复核。姓名、学号待补。\n最后一句：TimeSeek 把“记得内容、找不到时间”变成可以回看的证据。谢谢老师，欢迎提问。")


# ================================================================ backup: new features deep dive
def s18():
    sl = base(19, "备查　新增功能 · AI 助教")
    title(sl, "AI 助教新功能：本地出题、外接 API、按天排计划", size=29)
    subtitle(sl, "第 11 页的展开：基础题本地规则、拓展题外接 DeepSeek API、学习计划按最忙一天算；本页为答辩备查，不计入主讲 8:30。", y=1.82, size=10.2)
    cols = [
        (
            "01　知识点闯关",
            "基础题：本地规则",
            "一次全对才解锁",
            [
                "每章 2–4 个课件原文知识点 + 2 道基础题",
                "题干 / 选项 / 答案 / 依据都取自本章课件 OCR",
                "答错先看原文依据；一轮全对才过关并解锁下一章",
            ],
            "demo：4 章 · 13 个知识点 · 8 道基础题",
        ),
        (
            "02　外接 API 拓展",
            "拓展题：不部署本地千问",
            "默认 DeepSeek API",
            [
                "过关后选做，约 1–2 秒；标注「外接 API」与原文依据",
                "服务端校验题面 / 选项 / 答案 / 依据；拒绝自我更正选项",
                "Key 只在本地 .env；断网、401/403、429、超时只影响拓展题",
            ],
            "只外发本章知识点文本，不发视频/音频；无本地 Ollama 回退",
        ),
        (
            "03　学习计划",
            "排计划：按最忙一天算",
            "288 组组合 0 误判",
            [
                "自测题按标注页归章；缺页时按重叠最长，边界不重复",
                "每日预算看峰值；复盘时长计入总用时",
                "主片 3 天×30 分钟：29/33/25 分钟 → 第 2 天超 3 分钟",
            ],
            "不是教师官方安排；五角色与同学回答评议仍在二级入口",
        ),
    ]
    for i, (kicker, head, big, rows, foot) in enumerate(cols):
        x = 0.72 + i * 4.05
        card(sl, x, 2.2, 3.8, 4.06, fill=SURFACE)
        rect(sl, x + 0.22, 2.38, 0.055, 0.3, VERM)
        txt(sl, x + 0.38, 2.39, 3.2, 0.26, kicker, size=8.8, bold=True, color=VERM, font=SANS)
        txt(sl, x + 0.22, 2.73, 3.36, 0.34, head, size=13.5, bold=True, color=INK, font=SANS)
        txt(sl, x + 0.22, 3.1, 3.38, 0.44, big, size=16.2, bold=True, color=VERM, font=SANS)
        line(sl, x + 0.22, 3.62, x + 3.58, 3.62, RULE, 0.75)
        txt(sl, x + 0.22, 3.74, 3.36, 1.75, "\n".join("· " + r for r in rows), size=8.4, color=INK2, font=SANS, line_spacing=1.36, space_after=4)
        txt(sl, x + 0.22, 5.62, 3.36, 0.48, foot, size=7.2, color=MUTED, font=SANS, line_spacing=1.2)
    rect(sl, 0.72, 6.42, 11.89, 0.55, VERM_SOFT)
    txt(sl, 0.95, 6.5, 11.4, 0.38, "验证：pytest 74 项全过（含补充统计边界 4 项、学习计划回归 3 项）· UI e2e 26/26 · mock 28/28；外测补充统计按左闭右开区间修正。", size=8.2, color=INK2, font=SANS)
    set_notes(sl, "【备查 · 不计时 · 汇报人一】\n如果老师追问“新功能到底怎么做”，翻到这一页。\n1）知识点闯关：每章先看 2–4 个课件原文知识点，再做 2 道基础题；题干、选项、答案、依据都来自本章 OCR，答错先看原文依据，一轮全对才过关并解锁下一章。\n2）拓展题：过关后选做，默认接外接 DeepSeek API（OpenAI 兼容，约 1–2 秒）；服务端校验选项、答案和原文依据，拒绝自我更正选项；Key 只放本地 .env，未配置或断网、401/403、429、超时只影响拓展题；不保留本地 Ollama 回退。只外发本章知识点文本，不发视频/音频。\n3）学习计划：自测题按标注页归章、缺页按重叠最长；预算按最忙一天判断、复盘时长计入总用时；288 组组合验证 0 误判，主片 3 天×30 分钟时第 2 天 33 分钟会提示超时。\n质量：pytest 74 项全过（外测补充统计 4 项、学习计划 3 项回归）；追加测试可复算；外测补充统计按左闭右开区间修正（keyword MRR .389、ocr .648）。")


def build():
    set_meta()
    for fn in (s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s_new, s11, s12, s13, s14, s15, s16, s17, s18):
        fn()
    out = OUT / "XX组_TimeSeek知识时光机_项目展示.pptx"
    prs.save(out)
    print("saved", out, "slides", len(prs.slides))


if __name__ == "__main__":
    build()
