# -*- coding: utf-8 -*-
"""Rebuild the TimeSeek defense deck (19 slides: 17 main + 2 backup).

Design: quiet paper ground, short serif titles, large type, real product screenshots,
and data-first research slides. No decorative kickers or dense small captions.

Run:  python docs/build_ppt_v3.py
Out:  交付材料/XX组_TimeSeek知识时光机_项目展示.pptx
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "交付材料"
OUT = OUT_DIR / "XX组_TimeSeek知识时光机_项目展示.pptx"
FIG = ROOT / "docs" / "figures_v3"
SHOT = ROOT / "web" / "screenshots"

S = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))
EXT = json.loads((ROOT / "reports" / "real_ext_v1" / "summary.json").read_text(encoding="utf-8"))

BG = RGBColor(0xF8, 0xF5, 0xEE)
PAPER = RGBColor(0xFB, 0xF8, 0xF1)
INK = RGBColor(0x1D, 0x1A, 0x16)
INK2 = RGBColor(0x4A, 0x43, 0x39)
MUTED = RGBColor(0x6E, 0x65, 0x58)
RULE = RGBColor(0xD5, 0xC9, 0xB6)
ACCENT = RGBColor(0xA6, 0x40, 0x2B)
ACCENT_SOFT = RGBColor(0xF0, 0xE3, 0xDA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SERIF = "Source Han Serif SC Heavy"
SANS = "Noto Sans SC"
NUM = "Georgia"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5

CJK = r"\u3400-\u9fff"
ALNUM = r"A-Za-z0-9%"


def tight(s: str) -> str:
    """Remove spaces between Chinese characters and Latin letters / digits."""
    s = re.sub(rf"(?<=[{CJK}])[ \u3000]+(?=[{ALNUM}])", "", s)
    s = re.sub(rf"(?<=[{ALNUM}])[ \u3000]+(?=[{CJK}])", "", s)
    return s


def _style(run, *, size, bold=False, color=INK, font=SANS, italic=False, spacing=None):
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
    if spacing is not None:
        run.font._element.set("spc", str(spacing))


def _strip_style(shp):
    """Drop the theme <p:style> so themed shadows/effects do not leak into the deck."""
    el = shp._element
    style = el.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if style is not None:
        el.remove(style)
    return shp


def txt(slide, x, y, w, h, text="", *, size=15, bold=False, color=INK, font=SANS,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.22, space_after=3,
        italic=False, margins=(0.01, 0.01, 0.01, 0.01)):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margins[0])
    tf.margin_top = tf.margin_bottom = Inches(margins[1])
    tf.vertical_anchor = anchor
    for i, raw in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        p.space_before = Pt(0)
        for part in re.split(r"(\*\*.*?\*\*)", tight(raw)):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**"):
                r = p.add_run()
                r.text = part[2:-2]
                _style(r, size=size, bold=True, color=color, font=font, italic=italic)
            else:
                r = p.add_run()
                r.text = part
                _style(r, size=size, bold=bold, color=color, font=font, italic=italic)
    return box


def rect(slide, x, y, w, h, *, fill=None, line=None, line_w=0.75, rounded=False,
         radius=0.08, dash=False, shape=MSO_SHAPE.RECTANGLE):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
        if dash:
            shp.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    shp.shadow.inherit = False
    _strip_style(shp)
    if rounded:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    return shp


def rule(slide, x1, y, x2, *, color=RULE, width=0.75):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y), Inches(x2), Inches(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    _strip_style(ln)
    return ln


def vrule(slide, x, y1, y2, *, color=RULE, width=0.75):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(y1), Inches(x), Inches(y2))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    _strip_style(ln)
    return ln


def arrow(slide, x1, y1, x2, y2, *, color=MUTED, width=0.9):
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    _strip_style(conn)
    ln = conn.line._get_or_add_ln()
    ln.append(parse_xml(f'<a:tailEnd {nsdecls("a")} type="triangle" w="med" len="med"/>'))
    return conn


def pic(slide, path, x, y, w, h, *, border=True):
    path = Path(path)
    shp = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    if border:
        shp.line.color.rgb = RULE
        shp.line.width = Pt(0.75)
    return shp


def base(num: int, *, backup=False):
    slide = prs.slides.add_slide(BLANK)
    rect(slide, 0, 0, SW, SH, fill=BG)
    txt(slide, 11.75, 7.03, 0.75, 0.22, f"{num:02d}/19", size=9.5, color=MUTED, align=PP_ALIGN.RIGHT)
    if backup:
        txt(slide, 11.15, 0.62, 1.35, 0.24, "备查", size=11.5, color=ACCENT, align=PP_ALIGN.RIGHT)
    return slide


def title(slide, text, *, size=30, y=0.54, w=11.3):
    return txt(slide, 0.85, y, w, 0.78, text, size=size, bold=True, color=INK, font=SERIF, line_spacing=1.05)


def deck(slide, text, *, y=1.24, size=14.6, color=MUTED, w=11.6):
    return txt(slide, 0.85, y, w, 0.42, text, size=size, color=color)


def set_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = tight(text)


def heading_rule(slide, x, y, w, *, color=INK, width=1.0):
    rule(slide, x, y, x + w, color=color, width=width)


def table(slide, x, y, widths, headers, rows, row_heights, *, header_h=0.38, size=12.8,
          head_size=12.2, pad=0.06, rule_color=RULE):
    total = sum(widths)
    xs = [x]
    for w in widths:
        xs.append(xs[-1] + w)
    rule(slide, x, y, x + total, color=INK, width=1.1)
    for j, hd in enumerate(headers):
        txt(slide, xs[j] + pad, y + 0.06, widths[j] - 2 * pad, header_h - 0.04, hd,
            size=head_size, bold=True, color=MUTED)
    yy = y + header_h
    rule(slide, x, yy, x + total, color=rule_color, width=0.9)
    for i, row in enumerate(rows):
        rh = row_heights[i]
        for j, val in enumerate(row):
            txt(slide, xs[j] + pad, yy + 0.08, widths[j] - 2 * pad, rh - 0.08, val,
                size=size, color=INK, line_spacing=1.18)
        yy += rh
        rule(slide, x, yy, x + total, color=rule_color, width=0.55)
    return yy


# ================================================================ 01 cover
sl = base(1)
rect(sl, 0.84, 1.38, 0.055, 1.88, fill=ACCENT)
txt(sl, 1.10, 1.28, 5.9, 0.32, "《深度学习实践》期末项目", size=13.2, color=MUTED)
txt(sl, 1.10, 1.68, 6.35, 0.92, "TimeSeek知识时光机", size=40, bold=True, color=INK, font=SERIF)
txt(sl, 1.10, 2.74, 6.25, 0.52, "面向长教学视频的证据检索与学习系统", size=20.2, color=INK2)
txt(sl, 1.10, 3.37, 6.0, 0.36, "检索 · 回看 · 讲义 · 闯关 · 计划", size=13.2, color=MUTED)
rule(sl, 1.10, 4.35, 6.95, color=RULE, width=0.8)
txt(sl, 1.10, 4.55, 6.4, 0.34, "XX组　成员A / 成员B / 成员C / 成员D", size=14.2, bold=True, color=INK)
txt(sl, 1.10, 4.98, 6.0, 0.30, "姓名、学号待填", size=11.5, color=MUTED)
txt(sl, 1.10, 5.70, 5.0, 0.32, "2026年12月", size=13.0, color=MUTED)

pic(sl, FIG / "ui_watch.png", 7.35, 1.70, 5.15, 2.90)
txt(sl, 7.35, 4.73, 5.2, 0.28, "证据工作台：一句提问，找到时间、原文与画面", size=12.0, color=MUTED)

set_notes(
    sl,
    "【约15秒 · 汇报人一 · 开场】\n"
    "各位老师好，我们是XX组。我们的项目是TimeSeek知识时光机，面向长教学视频，"
    "把检索、回看、讲义、闯关和学习计划放进同一条证据链。\n"
    "今天先说明问题与设计，再讲关键方法、学习功能和评测结果。",
)

# ================================================================ 02 problem
sl = base(2)
title(sl, "复习的断点")
rect(sl, 0.85, 1.54, 0.85, 0.045, fill=ACCENT)
txt(sl, 0.85, 1.80, 6.25, 1.65,
    "“训练集表现越来越好，\n换一批数据却变差。”", size=26.5, bold=True, color=INK, font=SERIF, line_spacing=1.30)
txt(sl, 0.85, 3.68, 6.2, 0.45, "这句话在第几分钟？", size=20.5, bold=True, color=ACCENT)
txt(sl, 0.85, 4.35, 6.2, 0.32, "——demo《模型评估与早停》的改述题", size=12.2, color=MUTED)

items = [
    ("找不回", "12分钟视频，只能来回拖进度条。"),
    ("搜不全", "老师没念的课件词，字幕搜索找不到。"),
    ("学不完", "找到片段之后，复习仍缺少讲义、练习与计划。"),
]
yy = 1.50
for i, (head, body) in enumerate(items):
    if i:
        rule(sl, 7.55, yy - 0.14, 12.48, color=RULE, width=0.6)
    txt(sl, 7.55, yy, 4.9, 0.42, head, size=19.0, bold=True, color=INK)
    txt(sl, 7.55, yy + 0.45, 4.9, 0.68, body, size=14.4, color=INK2, line_spacing=1.28)
    yy += 1.42

txt(sl, 0.85, 5.78, 11.6, 0.42, "问题不止在检索，也在检索之后的学习。", size=15.2, color=MUTED)
set_notes(
    sl,
    "【约40秒 · 汇报人一 · 问题】\n"
    "复习时经常只记得一句话，却不知道它在第几分钟、哪一页。我们把它拆成三个断点。\n"
    "第一，找不回：12分钟的视频，只能反复拖进度条。第二，搜不全：老师没念、只写在课件上的词，字幕里没有。\n"
    "第三，学不完：即使找到了片段，还要自己整理讲义、出题、排复习计划。前两个断点指向检索，第三个断点指向学习。"
    "所以系统把检索、回看、讲义、闯关和计划放在同一个产品里。",
)

# ================================================================ 03 learning loop
sl = base(3)
title(sl, "学习闭环")
deck(sl, "五个页面围绕同一条证据链", y=1.24)
stages = [
    ("导入", "视频库", "本地视频\n解析为可检索索引", 0.85, 2.55, False),
    ("定位", "证据工作台", "一句提问\n证据卡·回到原片", 3.72, 2.55, False),
    ("学会", "配套讲义\nAI助教", "按页成书·闯关\n学习计划", 6.65, 3.05, True),
    ("复核", "实验报告", "冻结指标\n逐题明细与失败", 10.03, 2.35, False),
]
for i, (stage, page, desc, x, w, hi) in enumerate(stages):
    txt(sl, x, 1.86, w, 0.30, stage, size=12.6, bold=True, color=ACCENT if hi else MUTED)
    rule(sl, x, 2.18, x + w - 0.25, color=ACCENT if hi else INK, width=1.2 if hi else 0.9)
    txt(sl, x, 2.38, w, 0.90, page, size=23.0 if hi else 22.0, bold=True, color=INK, font=SERIF, line_spacing=1.18)
    txt(sl, x, 3.52, w, 0.70, desc, size=14.2, color=INK2, line_spacing=1.32)
    if i < len(stages) - 1:
        nxt = stages[i + 1][3]
        arrow(sl, x + w - 0.10, 2.78, nxt - 0.16, 2.78, color=RULE, width=1.0)

rule(sl, 0.85, 4.92, 12.48, color=RULE, width=0.75)
txt(sl, 0.85, 5.10, 11.7, 0.38, "讲义、题目与计划共享视频章节、原文与关键帧；每一步都能回到原片。",
    size=15.0, color=INK2)
set_notes(
    sl,
    "【约30秒 · 汇报人一 · 产品闭环】\n"
    "产品有五个页面，但只有一条证据链。视频库负责导入和索引；证据工作台负责提问、看证据卡、回到原片；"
    "配套讲义把证据按课件页编成书；AI助教把章节变成知识点、基础题和学习计划；实验报告负责把评测结果公开出来。\n"
    "讲义、题目和计划复用同一套章节、原文与关键帧，学习环节沿用同一套证据，没有另建内容源。",
)

# ================================================================ 04 architecture
sl = base(4)
title(sl, "系统结构")
deck(sl, "界面、服务、模型与数据三层；检索与学习共享同一套证据", y=1.24)

txt(sl, 0.85, 1.96, 0.95, 0.30, "界面层", size=11.8, bold=True, color=INK)
ui_names = ["视频库", "证据工作台", "配套讲义", "AI助教", "实验报告"]
cx = 1.95
cw = 10.52
gap = 0.10
bw = (cw - 4 * gap) / 5
for i, n in enumerate(ui_names):
    x = cx + i * (bw + gap)
    rect(sl, x, 1.96, bw, 0.68, fill=PAPER, line=RULE, line_w=0.75)
    txt(sl, x, 2.09, bw, 0.40, n, size=15.8, bold=True, color=INK, align=PP_ALIGN.CENTER)
arrow(sl, 7.18, 2.64, 7.18, 2.96, color=INK2)

txt(sl, 0.85, 3.04, 1.0, 0.55, "服务层", size=11.8, bold=True, color=INK)
svc = [
    ("索引与检索", "上传与队列\n双路提取与四模式检索"),
    ("学习支持", "配套讲义·知识点闯关\n学习计划·五角色评议"),
    ("评测与报告", "开发集校准·冻结测试\n逐题明细与失败样例"),
]
sw = (cw - 2 * 0.16) / 3
for i, (head, body) in enumerate(svc):
    x = cx + i * (sw + 0.16)
    accent = i == 1
    rect(sl, x, 3.02, sw, 1.20, fill=WHITE, line=ACCENT if accent else RULE, line_w=1.0 if accent else 0.75)
    if accent:
        rect(sl, x, 4.22, sw, 0.035, fill=ACCENT)
    txt(sl, x + 0.18, 3.16, sw - 0.36, 0.34, head, size=16.2, bold=True, color=INK)
    txt(sl, x + 0.18, 3.56, sw - 0.36, 0.62, body, size=12.5, color=INK2, line_spacing=1.24)
arrow(sl, 7.18, 4.25, 7.18, 4.66, color=INK2)

txt(sl, 0.85, 4.72, 1.0, 0.62, "模型与\n数据层", size=11.8, bold=True, color=INK, line_spacing=1.15)
data = [
    ("本地模型", "Whisper-small / RapidOCR\nBGE-small-zh", False),
    ("持久化", "SQLite六表·版本目录\n关键帧 / 向量 / 清单", False),
    ("外接API", "仅AI助教进阶题\n逐字依据校验", True),
]
for i, (head, body, dash) in enumerate(data):
    x = cx + i * (sw + 0.16)
    rect(sl, x, 4.68, sw, 1.12, fill=WHITE if not dash else PAPER, line=MUTED if dash else RULE,
         line_w=0.75, dash=dash)
    txt(sl, x + 0.18, 4.80, sw - 0.36, 0.34, head, size=16.0, bold=True, color=INK)
    txt(sl, x + 0.18, 5.20, sw - 0.36, 0.54, body, size=12.5, color=INK2, line_spacing=1.22)

txt(sl, 0.85, 6.08, 11.7, 0.34,
    "FastAPI单进程，17个接口；核心流程本地运行，只有AI助教每章过关后的进阶题按需调用外接API。",
    size=12.6, color=MUTED)
set_notes(
    sl,
    "【约35秒 · 汇报人一 · 系统结构】\n"
    "系统分三层。界面层是五个页面；服务层分三块：索引与检索、学习支持、评测与报告；再往下是三个本地模型、SQLite与版本化目录，以及一个只在AI助教进阶题中使用的外接API。\n"
    "全系统是FastAPI单进程，前端构建产物同源托管，核心流程不依赖外网。外接API在架构里只占一个小口，它不参与证据回答，也不影响基础闯关。",
)

# ================================================================ 05 hear & see
sl = base(5)
title(sl, "双路证据")
deck(sl, "语音与课件画面分别建索引，统一到毫秒时间轴", y=1.24)

cols = [
    (0.85, "语音", [
        "Whisper-small转写老师原话，保留句级时间",
        "长句按词时间切短，语音单元记为首句起点",
        "口音与英文术语会错字，后续回看用来核对",
    ]),
    (6.95, "画面", [
        "每2秒取真实PTS帧，画面差判页，RapidOCR读课件",
        "连续同页合并；主片18,925帧只做14次OCR",
        "公式、上下标与0/1网格会带来OCR噪声",
    ]),
]
for x, head, lines in cols:
    txt(sl, x, 1.84, 2.4, 0.50, head, size=25.0, bold=True, color=INK, font=SERIF)
    rule(sl, x, 2.42, x + 5.35, color=INK, width=1.0)
    yy = 2.64
    for line in lines:
        txt(sl, x, yy, 5.35, 0.62, line, size=14.7, color=INK2, line_spacing=1.30)
        yy += 0.78

rule(sl, 0.85, 5.36, 12.48, color=RULE, width=0.75)
facts = [
    ("12秒窗 / 6秒步", "从0开始滑动；首个到达片尾的窗口结束"),
    ("整数毫秒 · 左闭右开", "ASR取句首；OCR取实际首见PTS"),
    ("锚点≠预播点", "命中看锚点；回看从锚点前1秒起播"),
]
for i, (h, b) in enumerate(facts):
    x = 0.85 + i * 3.90
    txt(sl, x, 5.56, 3.65, 0.36, h, size=16.0, bold=True, color=INK)
    txt(sl, x, 5.98, 3.58, 0.50, b, size=12.5, color=MUTED, line_spacing=1.22)
    if i:
        vrule(sl, x - 0.27, 5.58, 6.45, color=RULE, width=0.6)
set_notes(
    sl,
    "【约35秒 · 汇报人一 · 双路证据】\n"
    "长视频有两类证据。语音路用Whisper-small转写老师原话，按句和小句保留起止时间。画面路每2秒取一帧，按画面差判页，再让RapidOCR读课件文字。\n"
    "两条路各自建索引，统一到整数毫秒、左闭右开的时间轴。这里有两个关键口径：OCR只记它第一次被看到的真实时间，保留2秒采样延迟；锚点用于命中，预播点用于点击回看，二者不混用。"
    "主片18,925帧只触发14次OCR，否则CPU上跑不完。",
)

# ================================================================ 06 four modes
sl = base(6)
title(sl, "四模式检索")
deck(sl, "同一问题，可以只看字面、只听、只看，或两路融合", y=1.24)
modes = [
    ("关键词", "字面重合度\n无模型基线", False),
    ("仅语音", "口播转写的语义\nBGE余弦相似度", False),
    ("仅画面", "课件文字的语义\nBGE余弦相似度", False),
    ("语音+画面", "两路独立打分\n强路0.8 + 弱路0.2", True),
]
cw = 2.76
gap = 0.17
x0 = 0.85
for i, (head, body, hi) in enumerate(modes):
    x = x0 + i * (cw + gap)
    if hi:
        rect(sl, x - 0.12, 1.88, cw + 0.10, 2.20, fill=ACCENT_SOFT)
    rule(sl, x, 1.88, x + cw - 0.08, color=ACCENT if hi else INK, width=1.1)
    txt(sl, x, 2.08, cw - 0.15, 0.44, head, size=20.0, bold=True, color=ACCENT if hi else INK)
    txt(sl, x, 2.78, cw - 0.15, 0.86, body, size=14.6, color=INK2, line_spacing=1.36)
    if hi:
        txt(sl, x, 3.64, cw - 0.15, 0.28, "默认模式", size=12.2, color=ACCENT)

rule(sl, 0.85, 4.55, 12.48, color=RULE, width=0.75)
txt(sl, 0.85, 4.84, 11.7, 0.66, "融合分 = 0.8×强路 + 0.2×弱路", size=30.0, bold=True, color=INK, font=SERIF)
txt(sl, 0.85, 5.78, 11.7, 0.35,
    "两路都存在时取强路与弱路；只有一路时直接用该路原分。阈值由开发集选出，测试集冻结后不再调整。",
    size=13.6, color=INK2)
set_notes(
    sl,
    "【约30秒 · 汇报人一 · 四模式】\n"
    "检索保留四种模式：关键词是无模型基线；仅语音只搜口播；仅画面只搜课件；语音+画面是默认的融合模式。\n"
    "融合不学习权重：强路0.8，弱路0.2，只有一路时取原分。这样做是为了可复算，也为了直接看出同一道题到底靠哪路证据。"
    "四模式在后面的评测里会分开报告，融合的失误也会保留。",
)

# ================================================================ 07 evidence card
sl = base(7)
title(sl, "证据卡")
txt(sl, 0.85, 1.52, 3.25, 0.80, "把时间、原文和画面\n放在一张卡上。", size=20.0, bold=True, color=INK, font=SERIF, line_spacing=1.28)
points = [
    "**时间**：12秒窗口、锚点、预播点",
    "**原文**：老师原话或课件原文，并附同窗另一路",
    "**状态**：证据充分 / 弱证据 / 未找到",
    "**回看**：点击才定位；预播1秒，实测误差0毫秒",
]
yy = 2.62
for p in points:
    txt(sl, 0.85, yy, 3.30, 0.68, p, size=14.1, color=INK2, line_spacing=1.28)
    yy += 0.78
txt(sl, 0.85, 5.92, 3.25, 0.55, "相似度只用于排序，不是正确概率。", size=12.7, color=MUTED)
pic(sl, FIG / "ui_watch.png", 4.35, 1.55, 8.25, 4.64)
txt(sl, 4.35, 6.28, 8.2, 0.28, "真实后端：检索“Early Stopping”，首条定位至00:47", size=11.2, color=MUTED)
set_notes(
    sl,
    "【约35秒 · 汇报人一 · 证据卡】\n"
    "证据卡回答的是“凭什么信它”。卡上有四样东西：时间，包括窗口、锚点和预播点；原文，语音给老师原话，画面给课件原文，同时附上同窗另一路作为上下文；状态，只有证据充分、弱证据、未找到三种；最后是一键回到原片。\n"
    "截图是检索Early Stopping之后的真实页面：首条是课件证据，锚点48秒，点击后从47秒播放，实测误差0毫秒。相似度只用于排序，不是正确概率。",
)

# ================================================================ 08 handout
sl = base(8)
title(sl, "配套讲义")
deck(sl, "把视频按课件页排成书，原文不改写。", y=1.24)
pts = [
    "**按页成章**：demo4章，主片14章",
    "**只用原文**：课件OCR、老师ASR\n与关键帧",
    "**配套自测**：demo6道，主片12道",
    "**三种导出**：HTML / Word / Markdown\n可打印为PDF",
]
yy = 1.80
for p in pts:
    txt(sl, 0.85, yy, 3.45, 0.76, p, size=14.2, color=INK2, line_spacing=1.30)
    yy += 0.86
txt(sl, 0.85, 5.52, 3.35, 0.58, "每段原文带时间，可直接回到原片。", size=12.8, color=MUTED)
pic(sl, FIG / "ui_handout.png", 4.50, 1.55, 7.95, 4.65)
txt(sl, 4.50, 6.29, 7.9, 0.28, "真实后端：配套讲义目录与章节页", size=11.2, color=MUTED)
set_notes(
    sl,
    "【约35秒 · 汇报人一 · 配套讲义】\n"
    "配套讲义把视频按课件页成章。每章有课件原文、老师原话、关键帧，书末放题库里的配套自测；demo4章6道，主片14章12道。\n"
    "它严格抽取：课件文字和口播原话只做展示层清理，不改写、不补写、不引入视频之外的内容。可以下载HTML、Word、Markdown；HTML内嵌关键帧并带打印样式，可以直接存成PDF。"
    "每段原文都带时间，点一下回到原片。",
)

# ================================================================ 09 practice
sl = base(9)
title(sl, "知识点闯关")
deck(sl, "先看知识点，再答基础题；一次全对解锁下一章。", y=1.24)
pts = [
    "每章2–4个知识点；demo每章2道基础题",
    "题干、选项、答案与依据均取自本章OCR",
    "答错先看原文依据，再练一轮",
    "过关后可做进阶题：外接API、逐字校验依据、不计入过关",
]
yy = 1.80
for p in pts:
    txt(sl, 0.85, yy, 3.55, 0.82, p, size=14.1, color=INK2, line_spacing=1.30)
    yy += 0.88
txt(sl, 0.85, 5.55, 3.45, 0.62, "基础题与进阶题分开；进阶题失败不影响基础闯关。", size=12.7, color=MUTED)
pic(sl, FIG / "ui_quiz.png", 4.65, 1.55, 7.80, 3.94)
txt(sl, 4.65, 5.62, 7.8, 0.28, "真实后端：知识点闯关第1章基础题", size=11.2, color=MUTED)
set_notes(
    sl,
    "【约35秒 · 汇报人一 · 知识点闯关】\n"
    "AI助教默认入口是知识点闯关。每章先看2到4个来自课件原文的知识点，再做最多2道基础题；demo每章2道。题干、选项、答案和依据都来自本章OCR，出题不调用大模型。\n"
    "答错会先给原文依据，再练一轮；一轮全部答对才过关，解锁下一章。过关之后可以做1道进阶题，由外接API生成，但要求逐字引用本章知识点，服务端会校验题面、选项、答案和依据。"
    "进阶题不计入过关，也不影响基础闯关。",
)

# ================================================================ 10 plan
sl = base(10)
title(sl, "学习计划")
deck(sl, "按章分到天，按最忙的一天检查预算。", y=1.24)
pts = [
    "多出的天数转为复盘或自测",
    "复盘时长计入总时长",
    "主片3天×30分钟：29 / 33 / 25分钟；第2天超3分钟即提示",
    "288组组合、42道自测题归章：0错判",
]
yy = 1.80
for p in pts:
    txt(sl, 0.85, yy, 3.55, 0.82, p, size=14.1, color=INK2, line_spacing=1.30)
    yy += 0.88
rule(sl, 0.85, 5.44, 3.98, color=RULE, width=0.7)
txt(sl, 0.85, 5.62, 3.58, 0.76, "**问一句**：弱证据只给线索，无证据拒答。", size=13.2, color=INK2, line_spacing=1.30)
pic(sl, SHOT / "real-assistant-plan.png", 4.65, 1.55, 7.80, 4.39)
txt(sl, 4.65, 6.02, 7.8, 0.28, "真实后端：7天排期；每天30分钟；时间正好", size=11.2, color=MUTED)
set_notes(
    sl,
    "【约35秒 · 汇报人一 · 学习计划】\n"
    "学习计划按讲义的章分配天数。多出来的天数变成复盘或自测日；每一次复盘也计入总时长。\n"
    "预算检查看最忙的一天，而不是只看总量。比如主片3天、每天30分钟，三天分别要29、33、25分钟，第2天超了3分钟，计划就会明确提示时间偏紧。"
    "我们检查了4段视频、9种天数、8种每日时长，共288组组合和42道自测题归章，没有发现错判。右上角的问一句沿用证据规则：弱证据只给线索，无证据拒答。",
)

# ================================================================ 11 learning validation
sl = base(11)
title(sl, "学习功能验证")
deck(sl, "检查规则正确性与端到端可用性；未开展学习者成绩对照实验。", y=1.24)
row_h = [0.82, 0.78, 0.66, 0.72, 0.64]
end_y = table(
    sl, 0.85, 1.92,
    [2.05, 5.30, 4.20],
    ["模块", "验证内容", "结果"],
    [
        ["配套讲义", "demo4章 / 6道自测；主片14章 / 12道自测", "HTML / Word / Markdown导出通过"],
        ["知识点闯关", "demo4章 / 13个知识点 / 8道基础题", "答题、依据、一次全对解锁流程通过"],
        ["学习计划", "288组组合；42道自测题自动归章", "0错判；归章0不一致；超预算提示到天"],
        ["外接API进阶题", "依据与选项校验；缺Key不发请求；错误映射", "5项单测通过；4章实测约1–2秒"],
        ["工程验证", "pytest74项；真实UI 26/26；mock 28/28", "全部通过；浏览器0 console error"],
    ],
    row_h,
    header_h=0.38,
    size=12.7,
    head_size=12.0,
)
txt(sl, 0.85, end_y + 0.22, 11.6, 0.52,
    "进阶题失败只影响该题；基础闯关、讲义、问一句与学习计划不依赖外接API。学习收益需通过独立的学习者实验验证。",
    size=12.0, color=MUTED, line_spacing=1.22)
set_notes(
    sl,
    "【约25秒 · 汇报人一 · 学习功能验证】\n"
    "学习功能我们分四块验证。讲义：demo4章6道自测，主片14章12道，三种格式可导出。闯关：4章、13个知识点、8道基础题，答错给依据、一次全对解锁，浏览器流程通过。\n"
    "学习计划：288组组合、42道题归章，预算、复盘与总时长没有错判。进阶题：5项单测覆盖依据校验、缺Key不发请求和错误映射，4章真实调用约1到2秒。"
    "这些验证的是规则正确性和可用性，不是学习成绩提升；后者需要另外做学习者实验。",
)

# ================================================================ 12 evaluation protocol
sl = base(12)
title(sl, "评测协议")
deck(sl, "开发集选阈值；冻结测试只报告一次；真实素材另记。", y=1.24)
blocks = [
    ("开发集", "24题", "demo8题 + lecture_main16题\n18正例 + 6无答案", "只选阈值与误差诊断", 0.85, 3.55),
    ("冻结测试", "30题", "blind_test独立主题\n24正例 + 6无答案；五类各6", "test_frozen_v1，冻结后只跑一次", 4.45, 3.55),
    ("真实素材", "24题", "公开课10分钟节选\n18正例 + 6无答案", "事后标注，另记，不参与调参", 8.05, 4.30),
]
for i, (name, count, detail, use, x, w) in enumerate(blocks):
    rule(sl, x, 1.92, x + w - 0.10, color=INK, width=1.0)
    txt(sl, x, 2.10, w - 0.2, 0.36, name, size=16.2, bold=True, color=INK)
    txt(sl, x, 2.47, w - 0.2, 0.88, count, size=42.0, bold=True, color=ACCENT if i == 1 else INK, font=NUM)
    txt(sl, x, 3.45, w - 0.3, 0.80, detail, size=14.2, color=INK2, line_spacing=1.30)
    txt(sl, x, 4.36, w - 0.3, 0.58, use, size=12.8, color=MUTED, line_spacing=1.22)

rule(sl, 0.85, 5.27, 12.48, color=RULE, width=0.75)
txt(sl, 0.85, 5.46, 11.6, 0.34,
    "阈值：keyword 0.0909 · asr 0.6261 · ocr 0.4602 · fusion 0.4828", size=13.6, color=INK2)
txt(sl, 0.85, 5.90, 11.6, 0.34,
    "阈值与config_hash绑定；配置不一致时一律判为弱证据。测试题、失败样例与逐题明细全部保留。", size=13.0, color=MUTED)
set_notes(
    sl,
    "【约30秒 · 汇报人一 · 评测协议】\n"
    "评测分三块。开发集24题，只用来选阈值和做误差诊断；冻结测试30题，来自独立主题的blind_test，冻结后只跑一次；真实素材另记24题，项目组事后标注，不参与调参，也不计入主指标。\n"
    "阈值由开发集选出，写入校准文件并与配置哈希绑定；配置不一致时，检索一律降级为弱证据，不会拿旧阈值硬套。失败题、题面与逐题明细都保留。",
)

# ================================================================ 13 results
sl = base(13)
title(sl, "检索结果")
deck(sl, "24道正例的冻结测试；真实公开课24题另记。", y=1.24)
pic(sl, FIG / "ppt_results.png", 0.85, 1.74, 7.15, 3.85, border=False)

facts = [
    ("主结果", "融合Hit@1 83.3%，Hit@3 100%\n无答案误报0/6。"),
    ("画面价值", "仅画面题：仅语音16.7%\n仅画面100%。"),
    ("真实公开课", "融合Hit@1 83.3%，Hit@3 94.4%\n误报0/6。"),
    ("融合空间", "oracle 24/24，融合20/24\n瓶颈在排序与融合。"),
]
yy = 1.84
for head, body in facts:
    txt(sl, 8.40, yy, 4.05, 0.28, head, size=12.2, bold=True, color=ACCENT)
    txt(sl, 8.40, yy + 0.27, 4.05, 0.70, body, size=13.6, color=INK2, line_spacing=1.24)
    yy += 0.98
txt(sl, 0.85, 6.10, 11.55, 0.36,
    "“证据充分”不等于“首条正确”：冻结测试有3道ok但首条错、1道弱证据正例；全部保留。",
    size=12.0, color=MUTED)
set_notes(
    sl,
    "【约35秒 · 汇报人一 · 检索结果】\n"
    "冻结测试24道正例上，融合Hit@1是83.3%，Hit@3是100%，无答案6题没有误报，正例拒答率4.2%，检索中位37毫秒。单路里仅画面79.2%，仅语音70.8%，关键词75.0%。\n"
    "分题型看，仅画面题里仅语音只有16.7%，仅画面100%，这说明课件画面确实提供了口播没有的信息。真实公开课24题另记：融合Hit@1 83.3%，Hit@3 94.4%，误报0/6。\n"
    "不过oracle上界24/24，融合20/24，说明单路证据并不弱，差距在怎么融合和排序。另有一道弱证据正例和三道证据充分但首条错的题，全部保留。",
)

# ================================================================ 14 contributions
sl = base(14)
title(sl, "主要创新")
deck(sl, "从证据获取，到学习闭环，再到可信评测。", y=1.24)
items = [
    ("证据式检索与回看", "时间、原文、关键帧与同窗上下文构成证据卡；每一次结论都能回到原片。", False),
    ("双路证据与四模式对照", "语音与画面独立建索引，四模式可对照；仅画面题ASR 16.7%→OCR 100%。", False),
    ("抽取式配套讲义", "按课件页成章、原文不改写；demo4章6道自测，HTML / Word / Markdown三种导出。", False),
    ("证据约束的闯关与学习计划", "规则出题、一次全对、按最忙一天判预算；288组零错判，进阶题逐字校验依据。", True),
    ("校准–冻结评测与失败保留", "开发集选阈值、测试集只报告一次；配置、失败与逐题结果都可复算。", False),
]
yy = 1.92
for head, body, hi in items:
    if hi:
        rect(sl, 0.85, yy - 0.02, 11.63, 0.84, fill=ACCENT_SOFT)
        rect(sl, 0.85, yy - 0.02, 0.05, 0.84, fill=ACCENT)
    txt(sl, 1.02 if hi else 0.85, yy + 0.03, 11.2, 0.34, head, size=15.8, bold=True, color=ACCENT if hi else INK)
    txt(sl, 1.02 if hi else 0.85, yy + 0.41, 11.2, 0.36, body, size=12.9, color=INK2, line_spacing=1.22)
    yy += 0.89
txt(sl, 0.85, 6.42, 11.6, 0.32,
    "未提出新模型；贡献集中在证据组织、证据转化为学习材料、以及可复算的评测设计。",
    size=12.4, color=MUTED)
set_notes(
    sl,
    "【约35秒 · 汇报人一 · 主要创新】\n"
    "我们把创新点落在五个地方。第一，证据式检索与回看；第二，语音和画面的双路证据与四模式对照；第三，抽取式配套讲义，把课件页和口播直接排成一本书；第四，证据约束的闯关与学习计划，把同一套证据变成知识点、基础题、进阶题和排期；第五，校准、冻结与失败保留的评测协议。\n"
    "我们没有提出新模型，所以不把创新说成模型创新。学习功能也不是附加项：它们和检索共用证据，解决的是找到之后怎么学的问题。",
)

# ================================================================ 15 limits
sl = base(15)
title(sl, "边界与下一步")
txt(sl, 0.85, 1.42, 5.4, 0.42, "当前边界", size=18.0, bold=True, color=INK)
txt(sl, 6.85, 1.42, 5.5, 0.42, "下一步", size=18.0, bold=True, color=INK)
vrule(sl, 6.55, 1.48, 6.35, color=RULE, width=0.75)

left = [
    "样片以自绘白底课件与合成语音为主；\n真实外测仅1段10分钟公开课、24题。",
    "dev24 / test30 / 真实24；小样本，95%置信区间较宽。",
    "ASR对英文术语、OCR对公式与上下标仍会出错；融合固定0.8/0.2，存在强路带偏。",
    "三个模型均为预训练推理，未重训或微调；未开展学习者成绩对照实验。",
    "CPU解析10分钟视频需6–10分钟，适合课前建库，不适合现场等待。",
]
right = [
    "扩充真实课程与独立双标，建立可重复的外部评测集。",
    "探索cross-encoder重排或学习式融合，只在开发集与新外测上调参。",
    "改进ASR术语纠错与OCR公式、上下标和版面识别。",
    "开展学习功能的前后测与延迟保持实验，人工抽检进阶题质量。",
    "完善证据导出、跨设备体验与并发性能。",
]
for col_x, arr in ((0.85, left), (6.85, right)):
    yy = 2.02
    for text in arr:
        rect(sl, col_x, yy + 0.11, 0.055, 0.055, fill=ACCENT)
        txt(sl, col_x + 0.20, yy, 5.25, 0.78, text, size=13.2, color=INK2, line_spacing=1.28)
        yy += 0.85
set_notes(
    sl,
    "【约20秒 · 汇报人一 · 边界】\n"
    "边界需要讲清楚：受控样片是合成白底课件和合成语音；真实外测只有一段公开课、24题，是事后标注；样本小，置信区间宽。ASR和OCR仍有术语、公式和上下标误差，融合固定权重也会被强路带偏。\n"
    "我们没有重训模型，也没有做学习者成绩的对照实验。下一步是扩大真实评测、做重排与学习式融合、改进识别，并为学习功能补上前后测和延迟保持实验。",
)

# ================================================================ 16 demo
sl = base(16)
title(sl, "现场演示")
deck(sl, "3分钟：检索、回看、讲义、闯关、计划。", y=1.24)
steps = [
    ("01", "检索与回看", "搜Early Stopping，首条48秒\n点回原片，误差0毫秒"),
    ("02", "配套讲义", "打开4章书页\n看原文，下载HTML"),
    ("03", "知识点闯关", "基础题答错看依据\n一次全对，再做进阶题"),
    ("04", "计划与报告", "7天30分钟计划\n实验报告看主表与失败行"),
]
for i, (num, head, body) in enumerate(steps):
    x = 0.82 + i * 2.93
    rule(sl, x, 1.84, x + 2.75, color=INK, width=1.0)
    txt(sl, x, 2.02, 0.80, 0.60, num, size=30.0, color=ACCENT, font=NUM)
    txt(sl, x, 2.72, 2.68, 0.38, head, size=17.8, bold=True, color=INK)
    txt(sl, x, 3.24, 2.72, 1.30, body, size=13.6, color=INK2, line_spacing=1.32)

rule(sl, 0.85, 5.18, 12.48, color=RULE, width=0.75)
txt(sl, 0.85, 5.38, 11.65, 0.36,
    "演示人：汇报人二　　现场：启动演示.bat → 视频库 → 证据工作台 → 配套讲义 → AI助教 → 实验报告",
    size=13.0, color=INK2)
txt(sl, 0.85, 5.86, 11.5, 0.34,
    "备用：演示操作卡、49秒截图回放、预置链接；若检索变慢，先展示已预热的demo。",
    size=12.3, color=MUTED)
set_notes(
    sl,
    "【约25秒 · 汇报人一 · 演示路线】\n"
    "接下来用3分钟走一遍完整链路。先打开demo，搜索Early Stopping，看融合模式的证据卡，点回原片；"
    "再打开配套讲义，看章节和下载；随后进AI助教，答错一题看原片依据，再练一轮过关；最后看7天计划和实验报告。\n"
    "如果现场检索变慢，就先用已经预热的demo；如果页面或服务出问题，播放49秒的截图回放。",
)

# ================================================================ 17 team
sl = base(17)
title(sl, "团队")
members = [
    ("成员A", "组长 / 总体方案", "选题与总体方案、检索与评测主线、真实外测、统计复核、文档统稿与答辩"),
    ("成员B", "语音与画面管线", "Whisper / RapidOCR、抽帧判页、时间对齐、样片与题库、真实素材整理"),
    ("成员C", "前端与学习页面", "五页面、播放器与证据联动、证据卡、实验报告、学习页面与浏览器回归"),
    ("成员D", "测试与交付", "pytest / e2e / doctor、运行说明、一键演示、材料清单与数字一致性复核"),
]
for i, (name, role, work) in enumerate(members):
    x = 0.85 + i * 2.95
    rule(sl, x, 1.66, x + 2.68, color=INK, width=1.0)
    txt(sl, x, 1.84, 2.50, 0.45, name, size=22.0, bold=True, color=INK, font=SERIF)
    txt(sl, x, 2.34, 2.55, 0.32, role, size=13.0, bold=True, color=ACCENT)
    txt(sl, x, 2.78, 2.58, 0.96, work, size=12.9, color=INK2, line_spacing=1.28)

rule(sl, 0.85, 4.72, 12.48, color=RULE, width=0.75)
txt(sl, 0.85, 5.06, 11.6, 0.70, "谢谢，欢迎各位老师提问。", size=29.0, bold=True, color=INK, font=SERIF)
txt(sl, 0.85, 6.00, 11.6, 0.34, "XX组 · 2026年12月", size=12.2, color=MUTED)
set_notes(
    sl,
    "【约15秒 · 汇报人一 · 收束】\n"
    "成员A是组长，负责总体方案、检索评测主线、真实外测与统稿；成员B负责语音与画面管线；成员C负责五页面和前端交互，包括配套讲义与AI助教；成员D负责测试、运行和交付材料。\n"
    "我的汇报到这里，谢谢各位老师。",
)

# ================================================================ 18 backup: implementation
sl = base(18, backup=True)
title(sl, "技术实现")
blocks = [
    (0.85, 1.40, "服务端", "28个Python文件，6,084行；FastAPI单进程；\n17个API（11个基础、6个学习功能）；\nSQLite六表与版本化目录。"),
    (6.85, 1.40, "前端", "23个源文件，16,347行；Vue3.5 + TypeScript + Vite；\n五个页面；无外部字体、CDN或网络请求；\n构建产物同源托管。"),
    (0.85, 3.46, "模型", "Whisper-small、RapidOCR、BGE-small-zh；\n全部在CPU上推理；关键词是无模型基线；\n未重训或微调。"),
    (6.85, 3.46, "测试与复现", "pytest74项；HTTP e2e 26/26；真实UI 26/26；\nmock 28/28；离线自检8/8；排序夹具10/10；\n真实外测另记。"),
]
for x, y, head, body in blocks:
    rule(sl, x, y, x + 5.50, color=INK, width=0.95)
    txt(sl, x, y + 0.16, 5.40, 0.38, head, size=17.8, bold=True, color=INK)
    txt(sl, x, y + 0.66, 5.30, 1.10, body, size=13.2, color=INK2, line_spacing=1.32)
txt(sl, 0.85, 5.72, 11.6, 0.40,
    "安全与隐私：默认只监听127.0.0.1；上传校验格式、大小与时长；帧接口只读已登记关键帧；页面输出转义；API Key只从本地.env读取。",
    size=12.5, color=MUTED, line_spacing=1.22)
txt(sl, 0.85, 6.25, 11.6, 0.34,
    "进阶题只发送本章知识点文本，视频与音频保留在本机；配置失败、断网或超时只影响该题。",
    size=12.5, color=MUTED)
set_notes(
    sl,
    "【备查 · 不计时】\n"
    "这一页汇总实现规模与验证。后端28个文件、6,084行，17个API；前端23个文件、16,347行；三个模型全部CPU推理，没有重训；测试包括74项pytest、26项HTTP e2e、真实UI26项、mock28项。\n"
    "安全方面，默认只监听回环地址，上传校验格式、大小和时长，帧接口只读已登记关键帧，页面输出转义，API Key只在本地.env。进阶题只发送本章知识点文本，视频和音频不出本机。",
)

# ================================================================ 19 backup: failures
sl = base(19, backup=True)
title(sl, "失败样例")
end_y = table(
    sl, 0.85, 1.85,
    [0.92, 1.10, 2.98, 2.55, 4.08],
    ["题号", "题型", "融合首条结果", "目标区间", "主要原因"],
    [
        ["bt06", "原词", "447.8秒 · 0.673 · ok · 错", "489.7–536.3秒", "ASR错页0.673，略高于正确句0.662"],
        ["bt09", "改述", "504.8秒 · 0.628 · ok · 错", "181.2–224.3秒", "ASR错误句0.691居首；正确OCR第二"],
        ["bt10", "改述", "414.6秒 · 0.579 · ok · 错", "304.0–343.5秒", "ASR错误页0.609；正确页第二"],
        ["bt13", "仅画面", "257.7秒 · 0.426 · weak · 错", "31.6–67.4秒", "OCR首条正确，但0.405低于阈值"],
    ],
    [0.78, 0.78, 0.78, 0.78],
    header_h=0.40,
    size=12.5,
    head_size=12.2,
)
txt(sl, 0.85, end_y + 0.22, 11.6, 0.36,
    "失败样例全部保留；“证据充分”表示过阈值，不代表首条正确。真实外测rx07 / rx15 / rx17也是同类错题。",
    size=12.4, color=MUTED)
txt(sl, 0.85, end_y + 0.78, 11.6, 0.55,
    "这些样例指向三个改进方向：融合权重与排序、ASR术语纠错、OCR公式与上下标识别；失败样例继续保留。",
    size=13.0, color=INK2, line_spacing=1.25)
set_notes(
    sl,
    "【备查 · 不计时】\n"
    "这里列出冻结测试的四道典型错题。bt06、bt09、bt10都是状态为证据充分、但首条锚点错；共同原因是ASR错误高分压过了正确候选。bt13是唯一一道弱证据正例，OCR首条其实是对的，但0.405低于阈值，融合后被ASR的0.426压过。\n"
    "真实外测里也有rx07、rx15、rx17三道错题，其中rx07和rx15的OCR单路反而正确。所有失败都保留下来，指向融合排序、ASR术语纠错和OCR公式识别三个改进方向。",
)

OUT_DIR.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("saved", OUT, "slides", len(prs.slides))
