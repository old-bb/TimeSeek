# -*- coding: utf-8 -*-
"""Build the 12-minute presentation deck (PPTX) from the real reports and screenshots.

Run:  python docs/build_ppt.py
Output: 交付材料/XX组_TimeSeek知识时光机_项目展示.pptx
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "交付材料"
OUT.mkdir(parents=True, exist_ok=True)
FIG = ROOT / "docs" / "figures"
SHOT = ROOT / "web" / "screenshots"

# palette
NAVY = RGBColor(0x1E, 0x1B, 0x4B)
INDIGO = RGBColor(0x4F, 0x46, 0xE5)
INDIGO_L = RGBColor(0xEE, 0xF2, 0xFF)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
AMBER_L = RGBColor(0xFF, 0xF7, 0xED)
GREEN = RGBColor(0x05, 0x96, 0x69)
GREEN_L = RGBColor(0xEC, 0xFD, 0xF5)
SLATE = RGBColor(0x33, 0x41, 0x55)
GRAY = RGBColor(0x64, 0x74, 0x8B)
LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xE2, 0xE8, 0xF0)
FONT = "微软雅黑"

summary = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))
cal = json.loads((ROOT / "reports" / "calibration.json").read_text(encoding="utf-8"))
MODES = ["keyword", "asr", "ocr", "fusion"]
MODE_CN = {"keyword": "关键词 keyword", "asr": "仅语音 asr", "ocr": "仅画面 ocr", "fusion": "语音+画面 fusion"}
TYPE_CN = {"exact": "原词", "paraphrase": "改述", "screen": "仅画面", "mixed": "两路上下文", "absent": "无答案"}


def M(m, g):
    return next(x for x in summary["metrics"] if x["mode"] == m and x["group"] == g)


prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW = 13.333
SH = 7.5


# ------------------------------------------------------------------ primitives
def _solid(shape, color, line=None, line_w=0.75, transparency=None):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if transparency is not None:
        sp = shape.fill._xPr.find(qn("a:solidFill"))
        if sp is not None:
            srgb = sp.find(qn("a:srgbClr"))
            if srgb is not None:
                alpha = srgb.makeelement(qn("a:alpha"), {"val": str(int((1 - transparency) * 100000))})
                srgb.append(alpha)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)


def rect(slide, x, y, w, h, fill, line=None, *, rounded=False, radius=0.12, line_w=0.75, transparency=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    _solid(shp, fill, line, line_w, transparency)
    shp.shadow.inherit = False
    return shp


def tb(slide, x, y, w, h, text="", *, size=14, bold=False, color=SLATE, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=FONT, italic=False, spacing=None, line_spacing=None, margins=(0.02, 0.02, 0.02, 0.02)):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margins[0])
    tf.margin_top = tf.margin_bottom = Inches(margins[1])
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    if line_spacing:
        p.line_spacing = line_spacing
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    r.font.name = font
    r._r.get_or_add_rPr().get_or_add_latin().set("typeface", font)
    return box


def add_runs(p, parts, *, size=14, color=SLATE):
    """parts: list of (text, bold, color|None)."""
    for text, bold, c in parts:
        r = p.add_run()
        r.text = text
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = c or color
        r.font.name = FONT


def bullets(slide, x, y, w, h, items, *, size=14, color=SLATE, gap=8, bullet_color=INDIGO, line_spacing=1.12, bullet="●"):
    """items: list of (bold_prefix, rest) or plain str."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = line_spacing
        if isinstance(item, tuple):
            head, rest = item
            r = p.add_run(); r.text = bullet + " "; r.font.size = Pt(size * 0.72); r.font.color.rgb = bullet_color; r.font.name = FONT
            if head:
                r = p.add_run(); r.text = head; r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = NAVY; r.font.name = FONT
            r = p.add_run(); r.text = rest; r.font.size = Pt(size); r.font.color.rgb = color; r.font.name = FONT
        else:
            r = p.add_run(); r.text = bullet + " "; r.font.size = Pt(size * 0.72); r.font.color.rgb = bullet_color; r.font.name = FONT
            r = p.add_run(); r.text = item; r.font.size = Pt(size); r.font.color.rgb = color; r.font.name = FONT
    return box


def pic(slide, path, x, y, w, h, *, border=False, radius=False, align="center", valign="middle", shadow=False):
    path = Path(path)
    if not path.exists():
        rect(slide, x, y, w, h, LIGHT, line=LINE, rounded=True)
        tb(slide, x, y + h / 2 - 0.2, w, 0.4, f"[缺图：{path.name}]", size=11, color=GRAY, align=PP_ALIGN.CENTER)
        return None
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2 if align == "center" else x
    dy = y + (h - dh) / 2 if valign == "middle" else y
    shp = slide.shapes.add_picture(str(path), Inches(dx), Inches(dy), Inches(dw), Inches(dh))
    if border:
        shp.line.color.rgb = LINE
        shp.line.width = Pt(0.75)
    if shadow:
        # simple soft shadow via XML effectLst (outerShdw)
        try:
            spPr = shp._element.spPr
            el = spPr.makeelement(qn("a:effectLst"), {})
            sh = el.makeelement(qn("a:outerShdw"), {"blurRad": "76200", "dist": "38100", "dir": "5400000", "algn": "ctr", "rotWithShape": "0"})
            clr = sh.makeelement(qn("a:srgbClr"), {"val": "1E1B4B"})
            alpha = clr.makeelement(qn("a:alpha"), {"val": "22000"})
            clr.append(alpha)
            sh.append(clr)
            el.append(sh)
            spPr.append(el)
        except Exception:
            pass
    return shp


def set_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def base(kicker, title, *, num=None, dark=False, title_size=27):
    slide = prs.slides.add_slide(BLANK)
    rect(slide, 0, 0, SW, SH, NAVY if dark else LIGHT)
    if not dark:
        # top accent
        rect(slide, 0, 0, 0.14, SH, INDIGO)
    if kicker:
        tb(slide, 0.62, 0.34, 10.0, 0.32, kicker, size=11.5, bold=True, color=AMBER if dark else INDIGO)
    if title:
        tb(slide, 0.62, 0.66, 12.0, 0.72, title, size=title_size, bold=True, color=WHITE if dark else NAVY)
    if not dark:
        rect(slide, 0.64, 1.40, 0.62, 0.055, AMBER)
        # footer
        tb(slide, 0.62, 7.12, 9.0, 0.26, "TimeSeek 知识时光机 · 深度学习实践期末项目", size=8.5, color=GRAY)
        if num is not None:
            tb(slide, 12.15, 7.10, 0.6, 0.28, f"{num:02d}", size=10, bold=True, color=INDIGO, align=PP_ALIGN.RIGHT)
    return slide


def card(slide, x, y, w, h, *, fill=WHITE, line=LINE, radius=0.08, line_w=0.75, accent=None):
    shp = rect(slide, x, y, w, h, fill, line=line, rounded=True, radius=radius, line_w=line_w)
    if accent:
        rect(slide, x + 0.16, y + 0.16, 0.06, 0.32, accent)
    return shp


def pill(slide, x, y, w, h, text, *, fill=INDIGO_L, color=INDIGO, size=10.5, bold=True):
    shp = rect(slide, x, y, w, h, fill, rounded=True, radius=0.5)
    tf = shp.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = FONT
    return shp


def table(slide, x, y, w, h, data, *, col_widths=None, font=10.5, header_font=10.5, header_fill=INDIGO, row_fills=(WHITE, RGBColor(0xF1, 0xF5, 0xF9)), first_col_bold=True, align_center=True, row_h=None, header_color=WHITE):
    rows, cols = len(data), len(data[0])
    shp = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shp.table
    # kill default banding style
    tblPr = tbl._tbl.tblPr
    for attr in ("bandRow", "firstRow", "firstCol", "lastRow", "lastCol", "bandCol"):
        tblPr.set(attr, "0")
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Emu(int(Inches(w) * cw / total))
    for ri, row in enumerate(data):
        if row_h:
            tbl.rows[ri].height = Inches(row_h if ri else row_h + 0.04)
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_fill if ri == 0 else row_fills[(ri - 1) % 2]
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if (align_center and ci > 0) else PP_ALIGN.LEFT
            r = p.add_run(); r.text = str(val)
            r.font.size = Pt(header_font if ri == 0 else font)
            r.font.bold = (ri == 0) or (first_col_bold and ci == 0)
            r.font.color.rgb = header_color if ri == 0 else SLATE
            r.font.name = FONT
    return shp


# =========================================================================== slides
def slide_cover():
    slide = prs.slides.add_slide(BLANK)
    rect(slide, 0, 0, SW, SH, NAVY)
    # decorative geometry
    c1 = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(9.5), Inches(-1.6), Inches(6.2), Inches(6.2))
    _solid(c1, RGBColor(0x31, 0x2E, 0x81), transparency=0.35)
    c2 = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(11.4), Inches(4.1), Inches(3.8), Inches(3.8))
    _solid(c2, RGBColor(0x43, 0x38, 0xCA), transparency=0.45)
    rect(slide, 0.9, 1.35, 0.09, 3.75, AMBER)
    tb(slide, 1.25, 1.32, 8.8, 0.4, "深度学习实践 · 期末项目展示", size=15, bold=True, color=RGBColor(0xC7, 0xD2, 0xFE))
    tb(slide, 1.22, 1.93, 9.6, 1.15, "TimeSeek 知识时光机", size=50, bold=True, color=WHITE)
    tb(slide, 1.25, 3.12, 10.2, 0.95, "基于多模态语义融合的长视频知识定位与智能追溯系统", size=23, bold=True, color=RGBColor(0xE0, 0xE7, 0xFF))
    tb(slide, 1.25, 4.28, 9.5, 0.5, "记得内容，找得到时间，回得到原片。", size=18, color=RGBColor(0xFD, 0xBA, 0x74))
    rect(slide, 1.25, 5.42, 10.6, 0.015, RGBColor(0x4F, 0x46, 0xE5))
    tb(slide, 1.25, 5.62, 10.4, 1.0, "组号：【待填】　·　成员：【待填】　·　2026 年 12 月\n汇报：成员一（技术方案与实验）　成员二（系统演示）", size=14, color=RGBColor(0xC7, 0xD2, 0xFE), line_spacing=1.35)
    set_notes(slide, "【开场 30 秒 · 成员一】评委老师好。我们的题目是 TimeSeek 知识时光机——基于多模态语义融合的长视频知识定位与智能追溯系统。\n一句话：学习者只记得“训练集表现越来越好，换一批数据却变差”，却想不起第几分钟讲过；我们让系统把这句话定位到原视频的那一页，给出原话、画面截图与时间，一键回看。\n今天 12 分钟：前 5 分钟讲问题、方案和实验，后 5 分钟现场演示，最后 2 分钟总结与问答。")


def slide_pain():
    s = base("01 · 真实困境", "记得内容，却找不到「第几分钟」", num=2)
    # quote card
    card(s, 0.65, 1.75, 6.1, 2.05, fill=WHITE, accent=AMBER)
    tb(s, 0.98, 1.92, 5.6, 0.3, "复习时的真实一幕", size=11, bold=True, color=AMBER)
    tb(s, 0.98, 2.28, 5.55, 0.95, "“训练集表现越来越好，\n换一批数据反而变差……”", size=24, bold=True, color=NAVY, line_spacing=1.18)
    tb(s, 0.98, 3.28, 5.5, 0.4, "这句话在第几分钟？哪一页？老师还提过什么？", size=12.5, color=GRAY)
    bullets(s, 0.72, 4.10, 6.0, 2.6, [
        ("拖进度条：", "10–20 分钟视频逐段翻找，复习成本高，容易漏。"),
        ("只搜字幕：", "转写会漏听/听错；只在课件上写过、老师没念出的术语（Early Stopping、BGE…）根本搜不到。"),
        ("直接问大模型：", "答案可能没有依据、无法精确定位；我们需要“回到原片核对”，不是再生成一段话。"),
    ], size=14, gap=11)
    # right: two evidence cards
    card(s, 7.05, 1.75, 5.65, 2.35, fill=INDIGO_L)
    tb(s, 7.38, 1.92, 5.0, 0.35, "语音里说过", size=13, bold=True, color=INDIGO)
    tb(s, 7.38, 2.32, 5.05, 1.5, "“训练误差还在下降，可换一批样本后，\n误差却升高了。模型可能记住了训练样本。”", size=16, bold=True, color=NAVY, line_spacing=1.28)
    tb(s, 7.38, 3.58, 5.0, 0.3, "ASR 原话 · 00:20–00:45", size=10.5, color=GRAY)
    card(s, 7.05, 4.28, 5.65, 2.25, fill=AMBER_L)
    tb(s, 7.38, 4.44, 5.0, 0.35, "课件上写着（口播没念）", size=13, bold=True, color=RGBColor(0xB4, 0x53, 0x09))
    tb(s, 7.38, 4.84, 5.05, 1.3, "早停 Early Stopping　耐心值 5\npatience = 5", size=20, bold=True, color=NAVY, line_spacing=1.2)
    tb(s, 7.38, 6.02, 5.0, 0.3, "OCR 画面文字 · 第 3 页", size=10.5, color=GRAY)
    set_notes(s, "【成员一 · 约 50 秒】先讲真实困境：这句话大家可能都记得，但想回看时，只能拖进度条。\n传统两种办法都不行：只搜字幕，会漏掉老师口音/漏字，更搜不到只在课件上出现的词（右边这两张卡就是同一页的两路证据）；直接问大模型，答案可能编造，还不能精确跳回原片。\n所以我们做的是“定位 + 证据 + 回看”，不是“再生成一段答案”。")


def slide_answer():
    s = base("02 · 我们的答案", "TimeSeek：把长视频变成可回看的证据", num=3)
    steps = [
        ("01", "上传 / 导入", "本地教学视频\nH.264 MP4 · 断网可跑", "视频库 → 阶段进度\nprobe→asr→ocr→index"),
        ("02", "用自己的话提问", "“为什么训练变好了，\n新数据却更差？”", "四模式：keyword / asr /\nocr / fusion 对照"),
        ("03", "拿到证据，回看原片", "原话 + 画面文字 +\n关键帧 + 时间锚点", "点击证据卡 → 跳到\n预播点前 1 秒并播放"),
    ]
    for i, (num, title, a, b) in enumerate(steps):
        x = 0.65 + i * 4.12
        card(s, x, 1.78, 3.82, 2.55, fill=WHITE, accent=INDIGO)
        tb(s, x + 0.32, 1.92, 1.2, 0.5, num, size=22, bold=True, color=RGBColor(0xC7, 0xD2, 0xFE))
        tb(s, x + 0.32, 2.42, 3.2, 0.5, title, size=19, bold=True, color=NAVY)
        tb(s, x + 0.32, 3.02, 3.3, 0.9, a, size=12.5, color=SLATE, line_spacing=1.25)
        tb(s, x + 0.32, 3.82, 3.3, 0.42, b, size=10.5, color=GRAY)
        if i < 2:
            tb(s, x + 3.80, 2.72, 0.44, 0.5, "→", size=22, bold=True, color=AMBER, align=PP_ALIGN.CENTER)
    # stats row
    stats = [("4 种", "检索模式对照"), ("54 道", "人工构造标注题"), ("100%", "fusion Hit@3（24 正例）"), ("0 / 6", "无答案误报（test）"), ("37 ms", "fusion 检索中位延迟")]
    for i, (big, small) in enumerate(stats):
        x = 0.65 + i * 2.46
        card(s, x, 4.62, 2.26, 1.18, fill=INDIGO_L if i != 3 else GREEN_L)
        tb(s, x + 0.12, 4.72, 2.0, 0.55, big, size=24, bold=True, color=INDIGO if i != 3 else GREEN, align=PP_ALIGN.CENTER)
        tb(s, x + 0.12, 5.28, 2.0, 0.32, small, size=10, color=GRAY, align=PP_ALIGN.CENTER)
    tb(s, 0.68, 6.08, 12.0, 0.55, "技术路线：faster-whisper-small 中文转写  +  PyAV 采样 / RapidOCR 课件读字  +  BGE-small-zh 中文句向量  +  四模式融合排序  +  Vue 3 证据工作台", size=13.5, bold=True, color=NAVY)
    tb(s, 0.68, 6.55, 12.0, 0.35, "全程本地、单进程、离线运行；不调用外部大模型/API；未实现生成式问答（也不保留空按钮）。", size=10.5, color=GRAY)
    set_notes(s, "【成员一 · 约 45 秒】我们的答案分三步：上传（本地、断网可跑）→ 用自己的话提问（四种模式对照）→ 拿到带原话、画面、关键帧、时间的证据卡，点击回原片。\n下面几个数字先给个印象：4 种模式、54 道标注题；在 30 题盲测里 fusion Hit@3 100%、无答案误报 0/6、检索中位 37ms。\n技术路线一句话：Whisper 转写 + RapidOCR 读屏 + BGE 句向量 + 四模式排序 + Vue 工作台，全部本地。")


def slide_arch():
    s = base("03 · 系统架构", "本地单进程，两路证据，一条时间轴", num=4)
    pic(s, FIG / "fig_architecture.png", 0.55, 1.55, 12.25, 5.25)
    set_notes(s, "【成员一 · 约 50 秒】架构一页纸：浏览器是 Vue 三页面；FastAPI 负责上传去重、任务队列、处理管线、SQLite+版本目录、本地模型和 SearchService。\n三个关键设计：\n1）在线网页和离线评测共用同一个 SearchService，避免评测被单独优化；\n2）每个 rev 目录分阶段落盘，重试复用已验证阶段，只有校验通过才在事务里切 active_rev；\n3）模型只从本地 models/ 加载，全部接口、表、评测统一整数毫秒、左闭右开。")


def slide_paths():
    s = base("04 · 证据怎么来", "两路证据，如何落到同一条时间轴", num=5)
    # two path columns
    card(s, 0.65, 1.72, 5.95, 2.62, fill=WHITE, accent=INDIGO)
    tb(s, 0.98, 1.84, 4.0, 0.4, "语音路径 ASR", size=17, bold=True, color=INDIGO)
    bullets(s, 0.98, 2.28, 5.4, 1.95, [
        "PyAV 解码 16k 单声道 → faster-whisper-small（zh, beam=3, VAD, 词时间戳）",
        "音轨起点偏移只补一次；夹到 [0, D)；超过 10s 的语句按词时间切短",
        "主片 757s → 203 个 ASR 语句单元；demo 90s → 5 段",
    ], size=11.6, gap=6)
    card(s, 0.65, 4.48, 5.95, 2.36, fill=WHITE, accent=AMBER)
    tb(s, 0.98, 4.58, 4.6, 0.4, "画面路径 OCR", size=17, bold=True, color=RGBColor(0xB4, 0x53, 0x09))
    bullets(s, 0.98, 5.02, 5.4, 1.7, [
        "每 2s 取首个达到时刻的真实 PTS 帧；320×180 灰度差 ≥0.04 或 10s 强制 → 保留",
        "RapidOCR 读字（≥0.55），按行排序；连续同文本合并为一页；空页截断旧页",
        "主片 14 页 / 14 次 OCR（静态帧复用）；纯页码行不过滤会拆页，已修复",
    ], size=11.6, gap=6)
    # right: window illustration
    card(s, 6.88, 1.72, 5.82, 5.12, fill=NAVY)
    tb(s, 7.2, 1.86, 5.2, 0.35, "时间窗与证据单元", size=16, bold=True, color=WHITE)
    tb(s, 7.2, 2.25, 5.2, 0.3, "宽 12s · 步长 6s · 从 0 开始，末端到达 D 即停", size=10.8, color=RGBColor(0xC7, 0xD2, 0xFE))
    # timeline bars for 90s demo: 14 windows rows
    for i, (a, b) in enumerate([(0, 12), (6, 18), (12, 24), (42, 54), (48, 60)]):
        y = 2.82 + i * 0.5
        t0 = 7.3 + a * 0.045
        w = (b - a) * 0.045
        fill = AMBER if i == 3 else RGBColor(0x63, 0x66, 0xF1)
        rect(s, t0, y, w, 0.26, fill, rounded=True, radius=0.4)
        tb(s, 12.0, y - 0.02, 0.65, 0.3, f"w{i*3+1:02d}" if i < 3 else ("w08" if i == 3 else "w09"), size=9, color=RGBColor(0xC7, 0xD2, 0xFE))
    tb(s, 7.2, 5.42, 5.2, 0.3, "0s　　　　20s　　　　45s　　　　65s　　　　90s", size=9.5, color=RGBColor(0xC7, 0xD2, 0xFE))
    # markers
    for t, label in ((20, "训练曲线"), (46, "早停页 OCR 首现"), (66, "操作回顾")):
        x = 7.3 + t * 0.045
        rect(s, x, 2.72, 0.012, 2.52, RGBColor(0x94, 0xA3, 0xB8))
        tb(s, x - 0.35, 5.25 if t == 46 else 5.05, 1.6, 0.28, label, size=8.6, color=RGBColor(0xFD, 0xBA, 0x74) if t == 46 else RGBColor(0xC7, 0xD2, 0xFE))
    bullets(s, 7.2, 5.84, 5.2, 0.95, [
        "ASR 按语句中点入窗；OCR 按显示区间正长度相交入窗",
        "锚点：ASR=语句起点；OCR=max(页起, 窗起)；seek=锚点−1s",
    ], size=10.2, color=RGBColor(0xE0, 0xE7, 0xFF), gap=2, bullet_color=AMBER)
    set_notes(s, "【成员一 · 约 65 秒】这页回答“两路怎么对齐”。\n语音：Whisper-small 中文转写，带词时间戳，长句按词时间切短；demo 5 段，主片 203 个单元。\n画面：不是按帧率推算，而是每 2 秒取首个达到时刻的真实 PTS 帧；画面变化大于 0.04 或 10 秒强制保留；RapidOCR 读字后按行排序、同页合并。这里有两个踩坑：页码“1/4”会被读成“1/ 4”，导致同页拆两页——我们在保留原始行的前提下把纯页码行从检索文本里剔除；另外静态帧几乎相同就不再重复 OCR，14 页只调用 14 次。\n时间窗宽 12 步长 6：90 秒正好 14 个窗（T01）。右边演示：真实早停页在 45 秒开始，但因为每 2 秒采样，OCR 第一次看到是 46 秒；我们保留实测 46 秒，不人为挪到答案。锚点和预播点分开：锚点用于命中判定，seek 回到锚点前 1 秒。")


def slide_modes():
    s = base("05 · 检索与排序", "四种模式：把「谁有用」做成对照实验", num=6)
    data = [
        ["模式", "每个窗口的分数", "主证据来源", "回答的问题"],
        ["keyword", "各单元与查询的字符二元组 Jaccard 最大值（单字按单字；零分不返回）", "最佳单元", "只按字面匹配能走多远？"],
        ["asr", "窗内 ASR 单元最高 BGE 余弦 A", "对应语句", "只听老师讲够不够？"],
        ["ocr", "窗内 OCR 页最高 BGE 余弦 O", "对应页面", "只看课件够不够？"],
        ["fusion", "两路都有：0.8×max(A,O)+0.2×min(A,O)；只有一路：取原路分", "较强通道；另一路作同窗上下文", "融合是否更好？"],
    ]
    table(s, 0.65, 1.68, 12.05, 2.85, data, col_widths=[1.1, 4.6, 2.6, 2.8], font=11.2, header_font=11.5, row_h=0.52)
    card(s, 0.65, 4.75, 5.9, 1.95, fill=INDIGO_L)
    tb(s, 0.96, 4.88, 5.2, 0.35, "排序 · 去重 · 阈值", size=13.5, bold=True, color=INDIGO)
    bullets(s, 0.96, 5.25, 5.4, 1.35, [
        "排序：最终分降序 → 锚点升序 → 窗口起点 → 单元 ID；top_k 默认 3",
        "去重：同一主单元或锚点相距 < 8000ms 跳过；四模式同一套规则",
        "阈值：dev 校准 → ok / weak / empty；未校准一律 weak",
    ], size=10.6, gap=3)
    card(s, 6.75, 4.75, 5.95, 1.95, fill=WHITE, accent=AMBER)
    tb(s, 7.06, 4.88, 5.4, 0.35, "工程上如何保证口径一致", size=13.5, bold=True, color=NAVY)
    bullets(s, 7.06, 5.25, 5.45, 1.35, [
        "唯一排序实现 select_hits；交接包参考夹具 10/10 通过",
        "网页接口与 scripts/evaluate 调用同一个 SearchService.search",
        "证据卡 = 窗口 + 主单元 + 同窗另一路 + 关键帧 + 锚点 + 预播点 + 分数",
    ], size=10.6, gap=3)
    tb(s, 0.68, 6.84, 12.0, 0.3, "注：输入先经哈希去重；索引 config_hash 与 calibration 不匹配时自动视为未校准（weak），不会误用旧阈值。", size=9.8, color=GRAY)
    set_notes(s, "【成员一 · 约 55 秒】四模式不是随便加的：keyword 是确定性字面基线；asr 只看口播；ocr 只看画面；fusion 用 0.8 强通道 + 0.2 弱通道，单路时保留原分。\n排序规则与交接包参考夹具逐条对齐：10 个确定性 case 跑 check_ranking，10/10 通过。去重 8 秒，top_k 默认 3。\n阈值不会拍脑袋：dev 上校准，未校准/低于阈值显示 weak，界面明确“请核对原文”，不假装确定答案。")


def slide_watch():
    s = base("06 · 系统实拍", "证据卡：在哪、为何命中、如何核实", num=7)
    pic(s, SHOT / "real-watch.png", 0.55, 1.58, 9.35, 5.35, border=True, shadow=True)
    bullets(s, 10.1, 1.72, 2.75, 5.0, [
        ("证据充分：", "校准后 Early Stopping 为 ok；锚点 48.0s，预播 47.0s。"),
        ("三要素：", "来源标签（画面）、原话/画面原文、关键帧缩略图。"),
        ("点击联动：", "seeked 后校验位置并播放；字幕/关键帧随播放高亮。"),
        ("其他状态：", "弱证据橙色提示；无结果 empty；单通道模式禁用并说明。"),
        ("过期响应：", "AbortController + 序号丢弃，不覆盖新结果。"),
    ], size=11, gap=9)
    set_notes(s, "【成员一 → 成员二 交接 · 约 35 秒】这是真实后端的截图，不是设计稿。\n搜索 Early Stopping：证据充分，第一条是第 3 页画面，锚点 48 秒，预播 47 秒，右侧是原帧与画面文字；点击会真的跳到 47 秒并播放。\n弱证据、空结果、单通道都各有明确状态；快速连续搜不会让旧响应覆盖新结果。\n下面请成员二现场演示。")


def slide_demo():
    s = base("07 · 现场演示", "一条新视频的完整旅程", num=8)
    steps = [
        ("①", "导入新视频", "视频库 → 导入 samples/local/new_demo.mp4\n39.96s · 知识蒸馏 / 剪枝 / 量化", "阶段：probe → asr → ocr → index\n实测约 73 秒；缓存命中提示"),
        ("②", "提问 + 证据卡", "搜「剪枝与量化」→ ok；\n点证据卡 → 播放器跳到预播点", "可切换 asr / ocr / fusion\n看分数与来源差异"),
        ("③", "仅画面词对比", "demo 搜「Early Stopping」：\nasr 弱 ↔ ocr/fusion 命中画面", "这就是“老师没念、课件写了”\n的价值"),
        ("④", "无答案 + 实验页", "搜「校园停车费是多少」→ weak/无\n不编造；/experiments 看四模式表", "阈值、分题型、逐题明细\n可复算"),
    ]
    for i, (num, title, a, b) in enumerate(steps):
        col = i % 2
        row = i // 2
        x = 0.65 + col * 6.2
        y = 1.72 + row * 2.45
        card(s, x, y, 5.95, 2.2, fill=WHITE, accent=INDIGO if i < 2 else AMBER)
        tb(s, x + 0.3, y + 0.14, 0.5, 0.45, num, size=22, bold=True, color=RGBColor(0xC7, 0xD2, 0xFE))
        tb(s, x + 0.86, y + 0.2, 4.8, 0.42, title, size=17, bold=True, color=NAVY)
        tb(s, x + 0.86, y + 0.72, 4.85, 0.8, a, size=12, color=SLATE, line_spacing=1.25)
        tb(s, x + 0.86, y + 1.5, 4.85, 0.55, b, size=10.2, color=GRAY, line_spacing=1.2)
    set_notes(s, "【成员二 · 约 4 分钟 · 演示脚本】\n1) 打开视频库：展示 4 条就绪视频（demo、lecture_main、blind_test、new_demo）。点“导入视频”，选 new_demo.mp4，展示上传进度与阶段变化、约 73 秒完成（若现场时间紧，可讲“已提前解析好”，直接打开）；重复上传同一文件会提示缓存命中。\n2) 打开 new_demo 工作台：先搜“剪枝与量化”→ 证据充分，展示首条证据卡（画面），点击 → 视频跳到 27 秒附近并播放；展开详情看分数三位小数、关键帧。可切换 asr/ocr/fusion 对比。\n3) 打开 demo：搜“Early Stopping”。先选“仅语音 asr”：结果弱、首条不是正确页；再切“仅画面 ocr”/“语音+画面 fusion”：出现第 3 页画面与证据卡，锚点 48s/预播 47s，点击跳转。指出这是口播没念、只在课件的词。\n4) 搜“校园停车费是多少”：fusion 也是 weak（橙色提示“请核对原文”），不会编造答案。\n5) 打开实验报告：run test_frozen_v1；主表四模式；分题型矩阵；逐题明细点开一项。\n【备用】若时间紧/卡顿：直接讲已建好的视频和截图，不依赖现场重新解析。")


def slide_design():
    s = base("08 · 实验设计", "实验怎么保证不「自说自话」", num=9)
    # left dataset
    card(s, 0.65, 1.72, 6.0, 2.42, fill=WHITE, accent=INDIGO)
    tb(s, 0.98, 1.84, 5.2, 0.4, "数据：按视频隔离 dev / test", size=15.5, bold=True, color=NAVY)
    table(s, 0.98, 2.3, 5.35, 1.45, [
        ["split", "视频", "正例", "无答案", "合计"],
        ["dev", "demo 8 + lecture_main 16", "18", "6", "24"],
        ["test", "blind_test（不同主题）", "24", "6", "30"],
    ], col_widths=[0.8, 2.6, 0.75, 0.85, 0.75], font=10.2, header_font=10.2, row_h=0.44)
    tb(s, 0.98, 3.76, 5.4, 0.3, "test 每题型 6 题：原词 / 改述 / 仅画面 / 两路上下文 / 无答案", size=9.6, color=GRAY)
    # right protocol
    card(s, 6.88, 1.72, 5.82, 2.42, fill=INDIGO_L)
    tb(s, 7.2, 1.84, 5.2, 0.4, "协议：先冻结，再看 test", size=15.5, bold=True, color=INDIGO)
    steps = ["dev 24 题 → 每模式选阈值", "写 reports/calibration.json + config_hash", "test 30 题只跑一次（--frozen）", "全部失败题保留，不改 query"]
    for i, t in enumerate(steps):
        yy = 2.34 + i * 0.42
        rect(s, 7.22, yy, 0.27, 0.27, INDIGO, rounded=True, radius=0.5)
        tb(s, 7.22, yy - 0.005, 0.27, 0.27, str(i + 1), size=9.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        tb(s, 7.62, yy - 0.035, 4.9, 0.34, t, size=11.5, color=SLATE)
    # bottom metrics + annotation QA
    card(s, 0.65, 4.32, 6.0, 2.38, fill=WHITE, accent=AMBER)
    tb(s, 0.98, 4.44, 5.2, 0.4, "指标（全部写进实验页）", size=15.5, bold=True, color=NAVY)
    bullets(s, 0.98, 4.88, 5.4, 1.7, [
        "Hit@1 / Hit@3：首条 / top3 锚点落入标注区间 [a,b) 即命中；空结果算未命中；含 weak 候选",
        "无答案误报率 = absent 中 status=ok；正例拒答率 = 正例 weak/empty；首条定位误差中位数；missing",
        "延迟：先热身，再逐题 3 次取中位；中位/P95；空分母显示“—”",
    ], size=10.5, gap=4)
    card(s, 6.88, 4.32, 5.82, 2.38, fill=WHITE, accent=GREEN)
    tb(s, 7.2, 4.44, 5.2, 0.4, "标注核查：让“仅画面”真是仅画面", size=15.5, bold=True, color=NAVY)
    bullets(s, 7.2, 4.88, 5.25, 1.4, [
        "11 道 screen 题的关键词/答案数字：逐词核对 → 均不在 ASR 转写、均在目标页 OCR",
        "mixed 题必须目标区间两路证据都有；absent 区间为空",
        "exact 以讲稿原句为准；5 题因 ASR 同音错字未逐字匹配 → 保留并分析，不改题",
    ], size=10.4, gap=4)
    tb(s, 0.68, 6.84, 12.0, 0.3, "真值来源：样片生成时间轴 + 正式 ASR/OCR 逐题核对；局限：未由第二位同学独立盲标（答辩时主动说明）。", size=9.6, color=GRAY)
    set_notes(s, "【成员一 · 约 55 秒】实验设计三个关键点：\n1）按视频隔离：dev 用 demo+主片，test 用完全不同主题的 blind_test；30 题里每题型 6 题。\n2）先冻结再看 test：dev 选阈值写进 calibration.json，与 config_hash 绑定；test 只跑一次（run_id=test_frozen_v1），失败题全部保留，不回头改题。\n3）标注核查：11 道仅画面题逐词确认关键词不在 ASR、在目标页 OCR；这是“仅画面”成立的前提。exact 题有 5 道因为 ASR 错字没逐字出现，我们如实保留并分析。\n局限也要说：没有第二位同学独立盲标，题量也不大。")


def slide_main_results():
    s = base("09 · 主结果", "冻结测试：fusion 综合最好，但不是每题都最好", num=10)
    pic(s, FIG / "fig_hit_bars.png", 0.55, 1.70, 6.85, 4.1)
    rows = [["模式", "Hit@1", "Hit@3", "误报", "拒答", "P95"]]
    for m in MODES:
        r = M(m, "all")
        rows.append([MODE_CN[m].split(" ")[1], f"{r['hit_at_1']*100:.1f}%", f"{r['hit_at_3']*100:.1f}%", f"{r['false_accept']*100:.0f}%", f"{r['positive_reject']*100:.1f}%", f"{r['p95_ms']:.0f}ms"])
    table(s, 7.55, 1.85, 5.1, 2.6, rows, col_widths=[1.2, 0.95, 0.95, 0.7, 0.8, 0.8], font=12, header_font=11.2, row_h=0.44)
    bullets(s, 7.55, 4.62, 5.15, 2.0, [
        ("fusion：", "Hit@1 83.3%、Hit@3 24/24；正例拒答仅 1/24；无答案 0/6 误报"),
        ("keyword：", "75.0% / 95.8% —— 字面基线不能小看"),
        ("asr / ocr：", "70.8% / 87.5% 与 79.2% / 95.8%"),
        ("诚实提醒：", "n=24，1 题≈4.2pp；fusion 95% CI 64.1–93.3%；3 道“ok 但首条错”仍需人工核对"),
    ], size=11, gap=8)
    set_notes(s, "【成员一 · 约 65 秒】这是冻结测试的主结果。\n先看主表：fusion 的 Hit@1 83.3%、Hit@3 100%；OCR 79.2%/95.8%；keyword 75.0%/95.8%；ASR 70.8%/87.5%。\n无答案误报率四模式都是 0/6；正例拒答率：fusion 只有 1/24，OCR 2/24，keyword 4/24，ASR 10/24——说明 ASR 阈值偏保守、融合在“该不该给强证据”上最稳。\n但要诚实：样本只有 24 正例+6 无答案，1 题就是 4.2 个点；fusion 的 Wilson 95% 区间 64.1–93.3%，模式间差异不显著；有 3 条 fusion 显示“证据充分”但首条定位错误（bt06/bt09/bt10），所以界面写“证据充分/相似度”，不写“正确概率”。\n延迟：fusion 中位 37ms、P95 40.6ms；keyword 约 6ms。")


def slide_types():
    s = base("10 · 分题型", "画面信息有没有用？看「仅画面题」", num=11)
    pic(s, FIG / "fig_type_heatmap.png", 0.55, 1.66, 7.1, 4.3)
    # callouts right
    card(s, 7.95, 1.72, 4.75, 1.36, fill=AMBER_L, accent=AMBER)
    tb(s, 8.25, 1.82, 4.2, 0.35, "仅画面题（6 题）", size=12, bold=True, color=RGBColor(0xB4, 0x53, 0x09))
    tb(s, 8.25, 2.18, 4.25, 0.75, "asr 16.7%　→　ocr 100%\nfusion 83.3%", size=17, bold=True, color=NAVY, line_spacing=1.15)
    card(s, 7.95, 3.2, 4.75, 1.28, fill=INDIGO_L, accent=INDIGO)
    tb(s, 8.25, 3.3, 4.2, 0.35, "两路上下文题（6 题）", size=12, bold=True, color=INDIGO)
    tb(s, 8.25, 3.64, 4.25, 0.7, "fusion 100%（6/6）\nocr 83.3% · asr 100%", size=14.5, bold=True, color=NAVY, line_spacing=1.1)
    card(s, 7.95, 4.62, 4.75, 1.36, fill=WHITE, accent=GREEN)
    tb(s, 8.25, 4.72, 4.2, 0.35, "改述题（6 题）——融合没有赢", size=12, bold=True, color=NAVY)
    tb(s, 8.25, 5.06, 4.25, 0.75, "ocr 83.3% > fusion 66.7%\nkeyword/asr 66.7%", size=14.5, bold=True, color=NAVY, line_spacing=1.1)
    tb(s, 0.68, 6.06, 7.1, 0.7, "原词题：keyword 与 asr 均 100%，fusion 83.3%，ocr 50% —— 字面匹配对“原词”很强。\n无答案：四模式 0/6 达阈；fusion 最高分 0.423 < 阈值 0.483。", size=10.6, color=SLATE, line_spacing=1.3)
    set_notes(s, "【成员一 · 约 60 秒】分题型看，结论比总表更有意思：\n① 仅画面题：asr 只有 16.7%，ocr 100%，fusion 83.3%——画面通道对“老师没念、课件写了”的词是决定性的；这是“画面信息有用”的直接证据。\n② 两路上下文题 fusion 100%：需要口播定位+画面读数时融合最稳。\n③ 改述题：ocr 83.3% 反而比 fusion 66.7% 好——融合不是万能；因为融合里 ASR 权重 0.8，ASR 的弱证据或同义误匹配会把 OCR 正确页压下去。\n④ 原词题 keyword/asr 100%，ocr 只有 50%：字面匹配确实强，OCR 缺少口播细节。\n所以“融合一定更好吗？”我们的答案是：总体最好，但不是每题；要看题型。")


def slide_failures():
    s = base("11 · 失败与发现", "我们保留的失败样例：融合为什么会被带偏", num=12)
    rows = [
        ["题号", "题型", "目标页", "fusion 首条", "发生了什么"],
        ["bt06", "原词", "第 14 页 489.7s", "447.8s（第 13 页）", "第 13 页也讲“预训练+微调”，且 OCR 分偏低拖累正确窗口；ASR 模式首条其实正确"],
        ["bt09", "改述", "第 6 页 181.2s", "504.8s（第 14 页）", "总结页“再后来是循环网络”语义更近；OCR 模式首条正确"],
        ["bt10", "改述", "第 9 页 304.0s", "414.6s（第 12 页）", "口播里“Transformer 在每个模块外面…”被 0.8 权重放大；OCR 首条正确"],
        ["bt13", "仅画面", "第 2 页 31.6s", "257.7s（无关页）", "OCR 仅 0.405，被 ASR 噪声 0.426 压过；阈值 0.483 判 weak（唯一被拒正例）"],
    ]
    table(s, 0.65, 1.68, 12.05, 2.55, rows, col_widths=[0.65, 0.85, 1.55, 1.75, 7.0], font=10.2, header_font=10.6, row_h=0.47, first_col_bold=True)
    bullets(s, 0.68, 4.42, 6.0, 2.4, [
        ("融合公式的窗口效应：", "demo“Early Stopping”OCR 首条 46.0s；fusion 首条 48.0s。因无 ASR 的窗 w09 保留 OCR 原分 0.521，而含弱 ASR 的 w07 被 0.8×0.521+0.2×0.323=0.480 拉低。同页，但锚点后移。"),
        ("ASR 错字是真的：", "主片男声把“过拟合”写成“过你何”、“正则化”写成“政策化”、“梯度”写成“T度”；5 道 exact 题未逐字匹配，4 道仍语义命中。"),
        ("OCR 公式也会错：", "λ 读成“入”、|w| 读成“|wl”、√d_k 读成“√d k”；能靠上下文命中，但公式题需人工核对。"),
    ], size=10.2, gap=6)
    card(s, 6.95, 4.42, 5.75, 2.08, fill=AMBER_L)
    tb(s, 7.25, 4.54, 5.2, 0.35, "阈值迁移：新视频不总是“刚好”", size=12.5, bold=True, color=RGBColor(0xB4, 0x53, 0x09))
    bullets(s, 7.25, 4.92, 5.25, 1.5, [
        "dev 选 fusion 阈值 0.483；test 上 0.433–0.533 都稳定（20/24 正确接受、0/6 误报）",
        "新上传 new_demo：“知识蒸馏”首条本就在正确页（12.0s, 0.469），却因 0.469<0.483 显示 weak",
        "全局阈值偏保守；改进：按视频/按题型校准或输出置信度",
    ], size=9.9, gap=3)
    set_notes(s, "【成员一 · 约 60 秒】我们特意保留并分析了失败题：\nbt06/bt09/bt10：fusion 首条错了，但 OCR 模式首条都是对的——原因是 fusion 里 ASR 权重 0.8，而且把弱通道的分数也加进去；当口播里有重复/概括性句子（总结页、标题句）时，ASR 容易把错误页顶上来。bt13 仅画面题：OCR 只有 0.405，被 ASR 的 0.426 压过，还被阈值判 weak。\n另外两个发现：① 融合窗口效应：同页的 OCR 锚点 46s，fusion 选到 48s，因为只有 OCR 的窗口保留原分、含弱 ASR 的窗口被拉低；② ASR 错字多、OCR 公式会读错（λ→入）。\n阈值迁移也有坑：新视频里“知识蒸馏”top1 本来就对，但 0.469 略低于全局阈值 0.483 → weak。界面写“弱证据请核对原文”，不是错，但说明全局阈值偏保守。")


def slide_engineering():
    s = base("12 · 工程可信度", "可复现、可重启、可离线", num=13)
    stats = [("58", "项 pytest 全部通过"), ("10 / 10", "交接包排序参考夹具"), ("26 / 26", "真实 HTTP 端到端验收"), ("8 / 8", "doctor 离线自检"), ("73s", "40s 新片真实解析"), ("0", "外部 API 调用")]
    for i, (big, small) in enumerate(stats):
        x = 0.65 + i * 2.05
        card(s, x, 1.72, 1.86, 1.22, fill=INDIGO_L if i != 5 else GREEN_L)
        tb(s, x + 0.08, 1.82, 1.7, 0.55, big, size=25, bold=True, color=INDIGO if i != 5 else GREEN, align=PP_ALIGN.CENTER)
        tb(s, x + 0.08, 2.42, 1.7, 0.35, small, size=9.6, color=GRAY, align=PP_ALIGN.CENTER)
    bullets(s, 0.72, 3.22, 6.0, 2.5, [
        ("断点续跑：", "OCR 被中断后重试，7 分钟 ASR 直接复用，只重跑 OCR/索引"),
        ("原子发布：", "校验 manifest / 向量行数 / ID 后，一个 SQLite 事务切 active_rev 并置 ready"),
        ("缓存与去重：", "SHA-256 + config_hash；重复上传 cache_hit；配置变化新建 rev，旧 rev 仍可读"),
        ("重启恢复：", "processing→interrupted 可重试；queued 重新入队；已建索引直接复用"),
        ("证据链：", "reports/：calibration、dev/test 逐题明细、config、e2e、标注核查、PROGRESS 全程记录"),
    ], size=11.6, gap=8)
    pic(s, SHOT / "real-experiments.png", 7.0, 3.2, 5.7, 3.2, border=True, shadow=True)
    tb(s, 7.0, 6.48, 5.7, 0.3, "真实实验页：阈值、四模式主表、分题型矩阵、逐题明细（run test_frozen_v1）", size=8.8, color=GRAY)
    set_notes(s, "【成员一 · 约 45 秒】可信度不靠说：58 项 pytest、交接包 10/10 夹具、26/26 真实 HTTP 端到端、doctor 8/8；e2e 上传 40 秒新片真实解析 73 秒。\n工程上：断点续跑（我们实测中断 OCR 后，7 分钟 ASR 复用）、原子发布、SHA-256 + config_hash 缓存、重启恢复、离线无 API。\n右边是真实实验页截图；所有数字都能在 reports/ 里复算。")


def slide_limits():
    s = base("13 · 局限与下一步", "先把边界说清楚：哪些成立，哪些还没验证", num=14)
    card(s, 0.65, 1.72, 6.0, 4.95, fill=WHITE, accent=AMBER)
    tb(s, 0.98, 1.84, 5.3, 0.4, "局限（答辩请主动说）", size=17, bold=True, color=RGBColor(0xB4, 0x53, 0x09))
    bullets(s, 0.98, 2.36, 5.4, 4.1, [
        "样片是自制课件 + 合成语音，不是真实课堂；真实口音/噪声/拍摄/小字公式未验证",
        "样本量小：dev 24、test 30；1 题≈4.2pp；CI 宽，模式差异不显著；无答案仅 6 题",
        "标注由脚本+AI 双人核对，没有第二位同学独立盲标",
        "ASR 对男声 TTS 错字明显；未采用领域 prompt（片段试验提升有限）；未用 GPU/更大模型",
        "fusion 固定 0.8/0.2、单通道取原分，存在窗口效应；改述题上不如纯 OCR",
        "OCR 对公式/希腊字母不可靠；只支持 H.264 + AAC MP4",
        "CPU 解析长片约 5–7 分钟；重启后首次检索含冷加载 5–13s；全局阈值向新视频迁移偏保守",
        "P1 生成式问答/章节/笔记未实现；组号、成员、真实分工待填",
    ], size=10.6, gap=8)
    card(s, 6.95, 1.72, 5.75, 4.95, fill=INDIGO_L)
    tb(s, 7.28, 1.84, 5.2, 0.4, "下一步（按性价比）", size=17, bold=True, color=INDIGO)
    bullets(s, 7.28, 2.36, 5.2, 4.1, [
        ("真实素材外部验证：", "真实课堂录像/小组自录讲解；扩大题量、多人独立标注"),
        ("ASR 改进：", "领域 initial_prompt + 简体约束；larger model / GPU；保留词时间戳"),
        ("融合升级：", "在 dev 学习 0.8/0.2 权重或按题型的门控路由；通道分数标准化；做消融"),
        ("阈值：", "按视频/题型校准、置信度区间；对新视频做温度缩放"),
        ("OCR：", "公式/希腊字母专用后处理与人工核对入口"),
        ("性能：", "GPU ASR、批量编码、长视频分段并行；缩短冷启动"),
        ("如果继续做 P1：", "有出处的问答——只据检索片段作答，每句列证据 ID，弱证据自动回落"),
    ], size=11, gap=10)
    set_notes(s, "【成员一 · 约 50 秒】这页我们主动说局限：样片是合成的，不是真实课堂；样本小、CI 宽、没有独立盲标；ASR 错字多、fusion 有窗口效应、阈值迁移偏保守、CPU 慢、P1 没做、组员信息待填。\n下一步优先级：先用真实录像验证；再改 ASR（prompt/更大模型/GPU）和融合（学习权重/门控/标准化）；阈值按视频或题型校准；之后才是有出处的生成式问答。\n我们宁可把边界说清楚，也不把 24 题的结果夸大。")


def slide_team():
    s = base("14 · 分工与致谢", "分工与贡献（请按实际填写）", num=15)
    card(s, 0.65, 1.72, 12.05, 2.35, fill=WHITE, accent=INDIGO)
    tb(s, 0.98, 1.84, 11.2, 0.35, "工作包（真实成员与归属须由组长据实填写；本节为占位）", size=13.5, bold=True, color=NAVY)
    table(s, 0.98, 2.24, 11.4, 1.65, [
        ["角色", "主要工作", "关键产物 / 证据"],
        ["A 语音与视频 / 数据", "上传校验、状态机、PyAV、ASR、样片与题目草稿", "media/asr/uploads/pipeline/queue；_work/media/"],
        ["B 画面识别", "抽帧/判页/RapidOCR/合并/页码过滤/静态帧复用", "ocr.py；frames/；question_audit.md"],
        ["C 检索与实验", "BGE、四模式、融合/去重、校准、冻结测试、失败分析", "embed/rank/search/evaluation；reports/"],
        ["D 应用集成/文档", "FastAPI、Vue 三页面、播放器联动、e2e、文档/PPT/打包", "main/routes；web/；docs/；交付材料/"],
    ], col_widths=[2.1, 5.3, 4.0], font=9.6, header_font=10.0, row_h=0.3, align_center=False)
    tb(s, 0.68, 4.32, 12.0, 0.7, "12 分钟安排：0–1 痛点　1–4 方案与实验　4–5 交接　5–10 现场演示　10–12 总结与问答（两名成员主讲，其余成员随时补答）", size=12.5, bold=True, color=NAVY)
    tb(s, 0.68, 5.12, 12.0, 0.8, "参考真实情况：本次开发由用户授权、AI 编程助手完成主要实现与文档初稿；样片/前端由协作 agent 完成，集成与实验由主 agent 完成。\n个人贡献说明请填写本人真实任务、代码文件、测试记录与问题解决；不要照抄工作包，也不要写无法核验的表述。", size=10.4, color=GRAY, line_spacing=1.35)
    card(s, 0.65, 6.02, 12.05, 0.78, fill=INDIGO_L)
    tb(s, 0.95, 6.12, 11.5, 0.55, "Q&A 备用：为什么不用字幕搜索？→ 字幕漏/错，且课件独有的词搜不到；你们自己做了什么？→ 对齐/四模式/去重/校准/评测/前端；融合一定更好吗？→ 不是，分题型看，改述题 OCR 更好。", size=11.2, bold=True, color=INDIGO)
    set_notes(s, "【成员一/二 · 约 30 秒】分工部分请按实际填写；工作包是 A 语音视频与数据、B 画面、C 检索实验、D 集成文档。\n最后总结一句：TimeSeek 把“记得内容找不到时间”变成了可核对的证据；我们的实验也诚实地说明：画面 OCR 对仅画面词至关重要，融合总体最好但不是每题最好，小样本下结论只作趋势。\n谢谢评委，欢迎提问。\n【追问】1）为什么不用字幕搜索？→ 字幕会漏/错，且课件上独有的词搜不到，我们实测仅画面题 ASR 16.7% vs OCR 100%。2）你们自己做了什么？→ 两路时间对齐、滑窗/单元、四模式融合/去重、阈值校准、冻结评测、版本化与前端联动；用现成 Whisper/OCR/BGE。3）融合一定更好吗？→ 不是；改述题 OCR 83.3%>fusion 66.7%，我们给出窗口效应/ASR 权重/错字等原因。4）怎么保证没调测试集？→ dev 选阈值写 calibration 与 config_hash，test 只跑一次 run_id=test_frozen_v1，失败题保留。")


def build():
    # 旧版 15 页靛蓝 PPT 已停用：新版 17 页产品讲解版由 docs/build_ppt_v2.py 生成。
    raise RuntimeError("旧版 PPT 生成器已停用：请运行 docs/build_ppt_v2.py；python docs/build_ppt.py 的 main 已自动调用。")
    slide_cover()
    slide_pain()
    slide_answer()
    slide_arch()
    slide_paths()
    slide_modes()
    slide_watch()
    slide_demo()
    slide_design()
    slide_main_results()
    slide_types()
    slide_failures()
    slide_engineering()
    slide_limits()
    slide_team()
    out = OUT / "XX组_TimeSeek知识时光机_项目展示.pptx"
    prs.save(str(out))
    print("written", out, "slides:", len(prs.slides))


if __name__ == "__main__":
    import runpy

    runpy.run_path(str(Path(__file__).with_name("build_ppt_v2.py")), run_name="__main__")
