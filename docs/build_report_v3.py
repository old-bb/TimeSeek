# -*- coding: utf-8 -*-
"""Build the v3 project document: evidence-grounded retrieval and learning system.

Structure: abstract — introduction — related work — system design — methods —
implementation — experiments — discussion — conclusion — references — appendices.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "交付材料"
OUT = OUT_DIR / "XX组_TimeSeek知识时光机_项目文档.docx"
FIG = ROOT / "docs" / "figures_v3"
SHOT = ROOT / "web" / "screenshots"
TOC_FILE = ROOT / "docs" / "toc_pages_v3.json"
TOC_PAGES = json.loads(TOC_FILE.read_text(encoding="utf-8")) if TOC_FILE.exists() else {}

INK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x44, 0x44, 0x44)
BLACK = RGBColor(0, 0, 0)
BODY_FONT = "宋体"
HEAD_FONT = "黑体"
ASCII_FONT = "Times New Roman"
MONO_FONT = "Consolas"

CJK = r"\u3400-\u9fff"
ALNUM = r"A-Za-z0-9%"


def tight(s: str) -> str:
    s = str(s)
    s = re.sub(r"[ \t\u3000]*\*\*[ \t\u3000]*", "**", s)
    s = re.sub(rf"(?<=[{CJK}])[ \t\u3000]+(?=[{ALNUM}])", "", s)
    s = re.sub(rf"(?<=[{ALNUM}])[ \t\u3000]+(?=[{CJK}])", "", s)
    return s


summary = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))
cal = json.loads((ROOT / "reports" / "calibration.json").read_text(encoding="utf-8"))
ext_summary = json.loads((ROOT / "reports" / "real_ext_v1" / "summary.json").read_text(encoding="utf-8"))
features = json.loads((ROOT / "reports" / "new_features_v1.json").read_text(encoding="utf-8"))
MODES = ["keyword", "asr", "ocr", "fusion"]


def metric(mode: str, group: str = "all", data=None):
    data = summary if data is None else data
    return next(x for x in data["metrics"] if x["mode"] == mode and x["group"] == group)


def pct(v, digits=1):
    return "—" if v is None else f"{v * 100:.{digits}f}%"


# ---------------------------------------------------------------- document
doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.25)
sec.bottom_margin = Cm(2.0)
sec.left_margin = Cm(2.2)
sec.right_margin = Cm(2.2)
sec.header_distance = Cm(1.0)
sec.footer_distance = Cm(0.9)
sec.different_first_page_header_footer = True

normal = doc.styles["Normal"]
normal.font.name = ASCII_FONT
normal.font.size = Pt(10.5)
normal.font.color.rgb = INK
normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
normal.paragraph_format.line_spacing = 1.38
normal.paragraph_format.space_after = Pt(2.5)

for lvl, size in ((1, 15.0), (2, 12.3), (3, 11.0)):
    st = doc.styles[f"Heading {lvl}"]
    st.font.name = HEAD_FONT
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = INK
    rpr = st.element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn("w:eastAsia"), HEAD_FONT)
    st.paragraph_format.space_before = Pt(13 if lvl == 1 else (9 if lvl == 2 else 7))
    st.paragraph_format.space_after = Pt(5 if lvl == 1 else (4 if lvl == 2 else 3))
    st.paragraph_format.keep_with_next = True
    st.paragraph_format.line_spacing = 1.2

TABLE_NO = [0]
FIG_NO = [0]


def style_run(run, *, size=10.5, bold=False, color=INK, east=BODY_FONT, ascii_font=ASCII_FONT,
              italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = ascii_font
    rpr = run._element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn("w:eastAsia"), east)


def add_rich(p, text, *, size=10.5, color=INK, east=BODY_FONT, bold=False):
    for part in re.split(r"(\*\*.*?\*\*|`.*?`)", tight(text)):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2])
            style_run(r, size=size, bold=True, color=color, east=east)
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            style_run(r, size=size - 0.7, bold=bold, color=color, east=east, ascii_font=MONO_FONT)
        else:
            r = p.add_run(part)
            style_run(r, size=size, bold=bold, color=color, east=east)


def para(text="", *, indent=True, size=10.5, color=INK, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         space_before=0, space_after=2.5, line=1.38, keep_next=False, east=BODY_FONT):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = align
    if indent:
        pf.first_line_indent = Pt(size * 2)
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    pf.keep_with_next = keep_next
    add_rich(p, text, size=size, color=color, east=east)
    return p


def h(text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    r = p.add_run(tight(text))
    sizes = {1: 15.0, 2: 12.3, 3: 11.0}
    style_run(r, size=sizes[level], bold=True, color=INK, east=HEAD_FONT, ascii_font=HEAD_FONT)
    return p


def bullet(text, *, size=10.5):
    p = doc.add_paragraph(style="List Bullet")
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Pt(18)
    pf.first_line_indent = Pt(-12)
    pf.space_after = Pt(2.5)
    pf.line_spacing = 1.32
    add_rich(p, text, size=size)
    return p


def numbered_item(text, *, size=10.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Pt(size * 2)
    pf.first_line_indent = Pt(-size * 2)
    pf.space_after = Pt(2.5)
    pf.line_spacing = 1.34
    add_rich(p, text, size=size)
    return p


def caption(kind, text):
    if kind == "table":
        TABLE_NO[0] += 1
        label = f"表{TABLE_NO[0]}：{text}"
    else:
        FIG_NO[0] += 1
        label = f"图{FIG_NO[0]}：{text}"
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(7 if kind == "table" else 2)
    pf.space_after = Pt(3)
    pf.keep_with_next = True
    pf.line_spacing = 1.15
    r = p.add_run(tight(label))
    style_run(r, size=9.2, bold=True, color=INK, east=BODY_FONT)
    return p


def note(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.space_before = Pt(0)
    pf.space_after = Pt(7)
    pf.line_spacing = 1.18
    add_rich(p, text, size=8.3, color=GRAY)
    return p


def _set_tbl_borders(tbl):
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "8")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "1A1A1A")
        borders.append(el)
    for edge in ("left", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)


def _cell_bottom_border(cell, sz="4"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), sz)
    b.set(qn("w:space"), "0")
    b.set(qn("w:color"), "1A1A1A")
    borders.append(b)
    tcPr.append(borders)


def _cell_margins(tbl, top=35, bottom=35, left=65, right=65):
    tblPr = tbl._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{k}")
        el.set(qn("w:w"), str(v))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def table(headers, rows, widths, cap, *, note_text=None, font_size=8.7, header_size=8.4,
          align_center_cols=None, bold_last_row=False, keep_together=False):
    caption("table", cap)
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    _set_tbl_borders(tbl)
    _cell_margins(tbl)
    tblPr = tbl._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    align_center_cols = set(align_center_cols or [])

    def fill(cell, text, *, bold, center, size):
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.13
        add_rich(p, str(text), size=size, bold=bold)

    hdr = tbl.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))
    for j, t in enumerate(headers):
        c = hdr.cells[j]
        c.width = Cm(widths[j])
        fill(c, t, bold=True, center=True, size=header_size)
        _cell_bottom_border(c)
    for i, row in enumerate(rows):
        tr = tbl.rows[i + 1]
        trPr = tr._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for j, t in enumerate(row):
            c = tr.cells[j]
            c.width = Cm(widths[j])
            fill(c, t, bold=(bold_last_row and i == len(rows) - 1), center=(j in align_center_cols),
                 size=font_size)
    for j, w in enumerate(widths):
        tbl.columns[j].width = Cm(w)
    if keep_together:
        for r in tbl.rows[:-1]:
            for c in r.cells:
                for pp in c.paragraphs:
                    pp.paragraph_format.keep_with_next = True
    if note_text:
        note(note_text)
    else:
        sp = doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(3)
        sp.paragraph_format.line_spacing = 1.0
    return tbl


def figure(path, cap, *, width=15.2, note_text=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(6)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width))
    caption("fig", cap)
    if note_text:
        note(note_text)
    return p


def formula(text, number=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(3)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.25
    r = p.add_run(text)
    style_run(r, size=10.3, color=INK, ascii_font="Cambria Math", east=BODY_FONT)
    if number:
        r2 = p.add_run(f"　　({number})")
        style_run(r2, size=9.5, color=GRAY, ascii_font=ASCII_FONT)
    return p


def page_field(paragraph):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(t)
    run._r.append(fld_end)
    style_run(run, size=8.5, color=GRAY)


def clear_para(p):
    for child in list(p._p):
        if child.tag != qn("w:pPr"):
            p._p.remove(child)


def disable_auto_asian_latin_spacing():
    """Turn off Word's automatic gap between East Asian and Latin text in every paragraph."""
    successors = [
        "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
        "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
        "w:textDirection", "w:textAlignment", "w:textboxTightWrap", "w:outlineLvl",
        "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
    ]
    successor_tags = {qn(x) for x in successors}

    def fix_p(p_el):
        pPr = p_el.find(qn("w:pPr"))
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            p_el.insert(0, pPr)
        for tag in ("w:autoSpaceDE", "w:autoSpaceDN"):
            el = pPr.find(qn(tag))
            if el is None:
                el = OxmlElement(tag)
                idx = len(pPr)
                for i, child in enumerate(pPr):
                    if child.tag in successor_tags:
                        idx = i
                        break
                pPr.insert(idx, el)
            el.set(qn("w:val"), "0")

    parts = [sec.header, sec.footer, sec.first_page_header, sec.first_page_footer]
    for p_el in doc.element.body.iter(qn("w:p")):
        fix_p(p_el)
    for part in parts:
        for p_el in part._element.iter(qn("w:p")):
            fix_p(p_el)


# ---------------------------------------------------------------- header/footer
header = sec.header
hp = header.paragraphs[0]
hp.paragraph_format.tab_stops.clear_all()
hp.paragraph_format.tab_stops.add_tab_stop(Cm(16.6), WD_TAB_ALIGNMENT.RIGHT)
hp.paragraph_format.space_after = Pt(0)
r = hp.add_run("TimeSeek知识时光机 · 项目文档")
style_run(r, size=8.4, color=GRAY)
hp.add_run("\t\t")
page_field(hp)
pPr = hp._p.get_or_add_pPr()
pBdr = OxmlElement("w:pBdr")
bottom = OxmlElement("w:bottom")
bottom.set(qn("w:val"), "single")
bottom.set(qn("w:sz"), "4")
bottom.set(qn("w:space"), "3")
bottom.set(qn("w:color"), "999999")
pBdr.append(bottom)
pPr.append(pBdr)

fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("XX组 · 《深度学习实践》期末项目")
style_run(r, size=8.0, color=GRAY)

clear_para(sec.first_page_header.paragraphs[0])
clear_para(sec.first_page_footer.paragraphs[0])


# ================================================================ cover
for _ in range(2):
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = 0.8

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(38)
p.paragraph_format.space_after = Pt(28)
r = p.add_run("《深度学习实践》期末项目")
style_run(r, size=11.0, color=GRAY, east=HEAD_FONT)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(10)
p.paragraph_format.line_spacing = 1.3
r = p.add_run("TimeSeek知识时光机：")
style_run(r, size=24.0, bold=True, color=INK, east="宋体")

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(26)
p.paragraph_format.line_spacing = 1.35
r = p.add_run("面向长教学视频的证据检索与学习系统")
style_run(r, size=17.5, bold=True, color=INK, east="宋体")

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(46)
r = p.add_run("项目文档")
style_run(r, size=12.0, color=GRAY, east=HEAD_FONT)

for text, size, bold, color, after in (
    ("XX组　成员A / 成员B / 成员C / 成员D", 12.0, True, INK, 4),
    ("组长：成员A；姓名、学号待填", 10.0, False, GRAY, 26),
    ("2026年12月", 11.0, False, INK, 0),
):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(tight(text))
    style_run(r, size=size, bold=bold, color=color)

doc.add_page_break()


# ================================================================ 摘要
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(12)
r = p.add_run("摘要")
style_run(r, size=14.5, bold=True, color=INK, east=HEAD_FONT)

abstract_cn = (
    "长教学视频已成为课程学习的重要载体，但复习过程常被割裂为三个环节：记住内容却找不到对应片段，"
    "只搜索字幕又遗漏课件画面，找到片段之后仍缺少可读、可练、可执行的学习材料。本文提出TimeSeek知识时光机，"
    "一个面向长教学视频的本地证据检索与学习系统。系统以faster-whisper与RapidOCR分别构建语音与课件画面两路证据索引，"
    "经统一毫秒时间轴、四模式检索与证据卡实现“提问—定位—回看”；进而把同一套证据编排为可下载的抽取式配套讲义，"
    "按章解锁知识点闯关与按天分配的学习计划，并以检索、课程助教、事实核查、学习规划与评议五个规则角色辅助答疑和计划检查。"
    "核心检索、讲义、基础题与学习计划均在本地运行；每章过关后的进阶题调用外接API生成，并经过题面、选项、答案与逐字依据校验。"
    "在4段自制教学样片与1段10分钟真实公开课节选上，系统完成54题开发/冻结测试与24题外部抽测。冻结测试中，"
    "语音+画面融合的Hit@1为83.3%、Hit@3为100%，无答案误报为0/6，检索延迟中位数为37ms；真实公开课外部抽测的Hit@1、Hit@3分别为83.3%和94.4%。"
    "学习功能方面，演示样片生成4章配套讲义、4个关键帧与6道自测，AI助教覆盖4章、13个知识点与8道基础题；"
    "4段视频×9种天数×8种每日时长的288组计划组合与42道自测题归章均无错判，81项自动化测试全部通过。"
    "结果说明，证据约束下的检索、讲义、闯关与计划可以共享同一证据底座，并在可复算的评测下形成完整学习闭环；"
    "受样本规模、合成数据和固定融合权重限制，本文结论仍需在更大规模真实课程与学习者对照实验中检验。"
)
para(abstract_cn)
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(8)
p.paragraph_format.space_after = Pt(0)
r = p.add_run("关键词：")
style_run(r, size=10.5, bold=True, color=INK, east=HEAD_FONT)
r = p.add_run("长教学视频；多模态检索；证据可追溯；抽取式讲义；掌握学习；学习计划")
style_run(r, size=10.5, color=INK)

doc.add_page_break()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(12)
r = p.add_run("Abstract")
style_run(r, size=14.5, bold=True, color=INK, east="Times New Roman", ascii_font="Times New Roman")

p = doc.add_paragraph()
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p.paragraph_format.first_line_indent = Pt(21)
p.paragraph_format.line_spacing = 1.32
p.paragraph_format.space_after = Pt(8)
r = p.add_run(
    "Long instructional videos have become a primary medium for course learning, yet review is usually fragmented: "
    "learners remember the content but cannot locate the moment, transcript search misses slide-only terms, and a located clip "
    "does not by itself provide readable, practice-ready or schedulable study material. This paper presents TimeSeek, a local "
    "evidence-grounded retrieval and learning system for long instructional videos. Audio evidence produced by faster-whisper "
    "and slide evidence produced by RapidOCR are indexed on a shared millisecond timeline and served through four retrieval modes "
    "and evidence cards that support one-click playback. The same evidence is then reorganized into downloadable extractive "
    "handouts, chapter-gated knowledge-point practice, and day-wise study plans, with retrieval, tutor, fact-checking, planning "
    "and chair roles implemented as deterministic rule agents. Core retrieval, handouts, base questions and plans run locally; "
    "advanced questions generated by an external API are validated for options, answer and verbatim evidence. On four synthetic "
    "teaching videos and a 10-minute real lecture excerpt, we conduct development/frozen evaluation with 54 questions and an "
    "external check with 24 questions. The fusion mode reaches 83.3% Hit@1, 100% Hit@3, 0/6 false accepts and a median latency "
    "of 37 ms on the frozen test; the real-lecture check reaches 83.3% Hit@1 and 94.4% Hit@3. The demonstration video yields a "
    "4-chapter handout with 4 frames and 6 self-test items, while the assistant covers 4 chapters, 13 knowledge points and 8 base "
    "questions. Across 288 plan configurations and 42 self-test assignments, no rule error is found, and all 81 automated tests pass. "
    "The results show that retrieval, handouts, mastery practice and planning can share one evidence base within a reproducible "
    "evaluation protocol. Limitations include small samples, synthetic data and fixed fusion weights; larger real-course studies and "
    "controlled learner experiments remain necessary."
)
style_run(r, size=10.2, color=INK, east="Times New Roman", ascii_font="Times New Roman")
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(8)
p.paragraph_format.space_after = Pt(0)
r = p.add_run("Keywords: ")
style_run(r, size=10.2, bold=True, color=INK, east="Times New Roman", ascii_font="Times New Roman")
r = p.add_run(
    "long instructional video; multimodal retrieval; evidence traceability; extractive handout; mastery learning; study planning"
)
style_run(r, size=10.2, color=INK, east="Times New Roman", ascii_font="Times New Roman")

doc.add_page_break()

# ================================================================ 目录
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(12)
r = p.add_run("目录")
style_run(r, size=14.5, bold=True, color=INK, east=HEAD_FONT)

TOC_ENTRIES = [
    (1, "1引言"),
    (2, "1.1研究背景与问题"),
    (2, "1.2现有工作的不足"),
    (2, "1.3本文工作与贡献"),
    (2, "1.4组织结构"),
    (1, "2相关工作"),
    (2, "2.1多模态证据检索"),
    (2, "2.2检索增强生成与可归因问答"),
    (2, "2.3掌握学习与智能导学"),
    (2, "2.4研究空白与本文定位"),
    (1, "3系统总体设计"),
    (2, "3.1需求分析与设计目标"),
    (2, "3.2功能模型与学习闭环"),
    (2, "3.3总体架构"),
    (2, "3.4数据模型与处理流程"),
    (1, "4关键方法"),
    (2, "4.1双路证据构建与统一时间轴"),
    (2, "4.2四模式检索与分数融合"),
    (2, "4.3长视频关键帧采样与OCR"),
    (2, "4.4抽取式配套讲义"),
    (2, "4.5知识点闯关与题目生成"),
    (2, "4.6学习计划与五角色评议"),
    (2, "4.7外接API进阶题与依据校验"),
    (2, "4.8评测协议与指标"),
    (1, "5系统实现"),
    (2, "5.1技术栈与运行环境"),
    (2, "5.2服务端与数据持久化"),
    (2, "5.3前端交互与可靠性"),
    (2, "5.4安全、隐私与密钥管理"),
    (2, "5.5团队分工与完成方式"),
    (1, "6实验与结果"),
    (2, "6.1实验设置与数据"),
    (2, "6.2受控检索评测"),
    (2, "6.3真实素材外部抽测"),
    (2, "6.4消融实验与失败分析"),
    (2, "6.5学习功能验证"),
    (2, "6.6工程验证"),
    (1, "7讨论"),
    (2, "7.1主要贡献与创新"),
    (2, "7.2设计权衡"),
    (2, "7.3局限与未来工作"),
    (1, "8结论"),
    (1, "参考文献"),
    (1, "附录A：复现说明与文件索引"),
    (1, "附录B：补充统计与术语"),
]

for level, entry in TOC_ENTRIES:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(2.4 if level == 1 else 0.3)
    pf.space_after = Pt(0.5 if level == 1 else 0)
    pf.line_spacing = 1.0
    if level == 2:
        pf.left_indent = Cm(0.75)
    pf.tab_stops.add_tab_stop(Cm(16.55), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    r = p.add_run(tight(entry))
    style_run(r, size=9.9 if level == 1 else 9.2, bold=(level == 1), color=INK)
    p.add_run("\t")
    page = str(TOC_PAGES.get(entry, "—"))
    r = p.add_run(page)
    style_run(r, size=9.4 if level == 1 else 9.0, bold=(level == 1), color=INK)

doc.add_page_break()


# ================================================================ 1 引言
h("1引言", 1)
h("1.1研究背景与问题", 2)
para(
    "随着课程录像、公开课与混合式教学资源的普及，长教学视频已经成为学生复习的重要材料。与教材不同，"
    "视频中的知识同时分布在口播与课件画面中：教师可能口头解释一个概念，也可能只把术语、公式或示意图留在屏幕上。"
    "复习时，学习者常常记得某句话或某个画面，却无法立即确定它出现在第几分钟、哪一页；即便找到了片段，"
    "如何把片段转化为可读的讲义、可练的题目和可执行的复习安排，仍主要由学习者手工完成。课程考核强调系统应围绕真实问题完成需求分析、方案设计、开发、集成与验证[17]，"
    "这促使本文把“定位到片段”和“在片段之后继续学习”放在同一个系统目标下考察。"
)
para(
    "上述困难可以具体化为三个相互关联的问题。第一，定位问题：仅依赖进度条或字幕搜索时，口播中没有出现的课件术语无法被召回，"
    "而逐帧阅读又不适合十分钟以上的课程视频。第二，核对问题：如果系统只给出一个流畅的自然语言答案，学习者仍缺少回到具体原话、"
    "课件原文与关键帧核对的入口；相似度分数也不能直接解释为正确概率。第三，学习延续问题：检索结果若只停留在片段层面，"
    "学习者还需要自行整理结构、设计练习、估计学习量并安排日程。"
)
para(
    "围绕这三个问题，本文设计并实现TimeSeek知识时光机。系统以本地教学视频为输入，使用预训练语音识别与光学字符识别模型建立带毫秒时间戳的双路证据索引，"
    "通过四模式检索与证据卡支持“提问—定位—回看”；在此基础上，把同一套章节、原文、关键帧与时间信息转化为抽取式配套讲义、"
    "按章解锁的知识点闯关和按天分配的学习计划，并以规则角色完成答疑、事实核查、规划与评议。学习功能与检索共享同一证据底座，"
    "不另建内容来源；系统同时提供实验报告页，把开发集校准、冻结测试、逐题结果与失败样例直接呈现出来。"
)

h("1.2现有工作的不足", 2)
para(
    "现有课堂视频检索多从单一通道出发。基于字幕的检索依赖自动语音识别（Automatic Speech Recognition，ASR），对教师未念出的课件术语、"
    "公式与图示无能为力；基于光学字符识别（Optical Character Recognition，OCR）的课件搜索则缺少口播中的解释与语义。"
    "把两路文本直接拼接会掩盖证据来源，也难以判断某次命中究竟来自听觉还是视觉。检索增强生成（Retrieval-Augmented Generation，RAG）"
    "引入了外部证据，但生成式回答仍可能偏离证据，引用与原文之间也未必逐字对应[11–13]。"
)
para(
    "学习支持方面，智能导学系统与掌握学习研究强调按学习者状态提供练习、反馈与节奏安排[14–16]，但这类系统通常依赖预先结构化的题集与知识图谱；"
    "对于只有录像与课件的课程，如何从原始证据自动生成可追溯的讲义和基础练习，如何让计划与具体章节、原片时段和自测题对应，"
    "仍缺少一体化实现。与此同时，若在出题环节完全依赖生成模型，题目、选项与依据可能出现无法核验的偏差。"
    "本文的出发点是：把检索到的证据继续用于学习材料与学习过程，并对每一段原文、每一道题与每一个计划任务保留可回查的来源。"
)

h("1.3本文工作与贡献", 2)
para("本文的工作与贡献包括以下五个方面。")
numbered_item(
    "（1）证据式检索与回看框架。将时间窗、锚点、原话或画面原文、同窗另一路上下文、关键帧与分数组织为证据卡，"
    "以“证据充分/弱证据/未找到”三态表达不确定性，并通过点击定位回到原片；检索与问答的核心不生成无出处的自由文本。"
)
numbered_item(
    "（2）双路证据索引与四模式对照检索。语音与课件画面分别建索引，统一到整数毫秒、左闭右开的时间轴；保留关键词、仅语音、仅画面与语音+画面四种模式，"
    "使单路价值与融合代价均可被观察和复算。"
)
numbered_item(
    "（3）抽取式配套讲义。以课件OCR页成章，将课件原文、老师原话、关键帧与题库中的配套自测按时间与章节编排为可下载的HTML、Word与Markdown讲义；"
    "全书不改写、不补写，原文与关键帧均可追溯，形成“视频到书”的学习材料转换。"
)
numbered_item(
    "（4）证据约束的知识点闯关与学习计划。从课件原文抽取知识点，以规则模板生成基础题并实施“一次全对才解锁下一章”的掌握门控；"
    "将章节分配到学习日、按最忙的一天检查预算并把复盘计入总时长；以五个规则角色完成答疑、同学回答评议与计划检查。每章过关后的进阶题由外接API生成，"
    "服务端校验题面、选项、答案与逐字依据，且不计入过关。"
)
numbered_item(
    "（5）可复算的评测与验证协议。采用开发集选阈值、冻结测试只报告一次、真实素材另记的协议，保留全部失败样例，并报告置信区间、阈值敏感性、"
    "oracle上界与配对检验；对学习功能，进一步以288组计划组合、42道自测题归章与81项自动化测试检验规则正确性和端到端可用性。"
)

h("1.4组织结构", 2)
para(
    "本文其余部分安排如下：第2节梳理相关研究并给出本文定位；第3节介绍系统目标、功能模型、总体架构与数据处理流程；"
    "第4节说明双路证据、四模式检索、长视频采样、讲义生成、知识点闯关、学习计划、外接API进阶题与评测协议；"
    "第5节介绍技术实现、交互可靠性与安全边界；第6节报告受控检索评测、真实素材抽测、消融、失败分析与学习功能验证；"
    "第7节讨论主要贡献与创新、设计权衡、局限与未来工作；第8节总结全文。"
)


# ================================================================ 2 相关工作
h("2相关工作", 1)
h("2.1多模态证据检索", 2)
para(
    "语音识别与OCR为课堂视频提供了两类互补的文本证据。Whisper以大规模弱监督数据训练编码器—解码器Transformer，"
    "在中文转写与时间戳输出上具备实用性[1]；faster-whisper通过CTranslate2实现高效的CPU推理[2]。"
    "课件画面中的文字由OCR提取，PP-OCR系列采用轻量的检测与识别网络，适合在CPU上处理课件帧[3,4]，RapidOCR提供了基于ONNX Runtime的工程封装[5]。"
    "在语义表示方面，BGE-small-zh-v1.5基于对比学习获得中文句向量[6,7]，可用于查询与证据单元的语义匹配；这些模型分别建立在Transformer与BERT等预训练表示之上[9,10]。"
    "字符二元组Jaccard相似度[8]则提供一个无模型、可解释的字面基线。"
)
para(
    "将上述模型用于长视频时，关键问题不在单个模型的精度，而在证据组织：如何选择画面采样时刻、如何合并同一课件页、"
    "如何把语音句与画面页放到同一时间语义下，以及如何在可接受的计算成本下保留足够的证据覆盖。本文以2秒节拍采样、"
    "画面差判页、10秒强制OCR、同页合并与近同帧跳过构成采样流程，并保留OCR首见时刻的观测延迟，不以标注区间反向修正锚点。"
)

h("2.2检索增强生成与可归因问答", 2)
para(
    "检索增强生成将外部检索结果作为生成条件，以缓解参数化知识的过时与幻觉问题[11,12]。然而，RAG系统的最终输出仍是生成文本，"
    "引用正确性与答案忠实性需要额外评估[13]；对于课程复习，学习者往往还需要定位到具体的视频时刻与课件画面，单段生成答案无法替代这一核对过程。"
    "本文不把生成式自由问答作为核心回答方式：检索结果直接以证据卡呈现，学习问答只摘录或引用原文，证据不足时降级为线索或拒答。"
    "生成模型仅在AI助教每章过关后的进阶题中使用，并且必须接受原文依据的逐字校验，试图在保持生成题灵活性的同时守住证据边界。"
)

h("2.3掌握学习与智能导学", 2)
para(
    "掌握学习强调学习者在进入下一单元前达到明确的掌握标准[14]；提取练习研究表明，主动回忆与测试比重复阅读更有利于长期保持[15]；"
    "智能导学系统通过分层提示、练习选择与反馈提供个性化支持，其效果受到领域建模与反馈质量的影响[16]。"
    "本文借鉴这些原则设计学习环节：每章先呈现课件原文中的知识点，再以基础题检查理解；答错时给出原文依据并允许重练，"
    "只有一轮全对才解锁下一章；学习计划按章节估算时间、分配到天，并把复盘与自测纳入总时长。"
    "需要强调的是，本文当前验证的是规则正确性与功能可用性，不宣称已经证明学习成绩提升；学习收益仍需独立的学习者实验。"
)

h("2.4研究空白与本文定位", 2)
para(
    "综合来看，现有工作分别在多模态检索、可归因生成与智能导学上形成了方法基础，但三者之间仍存在接口断点：检索系统提供片段，"
    "生成系统提供答案，导学系统依赖预设内容；对于一门只有录像与课件的课程，证据如何直接成为讲义、练习与计划，仍缺少系统化方案。"
    "本文的定位是以证据为公共底座，把“定位—回看—成书—闯关—计划—复核”组织为一个连续流程。表1从能否回到原片、能否利用课件画面、"
    "是否生成学习材料、是否提供学习路径与评测是否可复算五个维度，对比代表性方案与本文系统。"
)
table(
    ["方案", "回到原片/原文", "利用课件画面", "生成学习材料", "提供学习路径", "评测可复算"],
    [
        ["通用生成式问答 / RAG", "引用可能错，难以精确回原片", "可接OCR，但生成难以逐字核对", "可生成问答，未必忠于原文", "弱", "依赖外部评测"],
        ["纯字幕检索", "可跳转时间", "否", "否", "否", "词项统计可复算"],
        ["纯课件OCR搜索", "可定位到页", "是，缺口播", "否", "否", "可作为检索基线"],
        ["智能导学 / 学习平台", "通常不直接回到原视频", "取决于内容建设", "依赖预置题集与教材", "是", "依平台而定"],
        ["TimeSeek（本文）", "原话/原文/关键帧/时间，一键回看", "是（OCR通道）", "抽取式讲义、基础题与进阶题", "按章闯关与按天计划", "校准—冻结—逐题复算"],
    ],
    [3.2, 3.5, 2.6, 2.8, 2.3, 2.0],
    "代表性方案与本文系统的定位对比",
    font_size=8.0,
    header_size=8.0,
    note_text="注：比较关注学习场景中的证据可核性与学习延续性，不评价各方案在开放域问答或大规模平台中的综合能力。",
)


# ================================================================ 3 系统总体设计
h("3系统总体设计", 1)
h("3.1需求分析与设计目标", 2)
para(
    "系统面向在电脑前复习长教学视频的学习者，同时服务于查看实验结果的教师或评审。设计目标可以概括为："
    "学习者用一句记得的话找到证据并回到原片；在找到之后能够读到可打印的讲义、完成与本章内容对应的练习，"
    "获得按天可执行的复习安排；教师与评审则能够查看阈值、指标、逐题结果和失败样例，判断结论是否可信。"
    "与一般问答系统不同，本文把“证据可核”和“学习延续”视为同等重要的约束条件。"
)
para(
    "这些目标在单机课程项目的资源边界内实现：运行环境为普通CPU与本地浏览器，不设账号体系；服务默认只监听回环地址；"
    "视频上传限制为可解码的H.264+AAC MP4，大小不超过1GiB、时长不超过60分钟；核心检索、讲义、基础题、学习计划与规则评议均在本地运行；"
    "只有AI助教每章过关后的进阶题按需访问外接API，且只发送本章知识点文本。各目标对应的约束与承担机制见表2。"
)
table(
    ["目标", "约束", "承担机制"],
    [
        ["证据可核", "结论不能脱离原文与原片", "证据卡呈现时间窗、锚点、原文、关键帧与分数；核心回答只摘录或引用；证据不足时拒答或只给线索"],
        ["双路覆盖", "口播与课件信息都不能遗漏", "Whisper与RapidOCR独立建索引；四模式并列；融合采用固定0.8/0.2权重，单路缺失时取原分"],
        ["学习延续", "找到片段后要能读、练、排", "抽取式配套讲义；章节知识点与基础题；一次全对门控；按天计划；五角色评议"],
        ["可复算", "指标、阈值与失败不能被隐藏", "开发集校准、冻结测试只报告一次；配置哈希绑定；保留失败样例与逐题明细；实验报告页只读复算"],
        ["可在CPU上运行", "普通笔记本可完成解析与演示", "Whisper-small int8；2秒采样与判页；BGE-small CPU；检索与解析分离，热身后延迟在数十毫秒量级"],
        ["隐私与边界", "视频、密钥与生成内容需受控", "默认回环地址；输入格式、大小与时长校验；关键帧白名单；页面输出转义；密钥只从本地.env读取"],
    ],
    [2.5, 4.7, 9.2],
    "设计目标、约束与实现机制",
    font_size=8.8,
)

h("3.2功能模型与学习闭环", 2)
para(
    "系统由视频库、证据工作台、配套讲义、AI助教与实验报告五个页面组成，形成“导入—定位—学会—复核”的学习闭环（图1）。"
    "视频库负责本地视频的导入、解析状态与版本管理；证据工作台负责提问、四模式检索、证据卡阅读与回到原片；"
    "配套讲义把视频内容按课件页编排为可下载的书；AI助教以知识点闯关组织复习，并提供问一句、学习计划与规则评议；"
    "实验报告页则显示冻结测试的总体指标、分题型结果与逐题明细。五个页面共享同一套视频、章节、原文与时间信息，"
    "因此从“找得到”到“学得完”不是两套独立产品的拼接。表3给出各页面的主要功能及其在闭环中的位置。"
)
figure(FIG / "rep1_learning_loop.png", "五个页面构成的学习闭环", width=15.6,
       note_text="注：学习功能与检索共享章节、原文、关键帧与时间范围；“复核”使用同一套证据与评测结果。")
table(
    ["页面", "主要功能", "输入 / 输出", "闭环位置"],
    [
        ["视频库", "导入MP4；显示解析阶段、状态、来源与通道可用性；同文件去重", "输入：本地视频；输出：可检索的视频与版本", "导入"],
        ["证据工作台", "四模式提问；证据卡；字幕与关键画面；点击回到原片", "输入：问题、模式、top-k；输出：证据卡与定位动作", "定位与回看"],
        ["配套讲义", "按课件页成章；课件原文、老师原话、关键帧、配套自测；HTML/Word/Markdown导出", "输入：已就绪索引；输出：章节化讲义与下载文件", "成书与阅读"],
        ["AI助教", "知识点闯关；基础题与进阶题；问一句；学习计划；五角色评议", "输入：视频、章节与作答；输出：进度、反馈、题目与计划", "练习、答疑与规划"],
        ["实验报告", "开发集/冻结测试指标、分题型矩阵、逐题明细、失败样例与配置", "输入：reports目录下的真实评测产物；输出：只读实验面板", "复核"],
    ],
    [2.4, 6.5, 5.3, 2.2],
    "五个页面的功能与学习闭环位置",
    font_size=8.5,
)
para(
    "从用户操作看，典型流程为：导入本地视频并等待解析完成；在工作台输入一句记得的话，选择检索模式，阅读证据卡并点击回到原片；"
    "进入配套讲义浏览章节或下载文件；在AI助教中按章完成知识点学习与基础题，过关后可选做进阶题；最后通过实验报告查看该模式在冻结题上的整体表现与失败样例。"
    "这条流程中，检索负责把用户带到证据，讲义负责把证据组织成可读材料，闯关与计划负责把章节转化为练习与日程，实验报告负责让结果可复核。"
)

h("3.3总体架构", 2)
para(
    "系统采用单机、单进程的本地Web架构（图2）。表现层由Vue3与TypeScript实现五个页面；接口层使用FastAPI提供17个HTTP接口，"
    "其中11个覆盖上传、任务、视频、时间轴、检索、媒体与实验等基础能力，6个服务学习功能，包括讲义读取与下载、知识点闯关、进阶题生成、问一句与学习计划。"
    "服务层分为索引与检索、学习支持、评测与报告三组；模型与数据层由三个本地预训练模型、SQLite六张表与按版本存放的索引目录组成。"
    "外接API在架构中只承担进阶题生成，独立于证据问答与基础闯关。各层职责与实现规模见表4。"
)
figure(FIG / "rep2_architecture.png", "系统总体架构", width=15.6,
       note_text="注：只有AI助教每章过关后的进阶题按需调用外接API；其余页面、模型、索引与规则在本地运行。")
table(
    ["层", "组成", "职责", "规模与要点"],
    [
        ["表现层", "Vue3.5、TypeScript、Vite；视频库、证据工作台、配套讲义、AI助教、实验报告", "上传与状态、检索与证据卡、学习材料与练习、实验可视化", "23个源文件、16,347行；无外部字体或CDN；构建产物同源托管"],
        ["接口层", "FastAPI；Pydantic请求与响应模型；统一错误体", "上传、任务、媒体Range、时间轴、检索、学习功能与实验接口", "17个HTTP路由（11个基础、6个学习）；状态码与中文可读错误统一"],
        ["服务层", "上传与队列、处理管线、ASR、OCR、对齐、向量、检索、讲义、闯关、助教、评测与报告", "版本化索引、四模式检索、抽取式讲义、基础题与计划、五角色评议、校准与冻结评测", "28个后端Python文件、6,084行；网页与离线评测共用SearchService"],
        ["模型层", "faster-whisper-small、RapidOCR、BGE-small-zh", "语音转写、课件读字、语义向量", "三个预训练模型；CPU推理；未重训或微调"],
        ["数据层", "SQLite六表；按视频与版本存放的索引目录", "视频、任务、版本、单元、关键帧、时间窗与产物清单", "每版本独立目录；原子发布；失败可重试并复用已完成阶段"],
    ],
    [1.9, 5.2, 5.2, 4.1],
    "系统分层架构的组成、职责与实现规模",
    font_size=8.2,
)

h("3.4数据模型与处理流程", 2)
para(
    "数据处理分为四个阶段（图3）。阶段0接收本地视频，完成容器探测、格式与时长校验，并按SHA-256去重。阶段1进行双路证据提取："
    "语音经faster-whisper得到带起止时间的语句，画面按2秒节拍取真实PTS帧、判页并经RapidOCR得到课件文本。阶段2将两类单元统一为整数毫秒，"
    "按12秒窗、6秒步建立时间窗，并用BGE-small-zh编码为512维归一化向量。阶段3对查询与窗口打分，经阈值判定、去重与top-k截断，"
    "生成带时间窗、锚点、原文、关键帧与分数信息的证据卡，并进一步把同一套章节与证据提供给讲义、闯关与学习计划。"
)
figure(FIG / "rep3_pipeline.png", "双路证据处理流程", width=15.8,
       note_text="注：数值顺序为demo、lecture_main、blind_test、真实公开课；new_demo只用于上传验收。")
para(
    "五段视频的索引规模与解析耗时如表5所示。数值均来自本机CPU上的实际运行；解析耗时包含探测、ASR、OCR与索引入库，"
    "受机器负载影响较大。检索延迟是模型与索引预热后的服务端耗时，二者口径不同。真实公开课节选只用于外部抽测，不计入54题冻结指标。"
)
table(
    ["视频", "时长", "OCR页", "ASR单元", "时间窗", "向量行", "解析耗时"],
    [
        ["demo（模型评估与早停）", "90.000秒", "4", "5", "14", "9", "164秒"],
        ["lecture_main（模型评估、过拟合与正则化）", "757.000秒（12:37）", "14", "203", "126", "217", "419秒"],
        ["blind_test（从词袋到Transformer）", "536.320秒（8:56）", "14", "170", "89", "184", "354秒"],
        ["new_demo（知识蒸馏与模型压缩）", "39.960秒", "3", "7", "6", "10", "71秒"],
        ["公开课节选（李宏毅CNN 07:30–17:30）", "600.000秒（10:00）", "25", "257", "99", "282", "611秒"],
    ],
    [5.6, 3.0, 1.4, 1.7, 1.5, 1.4, 2.1],
    "五段视频的索引规模与实测解析耗时",
    font_size=8.4,
    align_center_cols=[2, 3, 4, 5, 6],
    note_text="注：解析耗时=探测+ASR+OCR+索引；ASR单元为按词时间切短后的单元数；公开课节选不计入54题冻结测试主指标。",
)
para(
    "需要说明的是，解析阶段与检索阶段被有意分离。模型只在建库时对视频内容推理，查询时仅做编码与向量比较；"
    "已建索引在服务重启后可以直接复用，只有配置哈希变化或用户显式重试时才重新处理。这一划分使普通CPU也能承担演示中的交互检索，"
    "同时保留了离线复算与版本追踪的入口。"
)


# ================================================================ 4 关键方法
h("4关键方法", 1)
h("4.1双路证据构建与统一时间轴", 2)
para(
    "系统的证据对象包括语音单元、画面页单元与时间窗三类。语音单元aN由ASR输出按句切分，并在超过10秒时按词级时间戳切短，"
    "其起止时间为句首与句尾；画面页单元oN由保留关键帧的OCR文本构成，起点为首帧的真实显示时间（Presentation Time Stamp，PTS），"
    "终点为下一页起点或视频结尾。时间统一使用整数毫秒与左闭右开区间[start,end)；ASR取句首，OCR取首见PTS，不使用“帧号÷帧率”推算。"
    "两路单元共同落到12秒宽、6秒步进的时间窗wN中，作为检索与证据卡的基本单位。表6给出对象、生成规则与时间语义。"
)
table(
    ["对象", "生成规则", "时间与字段"],
    [
        ["语音单元aN", "PyAV解码为16kHz单声道；faster-whisper（zh、beam3、VAD、词时间戳）；超过10秒的长句按词时间切短", "start_ms、end_ms为整数毫秒；主片194段切为203单元，盲测168段切为170单元"],
        ["画面页oN", "每2秒取首个达到采样时刻的真实PTS帧；灰度平均绝对差≥0.04或距上次保留≥10秒才保留；RapidOCR读字；连续保留帧规范化文本相同则合并；纯页码行不进入检索文本", "起点为首帧PTS，终点为下一保留页起点或视频结尾；主片14页，真实课25页"],
        ["时间窗wN", "宽12秒、步长6秒，从0开始；首个末端到达视频结尾的窗口即停止；ASR按语句中点入窗，OCR按显示区间与窗口的重叠入窗", "demo14窗、主片126窗、盲测89窗、真实课99窗；首窗[0,12000)"],
        ["命中锚点", "主证据单元落在窗口内：ASR取语句起点，OCR取页面起点与窗口起点的较大者", "用于Hit@1/Hit@3；右边界不外延，锚点等于右边界不算命中"],
        ["预播点", "点击证据卡时从锚点前1秒开始播放：seek_ms=max(0,anchor_ms−1000)", "由seeked事件读回播放位置；若误差超过1秒则校正一次"],
        ["排序与缓冲", "分数降序，其次锚点升序、窗口起点、单元ID；同一主单元或锚点相距小于8000毫秒的候选去重；top-k默认3", "四模式共用同一排序规则；top-k可选1至10"],
    ],
    [2.3, 8.5, 5.6],
    "证据对象、生成规则与时间语义",
    font_size=8.4,
    note_text="注：保留2秒采样带来的观测延迟。q01中真实页面从45秒开始，OCR首见46秒，则锚点记46秒；融合因窗口内单路分数差异选到同页48秒，亦如实保留（见6.4节）。",
)
formula("seek_ms=max(0,anchor_ms−1000)", "1")
para(
    "锚点与预播点分离是时间语义中的关键设计。锚点用于判断检索是否命中，并保持与证据实际出现的时刻一致；"
    "预播点只负责改善回看的起始位置，不参与命中判定。点击证据卡时，播放器将currentTime设置为seek_ms/1000，"
    "在seeked事件后读回实际位置并检查误差，若超过1秒只校正一次。该处理既让用户看到证据前的少量上下文，"
    "又避免把预播偏移混入Hit@k计算。"
)

h("4.2四模式检索与分数融合", 2)
para(
    "系统将字面重合与语义相似度放在同一套接口下比较。关键词模式对查询与证据单元按字符二元组计算Jaccard相似度，"
    "作为无模型基线；如式（2）所示，其中B(·)为字符二元组集合，单字查询按单字处理。"
)
formula("J(q,u)=|B(q)∩B(u)| / |B(q)∪B(u)|", "2")
para(
    "仅语音与仅画面模式分别在窗内取对应通道的最大余弦相似度，如式（3）所示。e(·)为BGE-small-zh生成的512维L2归一化向量，"
    "q为查询、u为证据单元、w为时间窗。融合模式按式（4）组合两路得分：两路都存在时取0.8×强路+0.2×弱路，只有一路时直接使用该路原分，"
    "以避免单通道缺失的视频被强行拉低。"
)
formula("S_c(w)=max_{u∈w,kind(u)=c} cos(e(q),e(u)),  c∈{asr,ocr}", "3")
formula("S_fusion(w)=0.8·max(S_asr,S_ocr)+0.2·min(S_asr,S_ocr)", "4")
para(
    "四模式共享窗口、排序与阈值逻辑，区别只在窗内得分的来源。表7概括各模式的定义、用途与主要风险。"
    "阈值由开发集一次性选出（见4.8节），在线检索时只有在索引的config_hash与校准文件一致时才应用阈值，"
    "否则所有结果一律降级为弱证据；该约束用于防止旧阈值被错误套用到新模型或新参数上。"
)
table(
    ["模式", "窗内得分", "作用", "主要风险"],
    [
        ["关键词", "字符二元组Jaccard最大值（式2）；零分不返回", "无模型基线，检验只看字面能走多远", "改述与同义表达召回弱"],
        ["仅语音", "窗内ASR单元的BGE余弦最大值（式3）", "利用老师口播的解释与语义", "同音错字、英文术语与口音误差"],
        ["仅画面", "窗内OCR页的BGE余弦最大值（式3）", "利用老师未念出的课件术语、公式与图示", "公式、上下标与0/1网格的识别噪声"],
        ["语音+画面", "式（4）：0.8×强路+0.2×弱路；单路缺失时取原分", "默认模式，兼顾口播与画面", "强路高分可能压过正确的弱路候选"],
    ],
    [2.3, 6.3, 5.0, 4.5],
    "四种检索模式的评分、作用与主要风险",
    font_size=8.6,
    note_text="注：按首条最终分与阈值的关系，检索结果分为证据充分、弱证据与无结果三态；阈值未校准或配置不一致时一律判为弱证据。",
)
figure(FIG / "ui_watch.png", "证据工作台：检索“Early Stopping”后的证据卡与回到原片", width=15.6,
       note_text="注：首条为课件证据，锚点00:48，点击后从00:47起播；页面中的“定位到证据”条显示seeked误差为0ms。截图中的界面文字为系统原始文案。")
para(
    "图4展示了工作台在检索“Early Stopping”后的证据卡与定位结果。左侧播放器下方提供字幕与关键画面两个页签；"
    "右侧同时显示检索模式、top-k、证据卡、锚点、时间窗与展开后的详情。证据卡强调“主证据+同窗另一路上下文”："
    "主证据决定来源与锚点，同窗另一路用于帮助理解语义；当另一路过长时在展示层折叠为3行，不改变索引文本。"
)

h("4.3长视频关键帧采样与OCR", 2)
para(
    "对十分钟以上的教学视频逐帧OCR在CPU上不可行，完全不采样又会漏页。系统在“不漏页”和“成本可控”之间采用固定节拍、画面变化判页、"
    "强制采样、同页合并与近同帧跳过五项规则（表8）。每2秒取首个达到采样时刻的真实PTS帧；若灰度平均绝对差达到0.04，"
    "或距离上次保留已达到10秒，则保留该帧并执行RapidOCR；连续保留帧的规范化文本相同则合并为同一课件页；"
    "与上一保留帧几乎相同的画面不再重复OCR。OCR只允许保留帧进入索引，纯页码行与孤立0/1噪声在展示层清理，原始文本不改动。"
)
table(
    ["参数 / 规则", "取值", "作用与实测结果"],
    [
        ["采样节拍", "2000毫秒", "每2秒取首个达到采样时刻的真实PTS帧；主片18,925帧只触发14次OCR"],
        ["判页阈值", "320×180灰度平均绝对差≥0.04", "画面变化才保留新帧，避免同一静态页反复OCR"],
        ["强制OCR", "距上次保留≥10秒", "防止缓慢变化（如逐条动画）被完全漏检"],
        ["OCR输入与过滤", "最长边≤1600像素；行置信度≥0.55", "CPU上执行RapidOCR；真实课低置信行被过滤"],
        ["同页合并", "连续保留帧规范化文本相同则合并", "保留首图并延长显示区间，避免一页拆成多页"],
        ["纯页码过滤", "1、1/4、第3页等不进入检索与合并键", "避免页码抖动造成额外页；demo由5页还原为4页"],
        ["近同帧跳过", "与上一保留帧灰度差<0.005不重复OCR", "真实课300个候选帧仅25次OCR，跳过265帧"],
    ],
    [2.9, 5.5, 8.0],
    "画面采样、判页与OCR规则",
    font_size=8.5,
    note_text="注：主片OCR用时57.7秒；公开课节选OCR用时290.6秒（与同机其他任务并行，数值偏高）。",
)
para(
    "这些规则不是深度学习模型，却直接决定了索引规模与证据覆盖。主片18,925帧仅保留14页，真实公开课300个候选帧保留25页，"
    "使十分钟视频在CPU上可以在数分钟内完成解析。需要承认的代价是：2秒采样会带来至多2秒的首见延迟，"
    "对快速翻页或短时闪现的内容可能漏检。系统选择保留该观测延迟，并在失败分析中如实报告由窗口与采样造成的偏差。"
)

h("4.4抽取式配套讲义", 2)
para(
    "配套讲义把检索得到的证据从“片段”重组为“书”。其设计原则是严格抽取：只使用本视频的课件OCR原文、老师ASR原话与关键帧，"
    "不改写、不补写、不引入视频之外的知识。图5概括了证据到学习材料的流向：OCR页与ASR原话进入章节与原文，"
    "再向知识点闯关、学习计划与规则评议提供依据；每一层都保留可回到原片的路径。"
)
figure(FIG / "rep4_learning_flow.png", "证据驱动的学习材料与学习支持流程", width=15.7,
       note_text="注：讲义、基础题、学习计划与规则评议共享同一套章节、原文与时间范围；进阶题的生成约束见4.7节。")
para(
    "讲义的编排规则如表9所示。系统以保留的课件关键帧为章，标题取该页首行；每章包含课件原文、老师原话与关键帧。"
    "老师语句按与页面时间重叠最大者归章，不与任何课件页重叠的口播单独列为“衔接与补充口播”，避免内容丢失。"
    "书末配套自测只取本题库中该视频、有答案且对应本视频课件页的题目，不放入无答案题；自测仅给题面与时间提示，不给答案。"
    "展示层仅去除纯页码与孤立0/1 token，ASR原句保留识别结果，可能包含错字，并在声明中明确“以原片为准”。"
    "讲义支持HTML、Word与Markdown三种导出：HTML内嵌关键帧并带打印样式，可直接打印为PDF；Word内嵌图片；Markdown便于二次整理。"
)
table(
    ["环节", "规则", "结果 / 接口"],
    [
        ["章节编排", "以课件关键帧（OCR页）为章，标题取首行；每章时间范围[start,end)；ASR句按与页时间重叠最大者归章；不重叠者入“衔接与补充口播”", "每视频N章（demo4章、主片14章）；目录含章号、标题与时间"],
        ["课件原文", "OCR行仅做展示层去噪，不改写词句；索引原文保持不变", "每章“课件原文（OCR）”"],
        ["老师原话", "ASR原句保留识别原文，附起止时间；同页按时间排序", "每章“老师原话（ASR）”与时间戳"],
        ["关键帧", "内嵌该页真实关键帧；HTML以base64自包含，Word直接嵌图", "HTML/Word中的课件画面"],
        ["配套自测", "只取本视频、有答案且对应本视频课件页的题；无答案题不放入；只给题面与时间提示", "书末“配套自测”（demo6道、主片12道）"],
        ["导出", "HTML（自包含、可打印）/ Word / Markdown；文件名带视频名，附件下载", "GET /api/videos/{id}/handout/download?format=html|md|docx"],
        ["追溯与安全", "随书给出视频ID、版本、config_hash与时间；内容转义；图片只读已登记关键帧", "GET /api/videos/{id}/handout；页面/handout/{id}"],
    ],
    [2.5, 9.1, 4.8],
    "抽取式配套讲义的编排规则与导出格式",
    font_size=8.3,
    note_text="注：demo讲义HTML约471.5KB、Word约298.0KB、Markdown约3.6KB；主片讲义HTML约2.06MB、Word约1.30MB、Markdown约22.9KB。文件大小随关键帧数量变化。",
)
figure(FIG / "ui_handout.png", "配套讲义页面：目录、章节页与课件原文", width=14.8,
       note_text="注：演示样片生成4章、4个关键帧与6道配套自测；HTML/Word/Markdown三种格式均可下载，HTML文件自包含关键帧。 ")
para(
    "从信息组织角度看，讲义并非把ASR与OCR简单拼接。OCR页提供章节边界与视觉结构，ASR提供解释与口语线索，关键帧提供可核对的画面，"
    "题库中的自测把章节与已有评测题连接起来。由于所有内容都来自同一视频索引，讲义中的每一段原文、每一个时间范围都可以回到证据工作台核对；"
    "这使它适合作为“可打印的复习底稿”，而不被表述为教师官方教材。"
)

h("4.5知识点闯关与题目生成", 2)
para(
    "AI助教的默认入口是知识点闯关。系统先从每章课件原文中筛出最多4条有用文本作为知识点；若该章没有可用OCR行，则改用不超过2条ASR语句。"
    "随后以规则模板生成基础题：概念定义匹配题从原文中识别“术语—定义”结构，从其他章节的候选定义中构造干扰项；"
    "判断题将原句中的否定、数字或方向改错，要求判断“这句话对吗”；原文识别题在缺少定义结构时，从其他章节抽取候选句，询问哪一句出自本章课件。"
    "每章最多生成2道基础题：优先概念定义题，再补充一道判断题；若没有概念定义题，则以原文识别题替代。每道题都带有题干、选项、正确答案、"
    "逐字依据、时间范围与解析，题干、选项与依据均可回查课件原文。演示样片4章共得到13个知识点与8道基础题；题面不调用生成模型。"
)
table(
    ["模板", "触发条件", "选项构造", "答案与依据"],
    [
        ["概念定义匹配", "知识点中存在可识别的“术语—定义”结构，且可构造至少3个干扰项", "正确项为本章定义；干扰项优先取自其他章节的定义或OCR行", "正确项下标；依据为本章原句；解析给出原文"],
        ["判断题", "每章均尝试；优先使用未被定义题占用的知识点", "将原句中的否定、数字或方向改错作为题干，选项为“对/不对”", "错误版答案为“不对”，无法改错时为“对”；依据为正确原句"],
        ["原文识别", "本章没有概念定义题，且其他章节可提供至少3个候选句", "正确项为本章原句，干扰项取自其他章节", "正确项下标；依据为本章原句"],
    ],
    [2.6, 5.0, 5.1, 3.8],
    "基础题的三种规则模板与依据约束",
    font_size=8.4,
    note_text="注：题干、选项、答案与依据均由确定性规则生成；解析中给出原文；每章最多2道基础题，不足2道时不补造。",
)
figure(FIG / "ui_quiz.png", "知识点闯关：先看知识点，再回答基础题", width=15.0,
       note_text="注：演示样片共4章、13个知识点、8道基础题；一轮全对才过关并解锁下一章，答错先展示原文依据并可回原片核对。 ")
para(
    "闯关规则将“掌握”操作化为一次全对：每章先展示2至4个知识点，再依次回答基础题；答错时立即展示该题原文依据并允许重练，"
    "整轮未全对则不保存进度；一轮全部答对后过关并解锁下一章。进度保存在浏览器本地存储中，刷新后可继续。"
    "基础题决定是否过关；每章过关后可选择做1道进阶题，进阶题不计入过关，其生成与校验规则见4.7节。"
)

h("4.6学习计划与五角色评议", 2)
para(
    "学习计划以讲义的章为基本单位，将章分配到学习日，并在最忙的一天检查预算。设第i章时长为d_i分钟，OCR行数为l_i，ASR条数为s_i，"
    "则阅读量与章节预计用时分别按式（5）与式（6）估算，其中阅读量下限为1.5，章节预计用时下限为3分钟。"
)
formula("read_i=max(1.5,0.35·l_i+0.22·s_i)", "5")
formula("est_i=max(3,round(0.7·d_i+read_i))", "6")
para(
    "当计划天数为D、章数为N时，学习日数为min(D,N)；章按连续顺序尽可能均衡地分到各学习日。若D>N，多余天数转为复盘与自测日，"
    "复盘日时长取max(10,min(每日分钟数,round(学习日总时长/学习日数)))。总预算为D×每日分钟数，计划总用时为各日用时之和；"
    "系统以“最忙一天是否超出每日分钟数”判定计划是否偏紧，而不是只看总预算是否足够。"
    "自测题归章优先使用题目的标注页与章节的对应关系；若缺少标注页，则按题目时间提示与章节区间的最大重叠归章，"
    "每道题在学习日只归入一个章节；复盘日可以再次列出全部自测用于复习，但不改变章节归属。该规则避免了学习日重复安排同一道题。"
)
table(
    ["角色", "参与模式", "职责", "输出与判定"],
    [
        ["检索员", "问一句", "在所选视频或全部已就绪视频中检索候选证据", "证据候选；证据充分、仅弱证据或未找到"],
        ["课程助教", "问一句、学习计划", "围绕证据起草回答或指出内容重点；只摘录，不生成新结论", "带引号的原文；弱证据只给线索，无证据拒答"],
        ["事实核查员", "问一句、学习计划", "核对引用与时间；同学回答存在时计算原文覆盖、时间/页码引用、证据外术语与未覆盖要点", "通过、部分支持、证据不足或无法核对"],
        ["学习规划师", "问一句、学习计划", "给出下一步章节与时间；计划模式把章分到每天", "学习建议、日程、自测分配"],
        ["督学教练", "学习计划", "给出阅读、复述、回看与自测的执行顺序和复盘提醒", "读讲义→回看原片→合上复述→配套自测"],
        ["评议主席", "问一句、学习计划", "汇总各角色意见，按从严规则裁定并写出共识与保留意见", "最终verdict、共识与保留意见"],
    ],
    [2.1, 2.5, 7.4, 4.4],
    "AI助教中的规则角色、职责与输出",
    font_size=8.3,
    note_text="注：两个模式共用课程助教、事实核查员与评议主席；问一句使用检索员与学习规划师，计划模式使用督学教练。角色由确定性规则和检索证据驱动，可离线运行。",
)
para(
    "问一句与计划共用同一套“只给依据、不编答案”的边界。问一句在证据充分时只摘录原文并给出回看入口；仅有弱证据时降级为线索；没有证据时拒答。"
    "当用户附上同学回答时，事实核查员按字符二元组覆盖率、是否引用时间或页码、是否出现证据外术语以及未覆盖的证据句给出评议，"
    "结果为证据支持、部分支持、证据不足或无法核对；这是可解释的启发式评议，不等同于语义级评分。"
    "学习计划为每章给出讲义章节、原片时段、阅读与复述动作以及本章自测，并在计划摘要中明确“不是教师官方安排”，避免被误解为考试范围预测。"
    "图8为7天、每天30分钟计划的真实页面。"
)
figure(SHOT / "real-assistant-plan.png", "学习计划：7天、每天30分钟，按章分配并给出复盘与自测", width=15.0,
       note_text="注：页面显示“时间刚好”；若某一天超出预算，评议主席会给出“时间偏紧·建议加时”，并在摘要中指出具体日期与超出分钟数。 ")

h("4.7外接API进阶题与依据校验", 2)
para(
    "每章基础题过关后，系统允许生成1道进阶题。进阶题通过OpenAI兼容接口调用外部模型，默认使用DeepSeek的deepseek-chat；"
    "请求要求模型只依据本章知识点出一道四选一应用题，并逐字引用其中一条知识点作为依据。服务端在返回后执行结构与依据校验，"
    "不合格时重试一次，仍不合格则返回可读错误；进阶题标注模型与来源章节，作答后给出解析与依据，不计入过关。"
    "在演示样片的4章上，进阶题实际调用耗时约1至2秒。"
)
table(
    ["校验对象", "规则", "不合格时的处理"],
    [
        ["题面", "非空；题干不得内嵌选项；不得出现“根据视频”之外的提示性选项文本", "重试一次；仍不合格则报错"],
        ["选项", "恰好4项且互不相同；选项内不得含问号或“不，”“其实”等自我更正式推理", "拒绝该次输出并重试"],
        ["答案下标", "为0至3的整数；单选；与选项数量一致", "拒绝该次输出并重试"],
        ["依据", "必须逐字来自本章知识点，不得自行改写、拼接或引用编号", "拒绝该次输出并重试"],
        ["解析", "非空，围绕正确选项与依据解释，不得引入外部事实", "拒绝该次输出并重试"],
        ["网络与鉴权", "缺少Key时不发起网络请求；401/403、429、超时与其他错误映射为可读提示", "只影响进阶题；基础闯关与其他本地功能不受影响"],
    ],
    [2.2, 9.7, 4.5],
    "外接API进阶题的服务端校验规则与失败处理",
    font_size=8.4,
    note_text="注：API Key只从项目根目录.env读取，不写入config.json；请求时只发送本章知识点文本，视频与音频保留在本机。",
)
para(
    "该设计在灵活性与证据边界之间做了明确取舍。与让模型自由回答相比，进阶题只承担“在已学知识点上做迁移练习”的功能，"
    "并以逐字依据、选项校验和不计入过关三项约束降低生成偏差；与完全不用生成模型相比，它保留了更自然的情境化题目。"
    "服务端不把视频、音频或用户作答记录发送给外接API，请求仅包含本章知识点文本、题目约束与输出格式要求；未配置Key、断网或额度不足时，基础闯关照常进行。"
)

h("4.8评测协议与指标", 2)
para(
    "检索评测采用开发集、冻结测试与真实素材外测三部分。开发集用于选择四模式阈值；冻结测试在独立主题的视频上进行，"
    "冻结后只运行一次；真实素材外测使用公开课节选，单独记账，不参与阈值选择，也不计入54题主指标。"
    "对每个模式，候选阈值取开发题首条最终分的去重值，并增加“略高于最大值”的一档；目标函数为正例通过比例与无答案拦截比例的算术平均，"
    "同分时取较高阈值。阈值、题目哈希与流水线配置写入校准文件，并绑定config_hash；只有在在线索引的配置哈希与校准文件一致时才应用阈值。"
    "表13给出开发集校准结果。"
)
table(
    ["模式", "选定阈值", "目标值", "正例通过（首条命中且过阈）", "无答案拦截"],
    [
        ["关键词", "0.090909", "0.8889", "14/18（77.8%）", "6/6（100%）"],
        ["仅语音", "0.626074", "0.7500", "9/18（50.0%）", "6/6（100%）"],
        ["仅画面", "0.460282", "0.8056", "11/18（61.1%）", "6/6（100%）"],
        ["语音+画面", "0.482824", "0.9167", "15/18（83.3%）", "6/6（100%）"],
    ],
    [2.4, 2.5, 2.1, 6.1, 3.3],
    "开发集阈值校准结果（24题：正例18、无答案6）",
    font_size=8.6,
    align_center_cols=[1, 2, 3, 4],
    note_text="注：目标值=（正例通过比例+无答案拦截比例）/2；config_hash=9381f982d2a9bddb（pipeline_version=1.1）。在线检索仅当配置哈希一致时应用阈值。",
)
para(
    "检索指标定义如下。设正例题集为P、无答案题集为A，rank(q)为首条落在标注区间内的证据排序位置（未命中记为∞），则Hit@1、Hit@3分别为rank≤1与rank≤3的正例比例；"
    "无答案误报率为无答案题中返回“证据充分”的比例；正例拒答率为正例中返回弱证据或空结果的比例；MRR@3为rank≤3时1/rank的均值，否则记0。"
    "首条定位误差为命中正例中首条锚点与目标区间的距离，未命中不计入中位数。延迟先热身一遍，再对每题重复3次取中位，报告样本中位数与P95；"
    "延迟不含视频解析与首次模型加载。Hit@1的95%置信区间采用Wilson方法，配对比较采用双侧McNemar精确检验；oracle为“语音或画面单路取优”的诊断上界，"
    "仅用于分析单路上限，不作为可实现成绩。"
)


# ================================================================ 5 系统实现
h("5系统实现", 1)
h("5.1技术栈与运行环境", 2)
para(
    "系统在Windows 11 x64、16GB内存的单台笔记本上开发与验收，运行与演示不需要GPU。后端采用FastAPI、Uvicorn、Pydantic与SQLite；"
    "前端采用Vue3.5、TypeScript5.9与Vite7.3；语音、OCR与向量模型分别在CPU上通过CTranslate2、ONNX Runtime与PyTorch加载。"
    "三个模型只做预训练推理，未在本项目中重训或微调。表14列出实际使用的技术栈与版本。"
)
table(
    ["类别", "实际配置 / 版本", "用途与说明"],
    [
        ["运行环境", "Windows 11 x64；Python 3.12.9；Node 24.21；16GB内存；CPU推理", "开发、验收与演示环境；安装依赖与首次下载模型需联网，运行期核心功能可离线"],
        ["后端", "FastAPI 0.168.4；Uvicorn；Pydantic；SQLite；PyAV 19.1.0；NumPy", "17个HTTP接口、Range媒体流、持久化、解码与向量运算；默认监听127.0.0.1:8000"],
        ["前端", "Vue 3.5.48；Vue Router 4.6.5；Vite 7.3.8；TypeScript 5.9.3", "五页面、原生video元素与Range播放、图表与交互；构建产物由FastAPI同源托管"],
        ["模型推理", "faster-whisper 1.2.1（CTranslate2）；rapidocr-onnxruntime 1.4.4；sentence-transformers（PyTorch）", "Whisper-small、RapidOCR、BGE-small-zh；CPU推理；离线运行；模型修订号记录在models/models.json"],
        ["测试与文档", "pytest 9.2.0；httpx；python-docx；python-pptx；matplotlib；Pillow；imageio-ffmpeg", "单元测试、接口与浏览器验证、文档/图表构建、自制样片生成；样片语音由edge-tts合成，运行时不需要"],
    ],
    [2.2, 7.4, 6.8],
    "技术栈、运行环境与用途",
    font_size=8.4,
)
para(
    "项目开发使用AI编程助手辅助代码生成、测试编写与文档排版；研究问题、系统方案、数据标注、结果判定与最终提交由项目组负责。"
    "文中涉及的检索指标、学习功能数据与工程测试结论均从reports/下的实际运行产物或测试输出复核，未以手工改数替代程序计算。"
)

h("5.2服务端与数据持久化", 2)
para(
    "后端共有28个Python文件、6,084行代码，核心由ServiceContainer统一装配上传、队列、处理管线、检索、讲义、闯关、助教与评测等模块。"
    "表15按接口组给出17个HTTP路由的划分；其中11个基础接口覆盖健康检查、视频导入与查询、任务、媒体、时间轴、关键帧、检索与实验结果，"
    "6个学习接口覆盖讲义读取与下载、知识点闯关、进阶题生成、问一句与学习计划。网页与离线评测脚本共用同一个SearchService，"
    "因此界面显示的分数、证据卡与评测报告中的结果具有同一计算口径。"
)
table(
    ["接口组", "数量", "主要路由", "用途"],
    [
        ["基础接口", "11", "GET /api/health；POST/GET /api/videos；GET /api/videos/{id}；GET /api/jobs/{id}；POST /api/videos/{id}/retry；GET /api/videos/{id}/media；GET /api/videos/{id}/timeline；GET /api/videos/{id}/frames/{frame}；POST /api/videos/{id}/search；GET /api/experiments/latest", "健康检查、视频导入与状态、Range播放、时间轴与关键帧、四模式检索、冻结实验报告"],
        ["学习接口", "6", "GET /api/videos/{id}/handout；GET /api/videos/{id}/handout/download；GET /api/videos/{id}/practice；POST /api/videos/{id}/practice/extension；POST /api/assistant/qa；POST /api/assistant/plan", "配套讲义与三格式下载、知识点闯关与进阶题、问一句/同学回答评议、学习计划"],
        ["合计", "17", "—", "单进程FastAPI；统一错误体与中文可读信息"],
    ],
    [2.0, 1.1, 9.7, 3.6],
    "HTTP接口分组与主要路由",
    font_size=7.8,
    header_size=8.2,
    align_center_cols=[1],
    note_text="注：学习接口与基础接口使用同一服务容器与数据访问层；不存在独立的学习数据副本。",
)
para(
    "持久化采用“SQLite元数据+版本目录产物”的两层结构。SQLite保存视频、任务、版本、证据单元、关键帧与时间窗六张表；"
    "data/videos/{video_id}/{rev}/保存ASR、OCR、关键帧、合并单元、时间窗、向量、清单与错误信息。每次上传按文件SHA-256去重："
    "处理中返回原任务，已就绪且配置一致返回缓存命中，失败或中断的任务指向重试；配置变化时新建版本，旧版本在新版本发布前仍可读取。"
    "任务状态为queued→processing→ready/failed/interrupted；服务启动时将未完成的processing转为interrupted、queued重新入队。"
    "重试复用同版本中已完成的阶段；只有清单、行数与ID校验全部通过，才在单个SQLite事务中切换active_rev并置为ready。表16列出主要存储对象。"
)
table(
    ["对象", "保存内容", "作用"],
    [
        ["videos", "视频ID、显示名、SHA-256、时长、源文件路径、active_rev、创建时间", "视频库与去重索引"],
        ["jobs", "任务ID、video_id、rev、状态、阶段、耗时、错误码与信息、warnings、config_hash", "进度、失败恢复与重试"],
        ["revisions", "(video_id, rev)、config_hash、manifest索引、可用通道与创建时间", "版本化索引与配置绑定"],
        ["units", "(video_id, rev, unit_id)、kind（asr/ocr）、起止时间、text、norm_text、frame_id", "统一证据单元；检索与讲义共用"],
        ["frames", "(video_id, rev, frame_id)、pts_ms、end_ms、图像路径、OCR行与置信度", "关键帧与画面页"],
        ["windows", "(video_id, rev, window_id)、起止时间、窗内ASR/OCR单元与分数", "时间窗检索与证据卡"],
        ["版本目录", "probe/asr/ocr/frames/units/windows/vectors/manifest/error", "离线复算、失败诊断与可追溯产物"],
    ],
    [2.0, 9.5, 4.9],
    "SQLite数据表与版本目录产物",
    font_size=8.3,
)

h("5.3前端交互与可靠性", 2)
para(
    "前端由23个源文件、16,347行代码组成，采用Vue3与TypeScript，不引入UI组件库，图标为内联SVG，字体使用本机Noto Sans SC与思源宋体，"
    "无外部字体、CDN或图片请求。图9为视频库页面：每张卡片使用真实首帧封面、标题、时长与“语音/画面”通道标记；"
    "上传与解析过程由服务端状态驱动，显示真实阶段与已用时间，不伪造百分比。图10为实验报告页：上方是运行信息、阈值、四模式主表，"
    "下方可展开分题型矩阵与120条逐题明细，失败行以红色标记，并可带原问题与模式回到工作台。"
)
figure(FIG / "ui_library.png", "视频库：真实首帧封面、时长与语音/画面通道", width=15.0,
       note_text="注：页面展示4段自制样片与1段公开课节选；卡片上的通道标记表示该视频的ASR与OCR证据是否可用。")
figure(FIG / "ui_experiments.png", "实验报告页：冻结测试运行信息、阈值与四模式主表", width=15.0,
       note_text="注：实验报告只读reports/中的真实结果；逐题明细共120行（30题×4模式），可按模式、题型与失败状态筛选。 ")
para(
    "交互可靠性围绕“可核对”展开。检索请求使用AbortController与请求序号丢弃过期响应；中文输入法组词期间的Enter不触发提交；"
    "播放器只在用户点击证据卡或“回到原片”时写入currentTime，timeupdate只负责高亮当前字幕，不反向跳转；"
    "seeked后读回位置，若误差超过1秒则校正一次。证据卡用墨色描边与“已选中”文字双编码选中态；弱证据有独立说明条；"
    "无结果时给出换说法或换模式的入口。上传失败、模型未就绪、服务未连接等状态均有可读说明与操作入口。"
    "表17概括了主要交互与异常处理。"
)
table(
    ["场景", "处理方式", "目的"],
    [
        ["连续快速提问", "AbortController＋请求序号；仅接受最新请求的结果", "避免旧结果覆盖新查询"],
        ["中文输入法组词", "检测composition事件，组词期间不提交", "避免误触发检索"],
        ["点击证据/回原片", "写currentTime；seeked后读回并校验≤1秒；必要时校正一次", "保证定位准确"],
        ["播放进度更新", "timeupdate只更新高亮，不写currentTime", "避免与用户操作冲突"],
        ["OCR过长或含0/1噪声", "展示层tidy；同窗画面默认3行可展开；索引与原文不变", "降低阅读负担且不改变指标"],
        ["失败与空结果", "失败显示原因与重试；空结果给换说法/换模式入口；弱证据说明", "不把系统状态隐藏为空白页"],
    ],
    [2.6, 9.4, 4.4],
    "前端主要交互与异常处理",
    font_size=8.4,
)
para(
    "前端交互通过vue-tsc类型检查、vite build构建与verify:dist检查；浏览器端真实后端套件26/26、mock套件28/28，"
    "覆盖定位、关键帧加载、输入法防误触、过期响应、空结果、筛选与查看视频、上传重试等场景；最新走查无console.error。"
    "窄屏下布局转为纵排，390像素设备视口无横向溢出。"
)

h("5.4安全、隐私与密钥管理", 2)
para(
    "系统的安全边界首先由运行方式决定：服务默认只监听回环地址127.0.0.1，不设公网入口与账号体系；视频、索引、关键帧与评测结果全部保存在本机。"
    "输入校验与资源保护覆盖上传格式、容器可解码性、文件大小、时长与文件名净化；媒体接口只按字节范围读取已登记的视频；"
    "关键帧接口只接受已登记的frame_id，并校验解析后的路径位于该版本frames目录内。所有HTML/Word/Markdown导出内容对文本进行转义，"
    "图片仅读取已登记关键帧。"
)
table(
    ["风险", "控制措施", "验证 / 说明"],
    [
        ["不可信上传", "仅接受可解码的H.264+AAC MP4；限制1GiB与60分钟；净化文件名；拒绝非法扩展与损坏容器", "超限返回413；格式不符返回415；失败可重试"],
        ["路径穿越 / 越权读帧", "frame_id白名单；相对路径必须以frames/开头且不含“..”；解析后必须位于版本frames目录", "非法路径返回404；见routes.py"],
        ["脚本注入 / 导出内容", "前端文本转义；HTML/Word导出对OCR与ASR文本转义；下载内容不作为可执行模板渲染", "配套讲义三格式导出测试覆盖"],
        ["密钥泄漏", "API Key只从本地.env读取；config.json仅保存provider/base_url/model/api_key_env/max_tokens/timeout_s；.env被gitignore忽略且不进源码包", "源码与ZIP密钥扫描为0命中；仓库不含.env"],
        ["视频与音频外传", "只有进阶题按需发送本章知识点文本；不发送视频、音频或整门课程；核心检索、讲义、基础题与计划不访问外网", "进阶题请求内容检查；其他模块离线运行"],
        ["真实素材再分发", "公开课节选仅用于本机外部抽测，不随源码ZIP、GitHub或公开页面分发", "源码包仅含自制样片；真实片段留在本机data/"],
    ],
    [2.7, 8.1, 5.6],
    "安全、隐私与密钥控制",
    font_size=8.2,
)
para(
    "需要说明的是，本系统是单机课程项目，不等同于带账号、权限、审计与抗并发攻击的多用户生产系统。若用于多人或公网环境，"
    "还需增加身份认证、访问控制、上传沙箱、速率限制与审计日志；当前结论只覆盖本机、受控输入与课程演示场景。"
)

h("5.5团队分工与完成方式", 2)
para(
    "项目由四名成员协作完成，工作包覆盖需求与评测、语音与画面管线、索引与接口、配套讲义与“排个计划”功能实现、前端与学习页面、测试与交付。"
    "表19给出成员的主要工作与交付物；成员姓名为占位，提交前由项目组补全真实姓名与学号。"
    "四名成员共同核对实验数字与演示路径，所有报告数字均能追溯到reports/下的产物。"
)
table(
    ["成员", "主要工作", "主要交付物"],
    [
        ["成员A（组长）", "总体方案、检索与评测主线、配套讲义与“排个计划”功能实现、真实素材外测、统计复核、文档统稿与答辩", "检索与评测脚本、配套讲义与“排个计划”服务端实现、校准与冻结结果、真实外测报告、项目文档"],
        ["成员B", "语音与画面证据管线、抽帧判页、时间对齐、样片与题库、真实素材整理", "ASR/OCR/对齐/管线实现、4段自制样片、54题与24题题库"],
        ["成员C", "五页面与学习页面前端、播放器与证据联动、证据卡、实验报告、浏览器回归", "Vue3前端、配套讲义与AI助教页面、E2E报告、界面截图"],
        ["成员D", "测试与验收、系统运行说明、一键演示、材料清单与数字一致性复核", "pytest/e2e/doctor记录、运行说明、启动脚本、交付材料"],
    ],
    [2.2, 8.2, 6.0],
    "团队成员的主要工作与交付物",
    font_size=8.6,
    note_text="注：成员A为组长/项目负责人；姓名、学号待补。详细任务与个人贡献见《小组任务分工表》与四份《个人贡献说明》。",
)


# ================================================================ 6 实验与结果
h("6实验与结果", 1)
h("6.1实验设置与数据", 2)
para(
    "受控实验使用4段自制教学样片与1段真实公开课节选。样片均为自绘幻灯片与edge-tts合成中文语音，包含demo（90秒，开发与演示）、"
    "lecture_main（12分37秒，开发与长视频）、blind_test（8分56秒，冻结测试）与new_demo（40秒，上传验收）。"
    "真实素材为李宏毅《机器学习/深度学习》CNN第9讲07:30–17:30的10分钟节选（960×720、H.264/AAC、12.18MB），"
    "仅在本机用于外部抽测，不随源码ZIP或GitHub分发。表20给出数据划分与用途。"
)
table(
    ["划分", "视频", "题量", "题型构成", "用途"],
    [
        ["开发集", "demo（8题）+ lecture_main（16题）", "24：正例18 + 无答案6", "原词4 / 改述5 / 仅画面5 / 两路4 / 无答案6", "只用于阈值校准与误差诊断"],
        ["冻结测试", "blind_test（独立主题：NLP文本表示与注意力）", "30：正例24 + 无答案6", "五类各6题", "冻结后只运行一次，run_id=test_frozen_v1"],
        ["真实素材外测", "公开课节选（李宏毅CNN 07:30–17:30）", "24：正例18 + 无答案6", "原词4 / 改述5 / 仅画面5 / 两路4 / 无答案6", "项目组事后标注；另记，不参与调参、不计入主指标"],
    ],
    [2.3, 5.6, 3.1, 3.7, 2.6],
    "开发集、冻结测试与真实素材外测的划分",
    font_size=8.2,
    note_text="注：dev与test使用不同视频、不同主题；blind_test的30题在冻结前未用于阈值或参数选择；真实外测由项目组依据幻灯片与ASR事后标注，非独立盲标。",
)
para(
    "主测试题库共54题，按五类题型划分：原词题要求问题包含口播或画面原句/原词；改述题用近义表达复述口播内容；仅画面题的关键词只出现在课件中、不在ASR转写中；"
    "两路上下文题需要口播提供语义、画面提供术语或公式；无答案题在视频中不存在答案。题面在冻结后未修改。另有24道真实素材外测题，题型构成与主测试相近，但视频、主题与标注时点不同。"
    "题型与题量分布见表21。"
)
table(
    ["题型", "定义", "开发集", "冻结测试", "真实外测"],
    [
        ["原词", "问题含口播或画面原句/原词，期望逐字或近逐字命中", "4", "6", "4"],
        ["改述", "用近义表达复述口播内容，不共享原词", "5", "6", "5"],
        ["仅画面", "关键词只在课件中、不在ASR转写中", "5", "6", "5"],
        ["两路上下文", "口播给语义、画面给术语或公式，需要结合两路", "4", "6", "4"],
        ["无答案", "视频中不存在答案的校园/生活问题", "6", "6", "6"],
        ["合计", "—", "24", "30", "24"],
    ],
    [2.3, 8.3, 2.0, 2.0, 2.0],
    "五类题型的定义与题量分布",
    font_size=8.5,
    align_center_cols=[2, 3, 4],
    note_text="注：主测试54题=开发集24题+冻结测试30题；真实外测24题为另账。仅画面题在冻结测试与真实外测中均含关键词核对记录。",
)
para(
    "标注核查由脚本与人工共同完成。question_audit逐题给出目标区间内的ASR/OCR文本、四模式诊断与判据；核查确认11道仅画面题的关键词均未出现在ASR转写中，"
    "其中10道的全部关键词在目标页OCR中逐字出现；bt14的公式项√d_k被OCR写成√d k，其余词项命中。"
    "5道原词题因ASR同音或近音错字未逐字出现（如“过拟合→过你何”“正则化→政策化”），二元组覆盖率为0.67–0.93，题面未修改并保留为失败分析样例。"
    "实验在开发集上选择阈值、在冻结测试上一次性报告；真实外测使用独立run_id与--no-latest参数，保证实验报告页仍指向test_frozen_v1。检索延迟在模型与索引热身之后测量，"
    "每题重复3次取中位；解析耗时与检索延迟分开报告。"
)

h("6.2受控检索评测", 2)
para(
    "冻结测试的主结果如表22与图11所示。语音+画面融合的Hit@1为83.3%、Hit@3为100%，无答案误报0/6，正例拒答1/24（4.2%），首条定位误差中位数0毫秒，"
    "检索延迟中位数37毫秒、P95为40.6毫秒。关键词基线达到Hit@1 75.0%、Hit@3 95.8%，说明本任务中原词复现所占比例不低；"
    "仅语音的Hit@1为70.8%，仅画面为79.2%。在24道正例上，约1题对应4.2个百分点；四模式Hit@1的Wilson 95%置信区间宽度较大且相互重叠"
    "（关键词55.1–88.0%、仅语音50.8–85.1%、仅画面59.5–90.8%、融合64.1–93.3%），因此本文只把模式差异作为趋势，不据此宣称统计显著。"
)
table(
    ["模式", "Hit@1", "Hit@3", "无答案误报", "正例拒答", "首条误差中位", "延迟中位 / P95", "样本（正例/无答案）"],
    [
        ["关键词", "75.0%", "95.8%", "0.0%", "16.7%", "0毫秒", "6 / 8.0毫秒", "24 / 6"],
        ["仅语音", "70.8%", "87.5%", "0.0%", "41.7%", "0毫秒", "36 / 39.1毫秒", "24 / 6"],
        ["仅画面", "79.2%", "95.8%", "0.0%", "8.3%", "0毫秒", "36 / 39.6毫秒", "24 / 6"],
        ["语音+画面", "83.3%", "100.0%", "0.0%", "4.2%", "0毫秒", "37 / 40.6毫秒", "24 / 6"],
    ],
    [2.2, 1.6, 1.6, 1.8, 1.7, 2.1, 2.6, 3.0],
    "冻结测试主结果（run_id=test_frozen_v1）",
    font_size=8.3,
    align_center_cols=[1, 2, 3, 4, 5, 6, 7],
    note_text="注：config_hash=9381f982d2a9bddb；延迟为检索服务端耗时，先热身再每题3次取中位，不含解析与首次模型加载。MRR@3、oracle与配对检验见附录B表33。",
)
figure(FIG / "rep5_frozen_results.png", "冻结测试四种模式的Hit@1与Hit@3（n=24正例）", width=14.0,
       note_text="注：横轴为命中率；标注数字为百分比；24道正例上1题约4.2个百分点。")
para(
    "分题型结果揭示了融合的收益与代价（表23、图12）。仅画面题上，仅语音Hit@1只有16.7%，仅画面达到100%，融合为83.3%，"
    "这是课件画面提供独立证据的直接体现；两路上下文题上融合达到100%，高于任一单路。原词题上关键词与仅语音均为100%，融合为83.3%；"
    "改述题上仅画面83.3%高于融合66.7%。后两项差异说明，固定的0.8/0.2权重并不保证每题最优：当口播受到改述或ASR错字影响时，"
    "仅语音的高分会把融合结果拉向错误候选。四模式在无答案题上均未产生“证据充分”判定的误报。"
)
table(
    ["模式", "原词", "改述", "仅画面", "两路上下文", "无答案误报"],
    [
        ["关键词", "100.0", "66.7", "66.7", "66.7", "0.0"],
        ["仅语音", "100.0", "66.7", "16.7", "100.0", "0.0"],
        ["仅画面", "50.0", "83.3", "100.0", "83.3", "0.0"],
        ["语音+画面", "83.3", "66.7", "83.3", "100.0", "0.0"],
    ],
    [2.2, 2.0, 2.0, 2.0, 2.4, 2.4],
    "分题型Hit@1（%）与无答案误报率（每题型6题）",
    font_size=8.6,
    align_center_cols=[1, 2, 3, 4, 5],
    note_text="注：前四列为Hit@1（%），最后一列为无答案误报率（%）；每格分母为6题，单格差异对应约16.7个百分点，不宜过度解读。",
)
figure(FIG / "rep6_type_heatmap.png", "分题型Hit@1热图（每题型6题）", width=14.0,
       note_text="注：颜色越深表示Hit@1越高；无答案误报率均为0%。")
para(
    "阈值敏感性检验用于判断结论是否依赖某个偶然阈值（表24）。融合在0.433至0.533区间内结果完全稳定：首条命中且过阈20/24，过阈但首条错3道，"
    "弱证据或空1道，无答案误报0/6；阈值降到0.383时，无答案误报升至3/6；升到0.583时，正确接受降至18/24。"
    "仅语音阈值从0.6261降到0.5761，可把“首条命中且过阈”从13/24提高到16/24，弱或空从10降到6，且无答案误报仍为0/6；"
    "关键词阈值降低0.05可把17/24提高到18/24，但开始出现1/6误报。上述敏感性分析均为事后诊断，不用于修改冻结阈值；"
    "它表明开发集选出的仅语音阈值在测试集上偏保守，而融合阈值处于相对稳定的区间。"
)
table(
    ["融合阈值", "首条命中且过阈", "过阈但首条错", "弱证据/空", "无答案误报"],
    [
        ["0.383", "20/24", "4", "0", "3/6"],
        ["0.433–0.533", "20/24", "3", "1", "0/6"],
        ["0.4828（选定）", "20/24", "3", "1", "0/6"],
        ["0.583", "18/24", "2", "4", "0/6"],
    ],
    [3.2, 3.8, 3.1, 2.8, 3.1],
    "融合阈值敏感性（基于同一份冻结预测重算）",
    font_size=8.6,
    align_center_cols=[0, 1, 2, 3, 4],
    note_text="注：该表只用于诊断，不改变表13选定的阈值；仅语音与关键词的敏感性见正文。",
)
para(
    "附录B表33给出补充统计。MRR@3由高到低为融合0.910、仅画面0.868、关键词0.833、仅语音0.785；oracle上界（语音或画面取优）达到24/24，"
    "融合为20/24，差4题（16.7个百分点），说明单路证据并不弱，瓶颈更在融合与排序；McNemar精确检验中，融合对关键词、仅语音、仅画面的差异均不显著"
    "（p=0.625、0.375、1.000）。相似度最终分达到阈值时，融合首条正确20/23（87.0%）、关键词17/20（85.0%）、仅画面18/22（81.8%）、仅语音13/14（92.9%）；"
    "仅语音的拒答率更高，属于更保守的策略。上述结果表明：证据充分状态只表示证据强度超过阈值，不能等同于首条必然正确，这一边界在界面与报告中均明确呈现。"
)

h("6.3真实素材外部抽测", 2)
para(
    "受控样片均使用自绘白底课件与合成语音，存在只在合成数据上有效的风险。为检验真实录像上的可用性，项目组选取一段10分钟公开课节选，"
    "在运行检索前依据幻灯片与ASR文本完成24题标注（18正例+6无答案），随后只运行一次四模式评测（run_id=real_ext_v1）。"
    "该外测使用与冻结测试相同的SearchService、config_hash与冻结阈值，不参与阈值、权重或采样参数选择；评测脚本通过--no-latest参数避免覆盖正式报告，"
    "实验报告页仍指向test_frozen_v1。表25给出结果。"
)
table(
    ["模式", "Hit@1", "Hit@3", "MRR@3", "无答案误报", "正例拒答", "延迟中位 / P95"],
    [
        ["关键词", "33.3%", "44.4%", "0.389", "0.0%", "0.0%", "6 / 7.0毫秒"],
        ["仅语音", "61.1%", "72.2%", "0.657", "0.0%", "27.8%", "21 / 25.9毫秒"],
        ["仅画面", "55.6%", "77.8%", "0.648", "0.0%", "11.1%", "21 / 26.9毫秒"],
        ["语音+画面", "83.3%", "94.4%", "0.880", "0.0%", "0.0%", "19 / 23.0毫秒"],
    ],
    [2.2, 1.7, 1.7, 1.7, 2.0, 1.9, 3.6],
    "真实公开课外部抽测结果（real_ext_v1，24题=18正例+6无答案）",
    font_size=8.4,
    align_center_cols=[1, 2, 3, 4, 5, 6],
    note_text="注：项目组事后标注，非独立盲标；不参与调参，不计入54题冻结测试主指标；run_id=real_ext_v1。",
)
para(
    "在真实素材上，融合仍是四模式中最高：Hit@1为83.3%、Hit@3为94.4%，无答案误报0/6；在返回证据充分的18道正例中，首条正确15道（83.3%）。"
    "关键词Hit@1降至33.3%，表明真实课程中的改述、术语与跨模态表达明显多于合成样片；仅语音与仅画面分别为61.1%和55.6%。"
    "融合相对关键词为9胜0负（McNemar p=0.0039），相对仅语音4胜0负（p=0.125）、相对仅画面7胜2负（p=0.180）；"
    "oracle上界为17/18，融合15/18，差距2题。融合的3道错题中，rx07与rx15的OCR单路首条正确而融合被ASR高分带偏，"
    "rx17三路首条均未命中但融合Hit@3命中595.1秒；这与受控测试中bt06、bt09、bt10的失败模式一致。"
)
para(
    "真实录像还暴露了合成数据中不明显的噪声：ASR将kernel识别为carnal、Current或Ternal，将neuron识别为NewRoll、Nuron或NewRom，"
    "receptive field偶尔变为Receptive View；OCR在0/1网格上产生452个孤立token（单页33–36个），动画与教鞭移动使10分钟片段产生25页，"
    "公式与上下标也不稳定（如√d_k写成√d k）。这些噪声只在展示层清理，不修改索引文本，因此检索指标仍按原始文本计算。"
    "该外测仅含1段视频、1位讲者、24题，不能代表真实课堂的总体命中率；它的价值在于确认系统在非合成素材上可用，并暴露与受控实验一致的误差模式。"
)

h("6.4消融实验与失败分析", 2)
para(
    "作为一次可控的领域适配尝试，项目组对Whisper-small的领域提示进行了dev-only消融（表26）：比较无提示基线、initial_prompt（给出模型评估与正则化等课程术语）"
    "以及hotwords（术语表）三组设置，只用demo与lecture_main两段开发视频，不触碰冻结测试、阈值与线上索引。"
    "以TTS讲稿为参考，三组的字符错误率（CER）分别为5.5%、6.3%与19.7%；initial_prompt使开发集仅语音Hit@1从61.1%提高到72.2%，"
    "但CER略升、融合Hit@1仍为83.3%；hotwords把融合Hit@1提高到88.9%，却使CER明显恶化并出现替换、重复等转写退化，关键词Hit@1从83.3%降至66.7%。"
    "因此主配置保持无提示设置；局部检索提升伴随转写质量下降时，不能据此宣称改进。更细的课程词表、仅对关键词做偏置或结合轻量纠错，留作后续工作。"
)
table(
    ["设置", "加权CER", "开发集仅语音Hit@1", "开发集融合Hit@1 / Hit@3", "说明"],
    [
        ["baseline", "5.5%", "61.1%", "83.3% / 88.9%", "线上配置；无提示"],
        ["initial_prompt", "6.3%", "72.2%", "83.3% / 88.9%", "仅语音Hit@1提高11.1个百分点；CER略升，融合不变"],
        ["hotwords", "19.7%", "66.7%", "88.9% / 94.4%", "融合提高5.6个百分点，但转写退化；不采用"],
    ],
    [2.3, 1.8, 2.9, 3.2, 5.9],
    "Whisper领域提示消融（dev-only，demo+lecture_main）",
    font_size=8.4,
    align_center_cols=[1, 2, 3],
    note_text="注：CER以TTS讲稿为参考，去标点与空白后按全片编辑距离/参考字符数计算并加权；demo参考107字、lecture_main参考3357字。该实验不改变test_frozen_v1、阈值或线上索引。",
)
para(
    "冻结测试中值得逐条解释的失败样例如表27所示。bt06、bt09、bt10均为“状态为证据充分但首条锚点错”：ASR在错误页的得分高于正确句，"
    "融合后把错误页顶到第一；bt13是唯一弱证据正例，OCR首条其实正确，但0.405低于仅画面阈值，融合同样低于阈值。"
    "开发集的q01展示了窗口效应：真实页面从45秒开始，OCR首见46秒，但含弱ASR的窗口融合分约为0.482，而无ASR的48秒窗取OCR原分0.5215，"
    "因此首选锚点后移到同页48秒；这并非错误，却说明窗口与单路得分规则会影响锚点。new_demo展示阈值迁移："
    "“知识蒸馏”首条正确却为0.469，低于全局融合阈值0.483；同片“剪枝与量化”为0.598，说明固定阈值跨素材偏保守。"
)
table(
    ["编号", "题型", "目标区间（页）", "融合首条（状态）", "OCR单路首条", "主要归因"],
    [
        ["bt06", "原词", "489.72–536.32秒（14）", "447.78秒 / 0.673 / ok / 错", "448.0秒，错", "ASR错页0.673略高于正确句0.662；仅语音首条530.31秒正确"],
        ["bt09", "改述", "181.20–224.32秒（6）", "504.83秒 / 0.628 / ok / 错", "182.0秒，对", "ASR错误句0.691居首；正确OCR仅排第二"],
        ["bt10", "改述", "303.96–343.48秒（9）", "414.59秒 / 0.579 / ok / 错", "304.0秒，对", "ASR错误页0.609；正确OCR排第二"],
        ["bt13", "仅画面", "31.60–67.40秒（2）", "257.72秒 / 0.426 / weak / 错", "32.0秒，对但weak", "OCR首条正确但0.405低于阈值；融合被ASR候选压过"],
        ["q01（开发）", "仅画面", "45.00–65.00秒（3）", "48.00秒 / 0.521 / 命中", "46.0秒，命中", "同页窗口效应；48秒窗取OCR原分，46秒窗被弱ASR拉低"],
        ["new_demo（迁移）", "—", "—", "“知识蒸馏”12.0秒 / 0.469 / weak", "12.0秒 / 0.481 / ok", "全局阈值0.483略高于该片得分；阈值跨素材迁移偏保守"],
    ],
    [1.5, 1.2, 3.0, 3.9, 1.9, 4.8],
    "典型失败样例、可复核数值与归因",
    font_size=7.7,
    header_size=8.0,
    note_text="注：数值取自reports/test_frozen_v1/predictions.jsonl、dev_predictions.jsonl与new_demo在线实测；未命中不计入首条误差中位。",
)
para(
    "这些失败可归为四类。第一类是强路带偏：在bt06、bt09、bt10中，仅语音首条分别为正确、错误、错误，仅画面首条均在正确页面，"
    "但融合后ASR高分压过了正确的OCR候选；bt06中ASR错页0.673仅比正确句0.662高0.011。第二类是低分正确候选被阈值拒答：bt13的OCR首条正确，"
    "却低于仅画面阈值。第三类是识别系统误差：ASR对英文术语、口音与近音词敏感，OCR对公式、上下标、希腊字母与0/1网格不稳定。"
    "第四类是阈值迁移：new_demo上首条正确却因低于全局阈值被判弱证据。上述样例说明，证据卡必须保留“回到原片核对”的入口；"
    "阈值只能提示证据强弱，不能替代人工判断。"
)

h("6.5学习功能验证", 2)
para(
    "学习功能的验证目标包括三项：规则是否正确，端到端流程是否可用，以及生成内容是否受到依据约束。验证不等同于学习效果实验："
    "本文未进行学习者前后测、延迟保持或认知负荷测量，因此不对“提高成绩”作因果结论。表28汇总了学习功能的主要验证结果。"
)
table(
    ["模块", "验证设置", "结果"],
    [
        ["配套讲义", "demo与主片；按课件页成章；三格式下载", "demo4章/4关键帧/6道自测；主片14章/12道自测；HTML、Word、Markdown均可用；HTML自包含关键帧并内置打印样式"],
        ["知识点闯关", "demo；4章、13个知识点、8道基础题；答错给依据；一次全对解锁", "基础题与依据均由课件原文生成；浏览器完整流程通过；真实UI 26/26；0 console error"],
        ["学习计划", "4段自制视频×9种天数×8种每日时长=288组组合；42道自测题归章", "288组0错判；归章0不一致；预算、总时长与复盘天数检查通过；超时提示到具体天"],
        ["进阶题", "4章真实API调用；选项/答案/依据校验；缺Key、鉴权、429、超时与格式错误处理", "4章实际调用约1–2秒；11项单测通过，均不访问真实网络；进阶题失败不影响基础闯关"],
        ["问一句与五角色", "demo提问、无答案提问、同学回答评议、全库提问", "充分证据时摘录并通过；弱证据仅给线索；无证据拒答；同学回答好/坏分别判为支持/部分支持或证据不足；五角色均输出"],
        ["浏览器全链路", "视频库、证据工作台、配套讲义、AI助教、实验报告", "无JS错误、0 console error；真实后端套件26/26、mock套件28/28"],
    ],
    [2.3, 6.8, 7.3],
    "学习功能的验证设置与结果",
    font_size=8.1,
    note_text="注：学习功能验证集中于规则正确性、可追溯性与端到端可用性；未进行学习者成绩对照实验，不据此宣称学习收益。",
)
para(
    "学习计划是验证中组合数最多的部分。验证脚本覆盖4段自制视频、9种计划天数（1至7、15、30）与8种每日分钟数（10至40、240），共288组组合。"
    "检查项包括：自测题归章是否与标注页或时间重叠一致、是否重复分配；每日分钟数是否等于任务分钟数之和；"
    "计划总用时是否等于各日用时之和；裁决为“时间偏紧”是否与最忙日超预算一致；预算、复盘天数与计划天数的不变量是否成立。结果如表29所示。"
    "典型样例中，主片按3天、每天30分钟排期，三天预计29、33、25分钟，第2天超出3分钟，系统判为时间偏紧并提示第2天；"
    "demo按7天、每天30分钟排期，得到4个学习日各3分钟与3个复盘日各10分钟，共42分钟，覆盖4章与6道自测。"
)
table(
    ["检查项", "样本 / 组合", "错误数", "典型结果"],
    [
        ["自测题归章", "42道题", "0", "按标注页优先归章；缺页时按重叠最长归章；无重复或遗漏"],
        ["预算与裁决", "288组", "0", "最忙日超出每日分钟数时判为时间偏紧；否则可执行"],
        ["总时长一致性", "288组", "0", "总用时等于各日用时之和；复盘时长计入总时长"],
        ["复盘天数与不变量", "288组", "0", "复盘天数、计划天数与预算不变量全部满足"],
        ["主片3天×30分钟", "1组", "—", "预计29/33/25分钟；第2天超出3分钟，判为时间偏紧"],
        ["demo 7天×30分钟", "1组", "—", "4个学习日各3分钟，3个复盘日各10分钟，共42分钟，判为可执行"],
    ],
    [3.0, 2.6, 1.4, 9.4],
    "学习计划组合验证",
    font_size=8.4,
    align_center_cols=[1, 2],
    note_text="注：验证基于4段自制视频的已就绪索引；真实公开课未纳入288组组合。验证脚本为项目组独立检查脚本，结果与单元测试共同构成证据。",
)
para(
    "问一句与规则评议的验证同时覆盖“能回答”和“该拒绝”两类情况。以“早停 Early Stopping”提问时，系统在证据充分状态下返回原文摘录、"
    "3条证据与5个角色输出，并给出下一章建议；对“火星天气怎么样”一类无证据问题，系统拒答或仅给出线索；"
    "同学回答正确时判为证据支持，明显错误时判为部分支持或证据不足；全库提问“什么是注意力机制？”可定位到blind_test的00:04。"
    "这些结果说明，规则角色能够在给定证据边界内完成检索、摘录、核查、规划与评议；其语言自然度与语义评分能力有限，属于可解释的确定性规则的代价。"
)

h("6.6工程验证", 2)
para(
    "工程验证覆盖单元测试、参考夹具、离线自检、真实HTTP端到端、浏览器回归与构建检查，结果如表30所示。"
    "单元测试12个文件、81项全部通过，包含配套讲义、五角色答疑、同学回答评议、学习计划、补充统计边界、外接API、选项校验、多轮计算题与报告真实性等；"
    "真实HTTP e2e在新片上传后完成解析、四模式检索、媒体Range、关键帧访问与重启复用等26项检查；浏览器真实后端套件26/26、mock套件28/28，"
    "覆盖定位、关键帧、输入法、过期响应、上传重试、空结果与筛选。"
)
table(
    ["检查项", "对象 / 命令", "结果"],
    [
        ["单元测试", "pytest（tests/下12个文件）", "81项全部通过"],
        ["排序参考夹具", "docs/handoff/check_ranking.py --module app.services.rank", "10/10通过"],
        ["离线自检", "python -m scripts.doctor --offline", "8/8通过（模型、OCR、PyAV等）"],
        ["真实HTTP e2e", "python -m scripts.e2e_check --port 8010", "26/26：上传39.96秒新片、73.3秒就绪；时间轴、关键帧、Range 200/206/416、四模式、重启复用"],
        ["UI真实套件", "node web/scripts/ui-e2e.mjs --suite real", "26/26：定位误差0毫秒、关键帧加载、输入法防误触、过期响应丢弃、刷新封面保持"],
        ["UI mock套件", "node web/scripts/ui-e2e.mjs --suite mock", "28/28：单通道禁用、空结果、筛选/展开/查看视频、重试轮询、上传缓存"],
        ["前端构建", "vue-tsc --noEmit；vite build；verify:dist", "类型检查与构建通过；dist无mock残留、无外部资源"],
        ["补充统计与真实外测", "scripts.extra_stats；scripts.evaluate_real_ext；--no-latest", "两份补充统计可重算；真实外测24题生成独立报告且不改写test_frozen_v1指针"],
        ["ASR领域提示消融", "scripts.asr_prompt_ablation", "dev-only三组对照；未进入主配置（表26）"],
        ["解析耗时", "manifest timings", "new_demo 70.9秒；lecture_main 418.9秒；blind_test 353.9秒；公开课610.8秒"],
    ],
    [2.7, 6.0, 7.7],
    "工程验证与复现结果",
    font_size=8.0,
    note_text="注：e2e_check上传新片时真实解析73.3秒，包含上传与轮询开销，与manifest的70.9秒属不同计时间隔；UI套件对应前端重新构建后的dist。",
)
para(
    "从复现角度看，单元测试与端到端测试回答的是“系统按预期工作”，真实外测回答的是“离开合成数据后是否仍可用”，"
    "而校准与冻结协议回答的是“报告数字能否被相信”。三类证据分别承担不同职责，不能相互替代。"
    "项目将全部测试输出、预测明细、标注核查与失败样例保存在reports/，使报告中的每一项结果都能回到原始记录。"
)


# ================================================================ 7 讨论
h("7讨论", 1)
h("7.1主要贡献与创新", 2)
para(
    "本文没有提出新的深度学习模型，三个模型均为预训练推理；贡献集中在证据组织、证据向学习材料的转化以及可复算的评测协议。"
    "需要特别说明，配套讲义与AI助教属于系统的学习层，与检索共享同一套视频、章节、原文与时间轴，是本文的主要功能与创新组成部分，"
    "不按检索之外的功能来定位。基于这一整体设计，本文的主要创新点可归纳为以下五项（表31）。"
)
numbered_item(
    "（1）证据式检索与可回看的交互范式。以证据卡把时间窗、锚点、主证据原文、同窗另一路上下文、关键帧与分数放在同一卡片中，"
    "并以证据充分、弱证据、未找到三态表达置信程度；只有用户点击时才定位，回到原片前后保留可验证的定位误差。"
    "该设计把“凭什么信”作为界面的一等对象，而不是只给出一段无法核对的答案。"
)
numbered_item(
    "（2）双路证据索引与四模式对照。语音与课件画面独立建索引，统一到整数毫秒、左闭右开的时间轴；既保留仅语音、仅画面、关键词三种单路，"
    "也保留固定权重的融合。仅画面题上仅语音16.7%、仅画面100%、融合83.3%，真实外测融合83.3%/94.4%高于关键词33.3%/44.4%，"
    "说明画面证据与多模态检索具有实际价值；同时，改述题上仅画面83.3%高于融合66.7%、oracle高于融合，说明融合仍可改进。"
)
numbered_item(
    "（3）抽取式配套讲义。以课件页为章，将OCR原文、ASR原话、关键帧与题库自测编排为可下载的HTML、Word与Markdown；"
    "全流程不加写、不改写、不引入视频外内容，原文、时间与关键帧均可回到原片。演示样片生成4章、4个关键帧与6道自测，主片生成14章与12道自测；"
    "三种格式均可下载。该工作把检索证据直接转化为可打印、可携带的学习材料，是“检索之后”的第一项核心能力。"
)
numbered_item(
    "（4）证据约束的知识点闯关与学习计划。基础题由规则模板从课件原文生成并附逐字依据，以“一次全对”实现章节掌握门控；"
    "学习计划按章估算时间、按最忙一天检查预算并把复盘计入总时长；五个规则角色承担答疑、同学回答评议、计划与督学；"
    "每章过关后的进阶题由外接API生成，但须通过题面、选项、答案与逐字依据校验。4章生成13个知识点与8道基础题，"
    "288组计划组合与42道自测题归章零错判，11项进阶题单测通过。该工作把证据转化为可练、可排、可反馈的学习过程，是系统的第二项核心能力。"
)
numbered_item(
    "（5）校准–冻结评测与学习功能验证协议。开发集只用于阈值选择，冻结测试只报告一次，真实素材另记；失败样例、配置哈希与逐题明细全部保留；"
    "对学习功能采用组合验证与端到端走查，报告288组计划、42道自测与81项自动化测试。该协议同时约束检索结论与学习功能的可信度，"
    "使“效果”可以被检查，而非只停留在演示。"
)
table(
    ["创新点", "关键机制", "主要证据"],
    [
        ["证据式检索与回看", "证据卡；三态判定；点击定位与seeked校验；原文/关键帧/时间同卡", "证据卡字段与界面；3道证据充分但首条错、1道弱证据正例均保留；seek误差0毫秒"],
        ["双路证据与四模式", "Whisper与RapidOCR独立索引；统一时间轴；0.8/0.2融合；四模式对照", "冻结测试融合Hit@1 83.3%、Hit@3 100%；仅画面题ASR 16.7%对OCR 100%；真实外测融合83.3/94.4"],
        ["抽取式配套讲义", "按课件页成章；原文不改写；关键帧与自测；HTML/Word/Markdown导出", "demo4章/6道自测、主片14章/12道自测；三格式通过；HTML自含关键帧并可打印"],
        ["证据约束的闯关与计划", "规则出题；一次全对门控；按最忙一天判预算；五角色评议；进阶题逐字依据校验", "4章/13知识点/8道基础题；288组计划与42道归章零错判；11项进阶题单测；4章实测1–2秒"],
        ["校准–冻结评测与验证", "开发集校准；冻结测试一次；失败保留；CI/McNemar；学习功能组合验证", "54题冻结测试、24题真实外测；81项pytest；10/10夹具；26/26 HTTP e2e；UI 26/26"],
    ],
    [2.8, 6.2, 7.4],
    "主要创新点、关键机制与证据",
    font_size=8.3,
)

h("7.2设计权衡", 2)
para(
    "第一项权衡是证据忠实性与生成灵活性。生成式模型能够给出更自然的解释与更丰富的情境题，但其输出未必能逐字回到证据；"
    "本文把生成能力限制在每章过关后的进阶题，并对题面、选项、答案与依据进行服务端校验，核心检索、讲义、基础题、问一句与计划均采用抽取或确定性规则。"
    "代价是问一句的语言自然度不及自由生成，收益是每个可核对的结论都有明确来源，且不把生成误差带入基础闯关。"
)
para(
    "第二项权衡是模型能力与可复算性。本文使用三个预训练模型，但不训练新模型、不学习融合权重，四模式与阈值均为显式规则；"
    "这使系统能够在CPU上离线运行，并让任何一条结果都能用固定公式重算。代价是融合权重只能反映开发集的平均情况，"
    "在改述题或真实素材的一部分样例上会输给单路；oracle与融合之间的差距即这一代价的量化表现。"
)
para(
    "第三项权衡是本地隐私与外接能力。核心检索、讲义、基础题、学习计划与规则评议均在本机完成；只有进阶题按需访问外接API，"
    "且只发送本章知识点文本，视频、音频与作答记录不出本机。该设计保证了断网时基础功能仍可用，也把外接依赖限制在一个不影响过关的环节；"
    "其代价是进阶题需要网络与本地Key，且可能受到服务商可用性与生成波动的影响。"
)
para(
    "第四项权衡是自动化与用户控制。系统不自动把播放器跳到某个猜测位置，而是要求用户点击证据卡或“回到原片”；"
    "播放器的进度更新只用于高亮，不反向触发检索或跳转。证据不足时，系统不把候选包装成确定结论，而是降级为弱证据或空结果。"
    "这让用户始终拥有“是否相信、是否回看”的决定权，适合以核对为目标的学习场景。"
)
para(
    "第五项权衡是评测严谨性与研究范围。本文保留全部失败样例，报告置信区间与配对检验，不使用测试集调参，也不将oracle上界当作成绩；"
    "学习功能只验证规则与可用性，不宣称学习效果。这样的写法会暴露系统的不足，但能避免把演示结果误读为可靠的普遍结论。"
)

h("7.3局限与未来工作", 2)
para(
    "第一，数据与样本规模有限。受控实验的4段视频均为自绘白底课件与合成语音，真实外测只有1段10分钟公开课、24题，且由项目组事后标注，非独立盲标；"
    "24道正例上1题约对应4.2个百分点，置信区间较宽，模式差异在多数比较中不显著。未来应扩充不同讲者、课程与画质的真实视频，"
    "采用独立双标与一致性分析，并增加更细的无答案问题类型。"
)
para(
    "第二，学习效果尚未经过对照实验。本文验证了讲义生成、基础题、进阶题、学习计划与规则角色的规则正确性和端到端可用性，"
    "但没有测量学习者使用系统前后的成绩变化、延迟保持、认知负荷或使用意愿。后续需要设计前后测、延迟后测与对照条件，"
    "在真实课程中评估学习功能是否带来稳定收益，并分析不同基础学习者受到的影响。"
)
para(
    "第三，检索算法仍有明确改进空间。固定的0.8/0.2融合带来了强路带偏、窗口效应与阈值迁移等问题；oracle在冻结测试上为24/24、真实外测为17/18，"
    "说明单路候选已包含正确结果，提升空间主要在融合与排序。未来可以探索cross-encoder重排、查询路由或学习式融合，"
    "但任何权重学习都只应在开发集与新外部评测上验证，不应回到冻结测试上调参。"
)
para(
    "第四，ASR与OCR误差仍是端到端体验的瓶颈。Whisper-small对英文术语、口音与近音词易错；OCR对公式、上下标、希腊字母和0/1网格不稳定，"
    "2秒采样与同页合并也可能造成短时内容漏检。改进方向包括更细的术语偏置、仅针对关键词的纠错、版面与公式识别，以及在成本允许时提高采样频率；"
    "这些改进仍需配合真实素材评测，避免只在合成样片上成立。"
)
para(
    "第五，学习材料与进阶题的质量评价不足。基础题由三个规则模板生成，题型相对有限；进阶题只在演示样片的4章上实测，缺少系统的题目难度、区分度、"
    "答案唯一性与人工可读性评估。未来应建立人工抽检与小规模试测流程，把生成题的质量纳入与检索同等严格的评测，并探索在不越过依据校验的前提下丰富题型。"
)
para(
    "第六，系统仍是单用户、单机课程项目。CPU解析10分钟视频需6–10分钟，适合课前建库；当前没有并发压测、账号体系、公网部署与多用户数据隔离。"
    "面向真实课堂，需要补充身份与权限、上传隔离、速率限制、任务并发与跨机复现，并评估在普通教室网络与设备上的部署成本。"
)


# ================================================================ 8 结论
h("8结论", 1)
para(
    "本文面向长教学视频复习，提出并实现了TimeSeek知识时光机：系统以Whisper与RapidOCR建立双路证据索引，在统一时间轴上实现四模式检索、证据卡与一键回看；"
    "进而以同一套证据生成抽取式配套讲义、规则化知识点闯关与按天学习计划，并以五个规则角色完成答疑、同学回答评议、督学与计划检查。"
    "检索核心坚持只摘录或引用原文，进阶题使用外接API但接受逐字依据与结构校验；学习功能与检索共享证据底座，形成从定位到学会的连续流程。"
)
para(
    "在4段自制教学样片与1段真实公开课节选上，系统通过开发集校准、冻结测试与外部抽测进行了评估。冻结测试中融合模式Hit@1为83.3%、Hit@3为100%，"
    "无答案误报为0/6；真实外测融合Hit@1为83.3%、Hit@3为94.4%。学习功能方面，演示样片生成4章配套讲义与6道自测，AI助教覆盖4章、13个知识点与8道基础题；"
    "288组学习计划组合与42道自测题归章没有发现错判，81项自动化测试全部通过。"
)
para(
    "结果表明，证据约束不仅可以用于检索与回看，也可以成为讲义、练习与学习计划的共同基础；通过把阶段产物显式暴露出来并保留失败样例，"
    "系统能够在证据可追溯、学习可延续与结果可复算之间取得平衡。当前工作的样本规模、真实素材覆盖、固定融合权重与学习效果验证仍有不足，"
    "后续将在更大规模真实课程、独立标注与学习者对照实验中继续检验和扩展这一思路。"
)


# ================================================================ 参考文献
h("参考文献", 1)
references = [
    "[1] Radford A, Kim J W, Xu T, et al. Robust Speech Recognition via Large-Scale Weak Supervision[C]//Proceedings of the 40th International Conference on Machine Learning (ICML). 2023. arXiv:2212.04356.",
    "[2] SYSTRAN. faster-whisper: Faster Whisper Transcription with CTranslate2[EB/OL]. https://github.com/SYSTRAN/faster-whisper, 2026.",
    "[3] Du Y, Li C, Guo R, et al. PP-OCR: A Practical Ultra Lightweight OCR System[EB/OL]. arXiv:2009.09941, 2020.",
    "[4] Li C, Liu W, Guo R, et al. PP-OCRv3: More Attempts for the Improvement of Ultra Lightweight OCR System[EB/OL]. arXiv:2206.03001, 2022.",
    "[5] RapidOCR Contributors. RapidOCR: 基于ONNX Runtime的OCR工具[EB/OL]. https://github.com/RapidAI/RapidOCR, 2026.",
    "[6] Xiao S, Liu Z, Zhang P, et al. C-Pack: Packed Resources for General Chinese Embeddings[C]//Proceedings of the 47th International ACM SIGIR Conference on Research and Development in Information Retrieval. 2024. arXiv:2309.07597.",
    "[7] BAAI. bge-small-zh-v1.5[EB/OL]. https://huggingface.co/BAAI/bge-small-zh-v1.5, 2024.",
    "[8] Jaccard P. The Distribution of the Flora in the Alpine Zone[J]. New Phytologist, 1912, 11(2): 37–50.",
    "[9] Vaswani A, Shazeer N, Parmar N, et al. Attention Is All You Need[C]//Advances in Neural Information Processing Systems 30 (NeurIPS). 2017.",
    "[10] Devlin J, Chang M W, Lee K, et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding[C]//Proceedings of NAACL-HLT. 2019: 4171–4186.",
    "[11] Lewis P, Perez E, Piktus A, et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks[C]//Advances in Neural Information Processing Systems 33 (NeurIPS). 2020.",
    "[12] Gao Y, Xiong Y, Gao X, et al. Retrieval-Augmented Generation for Large Language Models: A Survey[EB/OL]. arXiv:2312.10997, 2023.",
    "[13] Bohnet B, Tran V Q, Verga P, et al. Attributed Question Answering: Evaluation and Modeling for Attributed Large Language Models[EB/OL]. arXiv:2212.08037, 2022.",
    "[14] Bloom B S. Learning for Mastery[J]. Evaluation Comment, 1968, 1(2): 1–12.",
    "[15] Karpicke J D, Roediger H L. The Critical Importance of Retrieval for Learning[J]. Science, 2008, 319(5865): 966–968.",
    "[16] VanLehn K. The Relative Effectiveness of Human Tutoring, Intelligent Tutoring Systems, and Other Tutoring Systems[J]. Educational Psychologist, 2011, 46(4): 197–221.",
    "[17] 《深度学习实践》课程. 期末考核说明[Z]. 2026.",
]
for ref in references:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Cm(0.75)
    pf.first_line_indent = Cm(-0.75)
    pf.space_after = Pt(1.6)
    pf.line_spacing = 1.22
    add_rich(p, ref, size=9.2)


# ================================================================ 附录A
h("附录A：复现说明与文件索引", 1)
h("A.1复现命令", 2)
para(
    "以下命令在项目根目录TimeSeek/下执行；完整的环境、模型准备与故障排查见《系统运行说明》。执行评测命令前应停止写入服务，"
    "以免索引或配置在校准过程中变化。",
)
commands = [
    "python -m scripts.prepare_models --root models --endpoint https://hf-mirror.com",
    "python -m scripts.doctor --offline",
    "python -m scripts.index_video --file samples/local/demo.mp4 --alias demo",
    "python -m scripts.index_video --file samples/local/lecture_main.mp4 --alias lecture_main",
    "python -m scripts.index_video --file samples/local/blind_test.mp4 --alias blind_test",
    "python -m scripts.evaluate --split dev --calibrate",
    "python -m scripts.evaluate --split test --frozen --run-id test_frozen_v1",
    "python -m scripts.extra_stats",
    "python -m scripts.evaluate_real_ext",
    "python -m scripts.asr_prompt_ablation --stage all",
    "python -m pytest -q",
    "python -m uvicorn app.main:app --host 127.0.0.1 --port 8000",
]
for cmd in commands:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.35)
    pf.space_after = Pt(0.8)
    pf.line_spacing = 1.1
    r = p.add_run(cmd)
    style_run(r, size=8.8, color=INK, ascii_font=MONO_FONT, east=BODY_FONT)
note(
    "注：重建索引前请先停止服务；新索引与calibration.json的config_hash必须一致，否则在线检索一律降级为弱证据。"
    "上传新视频不会改变test_frozen_v1；真实外测使用--no-latest，不覆盖reports/latest.json；ASR提示消融只写reports/asr_prompt_ablation/，不改变线上索引。"
)

h("A.2文件与代码索引", 2)
table(
    ["路径", "内容", "对应章节"],
    [
        ["app/services/{asr,ocr,embed}.py", "Whisper、RapidOCR与BGE的加载与推理", "4.1、4.3、5.2"],
        ["app/services/{align,rank}.py", "时间轴、时间窗、四模式融合、去重与排序", "4.1、4.2"],
        ["app/services/{pipeline,uploads,queue}.py", "处理管线、格式校验与SHA-256去重、单worker状态机与恢复", "3.4、5.2"],
        ["app/services/{search,db}.py、app/api/routes.py", "SearchService、SQLite六表与17个HTTP接口", "3.3、5.2"],
        ["app/services/{handout,practice,assistant}.py", "抽取式配套讲义、知识点闯关与进阶题、问一句/学习计划/五角色评议", "4.4—4.7、5.2"],
        ["scripts/{evaluate,index_video,question_audit,e2e_check,doctor}.py", "校准与冻结评测、入库、标注核查、HTTP端到端、离线自检", "4.8、6.1、6.6"],
        ["scripts/{extra_stats,evaluate_real_ext,asr_prompt_ablation}.py", "补充统计、真实素材外测、ASR领域提示消融", "6.2—6.4、附录B"],
        ["data/questions.jsonl、data/videos.json", "54题主测试题库；视频别名到video_id/active_rev的映射", "6.1、附录A"],
        ["data/real_ext_v1/", "真实公开课24题题库、目标区间、标注依据与视频映射", "6.1、6.3"],
        ["reports/calibration.json、reports/test_frozen_v1/", "阈值与校准记录；冻结测试的summary、predictions、extra_stats与config", "4.8、6.2、附录B"],
        ["reports/{real_ext_v1,asr_prompt_ablation}/", "真实外测与ASR消融的摘要、预测与转录", "6.3、6.4、附录B"],
        ["reports/{question_audit.md,e2e/,pytest.txt,doctor.txt,check_ranking.txt}", "标注核查与工程验证记录", "6.1、6.6"],
        ["web/src/{views,components,utils}", "五页面、证据卡、章节与学习界面、OCR展示清理", "5.3、4.4—4.6"],
        ["tests/（12个文件）", "81项单元测试：契约、检索、管线、学习功能、外接API、选项与报告真实性等", "6.5、6.6"],
        ["docs/figures_v3/、docs/build_report_v3.py、docs/build_ppt_v3.py", "本文图1—12、图表与文档/PPT构建脚本", "全文"],
        ["samples/、_work/media/", "4段自制样片、manifest、讲稿、题目草稿与生成脚本", "6.1、附录A"],
    ],
    [6.7, 7.4, 2.3],
    "代码、数据与报告文件索引",
    font_size=7.7,
    header_size=8.0,
)
para(
    "数据与代码可用性说明：自制样片、题库、评测预测、测试记录与文档源码位于课程交付包与私有仓库中；真实公开课节选受原始平台许可约束，"
    "仅在本机用于外部抽测，不随源码包或仓库分发。模型权重不纳入源码包，按models/models.json记录的修订号准备。"
    "仓库与源码包中均不包含.env、API Key或真实课程视频。"
)


# ================================================================ 附录B
h("附录B：补充统计与术语", 1)
h("B.1补充统计", 2)
para(
    "补充统计由scripts/extra_stats.py从冻结测试与真实外测的predictions.jsonl重算，不修改原始预测与阈值。"
    "MRR@3把首条命中视为1/rank，未进入前3记0；oracle为语音与画面单路取优的诊断上界，不是系统可实现成绩；"
    "McNemar为配对二分结果的双侧精确检验，仅基于正例题；首条误差距离只对未命中正例统计。结果如表33所示。"
)
table(
    ["指标", "结果", "说明"],
    [
        ["MRR@3（冻结测试）", "融合0.910；仅画面0.868；关键词0.833；仅语音0.785", "首条锚点落在目标区间取1/rank（rank≤3），否则记0"],
        ["oracle上界（冻结测试）", "语音∨画面取优24/24；融合20/24（差4题，16.7个百分点）", "诊断上界，非可实现成绩；真实外测为17/18对15/18"],
        ["McNemar配对检验（冻结测试）", "融合对关键词3胜1负（p=0.625）；对仅语音4胜1负（p=0.375）；对仅画面4胜3负（p=1.000）", "精确双侧检验；样本小，差异不显著"],
        ["status=ok时首条正确", "融合20/23（87.0%）；仅画面18/22（81.8%）；关键词17/20（85.0%）；仅语音13/14（92.9%）", "证据充分不等于首条正确；仅语音更保守，正例拒答41.7%"],
        ["融合错题首条距离（冻结测试）", "bt09 280.5秒；bt13 190.3秒；bt10 71.1秒；bt06 41.9秒", "仅列正例错题；全部失败样例保留"],
        ["真实外测配对比较", "融合对关键词9胜0负（p=0.0039）；对仅语音4胜0负（p=0.125）；对仅画面7胜2负（p=0.180）", "24题中18正例；仅作外测旁证"],
    ],
    [4.0, 8.0, 4.4],
    "冻结测试与真实外测的补充统计",
    font_size=8.0,
    note_text="注：完整记录见reports/test_frozen_v1/extra_stats.json与reports/real_ext_v1/extra_stats.json；oracle与McNemar均不替代主指标。",
)

h("B.2术语表", 2)
table(
    ["缩写 / 术语", "含义", "备注"],
    [
        ["ASR / OCR", "自动语音识别 / 光学字符识别", "本系统的两条证据通道"],
        ["VAD / log-Mel", "语音活动检测 / 对数梅尔频谱", "Whisper的前端处理"],
        ["BGE", "BAAI General Embedding", "bge-small-zh-v1.5，512维句向量"],
        ["PTS", "Presentation Time Stamp", "画面帧的真实显示时间"],
        ["aN / oN / wN / fN", "语音单元 / 画面页单元 / 时间窗 / 关键帧编号", "见4.1节"],
        ["Hit@1 / Hit@3", "首条/前三条命中率", "正例题中首条落在标注区间的比例"],
        ["MRR@3", "Mean Reciprocal Rank（前3条）", "首条命中取1/rank，否则记0"],
        ["CI / oracle", "置信区间 / 单路取优的诊断上界", "oracle不是可实现成绩"],
        ["McNemar", "配对二分结果的精确检验", "用于融合与单路的配对比较"],
        ["CER", "字符错误率", "ASR提示消融中相对TTS讲稿计算"],
    ],
    [3.1, 7.4, 5.9],
    "术语与缩写",
    font_size=8.3,
)

OUT_DIR.mkdir(parents=True, exist_ok=True)
disable_auto_asian_latin_spacing()
doc.save(str(OUT))
print("written", OUT, "tables", TABLE_NO[0], "figures", FIG_NO[0], "paragraphs", len(doc.paragraphs))
