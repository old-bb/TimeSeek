# -*- coding: utf-8 -*-
"""TimeSeek 19-slide defense deck.

An editorial, photo-led system: ink/paper contrast, sans-serif slide titles, serif
display statements, real product screenshots, lecture frames, audio waveform and
data charts. Content and timing remain aligned with the 40-page report and the
19-page speaker script.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from pptx import Presentation
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "交付材料"
OUT = Path(os.environ.get("PPT_OUT", OUT_DIR / "07组_TimeSeek知识时光机_项目展示.pptx"))
FIG = ROOT / "docs" / "figures_v3"
SHOT = ROOT / "web" / "screenshots"
NOTES = json.loads((ROOT / "docs" / "ppt_notes_v4.json").read_text(encoding="utf-8"))

S = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))
EXT = json.loads((ROOT / "reports" / "real_ext_v1" / "summary.json").read_text(encoding="utf-8"))

DARK = RGBColor(0x1D, 0x20, 0x1B)
DARK2 = RGBColor(0x28, 0x2B, 0x24)
PAPER = RGBColor(0xF7, 0xF2, 0xE8)
CREAM = RGBColor(0xFB, 0xF7, 0xEF)
INK = RGBColor(0x1D, 0x1B, 0x16)
INK2 = RGBColor(0x43, 0x3D, 0x33)
MUTED = RGBColor(0x6F, 0x66, 0x59)
RULE = RGBColor(0xD7, 0xCA, 0xB4)
ACCENT = RGBColor(0xB4, 0x44, 0x2B)
ACCENT_SOFT = RGBColor(0xF0, 0xE2, 0xD8)
GOLD = RGBColor(0xC4, 0xA0, 0x60)
CREAM_MUTED = RGBColor(0xCB, 0xBF, 0xA8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK_RULE = RGBColor(0x4B, 0x4D, 0x42)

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
    s = str(s)
    s = re.sub(r"[ \t\u3000]*\*\*[ \t\u3000]*", "**", s)
    s = re.sub(rf"(?<=[{CJK}])[ \t\u3000]+(?=[{ALNUM}])", "", s)
    s = re.sub(rf"(?<=[{ALNUM}])[ \t\u3000]+(?=[{CJK}])", "", s)
    return s


def _style(run, *, size, bold=False, color=INK, font=SANS, italic=False):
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


def _strip_style(shp):
    style = shp._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if style is not None:
        shp._element.remove(style)
    return shp


def txt(slide, x, y, w, h, text="", *, size=16, bold=False, color=INK, font=SANS,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.22, space_after=2,
        italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.01)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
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


def rect(slide, x, y, w, h, *, fill=None, line=None, line_w=0.75, dash=False, shape=MSO_SHAPE.RECTANGLE):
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


def pic(slide, path, x, y, w, h, *, border=RULE, border_w=0.75):
    shp = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    if border is not None:
        shp.line.color.rgb = border
        shp.line.width = Pt(border_w)
    return shp


def base(num: int, *, dark=False, backup=False):
    slide = prs.slides.add_slide(BLANK)
    rect(slide, 0, 0, SW, SH, fill=DARK if dark else PAPER)
    txt(slide, 11.72, 7.03, 0.78, 0.22, f"{num:02d}/19", size=9.2,
        color=CREAM_MUTED if dark else MUTED, align=PP_ALIGN.RIGHT)
    if backup:
        txt(slide, 10.98, 0.60, 1.55, 0.25, "备查", size=11.3, color=ACCENT if not dark else GOLD,
            align=PP_ALIGN.RIGHT)
    return slide


def title(slide, text, *, dark=False, size=30, y=0.52, w=11.3):
    return txt(slide, 0.85, y, w, 0.72, text, size=size, bold=True, color=CREAM if dark else INK,
               font=SANS, line_spacing=1.06)


def lead(slide, text, *, dark=False, y=1.24, size=14.6, w=11.5, color=None):
    return txt(slide, 0.85, y, w, 0.40, text, size=size,
               color=color or (CREAM_MUTED if dark else MUTED))


def set_notes(slide, idx: int):
    slide.notes_slide.notes_text_frame.text = tight(NOTES[idx - 1])


def table(slide, x, y, widths, headers, rows, row_heights, *, header_h=0.38, size=12.4,
          head_size=12.1, pad=0.06, rule_color=RULE, head_color=MUTED):
    total = sum(widths)
    xs = [x]
    for w in widths:
        xs.append(xs[-1] + w)
    rule(slide, x, y, x + total, color=INK, width=1.1)
    for j, hd in enumerate(headers):
        txt(slide, xs[j] + pad, y + 0.06, widths[j] - 2 * pad, header_h - 0.04, hd,
            size=head_size, bold=True, color=head_color)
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
sl = base(1, dark=True)
rect(sl, 0.82, 1.06, 0.055, 2.72, fill=ACCENT)
txt(sl, 1.06, 0.98, 5.4, 0.30, "《深度学习实践》期末项目", size=12.2, color=GOLD)
txt(sl, 1.06, 1.26, 5.4, 0.80, "TimeSeek", size=47.0, bold=True, color=CREAM, font=SERIF)
txt(sl, 1.06, 1.94, 5.4, 0.80, "知识时光机", size=47.0, bold=True, color=CREAM, font=SERIF)
txt(sl, 1.06, 2.90, 5.7, 0.40, "面向长教学视频的证据检索与学习系统", size=18.6, color=CREAM_MUTED)
txt(sl, 1.06, 3.40, 5.5, 0.34, "检索 · 回看 · 讲义 · 闯关 · 计划", size=12.8, color=GOLD)
rule(sl, 1.06, 4.02, 6.10, color=GOLD, width=0.8)
txt(sl, 1.06, 4.18, 5.3, 0.34, "07组　侯烁（组长） / 单议 / 李新宇 / 杨子谦", size=14.0, bold=True, color=CREAM)
txt(sl, 1.06, 4.60, 5.1, 0.30, "组长：侯烁　组员：单议、李新宇、杨子谦", size=11.2, color=CREAM_MUTED)
txt(sl, 1.06, 5.82, 5.0, 0.32, "2026年12月", size=12.8, color=CREAM_MUTED)

pic(sl, FIG / "ui_watch.png", 6.55, 1.15, 5.90, 3.32, border=GOLD, border_w=0.9)
txt(sl, 6.62, 4.54, 5.8, 0.24, "证据工作台：一句提问，找到时间、原文与画面", size=10.7, color=CREAM_MUTED)
pic(sl, FIG / "handout_cover.png", 6.55, 4.88, 2.67, 1.75, border=GOLD, border_w=0.75)
pic(sl, FIG / "ui_map.png", 9.38, 4.88, 3.07, 1.73, border=GOLD, border_w=0.75)
set_notes(sl, 1)


# ================================================================ 02 problem
sl = base(2)
title(sl, "复习的断点")
pic(sl, FIG / "demo_slide_02.png", 0.85, 1.48, 5.85, 3.29)
txt(sl, 0.86, 4.86, 5.8, 0.26, "demo·《模型评估与早停》第2页", size=11.2, color=MUTED)
txt(sl, 0.85, 5.16, 6.15, 1.02, "“训练集表现越来越好，\n换一批数据却变差。”", size=23.0, bold=True,
    color=INK, font=SERIF, line_spacing=1.22)
txt(sl, 0.85, 6.28, 5.9, 0.40, "这句话在第几分钟？", size=18.5, bold=True, color=ACCENT)

rule(sl, 7.15, 1.49, 12.48, color=RULE, width=0.75)
items = [
    ("01", "找不回", "12分钟视频，只能来回拖进度条。"),
    ("02", "搜不全", "老师没念的课件词，字幕搜索找不到。"),
    ("03", "学不完", "找到片段之后，复习仍缺少讲义、练习与计划。"),
]
yy = 1.62
for i, (num, head, body) in enumerate(items):
    txt(sl, 7.15, yy + 0.08, 0.78, 0.48, num, size=23.0, color=GOLD, font=NUM)
    txt(sl, 7.98, yy, 4.5, 0.38, head, size=18.5, bold=True, color=INK)
    txt(sl, 7.98, yy + 0.43, 4.42, 0.68, body, size=14.2, color=INK2, line_spacing=1.28)
    yy += 1.44
    if i < 2:
        rule(sl, 7.15, yy - 0.22, 12.48, color=RULE, width=0.6)
txt(sl, 7.15, 5.96, 5.2, 0.38, "问题不止在检索，也在检索之后的学习。", size=14.2, color=MUTED)
set_notes(sl, 2)


# ================================================================ 03 learning loop
sl = base(3)
title(sl, "学习流程")
lead(sl, "从导入到复核，每一步都落在同一条证据链上")
tiles = [
    ("导入", "视频库", "本地视频\n解析为可检索索引", "ui_library.png"),
    ("定位", "证据工作台", "一句提问\n证据卡·回到原片", "ui_watch.png"),
    ("成书", "配套讲义", "按页成章\nHTML·Word·Markdown", "ui_handout_tile.png"),
    ("闯关", "AI助教", "知识点→基础题\n一次全对解锁", "ui_map.png"),
    ("复核", "实验报告", "冻结指标\n逐题明细与失败", "ui_experiments_tile.png"),
]
for i, (stage, page, desc, img) in enumerate(tiles):
    x = 0.85 + i * 2.36
    pic(sl, FIG / img, x, 1.74, 2.18, 1.226)
    txt(sl, x, 3.08, 2.12, 0.26, stage, size=11.6, bold=True, color=GOLD)
    txt(sl, x, 3.34, 2.16, 0.38, page, size=17.0, bold=True, color=INK)
    txt(sl, x, 3.78, 2.16, 0.62, desc, size=12.4, color=INK2, line_spacing=1.30)

rect(sl, 0.85, 4.98, 11.63, 1.40, fill=INK)
rect(sl, 0.85, 4.98, 0.06, 1.40, fill=ACCENT)
txt(sl, 1.10, 5.15, 11.2, 0.42, "五个页面，一条证据链。", size=20.5, bold=True, color=CREAM, font=SERIF)
txt(sl, 1.10, 5.64, 11.2, 0.34, "同一套章节、原文、关键帧与时间范围，贯穿检索、成书、闯关与计划。",
    size=14.4, color=CREAM)
txt(sl, 1.10, 6.04, 11.2, 0.26,
    "讲义、题目与学习计划复用同一套章节、原文和关键帧；学习环节沿用同一套证据，没有另建内容源。",
    size=11.0, color=CREAM_MUTED)
set_notes(sl, 3)


# ================================================================ 04 architecture
sl = base(4, dark=True)
title(sl, "系统结构", dark=True)
lead(sl, "界面、服务、模型与数据三层；检索与学习共享同一套证据", dark=True)

cx, cw = 1.95, 7.22
txt(sl, 0.85, 1.98, 1.0, 0.28, "界面层", size=11.3, bold=True, color=GOLD)
ui = ["视频库", "证据工作台", "配套讲义", "AI助教", "实验报告"]
bw = (cw - 4 * 0.09) / 5
for i, name in enumerate(ui):
    x = cx + i * (bw + 0.09)
    rect(sl, x, 1.91, bw, 0.56, fill=DARK2, line=DARK_RULE, line_w=0.65)
    txt(sl, x, 2.04, bw, 0.33, name, size=11.7, bold=True, color=CREAM, align=PP_ALIGN.CENTER)
arrow(sl, 5.56, 2.47, 5.56, 2.92, color=GOLD, width=0.8)

txt(sl, 0.85, 3.06, 1.0, 0.28, "服务层", size=11.3, bold=True, color=GOLD)
svc = [
    ("索引与检索", "上传与队列\n双路提取·四模式检索", False),
    ("学习支持", "配套讲义·知识点闯关\n学习计划·五角色评议", True),
    ("评测与报告", "开发集校准·冻结测试\n逐题明细与失败样例", False),
]
sw = (cw - 2 * 0.12) / 3
for i, (head, body, hi) in enumerate(svc):
    x = cx + i * (sw + 0.12)
    rect(sl, x, 2.98, sw, 0.98, fill=DARK2, line=GOLD if hi else DARK_RULE, line_w=1.0 if hi else 0.65)
    if hi:
        rect(sl, x, 3.96, sw, 0.035, fill=ACCENT)
    txt(sl, x + 0.15, 3.09, sw - 0.30, 0.32, head, size=13.4, bold=True, color=CREAM)
    txt(sl, x + 0.15, 3.46, sw - 0.30, 0.44, body, size=10.8, color=CREAM_MUTED, line_spacing=1.24)
arrow(sl, 5.56, 3.96, 5.56, 4.45, color=GOLD, width=0.8)

txt(sl, 0.85, 4.60, 1.0, 0.56, "模型与\n数据层", size=11.3, bold=True, color=GOLD, line_spacing=1.15)
data = [
    ("本地模型", "Whisper-small / RapidOCR\nBGE-small-zh", False),
    ("持久化", "SQLite六表·版本目录\n关键帧 / 向量 / 清单", False),
    ("外接API", "仅AI助教进阶题\n逐字依据校验", True),
]
for i, (head, body, dash) in enumerate(data):
    x = cx + i * (sw + 0.12)
    rect(sl, x, 4.52, sw, 0.98, fill=DARK2, line=GOLD if dash else DARK_RULE, line_w=0.65, dash=dash)
    txt(sl, x + 0.15, 4.63, sw - 0.30, 0.32, head, size=13.2, bold=True, color=CREAM)
    txt(sl, x + 0.15, 5.00, sw - 0.30, 0.44, body, size=10.8, color=CREAM_MUTED, line_spacing=1.24)
txt(sl, 0.85, 6.08, 8.4, 0.34,
    "FastAPI单进程，17个接口；核心流程本地运行，只有AI助教进阶题按需调用外接API。",
    size=11.7, color=CREAM_MUTED)

for i, img in enumerate(["ui_library.png", "ui_handout_tile.png", "ui_map.png"]):
    pic(sl, FIG / img, 9.58, 1.60 + i * 1.70, 2.82, 1.586, border=GOLD, border_w=0.75)
set_notes(sl, 4)


# ================================================================ 05 dual evidence
sl = base(5)
title(sl, "双路证据")
lead(sl, "语音与课件画面分别建索引，统一到毫秒时间轴")
rect(sl, 0.85, 1.62, 5.65, 3.64, fill=INK)
txt(sl, 1.08, 1.78, 5.1, 0.28, "语音通道 / Whisper-small", size=12.0, bold=True, color=GOLD)
pic(sl, FIG / "wave_dark.png", 1.05, 2.13, 5.25, 1.666, border=None)
txt(sl, 1.08, 3.92, 5.15, 0.86, "“早停EarlyStopping，耐心值5：连续5轮没有改善就停下来。”",
    size=14.1, color=CREAM, line_spacing=1.30)
txt(sl, 1.08, 4.76, 5.0, 0.28, "语音首条00:45.4；同窗画面另附为上下文", size=11.0, color=CREAM_MUTED)

pic(sl, FIG / "demo_slide_03.png", 6.85, 1.62, 5.62, 3.16)
txt(sl, 6.86, 4.88, 5.5, 0.28, "课件页03：早停EarlyStopping，耐心值5", size=12.0, bold=True, color=ACCENT)
txt(sl, 6.86, 5.20, 5.5, 0.26, "OCR首见00:46；保留2秒采样延迟", size=11.2, color=MUTED)

rule(sl, 0.85, 5.56, 12.48, color=RULE, width=0.7)
facts = [
    ("12秒窗 / 6秒步", "从0开始滑动；首窗为[0,12秒)"),
    ("整数毫秒 · 左闭右开", "ASR取句首；OCR取首见PTS"),
    ("锚点≠预播点", "命中看锚点；回看从锚点前1秒起播"),
]
for i, (h, b) in enumerate(facts):
    x = 0.85 + i * 3.92
    txt(sl, x, 5.72, 3.65, 0.34, h, size=15.4, bold=True, color=INK)
    txt(sl, x, 6.12, 3.60, 0.34, b, size=12.2, color=MUTED)
    if i:
        vrule(sl, x - 0.26, 5.72, 6.46, color=RULE, width=0.6)
set_notes(sl, 5)


# ================================================================ 06 four modes
sl = base(6)
title(sl, "四模式检索")
lead(sl, "同一问题，可以只看字面、只听、只看，或两路融合")
modes = [
    ("关键词", "字面重合度\n无模型基线", "mode_keyword.png", False),
    ("仅语音", "口播转写的语义\nBGE余弦相似度", "mode_asr.png", False),
    ("仅画面", "课件文字的语义\nBGE余弦相似度", "mode_ocr.png", False),
    ("语音+画面", "两路独立打分\n强路0.8+弱路0.2", "mode_fusion.png", True),
]
for i, (head, body, img, hi) in enumerate(modes):
    x = 0.85 + i * 2.95
    pic(sl, FIG / img, x, 1.68, 2.77, 1.558, border=ACCENT if hi else RULE, border_w=1.25 if hi else 0.75)
    txt(sl, x, 3.42, 2.68, 0.40, head, size=18.2, bold=True, color=ACCENT if hi else INK)
    if hi:
        txt(sl, x + 2.02, 3.48, 0.72, 0.24, "默认", size=11.0, bold=True, color=ACCENT, align=PP_ALIGN.RIGHT)
    txt(sl, x, 3.88, 2.68, 0.62, body, size=13.0, color=INK2, line_spacing=1.34)

rule(sl, 0.85, 4.92, 12.48, color=RULE, width=0.75)
txt(sl, 0.85, 5.10, 11.7, 0.66, "融合分 = 0.8×强路 + 0.2×弱路", size=26.5, bold=True, color=INK, font=SERIF)
txt(sl, 0.85, 5.96, 11.7, 0.34,
    "两路都存在时取强路与弱路；只有一路时直接用该路原分。阈值由开发集选出，测试集冻结后不再调整。",
    size=12.8, color=INK2)
set_notes(sl, 6)


# ================================================================ 07 evidence card
sl = base(7, dark=True)
title(sl, "证据卡", dark=True)
txt(sl, 0.85, 1.50, 3.2, 0.86, "把时间、原文和画面\n放在一张卡上。", size=20.5, bold=True,
    color=CREAM, font=SERIF, line_spacing=1.26)
points = [
    ("时间", "12秒窗口、锚点、预播点"),
    ("原文", "老师原话或课件原文，并附同窗另一路"),
    ("状态", "证据充分 / 弱证据 / 未找到"),
    ("回看", "点击才定位；预播1秒，实测误差0毫秒"),
]
yy = 2.72
for label, body in points:
    txt(sl, 0.85, yy, 0.72, 0.30, label, size=12.6, bold=True, color=GOLD)
    txt(sl, 1.58, yy - 0.02, 2.52, 0.72, body, size=13.8, color=CREAM, line_spacing=1.26)
    yy += 0.80
txt(sl, 0.85, 6.02, 3.2, 0.30, "相似度只用于排序，不是正确概率。", size=11.8, color=CREAM_MUTED)

pic(sl, SHOT / "real-watch-detail.png", 4.35, 1.34, 8.35, 4.695, border=GOLD, border_w=0.9)
txt(sl, 4.36, 6.12, 8.2, 0.26, "真实界面：证据卡展开；回到原片00:47，实测误差0毫秒", size=11.0, color=CREAM_MUTED)
set_notes(sl, 7)


# ================================================================ 08 handout
sl = base(8)
title(sl, "配套讲义")
lead(sl, "把视频按课件页排成书，原文不改写。")
pic(sl, FIG / "handout_cover.png", 0.85, 1.55, 4.25, 2.784)
txt(sl, 0.86, 4.55, 4.1, 0.40, "4章 · 4关键帧 · 6道自测", size=17.8, bold=True, color=INK)
txt(sl, 0.86, 4.99, 4.1, 0.30, "主片14章 · 12道自测", size=12.3, color=MUTED)
pic(sl, FIG / "ui_handout.png", 5.50, 1.55, 6.85, 4.01)
txt(sl, 5.52, 5.63, 6.7, 0.26, "目录、章节页、原文与下载入口", size=11.0, color=MUTED)
rect(sl, 0.85, 5.96, 11.63, 0.62, fill=INK)
rect(sl, 0.85, 5.96, 0.06, 0.62, fill=ACCENT)
txt(sl, 1.10, 6.12, 11.2, 0.32, "严格抽取；HTML / Word / Markdown三种格式；每段原文带时间，可直接回到原片。",
    size=13.8, color=CREAM)
set_notes(sl, 8)


# ================================================================ 09 practice
sl = base(9)
title(sl, "知识点闯关")
lead(sl, "先看知识点，再答基础题；一次全对，解锁下一章。")
pic(sl, FIG / "ui_intro.png", 0.85, 1.60, 5.52, 3.105)
txt(sl, 0.86, 4.77, 5.35, 0.30, "① 先读本章知识点", size=12.4, bold=True, color=ACCENT)
txt(sl, 0.86, 5.09, 5.38, 0.32, "知识点全部取自本章课件原文。", size=12.4, color=INK2)
pic(sl, FIG / "ui_quiz_tile.png", 6.96, 1.60, 5.52, 3.105)
txt(sl, 6.97, 4.77, 5.35, 0.30, "② 再答基础题", size=12.4, bold=True, color=ACCENT)
txt(sl, 6.97, 5.09, 5.45, 0.32, "规则模板出题，不调用大模型；答错先看原文依据，再练一轮。", size=12.4, color=INK2)
rect(sl, 0.85, 5.56, 11.63, 0.86, fill=INK)
rect(sl, 0.85, 5.56, 0.06, 0.86, fill=ACCENT)
txt(sl, 1.10, 5.70, 11.2, 0.34, "每章2–4个知识点、最多2道基础题；一次全对过关，解锁下一章。",
    size=15.2, color=CREAM)
txt(sl, 1.10, 6.08, 11.2, 0.28,
    "进阶题由外接API按需生成，服务端逐字校验题面、选项、答案与依据；不计入过关。",
    size=11.8, color=CREAM_MUTED)
set_notes(sl, 9)


# ================================================================ 10 plan
sl = base(10)
title(sl, "学习计划")
txt(sl, 0.85, 1.46, 3.65, 1.52, "按章分天，\n按最忙的一天\n查预算。", size=25.0, bold=True,
    color=INK, font=SERIF, line_spacing=1.24)
rule(sl, 0.85, 3.16, 2.35, color=ACCENT, width=1.6)
txt(sl, 0.85, 3.32, 3.60, 0.72, "多出的天数转为复盘或自测；复盘也计入总时长。",
    size=13.2, color=INK2, line_spacing=1.28)
txt(sl, 0.85, 4.06, 3.60, 0.88,
    "预算看最忙的一天：主片3天×30分钟为29 / 33 / 25分钟，第2天超3分钟即提示。",
    size=13.2, color=INK2, line_spacing=1.28)
txt(sl, 0.85, 5.04, 1.68, 0.46, "288组", size=25.0, bold=True, color=INK)
txt(sl, 0.85, 5.49, 1.75, 0.28, "计划组合 · 0错判", size=10.8, color=MUTED)
txt(sl, 2.62, 5.04, 1.68, 0.46, "42道", size=25.0, bold=True, color=INK)
txt(sl, 2.62, 5.49, 1.85, 0.28, "自测题归章 · 0不一致", size=10.8, color=MUTED)
rule(sl, 0.85, 5.96, 3.98, color=RULE, width=0.7)
txt(sl, 0.85, 6.08, 3.68, 0.34, "**问一句**：弱证据只给线索，无证据拒答。", size=12.4, color=INK2)
pic(sl, SHOT / "real-assistant-plan.png", 4.58, 1.50, 7.90, 4.441)
txt(sl, 4.60, 6.04, 7.85, 0.28, "真实界面：7天排期、每天30分钟；第1章3分钟，配1道自测。",
    size=11.0, color=MUTED)
set_notes(sl, 10)


# ================================================================ 11 learning validation
sl = base(11, dark=True)
title(sl, "学习功能验证", dark=True)
lead(sl, "检查规则正确性与端到端可用性；未开展学习者成绩对照实验。", dark=True)
cards = [
    ("ui_handout_tile.png", "4章 · 6道自测", "demo4章6道；主片14章12道；三种格式导出通过。"),
    ("ui_quiz_tile.png", "13知识点 · 8基础题", "答错给依据；一次全对解锁；浏览器流程通过。"),
    ("real-assistant-plan.png", "288组 · 0错判", "42道自测归章0不一致；超预算提示到天。"),
    ("ui_experiments_tile.png", "81项pytest", "真实UI 26/26；HTTP e2e 26/26；mock 28/28。"),
]
for i, (img, stat, desc) in enumerate(cards):
    x = 0.85 + i * 2.975
    pic(sl, SHOT / img if img.startswith("real-") else FIG / img, x, 1.60, 2.70, 1.518,
        border=GOLD, border_w=0.75)
    txt(sl, x, 3.22, 2.70, 0.40, stat, size=17.8, bold=True, color=CREAM)
    txt(sl, x, 3.66, 2.64, 0.62, desc, size=11.5, color=CREAM_MUTED, line_spacing=1.28)
rule(sl, 0.85, 4.64, 12.48, color=DARK_RULE, width=0.7)
txt(sl, 0.85, 4.82, 6.15, 1.24, "验证的是规则与可用性，\n不是学习成绩。", size=29.0, bold=True,
    color=CREAM, font=SERIF, line_spacing=1.22)
txt(sl, 6.95, 4.88, 5.45, 0.62, "本次未开展学习者成绩对照实验；\n学习收益需要独立的学习者实验验证。",
    size=13.0, color=CREAM, line_spacing=1.34)
rule(sl, 6.95, 5.58, 12.42, color=DARK_RULE, width=0.6)
txt(sl, 6.95, 5.70, 5.45, 0.58,
    "进阶题失败只影响该题；\n基础闯关、讲义、问一句与学习计划不依赖外接API。",
    size=11.7, color=CREAM_MUTED, line_spacing=1.28)
set_notes(sl, 11)


# ================================================================ 12 evaluation protocol
sl = base(12)
title(sl, "评测协议")
lead(sl, "开发集选阈值；冻结测试只报告一次；真实素材另记。")
blocks = [
    ("开发集 · 调参", "demo_slide_02.png", "24题", "demo8题 + lecture_main16题\n18正例 + 6无答案",
     "只用于选阈值与误差诊断", False),
    ("冻结测试 · 只报告一次", "blind_slide_05.png", "30题", "blind_test五类各6题\n24正例 + 6无答案",
     "冻结后只跑一次；test_frozen_v1", True),
    ("真实素材 · 另账", "real_frame_16x9.jpg", "24题", "公开课10分钟节选\n18正例 + 6无答案",
     "项目组事后标注；不调参，不计入主指标", False),
]
for i, (eyebrow, img, num, detail, use, hi) in enumerate(blocks):
    x = 0.85 + i * 3.94
    txt(sl, x, 1.56, 3.66, 0.28, eyebrow, size=12.0, bold=True, color=ACCENT if hi else INK2)
    pic(sl, FIG / img, x, 1.88, 3.75, 2.109, border=ACCENT if hi else RULE, border_w=1.25 if hi else 0.75)
    txt(sl, x, 4.06, 3.60, 0.62, num, size=33.0, bold=True, color=ACCENT if hi else INK)
    txt(sl, x, 4.72, 3.56, 0.62, detail, size=13.2, color=INK2, line_spacing=1.30)
    txt(sl, x, 5.38, 3.56, 0.30, use, size=11.8, color=MUTED)
rule(sl, 0.85, 5.86, 12.48, color=RULE, width=0.75)
txt(sl, 0.85, 6.00, 11.6, 0.32,
    "阈值：keyword 0.0909 · asr 0.6261 · ocr 0.4602 · fusion 0.4828", size=13.4, color=INK2)
txt(sl, 0.85, 6.40, 11.6, 0.32,
    "阈值与config_hash绑定；配置不一致时一律判为弱证据。测试题、失败样例与逐题明细全部保留。",
    size=12.2, color=MUTED)
set_notes(sl, 12)


# ================================================================ 13 results
sl = base(13, dark=True)
title(sl, "检索结果", dark=True)
lead(sl, "冻结测试24道正例；真实公开课24题另记。", dark=True)
rect(sl, 0.85, 1.56, 6.20, 3.84, fill=CREAM)
txt(sl, 1.05, 1.68, 5.70, 0.28, "四模式命中率（冻结测试）", size=11.8, bold=True, color=INK2)
pic(sl, FIG / "ppt_results.png", 1.05, 1.96, 5.78, 3.122, border=None)
txt(sl, 1.05, 5.12, 5.74, 0.24, "实心为Hit@1，空心为Hit@3；四模式共用同一批24道正例。",
    size=10.2, color=MUTED)

stats = [
    (7.32, 1.56, "83.3%", "融合Hit@1（冻结正例24道）", 31.0),
    (9.98, 1.56, "100%", "融合Hit@3", 31.0),
    (7.32, 2.72, "16.7%→100%", "仅画面题：仅语音→仅画面", 23.0),
    (9.98, 2.72, "0/6", "无答案误报", 31.0),
    (7.32, 3.88, "4.2%", "正例拒答率", 31.0),
    (9.98, 3.88, "37ms", "检索延迟中位", 31.0),
]
for x, y, val, label, sz in stats:
    txt(sl, x, y, 2.46, 0.62, val, size=sz, bold=True, color=CREAM)
    txt(sl, x, y + 0.60, 2.46, 0.30, label, size=11.2, color=CREAM_MUTED)

rule(sl, 0.85, 5.58, 12.48, color=DARK_RULE, width=0.7)
bottom = [
    ("真实公开课 · 另记", "融合Hit@1 83.3%，Hit@3 94.4%；\n无答案误报0/6。", 0.85, 3.72),
    ("单路并不弱", "仅画面79.2%、仅语音70.8%、关键词75.0%。", 4.86, 3.72),
    ("融合仍有空间", "oracle上界24/24，融合20/24；\n瓶颈在排序与融合。", 8.87, 3.61),
]
for head, body, x, w in bottom:
    txt(sl, x, 5.72, w, 0.28, head, size=11.8, bold=True, color=GOLD)
    txt(sl, x, 6.02, w, 0.52, body, size=12.4, color=CREAM, line_spacing=1.28)
txt(sl, 0.85, 6.62, 11.6, 0.28,
    "“证据充分”不等于“首条正确”：3道证据充分但首条错、1道弱证据正例，全部保留。",
    size=11.8, color=CREAM_MUTED)
set_notes(sl, 13)


# ================================================================ 14 contributions
sl = base(14)
title(sl, "主要创新")
lead(sl, "从证据获取，到学习支持，再到可信评测。")
rows = [
    ("证据式检索与回看", "时间、原文、关键帧与同窗上下文构成证据卡；每次结论都能回到原片。", "mode_fusion.png", False),
    ("双路证据与四模式对照", "语音与画面独立建索引，四模式可对照；仅画面题ASR 16.7%→OCR 100%。", "mode_asr.png", False),
    ("抽取式配套讲义", "按课件页成章、原文不改写；demo4章6道自测，HTML / Word / Markdown三种导出。", "ui_handout_tile.png", False),
    ("证据约束的闯关与学习计划", "规则出题、一次全对、按最忙一天判预算；288组零错判，进阶题逐字校验依据。", "real-assistant-plan.png", True),
    ("校准–冻结评测与失败保留", "开发集选阈值、测试集只报告一次；配置、失败与逐题结果都可复算。", "ui_experiments_tile.png", False),
]
for i, (head, body, img, hi) in enumerate(rows):
    y = 1.58 + i * 0.95
    if hi:
        rect(sl, 0.85, y - 0.02, 11.63, 0.90, fill=ACCENT_SOFT)
        rect(sl, 0.85, y - 0.02, 0.05, 0.90, fill=ACCENT)
    pic(sl, SHOT / img if img.startswith("real-") else FIG / img, 0.97, y + 0.08, 1.40, 0.788,
        border=ACCENT if hi else RULE, border_w=1.0 if hi else 0.6)
    txt(sl, 2.55, y + 0.23, 0.45, 0.28, f"0{i + 1}", size=11.8, color=ACCENT if hi else GOLD, font=NUM)
    txt(sl, 2.98, y + 0.02, 9.30, 0.34, head, size=16.0, bold=True, color=ACCENT if hi else INK)
    txt(sl, 2.98, y + 0.40, 9.32, 0.32, body, size=12.1, color=INK2, line_spacing=1.22)
    rule(sl, 0.85, y + 0.94, 12.48, color=RULE, width=0.55)
txt(sl, 0.85, 6.48, 11.6, 0.30,
    "未提出新模型；贡献集中在证据组织、证据转化为学习材料与可复算的评测设计。学习功能与检索共用同一套证据。",
    size=11.9, color=MUTED)
set_notes(sl, 14)


# ================================================================ 15 limits
sl = base(15, dark=True)
title(sl, "边界与下一步", dark=True)
lead(sl, "已知局限，以及下一步要补的证据。", dark=True)
txt(sl, 0.85, 1.52, 4.0, 0.34, "当前边界", size=17.0, bold=True, color=GOLD)
txt(sl, 6.85, 1.52, 4.0, 0.34, "下一步", size=17.0, bold=True, color=GOLD)
vrule(sl, 6.50, 1.55, 5.40, color=DARK_RULE, width=0.7)
left = [
    "样片以自绘白底课件与合成语音为主；\n真实外测仅1段10分钟公开课、24题。",
    "dev24 / test30 / 真实24；样本小，95%置信区间较宽。",
    "ASR对英文术语、OCR对公式与上下标仍会出错；\n融合固定0.8/0.2，存在强路带偏。",
    "三个模型均为预训练推理，未重训；\n未开展学习者成绩对照实验；\nCPU解析10分钟视频需6–10分钟。",
]
right = [
    "扩充真实课程与独立双标，建立可重复的外部评测集。",
    "探索cross-encoder重排或学习式融合；\n只在开发集与新外测上调参。",
    "改进ASR术语纠错与OCR公式、上下标和版面识别。",
    "开展学习功能前后测与延迟保持实验，人工抽检进阶题；完善跨设备体验与并发。",
]
for x, arr in ((0.85, left), (6.85, right)):
    yy = 1.98
    for text in arr:
        rect(sl, x, yy + 0.10, 0.055, 0.055, fill=GOLD)
        txt(sl, x + 0.19, yy, 5.30, 0.80, text, size=12.5, color=CREAM_MUTED, line_spacing=1.30)
        yy += 0.88
rule(sl, 0.85, 5.58, 12.48, color=DARK_RULE, width=0.7)
for i, img in enumerate(["demo_slide_02.png", "blind_slide_05.png", "real_frame_16x9.jpg"]):
    pic(sl, FIG / img, 0.85 + i * 1.71, 5.74, 1.60, 0.90, border=GOLD, border_w=0.6)
txt(sl, 6.28, 5.72, 3.0, 0.24, "评测素材", size=10.8, bold=True, color=GOLD)
txt(sl, 6.28, 5.98, 6.10, 0.32, "受控样片 · 冻结盲测 · 真实公开课", size=13.2, color=CREAM)
txt(sl, 6.28, 6.36, 6.10, 0.28,
    "三类规模24 / 30 / 24题；真实外测由项目组事后标注，仅作外部抽测。",
    size=10.8, color=CREAM_MUTED)
set_notes(sl, 15)


# ================================================================ 16 demo
sl = base(16)
title(sl, "现场演示")
lead(sl, "3分钟：检索、回看、讲义、闯关、计划。")
steps = [
    ("01", "检索与回看", "搜Early Stopping，首条48秒；点回原片，误差0毫秒。", "ui_watch.png"),
    ("02", "配套讲义", "打开4章书页，看原文与关键帧，下载HTML。", "ui_handout_tile.png"),
    ("03", "知识点闯关", "基础题答错先看依据；一次全对，再做进阶题。", "ui_quiz_tile.png"),
    ("04", "计划与报告", "7天30分钟计划；实验报告看主表与失败行。", "real-assistant-plan.png"),
]
for i, (num, head, body, img) in enumerate(steps):
    x = 0.85 + i * 2.96
    pic(sl, SHOT / img if img.startswith("real-") else FIG / img, x, 1.60, 2.75, 1.547,
        border=RULE, border_w=0.7)
    txt(sl, x, 3.28, 0.48, 0.28, num, size=14.6, color=ACCENT, font=NUM)
    txt(sl, x + 0.50, 3.26, 2.28, 0.34, head, size=15.8, bold=True, color=INK)
    txt(sl, x, 3.72, 2.68, 0.76, body, size=12.0, color=INK2, line_spacing=1.30)
rule(sl, 0.85, 4.80, 12.48, color=RULE, width=0.75)
rect(sl, 0.85, 5.28, 11.63, 1.14, fill=INK)
rect(sl, 0.85, 5.28, 0.06, 1.14, fill=ACCENT)
txt(sl, 1.10, 5.46, 11.15, 0.32,
    "演示人：侯烁　·　现场：启动演示.bat → 视频库 → 证据工作台 → 配套讲义 → AI助教 → 实验报告",
    size=12.9, color=CREAM)
txt(sl, 1.10, 5.90, 11.15, 0.30,
    "备用：演示操作卡、49秒截图回放、预置链接；若检索变慢，先展示已预热的demo。",
    size=11.4, color=CREAM_MUTED)
set_notes(sl, 16)


# ================================================================ 17 team
sl = base(17, dark=True)
title(sl, "团队", dark=True)
members = [
    ("侯烁", "组长 / 总体方案", "总体方案、检索与评测主线、配套讲义与排个计划、真实外测与统稿"),
    ("单议", "语音与画面管线", "Whisper / RapidOCR、抽帧判页、时间对齐、样片与题库"),
    ("李新宇", "前端与证据交互", "五页面、播放器与证据联动、配套讲义与AI助教页面、浏览器回归"),
    ("杨子谦", "测试与交付", "pytest / e2e / doctor、运行说明、一键演示、材料与数字一致性复核"),
]
for i, (name, role, work) in enumerate(members):
    y = 1.40 + i * 0.78
    txt(sl, 0.85, y, 1.10, 0.32, name, size=16.2, bold=True, color=GOLD, font=SERIF)
    txt(sl, 2.00, y - 0.01, 4.90, 0.32, role, size=13.8, bold=True, color=CREAM)
    txt(sl, 2.00, y + 0.34, 4.95, 0.40, work, size=10.7, color=CREAM_MUTED, line_spacing=1.25)
rule(sl, 0.85, 4.68, 7.30, color=GOLD, width=0.8)
txt(sl, 0.85, 4.86, 6.65, 0.70, "谢谢，欢迎各位老师提问。", size=33.5, bold=True, color=CREAM, font=SERIF)
txt(sl, 0.85, 5.72, 6.20, 0.30, "07组 · 2026年12月", size=12.4, color=CREAM_MUTED)
txt(sl, 0.85, 6.30, 6.60, 0.26, "TimeSeek知识时光机 · 面向长教学视频的证据检索与学习系统",
    size=10.4, color=GOLD)

pic(sl, FIG / "ui_watch.png", 8.30, 1.40, 4.10, 2.305, border=GOLD, border_w=0.8)
txt(sl, 8.31, 3.75, 4.05, 0.24, "证据工作台", size=10.2, color=CREAM_MUTED)
pic(sl, FIG / "ui_handout_tile.png", 8.30, 4.06, 1.98, 1.113, border=GOLD, border_w=0.6)
pic(sl, FIG / "ui_map.png", 10.42, 4.06, 1.98, 1.113, border=GOLD, border_w=0.6)
txt(sl, 8.31, 5.22, 1.95, 0.24, "配套讲义", size=10.0, color=CREAM_MUTED)
txt(sl, 10.43, 5.22, 1.95, 0.24, "学习地图", size=10.0, color=CREAM_MUTED)
rule(sl, 8.30, 5.62, 12.40, color=DARK_RULE, width=0.7)
txt(sl, 8.30, 5.78, 4.10, 0.72, "把找到的片段，\n变成能学完的一课。", size=15.0, bold=True,
    color=GOLD, font=SERIF, line_spacing=1.28)
set_notes(sl, 17)


# ================================================================ 18 backup: implementation
sl = base(18, backup=True)
title(sl, "技术实现")
lead(sl, "实现规模、模型依赖与可复现验证；右侧为真实界面。")
blocks = [
    (0.85, 1.62, "服务端", "17个API",
     "28个Python文件、6,102行；\nFastAPI单进程；17个API；\n11个基础接口 + 6个学习功能接口；\nSQLite六表与版本化目录。"),
    (4.00, 1.62, "前端", "5个页面",
     "23个源文件、16,362行；\nVue3.5 + TypeScript + Vite；\n无外部字体与CDN；构建产物同源托管。"),
    (0.85, 3.78, "模型", "3个本地模型",
     "Whisper-small、RapidOCR、\nBGE-small-zh；全部CPU推理；\n关键词为无模型基线；未重训或微调。"),
    (4.00, 3.78, "测试与复现", "81项pytest",
     "HTTP e2e 26/26；真实UI 26/26；\nmock 28/28；离线自检8/8；\n排序夹具10/10；真实外测另记。"),
]
for x, y, head, stat, body in blocks:
    rule(sl, x, y, x + 2.95, color=INK, width=0.9)
    txt(sl, x, y + 0.12, 2.90, 0.32, head, size=16.2, bold=True, color=INK)
    txt(sl, x, y + 0.52, 2.95, 0.48, stat, size=24.5, bold=True, color=ACCENT)
    txt(sl, x, y + 1.02, 2.90, 0.80, body, size=10.2, color=INK2, line_spacing=1.28)
txt(sl, 0.85, 5.84, 6.90, 0.60,
    "安全与隐私：默认只监听127.0.0.1；上传校验格式、大小与时长；\n帧接口只读已登记关键帧；页面输出转义；API Key只从本地.env读取。",
    size=10.7, color=INK2, line_spacing=1.30)
txt(sl, 0.85, 6.42, 6.90, 0.28,
    "进阶题只发送本章知识点文本，视频与音频保留在本机；配置失败、断网或超时只影响该题。",
    size=10.7, color=MUTED, line_spacing=1.30)
pic(sl, FIG / "ui_experiments_tile.png", 8.22, 1.62, 4.26, 2.395, border=RULE, border_w=0.75)
txt(sl, 8.23, 4.04, 4.25, 0.24, "实验报告：冻结主表与逐题明细", size=10.2, color=MUTED)
pic(sl, FIG / "ui_map.png", 8.22, 4.38, 4.26, 2.395, border=RULE, border_w=0.75)
set_notes(sl, 18)


# ================================================================ 19 backup: failures
sl = base(19, backup=True)
title(sl, "失败样例")
end_y = table(
    sl, 0.85, 1.30,
    [0.95, 1.05, 3.05, 2.45, 4.13],
    ["题号", "题型", "融合首条结果", "目标区间", "主要原因"],
    [
        ["bt06", "原词", "447.8秒 · 0.673 · ok · 错", "489.7–536.3秒", "ASR错页0.673，略高于正确句0.662"],
        ["bt09", "改述", "504.8秒 · 0.628 · ok · 错", "181.2–224.3秒", "ASR错误句0.691居首；正确OCR第二"],
        ["bt10", "改述", "414.6秒 · 0.579 · ok · 错", "304.0–343.5秒", "ASR错误页0.609；正确页第二"],
        ["bt13", "仅画面", "257.7秒 · 0.426 · weak · 错", "31.6–67.4秒", "OCR首条正确，但0.405低于阈值"],
    ],
    [0.70, 0.70, 0.70, 0.70],
    header_h=0.38,
    size=12.2,
    head_size=11.9,
)
txt(sl, 0.85, end_y + 0.12, 11.60, 0.30,
    "失败样例全部保留；“证据充分”表示过阈值，不代表首条正确。真实外测rx07 / rx15 / rx17也是同类错题。",
    size=11.6, color=MUTED)
for i, (img, cap) in enumerate([
    ("mode_fusion.png", "融合检索界面"),
    ("ui_experiments_tile.png", "实验报告"),
    ("real_frame_16x9.jpg", "真实公开课"),
]):
    x = 0.85 + i * 2.92
    pic(sl, FIG / img, x, 4.98, 2.56, 1.44, border=RULE, border_w=0.7)
    txt(sl, x, 6.46, 2.56, 0.24, cap, size=10.0, color=MUTED)
txt(sl, 9.55, 4.94, 2.95, 0.28, "三个改进方向", size=12.4, bold=True, color=ACCENT)
improve = [
    ("01 融合权重与排序", "固定0.8/0.2会被强路带偏"),
    ("02 ASR术语纠错", "英文术语错写导致错页高分"),
    ("03 OCR公式与上下标", "公式与上下标识别仍是短板"),
]
yy = 5.26
for head, sub in improve:
    txt(sl, 9.55, yy, 2.95, 0.26, head, size=11.8, bold=True, color=INK)
    txt(sl, 9.55, yy + 0.26, 2.95, 0.24, sub, size=10.2, color=MUTED)
    yy += 0.54
set_notes(sl, 19)


OUT_DIR.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("saved", OUT, "slides", len(prs.slides))
