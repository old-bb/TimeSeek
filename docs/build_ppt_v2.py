# -*- coding: utf-8 -*-
"""Build the redesigned 14-slide editorial deck (PPTX).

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
    txt(slide, 11.65, 7.14, 0.96, 0.24, f"{num:02d} / 14", size=8.5, color=MUTED if not dark else RULE, font=NUM, align=PP_ALIGN.RIGHT)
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


# ================================================================ 01 cover
def s01():
    sl = base(1)
    line(sl, 0.72, 0.62, 12.61, 0.62, RULE, 0.75)
    txt(sl, 0.78, 1.02, 7.0, 0.3, "TimeSeek 知识时光机 · 项目展示", size=10.5, bold=True, color=VERM, font=SANS)
    txt(sl, 0.74, 1.52, 7.1, 0.8, "把长视频，", size=46, bold=True, color=INK, font=SERIF, line_spacing=1.02)
    txt(sl, 0.74, 2.36, 7.3, 0.8, "变成可以回看的证据", size=46, bold=True, color=INK, font=SERIF, line_spacing=1.02)
    txt(sl, 0.78, 3.48, 6.3, 0.78, "TimeSeek 知识时光机\n基于多模态语义融合的长视频知识定位与智能追溯系统", size=12.5, color=INK2, font=SANS, line_spacing=1.35)
    line(sl, 0.78, 4.55, 6.55, 4.55, INK, 1.1)
    txt(sl, 0.78, 4.72, 6.0, 0.32, "《深度学习实践》期末项目", size=10.5, bold=True, color=INK2, font=SANS)
    txt(sl, 0.78, 5.07, 6.2, 0.3, "XX组　成员A / B / C / D（姓名、学号待填）", size=9.6, color=MUTED, font=SANS)
    txt(sl, 0.78, 5.38, 6.0, 0.3, "2026 年 12 月", size=9.6, color=MUTED, font=SANS)
    # right screenshot card
    rect(sl, 7.55, 1.02, 5.14, 3.02, SURFACE, line=RULE)
    pic(sl, SHOT / "real-watch.png", 7.64, 1.11, 4.96, 2.84)
    txt(sl, 7.60, 4.12, 5.05, 0.26, "真实后端截图：证据工作台（2026-12-27）", size=7.8, color=MUTED, font=SANS)
    for i, (n, l) in enumerate([("83.3%", "fusion Hit@1 · 冻结 test"), ("100%", "Hit@3 · 24 正例"), ("0 / 6", "无答案误报")]):
        xx = 7.6 + i * 1.72
        stat(sl, xx, 4.62, 1.68, n, l, color=VERM if i == 0 else INK, num_size=23, label_size=8.0)
    txt(sl, 7.6, 5.62, 5.0, 0.3, "54 题人工标注 · 4 种检索模式 · 3 个本地模型 · 100% 离线", size=8.5, color=MUTED, font=SANS)
    line(sl, 7.6, 6.02, 12.45, 6.02, RULE, 0.75)
    txt(sl, 7.6, 6.14, 5.0, 0.3, "证据优先 · 检索与生成分离", size=9, bold=True, color=VERM, font=SANS)
    txt(sl, 0.78, 6.3, 6.3, 0.3, "不生成答案。只把原话、画面、时间找出来，点一下回到原片。", size=10, color=MUTED, font=SANS)
    set_notes(sl, "【开场 · 约 30 秒 · 汇报人一】\n各位老师好。我们的题目是 TimeSeek 知识时光机——基于多模态语义融合的长视频知识定位与智能追溯系统。\n一句话：学习者常常只记得内容、忘了时间。我们把长视频做成两条可检索的证据链，用一句话找到那一分钟，给出原话/画面原文/关键帧，点一下回到原片。\n先给三个数字：冻结测试上 fusion Hit@1 83.3%、Hit@3 100%、无答案误报 0/6。接下来用 12 分钟讲清：问题、怎么做、怎么测、以及我们主动保留的失败与边界。")


# ================================================================ 02 problem
def s02():
    sl = base(2, "01　问题")
    title(sl, "记得内容，忘了时间。")
    subtitle(sl, "长课程复习的困境，不是“没学过”，而是“想回看时找不到”。", y=1.85)
    # quote card
    card(sl, 0.72, 2.5, 5.35, 2.62, fill=SURFACE, accent=VERM)
    txt(sl, 1.02, 2.72, 4.8, 0.28, "一个真实的复习瞬间", size=9.5, bold=True, color=VERM, font=SANS)
    txt(sl, 1.02, 3.12, 4.8, 1.3, "“训练集表现越来越好，\n换一批数据却变差。”", size=26, bold=True, color=INK, font=SERIF, line_spacing=1.28)
    txt(sl, 1.02, 4.56, 4.8, 0.3, "—— 这句话，在视频第几分钟？", size=11.5, color=MUTED, font=SANS)
    # three pains
    pains = [
        ("拖进度条", "12 分钟视频、几十页课件；来回找一句话，复习节奏被打断。"),
        ("只搜字幕", "老师没念、只在课件上写的词（Early Stopping、√d_k、64 neurons）永远搜不到。"),
        ("直接问大模型", "答案看着顺，但可能编造；无法精确回到第几秒、哪一页去核对。"),
    ]
    for i, (h, b) in enumerate(pains):
        yy = 2.5 + i * 0.9
        txt(sl, 6.45, yy + 0.02, 0.42, 0.36, f"0{i+1}", size=16, bold=True, color=VERM, font=NUM)
        txt(sl, 6.95, yy, 2.0, 0.34, h, size=14.5, bold=True, color=INK, font=SANS)
        txt(sl, 6.95, yy + 0.36, 5.6, 0.42, b, size=10.2, color=MUTED, font=SANS, line_spacing=1.2)
    line(sl, 6.45, 5.35, 12.45, 5.35, RULE, 0.75)
    txt(sl, 6.45, 5.5, 5.9, 0.9, "我们的定位：**不生成答案**。\n只检索并呈现：时间窗、锚点、原话/画面原文、关键帧——以及回原片。", size=12.5, color=INK2, font=SANS, line_spacing=1.35)
    set_notes(sl, "【约 50 秒 · 汇报人一】\n先讲痛点。这句话大家可能都记得，但想回看时只能拖进度条。\n现有做法各缺一块：只搜字幕会漏掉老师口音/漏字，更搜不到只在课件上的英文术语；直接问大模型，答案可能编造，也不能精确跳到原片。\n所以我们的定位很克制：不生成答案，只把原话、画面、时间、关键帧找出来，一键回看。\n接下来看它怎么工作。")


# ================================================================ 03 solution
def s03():
    sl = base(3, "02　方案")
    title(sl, "把长视频，拆成两条可检索的证据链", size=30)
    subtitle(sl, "语音 + 画面 → 统一毫秒时间轴 → 四模式检索 → 证据卡；单机、离线、网页与评测共用同一个 SearchService。", y=1.78)
    pic(sl, FIG / "fig2_dataflow.png", 0.95, 2.22, 11.45, 4.42)
    txt(sl, 0.78, 6.68, 11.8, 0.28, "离线：模型只从 models/ 加载，不调用外部 API；5 段视频（4 段自制样片 + 1 段公开课节选）均为本机实测。", size=8.6, color=MUTED, font=SANS)
    set_notes(sl, "【约 65 秒 · 汇报人一】\n一张图讲方案。L0 原始视频；L1 两条证据链：语音用 Whisper-small 转成带时间戳的句子 aN，画面每 2 秒采样、判页后用 RapidOCR 得到页面 oN；L2 统一成整数毫秒，建 12 秒窗/6 秒步的滑窗，再算 BGE 512 维向量；L3 四模式检索与证据卡。\n关键点：时间轴统一、区间左闭右开；网页和离线评测走同一个 SearchService；所有数据与模型在本机，离线可跑。")


# ================================================================ 04 DL map
def s04():
    sl = base(4, "03　深度学习")
    title(sl, "深度学习用在哪：听、看、找", size=32)
    subtitle(sl, "三个本地预训练模型做推理；不重训、不微调，也不把规则伪装成“学习”。", y=1.82)
    cards = [
        ("01", "听", "语音转写", "Whisper-small", "faster-whisper 1.2.1 · CTranslate2",
         ["Encoder–Decoder Transformer", "80 维 log-Mel · 词级时间戳", "VAD · beam 3 · 中文 zh"],
         "16 kHz 音频 → 带起止毫秒的语音句 aN", "CPU int8 · 约 486 MB · 修订 536b0662"),
        ("02", "看", "课件文字", "RapidOCR", "rapidocr-onnxruntime 1.4.4 · PP-OCR",
         ["文本检测 + 文本识别 + 方向分类", "ONNX Runtime · CPU", "2 s 采样 / 判页 0.04 / 10 s 强制 / 置信 0.55"],
         "关键帧（最长边 1600 px）→ 页面文本 oN", "模型随包 · 主片 14 页 / 真实课 25 页"),
        ("03", "找", "语义向量", "BGE-small-zh-v1.5", "BAAI · sentence-transformers",
         ["BERT 类 Transformer 编码器", "对比学习预训练 · 512 维 L2 归一化", "查询前缀 · 384 token 切块 / 32 重叠"],
         "查询 / 窗口文本 → 向量 → 余弦相似度", "CPU · 约 96 MB · 修订 7999e1d3"),
    ]
    for i, (num, verb, role, model, sub, lines, io, cfg) in enumerate(cards):
        x = 0.72 + i * 4.04
        card(sl, x, 2.3, 3.8, 3.6, fill=SURFACE)
        txt(sl, x + 0.25, 2.46, 0.6, 0.5, num, size=24, color=VERM, font=NUM)
        txt(sl, x + 0.9, 2.46, 1.0, 0.5, verb, size=26, bold=True, color=INK, font=SERIF)
        txt(sl, x + 0.27, 3.02, 3.3, 0.28, role, size=9.5, bold=True, color=VERM, font=SANS)
        txt(sl, x + 0.27, 3.3, 3.35, 0.42, model, size=17.5, bold=True, color=INK, font=SANS)
        txt(sl, x + 0.27, 3.7, 3.35, 0.26, sub, size=8.0, color=MUTED, font=SANS)
        txt(sl, x + 0.27, 4.08, 3.35, 1.0, "\n".join("· " + t for t in lines), size=8.8, color=INK2, font=SANS, line_spacing=1.25)
        txt(sl, x + 0.27, 5.14, 3.35, 0.4, io, size=9.0, color=INK, font=SANS, line_spacing=1.18)
        txt(sl, x + 0.27, 5.56, 3.35, 0.26, cfg, size=7.8, color=MUTED, font=SANS)
    line(sl, 0.72, 6.12, 12.61, 6.12, RULE, 0.75)
    txt(sl, 0.78, 6.25, 11.8, 0.62, "模型之外是规则与校准：**keyword 是无模型字面基线**；12 s/6 s 窗口、**0.8×强路+0.2×弱路**、阈值 0.4828 都是固定规则/开发集校准，不是学习参数。\n真实素材上的噪声：ASR 把 kernel 念成 carnal、neuron 成了 NewRoll；OCR 的公式与 0/1 网格不稳——这些边界我们在后面如实报告。", size=8.9, color=INK2, font=SANS, line_spacing=1.3)
    set_notes(sl, "【约 70 秒 · 汇报人一】\n很多同学会问：深度学习具体用在哪？三处。\n听：Whisper-small 的 Encoder–Decoder Transformer，CPU int8、VAD、词级时间戳，把 16k 音频转成带时间的句子。\n看：RapidOCR，PP-OCR 的检测+识别+方向分类，关键帧最长边 1600，按 2 秒采样/判页/置信度 0.55 过滤。\n找：BGE-small-zh-v1.5，BERT 类对比学习编码器，512 维归一化向量，查询前缀与余弦检索。\n边界要主动说：三个都是预训练模型推理，我们没有重训/微调；keyword 是无模型基线；融合权重、窗口、阈值是规则和校准，不是学习参数。")


# ================================================================ 05 evidence card
def s05():
    sl = base(5, "04　产品")
    title(sl, "一张证据卡，回答“凭什么信它”", size=32)
    subtitle(sl, "不是给一段生成答案，而是给可核对的四种东西：时间、原文、上下文、关键帧。", y=1.82)
    pic(sl, SHOT / "real-watch.png", 0.72, 2.28, 7.35, 4.13, bg=SURFACE)
    # right column
    items = [
        ("01", "时间窗 + 锚点", "12 s 窗、6 s 步；ASR 取句首，OCR 取首见页面的真实 PTS（2 s 观测延迟保留）。"),
        ("02", "原话 / 画面原文", "语音证据给 ASR 原句；画面证据给 OCR 原文；详情里可看关键帧与三路分数。"),
        ("03", "同窗另一路上下文", "语音证据旁列“同窗画面”，画面证据旁列“同窗语音”；过长 3 行折叠。"),
        ("04", "一键回原片", "点击才 seek；实测 seeked 误差 0 ms；timeupdate 只做高亮，不反向跳转。"),
    ]
    for i, (n, h, b) in enumerate(items):
        yy = 2.32 + i * 0.9
        txt(sl, 8.42, yy, 0.38, 0.3, n, size=12.5, bold=True, color=VERM, font=NUM)
        txt(sl, 8.82, yy, 3.7, 0.3, h, size=11.6, bold=True, color=INK, font=SANS)
        txt(sl, 8.82, yy + 0.3, 3.65, 0.55, b, size=8.4, color=MUTED, font=SANS, line_spacing=1.2)
    line(sl, 8.42, 6.02, 12.55, 6.02, RULE, 0.75)
    txt(sl, 8.42, 6.12, 4.1, 0.72, "相似度只用于排序，**不是正确概率**。\n弱证据只供核对；空结果直接说“没找到”。", size=9.2, color=INK2, font=SANS, line_spacing=1.32)
    txt(sl, 0.78, 6.52, 7.2, 0.3, "工作台：左 64% 播放器 + 字幕/关键画面页签，右 36% 提问与证据卡。", size=8.2, color=MUTED, font=SANS)
    set_notes(sl, "【约 55 秒 · 汇报人一】\n这是真实后端截图。左侧播放器、字幕和关键画面两个页签；右侧提问和证据卡。\n一张卡给四样东西：时间窗与锚点；主证据原文（老师口播或课件文字）；同窗另一路上下文；关键帧与三路分数。\n点击卡片才 seek，实测 seeked 误差 0 毫秒；timeupdate 只做高亮不反向跳。相似度只用于排序，不是正确概率；弱证据只供核对，空结果直接说没找到。")


# ================================================================ 06 demo
def s06():
    sl = base(6, "05　现场演示")
    title(sl, "3 分钟，走一遍真实链路", size=32)
    subtitle(sl, "演示人：汇报人二　|　备用方案：截图回放 + 预置链接 + 启动演示.bat", y=1.84)
    steps = [
        ("01", "视频库", "5 条就绪视频（4 段自制 + 李宏毅公开课）；看真实首帧封面、时长、语音/画面通道。"),
        ("02", "搜 “Early Stopping”", "fusion → 证据充分；首条 48.0 s 画面证据；点“回到原片”跳 47 s，误差 0 ms。"),
        ("03", "切仅画面 / 仅语音", "同一问题不同证据来源；缺通道时按钮禁用并提示，不硬凑结果。"),
        ("04", "搜无答案", "“校园停车费是多少” → 弱证据/空结果，不编答案。"),
        ("05", "实验报告", "test_frozen_v1 主表、分题型、失败行；点“查看视频”带 query 回工作台。"),
    ]
    for i, (n, h, b) in enumerate(steps):
        yy = 2.36 + i * 0.82
        txt(sl, 0.78, yy + 0.02, 0.42, 0.36, n, size=14, bold=True, color=VERM, font=NUM)
        txt(sl, 1.25, yy, 2.8, 0.3, h, size=12.8, bold=True, color=INK, font=SANS)
        txt(sl, 4.15, yy + 0.02, 5.55, 0.56, b, size=9.0, color=MUTED, font=SANS, line_spacing=1.2)
    line(sl, 0.78, 6.5, 9.9, 6.5, RULE, 0.75)
    txt(sl, 0.78, 6.58, 9.0, 0.28, "演示前 5 分钟：doctor 自检 → 确认健康灯“服务在线 · 离线” → 打开 demo 工作台。", size=8.5, color=MUTED, font=SANS)
    # backup card
    card(sl, 10.15, 2.36, 2.48, 3.65, fill=SURFACE)
    txt(sl, 10.36, 2.5, 2.05, 0.3, "演示保底", size=11, bold=True, color=VERM, font=SANS)
    txt(sl, 10.36, 2.86, 2.08, 2.9,
        "· 启动演示.bat\n   自检模型/端口，起服务并开浏览器\n· 预置 3 条问题\n   Early Stopping / 早停 / 无答案\n· 备用回放（截图+字幕）\n· 现场卡：操作卡一页纸\n· 真实片段\n   搜 receptive field 看同窗画面",
        size=8.0, color=INK2, font=SANS, line_spacing=1.3)
    txt(sl, 10.36, 5.55, 2.05, 0.3, "若检索变慢：等预热或切 demo；先讲证据再操作。", size=7.6, color=MUTED, font=SANS)
    set_notes(sl, "【约 3 分钟 · 汇报人二 · 现场演示】\n1）打开视频库：5 条就绪视频，点 demo 的“打开工作台”。\n2）搜索框输入 Early Stopping，模式 fusion，点检索。结果“证据充分”，首条是第 3 页画面证据，锚点 48.0 s；点“回到原片”，视频从 47 s 播放（预播 1 s），实测误差 0 ms。\n3）切“仅画面”再搜，首条 46.0 s；“仅语音”只有 0.323 的弱证据。说明画面信息有用。\n4）输入“校园停车费是多少”，得到弱证据/空结果，系统不编答案。\n5）打开实验报告：看 test_frozen_v1 主表与分题型；点 bt06 展开，能看到锚点与区间；点“查看视频”回到工作台。\n6）可选：打开李宏毅公开课，搜 receptive field，展示“同窗画面”已清理为一行。\n备用：如果现场网络/服务异常，直接播 docs/演示备用_截图回放.mp4（约 49 秒，截图+字幕）；启动演示.bat 自检模型与端口。")


# ================================================================ 07 protocol
def s07():
    sl = base(7, "06　评测协议")
    title(sl, "先在小开发集定阈值，再对盲测只跑一次", size=30)
    subtitle(sl, "测试视频与开发视频按主题分开；冻结后不改题、不删失败；真实素材外测另账。", y=1.82)
    # three blocks
    blocks = [
        ("dev 开发集", "24 题", "demo 8 + lecture_main 16\n正例 18 / 无答案 6", "只用于选阈值与错误诊断", INK),
        ("test 冻结测试", "30 题", "blind_test（文本表示与注意力）\n每题型 6 题：正例 24 / 无答案 6", "冻结后只报告一次：test_frozen_v1", VERM),
        ("real_ext 外部外测", "24 题", "李宏毅 CNN 10 分钟节选\n正例 18 / 无答案 6", "另账：不参与调参，不计入 54 题主结果", MUTED),
    ]
    for i, (lab, n, detail, use, c) in enumerate(blocks):
        x = 0.72 + i * 4.04
        card(sl, x, 2.34, 3.8, 2.75, fill=SURFACE)
        txt(sl, x + 0.24, 2.48, 2.8, 0.26, lab, size=9.5, bold=True, color=c, font=SANS)
        txt(sl, x + 0.24, 2.8, 1.4, 0.6, n, size=32, bold=True, color=INK, font=SERIF)
        txt(sl, x + 0.24, 3.55, 3.3, 0.78, detail, size=8.6, color=INK2, font=SANS, line_spacing=1.3)
        txt(sl, x + 0.24, 4.44, 3.3, 0.45, use, size=8.2, color=MUTED, font=SANS, line_spacing=1.2)
    # thresholds table
    txt(sl, 0.72, 5.3, 6.2, 0.26, "开发集校准结果（目标 = 正例通过比例与无答案拦截比例的均值）", size=9, bold=True, color=INK, font=SANS)
    rows = [[m, f"{CAL['thresholds'][m]:.6f}"] for m in MODES]
    grid(sl, 0.72, 5.66, [2.25, 1.7], ["模式", "选定阈值"], rows, row_h=0.3, header_h=0.26, font=9.2, header_font=8.5, aligns=["l", "c"], pad=0.04)
    txt(sl, 5.7, 5.66, 3.0, 1.1, "config_hash\n9381f982d2a9bddb\npipeline_version 1.1", size=8.8, color=INK2, font=SANS, line_spacing=1.35)
    # right callout
    rect(sl, 9.0, 5.18, 3.6, 1.55, VERM_SOFT)
    txt(sl, 9.2, 5.3, 3.25, 1.35, "**代价与规矩**\n· test 未参与任何阈值/权重选择\n· 配置不一致 → 一律 weak\n· 54 题全部保留，失败不删\n· 真实外测不改写 latest 指针", size=8.4, color=INK2, font=SANS, line_spacing=1.35)
    set_notes(sl, "【约 55 秒 · 汇报人一】\n评测协议是三条线：dev 24 题只用来选阈值；blind_test 30 题是独立主题，冻结后只跑一次；真实素材 24 题另账，不参与调参。\n阈值选法写得很具体：候选是 dev 首条最终分的去重值加一档；目标 = 正例通过率与无答案拦截率的平均；同分取高阈值。结果：keyword .0909、asr .6261、ocr .4603、fusion .4828。\n两个诚实点：dev 从原设计 8 题扩到了 24 题，我们在文档里写明；真实素材外测不覆盖 reports/latest.json，实验页始终看 test_frozen_v1。\n失败全保留，没有删题。")


# ================================================================ 08 main results
def s08():
    sl = base(8, "06　结果")
    title(sl, "主结果：fusion 83.3% / Hit@3 100%，但不是“全线第一”", size=27)
    subtitle(sl, "test_frozen_v1 · 24 正例 + 6 无答案 · 阈值来自 dev · 延迟为服务端热身后中位", y=1.76)
    order = ["keyword", "asr", "ocr", "fusion"]
    rows = []
    for m in order:
        r = M(m)
        x = XS["modes"][m]
        rows.append([MODE_CN[m], pct(r["hit_at_1"]), pct(r["hit_at_3"]), f"{x['mrr_at_3']:.3f}",
                     pct(r["false_accept"]), pct(r["positive_reject"]), f"{r['median_ms']:.0f} / {r['p95_ms']:.1f} ms"])
    grid(sl, 0.72, 2.28, [2.35, 0.95, 0.95, 0.95, 1.05, 1.0, 1.7],
         ["模式", "Hit@1", "Hit@3", "MRR@3", "无答案误报", "正例拒答", "延迟 中位 / P95"], rows,
         row_h=0.43, header_h=0.36, font=10.1, header_font=8.6, highlight=3, aligns=["l", "c", "c", "c", "c", "c", "c"], pad=0.05)
    # insight cards
    cards = [
        ("oracle 上界", "asr ∨ ocr = 24/24", "fusion 20/24 → 还有 4 题、约 16.7 pp 的空间；瓶颈在融合/排序，不在单路。"),
        ("配对检验（McNemar）", "p = .625 / .375 / 1.000", "fusion vs keyword / asr / ocr：3胜1负、4胜1负、4胜3负；样本小，差异不显著。"),
        ("不要只看 Hit@1", "MRR@3 = 0.910", "fusion 0.910 > ocr 0.868 > keyword 0.833 > asr 0.785；1 题 ≈ 4.2 pp，CI 宽。"),
    ]
    for i, (h, big, b) in enumerate(cards):
        x = 0.72 + i * 4.04
        card(sl, x, 4.68, 3.8, 1.56, fill=SURFACE)
        txt(sl, x + 0.22, 4.8, 3.35, 0.24, h, size=8.6, bold=True, color=VERM, font=SANS)
        txt(sl, x + 0.22, 5.08, 3.35, 0.4, big, size=18, bold=True, color=INK, font=NUM)
        txt(sl, x + 0.22, 5.52, 3.4, 0.66, b, size=8.0, color=MUTED, font=SANS, line_spacing=1.22)
    txt(sl, 0.78, 6.55, 11.7, 0.28, "“证据充分” ≠ “首条正确”：test 中 3 道题 status=ok 但首条错；阈值只表示证据强弱。全部 120 条逐题明细保留在 reports/test_frozen_v1/predictions.jsonl。", size=8.3, color=MUTED, font=SANS)
    set_notes(sl, "【约 70 秒 · 汇报人一】\n主表：fusion Hit@1 83.3%、Hit@3 100%、无答案误报 0/6、正例拒答 1/24、延迟中位 37 毫秒；keyword 75.0、asr 70.8、ocr 79.2。\n但别只看 Hit@1：MRR@3 fusion 0.910，也是最高；oracle 上界（asr 或 ocr 取优）24/24，而 fusion 20/24，说明还有 4 题空间，主要出在融合与排序。\n配对检验 p 值 .625/.375/1.000，不显著；1 题约 4.2 个百分点，95% CI 大幅重叠。所以我们只说“趋势更好”，不说“显著超过”。\n还有 3 道题 status=ok 但首条错——status 只表示证据强弱，不是正确率。")


# ================================================================ 09 types & failure
def s09():
    sl = base(9, "06　结果")
    title(sl, "分题型看：画面对“仅画面题”是决定性的", size=30)
    subtitle(sl, "总表会平均掉差异；拆开题型，才能看清两路模型各自在哪类问题上值钱。", y=1.8)
    pic(sl, FIG / "fig5_type_heatmap.png", 0.72, 2.32, 6.04, 3.15)
    txt(sl, 0.78, 5.56, 5.9, 0.26, "分题型 Hit@1（每题型 6 题）；颜色越深越高", size=8.0, color=MUTED, font=SANS)
    bullets = [
        ("仅画面题：", "ASR **16.7%** → OCR **100%** → fusion 83.3%（画面信息有用的直接证据）"),
        ("两路上下文：", "fusion **100%**；原词题 keyword / ASR 均 100%；无答案四模式均 0/6 误报。"),
        ("改述题：", "OCR 83.3% > fusion 66.7%——融合并非每题最好，0.8 的强 ASR 可能拖累。"),
        ("失败样例：", "bt06/bt09/bt10 = ok 但首条错；bt13 = 唯一 weak 正例；q01 出现 46→48 s 窗口效应。"),
    ]
    yy = 2.32
    for h, b in bullets:
        txt(sl, 7.0, yy, 5.45, 0.28, "● " + h, size=10.2, bold=True, color=INK, font=SANS)
        txt(sl, 7.25, yy + 0.28, 5.25, 0.7, b, size=8.8, color=INK2, font=SANS, line_spacing=1.24)
        yy += 0.87
    rect(sl, 7.0, 5.94, 5.5, 0.76, VERM_SOFT)
    txt(sl, 7.18, 6.05, 5.2, 0.58, "**为什么失败值得保留？** 仅语音首条在 bt06 正确、仅画面在 bt09/bt10 正确——说明单路不差，问题在“怎么合”。", size=8.3, color=INK2, font=SANS, line_spacing=1.22)
    set_notes(sl, "【约 65 秒 · 汇报人一】\n按题型拆开更有信息量：\n仅画面题，ASR 只有 16.7%，OCR 100%，fusion 83.3%——这是画面通道价值的直接证据。\n两路上下文题 fusion 100%；原词题 keyword/asr 100%；无答案四模式 0/6 误报。\n改述题更有意思：OCR 83.3% 高于 fusion 66.7%，融合不是每题最好——0.8 强权重在口播有错字时会拖累。\n失败样例：bt06/09/10 都是 ok 但首条错，bt13 是唯一 weak 正例，q01 有 46→48 秒窗口效应。我们全部保留。")


# ================================================================ 10 real external
def s10():
    sl = base(10, "07　真实素材")
    title(sl, "走出白底课件：10 分钟公开课，24 题", size=31)
    subtitle(sl, "李宏毅 CNN 第 9 讲 07:30–17:30 · 600 s · 25 页 OCR / 257 句 ASR / 99 窗 · 960×720", y=1.8)
    rows = []
    for m in ["keyword", "asr", "ocr", "fusion"]:
        r = M(m, "all", EXT)
        rows.append([MODE_CN[m], pct(r["hit_at_1"]), pct(r["hit_at_3"]), pct(r["false_accept"]), pct(r["positive_reject"]), f"{r['median_ms']:.0f} ms"])
    grid(sl, 0.72, 2.26, [2.2, 0.95, 0.95, 1.05, 1.0, 1.0],
         ["模式", "Hit@1", "Hit@3", "无答案误报", "正例拒答", "延迟 中位"], rows,
         row_h=0.38, header_h=0.32, font=9.6, header_font=8.2, highlight=3, aligns=["l", "c", "c", "c", "c", "c"], pad=0.04)
    txt(sl, 0.78, 4.12, 7.5, 0.26, "18 正例 + 6 无答案；项目组事后标注、非独立盲标；不计入 test_frozen_v1，不用于调参。", size=8.0, color=MUTED, font=SANS)
    # right comparison
    card(sl, 8.5, 2.26, 4.1, 1.68, fill=SURFACE)
    txt(sl, 8.7, 2.38, 3.7, 0.26, "fusion 相对单路的配对结果", size=8.8, bold=True, color=VERM, font=SANS)
    txt(sl, 8.7, 2.68, 3.75, 1.05, "vs keyword：**9 胜 0 负**（p = .0039）\nvs ocr：7 胜 2 负（p = .180）\nvs asr：4 胜 0 负（p = .125）", size=9.2, color=INK2, font=SANS, line_spacing=1.34)
    txt(sl, 8.7, 3.98, 3.75, 0.26, "分题型 Hit@1：exact 4/4 · screen 5/5 · paraphrase 4/5 · mixed 2/4", size=7.4, color=MUTED, font=SANS)
    bullets = [
        ("失败样例：", "rx07（目标 408–490 s；fusion 322 s 错，OCR 单路 408 s 对）；rx15（目标 256–284 s；fusion 219 s 错，OCR 256 s 对）；rx17（目标 576–600 s；三路首条均未中，fusion top3 命中）。"),
        ("真实噪声：", "ASR 把 kernel 念成 carnal、neuron 成 NewRoll、receptive field 成 Receptive View；OCR 的 0/1 网格产生 452 个孤立 token，公式/上下标不稳。"),
        ("结论：", "同一套阈值与模型在真实课上仍然可用；但 mixed 仅 2/4，且 rx07/rx15 出现 OCR 单路反超——融合/排序仍有明确的改进空间。"),
    ]
    yy = 4.48
    for h, b in bullets:
        txt(sl, 0.78, yy, 11.6, 0.26, "● " + h, size=9.2, bold=True, color=INK, font=SANS)
        txt(sl, 1.02, yy + 0.25, 11.3, 0.5, b, size=8.0, color=INK2, font=SANS, line_spacing=1.2)
        yy += 0.72
    set_notes(sl, "【约 70 秒 · 汇报人一】\n这是今天最想补的一块：受控实验都在合成白底课件上，真实课堂到底行不行？\n我们拿李宏毅 CNN 10 分钟节选，事后标了 24 题（18 正例 + 6 无答案）。fusion Hit@1 83.3%、Hit@3 94.4%、无答案误报 0/6；keyword 只有 33.3%；fusion 对 keyword 9 胜 0 负（p=.0039）。\n要说明边界：这是项目组事后标注、非独立盲标、不用于调参、不计入 test_frozen_v1。\n失败样例：rx07/rx15/rx17；真实噪声是术语错字、公式/0-1 噪声和阈值迁移。mixed 只有 2/4，说明结合口播与课件术语仍是最难的一类。")


# ================================================================ 11 ASR ablation + self-check
def s11():
    sl = base(11, "07　消融与自我检查")
    title(sl, "领域提示与 oracle 差距：下一步该往哪走", size=31)
    subtitle(sl, "两项 dev-only 实验：Whisper 领域提示；oracle 差距告诉我们重排/路由值得试——都不碰 test。", y=1.8)
    # ASR table from summary
    if ASR:
        def total_cer(d):
            vals = [v for v in d.values() if isinstance(v, dict) and "cer" in v]
            num = sum(v["cer"] * v["ref_chars"] for v in vals)
            den = sum(v["ref_chars"] for v in vals)
            return num / den if den else None
        def hit_str(r):
            return f"{r['asr']['hit_at_1']*100:.1f}% / {r['fusion']['hit_at_1']*100:.1f}%"
        base_cer = total_cer(ASR["baseline"])
        rows = [["baseline", f"{base_cer*100:.1f}%", hit_str(ASR["baseline"]["retrieval"]), "—"]]
        for vn, label in (("prompt", "initial_prompt"), ("hotwords", "hotwords")):
            if vn in ASR["variants"]:
                vv = ASR["variants"][vn]
                rows.append([label, f"{total_cer(vv['videos'])*100:.1f}%", hit_str(vv["retrieval"]), _delta_cer(base_cer, total_cer(vv["videos"]))])
        txt(sl, 0.72, 2.28, 6.3, 0.28, "Whisper-small 领域提示消融（dev 两段：demo + lecture_main；不改 test）", size=9.4, bold=True, color=INK, font=SANS)
        grid(sl, 0.72, 2.64, [1.55, 0.95, 2.55, 0.95],
             ["设置", "CER", "asr / fusion Hit@1", "ΔCER"], rows,
             row_h=0.4, header_h=0.44, font=9.2, header_font=7.9, aligns=["l", "c", "c", "c"], pad=0.05)
        txt(sl, 0.78, 4.46, 6.35, 1.6, "读数：initial_prompt 让 asr Hit@1 从 61.1% 到 72.2%，但 CER 略升、fusion 不变；hotwords 让 fusion Hit@1 到 88.9%，却把 CER 从 5.5% 推到 19.7%（转写退化）。\n**结论：不改变主配置、不采用 hotwords**；保留为探索性结果，后续需更细的术语表与条件。\n（dev 24 题；仅用于诊断，不用于报告成绩，不触碰 test_frozen_v1。）", size=8.2, color=INK2, font=SANS, line_spacing=1.32)
    else:
        txt(sl, 0.72, 2.5, 6.0, 0.5, "（ASR 消融结果生成中）", size=12, color=MUTED, font=SANS)
    # right: oracle & next
    card(sl, 7.1, 2.3, 5.5, 2.05, fill=SURFACE)
    txt(sl, 7.3, 2.42, 5.0, 0.26, "oracle 差距：4 题的机会", size=9.2, bold=True, color=VERM, font=SANS)
    txt(sl, 7.3, 2.72, 1.5, 0.56, "24/24", size=32, bold=True, color=INK, font=SERIF)
    txt(sl, 9.0, 2.74, 3.3, 0.6, "asr ∨ ocr 的 oracle\nvs fusion 20/24", size=10.2, color=INK2, font=SANS, line_spacing=1.3)
    txt(sl, 7.3, 3.42, 5.0, 0.72, "说明单路模型并不弱，瓶颈在“怎么合”。下一步候选：\n**cross-encoder 重排 / 学习式融合 / 查询路由**——只在 dev 与新外部外测上验证，不再碰 test_frozen_v1。", size=8.4, color=INK2, font=SANS, line_spacing=1.3)
    line(sl, 7.1, 4.58, 12.6, 4.58, RULE, 0.75)
    txt(sl, 7.1, 4.72, 5.4, 0.28, "自我检查清单", size=9.2, bold=True, color=VERM, font=SANS)
    checks = [
        "test 未参与调参；阈值用 dev；配置不一致一律 weak。",
        "oracle 只作诊断上界，不当作可实现成绩；不拿它替换主指标。",
        "置信区间、McNemar、失败样例、阈值敏感性全公开。",
        "真实外测另账；标注非独立盲标——如实写在局限里。",
    ]
    txt(sl, 7.1, 5.02, 5.4, 1.55, "\n".join("· " + c for c in checks), size=8.6, color=INK2, font=SANS, line_spacing=1.32)
    set_notes(sl, "【约 60 秒 · 汇报人一】\n这页讲我们怎么避免自欺。\n左边是 Whisper 领域提示 dev 消融，只在 demo 与 lecture_main 上：baseline CER 5.5%，asr Hit@1 61.1%，fusion 83.3%；initial_prompt 把 asr 提到 72.2%，但 CER 6.3%、fusion 不变；hotwords 让 fusion 到 88.9%，但 CER 涨到 19.7%，转写明显退化。所以结论是**不采用 hotwords、不改主配置**，保留为探索性结果。\n右边是 oracle：asr 或 ocr 取优能到 24/24，fusion 20/24，说明单路不差，差在怎么合。下一步值得做 cross-encoder 重排或学习式融合/路由——只在 dev 和新外部外测上验证，不再碰 test_frozen_v1。\n下面四条自我检查：test 不调参、oracle 不当成绩、CI/检验/失败公开、真实外测另账。")


def _ret_str(r):
    return f"{r['fusion']['hit_at_1']*100:.1f}% / {r['fusion']['hit_at_3']*100:.1f}%"


def _delta_cer(base, v):
    if base is None or v is None:
        return "—"
    d = (v - base) * 100
    return f"{d:+.1f} pp"


# ================================================================ 12 innovation
def s12():
    sl = base(12, "08　创新")
    title(sl, "创新在设计、评测与交互——不在“又训练了一个模型”", size=28)
    subtitle(sl, "六个可验证的设计点；每一条都能对应到代码、数据或报告位置。", y=1.8)
    items = [
        ("01", "证据式检索", "证据四元组：时间 + 原文 + 同窗上下文 + 关键帧；点一下回原片；不生成答案。", "3.3 / 5.1"),
        ("02", "双路证据 · 四模式", "ASR 与 OCR 独立建索引、独立打分；融合 0.8/0.2；仅画面题 16.7% → 100%。", "2.4 / 4.4"),
        ("03", "实测优先时间轴", "OCR 首见 46 s 就记 46 s，不把锚点挪进标注区间；锚点 46→48 s 的窗口效应也保留。", "2.3 / 4.5"),
        ("04", "校准–冻结协议", "dev 24 题选阈值；test 30 题冻结一次；config_hash 绑定；失败不删；CI/敏感性公开。", "2.5 / 4.3"),
        ("05", "长视频 OCR 采样取舍", "2 s 采样 + 0.04 判页 + 10 s 强制 + 同页合并 + 页码过滤；主片 18,925 帧 → 14 次 OCR。", "2.7 / 5.5"),
        ("06", "证据式交互与不确定性", "ok/weak/empty、弱证据说明、过期响应丢弃、IME 防误触、OCR 展示清理；真实外测另账。", "3.3 / 4.7"),
    ]
    for i, (n, h, b, loc) in enumerate(items):
        col, row = i % 3, i // 3
        x = 0.72 + col * 4.04
        y = 2.28 + row * 1.82
        card(sl, x, y, 3.8, 1.62, fill=SURFACE)
        txt(sl, x + 0.22, y + 0.14, 0.4, 0.3, n, size=12.5, bold=True, color=VERM, font=NUM)
        txt(sl, x + 0.64, y + 0.13, 2.95, 0.34, h, size=12.2, bold=True, color=INK, font=SANS)
        txt(sl, x + 0.22, y + 0.52, 3.38, 0.84, b, size=8.2, color=INK2, font=SANS, line_spacing=1.25)
        txt(sl, x + 0.22, y + 1.36, 3.3, 0.22, "文档 §" + loc, size=7.4, color=MUTED, font=SANS)
    txt(sl, 0.78, 6.32, 11.8, 0.5, "没有提出新模型、没有重训/微调、没有接生成式模型。价值在于：把三个现成模型接成一套**可核对、可复算、可公开失败**的证据检索系统。", size=10, color=INK2, font=SANS)
    set_notes(sl, "【约 60 秒 · 汇报人一】\n创新点讲六条，但先声明：我们没有提出新模型，也没有重训/微调。创新在设计、评测与交互。\n第一，证据式检索：证据四元组、一键回看、不生成答案。\n第二，双路证据与四模式对照，仅画面题 ASR 16.7%→OCR 100%。\n第三，实测优先的时间轴，OCR 46 秒就记 46 秒。\n第四，dev 校准 + 冻结 test 的协议，config_hash 绑定、失败不删。\n第五，长视频 OCR 采样取舍，主片 18,925 帧只触发 14 次 OCR。\n第六，把不确定性做成界面语言：ok/weak/empty、弱证据说明、过期响应丢弃、OCR 清理；真实外测另账。")


# ================================================================ 13 limits
def s13():
    sl = base(13, "09　边界")
    title(sl, "把局限说在老师前面", size=32)
    subtitle(sl, "一份可信的课程项目，应该让读者知道：哪些结论成立，哪些还没有验证。", y=1.8)
    limits = [
        ("样片以合成为主", "受控 dev/test 是自绘白底课件 + 合成语音；真实素材外测 24 题由项目组事后标注、非独立盲标，仍未覆盖真实课堂。"),
        ("样本量小", "24/30 正例 + 外测 18 正例；1 题≈4.2 pp；95% CI 很宽；无答案仅 6 题分母，0/6 不等于真实误报率 0。"),
        ("模型误差", "ASR 对英文术语、男声与口音会错字（kernel→carnal、neuron→NewRoll）；OCR 对公式、上下标、0/1 网格不稳。"),
        ("融合与阈值", "固定 0.8/0.2，窗口效应与 ASR 带偏真实存在；阈值跨素材迁移偏保守（new_demo 知识蒸馏 0.469<0.483 为 weak）。"),
        ("没有重训 / 没有生成式问答", "三个模型均为预训练推理；P1 的 RAG/问答/Agent 未实现——这是有意的范围取舍，不是“忘了写”。"),
        ("工程与复现", "CPU 解析 10 分钟视频约 6–10 分钟；仅在本机验收，未做多用户/压力测试，也未在第二台机器上从零复建。"),
    ]
    for i, (h, b) in enumerate(limits):
        col, row = i % 2, i // 2
        x = 0.72 + col * 6.05
        y = 2.26 + row * 1.15
        rect(sl, x, y + 0.02, 0.055, 0.38, VERM)
        txt(sl, x + 0.2, y, 5.6, 0.3, h, size=11.3, bold=True, color=INK, font=SANS)
        txt(sl, x + 0.2, y + 0.32, 5.55, 0.66, b, size=8.2, color=MUTED, font=SANS, line_spacing=1.28)
    line(sl, 0.72, 5.8, 12.6, 5.8, RULE, 0.75)
    txt(sl, 0.78, 5.92, 11.8, 0.28, "下一步（按优先级）", size=9.4, bold=True, color=VERM, font=SANS)
    txt(sl, 0.78, 6.24, 11.8, 0.62, "① 扩大真实素材外测：第二段不同讲者 + 独立标注；② cross-encoder 重排 / 学习式融合：oracle 仍有 4 题空间；③ ASR 领域提示与纠错；④ 证据导出 / 移动端 / 多浏览器；⑤ 若做生成式，必须引用证据并保留回看入口。", size=8.5, color=INK2, font=SANS, line_spacing=1.3)
    set_notes(sl, "【约 55 秒 · 汇报人一】\n这一页主动说局限：\n受控样片是白底合成课件；真实素材外测 24 题是事后标注、非独立盲标；样本量小，1 题约 4.2 个百分点，CI 很宽；无答案只有 6 题。\n模型误差：Whisper 对英文术语/口音会错字，OCR 对公式、上下标、0/1 网格不稳。\n融合固定 0.8/0.2，窗口效应和 ASR 带偏真实存在；阈值迁移也偏保守。\n没有重训，也没有生成式问答；CPU 解析 10 分钟要 6–10 分钟；只在本机验收。\n下一步优先扩真实外测、重排/学习融合、ASR 改进；生成式即便做，也要引用证据并保留回看。")


# ================================================================ 14 team & close
def s14():
    sl = base(14, "10　团队")
    title(sl, "四个人，一条证据链", size=32)
    subtitle(sl, "成员姓名、学号待补；任务分工见《小组任务分工表》，个人贡献见四份《个人贡献说明》。", y=1.8)
    team = [
        ("A", "组长 / 项目负责人", "总体方案、检索与评测主线、真实外测、统计复核、文档统稿与答辩", "方案 · 评测 · 统稿"),
        ("B", "语音与画面证据管线", "Whisper / RapidOCR、抽帧判页、时间对齐、样片与题库、真实素材整理", "管线 · 数据"),
        ("C", "前端与证据交互", "三页面、播放器联动、证据卡、实验报告、视觉升级、OCR 清理与 e2e", "前端 · 交互"),
        ("D", "测试、运行与材料复核", "pytest / e2e / doctor、运行说明、启动演示、材料清单与数字一致性", "验收 · 运行"),
    ]
    for i, (k, role, work, tag) in enumerate(team):
        x = 0.72 + i * 3.02
        card(sl, x, 2.26, 2.82, 2.24, fill=SURFACE)
        txt(sl, x + 0.2, 2.4, 0.42, 0.42, k, size=26, bold=True, color=VERM, font=SERIF)
        txt(sl, x + 0.68, 2.48, 2.0, 0.5, role, size=9.6, bold=True, color=INK, font=SANS, line_spacing=1.15)
        txt(sl, x + 0.2, 3.0, 2.47, 1.0, work, size=8.2, color=INK2, font=SANS, line_spacing=1.3)
        txt(sl, x + 0.2, 4.06, 2.4, 0.24, tag, size=7.8, bold=True, color=MUTED, font=SANS)
        txt(sl, x + 0.2, 4.24, 2.4, 0.2, "成员" + k + " · 姓名待填", size=7.6, color=MUTED, font=SANS)
    line(sl, 0.72, 4.9, 12.6, 4.9, INK, 1.1)
    txt(sl, 0.78, 5.1, 11.7, 0.8, "把“记得内容、找不到时间”，\n变成可以回看的证据。", size=30, bold=True, color=INK, font=SERIF, line_spacing=1.2)
    txt(sl, 0.78, 6.3, 7.0, 0.4, "谢谢，欢迎各位老师提问。", size=13, color=VERM, font=SANS)
    txt(sl, 8.2, 6.35, 4.4, 0.34, "TimeSeek 知识时光机 · XX组", size=9, color=MUTED, font=SANS, align=PP_ALIGN.RIGHT)
    set_notes(sl, "【约 30 秒 · 汇报人一/二】\n最后介绍团队：成员 A 是组长/项目负责人，负责总体方案、检索与评测主线、真实外测与文档统稿；成员 B 负责语音与画面证据管线；成员 C 负责前端与证据交互；成员 D 负责测试、运行与材料复核。姓名、学号待补，详见分工表与四份个人贡献说明。\n最后一句：TimeSeek 把“记得内容、找不到时间”变成可以回看的证据。我们的报告也把失败、边界与未做项全部写清。谢谢老师，欢迎提问。")


def build():
    set_meta()
    for fn in (s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14):
        fn()
    out = OUT / "XX组_TimeSeek知识时光机_项目展示.pptx"
    prs.save(out)
    print("saved", out, "slides", len(prs.slides))


if __name__ == "__main__":
    build()
