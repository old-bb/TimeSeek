# -*- coding: utf-8 -*-
"""Build the rewritten project document (v2) in the style of the sample design report.

Run:  python docs/build_report_v2.py
Output: 交付材料/XX组_TimeSeek知识时光机_项目文档.docx

Content is grounded in reports/ and real experiments; group/member fields remain placeholders.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "交付材料"
OUT = OUT_DIR / "XX组_TimeSeek知识时光机_项目文档.docx"
FIG = ROOT / "docs" / "figures_v2"
SHOT = ROOT / "web" / "screenshots"

INK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x44, 0x44, 0x44)
BLACK = RGBColor(0, 0, 0)
BODY_FONT = "宋体"
HEAD_FONT = "黑体"
ASCII_FONT = "Times New Roman"
MONO_FONT = "Consolas"

# ---------------------------------------------------------------- data
summary = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))
cal = json.loads((ROOT / "reports" / "calibration.json").read_text(encoding="utf-8"))
MODES = ["keyword", "asr", "ocr", "fusion"]
MODE_CN = {"keyword": "关键词 keyword", "asr": "仅语音 asr", "ocr": "仅画面 ocr", "fusion": "语音+画面 fusion"}


def metric(mode: str, group: str):
    return next(x for x in summary["metrics"] if x["mode"] == mode and x["group"] == group)


def pct(v):
    return "—" if v is None else f"{v * 100:.1f}%"


# ---------------------------------------------------------------- document & helpers
doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.25)
sec.bottom_margin = Cm(2.0)
sec.left_margin = Cm(2.2)
sec.right_margin = Cm(2.2)
sec.header_distance = Cm(1.1)
sec.footer_distance = Cm(1.0)

normal = doc.styles["Normal"]
normal.font.name = ASCII_FONT
normal.font.size = Pt(10.5)
normal.font.color.rgb = INK
normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
normal.paragraph_format.line_spacing = 1.32
normal.paragraph_format.space_after = Pt(2.5)

for lvl, size in ((1, 15.5), (2, 12.5), (3, 11.0)):
    st = doc.styles[f"Heading {lvl}"]
    st.font.name = HEAD_FONT
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = INK
    rpr = st.element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn("w:eastAsia"), HEAD_FONT)
    st.paragraph_format.space_before = Pt(14 if lvl == 1 else (10 if lvl == 2 else 7))
    st.paragraph_format.space_after = Pt(5 if lvl == 1 else (4 if lvl == 2 else 3))
    st.paragraph_format.keep_with_next = True
    st.paragraph_format.line_spacing = 1.2

TABLE_NO = [0]
FIG_NO = [0]


def style_run(run, *, size=10.5, bold=False, color=INK, east=BODY_FONT, ascii_font=ASCII_FONT, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = ascii_font
    rpr = run._element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn("w:eastAsia"), east)


def add_rich(p, text, *, size=10.5, color=INK, east=BODY_FONT, bold=False):
    """Mini markup: **bold**, `code`."""
    for part in re.split(r"(\*\*.*?\*\*|`.*?`)", text):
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
         space_before=0, space_after=2.5, line=1.32, keep_next=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = align
    if indent:
        pf.first_line_indent = Pt(size * 2)
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    pf.keep_with_next = keep_next
    add_rich(p, text, size=size, color=color)
    return p


def h(text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    r = p.add_run(text)
    sizes = {1: 15.5, 2: 12.5, 3: 11.0}
    style_run(r, size=sizes[level], bold=True, color=INK, east=HEAD_FONT, ascii_font=HEAD_FONT)
    return p


def bullet(text, *, size=10.5):
    p = doc.add_paragraph(style="List Bullet")
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Pt(18)
    pf.first_line_indent = Pt(-12)
    pf.space_after = Pt(2.5)
    pf.line_spacing = 1.3
    add_rich(p, text, size=size)
    return p


def numbered(text, *, size=10.5):
    p = doc.add_paragraph(style="List Number")
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Pt(18)
    pf.first_line_indent = Pt(-12)
    pf.space_after = Pt(2.5)
    pf.line_spacing = 1.3
    add_rich(p, text, size=size)
    return p


def caption(kind, text):
    if kind == "table":
        TABLE_NO[0] += 1
        label = f"表 {TABLE_NO[0]}　{text}"
    else:
        FIG_NO[0] += 1
        label = f"图 {FIG_NO[0]}　{text}"
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(6 if kind == "table" else 2)
    pf.space_after = Pt(3)
    pf.keep_with_next = True
    pf.line_spacing = 1.15
    r = p.add_run(label)
    style_run(r, size=9.3, bold=True, color=INK, east=BODY_FONT)
    return p


def note(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.space_before = Pt(0)
    pf.space_after = Pt(7)
    pf.line_spacing = 1.18
    add_rich(p, text, size=8.4, color=GRAY)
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


def _cell_margins(tbl, top=40, bottom=40, left=70, right=70):
    tblPr = tbl._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{k}")
        el.set(qn("w:w"), str(v))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def table(headers, rows, widths, cap, *, note_text=None, font_size=8.8, header_size=8.5,
          align_center_cols=None, bold_last_row=False, keep_together=False):
    caption("table", cap)
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    _set_tbl_borders(tbl)
    _cell_margins(tbl)
    # fixed layout
    tblPr = tbl._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    align_center_cols = set(align_center_cols or [])

    def fill(cell, text, *, bold, center, size):
        cell.width = Cm(widths[0])  # overwritten below
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.14
        add_rich(p, str(text), size=size, bold=bold)

    # header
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
            fill(c, t, bold=(bold_last_row and i == len(rows) - 1), center=(j in align_center_cols), size=font_size)
    for j, w in enumerate(widths):
        tbl.columns[j].width = Cm(w)
    if keep_together:
        # ask Word/LibreOffice to keep this (small) table on one page
        for r in tbl.rows[:-1]:
            for c in r.cells:
                for pp in c.paragraphs:
                    pp.paragraph_format.keep_with_next = True
    if note_text:
        note(note_text)
    else:
        sp = doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)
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


def formula(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(4)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.25
    r = p.add_run(text)
    style_run(r, size=10.5, color=INK, ascii_font="Cambria Math", east=BODY_FONT)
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


# header with title + page number + bottom rule
header = sec.header
hp = header.paragraphs[0]
hp.paragraph_format.tab_stops.add_tab_stop(Cm(16.6), WD_TAB_ALIGNMENT.RIGHT)
hp.paragraph_format.space_after = Pt(0)
r = hp.add_run("TimeSeek 知识时光机：长视频知识定位与智能追溯系统")
style_run(r, size=8.5, color=GRAY, east=BODY_FONT)
hp.add_run("\t")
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

# footer
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("XX组 · 《深度学习实践》期末项目")
style_run(r, size=8.0, color=GRAY, east=BODY_FONT)

# ================================================================ TITLE BLOCK
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(8)
p.paragraph_format.space_after = Pt(6)
r = p.add_run("TimeSeek 知识时光机：")
style_run(r, size=21, bold=True, color=INK, east="宋体")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(8)
r = p.add_run("基于多模态语义融合的长视频知识定位与智能追溯系统")
style_run(r, size=17.5, bold=True, color=INK, east="宋体")

for line in ("XX组　成员A / 成员B / 成员C / 成员D（姓名、学号待填；组长：成员A）", "《深度学习实践》期末项目 · 项目文档", "2026 年 12 月"):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(line)
    style_run(r, size=10 if "XX组" in line else 9.5, bold=("XX组" in line), color=INK if "XX组" in line else GRAY, east=BODY_FONT)

para("", indent=False, space_after=2)
para(
    "TimeSeek 知识时光机是一款面向长教学视频复习的本地证据检索系统。系统以一段（或一批）本地教学视频为输入，"
    "经语音识别与关键帧 OCR 建立带毫秒时间戳的双路证据索引；用户用一句自然语言提问后，系统在四种检索模式下返回至多 3 张证据卡，"
    "给出时间窗、锚点、讲解原话或课件原文、同窗另一路上下文、关键帧与分数，点击即可回到原片对应时刻核对。"
    "系统在 4 段自制教学样片（90 s、12:37、8:56、40 s）、54 道人工标注题上进行开发集校准与冻结测试，并保留全部失败样例；"
    "另在一段 10 分钟真实公开课节选上标注 24 题做外部抽测（单列、不计入冻结主指标）。"
    "在检索、证据卡与回看之外，系统还提供两项面向“期末速成/复习”的扩展功能：**配套讲义**（把视频严格按 OCR 课件页与 ASR 原话编排为一本可下载的 HTML / Word / Markdown 书）与 **AI 助教**（默认“知识点闯关”：按章解锁、基础题本地规则生成、一次全对过关；过关后可选**外接 DeepSeek API** 出的“拓展题”；「问一句」「排个计划」与五角色评议收进二级入口）。讲义、基础题、问一句、计划不调用外部大模型、不联网；只有选做拓展题需要联网并调用外接 API，API Key 只保存在本地 `.env`，不进仓库与源码包。产品速览如表 1 所示。",
)

table(
    ["项目", "内容"],
    [
        ["使用对象", "复习长教学视频的学习者；本地单用户；课程验收与评审时由展示者操作；不设账号体系"],
        ["系统形态", "自研本地 Web 系统：FastAPI + SQLite + Vue 3 + Vite；单进程；浏览器访问 127.0.0.1:8000；核心链路离线运行，AI 助教选做拓展题可选接外接 API"],
        ["核心机制", "语音（Whisper-small）与画面（RapidOCR）双路证据 → 统一毫秒时间轴 → BGE 语义向量 → 四模式检索 → 证据卡与一键回看 → 配套讲义 / 知识点闯关（扩展）"],
        ["设计要点", "证据优先：核心检索、基础题、问一句与计划不调用生成式模型，只回到原话/原文/关键帧/时间；只有选做拓展题调用外接 DeepSeek API，并校验原文依据；规则、阈值与分数可复算；失败样例全部保留"],
        ["验证结论", "冻结 test（24 正例 + 6 无答案）：fusion Hit@1 83.3%、Hit@3 100%、无答案误报 0/6、正例拒答 1/24；仅画面题 ASR 16.7% → OCR 100%；74 项 pytest、夹具 10/10、HTTP e2e 26/26、doctor 8/8、UI e2e 26/26；真实公开课 24 题外部抽测 fusion Hit@1 83.3% / Hit@3 94.4%、无答案误报 0/6（另账，不计入主指标）；配套讲义三种格式下载、AI 助教知识点闯关（本地基础题 + 外接 API 拓展）、问一句与计划通过浏览器走查；74 项 pytest 全过"],
    ],
    [2.9, 13.5],
    "产品速览",
    font_size=9.0,
    note_text="注：4 段自制样片用于开发/测试/上传验收；第 5 段为公开课节选，仅用于 4.7 节外部抽测（real_ext_v1），不计入 54 题冻结指标。",
)

# ================================================================ 1 需求分析
h("1　需求分析", 1)
h("1.1　问题与任务定义", 2)
para(
    "长课程复习的常见困境是“记得内容、忘了时间”：学生只记得一句模糊的话（例如“训练集表现越来越好，换一批数据反而变差”），"
    "却不知道它在第几分钟、哪一页。拖进度条效率低；只搜字幕会漏掉“老师没念、课件上写了”的词；直接问生成式模型则可能给出无法核对的答案。"
    "本项目把问题定义为一项证据检索任务：不替用户生成结论，而是把“那一分钟、那一句原话、那一页课件、那一帧画面”找出来，并允许一键回看。"
    "围绕该目标，并按课程考核要求[9]，系统拆为三项任务（表 2）。",
)
table(
    ["任务", "输入", "输出", "主要约束"],
    [
        ["T1 视频入库与索引", "本地 H.264 + AAC MP4（≤1 GiB、≤60 min）", "版本化索引：语音单元 aN、画面页 oN、时间窗 wN、512 维向量、关键帧、manifest", "格式/大小/时长校验；配置 hash 固定；失败可重试、断点续跑；原子发布"],
        ["T2 证据检索与回看", "问题（≤200 字）、检索模式、top_k（默认 3）", "至多 3 张证据卡：时间窗、锚点、原话/画面原文、同窗上下文、关键帧、三路分数、seek_ms", "只检索不生成；不把相似度当正确概率；弱证据只供核对；过期响应丢弃"],
        ["T3 对照评测与复算", "54 题题库、dev/test 索引、冻结阈值", "校准记录、冻结 test 指标、逐题明细、失败样例、实验报告页", "阈值只用 dev 选；test 只报告一次；失败不删；配置不一致不得套用阈值"],
    ],
    [2.5, 3.4, 5.7, 4.8],
    "三项任务的输入、输出与主要约束",
    font_size=8.6,
)

h("1.2　使用者与运行边界", 2)
para(
    "系统面向三类使用者：在电脑前复习的学习者、查看实验报告并进行复核的教师/评审，以及在本机运行服务与脚本的项目成员（管理员）。"
    "本项目不设登录与多用户权限系统，而是以部署方式和输入校验划定运行边界：服务默认只监听回环地址 127.0.0.1；上传只接收可解码的 H.264 + AAC MP4，"
    "限制 1 GiB 与 60 分钟；帧接口只允许读取已登记的 `frame_id`；运行期不调用任何外部网络接口。各角色的使用方式与数据边界如表 3 所示。",
)
table(
    ["角色", "使用方式", "数据与权限边界"],
    [
        ["学习者（本地用户）", "浏览器导入视频、检索证据、点击回到原片、查看实验报告", "全部数据在本机；无账号；可访问本机全部已入库视频与索引"],
        ["教师 / 评审", "现场观看演示与实验报告页，复核阈值、指标与失败样例", "只读浏览；实验页数据来自 reports/；系统不提供在线管理后台"],
        ["本机管理员（运行者）", "运行模型/索引/评测脚本，备份 data/ 与 reports/，查看日志", "可读写 models/、data/、reports/；默认只监听 127.0.0.1:8000"],
    ],
    [3.2, 5.8, 7.4],
    "角色、使用方式与运行边界",
    note_text="注：本系统是单机课程项目，不等同于带账号、权限与审计的多用户生产系统；如要公网部署，需要另加访问控制与上传保护。",
    font_size=8.8,
)

h("1.3　约束条件与承担机制", 2)
para(
    "课程考核与项目自身提出了一组约束：结论必须能回原片核对、不得生成无出处的答案；要能在普通 CPU 上离线运行；要处理 10 分钟以上的长视频；"
    "评测必须可信，不能用测试集调参；失败样例必须保留；真实素材与合成素材必须区分。方案把这些约束分别落到产品、算法、工程与评测机制上（表 4），"
    "而不是靠口头承诺。",
)
table(
    ["约束", "承担机制"],
    [
        ["结论可核对、不编造", "不接入生成式问答；证据卡只展示时间、原话/画面原文、关键帧与分数；界面只用“证据充分 / 弱证据 / 空结果”，并注明相似度不是正确概率"],
        ["规则与指标可复算", "窗口、融合权重、去重与阈值公式固定；阈值写入 reports/calibration.json 并与 config_hash 绑定；报告由 predictions.jsonl 与 summary.json 重算，不手工改数"],
        ["核心离线与密钥隐私", "三个本地模型仅从本机 models/ 加载，offline=true；核心检索、讲义、基础题、问答、计划不调用外部 API；仅选做拓展题在配置 Key 后访问外接 DeepSeek API，API Key 只存本地 .env（gitignore），不进仓库与源码包；选做拓展题只外发本章知识点文本，不发送视频/音频；真实公开课仅做本地外部抽测、不随包分发；运行期视频不出本机"],
        ["普通 CPU 可运行", "Whisper-small int8；2 s 采样 + 判页 + 静态帧跳过；BGE-small CPU；索引与检索分离，检索不重复做推理；预热后 30–100 ms 返回"],
        ["长视频可控", "上限 1 GiB / 60 min；12 s 窗、6 s 步；OCR 按页合并；已实测 12:37 主片与 10:00 真实公开课；超限给出 413"],
        ["评测可信", "dev/test 按视频分开；阈值只从 dev 选出；test 冻结后只报告一次；54 题全部保留；报告 Wilson 95% CI、敏感性分析与失败样例"],
        ["输入与接口安全", "只收 H.264/AAC MP4；文件名净化；帧接口只读已登记 ID；统一错误码与中文 message；上传/任务/检索全链路状态可查"],
    ],
    [4.8, 11.6],
    "约束条件及其承担机制",
    font_size=8.8,
)

h("1.4　设计原则", 2)
para("依据上述任务与约束，方案确定五项设计原则：", indent=True)
bullet("**证据优先，检索与生成分离。** 核心问答不训练也不调用生成式模型来“回答”；回答由系统查表与检索给出：时间、原话/原文、关键帧、锚点。AI 助教仅选做拓展题由外接 API 生成练习题，不参与证据回答；生成式问答属于 P1，未实现。")
bullet("**实测时间优先。** OCR 每 2 s 采样带来的观测延迟原样保留（例如真实页从 45 s 开始，OCR 首见 46 s，就记 46 s）；不把锚点挪到标注区间内。")
bullet("**规则透明、指标可复算。** 融合、去重、阈值与评测指标都有明确公式与文件落点；网页和评测脚本共用同一条 `SearchService`。")
bullet("**失败保留、边界先说。** 失败样例、阈值敏感性、样本量与置信区间全部写进报告；不删题、不改题面，不用测试集调参。")
bullet("**核心单机离线、前后端同源。** 前端构建产物由 FastAPI 同源托管，一个端口即可演示；模型、索引与评测数据全部在本地；仅 AI 助教选做拓展题在配置 Key 后访问外接 API。")

# ================================================================ 2 方案设计
h("2　方案设计", 1)
h("2.1　总体架构", 2)
para(
    "系统采用单机、单进程的本地 Web 架构（图 1），只有 AI 助教选做拓展题按需调用外接大模型 API。后端使用 FastAPI，共 11 个契约接口 + 4 个扩展接口；前端是 Vue 3 五页面（三核心页 + 配套讲义 + AI 助教）；数据层为 SQLite 6 张表与按版本存放的文件目录；"
    "模型层为三个本地预训练模型。服务端代码 28 个 Python 文件、约 6,100 行；前端 23 个源文件、约 16,300 行；测试 11 个文件、74 项用例（含配套讲义/多智能体/学习计划 7 项、补充统计边界 4 项、外接 API 拓展题 5 项）。"
    "各层职责与规模如表 5 所示。",
)
figure(FIG / "fig1_architecture.png", "TimeSeek 系统分层架构（核心本地、单进程、可追溯；选做拓展题接外接 API）", width=15.4)
table(
    ["层", "组成（实际）", "职责", "规模 / 要点"],
    [
        ["表现层", "Vue 3.5 + TypeScript + Vite；视频库 / 证据工作台 / 实验报告", "上传与状态、检索与证据卡、播放器联动、实验报告可视化", "19 个源文件 / 14,096 行；无外部字体与 CDN；dist 同源托管"],
        ["接口层", "app/api/routes.py；Pydantic 模型", "11 个接口：上传、任务、视频、时间轴、检索、媒体 Range、帧、实验等", "统一错误体；206/416/413/415/409/422/503；帧只读白名单"],
        ["服务层", "pipeline / uploads / queue / asr / ocr / align / embed / search / rank / evaluation / reports", "上传去重、单 worker 队列、双路提取、时间对齐、向量与四模式检索、评测", "25 个文件 / 3,968 行；网页与 scripts/evaluate.py 共用 SearchService"],
        ["模型层", "models/：faster-whisper-small、RapidOCR、bge-small-zh-v1.5", "语音→文本、画面→文字、文本与查询→语义向量", "3 个本地预训练模型；CPU；修订号锁定（表 14）"],
        ["数据层", "SQLite 6 张表 + data/videos/{id}/{rev}/", "视频/任务/版本/单元/帧/窗口元数据；字幕、OCR、帧图、向量、清单", "6 张表；每 rev 独立目录；原子发布；启动恢复"],
    ],
    [1.7, 5.4, 6.2, 3.1],
    "系统分层、职责与规模",
    font_size=8.3,
)
para(
    "**要点：** 五层中只有模型层做深度学习推理；排序、融合、去重、阈值与指标全部是确定性规则。模型不可用（文件缺失、未就绪）时，接口返回 503 与中文提示，"
    "已建好的索引与实验报告仍可读取；网页与命令行走同一条处理管线、共用同一个检索函数。",
)

h("2.2　数据处理流程", 2)
para(
    "数据处理分为四层（图 2）。L0 为原始输入：一次上传一个 H.264 + AAC 的 MP4，按 SHA-256 去重并记录源文件；L1 为双路证据提取：语音经 Whisper 得到带时间戳的语句，"
    "画面按 2 s 节拍抽帧、判页并经 RapidOCR 得到页面文本；L2 把 aN/oN 统一为整数毫秒，建立 12 s 滑窗并计算 BGE 向量；L3 为检索与证据输出：四模式打分、阈值判定、"
    "去重与 top_k 截断，生成可点击的证据卡。各层都不做“不可见”的改写：原始文本与时间保存在单元/帧记录中，页面只做展示层整理。",
)
figure(FIG / "fig2_dataflow.png", "数据处理流程：L0 原始输入 → L1 双路证据 → L2 窗口与向量 → L3 检索与证据", width=15.4)
para(
    "五段视频的实测索引规模如表 6 所示。数值顺序在各图中固定为 demo / lecture_main / blind_test / 真实公开课；new_demo 只用于上传验收。"
    "解析耗时包含 probe、ASR、OCR 与 index，全部为 CPU 上实测，受机器负载影响较大；检索延迟（表 23）是预热后的服务端耗时，两者不同口径。",
)
table(
    ["样片 / 视频", "时长", "OCR 页", "ASR 单元", "窗口", "向量行", "解析耗时（实测）"],
    [
        ["demo（模型评估与早停，教学样片）", "90.000 s", "4", "5", "14", "9", "164 s（r2）"],
        ["lecture_main（模型评估、过拟合与正则化）", "757.000 s（12:37）", "14", "203", "126", "217", "419 s"],
        ["blind_test（从词袋到 Transformer）", "536.320 s（8:56）", "14", "170", "89", "184", "354 s"],
        ["new_demo（知识蒸馏与模型压缩）", "39.960 s", "3", "7", "6", "10", "71 s"],
        ["公开课节选（李宏毅 CNN 第 9 讲 07:30–17:30）", "600.000 s（10:00）", "25", "257", "99", "282", "611 s"],
    ],
    [5.0, 2.5, 1.4, 1.6, 1.3, 1.4, 2.6],
    "五段视频的索引规模与实测解析耗时",
    note_text="注：解析耗时=probe+ASR+OCR+index 之和；ASR 单元为切短后的单元数（原始句段数分别为 5 / 194 / 168 / 7 / 257）。demo r2 是早期 OCR 逻辑下的重索引；其余为 2026-12-22 至 12-27 的实测。公开课节选不计入 54 题指标。",
    font_size=8.2,
    align_center_cols={2, 3, 4, 5, 6},
)

h("2.3　双路证据与统一时间轴", 2)
para(
    "两路证据的生成规则与时间对象如表 7 所示。时间统一使用整数毫秒、区间左闭右开 `[start, end)`：ASR 使用句首，画面使用实际 PTS（不用帧号除帧率）。"
    "音频起点偏移只补一次；超过 10 秒的长句按词时间戳切短；OCR 按“首个达到采样时刻的有效帧”计时，保留 2 s 采样造成的观测延迟。"
    "锚点（anchor）用于判断是否命中，预播点（seek）用于点击后回到原片：`seek_ms = max(0, anchor_ms − 1000)`。边界、窗口末端、预播下限等由 T01–T06 等用例覆盖。",
)
table(
    ["对象", "生成规则", "时间 / 字段"],
    [
        ["语音单元 aN", "PyAV 解码为 16 kHz 单声道 → faster-whisper small（zh、beam 3、VAD、词时间戳）；>10 s 的长句按词时间切短；保留原始句与切短后的单元", "start_ms/end_ms 为整数毫秒；主片 194 段 → 203 单元，盲测 168 → 170"],
        ["画面页 oN", "每 2 s 取首个达到采样时刻的真实 PTS 帧；灰度平均绝对差 ≥0.04 或距上次保留 ≥10 s 才保留；RapidOCR（最长边 1600、置信度 ≥0.55）；连续保留帧规范化文本相同则合并；纯页码行不进检索文本；近同帧跳过（<0.005）", "start=首帧 PTS，end=下一页起点（或 D）；主片 14 页；真实课 25 页"],
        ["时间窗 wN", "宽 12 s、步长 6 s，从 0 开始，首个末端到达 D 的窗口即停止；ASR 按语句中点入窗；OCR 按显示区间与窗口正长度相交入窗", "demo 14 窗；主片 126；盲测 89；真实课 99；首窗 [0,12000)"],
        ["命中锚点", "主证据单元落在窗口内：ASR 取语句起点；OCR 取 max(页面起, 窗口起)", "用于 Hit@1 / Hit@3；右边界不外延"],
        ["预播点 seek", "`seek_ms = max(0, anchor_ms − 1000)`；点击证据卡时设置 `currentTime = seek_ms / 1000`，`seeked` 后读回并校验误差 ≤1 s", "`seek_ms` 写入每条命中；播放器有超时与误差校正"],
        ["排序与去重", "分数降序 → 锚点升序 → 窗口起点 → 单元 ID；同一主单元或锚点相距 <8000 ms 的候选跳过；top_k 默认 3", "T02 同页去重；T04 覆盖 7999/8000 ms 边界"],
    ],
    [2.1, 10.6, 3.7],
    "证据对象、生成规则与时间语义",
    note_text="注：保留 2 s 采样延迟的实例见 4.5 节 q01（真实页从 45 s 开始，OCR 首见 46 s）；测试 T06 规定锚点 500 ms 时 seek 下限为 0，锚点等于右边界不算命中。",
    font_size=8.2,
    keep_together=True,
)

h("2.4　四种检索模式与融合", 2)
para(
    "系统保留一个无模型的字面基线，再对语音与画面两路向量检索做单路与融合对照（表 8）。字符二元组 Jaccard[8] 反映“原词复现”；BGE 余弦反映“语义相近”，"
    "对改述与同义表述更宽容。融合不引入可学习参数：两路都有时取 0.8×强路 + 0.2×弱路，只有一路时直接用该路原分，避免单路缺失的视频被强行拉低。",
)
formula("J(q, u) = |B(q) ∩ B(u)| / |B(q) ∪ B(u)|　　　　　　　　　　　　　　(1)")
formula("S_c(w) = max_{u ∈ w, kind(u)=c} cos(e(q), e(u))，c ∈ {asr, ocr}　　　　(2)")
formula("S_fusion(w) = 0.8 · max(S_asr, S_ocr) + 0.2 · min(S_asr, S_ocr)　（两路都有）　(3)")
para(
    "其中 B(·) 为字符二元组集合（单字查询按单字），e(·) 为 BGE 的 512 维 L2 归一化向量，q 为查询、u 为证据单元、w 为时间窗；"
    "若某路缺失，式 (3) 退化为另一路的原分。排序与去重规则见 2.3 节；阈值判定见 2.5 节（首条最终分 ≥ 阈值为 ok，否则 weak；无候选为 empty）。",
    indent=True,
)
table(
    ["模式", "窗内得分定义", "说明"],
    [
        ["keyword 关键词", "各单元与查询的字符二元组 Jaccard 最大值（式 1）；零分不返回", "无模型、确定性基线，用来检验“只靠字面能走多远”"],
        ["asr 仅语音", "窗内 ASR 单元的 BGE 余弦最大值（式 2）", "只看口播转写；同音错字会直接进入证据"],
        ["ocr 仅画面", "窗内 OCR 页的 BGE 余弦最大值（式 2）", "只看课件文字；老师没念、屏幕写了的词在这里才有"],
        ["fusion 语音+画面", "式 (3)：0.8×强路 + 0.2×弱路；单路取原分", "强路决定主证据，弱路作同窗上下文；仍可能被强路带偏（4.5 节）"],
        ["排序 / 阈值", "分数降序、锚点升序、窗口起点、单元 ID；阈值由 dev 校准（表 10）", "阈值未校准或低于阈值为 weak；无候选 empty；不把分数当正确概率"],
    ],
    [2.6, 8.2, 5.6],
    "四种检索模式与融合公式",
    font_size=8.8,
)

h("2.5　阈值校准与冻结协议", 2)
para(
    "评测遵循“开发集选阈值、测试集只报告”的协议（表 9）。开发集由 demo 8 题与 lecture_main 16 题组成（24 题：正例 18、无答案 6）；"
    "测试集为独立主题的 blind_test 30 题（正例 24、无答案 6，五题型各 6 题）。测试视频的题面在冻结前没有参与任何阈值或参数选择。"
    "相对设计书[10]原定“dev 8 题”的调整已如实写明：90 秒的 demo 只有 4 页，8 题定阈值过不稳，因此并入同样只作 dev 的 lecture_main 16 题。",
)
table(
    ["划分", "视频", "题量", "题型构成", "用途"],
    [
        ["dev 开发集", "demo（8 题）+ lecture_main（16 题）", "24（正例 18 + 无答案 6）", "exact 4 / paraphrase 5 / screen 5 / mixed 4 / absent 6", "只用于阈值校准与错误诊断；不报告“调后 dev 成绩”"],
        ["test 冻结测试", "blind_test（独立主题：NLP 文本表示与注意力）", "30（正例 24 + 无答案 6）", "exact / paraphrase / screen / mixed / absent 各 6", "冻结后只跑一次（run_id=test_frozen_v1）；不改题、不删失败"],
        ["真实素材外测", "公开课节选（李宏毅 CNN 第 9 讲 07:30–17:30）", "24（正例 18 + 无答案 6）", "exact 4 / paraphrase 5 / screen 5 / mixed 4 / absent 6", "项目组事后标注；另账，不计入 54 题主指标，不参与阈值"],
    ],
    [1.9, 4.3, 3.1, 3.8, 3.3],
    "开发集、测试集与真实素材的划分",
    note_text="注：dev/test 按视频分开；blind_test 的 30 题在冻结前未用于阈值或参数选择；真实素材外测由项目组依据幻灯片与 ASR 事后标注，非独立盲标，单列于 4.7 节。",
    font_size=8.1,
)
para(
    "对每个模式，候选阈值取开发题首条最终分的去重值，再加“略高于最大值”的一档；目标函数为“正例（首条命中且 top1 ≥ 阈值）的通过比例”与"
    "“无答案（top1 < 阈值或空）的拦截比例”的算术平均；同分取较高阈值。选定阈值及校准目标见表 10 与图 3。阈值、题目哈希、流水线配置一并写入 "
    "`reports/calibration.json`，并绑定 `config_hash=9381f982d2a9bddb`（`pipeline_version=1.1`、模型修订号、ASR/OCR/embedding/rank 参数；不含主机、路径与大小上限）。",
)
table(
    ["模式", "选定阈值", "目标值", "正例通过（首条命中且过阈）", "无答案拦截"],
    [
        ["keyword", "0.090909", "0.8889", "14/18（77.8%）", "6/6（100%）"],
        ["asr", "0.626074", "0.7500", "9/18（50.0%）", "6/6（100%）"],
        ["ocr", "0.460282", "0.8056", "11/18（61.1%）", "6/6（100%）"],
        ["fusion", "0.482824", "0.9167", "15/18（83.3%）", "6/6（100%）"],
    ],
    [2.3, 2.7, 2.2, 4.7, 3.5],
    "开发集阈值校准结果（dev 24 题：正例 18、无答案 6）",
    note_text="注：目标值 =（正例通过比例 + 无答案拦截比例）/2；同分取较高阈值。在线检索仅当索引的 config_hash 与 calibration.json 一致时才应用阈值，否则一律 weak。",
    font_size=8.8,
    align_center_cols={1, 2, 3, 4},
)
figure(FIG / "fig3_calibration.png", "开发集阈值校准曲线（fusion 与 ocr；横轴阈值，纵轴比例）", width=14.6)
para(
    "冻结测试要求 `calibration.json` 存在且 config_hash 当前有效，才允许运行 `--frozen`；本次冻结运行 `run_id=test_frozen_v1`，"
    "输出了 `reports/test_frozen_v1/summary.json`、`predictions.jsonl`（120 条 = 30 题 × 4 模式）与 `config.json`。评测过程中每模式先热身一遍（不计时），"
    "再逐题重复 3 次取中位延迟；全部失败题保留在分母与逐题明细中。",
)

h("2.6　索引版本、缓存与恢复", 2)
para(
    "索引与运行元数据分两层保存：SQLite 保存可查询的结构化记录（6 张表，表 11），`data/videos/{video_id}/{rev}/` 保存不可变产物（表 12）。"
    "每次上传按文件 SHA-256 去重：处理中返回原任务；已就绪且配置一致返回 200 与 `cache_hit=true`；失败/中断返回失败任务并指向重试入口；配置变化则新建 rev 重跑，"
    "旧 rev 在新 rev 发布前保持可读。任务状态为 queued → processing → ready/failed/interrupted；启动时 processing 转 interrupted、queued 重新入队。"
    "重试复用同 rev 已完成阶段（实测 OCR 被中断后重试，直接复用 7 分钟的 ASR 结果）；只有 manifest、行数、ID 校验全部通过，才在一个 SQLite 事务内切换 active_rev 并置 ready。",
)
table(
    ["表", "保存内容"],
    [
        ["videos", "视频 ID、显示名、SHA-256、时长、源文件路径、active_rev、创建时间"],
        ["jobs", "任务 ID、video_id、rev、state、stage、elapsed_ms、error_code/error_message、warnings、config_hash"],
        ["revisions", "(video_id, rev)、config_hash、manifest 索引、可用通道、创建时间"],
        ["units", "(video_id, rev, unit_id)、kind（asr/ocr）、start_ms、end_ms、text、norm_text、frame_id"],
        ["frames", "(video_id, rev, frame_id)、pts_ms、end_ms、图像路径、OCR 行与置信度"],
        ["windows", "(video_id, rev, window_id)、start_ms、end_ms、窗内 ASR/OCR 单元与分数"],
    ],
    [2.8, 13.6],
    "SQLite 的 6 张表及其职责",
    font_size=8.7,
)
table(
    ["文件 / 目录", "内容"],
    [
        ["probe.json", "PyAV 探测结果：容器、时长、视频/音频编码、分辨率、帧率、音轨起点"],
        ["asr.jsonl / asr.meta.json", "语音单元原文、起止毫秒、词时间戳；模型/参数/耗时/语言概率"],
        ["ocr.jsonl / ocr.meta.json", "逐帧 OCR 行与置信度、页面合并、保留帧时间；候选数/跳过数/OCR 调用数"],
        ["frames/", "保留下来的关键帧 JPEG（按 frame_id 命名），通过 /frames/{id}?rev= 读取"],
        ["units.jsonl", "合并后的证据单元（aN 与 oN）：kind、起止、文本、frame_id、row_no"],
        ["windows.jsonl", "12 s/6 s 窗口：起止、入窗的 ASR/OCR 单元与通道分数"],
        ["vectors.npy / row_ids.json", "BGE 的 512 维归一化向量；向量行 → 单元 ID 的映射（支持长文切块）"],
        ["manifest.json", "版本、时长、channels、config_hash、pipeline_config、模型修订、counts、timings、warnings"],
        ["error.json（失败时）", "错误码、中文信息与 traceback；全过程日志在 data/logs/pipeline.log"],
    ],
    [4.0, 12.4],
    "单个索引版本（rev）目录的产物",
    font_size=8.7,
    keep_together=True,
)

h("2.7　长视频的 OCR 采样取舍", 2)
para(
    "对 10 分钟以上的教学视频逐帧 OCR 不可行；完全不采样又会漏页。方案在“不漏页”与“成本可控”之间做了四项取舍（表 13）：固定 2 s 节拍并用画面差判页，"
    "缓慢变化时最多 10 s 强制一次；连续帧文本相同则合并为同一页；纯页码行不参与检索与合并；与上一保留帧几乎相同的画面不再重复 OCR。"
    "这些规则都是图像/文本启发式，不属于深度学习，但直接决定索引规模与成本。",
)
table(
    ["参数 / 规则", "取值", "作用与实测效果"],
    [
        ["采样节拍", "2000 ms", "每 2 s 取“首个达到采样时刻的真实 PTS 帧”，保留实际时间；主片 18,925 帧只触发 14 次 OCR"],
        ["判页阈值", "灰度平均绝对差 ≥0.04（320×180）", "画面变化才保留新帧；避免同一静态页反复 OCR"],
        ["强制 OCR", "距上次保留 ≥10 s", "防止缓慢变化（逐条动画）完全漏检"],
        ["OCR 输入 / 过滤", "最长边 ≤1600 px；置信度 ≥0.55", "RapidOCR CPU；真实课低置信行 10 行被过滤"],
        ["同页合并", "连续保留帧规范化文本相同 → 合并", "保留首图、延长显示区间，避免一页拆成多页"],
        ["纯页码过滤", "`1`、`1/4`、`1 /4`、`第 3 页` 等不进入检索文本与合并键", "修复 demo 因页码 OCR 抖动出现 5 页的问题（5 → 4 页）"],
        ["近同帧跳过", "与上一保留帧灰度差 <0.005 不重复 OCR", "真实课 300 个候选帧 → 25 次 OCR，跳过 265 帧（290.6 s）"],
        ["噪声观察", "0/1 网格被识别为大量孤立 token", "真实片段共 452 个孤立 0/1 token（单页 33–36 个）；仅在展示层清理，索引文本未动（避免改变已冻结指标）"],
    ],
    [2.7, 5.5, 8.2],
    "画面抽帧、判页与 OCR 采样规则",
    note_text="注：主片 14 页的 OCR 用时 57.7 s；真实课 25 页 OCR 用时 290.6 s（与同机其他任务并行，数值偏高）。演示 demo 的 OCR 调用由 10 次降至 4 次，是页码过滤与近同帧跳过共同作用的结果。",
    font_size=8.2,
)

h("2.8　深度学习模型与技术选型", 2)
para(
    "本项目的深度学习技术集中在三处：**Whisper-small[1,2] 做语音识别、RapidOCR[3–5] 做课件文字识别、BGE-small-zh-v1.5[6,7] 做语义向量检索**（表 14）。"
    "三者都是预训练模型，只做 CPU 推理，不训练、不微调；选型优先考虑中文、离线、体积与普通笔记本可运行。其余技术组件如表 15 所示。关键设计取舍（备选、选择与依据）见附录 D 表 37；与生成式问答、字幕搜索等方案的定位对比见附录 D 表 38。",
)
table(
    ["环节", "模型", "架构 / 技术", "输入 → 输出", "配置 / 修订"],
    [
        ["语音识别", "faster-whisper-small\n(Systran/faster-whisper-small)", "Whisper-small：Encoder–Decoder Transformer；80 维 log-Mel；词级时间戳；beam search；VAD", "16 kHz 单声道音频 → 带起止毫秒的语音句", "CPU int8；zh；beam 3；vad=true；修订 536b0662…；约 486 MB"],
        ["画面文字", "RapidOCR\n(rapidocr-onnxruntime 1.4.4)", "PP-OCR 系列：文本检测（DBNet 类）+ 文本识别（CNN/Attention）+ 方向分类；ONNX Runtime", "关键帧（最长边 ≤1600 px）→ 文本行 + 置信度", "CPU；2 s 采样 / 判页 0.04 / 10 s 强制 / 置信 0.55；模型随包"],
        ["语义向量", "BGE-small-zh-v1.5\n(BAAI/bge-small-zh-v1.5)", "BERT 类 Transformer 编码器；对比学习预训练；512 维 L2 归一化；查询前缀；余弦相似度", "查询 / 文本块 → 512 维向量", "CPU；384 token 切块 / 32 重叠；修订 7999e1d3…；约 96 MB"],
    ],
    [1.7, 3.4, 4.7, 3.5, 3.1],
    "项目中使用的三个深度学习模型",
    note_text="注：以上均为预训练模型推理，本项目没有重训或微调模型，也没有改网络结构；keyword 为无模型基线，融合权重、窗口与阈值为规则/校准参数，不是学习参数。模型来源与许可见表 34。",
    font_size=8.1,
    keep_together=True,
)
table(
    ["类别", "组件与版本", "用途 / 说明"],
    [
        ["运行环境", "Windows 11 x64；Python 3.12.9；Node 24.21；16 GB 内存", "开发与验收环境；CPU 推理，不依赖 GPU；venv 位于纯英文路径"],
        ["后端", "FastAPI 0.168.4；Uvicorn；Pydantic；sqlite3；PyAV 19.1.0；NumPy", "11 个接口、Range 流、持久化与解码、向量运算；服务默认监听 127.0.0.1"],
        ["前端", "Vue 3.5.48；Vue Router 4.6.5；Vite 7.3.8；TypeScript 5.9.3", "五页面；原生 `<video>` + Range；无外部字体/CDN；构建产物由 FastAPI 同源托管"],
        ["深度学习推理", "faster-whisper 1.2.1（CTranslate2）；rapidocr-onnxruntime 1.4.4（ONNX Runtime）；sentence-transformers（PyTorch）", "本地 CPU 推理；offline=true；不调用任何外部 API；模型文件由 models/models.json 记录修订号"],
        ["生成 / 测试 / 文档", "pytest 9.2.0；httpx；python-docx；python-pptx；matplotlib；Pillow；imageio-ffmpeg；edge-tts", "测试与验收；生成报告/PPT/图/自制样片；样片语音由 edge-tts 合成，运行时不需要"],
    ],
    [2.1, 7.3, 7.0],
    "技术栈与依赖（实际使用版本）",
    font_size=8.2,
)

# ================================================================ 3 功能说明
h("3　功能说明", 1)
h("3.1　页面构成与用户主流程", 2)
para(
    "前端是一个五页面的单页应用（表 16）：视频库负责导入与状态；证据工作台负责提问、证据卡与回看；实验报告页负责把冻结测试的指标与失败样例摆出来；新增的配套讲义页把视频按课件页编成可下载的书；AI 助教页默认按知识点闯关（基础题本地规则，过关后可选外接 API 拓展题），问一句、排个计划与五角色评议在二级入口（详见 3.5 与附录 F）。"
    "典型流程为：导入 MP4 → 等待 probe → asr → ocr → index 阶段完成 → 打开工作台 → 选择模式并提问 → 阅读证据卡 → 点击回到原片核对 → "
    "在实验页查看该模式在盲测题上的整体表现与失败样例。顶部栏显示“服务在线 · 离线”或“后端未连接”，每 30 s 检测一次 `/api/health`，点击可看 ASR/OCR/BGE 三项就绪状态与设备。",
)
table(
    ["页面", "路由", "主要功能", "关键交互 / 约束"],
    [
        ["视频库", "/", "导入 MP4、上传进度与取消、解析阶段与已用时间、缓存命中、失败重试、打开工作台", "不伪造百分比；每秒轮询；全窗口拖拽；完成后自动刷新列表"],
        ["证据工作台", "/watch/{id}", "播放器、字幕/关键画面页签、四模式提问、证据卡、详情与关键帧、定位回看", "点击卡片/按钮才 seek；`seeked` 校验 ≤1 s；过期响应丢弃；IME 组词不误触"],
        ["实验报告", "/experiments", "运行概览、阈值、核心对照、分题型矩阵、120 行逐题明细（筛选/展开/查看视频）、配置与校准折叠、指标说明", "只读接口真实数据；空分母显示 —；失败行红色标记；不补造指标"],
        ["配套讲义（新增）", "/handout/{id}", "按课件页编排的封面/目录/章节；课件原文、老师原话、关键帧、配套自测；下载 HTML（可打印 PDF）/ Word / Markdown", "严格抽取、不含生成式改写；展示层只去纯页码/0-1 噪声；下载 HTML 自包含关键帧"],
        ["AI 助教 · 知识点闯关（新增，默认）", "/assistant", "按讲义章节解锁；先看知识点，再答基础题；一次全对过关；过关后可选「拓展」；右上角二级入口「问一句 / 排个计划」", "基础题、问一句、计划为本地规则；只有选做拓展题调用外接 DeepSeek API（需网络与本地 Key）；无证据或弱证据只给线索/拒答；计划标注非官方安排"],
    ],
    [2.2, 2.7, 6.3, 5.2],
    "页面构成与功能",
    font_size=8.5,
)

h("3.2　视频库（/）", 2)
para(
    "视频库顶部是大标题与“导入视频”入口，下方是拖放条与视频卡片网格（图 4）。每张卡片显示真实首帧封面、标题、时长，以及“语音 / 画面”两个通道标签；"
    "点击“打开工作台”进入该视频的检索页。卡片的状态与可用操作如表 17 所示。上传与解析的每个阶段都由服务端真实状态驱动，界面不用虚假的百分比进度条。",
)
figure(SHOT / "real-library.png", "视频库：真实首帧封面、通道标签与导入入口", width=15.2)
table(
    ["状态", "卡片显示", "可用操作"],
    [
        ["排队中 queued", "“排队中”、已等待时间、不确定进度条（无百分比）", "继续查看（进入工作台等待）；每秒轮询"],
        ["解析中 processing", "阶段中文 + 阶段码（probe / asr / ocr / index）+ 已用时间", "继续查看；完成后卡片自动就绪"],
        ["已就绪 ready", "真实首帧封面、时长、语音/画面通道标签；重复上传时提示“已复用已有索引”", "打开工作台；同文件重传命中缓存"],
        ["解析失败 failed", "错误码 + 中文 error_message + warnings；retryable 为真时显示重试", "重试解析；查看详情"],
        ["已中断 interrupted", "同上；服务重启时 processing 任务转为 interrupted", "重试解析；复用已完成阶段，不重跑 ASR"],
    ],
    [2.5, 8.2, 5.7],
    "视频卡片的五种状态与操作",
    note_text="注：卡片上的“语音 / 画面”是两路证据通道是否可用：语音 = ASR 语音字幕，画面 = 关键帧 OCR 课件文字。两路都有时 fusion 才使用双路；只有一路时 fusion 退化为该路，缺通道的按钮禁用并给出文字提示。悬停可看完整说明。",
    font_size=8.5,
)

h("3.3　证据工作台（/watch/{id}）", 2)
para(
    "工作台采用左 64% / 右 36% 的两栏布局（图 5）。左侧是原生播放器与两个页签：“字幕”列出 ASR 语句与起止时间，当前播放句高亮；“关键画面”列出保留帧的缩略图与 OCR 文本，"
    "当前画面与命中证据都有标记。右侧是提问区：输入框支持 Enter 提交（中文输入法组词时不误触），下方四模式按钮默认为“语音+画面”，显示结果默认 3 条。"
    "检索完成后出现证据卡（图 6），点击卡片或“回到原片”会跳到 `seek_ms`，`seeked` 后读回实际位置并校验误差 ≤1 s；过期响应不会覆盖新结果。",
)
figure(SHOT / "real-watch.png", "证据工作台：左侧播放器与时间轴，右侧提问与证据卡", width=15.2)
figure(SHOT / "real-watch-detail.png", "证据卡详情：关键帧、窗口/锚点/跳转起点与三路分数", width=15.2)
para(
    "证据卡是本系统的核心展示单元（表 18）。它把“原话或画面原文”与“时间、关键帧、另一路上下文、分数”放在一起，让用户先判断证据是否可信，再决定是否回看。"
    "卡片可展开“详情与关键帧”，查看原帧、窗口、锚点、跳转起点、来源与三路分数（语音 / 画面 / 最终，保留三位小数）；相似度只用于排序，不是正确概率。"
    "弱证据使用暖色徽标与说明条，空结果给出改说法或换模式的入口。",
)
table(
    ["字段", "含义", "来源 / 示例"],
    [
        ["序号与来源", "第几张证据；主证据来自语音（asr）或画面（ocr）", "01 · 画面证据 / 语音证据"],
        ["锚点", "主证据单元在该窗口内的起点", "00:48.0；用于判断是否命中"],
        ["主证据原文", "语音→ASR 原句；画面→OCR 原文（展示层清理 0/1 等噪声，原文仍保留）", "“早停 EarlyStopping, 耐心值5”"],
        ["同窗上下文", "另一路在同一窗内的最高分单元；语音证据→同窗画面，画面证据→同窗语音；过长默认 3 行可展开", "“Simplification 1 3 x3 x3 weights Receptive field”"],
        ["时间窗", "宽 12 s 的窗口起止", "00:48 – 01:00"],
        ["关键帧", "画面证据对应的帧；语音证据无帧时说明“无关联关键帧”", "JPEG 1280×720；由 /frames/{id}?rev= 读取"],
        ["三路分数", "语音分数、画面分数、最终分数（三位小数）", "0.521 / — / 0.521；条长仅表示相对高低"],
        ["跳转起点", "`seek_ms = max(0, anchor−1000)`", "00:47.0；点击后从该处播放"],
    ],
    [2.3, 8.7, 5.4],
    "证据卡的字段与含义",
    font_size=8.4,
)
table(
    ["状态", "触发条件", "界面呈现", "无答案题中是否算误报"],
    [
        ["ok 证据充分", "首条最终分 ≥ 该模式阈值（且已校准）", "绿色“证据充分”徽标；结果按分数排序", "是（无答案题返回 ok 即误报）"],
        ["weak 弱证据", "未校准，或首条最终分 < 阈值", "橙色“弱证据 · 请核对原文”徽标 + 一句说明条", "否"],
        ["empty 无结果", "该模式无候选返回", "“没有找到证据” + 换说法 / 换模式引导", "否"],
    ],
    [1.9, 4.8, 6.1, 3.6],
    "检索结果的三种状态",
    note_text="注：“证据充分”不等于“首条正确”：冻结 test 中 3 道题 status=ok 但首条锚点错（4.5 节）；bt13 首条对却为 weak。界面与报告都保留这两类样例。",
    font_size=8.4,
)

h("3.4　实验报告页（/experiments）", 2)
para(
    "实验报告页只读取 `/api/experiments/latest`（即 `reports/test_frozen_v1/` 与 calibration 的聚合），不补造任何指标（图 7）。页面从上到下为："
    "运行信息（run_id、生成时间、测试集、四模式阈值）；核心对照表（四模式 × Hit@1/Hit@3/无答案误报率/正例拒答率/定位误差中位/延迟中位与 P95/样本数）；"
    "分题型矩阵（可切 Hit@1 / Hit@3，无答案列固定显示误报率）；逐题明细（120 行 = 30 题 × 4 模式，可按模式、题型、只看失败筛选，可展开标注区间与 hits，"
    "可点“查看视频”带 query 与模式跳回工作台）；配置快照与校准记录以折叠区呈现；底部保留指标说明。空分母显示“—”，失败行有红色底与 ✗ 标记。",
)
figure(SHOT / "real-experiments.png", "实验报告页：运行信息、阈值与四模式核心对照", width=15.2)

h("3.5　新增学习功能：配套讲义与 AI 助教（2026-12-29）", 2)
para(
    "在“检索—证据卡—回看”之外，项目于 2026-12-29 增加了两个面向“期末速成/复习”的页面：配套讲义（`/handout/{id}`）与 AI 助教（`/assistant`）。"
    "前者把视频按课件页编排成一本可下载的书；后者默认以知识点闯关组织复习，过关后可选外接大模型 API 出的拓展题。"
    "两者与核心检索共享同一套视频、时间轴与原文证据；详细规则、截图与边界见附录 F。",
)
bullet(
    "**配套讲义（视频 → 一本书）：**严格按课件页成章：课件 OCR 原文 + 老师 ASR 原话 + 关键帧，不生成、不改写、不引入视频外内容；可下载 HTML（自包含、可打印 PDF）/ Word / Markdown，书末为本题库配套自测（demo 6 题）。每段原文与关键帧均可回到原片核对。",
)
bullet(
    "**AI 助教 · 知识点闯关：**默认入口是学习地图：按讲义章节解锁，先看 2–4 个课件原文知识点，再做 2 道基础题；答错先给原文依据并可回原片，整轮一次全对才过关。基础题由本地规则从 OCR 原文模板生成，答案、依据与时间范围均可核对；进度保存在浏览器 localStorage。",
)
bullet(
    "**外接 API 拓展题：**每章过关后可做 1 道选做的四选一应用题。默认调用外接 DeepSeek API（OpenAI 兼容，`https://api.deepseek.com` / `deepseek-chat`，实测约 1–2 秒），由服务端校验题面、选项、答案与原文依据；选项带问号或“不，…”等自我更正、依据不匹配、布尔答案等不合格输出会被拒绝并重试一次。它不计入过关，未配置 Key、断网、401/403、429、超时都只影响拓展题，界面给出可读提示；不保留本地千问/Ollama 回退。",
)
bullet(
    "**密钥与隐私：**Key 只从项目根目录 `.env` 读取（`TIMESEEK_LLM_API_KEY`），`.env` 已被 `.gitignore` 忽略且不进源码 ZIP；`config.json` 只保存 provider / base_url / model / api_key_env / max_tokens / timeout_s，不含密钥。选做拓展题只外发本章知识点文本（来自课件 OCR），不发送视频、音频或整门课程；不希望外发时不配置 Key 即可。基础题、讲义、问一句、排计划全程本地规则，断网可用。",
)
bullet(
    "**问一句 / 排个计划：**「问一句」「排个计划」收在页面右上角二级入口；五个本地规则角色（检索员 / 课程助教 / 事实核查员 / 学习规划师 / 评议主席）负责答疑评议、同学回答评议与学习计划。答疑只摘录原文，弱证据只给线索，无证据拒答。计划把章按 N 天均分；自测题优先按标注页归章（缺页时按重叠最长、边界不重复）；预算按每天最忙的一天判断，复盘时长计入总用时，超时指出日期与分钟数。它不是教师官方安排。",
)
para(
    "验证：真实外接 API 对 4 章 demo 出题约 1–2 秒；计划在 4 段视频 × 9 种天数 × 8 种每日分钟数共 288 组组合上，42 道自测题归章 0 不一致、每日预算与总用时 0 错判；"
    "浏览器完整流程（答错→依据→再练→过关→拓展题）通过，`pytest` 74 项全过（含 4 项补充统计边界与 3 项学习计划回归），真实 UI e2e 26/26、mock 28/28。"
)

h("3.6　前端工程与交互可靠性", 2)
para(
    "前端基于 Vue 3.5 + TypeScript 5.9 + Vite 7.3（19 个源文件、约 14,096 行），不引入 UI 库，图标全部为内联 SVG，字体使用本机思源宋体 / Noto Sans SC，"
    "没有外部字体、CDN 或图片请求，断网也能完整显示。2026-12-27 完成了一次视觉升级：暖纸、墨色、朱砂的编辑式界面，标题用宋体 Heavy，"
    "去掉眉标、编号与英文小标签等模板化小字；实验页的配置与校准改为可折叠；证据卡的 OCR 文本在展示层清理 0/1 网格噪声，同窗画面过长时折叠为 3 行；"
    "修复了“点击刷新后真实封面退回占位字”的组件状态 bug，并加入回归断言。",
)
para(
    "交互可靠性上：快速连续提问使用 AbortController + 请求序号丢弃过期响应；证据卡的选中态用墨色描边与“已选中”文字双编码；"
    "只有用户点击才写播放器 `currentTime`，`timeupdate` 只用于高亮，不反向 seek；`seeked` 后误差 >1 s 会自动校正一次；"
    "窄屏（<960 px）改为纵排，390 px 设备视口实测无横向溢出；上传、解析、失败、空结果、模型未就绪等状态都有文字说明与可操作入口。"
    "前端校验与交互通过 `vue-tsc`、`vite build`、真实后端 UI 套件 26/26 与 mock 套件 28/28。",
)

h("3.7　命令行与复现脚本", 2)
para(
    "网页之外，项目保留同一管线的命令行入口，便于批量建库、复算实验与验收（表 20）。`index_video` 走与网页上传相同的 `UploadService + Queue + Pipeline`；"
    "`evaluate` 只读取已建库索引，不会重新解析或改索引；`e2e_check` 会真实启动/停止 8010 端口服务，上传 `samples/local/new_demo.mp4` 并验证重启复用。",
)
table(
    ["脚本 / 命令", "作用", "产物 / 结果"],
    [
        ["python -m scripts.prepare_models", "按 models/models.json 下载三个模型（仅首次联网）", "models/faster-whisper-small、models/bge-small-zh-v1.5"],
        ["python -m scripts.doctor --offline", "离线自检：BGE 维度/范数、OCR 读字、Whisper 本地加载、PyAV 探测等 8 项", "8/8 PASS（reports/doctor.txt）"],
        ["python -m scripts.index_video --file … --alias …", "与网页上传同一条管线的本地入库（支持 --replace / --title）", "data/videos.json、data/videos/{id}/{rev}/"],
        ["python -m scripts.evaluate --split dev --calibrate", "在 dev 24 题上扫描候选阈值并选定四模式阈值", "reports/calibration.json、dev_predictions.jsonl"],
        ["python -m scripts.evaluate --split test --frozen --run-id test_frozen_v1", "按冻结阈值在 test 30 题上评测（先热身、重复 3 次取延迟中位）", "reports/test_frozen_v1/{summary,predictions,config}.json"],
        ["python -m scripts.question_audit", "核查 54 题的 screen 关键词、目标页 OCR、exact 覆盖等", "reports/question_audit.md"],
        ["python -m scripts.e2e_check --port 8010", "真实 HTTP 全链路验收：启停服务、上传新片、四模式、Range、重启复用", "reports/e2e/e2e_20261222_235223.json（26/26）"],
        ["node web/scripts/ui-e2e.mjs --suite real|mock", "浏览器交互回归：seek、关键帧、IME、过期响应、筛选、上传、重试", "web/screenshots/e2e-report-real.json（26/26）、e2e-report-mock.json（28/28）"],
    ],
    [5.6, 6.2, 4.7],
    "命令行脚本、作用与产物",
    font_size=8.1,
    keep_together=True,
)

# ================================================================ 4 结果验证
h("4　结果验证", 1)
h("4.1　验证框架", 2)
para(
    "验证分四层（表 21）：先确认题目与标注本身对得上素材，再看四模式算法是否有效，随后验证工程链路是否可靠，最后用一段真实公开课检验外部可用性。"
    "每层都留下可复核的产物；正文数字全部来自这些文件，没有手工改数。",
)
table(
    ["层次", "回答的问题", "方法", "产物 / 落点"],
    [
        ["标注层", "题目与目标区间是否与真实素材一致？", "依据样片 manifest 与讲稿构造题目；用真实 ASR/OCR 核对；question_audit 检查 screen 词泄漏与 exact 覆盖", "reports/question_audit.md（54 题；5 个 flags）"],
        ["算法层", "四模式能否命中、是否误报、融合是否必要？", "dev 校准 → 冻结 test；Hit@1/3、无答案误报、拒答、误差、延迟；分题型、Wilson CI、阈值敏感性", "表 23–26；图 3、8、9；reports/test_frozen_v1/"],
        ["系统层", "接口、媒体、队列、恢复与页面是否可靠？", "pytest 74 项；夹具 10/10；HTTP e2e 26/26；doctor 8/8；UI e2e 26/26；mock 28/28；typecheck/build", "表 27；reports/；web/screenshots/e2e-report-*.json"],
        ["真实素材层", "真实课程视频能否使用？边界在哪？", "公开课 10 分钟节选；24 题（18 正例 + 6 无答案）外部抽测；四模式；失败/噪声归因", "表 28；4.7 节；reports/real_ext_v1/"],
    ],
    [1.9, 5.2, 5.8, 3.4],
    "四层验证框架",
    font_size=8.3,
)

h("4.2　样片、题库与标注核查", 2)
para(
    "受控实验使用 4 段自制样片：demo（90 s，开发/演示）、lecture_main（12:37，开发/长视频）、blind_test（8:56，冻结测试）、new_demo（40 s，上传验收）。"
    "样片均为自绘幻灯片 + edge-tts 合成中文语音，不是真实课堂；每段的时长、页面起止、讲稿与 SHA-256 记录在 `samples/manifest.json`。"
    "题库共 54 题（表 22）：dev 24 题（demo 8 + lecture_main 16），test 30 题（blind_test），五类题型覆盖原词、改述、仅画面、两路上下文与无答案。",
)
table(
    ["题型", "定义", "dev", "test", "合计"],
    [
        ["原词 exact", "问题含口播/画面原句或原词，期望逐字或近逐字命中", "4", "6", "10"],
        ["改述 paraphrase", "用近义表达复述口播内容，不共享原词", "5", "6", "11"],
        ["仅画面 screen", "关键词只在课件中、不在 ASR 转写中（11 题带 screen_terms）", "5", "6", "11"],
        ["两路上下文 mixed", "口播给语义、画面给术语/公式，需结合两路", "4", "6", "10"],
        ["无答案 absent", "视频中不存在答案的校园/生活问题", "6", "6", "12"],
        ["合计", "—", "24（正例 18 / 无答案 6）", "30（正例 24 / 无答案 6）", "54（正例 42 / 无答案 12）"],
    ],
    [2.6, 7.2, 2.4, 2.6, 1.6],
    "题库的题型构成（54 题）",
    note_text="注：题面在冻结后未改；11 道 screen 题的关键词均未出现在 ASR 转写中；其中 10 道的全部 screen_terms 在目标页 OCR 中逐字出现，bt14 的公式项 `√d_k` 被 OCR 写成 `√d k`（其余两项命中）；5 道 exact 题因 ASR 同音错字未逐字出现（二元组覆盖 0.67–0.93），保留并在 4.5 节分析。",
    font_size=8.5,
    align_center_cols={2, 3, 4},
    bold_last_row=True,
)
para(
    "`scripts/question_audit.py` 逐题给出目标区间内的 ASR/OCR 文本、四模式原始诊断与判据（`reports/question_audit.md`）。核查发现 5 个 flags，全部是 exact 题："
    "lm02/lm03/bt02/bt04/bt06 的原句在 ASR 中出现同音或近音错字（如“过拟合 → 过你何”“正则化 → 政策化”），二元组覆盖率 0.93/0.86/0.82/0.67/0.77。"
    "没有改题面，也没有把这些题挪出测试集；它们同时是 4.5 节失败分析的一部分。"
    "核查同时确认：11 道 screen 题的 screen_terms 均未出现在 ASR 转写中；其中 10 道的全部词项在目标页 OCR 中逐字出现，bt14 的公式项 `√d_k` 被 OCR 写成 `√d k`（其余两项命中）。",
)

para(
    "**数据泄漏与口径检查：** dev（demo、lecture_main）与 test（blind_test）使用不同视频、不同主题；题目 ID 与目标区间无重复；阈值只用 dev 选出，blind_test 在冻结前未用于任何参数选择；"
    "`evaluate --frozen` 会校验 calibration 的 `config_hash` 与当前流水线一致后才允许运行；真实素材外测（real_ext_v1）使用独立 `run_id` 与 `--no-latest`，不覆盖 `test_frozen_v1` 或 `reports/latest.json`；"
    "所有测试题、无答案题与失败样例均保留在 `predictions.jsonl` 中。",
)

h("4.3　冻结测试主结果", 2)
para(
    "冻结测试 run_id=`test_frozen_v1` 在 blind_test 的 24 道正例与 6 道无答案题上一次性报告（表 23、图 8）。四个模式的阈值来自 dev（表 10），"
    "无答案题不计入 Hit@1/Hit@3，只统计误报；正例拒答率为正例中返回 weak 或 empty 的比例。",
)
table(
    ["模式", "Hit@1", "Hit@3", "无答案误报率", "正例拒答率", "首条误差中位", "延迟中位 / P95", "样本（正例 / 无答案）"],
    [
        ["关键词 keyword", "75.0%", "95.8%", "0.0%", "16.7%", "0 ms", "6 / 8.0 ms", "24 / 6"],
        ["仅语音 asr", "70.8%", "87.5%", "0.0%", "41.7%", "0 ms", "36 / 39.1 ms", "24 / 6"],
        ["仅画面 ocr", "79.2%", "95.8%", "0.0%", "8.3%", "0 ms", "36 / 39.6 ms", "24 / 6"],
        ["语音+画面 fusion", "83.3%", "100.0%", "0.0%", "4.2%", "0 ms", "37 / 40.6 ms", "24 / 6"],
    ],
    [2.7, 1.6, 1.6, 2.1, 2.0, 1.8, 2.3, 2.2],
    "冻结 test 主结果（24 正例 + 6 无答案；run_id=test_frozen_v1）",
    note_text="注：config_hash=9381f982d2a9bddb；split=test；阈值见表 10。延迟为服务端检索耗时（先热身一遍，再每题 3 次取中位）；不含解析与首次模型加载。n=24 正例时 1 题≈4.2 个百分点；Wilson 95% CI（Hit@1）：keyword 55.1–88.0%、asr 50.8–85.1%、ocr 59.5–90.8%、fusion 64.1–93.3%；fusion Hit@3 为 86.2–100%。模式差异不显著，只作趋势参考；MRR@3、oracle 与配对检验见正文及附录 D 表 39。",
    font_size=8.4,
    align_center_cols={1, 2, 3, 4, 5, 6, 7},
)
figure(FIG / "fig4_hit_bars.png", "冻结测试四种模式 Hit@1 / Hit@3（真实运行结果，n=24 正例）", width=12.6)
para(
    "读法如下。第一，**fusion 综合最好但并非每题最好**：Hit@1 83.3%、Hit@3 24/24，无答案 0/6 误报、正例仅 1/24 被判 weak；"
    "但 exact 题上 keyword/asr 为 100% 而 fusion 为 83.3%，改述题上 ocr 83.3% 高于 fusion 66.7%（表 24）。"
    "第二，**无模型的 keyword 基线并不弱**（Hit@1 75.0%、Hit@3 95.8%），说明课程问答里“原词复现”本来就占很大比例；语义模型的价值主要在改述与两路上下文。"
    "第三，**证据强 ≠ 首条对**：fusion 有 3 道 ok 但首条错（bt06/bt09/bt10），另有唯一 weak 正例 bt13（首条错但 top3 命中）；这些题全部保留。"
    "第四，样本量小：24 道正例下，四模式 Hit@1 的 95% 置信区间大幅重叠，不能据此断言谁“显著更好”。",
)

para(
    "**补充统计（`scripts/extra_stats.py`，从同一份 predictions 重算；详见附录 D 表 39）：** MRR@3 为 fusion 0.910、ocr 0.868、keyword 0.833、asr 0.785；"
    "oracle 上界（asr 或 ocr 取优）达到 24/24，而 fusion 20/24，差距 4 题（16.7 个百分点）——这只是诊断上界，不是可实现成绩，但说明瓶颈更可能在融合/排序，而不是单路模型。"
    "配对 McNemar 精确检验：fusion 对 keyword 3 胜 1 负（p=0.625）、对 asr 4 胜 1 负（p=0.375）、对 ocr 4 胜 3 负（p=1.000），均不显著。"
    "status=ok 时首条正确率：fusion 20/23（87.0%）、ocr 18/22（81.8%）、keyword 17/20（85.0%）、asr 13/14（92.9%，但其正向拒答率高达 41.7%，属保守策略）。"
    "fusion 四道错题的首条偏离距离分别为 bt09 280.5 s、bt13 190.3 s、bt10 71.1 s、bt06 41.9 s（表 26）。"
    "另：真实素材外部抽测（4.7 节）的 oracle 为 17/18、fusion 15/18，差距缩小到 2 题——方向与受控实验一致，但样本更小，只作旁证。",
)

h("4.4　分题型分析与阈值敏感性", 2)
para(
    "按题型拆开后（表 24、图 9），差异比总表更有信息量。**仅画面题**（关键词只在课件上、ASR 中完全不出现）上，仅语音 16.7%、仅画面 100%、fusion 83.3%——"
    "这是“画面信息有用”的直接证据。**改述题**上仅画面 83.3% 高于 fusion 66.7%：当口播本身被改述、又夹带 ASR 错字时，融合的 0.8 权重反而可能拖累语义匹配。"
    "**两路上下文题** fusion 为 100%，原词题 keyword/asr 为 100%，无答案四模式均为 0/6 误报。",
)
table(
    ["模式", "原词 exact", "改述 paraphrase", "仅画面 screen", "两路上下文 mixed", "无答案误报率"],
    [
        ["关键词 keyword", "100.0", "66.7", "66.7", "66.7", "0.0"],
        ["仅语音 asr", "100.0", "66.7", "16.7", "100.0", "0.0"],
        ["仅画面 ocr", "50.0", "83.3", "100.0", "83.3", "0.0"],
        ["语音+画面 fusion", "83.3", "66.7", "83.3", "100.0", "0.0"],
    ],
    [2.9, 2.6, 2.6, 2.6, 2.6, 2.7],
    "分题型 Hit@1（%）与无答案误报率（每题型 6 题）",
    note_text="注：前五列为 Hit@1（%），最后一列为无答案误报率（%）。每格分母均为 6 题；1 题 ≈ 16.7 个百分点，因此单格差异不宜过度解读。",
    font_size=8.8,
    align_center_cols={1, 2, 3, 4, 5},
)
figure(FIG / "fig5_type_heatmap.png", "分题型 Hit@1 矩阵（每题型 6 题；颜色越深越高）", width=12.2)
para(
    "阈值敏感性用于检查结论是否靠偶然的阈值（表 25）。fusion 在 0.433–0.533 区间结果完全稳定：首条命中且过阈 20/24、过阈但首条错 3 道、弱/空 1 道、无答案误报 0/6；"
    "把阈值降到 0.383 时，无答案误报从 0/6 升到 3/6；升到 0.583 时，正确接受降到 18/24。对 asr 来说，阈值从 0.6261 降到 0.5761 可把“首条命中且过阈”从 13/24 提到 16/24，"
    "弱/空从 10 降到 6，无答案误报仍 0/6；对 keyword 把阈值降 0.05 可把 17/24 提到 18/24，但开始出现 1/6 误报。"
    "这些是事后诊断，不用于改阈值；它说明 dev 选出的 asr 阈值对 test 偏保守、fusion 阈值处在稳定区间。",
)
table(
    ["fusion 阈值", "首条命中且过阈", "过阈但首条错", "弱证据 / 空", "无答案误报"],
    [
        ["0.383", "20/24", "4", "0", "3/6"],
        ["0.433 – 0.533", "20/24", "3", "1", "0/6"],
        ["0.4828（选定）", "20/24", "3", "1", "0/6"],
        ["0.583", "18/24", "2", "4", "0/6"],
    ],
    [2.8, 3.5, 2.8, 2.7, 2.8],
    "fusion 阈值敏感性（基于同一份冻结 `predictions.jsonl` 重算）",
    note_text="注：此表只用于事后诊断，不改变表 10 的选定阈值。asr 与 keyword 的敏感性见正文；两者变化的共同点是“降阈值多接受正确题，但可能引入误报”。",
    font_size=8.7,
    align_center_cols={0, 1, 2, 3, 4},
)

h("4.5　失败样例与误差归因", 2)
para(
    "冻结测试中值得逐条解释的样例列于表 26：bt06/bt09/bt10 是“status=ok 但首条锚点错”，bt13 是 fusion 唯一 weak 正例，q01 是开发集里的窗口效应，"
    "new_demo 则展示阈值从旧素材迁移到新素材时的偏差。",
)
table(
    ["题号", "题型", "目标区间（页）", "fusion 首条（状态）", "OCR 单路首条", "归因"],
    [
        ["bt06", "exact", "489.72–536.32 s（14）", "447.78 s，0.673，ok，错", "448.0 s，0.609，错；top3 命中 492 s", "ASR 在 447.78 s 的错页同位分 0.673 高于正确句 0.662；仅语音首条 530.31 s 正确（0.715）"],
        ["bt09", "paraphrase", "181.2–224.32 s（6）", "504.83 s，0.628，ok，错", "182.0 s，0.589，对", "ASR 错误句 0.691 把 504.8 s 顶到第一；正确 OCR 仅以 0.586 排第二；top3 命中 186 s"],
        ["bt10", "paraphrase", "303.96–343.48 s（9）", "414.59 s，0.579，ok，错", "304.0 s，0.500，对", "ASR 错误页（0.609）被融合，正确页 304.2 s 排第二；top3 命中"],
        ["bt13", "screen", "31.6–67.4 s（2）", "257.72 s，0.426，weak，错", "32.0 s，0.405，对但 weak", "OCR 0.405 被 ASR 0.426 压过；fusion 首条低于阈值，成为唯一 weak 正例（top3 含 32.0 s）"],
        ["q01（dev）", "screen", "45–65 s（3）", "48.0 s，0.521，命中", "46.0 s，0.521，命中", "同一 OCR 页：含弱 ASR（0.323）的窗融合 ≈0.8×0.5215+0.2×0.323≈0.482；48 s 窗已无 ASR、取 OCR 单路 0.5215，fusion 首选 48 s（同页靠后，仍命中）"],
        ["new_demo（迁移）", "—", "—", "“知识蒸馏”：12.0 s，0.469，weak（首条对）", "12.0 s，0.481，ok", "全局阈值 0.483 略高于该片得分；同片“剪枝与量化”0.598 ok。说明阈值跨素材迁移偏保守"],
    ],
    [1.6, 1.7, 2.4, 3.5, 3.0, 4.2],
    "典型失败样例、可复核数值与归因",
    note_text="注：数值取自 reports/test_frozen_v1/predictions.jsonl 与 dev_predictions.jsonl；new_demo 为 2026-12-23 在线检索实测。q01 说明“fusion 选到同页更靠后的锚点”并不是错，但会影响首条定位与体验。",
    font_size=7.9,
    keep_together=True,
)
para(
    "归因可归纳为四类。**其一，强路带偏**：bt06/bt09/bt10 的仅语音首条分别为 530.31 s（对）、504.83 s（错）、414.59 s（错），其中 bt06 的 ASR 错页 0.673 仅比正确句 0.662 高 0.011；"
    "bt09/bt10 的仅画面首条正确，说明“单路正确、融合反而错”并非模型整体失效，而是 0.8 强权重让 ASR 的错误高分压过了正确的 OCR 候选。"
    "**其二，低分正确候选被阈值拒答**：bt13 的 OCR 0.405 是首条正确，但低于 ocr 阈值 0.460；fusion 0.426 也低于 0.483。**其三，ASR 与 OCR 的系统误差**：ASR 对男声、英文术语与繁体口音敏感"
    "（如 neuron→NewRoll、kernel size→carnal size、过拟合→过你何）；OCR 对公式、上下标与 0/1 网格不稳定（λ→入、3×10⁷→3×107）。**其四，阈值迁移**：new_demo 上“知识蒸馏”首条正确却 0.469<0.483 被判 weak。"
    "这些边界共同说明：证据卡必须保留“回原片核对”，阈值只能提示证据强弱，不能替代人工核对。",
)

h("4.6　工程验证与复现结果", 2)
para(
    "工程层验证包括单元测试、参考夹具、离线自检、真实 HTTP 端到端、浏览器交互回归与构建检查（表 27）。两套 e2e 容易混淆：`scripts/e2e_check.py` 是不带浏览器的真实 HTTP 验收（26 项）；"
    "`web/scripts/ui-e2e.mjs` 是 Edge headless + CDP 的页面交互回归（真实后端 26 项、mock 28 项）。数字均来自本轮实际运行产物。",
)
table(
    ["检查项", "对象 / 命令", "结果"],
    [
        ["单元测试", "pytest（tests/ 11 个文件）", "74 项全部通过（reports/pytest.txt）"],
        ["排序参考夹具", "docs/handoff/check_ranking.py --module app.services.rank", "10/10 passed（reports/check_ranking.txt）"],
        ["离线自检", "scripts.doctor --offline", "8/8 PASS（reports/doctor.txt）"],
        ["真实 HTTP e2e", "scripts.e2e_check --port 8010", "26/26：上传 39.96 s 新片→73.3 s ready；时间轴/关键帧/Range 200·206·416/四模式/重启复用"],
        ["UI 真实套件", "web/scripts/ui-e2e.mjs --suite real", "26/26：seek 误差 0 ms、关键帧加载、IME 防误触、过期响应丢弃、封面刷新不丢"],
        ["UI mock 套件", "web/scripts/ui-e2e.mjs --suite mock", "28/28：单通道禁用、空结果、筛选/展开/查看视频、重试轮询、上传缓存"],
        ["前端构建", "vue-tsc --noEmit；vite build；verify:dist", "typecheck 通过、build 通过；dist 无 mock 残留、无外部资源"],
        ["补充统计", "scripts.extra_stats", "两份 extra_stats.json：MRR@3 / oracle / McNemar / ok 精度重算一致"],
        ["真实素材外测", "scripts.evaluate_real_ext；reports.latest_experiment 指针优先", "real_ext_v1：24 题；fusion 83.3/94.4%、误报 0/6；--no-latest 不改写 latest；/experiments 仍为 test_frozen_v1"],
        ["ASR 领域提示消融", "scripts.asr_prompt_ablation", "dev-only：baseline / prompt / hotwords 三组；不改 test（附录 D 表 41）"],
        ["解析耗时", "manifest timings（CPU 实测）", "new_demo 70.9 s；lecture_main 418.9 s；blind_test 353.9 s；公开课 610.8 s"],
    ],
    [2.3, 5.9, 8.0],
    "工程验证与复现结果",
    note_text="注：e2e_check 在上传新片时真实解析 73.3 s（含上传/轮询开销），与 manifest 的 70.9 s 属不同计时间隔；UI 套件最新运行于 2026-12-27，对应前端重新构建后的 dist。",
    font_size=8.2,
    keep_together=True,
)

h("4.7　真实素材外部抽测（real_ext_v1，非冻结）", 2)
para(
    "受控实验的样片都是自绘白底课件 + 合成语音，存在“只在自己合成数据上有效”的风险。为检验真实场景，我们取李宏毅《机器学习/深度学习》CNN 第 9 讲（2025 版）"
    "00:07:30–00:17:30 的 600 s 片段（960×720、H.264/AAC、12.18 MB）；解析 611 s，得到 257 条语音单元、25 页 OCR、99 窗、282 行（与表 6 一致）。"
    "该片段 `no_reprint=1`，只保存在本机 `data/` 与 `_analysis/`，不随源码 ZIP、GitHub 或公开页面分发。",
)
para(
    "**标注方式。** 项目组依据该片段的幻灯片与 ASR 文本，按 exact 4、paraphrase 5、screen 5、mixed 4、absent 6 共 24 题（18 正例 + 6 无答案）标注目标页与时间区间；"
    "题目与区间在运行检索前写入 `data/real_ext_v1/questions.jsonl`（附录 E 表 42），随后只运行一次四模式评测（`run_id=real_ext_v1`，`scripts/evaluate_real_ext.py`）。"
    "这是**事后标注、非独立盲标、单片段**的外部检验，不参与阈值/权重选择，也不计入 `test_frozen_v1`；评测沿用同一 `SearchService`、同一 `config_hash` 与同一组冻结阈值。"
    "实现上给 `scripts/evaluate.py` 增加 `--no-latest`，并把 `reports.latest_experiment()` 改为优先读取 `reports/latest.json` 指针（原实现只按时间取最新目录，外测会被误当成官方报告），保证 `/experiments` 仍指向 `test_frozen_v1`。",
)
table(
    ["模式", "Hit@1", "Hit@3", "MRR@3", "无答案误报", "正例拒答", "延迟 中位 / P95"],
    [
        ["关键词 keyword", "33.3%", "44.4%", "0.389", "0.0%", "0.0%", "6 / 7.0 ms"],
        ["仅语音 asr", "61.1%", "72.2%", "0.657", "0.0%", "27.8%", "21 / 25.9 ms"],
        ["仅画面 ocr", "55.6%", "77.8%", "0.648", "0.0%", "11.1%", "21 / 26.9 ms"],
        ["语音+画面 fusion", "83.3%", "94.4%", "0.880", "0.0%", "0.0%", "19 / 23.0 ms"],
    ],
    [2.4, 1.6, 1.6, 1.7, 2.3, 2.1, 3.3],
    "真实公开课外部抽测（real_ext_v1：24 题 = 18 正例 + 6 无答案）",
    note_text="注：24 题 = exact 4 / paraphrase 5 / screen 5 / mixed 4 / absent 6；run_id=real_ext_v1；延迟同口径（热身 + 每题 3 次取中位）。它不属于表 23–24 的 54 题冻结测试；评测脚本为兼容现有 loader，把 `split` 字段写为 test，但题库、报告目录与 run_id 均独立。阈值沿用合成 dev 的冻结值，未在真实素材上调参。",
    font_size=8.6,
    align_center_cols={1, 2, 3, 4, 5, 6},
    keep_together=True,
)
para(
    "**分题型与配对结果：** fusion 在 exact 4/4、screen 5/5、paraphrase 4/5、mixed 2/4 命中；无答案 6 题全部 weak（0 误报）。MRR@3：fusion 0.880 > asr 0.657 > ocr 0.648 > keyword 0.389；"
    "oracle（asr ∨ ocr）17/18，fusion 15/18，差距 2 题（11.1 个百分点）。相对基线，fusion 对 keyword 9 胜 0 负（McNemar p=0.0039）、对 asr 4 胜 0 负（p=0.125）、对 ocr 7 胜 2 负（p=0.180）。"
    "fusion 在 `status=ok` 的 18 题中首条正确 15 题（83.3%）。",
)
para(
    "**失败样例。** fusion 的 3 道错题：rx07（目标 408–490 s；fusion 322.4 s、0.631 错，OCR 单路 408.0 s、0.605 对；hit3 未中）；rx15（目标 256–284 s；fusion 218.8 s、0.718 错，OCR 单路 256.0 s、0.686 对；hit3 命中 258.0 s）；"
    "rx17（目标 576–600 s；fusion 347.3 s 错，ASR 也错，三路首条均未中；fusion hit3 命中 595.1 s）。rx15 与 rx17 说明真实素材的 mixed 题仍会被 ASR 强信号带偏，与受控测试的 bt06/bt09/bt10 属同一模式。",
)
para(
    "**真实噪声。** ASR 把 kernel 念成 carnal/Current/Ternal，neuron 成 NewRoll/Nuron/NewRom，receptive field 偶尔成 Receptive View；OCR 的 0/1 网格在片段中产生 452 个孤立 token（单页 33–36 个），"
    "动画/教鞭移动使 10 分钟片段产生 25 页；水印在合并后 0/25 页残留；公式/上下标不稳（如 `√d_k` 被写成 `√d k`）。这些噪声只在展示层做清理，不改索引文本，因此检索指标保持原样。",
)
para(
    "**边界。** 与 4.3–4.5 的受控结果相比，fusion 仍是四模式最高、exact/screen 全中、无答案 0 误报；但 mixed 仅 2/4，且 OCR 单路在 rx07/rx15 反超 fusion。"
    "它说明系统在真实中文公开课上“可用”，但受控实验的合成白底便利性仍在；24 题也不能代表真实课堂的总体命中率。",
)

h("4.8　领域提示消融（dev-only，探索性）", 2)
para(
    "三个模型均为预训练推理，没有重训/微调。作为一次可控的深度学习适配尝试，我们按“先 dev、不碰 test”的原则，对 Whisper-small 做了领域提示消融（`scripts/asr_prompt_ablation.py`，详见附录 D 表 41）："
    "在 demo 与 lecture_main 两段 dev 视频上，比较无提示 baseline、`initial_prompt`（列出模型评估/过拟合/正则化等课程术语的提示语）与 `hotwords`（术语表，如 Early Stopping、Dropout、Batch Normalization、Cosine Annealing 等）。",
)
para(
    "三组相对 `_work/media/scripts.json` TTS 讲稿（去标点后全片编辑距离、按参考字符数加权）的 CER 为：baseline 5.5%、initial_prompt 6.3%、hotwords 19.7%。"
    "initial_prompt 让 dev 的 asr Hit@1 从 61.1% 提到 72.2%（Hit@3 77.8% 不变），但 CER 略升、fusion 仍为 83.3%/88.9%；hotwords 让 fusion Hit@1 到 88.9%、Hit@3 到 94.4%，却把 CER 从 5.5% 推到 19.7%（出现替换/重复等转写退化），keyword 也从 83.3% 降到 66.7%。"
    "因此**不采用 hotwords，也不改主配置**：dev 检索的局部提升伴随转录质量下降，不能据此宣称改进；更细的课程词表、仅对关键词做偏置、或与轻量纠错结合，留作后续工作。该实验仅用 dev 24 题，不触碰 `test_frozen_v1`、不改变阈值与线上索引。",
)

h("4.9　适用范围与局限", 2)
para("依据上述实验，可以给出本版本明确的适用范围与局限：", indent=True)
bullet("**受控结论仅适用于自制样片。** 4 段样片为自绘白底幻灯片 + 合成语音，不是真实课堂；干净背景、大字、稳定版式使 OCR 偏容易，不能外推到真实录像、手写、公式小字或动画。")
bullet("**样本量小。** dev 24 题、test 30 题（正例 24 + 无答案 6）、真实外测 24 题（正例 18 + 无答案 6）；1 题≈4.2 个百分点，四模式 Hit@1 的 95% CI 大幅重叠，差异不显著；无答案误报仅 6 题分母，0/6 不能理解为真实误报率为 0。")
bullet("**标注局限。** 54 题由脚本 + 人工核对，未由第二位同学独立盲标；11 道 screen 题的关键词核对是自动检查，不排除语义关联；5 道 exact 题因 ASR 同音错字未逐字出现（已保留并说明）；真实外测 24 题由项目组事后标注、非独立盲标。")
bullet("**dev 构成相对设计书有调整。** 原计划 dev 8 题，实际并入 lecture_main 16 题共 24 题；blind_test 的 30 题在冻结前没有参与任何阈值或参数选择，但“调整”本身应在答辩中说明。")
bullet("**ASR/OCR 误差。** Whisper-small 对男声、英文术语与繁体口音易错（过拟合→过你何、regularization→政策化、kernel→carnal）；OCR 对公式、上下标、希腊字母（λ→入、|w|→|wl|）与 0/1 网格不可靠；系统用上下文与关键帧缓解，但不能消除。")
bullet("**融合与阈值。** fusion 固定 0.8/0.2、单路取原分，存在窗口效应与被 ASR 带偏的样例；oracle 24/24 vs fusion 20/24（真实外测 17/18 vs 15/18）说明重排/学习式融合仍有空间；阈值由 24 道 dev 选出，向新素材迁移偏保守（new_demo “知识蒸馏” 0.469<0.483 为 weak）；这些均保留并分析，未为 test 调参。")
bullet("**真实素材只作外部抽测。** 4.7 节仅一段 10 分钟公开课、24 题（18 正例 + 6 无答案），项目组事后标注；片段单一讲者、单一主题，阈值沿用合成 dev；mixed 仅 2/4。它不能代表真实课堂的总体命中率，也不进入主指标。")
bullet("**领域提示消融未带来稳定改进。** Whisper 的 initial_prompt / hotwords 只在 dev 上测试；hotwords 让 dev fusion 略高但 CER 从 5.5% 升到 19.7%，initial_prompt 的 CER 也略升。它们未进入主配置；结论只适用于本任务与当前词表。")
bullet("**核心未实现生成式问答（P1）。** 没有 RAG/Agent/章节/笔记；检索界面只做检索与证据回看，不生成答案；AI 助教仅在选做拓展题中调用外接模型生成练习题。这是有意的范围取舍，不是遗漏。")
bullet("**性能与部署。** CPU 上解析 10 分钟视频约 6–10 分钟，不适合现场等待大视频解析；检索预热后 30–100 ms，冷启动首次约 5–13 s；目前单机、无并发压测、无账号系统，未在他人电脑上完整复建。")
bullet("**没有重训/微调模型。** 三个模型均为预训练推理；深度学习层面的贡献限于选型、推理配置、对齐/融合、评测、误差分析与一次 dev-only 领域提示消融；不声称新的模型或算法。")

# ================================================================ 5 创新点
h("5　创新点", 1)
para(
    "本项目的核心不是提出一个新的深度学习模型，而是围绕“证据可追溯”做系统设计、评测协议与交互。下面把核心设计与支撑性设计分开表述，并给出各自的依据（表 29）；"
    "能由数字验证的写数字，不能验证的明确说明。",
)
h("5.1　证据式检索：从“生成答案”到“可回看的证据”", 2)
para(
    "常见 RAG/问答系统的落点是“给一句回答”，用户仍要自己去核对；本系统反过来，把落点放在**证据四元组**上：时间（锚点/窗口）、原话或画面原文、同窗另一路上下文、关键帧。"
    "用户不需要相信某段生成文字，而是直接看到“老师在第 48 秒说了什么、课件那一页写了什么”，点一下回到原片。实现上，系统不接入任何生成式模型；证据卡明确区分语音证据与画面证据，"
    "显示三路分数但注明“不是正确概率”；状态只有 ok/weak/empty，并分别对应“证据充分 / 弱证据·请核对原文 / 没有找到证据”。这使系统在“不知道”时不会编造，而是降级为候选供核对。"
    "该设计也让 4.5 节那 3 道“ok 但首条错”的问题没有被隐藏——用户仍能通过关键帧与时间回看发现它。",
)
h("5.2　双路证据融合与四模式对照", 2)
para(
    "第二个设计是**把语音与画面当两条独立通道，而不是把 OCR 文本直接塞进字幕**。两者独立建索引、独立打分，再以 0.8×强路 + 0.2×弱路做 late fusion；"
    "同时保留 keyword 无模型基线与 asr、ocr 单路，形成四模式对照。这样既能回答“画面信息有没有用”，也能暴露“融合什么时候不好”。"
    "在冻结 test 的仅画面题上，仅语音 Hit@1 为 16.7%，仅画面 100%，fusion 83.3%；而在改述题上，仅画面 83.3% 高于 fusion 66.7%。"
    "“融合不是每题最好”这一负面结果被保留并写入 4.3–4.5 节；融合是固定公式而不是学习权重，这一点也如实说明。",
)
para(
    "补充统计给出了更明确的下一步：oracle（asr ∨ ocr 取优）在冻结 test 上 24/24，而 fusion 20/24；真实素材外测上 oracle 17/18、fusion 15/18。融合的差距不是单路模型做不到，而是固定 0.8/0.2 的融合与排序没有选对；"
    "这为 cross-encoder 重排/学习式融合提供了直接依据。本轮没有用 test 去试新权重；真要做，只在 dev 与新外部外测上验证。",
)

h("5.3　统一时间轴与“实测优先”", 2)
para(
    "第三个设计是把两路结果统一到同一套可核对的时间语义：整数毫秒、左闭右开；ASR 用句首，OCR 用实际 PTS 的首见时刻（不用帧号÷帧率）；锚点用于 Hit@k，预播点用于回看；"
    "右边界不外延，锚点 500 ms 时 pre-roll 下限为 0（T06）。特别地，**不把 OCR 锚点人为挪到标注区间内**：q01 的真实页从 45 s 开始，OCR 首见是 46 s，就记 46 s；"
    "fusion 因单通道原分规则把锚点挪到 48 s，也如实保留（表 26）。这让“时间对齐”不是一个不可检验的承诺：每条证据都能追到它第一次被看到的帧与句。",
)
h("5.4　可复算的校准–冻结评测协议", 2)
para(
    "第四个设计是把“评测”当作系统工程来做：54 题的题型划分（含 11 道仅画面题与 12 道无答案题）；先在 dev 24 题上用明确的目标函数选阈值（表 10、图 3），"
    "写入 calibration.json 并与 config_hash 绑定；冻结后 test 只跑一次（run_id=test_frozen_v1），失败题不删、题面不改；报告给出 Hit@1/Hit@3、无答案误报、正例拒答、首条误差、延迟中位/P95，"
    "并补充 Wilson 95% CI、阈值敏感性与逐题明细。网页实验报告页直接渲染同一份结果，任何人可点开逐题、展开 hits、跳到原片。这套协议的价值在于：它让“融合 83.3%”这样的结论能被检查，"
    "而不是一个无法复算的漂亮数字。",
)
h("5.5　面向长视频的 OCR 采样取舍", 2)
para(
    "第五个设计是一组面向真实长视频的工程取舍：2 s 采样 + 画面差 0.04 判页 + 10 s 强制 OCR，配合同页合并、纯页码行过滤、近同帧跳过。"
    "在主片 18,925 帧上只触发 14 次 OCR（14 页）；在 10 分钟公开课上 300 个候选只保留 25 次 OCR、跳过 265 帧；纯页码过滤把 demo 从 5 页修回 4 页。"
    "这些不是深度学习模型，但它们直接决定系统能否在普通 CPU 上处理 10 分钟以上视频，也解释了为什么“索引规模”与“证据覆盖”可以同时成立。"
    "同时，0/1 网格噪声只在展示层清理，不修改索引文本，避免改变已冻结实验的可比性。",
)
h("5.6　证据式交互与不确定性的显式表达", 2)
para(
    "第六个设计是把“不确定性”做成界面语言而不是脚注：结果状态只有证据充分/弱证据/空结果；弱证据有单独说明条；相似度不是正确概率；过期响应不会覆盖新结果；"
    "只有用户点击才 seek，`seeked` 后校验误差 ≤1 s；证据卡详情隐藏原始 ID 与 raw ms，但保留关键帧与三路分数；实验页保留全部失败行、配置快照与校准记录。"
    "2026-12-27 的视觉升级还去掉了模板化的眉标、编号与英文小标签，并清理了同窗画面的 OCR 噪声（0/1 网格、单字符碎片），让“证据”更容易读；"
    "但所有清理只发生在展示层，原文仍在数据里可查。这些设计共同服务于一个目标：让用户能判断“这条证据值不值得信”。",
)
table(
    ["创新点", "关键依据 / 数字", "章节"],
    [
        ["证据式检索与证据四元组（不生成答案）", "证据卡字段、ok/weak/empty 状态、seek 校验 ≤1 s；3 道 ok 但首条错仍公开", "3.3、4.5、5.1"],
        ["双路证据与四模式对照", "仅画面题 asr 16.7% → ocr 100% → fusion 83.3%；真实外测 fusion 83.3/94.4 vs keyword 33.3/44.4", "4.3、4.4、4.7、5.2"],
        ["统一时间轴与实测优先", "q01 OCR 首见 46 s 保留；fusion 锚点 46→48 s；T01–T06 边界用例", "2.3、4.5、5.3"],
        ["dev 校准 + 冻结 test 协议", "阈值 .090909/.626074/.460282/.482824；config_hash 绑定；失败全保留；oracle 24/24 vs fusion 20/24、McNemar 不显著", "2.5、4.3–4.5、5.4"],
        ["长视频 OCR 采样取舍", "主片 18,925 帧→14 次 OCR；真实课 300 候选→25 次、跳过 265 帧；页码过滤 5→4 页", "2.7、5.5"],
        ["证据式交互与不确定性表达", "weak 说明条、过期响应丢弃、IME 防误触、OCR 展示清理、实验页失败行保留；真实外测另账", "3.3–3.6、4.6–4.7、5.6"],
    ],
    [5.0, 8.2, 2.8],
    "创新点、关键依据与对应章节",
    font_size=8.4,
)

# ================================================================ 6 平台、完成方式、数据范围与依据
h("6　平台、完成方式、数据范围与结果依据", 1)
h("6.1　平台与运行环境", 2)
para("开发与验收均在单台 Windows 笔记本上完成，运行与演示不需要 GPU，也不需要外网。实际配置如表 30 所示。", indent=True)
table(
    ["项目", "配置 / 版本"],
    [
        ["操作系统", "Windows 11 x64"],
        ["Python", "3.12.9（独立虚拟环境，路径纯英文 `D:\\TimeSeek_venv`；工程路径含中文）"],
        ["Node", "24.21（Vite 7 要求 ≥20.19）"],
        ["硬件", "16 GB 内存；CPU 推理（不依赖 GPU）；显示 1366×768 可完整展示五个页面"],
        ["推理设备与模型", "CPU：faster-whisper int8；RapidOCR ONNX CPU；BGE CPU。Whisper-small ≈486 MB，BGE-small-zh ≈96 MB，RapidOCR 模型随包"],
        ["浏览器 / 网络", "Edge / Chrome 现代版本（原生 `<video>` + HTTP Range）；核心运行期离线，仅首次安装依赖与下载模型需联网；选做拓展题需联网调用外接 API"],
    ],
    [3.2, 13.2],
    "开发、运行与演示环境",
    font_size=8.8,
)

h("6.2　完成方式与工作包", 2)
para(
    "项目按四个角色协作：成员 A（组长/项目负责人）负责选题与总体方案、检索与评测主线、真实素材外测设计、统计复核、文档统稿与答辩；成员 B 负责语音与画面证据管线、样片与题库/真实素材整理；"
    "成员 C 负责核心三页面及新增配套讲义/AI 助教页的前端、证据交互、视觉升级与浏览器回归；成员 D 负责测试验收、系统运行说明、一键启动、材料清单与数字一致性复核。开发过程中使用 AI 编程助手辅助代码生成、测试与文档排版；"
    "选题、方案取舍、数据标注、结果确认与最终提交由项目组负责，所有数字均经成员复核（见 §4.6 与 `PROGRESS.md`）。成员姓名、学号待补；工作包与对应关系如表 31 所示，详细分工见《小组任务分工表》与四份《个人贡献说明》。",
)
table(
    ["工作包", "内容", "主要交付物", "负责成员"],
    [
        ["W1 需求、题库与评测", "选题与任务定义、54 题标注、dev/test 划分、校准与冻结协议、补充统计、失败分析", "data/questions.jsonl、data/real_ext_v1/、reports/、§4–5", "成员 A（成员 B 协助题库）"],
        ["W2 语音/画面管线", "Whisper / RapidOCR 接入、抽帧判页、时间对齐、断点续跑、样片与讲稿", "app/services/{asr,ocr,media,align,pipeline}.py、samples/、_work/media/", "成员 B"],
        ["W3 索引/检索/接口", "版本化、缓存恢复、四模式、11 个接口与错误契约、真实外测脚本", "app/services/{search,rank,embed,queue,uploads}.py、api/routes.py、scripts/evaluate_real_ext.py", "成员 A"],
        ["W4 前端与交互", "五页面（三核心 + 配套讲义 + AI 助教）、播放器联动、证据卡、实验报告、视觉升级、OCR 展示清理", "web/（Vue 3）、web/screenshots/、docs/figures_v2/ 图 4–7", "成员 C"],
        ["W5 样片、文档与验收", "自制样片、系统运行说明、一键启动、复现脚本、演示与答辩材料、材料复核", "samples/、docs/、reports/e2e/、启动演示.bat、交付包", "成员 D（成员 B 协助样片）"],
    ],
    [2.4, 5.5, 5.7, 2.4],
    "工作包与四个成员的对应（与《小组任务分工表》《个人贡献说明》一致）",
    note_text="注：成员 A 为组长/项目负责人；成员姓名、学号待补。以上分工为项目组工作包与成员对应稿；提交前请与《小组任务分工表》《个人贡献说明》逐项核对，确保与实际参与一致。",
    font_size=8.0,
)

h("6.3　数据使用范围与来源", 2)
para("项目使用的数据分为自制样片、人工题库、真实公开课节选与真实素材外测题（表 32）。前两类用于受控实验与复现；真实公开课只做本地外部抽测，不计入 54 题主指标，也不参与阈值/权重选择。", indent=True)
table(
    ["数据", "内容", "来源与声明", "用途"],
    [
        ["4 段自制样片", "demo 90 s、lecture_main 12:37、blind_test 8:56、new_demo 40 s；1280×720 / 25 fps / H.264+AAC", "自绘幻灯片（PIL）+ edge-tts 合成语音；非真实课堂；SHA-256 见 samples/manifest.json；随源码 ZIP", "dev / test / 上传验收"],
        ["题库 54 题", "dev 24 + test 30，五类题型；11 题带 screen_terms", "_work/media/question_drafts.jsonl → data/questions.jsonl；人工依据讲稿与页面构造；冻结后未改", "校准 / 冻结测试 / 标注核查"],
        ["公开课节选", "李宏毅 CNN 2025 版第 9 讲 00:07:30–00:17:30；600 s；960×720；H.264/AAC；12.18 MB", "B 站公开视频（no_reprint=1）；仅本地外部抽测；不随源码 ZIP / GitHub；未参与调参", "4.7 节外部抽测"],
        ["真实外测题 24 题", "18 正例 + 6 无答案；exact 4 / paraphrase 5 / screen 5 / mixed 4 / absent 6；带目标区间与 rationale", "data/real_ext_v1/questions.jsonl；项目组依据片段幻灯片与 ASR 事后标注；非独立盲标；未参与调参", "4.7 节；附录 E 表 42"],
        ["标注/预测/报告", "calibration、predictions、summary、extra_stats、e2e、audit 等", "全部由本机脚本真实运行产生；无手工改数", "复算与评分依据"],
    ],
    [2.3, 4.6, 6.4, 3.1],
    "数据来源、声明与使用范围",
    note_text="注：样片仅用于课程项目开发与演示；真实公开课只做本地验证，不重新分发。GitHub 仓库与源码 ZIP 仅含自制样片与代码；运行期 DB、索引与真实片段不入库。",
    font_size=8.1,
)

h("6.4　关键结果依据", 2)
para("对正文出现的关键数字，表 33 给出数值、依据文件与所在章节，便于评分时逐项复核。", indent=True)
table(
    ["结果", "数值", "依据文件", "章节"],
    [
        ["冻结主结果", "fusion Hit@1 83.3%、Hit@3 100%、MRR@3 0.910、误报 0/6、拒答 4.2%、37 ms", "reports/test_frozen_v1/{summary,extra_stats}.json；predictions.jsonl", "表 23、图 8、附录 D 表 39"],
        ["分题型", "screen：asr 16.7 → ocr 100 → fusion 83.3；paraphrase：ocr 83.3 > fusion 66.7", "summary.json 的 metrics（group=题型）", "表 24、图 9"],
        ["阈值", "keyword 0.090909；asr 0.626074；ocr 0.460282；fusion 0.482824", "reports/calibration.json", "表 10"],
        ["失败样例", "bt06/bt09/bt10 ok 但首条错；bt13 weak；q01 46→48 s", "predictions.jsonl；question_audit.md", "表 26、4.5 节"],
        ["标注核查", "54 题；11 道 screen 词 0 次进入 ASR；5 个 exact flags（覆盖 0.67–0.93）", "reports/question_audit.md", "4.2 节"],
        ["工程验证", "74 pytest；10/10；26/26；8/8；UI 26/26；mock 28/28", "reports/{pytest,check_ranking,doctor}.txt；reports/e2e/；web/screenshots/e2e-report-*.json", "表 27"],
        ["真实素材外测", "600 s；257/25/99/282；解析 611 s；24 题：fusion Hit@1 83.3% / Hit@3 94.4%、MRR .880、误报 0/6；oracle 17/18", "reports/real_ext_v1/（summary、predictions、extra_stats）；data/real_ext_v1/", "4.7 节、表 28、附录 E 表 42"],
        ["ASR 领域提示消融", "dev-only：baseline CER 5.5% / initial_prompt 6.3% / hotwords 19.7%；hotwords 未采用", "reports/asr_prompt_ablation/summary.json、transcripts/", "4.8 节、附录 D 表 41"],
    ],
    [2.1, 5.8, 5.6, 2.9],
    "关键结果、数值与复核位置",
    font_size=8.0,
)

h("6.5　来源登记与参考文献", 2)
para("项目使用的模型、开源库与数据来源登记于表 34；模型修订号与许可信息以官方仓库为准。参考文献列于本节末尾。", indent=True)
table(
    ["组件", "版本 / 修订", "来源", "许可", "用途"],
    [
        ["faster-whisper-small", "修订 536b0662742c02347bc0e980a01041f333bce120", "Hugging Face / Systran", "MIT", "语音识别"],
        ["faster-whisper", "1.2.1", "GitHub / SYSTRAN", "MIT", "Whisper 的 CTranslate2 推理"],
        ["RapidOCR（rapidocr-onnxruntime）", "1.4.4", "GitHub / RapidOCR；PP-OCR 系列模型随包", "Apache-2.0", "画面文字识别"],
        ["BGE-small-zh-v1.5", "修订 7999e1d3359715c523056ef9478215996d62a620", "Hugging Face / BAAI", "MIT", "语义向量"],
        ["sentence-transformers / PyTorch", "sentence-transformers 2.x / torch 2.11.0+cu130（CPU 推理）", "开源", "Apache-2.0 / BSD", "向量模型加载"],
        ["FastAPI / Pydantic / Uvicorn", "FastAPI 0.168.4；Pydantic 2.x；Uvicorn", "开源", "MIT / MIT / BSD", "后端接口"],
        ["Vue 3 / Vite / TypeScript", "Vue 3.5.48 / Vite 7.3.8 / TS 5.9.3", "开源", "MIT / MIT / Apache-2.0", "前端"],
        ["PyAV / SQLite / NumPy", "PyAV 19.1.0 / SQLite 内置 / NumPy", "开源", "BSD / Public Domain / BSD", "解码、存储、向量"],
    ],
    [3.0, 4.0, 3.6, 2.2, 3.2],
    "模型、开源组件来源与许可登记",
    note_text="注：完整 Python 依赖版本见 requirements-lock.txt，前端依赖见 web/package.json；样片语音由 edge-tts 合成（仅样片生成，运行时不需要联网）。",
    font_size=8.0,
)
para("参考文献：", indent=False, space_before=4, space_after=2)
refs = [
    "[1] Radford A, Kim J W, Xu T, et al. Robust Speech Recognition via Large-Scale Weak Supervision[C]//ICML. 2023. arXiv:2212.04356.",
    "[2] SYSTRAN. faster-whisper: Faster Whisper transcription with CTranslate2[EB/OL]. https://github.com/SYSTRAN/faster-whisper, 2026.",
    "[3] Du Y, Li C, Guo R, et al. PP-OCR: A Practical Ultra Lightweight OCR System[EB/OL]. arXiv:2009.09941, 2020.",
    "[4] Li C, Liu W, Guo R, et al. PP-OCRv3: More Attempts for the Improvement of Ultra Lightweight OCR System[EB/OL]. arXiv:2206.03001, 2022.",
    "[5] RapidOCR Contributors. RapidOCR: 基于 ONNX Runtime 的 OCR 工具[EB/OL]. https://github.com/RapidAI/RapidOCR, 2026.",
    "[6] Xiao S, Liu Z, Zhang P, et al. C-Pack: Packed Resources for General Chinese Embeddings[C]//SIGIR. 2024. arXiv:2309.07597.",
    "[7] BAAI. bge-small-zh-v1.5[EB/OL]. https://huggingface.co/BAAI/bge-small-zh-v1.5, 2024.",
    "[8] Jaccard P. The Distribution of the Flora in the Alpine Zone[J]. New Phytologist, 1912, 11(2): 37–50.",
    "[9] 《深度学习实践》课程. 期末考核说明[Z]. 2026.",
    "[10] TimeSeek 项目组. TimeSeek 设计书（交接稿，内部资料）[Z]. 2026.",
]
for ref in refs:
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Pt(18)
    p.paragraph_format.first_line_indent = Pt(-18)
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.line_spacing = 1.22
    add_rich(p, ref, size=8.9)

# ================================================================ APPENDICES
h("附录 A　编号约定", 1)
table(
    ["编号", "示例", "含义"],
    [
        ["语音单元 / 画面页", "a135 / o22", "ASR 语句单元（起止=句首/句尾） / OCR 页单元（起点=首见 PTS）"],
        ["关键帧 / 时间窗", "f18 / w52", "保留的 OCR 帧 / 12 s 滑窗（6 s 步进）"],
        ["题号（主测试）", "q01–q08、lm01–lm16、bt01–bt30", "demo 8 题 / lecture_main 16 题 / blind_test 30 题"],
        ["题号（真实外测）", "rx01–rx24", "real_ext_v1：exact 4、paraphrase 5、screen 5、mixed 4、absent 6"],
        ["模式", "keyword、asr、ocr、fusion", "关键词 / 仅语音 / 仅画面 / 语音+画面"],
        ["状态", "ok、weak、empty", "证据充分 / 弱证据 / 无结果"],
        ["版本与实验", "r1、r2；test_frozen_v1、real_ext_v1", "索引版本；冻结测试 / 真实素材外测 run_id（split=test）"],
        ["配置身份", "9381f982d2a9bddb", "config_hash（pipeline_version 1.1；模型修订与流水线参数）"],
        ["样片别名", "demo、lecture_main、blind_test、new_demo", "4 段自制样片；真实公开课只称“公开课节选”，无别名"],
        ["真实素材外测", "real_ext_v1", "表 28 的 24 题（18 正例 + 6 无答案）；另账，不进入正式主指标"],
        ["ASR 消融", "baseline / initial_prompt / hotwords", "4.8 节 dev-only 探索；附录 D 表 41，不进入主配置"],
    ],
    [3.0, 5.2, 8.2],
    "文档、数据与实验的编号约定",
    font_size=8.5,
)

h("附录 B　文件与代码索引", 1)
table(
    ["路径", "内容", "对应章节"],
    [
        ["app/services/{asr,ocr,embed}.py", "Whisper / RapidOCR / BGE 三个模型的加载与推理", "2.3、2.4、2.8"],
        ["app/services/{align,rank}.py", "时间轴、窗口、四模式融合、去重与排序", "2.3、2.4"],
        ["app/services/{pipeline,uploads,queue}.py", "处理管线、格式校验与 SHA 去重、单 worker 状态机与恢复", "2.2、2.6"],
        ["app/services/{search,db}.py、app/api/routes.py", "SearchService 与四模式检索、SQLite 6 表、11 个契约接口 + 4 个扩展接口（handout / assistant）", "2.1、2.4、2.6、附录 F"],
        ["app/services/{handout,assistant,practice}.py", "抽取式配套讲义；五角色答疑/同学回答评议/学习计划；知识点闯关基础题与外接 API 拓展题", "附录 F"],
        ["scripts/{evaluate,index_video,question_audit,e2e_check,doctor}.py", "校准与冻结评测、入库、标注核查、HTTP 端到端、离线自检", "2.5、4.2、4.6"],
        ["scripts/{extra_stats,evaluate_real_ext,asr_prompt_ablation}.py", "补充统计（MRR/oracle/McNemar）、真实素材外测、ASR 领域提示消融", "4.3、4.7、4.8、附录 D"],
        ["data/questions.jsonl、data/videos.json", "54 题主测试题库；视频别名 → video_id / active_rev", "4.2、附录 A"],
        ["data/real_ext_v1/{questions.jsonl,videos.json,meta.json}", "真实公开课 24 题题库、目标区间、rationale 与真实视频映射", "4.7、附录 E"],
        ["reports/calibration.json、reports/test_frozen_v1/*", "阈值与校准记录；冻结 test 的 summary/predictions/extra_stats/config（120 条）", "2.5、4.3–4.5"],
        ["reports/{real_ext_v1,asr_prompt_ablation}/", "真实素材外测的 summary/predictions/extra_stats；ASR 消融的 summary 与转录", "4.7、4.8、附录 D 表 41"],
        ["reports/{question_audit.md,e2e/*,pytest.txt,doctor.txt,check_ranking.txt}", "标注核查与工程验证产物", "4.2、4.6"],
        ["web/src/{views,components,utils}", "五页面：视频库 / 证据工作台 / 配套讲义 / AI 助教 / 实验报告；证据卡、OCR 文本清理（utils/text.ts）", "3.1–3.6、附录 F"],
        ["web/src/views/{HandoutView,AssistantView}.vue、components/{AgentPanel,PracticePanel}.vue", "配套讲义书页与下载/打印；AI 助教闯关地图/答题/拓展题，以及二级入口的问一句、学习计划", "附录 F"],
        ["tests/test_handout_assistant.py、test_extra_stats.py、test_practice_extension.py", "配套讲义/多智能体/学习计划 7 项、补充统计边界 4 项、外接 API 拓展 5 项", "4.6、4.7、附录 F"],
        ["web/screenshots/real-*.png、e2e-report-*.json", "真实截图（图 4–7、10–12）与浏览器回归报告", "3、4.6、附录 F"],
        ["docs/figures_v2/*.png、docs/build_report_v2.py、docs/make_figures_v2.py", "本文图 1–12 与文档/图的生成脚本（表 37–44 由 build_report_v2.py 生成）", "图 1–12、附录 D–F"],
        ["docs/build_ppt_v2.py、docs/build_team_docs.py", "新版 19 页产品讲解 PPT（18 页主讲 + 1 页备查）；四成员分工表与四份个人贡献说明", "答辩材料、§6.2"],
        ["samples/、_work/media/", "4 段样片、manifest、讲稿 scripts.json、题目草稿与生成脚本", "4.2、6.3"],
        ["docs/设计评审与选题评估.md、设计书_原始.md、handoff/", "选题评审与交接包参考（交接包排序夹具 10/10）", "1.1、4.6"],
    ],
    [6.3, 6.7, 3.4],
    "代码、数据与报告文件索引",
    font_size=7.9,
    keep_together=True,
)

h("附录 C　复现命令", 1)
para("以下命令在项目根目录 `TimeSeek/` 下执行；完整环境与模型准备见《系统运行说明》。", indent=False)
cmds = [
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
for c in cmds:
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Pt(12)
    p.paragraph_format.space_after = Pt(1.2)
    p.paragraph_format.line_spacing = 1.18
    add_rich(p, c, size=8.6)
note("注：重建索引前请先停止服务；新索引与 calibration 的 config_hash 必须一致，否则在线检索一律 weak。新增视频不会改变 test_frozen_v1；ASR 消融会在 reports/asr_prompt_ablation/ 写入结果，但不会改线上索引。真实外测用 --no-latest 保持 reports/latest.json 指向 test_frozen_v1。")

h("附录 D　补充分析：设计取舍、方案对比与统计", 1)
para("本附录收纳不进入主结果、但支撑设计判断的补充材料：关键设计取舍（表 37）、与现有方案的定位对比（表 38）、冻结测试补充统计（表 39）、术语缩写（表 40）与 Whisper 领域提示消融（表 41）。")
table(
    ["决策点", "备选方案", "选择与依据"],
    [
        ["语音模型", "Whisper-small / Whisper-medium / 在线 ASR", "faster-whisper-small（CPU int8，486 MB）：离线、中文可用、普通笔记本可演示；实测 10 分钟真实课 ASR 319 s。未选更大模型/在线 ASR：体积、CPU 成本与离线约束；也未重训。"],
        ["画面文字", "逐帧 OCR / 每秒 OCR / 2 s 采样 + 判页", "2 s 采样 + 画面差 0.04 判页 + 10 s 强制 + 同页合并 + 近同帧跳过：主片 18,925 帧→14 次 OCR；真实课 300 候选→25 次、跳过 265。保留 2 s 观测延迟，不事后挪锚点。"],
        ["语义模型", "keyword 字面 / BGE-small-zh / 更大向量或在线 embedding", "BGE-small-zh-v1.5（512 维，约 96 MB，CPU）+ keyword 无模型基线：检索延迟 36–37 ms；未选在线/更大模型：离线与隐私。改述题 OCR 83.3% 证明语义检索的价值。"],
        ["融合与排序", "单路取优 / 固定 0.8×强+0.2×弱 / 学习式权重或 cross-encoder", "固定 0.8/0.2 + 窗内 max 聚合（规则、可复算）；oracle 24/24 vs fusion 20/24、真实外测 17/18 vs 15/18，说明重排/学习融合是下一步；本轮未用 test 调权重。"],
        ["时间与去重", "帧号÷帧率 / 实测 PTS；锚点=预播点 / 锚点与预播分离", "整数毫秒、左闭右开；ASR 句首、OCR 首见 PTS；anchor 判命中、seek=anchor−1 s；保留 OCR 2 s 观测延迟与 q01 的 46→48 s 窗口效应。"],
        ["生成式问答", "LLM 生成答案并引用 / 只做证据检索", "只做证据检索、不接生成式模型：不编造答案、每个结论可回原片核对；代价是无自然语言回答、无章节/笔记（P1 未做）。"],
        ["评测协议", "直接看 test 调参 / dev 选阈值 + test 一次冻结", "dev 24 题校准、blind_test 30 题冻结一次；阈值与 config_hash 绑定；失败不删；真实外测另账（--no-latest）。"],
    ],
    [1.8, 4.4, 9.8],
    "关键设计取舍：备选方案、选择与依据",
    font_size=8.0,
)
table(
    ["方案", "怎么回答", "能否回原片/原文", "课件-only 词", "离线 / 成本", "主要局限"],
    [
        ["通用生成式问答 / RAG", "生成自然语言答案，附引用", "引用可能错；不能精确跳原片", "OCR 可加，但生成难以逐字核对", "需 LLM/API 或本地大模型", "幻觉；答案不可直接回看核对"],
        ["纯字幕检索", "搜 ASR 转写文本", "能跳时间；看不到画面原文", "漏", "低", "依赖口播；漏课件词"],
        ["纯画面 OCR 搜索", "搜课件文字", "能跳页；缺口播语义", "能", "中", "漏口播；公式/0-1 噪声"],
        ["纯向量文本检索", "语义相似度召回", "时间需另行对齐", "若只索引转录则漏", "中", "分数黑盒；难解释为何命中"],
        ["TimeSeek（本系统）", "双路证据 + 四模式 + 证据卡", "能：原话/原文/关键帧/时间，一键回看", "能（OCR 通道）", "核心单机离线 CPU，30–40 ms 检索", "受 ASR/OCR 误差与样本量限制；核心问答不生成答案"],
    ],
    [2.1, 2.5, 2.9, 1.5, 2.3, 5.1],
    "与现有方案的定位对比",
    font_size=7.9,
)
table(
    ["指标", "结果", "说明"],
    [
        ["MRR@3", "fusion 0.910 / ocr 0.868 / keyword 0.833 / asr 0.785", "首条锚点落在目标区间则取 1/rank（rank≤3）的均值"],
        ["oracle 上界", "asr∨ocr 24/24；fusion 20/24（差 4 题，16.7 pp）", "诊断上界，非可实现成绩；真实外测 17/18 vs 15/18"],
        ["McNemar 配对检验", "fusion vs keyword 3胜1负 p=.625；vs asr 4胜1负 p=.375；vs ocr 4胜3负 p=1.000", "精确双侧检验；样本小，差异不显著"],
        ["status=ok 首条正确", "fusion 20/23（87.0%）；ocr 18/22（81.8%）；keyword 17/20（85.0%）；asr 13/14（92.9%）", "ok≠正确；asr 更保守（拒答 41.7%）"],
        ["fusion 错题首条距离", "bt09 280.5 s；bt13 190.3 s；bt10 71.1 s；bt06 41.9 s", "仅列正例错题；全部失败保留"],
    ],
    [2.4, 6.4, 7.2],
    "冻结测试补充统计（由 `scripts/extra_stats.py` 从 predictions 重算）",
    note_text="注：完整数据见 reports/test_frozen_v1/extra_stats.json 与 reports/real_ext_v1/extra_stats.json。oracle 仅作诊断上界，不替换主指标；McNemar p 值仅基于 24 道正例。",
    font_size=8.2,
)
table(
    ["缩写", "含义", "备注"],
    [
        ["ASR / OCR", "自动语音识别 / 光学字符识别", "本系统的两条证据通道"],
        ["VAD / log-Mel", "语音活动检测 / 对数梅尔频谱", "Whisper 的前端"],
        ["BGE", "BAAI General Embedding", "bge-small-zh-v1.5，512 维"],
        ["PTS", "Presentation Time Stamp", "画面帧的真实显示时间"],
        ["aN / oN / wN / fN", "语音单元 / 画面页单元 / 时间窗 / 关键帧编号", "见附录 A"],
        ["MRR@3", "Mean Reciprocal Rank（前 3 条）", "首条命中取 1/rank"],
        ["CI / oracle", "置信区间 / 单路取优的诊断上界", "非系统可实现成绩"],
        ["McNemar", "配对二分结果的精确检验", "用于 fusion vs 单路"],
        ["CER", "Character Error Rate（字符错误率）", "ASR 消融；相对 TTS 讲稿"],
    ],
    [2.0, 6.4, 7.6],
    "术语与缩写",
    font_size=8.3,
)
if (ROOT / "reports" / "asr_prompt_ablation" / "summary.json").exists():
    _asr = json.loads((ROOT / "reports" / "asr_prompt_ablation" / "summary.json").read_text(encoding="utf-8"))

    def _cer(d):
        vals = [v for v in d.values() if isinstance(v, dict) and "cer" in v]
        return sum(v["cer"] * v["ref_chars"] for v in vals) / max(1, sum(v["ref_chars"] for v in vals))

    _b = _cer(_asr["baseline"])
    _p = _cer(_asr["variants"]["prompt"]["videos"])
    _h = _cer(_asr["variants"]["hotwords"]["videos"])
    table(
        ["设置", "加权 CER", "dev asr Hit@1", "dev fusion Hit@1 / Hit@3", "说明"],
        [
            ["baseline", f"{_b*100:.1f}%", "61.1%", "83.3% / 88.9%", "当前线上配置；无提示"],
            ["initial_prompt", f"{_p*100:.1f}%", "72.2%", "83.3% / 88.9%", "asr Hit@1 +11.1 pp；CER 略升、fusion 不变"],
            ["hotwords", f"{_h*100:.1f}%", "66.7%", "88.9% / 94.4%", "CER 明显退化（替换/重复）；fusion +5.6 pp，但不采用"],
        ],
        [2.2, 1.5, 1.8, 2.6, 7.9],
        "Whisper 领域提示消融（dev-only：demo + lecture_main；不改变主配置）",
        note_text="注：CER 以 _work/media/scripts.json 的 TTS 讲稿为参考，去标点/空白后全片编辑距离 / 参考字符数，按参考字符数加权；demo 参考 107 字、lecture_main 3357 字。keyword Hit@1 分别为 83.3% / 72.2% / 66.7%；仅作探索性诊断，不作为报告成绩，也不改变 test_frozen_v1、阈值或线上索引。",
        font_size=8.4,
        align_center_cols={1, 2, 3},
    )

h("附录 E　真实素材外测题目（real_ext_v1）", 1)
para("以下 24 题为 4.7 节真实公开课外部抽测的完整题目与目标区间；标注依据与 rationale 见 `data/real_ext_v1/questions.jsonl`，预测见 `reports/real_ext_v1/predictions.jsonl`。目标区间为标注时段（秒），仅用于 Hit 判定，不用于调参。", indent=False)
_ext_qs = [json.loads(l) for l in (ROOT / "data" / "real_ext_v1" / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
_type_cn = {"exact": "exact", "paraphrase": "paraphrase", "screen": "screen", "mixed": "mixed", "absent": "absent"}
_ext_rows = []
for _q in _ext_qs:
    _iv = _q["intervals_ms"]
    _ivs = "—" if not _iv else "；".join(f"{a/1000:.1f}–{b/1000:.1f}" for a, b in _iv)
    _ext_rows.append([_q["id"], _type_cn.get(_q["type"], _q["type"]), _q["query"], _ivs, str(_q["target_slide"]) if _q["target_slide"] else "—"])
table(
    ["编号", "题型", "问题", "目标区间（s）", "页"],
    _ext_rows,
    [1.1, 1.6, 8.3, 2.9, 0.9],
    "real_ext_v1 题目、题型与目标区间（24 题 = 18 正例 + 6 无答案）",
    note_text="注：24 题由项目组依据李宏毅 CNN 第 9 讲 07:30–17:30 的幻灯片与 ASR 事后标注，非独立盲标；不参与阈值/权重选择，不计入 test_frozen_v1。完整 rationale 见 data/real_ext_v1/questions.jsonl。",
    font_size=7.7,
    align_center_cols={0, 1, 3, 4},
)

h("附录 F　扩展功能：配套讲义与 AI 助教", 1)
para(
    "除核心的“检索—证据卡—回看”链路外，系统在 2026-12-29 增加了两个面向“期末速成/复习”的产品功能：**配套讲义**（把长视频自动编排成一本可下载的书）与 **AI 助教**（知识点闯关 / 问一句 / 排个计划）。讲义、基础题、问一句、排计划都不调用外部大模型、不联网；2026-12-29 晚新增的选做“拓展题”先使用本机 Ollama，当日深夜切换为**外接 DeepSeek API**（OpenAI 兼容，需联网与本地 `.env` 中的 Key），只外发本章知识点文本。核心仍然坚持“不生成或只摘原文；无证据即拒答”。",
    indent=False,
)
h("F.1　配套讲义：把长视频变成一本书", 2)
para(
    "动机来自真实复习场景：有的同学期末不想逐段翻视频，希望有一本“配套讲义”能直接读、能打印、能带走。我们的做法不是让模型“写一本教材”，而是把视频已有的两类证据**确定性地编排**成一本书：课件原文（OCR）与老师原话（ASR）。全书以**课件关键帧（OCR 页）为章**：标题取该页首行；每章给出本章时间范围、关键帧、课件原文、老师原话（按时间顺序，保留识别原文）；与任何课件页都不重叠的口播单列为“衔接与补充口播”，不丢失；并把本题库中该视频、有答案且对应本视频课件页的题目作为“课后自测”（只给题面与时间提示，不给答案；无答案题留给评测，不放进书里）。展示层只做纯页码、0/1 噪声与重复 OCR 行的清理，加标点、连句与中西文间距，**不改写词句、不引入视频之外的任何内容**。页面按书页排版：封面、目录、章节扉页、课件原页、原文段落、课后自测与版权页。",
    indent=False,
)
table(
    ["环节", "规则", "产物 / 接口"],
    [
        ["章节编排", "以课件关键帧（OCR 页）为章，标题取该页首行；每章时间范围 [start, end)；ASR 句按与页时间重叠最大者归入；不重叠者入附录“衔接与补充口播”", "每视频 N 章（demo 4 章、主片 14 章）；目录含章号、标题、时间"],
        ["课件原文", "OCR 行仅做展示层去噪（纯页码、孤立 0/1 token），不改写词句；索引原文不变", "每章“课件原文（OCR）”"],
        ["老师原话", "ASR 原句保留识别原文（含可能的错字），附起止毫秒；同页按时间排序", "每章“老师原话（ASR）”＋时间戳"],
        ["关键帧", "内嵌该页真实关键帧；HTML 以 base64 自包含，Word 直接嵌图", "HTML / DOCX 中的课件画面"],
        ["配套自测", "只取本项目题库中该视频、有答案且对应本视频课件页的题（demo 6 题、主片 12 题；无答案题不放入）；仅题面与时间提示，不放答案", "书末“课后自测”（可点击回原片检索）"],
        ["下载", "HTML（自包含、内置打印样式，可存为 PDF）/ Word / Markdown；文件名带视频名，`Content-Disposition: attachment`", "`GET /api/videos/{id}/handout/download?format=html|md|docx`"],
        ["严格性", "不接生成模型、不引入外部知识；声明“只从本视频 ASR 原话 + OCR 原文抽取”；随书附原始记录（视频 ID、rev、config_hash、时间）", "`GET /api/videos/{id}/handout`；页面 `/handout/:id`"],
    ],
    [2.1, 9.4, 4.9],
    "配套讲义编排规则与导出格式",
    note_text="注：真实素材外测视频（公开课节选）同样可生成；其题目不在 54 题主测试题库中，故无“配套自测”附录。演示视频的 HTML 约 472 KB（含 4 张 base64 关键帧）、Word 约 298 KB、Markdown 约 3.6 KB。",
    font_size=8.1,
)
figure(
    ROOT / "web" / "screenshots" / "real-handout.png",
    "配套讲义页面（真实后端）：封面、目录、按课件页编排的章节与原文",
    width=12.6,
    note_text="注：完整页面还含每页关键帧、老师原话、配套自测与“这本书从哪里来”的生成记录；HTML 下载文件自包含关键帧并内置打印样式。",
)
para(
    "安全与边界：讲义接口只读当前已就绪的索引与关键帧，不触发生成模型、不修改索引或报告；XHTML/HTML 内容全部经转义，图片只读 `frames/` 下已登记的关键帧；下载文件名使用 RFC 5987 `filename*` 支持中文。诚实地讲，这是一本“**原文编排的讲义**”而不是教师官方教材：它保证每一句都能追溯，但不替代老师、也不做知识扩展；ASR/OCR 的识别错字会保留原样，并提醒以原片为准。",
    indent=False,
)
h("F.2　AI 助教：知识点闯关、可选拓展与五角色评议", 2)
para(
    "AI 助教在 2026-12-29 晚重做为以**知识点闯关**为主：按配套讲义的章分板块，每章先看 2–4 个课件原文知识点，再做 2 道基础题；**一次全对**才过关并解锁下一章，答错先给原文依据、再练一轮。原来的「问一句」「排个计划」收进右上角二级入口，五角色与“同学回答评议”仍在二级页面/接口中保留，默认不铺开。",
    indent=False,
)
table(
    ["角色", "职责", "输入", "输出 / 判定"],
    [
        ["检索员", "在所选视频或全部已就绪视频中检索候选证据", "问题、模式、top-k", "证据候选；证据充分 / 仅弱证据 / 未找到"],
        ["课程助教", "用证据原文起草回答；只摘录，不生成", "证据卡", "带引号的原文；弱证据只给线索，无证据拒答"],
        ["事实核查员", "核对引用与时间；若有同学回答：计算原文覆盖、是否引用时间/页码、证据外术语、未覆盖要点", "回答 / 同学答案 + 证据", "通过 / 部分支持 / 证据不足 / 无法核对"],
        ["学习规划师", "给出下一步：对应讲义章节 + 原片时间；计划模式把章分到每天", "证据 / 章节 / 预算", "学习建议、日程、自测分配"],
        ["评议主席", "汇总五角色意见，按从严规则裁定并写明共识/保留意见", "各角色结论", "最终 verdict + 共识 / 保留意见"],
    ],
    [1.8, 6.4, 2.5, 5.7],
    "仍在二级入口保留的多智能体评议角色",
    note_text="注：默认闯关页不显示五角色；它们仍在「问一句 / 排个计划」中提供评议。五个角色均由确定性规则 + 现有 SearchService 证据驱动，不调用外部大模型、不联网；弱证据不会被当作确定答案。",
    font_size=8.3,
)
para(
    "**基础题：本地规则，不接大模型。** `GET /api/videos/{id}/practice` 从课件 OCR 行去重后抽知识点，再按三种模板出题：概念定义匹配（“视频里说「X」是什么？”）、判断（把原文中的否定/数字/方向改错，再问“这句话对吗？”）、原文识别（“下面哪一句出自这一章？”）。题干、选项、正确答案、依据句与时间范围一并返回；每道题都能回原片核对。题目生成不调用模型，答案与依据都来自本章原文。",
    indent=False,
)
para(
    "**拓展题：可选的外接大模型 API。** 每章过关后可点“来一道拓展题”，`POST /api/videos/{id}/practice/extension` 把本章知识点交给外接 OpenAI 兼容 API（默认 DeepSeek：`https://api.deepseek.com` / `deepseek-chat`，需联网），要求出 1 道四选一应用题，并**逐字引用**知识点作为依据；服务端校验题面/选项/答案下标/依据，并要求依据逐字来自本章知识点，还会拒绝带问号或“不，…”等自我更正的选项。拓展题标注“外接 API”与模型名，作答后给出解析与依据；它**不计入过关**，未配置 Key、断网或额度不足时只影响拓展题，基础闯关照常。API Key 从本地 `.env` 读取（`.gitignore` 忽略，源码包不收录）；选做拓展题只外发本章知识点文本，不发送视频/音频。",
    indent=False,
)
para(
    "**问一句 / 排个计划（二级入口）：** 答疑仍按证据状态作答：证据充分只摘录原文，弱证据只给线索，无证据拒答；可附 ≤2000 字同学回答，由核查员按原文覆盖、时间/页码引用、证据外术语与未覆盖要点评议（证据支持 / 部分支持 / 证据不足 / 无法核对）。计划按章估算时长、均分 N 天、多出天数变复盘/自测日，预算不足标 tight 并建议加时；**不是教师官方安排**。两者与五角色均为本地规则，不调用外部大模型。",
    indent=False,
)
figure(
    ROOT / "web" / "screenshots" / "real-assistant.png",
    "AI 助教 · 知识点闯关（真实后端）：学习地图、按章解锁与进度",
    width=4.8,
)
figure(
    ROOT / "web" / "screenshots" / "real-assistant-question.png",
    "AI 助教 · 基础题（真实后端）：先看知识点，再逐题作答；答错给原文依据",
    width=4.8,
)
para(
    "**验证**：`reports/new_features_v1.json` 记录 demo 闯关 4 章 / 13 个知识点 / 8 道基础题；浏览器实测：答错后出现“先看原文依据”，该轮未全对时不保存进度，再练一轮一次全对后才过关并解锁下一章；拓展题由外接 DeepSeek API 生成并带 basis（4 章实测均为 1–2 秒）；真实 UI e2e 26/26、mock 28/28；pytest 合计 74 项全过（含学习计划 3 项、补充统计 4 项回归；不访问真实网络）。接口实测：讲义 HTML 472 KB、DOCX 298 KB、MD 3.6 KB；全库提问“什么是注意力机制？”命中 `blind_test` 00:04；无答案“校园停车费是多少”只给弱证据、不编答案。",
    indent=False,
)
para(
    "**边界与未来**：基础题、问答、计划与五角色均为本地规则；语言与语义评分有限，不宣称“保证完全理解”。选做拓展题需网络、可能有偏差，以原文为准；后续仍保留引用与拒答边界。",
    indent=False,
)
# core properties
doc.core_properties.title = "TimeSeek 知识时光机：基于多模态语义融合的长视频知识定位与智能追溯系统"
doc.core_properties.subject = "《深度学习实践》期末项目 · 项目文档"
doc.core_properties.author = "XX组（成员A / B / C / D，姓名待填）"
doc.core_properties.keywords = "TimeSeek, 长视频检索, 多模态, Whisper, RapidOCR, BGE, 证据回看"

OUT_DIR.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print("written", OUT, "tables", TABLE_NO[0], "figures", FIG_NO[0], "paragraphs", len(doc.paragraphs))
