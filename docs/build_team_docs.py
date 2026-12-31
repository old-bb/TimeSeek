# -*- coding: utf-8 -*-
"""Build the four-member team division table and four personal contribution statements.

Members are 07组: 侯烁 (A, 组长/项目负责人), 单议 (B, 语音与画面证据管线), 李新宇 (C, 前端与证据交互),
杨子谦 (D, 测试、运行与材料复核). Content follows the actual project work packages and each member's
final contribution statement.
Only qualitative descriptions are used (no numeric contribution fields).

Outputs (交付材料/):
  07组_TimeSeek知识时光机_小组任务分工表.docx
  07组_TimeSeek知识时光机_个人贡献说明_侯烁.docx ... _杨子谦.docx
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "交付材料"
INK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x44, 0x44, 0x44)
BODY = "宋体"
HEAD = "黑体"
ASCII = "Times New Roman"
PROJECT = "TimeSeek知识时光机——面向长教学视频的证据检索与学习系统"
GROUP = "07组"
DOC_DATE = "2026年12月31日"
MEMBERS = {
    "A": ("侯烁", "20247209"),
    "B": ("单议", "20247204"),
    "C": ("李新宇", "20247307"),
    "D": ("杨子谦", "20247125"),
}


def font(run, *, size=10.5, bold=False, color=INK, east=BODY, ascii_font=ASCII):
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), east)


def new_doc(landscape=False):
    d = Document()
    s = d.sections[0]
    if landscape:
        s.orientation = WD_ORIENT.LANDSCAPE
        s.page_width, s.page_height = Cm(29.7), Cm(21.0)
        s.top_margin = s.bottom_margin = Cm(1.7)
        s.left_margin = s.right_margin = Cm(1.7)
    else:
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.top_margin = s.bottom_margin = Cm(2.2)
        s.left_margin = s.right_margin = Cm(2.3)
    st = d.styles["Normal"]
    st.font.name = ASCII
    st.font.size = Pt(10.5)
    st.font.color.rgb = INK
    st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY)
    st.paragraph_format.line_spacing = 1.3
    st.paragraph_format.space_after = Pt(3)
    return d


def header_footer(d, label):
    sec = d.sections[0]
    hp = sec.header.paragraphs[0]
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(16.4 if sec.page_width < Cm(25) else 26.3), WD_TAB_ALIGNMENT.RIGHT)
    hp.paragraph_format.space_after = Pt(0)
    r = hp.add_run(label)
    font(r, size=8, color=GRAY)
    hp.add_run("\t")
    r2 = hp.add_run(" ")
    # page field
    run = hp.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "
    sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "1"
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    for el in (b, it, sep, t, e):
        run._r.append(el)
    font(run, size=8, color=GRAY)
    pPr = hp._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr"); bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "4"); bottom.set(qn("w:space"), "3"); bottom.set(qn("w:color"), "999999")
    pBdr.append(bottom); pPr.append(pBdr)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run(f"{GROUP} · 《深度学习实践》期末项目")
    font(r, size=8, color=GRAY)


def add_field(par, instr: str, *, size=8, color=GRAY):
    run = par.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "
    sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "1"
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    for el in (b, it, sep, t, e):
        run._r.append(el)
    font(run, size=size, color=color)


def statement_header_footer(d, name: str):
    """Header/footer used by the four personal contribution statements."""
    sec = d.sections[0]
    hp = sec.header.paragraphs[0]
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(16.4), WD_TAB_ALIGNMENT.RIGHT)
    hp.paragraph_format.space_after = Pt(0)
    r = hp.add_run(f"TimeSeek 知识时光机 · 个人贡献说明（{name}）")
    font(r, size=8, color=GRAY)
    hp.add_run("\t")
    r2 = hp.add_run("《深度学习实践》期末项目")
    font(r2, size=8, color=GRAY)
    pPr = hp._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr"); bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "4"); bottom.set(qn("w:space"), "3"); bottom.set(qn("w:color"), "999999")
    pBdr.append(bottom); pPr.append(pBdr)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("第 ")
    font(r, size=8, color=GRAY)
    add_field(fp, "PAGE")
    r = fp.add_run(" 页 / 共 ")
    font(r, size=8, color=GRAY)
    add_field(fp, "NUMPAGES")
    r = fp.add_run(" 页")
    font(r, size=8, color=GRAY)


def p(d, text="", *, size=10.5, bold=False, color=INK, align=None, indent=True, before=0, after=3, line=1.3):
    para = d.add_paragraph()
    pf = para.paragraph_format
    if align == "center":
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        pf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    else:
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        pf.first_line_indent = Pt(size * 2)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    r = para.add_run(text)
    font(r, size=size, bold=bold, color=color, east=HEAD if bold and size >= 12 else BODY)
    return para


def heading(d, text, level=2):
    para = d.add_paragraph()
    pf = para.paragraph_format
    pf.space_before = Pt(11 if level == 2 else 7)
    pf.space_after = Pt(3)
    pf.keep_with_next = True
    pf.line_spacing = 1.2
    r = para.add_run(text)
    font(r, size=12.2 if level == 2 else 11, bold=True, color=INK, east=HEAD, ascii_font=HEAD)
    return para


def add_rich(para, text, *, size=10.2, color=INK):
    """Mini markup for team docs: **bold** and `code`."""
    for part in re.split(r"(\*\*.*?\*\*|`.*?`)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = para.add_run(part[2:-2])
            font(r, size=size, bold=True, color=color)
        elif part.startswith("`") and part.endswith("`"):
            r = para.add_run(part[1:-1])
            font(r, size=size - 0.7, color=color, ascii_font="Consolas")
        else:
            r = para.add_run(part)
            font(r, size=size, color=color)


def bullet(d, text, *, size=10.2, after=2.2):
    para = d.add_paragraph(style="List Bullet")
    pf = para.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Pt(18)
    pf.first_line_indent = Pt(-12)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.28
    add_rich(para, text, size=size)
    return para


def numbered_rich(d, num, text, *, size=10.2, after=2.2):
    """Numbered paragraph with rich text, used by the revised C statement."""
    para = d.add_paragraph()
    pf = para.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Pt(size * 2)
    pf.first_line_indent = Pt(0)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.28
    r = para.add_run(f"{num}. ")
    font(r, size=size, bold=True)
    add_rich(para, text, size=size)
    return para


def term_para(d, text, *, size=10.2, after=2.2, hanging=72):
    """Description-list paragraph: bold term at the margin, wrapped lines indented."""
    para = d.add_paragraph()
    pf = para.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Pt(hanging)
    pf.first_line_indent = Pt(-hanging)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.28
    add_rich(para, text, size=size)
    return para


def rich_para(d, text, *, size=10.2, indent=True, after=2.4):
    """Body paragraph with **bold** lead, used for problems and limitations."""
    para = d.add_paragraph()
    pf = para.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        pf.first_line_indent = Pt(size * 2)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.3
    add_rich(para, text, size=size)
    return para


def set_cell_margins(cell, top=45, bottom=45, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{k}"); el.set(qn("w:w"), str(v)); el.set(qn("w:type"), "dxa"); mar.append(el)
    tcPr.append(mar)


def cell_border(cell, *, bottom=True, sz="6"):
    tcPr = cell._tc.get_or_add_tcPr()
    bd = OxmlElement("w:tcBorders")
    edge, s = ("bottom", sz) if bottom else ("top", sz)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single"); el.set(qn("w:sz"), s); el.set(qn("w:space"), "0"); el.set(qn("w:color"), "1A1A1A")
    bd.append(el)
    tcPr.append(bd)


def make_table(d, headers, rows, widths, *, font_size=8.6, header_size=8.5):
    t = d.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom"):
        el = OxmlElement(f"w:{edge}"); el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "8"); el.set(qn("w:space"), "0"); el.set(qn("w:color"), "1A1A1A"); borders.append(el)
    for edge in ("left", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}"); el.set(qn("w:val"), "nil"); borders.append(el)
    tblPr.append(borders)
    layout = OxmlElement("w:tblLayout"); layout.set(qn("w:type"), "fixed"); tblPr.append(layout)

    def fill(cell, text, *, bold, center, size):
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell)
        para = cell.paragraphs[0]
        para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.line_spacing = 1.16
        # allow line breaks in text
        for idx, part in enumerate(str(text).split("\n")):
            if idx:
                para.add_run().add_break()
            r = para.add_run(part)
            font(r, size=size, bold=bold, east=BODY)

    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader")); trPr.append(OxmlElement("w:cantSplit"))
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]; c.width = Cm(widths[j]); fill(c, h, bold=True, center=True, size=header_size); cell_border(c)
    for i, row in enumerate(rows):
        tr = t.rows[i + 1]
        trPr = tr._tr.get_or_add_trPr(); trPr.append(OxmlElement("w:cantSplit"))
        for j, val in enumerate(row):
            c = tr.cells[j]; c.width = Cm(widths[j])
            fill(c, val, bold=(j == 0), center=(j == 0), size=font_size)
    for j, w in enumerate(widths):
        t.columns[j].width = Cm(w)
    return t


# ================================================================ 分工表
DIV_HEADERS = ["成员", "具体负责任务", "预期交付物", "任务难度建议", "工作量说明", "实际完成情况"]
DIV_ROWS = [
    [
        "侯烁\n（组长 / 项目负责人）\n学号：20247209",
        "选题与总体方案；统一时间轴、窗口、四模式检索与融合设计；dev 校准与冻结评测协议；补充统计、真实素材外测设计与分析；核心检索/评测代码集成；**配套讲义功能（视频→一本书）与 AI 助教（知识点闯关、基础题本地规则、外接 DeepSeek API 进阶题、二级入口“排个计划”）**的方案与实现；AI 辅助开发的组织与复核；项目文档统稿、PPT 与答辩。",
        "app/services/{align,rank,search,embed,evaluation}.py；app/services/{handout,assistant,practice}.py；scripts/{evaluate,extra_stats,evaluate_real_ext,asr_prompt_ablation}.py；reports/{calibration.json,test_frozen_v1/,real_ext_v1/,asr_prompt_ablation/}；data/real_ext_v1/；tests/test_practice_extension.py；.env.example；docs/figures_v3/；项目文档、PPT、答辩材料",
        "高：横跨方案、检索/评测、统计与文档，需要守住冻结协议并集成多个模块。",
        "贯穿需求、方案、后端检索与评测、配套讲义与“排个计划”实现、真实素材外测、文档统稿和答辩准备；负责上述交付物的设计、实现与复核，工作覆盖项目的多个阶段。",
        "已完成：统一时间轴与四模式检索；dev 校准与 test_frozen_v1 冻结测试；补充统计（MRR@3、oracle、McNemar）；真实素材外测 24 题（real_ext_v1）；Whisper 领域提示 dev 消融；**配套讲义功能（HTML/Word/Markdown 三种导出）与 AI 助教“排个计划”功能（按天分配、预算检查、复盘计入总时长）、5 角色多智能体评议（答疑/同学回答评议）**；**AI助教以知识点闯关为主，过关后可做进阶题，由外接DeepSeek API生成（密钥存本地.env）**；外接 API 进阶题 11 项测试；复核并合入 Kcc44 的回归与修复测试（补充统计、学习计划、进阶题多轮校验与迟到回复等），pytest 合计 81 项；项目文档定稿为40页、34表、23图（含14个编号公式；检索、讲义、闯关、计划与评测构成主线），并在升级版基础上完成统稿与纠错；答辩PPT（19页=17页主讲+2页备查）。",
    ],
    [
        "单议\n（语音与画面证据管线）\n学号：20247204",
        "语音转写与画面 OCR 两条证据链：Whisper-small / RapidOCR 接入；2 s 采样、画面差判页、10 s 强制、同页合并、纯页码过滤、近同帧跳过；长句按词时间切短；样片讲稿与题库草稿；真实素材题目整理；协助 Whisper 领域提示消融。",
        "app/services/{asr,ocr,media,pipeline}.py 及配置调用；samples/ 4 段样片与 manifest；_work/media/{scripts.json,question_drafts.jsonl,build_samples.py}；data/real_ext_v1/（题目整理与复核）；reports/asr_prompt_ablation/（协助）",
        "中：涉及音视频解码、抽帧判页、OCR 参数与时间边界，需要逐项核对样例。",
        "覆盖语音与画面两条证据链的接入与参数调试、样片/讲稿准备、真实素材题目整理与问题复核；交付物集中在管线与数据准备。",
        "已完成 4 段样片、54 题标注初稿；完成主片/盲测/真实公开课的 ASR + OCR 建库；实现判页、同页合并与纯页码过滤（demo 5→4 页）；整理真实素材 24 题及目标区间；配合完成 ASR 提示消融；配合核对讲义按课件页归并 ASR 原文（demo 4 章 / 主片 14 章）。",
    ],
    [
        "李新宇\n（前端与证据交互）\n学号：20247307",
        "视频库、证据工作台、实验报告三页面，**配套讲义书页 `/handout/:id`、AI 助教 `/assistant`**（知识点闯关 / 进阶题（可选） / 二级入口「问一句」「排个计划」/ 五角色面板）的 Vue 3 + TypeScript 实现；播放器与证据卡联动（仅点击 seek、误差校验、过期响应、IME 防误触）；字幕/关键画面页签；实验页筛选、展开与查看视频；2026-12-27 视觉升级；OCR 展示清理与封面刷新 bug 修复；前端 e2e。",
        "web/src/{views,components,utils}/（含 HandoutView、AssistantView、AgentPanel、PracticePanel）；web/src/style.css；web/scripts/{ui-e2e,ui-capture}.mjs；web/screenshots/real-*.png 与 e2e-report-*.json；docs/figures_v3/ 中图6、图7、图16、图17、图18对应截图",
        "中：前后端状态联动、播放器时序与多种异常状态需要逐项验证。",
        "覆盖核心三页面与配套讲义/AI 助教两页前端、证据交互、视觉与响应式适配、浏览器端回归；交付物为完整前端、截图与 e2e 记录。",
        "已完成核心三页面与暖纸/墨色/朱砂编辑式视觉升级，及配套讲义/AI 助教两页；完成证据卡/详情/实验页交互；**实现配套讲义书页（封面/目录/章节/下载打印）与 AI 助教页（知识点闯关地图、基础题、答错依据、过关解锁、外接 API 进阶；问一句/计划/五角色收进二级入口）**；修复“刷新后真实封面退回占位”与“同窗画面 OCR 噪声”；加入回归断言；真实 UI 套件 26/26、mock 套件 28/28 通过；配套讲义/AI 助教页面浏览器走查无 console.error。",
    ],
    [
        "杨子谦\n（测试、运行与材料复核）\n学号：20247125",
        "测试与验收：pytest（含配套讲义/多智能体 4 项与外接 API 进阶题 11 项测试）、HTTP e2e、doctor、真实素材外测复核；新页面浏览器走查；系统运行说明与一键启动演示脚本；交付材料清单、命名与文档数字一致性核对；答辩讲稿、演示操作卡与备用回放；协助维护复现脚本。",
        "tests/（含 test_handout_assistant.py 7 项、test_extra_stats.py 4 项、test_practice_extension.py 11 项、test_check_new_features.py 1 项）；scripts/{e2e_check,doctor,evaluate_real_ext}.py（复核）；交付材料/README_提交前必读.md；docs/答辩提纲与演示脚本.md；启动演示.bat；演示操作卡；交付包（docx/pptx/zip）",
        "中：需要跨模块执行验收并核对环境、材料与数字，强调可复现。",
        "覆盖单元/端到端验收、运行说明、演示脚本、材料清单与一致性复核；交付物为可复现的验证记录与提交材料。",
        "已完成 pytest 81 项（含配套讲义/多智能体/学习计划 7 项、补充统计 4 项、外接 API 11 项，其中 Kcc44 的回归与修复测试经复核合入）、HTTP e2e 26/26、doctor 8/8 复验；完成配套讲义/AI 助教页面浏览器走查（讲义 4 章/4 帧/3 个下载/6 道自测；闯关地图/基础题/外接 API 进阶；答疑 5 角色/3 条出处；计划 7 天）；整理交付清单与命名规则；核对文档关键数字与 reports 一致；复核真实素材 24 题（含 rx16 区间边界修正）；编写答辩演示脚本与演示操作卡。",
    ],
]


def build_division():
    d = new_doc(landscape=True)
    header_footer(d, "TimeSeek 知识时光机 · 小组任务分工表")
    para = d.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_after = Pt(3)
    r = para.add_run("小组任务分工表"); font(r, size=20, bold=True, east=HEAD, ascii_font=HEAD)
    p(d, "课程：《深度学习实践》　|　项目题目：" + PROJECT, size=9.2, color=GRAY, align="center", indent=False, after=2)
    p(d, f"组号：{GROUP}　|　组长：侯烁　|　日期：{DOC_DATE}", size=9.2, color=GRAY, align="center", indent=False, after=8)
    p(d, "本表按四个工作包列明各成员的具体负责任务、预期交付物、任务难度建议、工作量说明与实际完成情况。侯烁为组长/项目负责人；单议负责语音与画面证据管线；李新宇负责前端与证据交互；杨子谦负责测试、运行与材料复核。", size=9.0, color=GRAY, indent=False, after=6)
    make_table(d, DIV_HEADERS, DIV_ROWS, [3.0, 6.7, 5.5, 2.6, 3.4, 5.0], font_size=8.0, header_size=8.2)
    p(d, "注：任务难度为定性判断；工作量按负责范围与交付物描述。", size=8.5, color=GRAY, indent=False, before=5, after=2)
    out = OUT / f"{GROUP}_TimeSeek知识时光机_小组任务分工表.docx"
    d.save(out)
    print("written", out)


# ================================================================ 个人贡献说明
PEOPLE = {
    "A": {
        "role": "组长 / 项目负责人",
        "scope": "负责项目总体方案、检索与评测主线、配套讲义与“排个计划”功能实现、真实素材外测与文档统稿，并组织 AI 辅助开发与最终复核。",
        "done": [
            "**总体方案与算法设计：** 确定“双路证据 + 四模式检索 + 证据卡回看”的总体方案；实现/维护统一时间轴、12 s/6 s 时间窗、窗口内 BGE 余弦打分、0.8/0.2 融合、去重与锚点/预播点规则。",
            "**评测协议与实验：** 设计 dev 24 题校准 + blind_test 30 题冻结测试协议；生成 calibration.json 与 test_frozen_v1 的 summary/predictions/config；维护 config_hash 与阈值联动，避免测试集参与调参。",
            "**补充统计：** 编写 `scripts/extra_stats.py`，在既有预测上计算 MRR@3（fusion 0.910）、oracle 上界（asr∨ocr 24/24 vs fusion 20/24）、fusion 与各基线的配对检验（McNemar 精确检验）及错题偏离距离，并写进项目文档 §6.2 与附录 B.1。",
            "**真实素材外测：** 组织李宏毅 CNN 10 分钟片段 24 题（18 正例 + 6 无答案）外部抽测；编写 `scripts/evaluate_real_ext.py` 与 `--no-latest` 开关，输出独立的 reports/real_ext_v1；fusion Hit@1 83.3%、Hit@3 94.4%、无答案误报 0/6，并完成 3 道失败样例归因。",
            "**Whisper 领域提示消融：** 编写 `scripts/asr_prompt_ablation.py`，在 dev 两段视频上比较 baseline / initial_prompt / hotwords 的 CER、exact 二元组覆盖与 dev 检索；仅用于 dev，不触碰 test_frozen_v1 与生产索引。",
            "**配套讲义功能与“排个计划”功能：** 设计并实现配套讲义功能（`app/services/handout.py`：按课件页成章、严格只用 OCR 原文 + ASR 原话、保留关键帧、时间范围与书末配套自测，提供 HTML / Word / Markdown 三种下载与打印样式）和“排个计划”功能（`app/services/assistant.py`：按天数 × 每天分钟数把章分到每天，多出的天数转为复盘或自测日，按最忙一天检查预算并把复盘计入总时长，对应 `POST /api/assistant/plan` 接口与 AI 助教二级入口）；同时实现检索员 / 课程助教 / 事实核查员 / 学习规划师 / 评议主席 5 个本地规则角色及答疑、同学回答评议；提供学习功能接口与 2 个页面，配套测试。",
            "**后端检索/索引集成：** 复核 `align.py`、`rank.py`、`search.py`、`embed.py`、`evaluation.py` 的规则与边界（T01–T06）；检查锚点、预播、去重、单路退化与阈值应用。",
            "**文档与答辩：** 按研究论文结构完成项目文档定稿（40页、34表、23图、14个编号公式；摘要—引言—相关工作—系统设计—方法—实现—实验—讨论—结论），在升级版基础上完成统稿、图表补齐与错误校订；统稿分工表、贡献说明与答辩PPT（19页=17页主讲+2页备查）；准备答辩口径与追问。",
            "**AI 辅助开发的组织与复核：** 明确任务拆分、验收标准与数据边界；对 AI 辅助生成的代码、图表与文档逐项复核，确认数字与 reports/ 一致，记录到 PROGRESS.md。",
        ],
        "files": [
            "`app/services/{align,rank,search,embed,evaluation}.py`（检索、融合、评测）；`app/services/{handout,assistant,practice}.py`（配套讲义、多智能体评议、知识点闯关与外接 API 进阶）",
            "`scripts/{evaluate,extra_stats,evaluate_real_ext,asr_prompt_ablation}.py`（评测与消融）",
            "`reports/calibration.json`、`reports/test_frozen_v1/`、`reports/real_ext_v1/`、`reports/asr_prompt_ablation/`",
            "`data/real_ext_v1/{questions.jsonl,videos.json,meta.json}`（真实素材外测题库）",
            "`docs/make_report_figures.py`、`docs/make_figures_v3.py`、`docs/figures_v3/`、`app/services/handout.py`、`app/services/assistant.py`、`web/src/views/{HandoutView,AssistantView}.vue`、`web/src/components/{AgentPanel,PracticePanel}.vue`、`tests/test_handout_assistant.py`、`tests/test_practice_extension.py`、`.env.example`",
            "`交付材料/07组_TimeSeek知识时光机_项目文档.docx`、`..._项目展示.pptx`、`..._小组任务分工表.docx`",
        ],
        "tests": [
            "`python -m scripts.evaluate --split dev --calibrate` → 阈值写成；`--split test --frozen` → test_frozen_v1 汇总（24 正例 + 6 无答案；fusion Hit@1 83.3%、Hit@3 100%、误报 0/6）。",
            "`python -m pytest -q` → **81 passed**（含 `tests/test_handout_assistant.py` 7 项、`tests/test_extra_stats.py` 4 项、`tests/test_practice_extension.py` 11 项与 `tests/test_check_new_features.py` 1 项：补充统计区间边界、学习计划归章/预算/复盘回归、外接 API 配置/调用/鉴权/缺 Key/输出校验、返回模型元数据、多轮计算题拒绝、非文本选项与报告真实性）；讲义 HTML/Word/MD 下载、QA 五角色、同学回答评议与拒答、学习计划覆盖/复盘日均通过。",
            "`python -m scripts.extra_stats` → MRR@3、oracle、McNemar、ok 精度与错题距离写入两份 `extra_stats.json`；核对无答案误报、分母与符号。",
            "`python -m scripts.evaluate_real_ext` → real_ext_v1（24 题；fusion 83.3%/94.4%，误报 0/6），并确认 `reports/latest.json` 仍指向 `test_frozen_v1`。",
            "`python -m scripts.asr_prompt_ablation --stage all` → dev-only 消融；核对未改动 test/生产索引。",
            "复核项目文档定稿（40页、34表、23图、14个编号公式）：Word渲染检查目录49条页码、图表编号与文内引用一致；核对关键数字与reports/一致（配套讲义与AI助教写入摘要、方法、实验与创新主线）。",
        ],
        "problems": [
            "**dev 题量偏少导致阈值不稳。** 原设计 dev 仅 8 题（demo），第一轮校准摆动较大；改为并入只作 dev 的 lecture_main 16 题共 24 题，并在文档中如实说明调整；blind_test 30 题始终不参与调参。",
            "**小样本下“fusion 最好”不能说过头。** 复核发现 oracle（asr/ocr 取优）24/24，而 fusion 20/24，且与单路的 McNemar 检验 p 值不显著；因此没有改阈值或改 test，而是把差距写成“下一步重排/路由”的依据，并在报告保留全部失败样例与 95% CI。",
        ],
        "gaps": [
            "未重训/微调三个预训练模型；深度学习贡献集中在选型、对齐/融合、评测与误差分析。",
            "真实素材外测的 24 题由项目组事后标注、非独立盲标，样本仍小；阈值沿用合成 data 的 dev 校准。",
            "尚未实现 cross-encoder 重排、学习式融合或生成式问答；oracle 差距说明重排值得尝试，但本轮没有用 test 做尝试。",
            "配套讲义是“原文编排”而非教师官方教材；多智能体是本地规则角色、不是 LLM Agent，语言组织与语义级评分有限；学习计划按内容量估算、不替代老师安排。",
        ],
    },
    "B": {
        "role": "语音与画面证据管线",
        "scope": "负责音频转写、关键帧 OCR 与证据单元生成，以及样片/题库与真实素材题目整理。",
        "done": [
            "**语音转写：** 接入 faster-whisper-small（CPU int8、zh、beam 3、VAD、词时间戳）；完成 16 kHz 单声道解码、音轨偏移补偿、>10 s 长句按词时间切短（主片 194 段→203 单元、盲测 168→170），并输出带起止毫秒的 aN 单元。",
            "**画面 OCR：** 接入 RapidOCR；实现 2 s 采样（取真实 PTS）、画面差 ≥0.04 判页、10 s 强制 OCR、置信度 0.55、最长边 1600、同页合并、纯页码过滤与近同帧跳过。主片 18,925 帧仅 14 次 OCR；真实课 300 候选→25 次、跳过 265 帧。",
            "**证据与关键帧：** 保留 25 页关键帧与 OCR 行，生成 oN 页面单元及起止；处理页码 OCR 抖动（demo 5→4 页）与静态页重复；配合长视频时间轴与字幕/关键画面页签。",
            "**样片与题库：** 参与 4 段自制样片（demo 90 s、lecture_main 12:37、blind_test 8:56、new_demo 40 s）的讲稿/幻灯片/合成语音与 54 题标注初稿；在 `_work/media/scripts.json`、`question_drafts.jsonl` 中保留可复现来源。",
            "**真实素材整理：** 依据李宏毅 CNN 片段逐页摘要与 ASR 文本，整理 real_ext_v1 的 24 题（18 正例 + 6 无答案）与目标页/区间草稿；配合复核 ASR 单元边界（rx16）与 screen 词项。",
            "**ASR 提示消融协助：** 配合跑 dev 两段视频的 baseline / prompt / hotwords 转写与文本核对，确保只用 dev、不碰 test。",
            "**配套讲义原文编排配合：** 以课件关键帧（OCR 页）为章、ASR 句按时间重叠最大归页，核对 demo 4 章 / 主片 14 章的页—口播归属；确认不重叠口播进入“衔接与补充口播”、原文不改写。",
        ],
        "files": [
            "`app/services/asr.py`、`app/services/ocr.py`、`app/services/media.py`、`app/services/pipeline.py`（相关配置调用）",
            "`samples/local/*.mp4`、`samples/manifest.json`、`samples/README.md`",
            "`_work/media/{scripts.json,question_drafts.jsonl,build_samples.py,asr_check.py}`",
            "`data/real_ext_v1/questions.jsonl`（题目草稿与目标区间核对）",
            "`reports/asr_prompt_ablation/transcripts/`（配合实验）；`app/services/handout.py`（配合核对页—口播归属规则）",
        ],
        "tests": [
            "`python -m scripts.index_video --file samples/local/demo.mp4 --alias demo` → 4 页 OCR / 5 条 ASR / 14 窗；lecture_main → 14 页 / 203 句 / 126 窗。",
            "`python -m scripts.doctor --offline` → 8/8（含 ASR、OCR、PyAV 本地检查）。",
            "`python -m scripts.e2e_check --port 8010` → 26/26（新片 new_demo 39.96 s 上传→70.9 s 解析→检索→重启复用）。",
            "核验 0/1 网格噪声：真实片段共 452 个孤立 token（单页 33–36 个）；展示层清理后同窗画面从 30+ 行缩为一行。",
            "核对配套讲义：真实接口返回 demo 4 章 / 4 张关键帧 / 6 道自测（只取有答案且对应课件页的题），OCR 行与原始索引逐条对照（仅去纯页码/0-1 噪声、去重、加标点，不改写）。",
        ],
        "problems": [
            "**页码被 OCR 拆页。** demo 的 `1/4` 被识别成不同写法，导致同页被拆成 5 页；在 OCR 后处理中过滤纯页码行，并把页码排除出同页合并键后，demo 回到 4 页。",
            "**长句跨窗、ASR 抢跑。** 部分 ASR 句子超过 10 s，跨多个时间窗，导致证据长度不一；改为按词时间戳切短后再建 aN 单元（194→203、168→170），并保留原句用于核对。",
        ],
        "gaps": [
            "Whisper-small 对英文术语与部分男声仍会错字（kernel→carnal、neuron→NewRoll、receptive field→Receptive View），领域提示消融未能彻底解决。",
            "OCR 对公式、上下标、希腊字母与 0/1 网格不稳定；目前仅在展示层清理噪声，未改索引文本。",
        ],
    },
    "C": {
        "role": "前端与证据交互",
        "scope": "本人在项目中负责前端与证据交互，工作范围包括：视频库（/）、证据工作台（/watch/{id}）、实验报告（/experiments）三个核心页面，以及配套讲义（/handout/{id}）与AI助教（/assistant，含知识点闯关、可选进阶题及“问一句”“排个计划”两个二级入口）两个学习页面；播放器与证据卡的联动、界面视觉升级、OCR展示清理、封面刷新缺陷修复，以及浏览器端到端回归。",
        "numbered_done": True,
        "done": [
            "**核心三页面。** 使用Vue 3 + TypeScript + Vite实现视频库、证据工作台与实验报告；五个页面共用API层与类型定义，不引入外部UI组件库、字体或CDN，图标为内联SVG，核心页面断网可用；仅进阶题（可选）按需调用外接API。",
            "**播放器与证据联动。** 采用原生<video>元素与HTTP Range播放；只有点击证据卡或“回到原片”才写入currentTime，seeked后读回实际位置并校验误差不超过1 s，超过时只校正一次；timeupdate仅用于字幕与关键画面高亮，不反向seek；快速连续提问使用AbortController与请求序号丢弃过期响应；中文输入法组词期间的Enter不触发提交。",
            "**证据卡与实验页。** 证据卡展示来源、锚点、主证据、同窗上下文、三路分数、关键帧与跳转起点，并实现证据充分/弱证据/未找到三态；实验页展示核心对照表、分题型矩阵与120行逐题明细（按模式、题型与“只看失败样例”筛选，可展开查看前三条、区间、误差与延迟，并可带原问题与模式“查看视频”），配置快照与校准记录改为折叠。",
            "**视觉升级（2026-12-27）。** 改为暖纸、墨色、朱砂的编辑式界面：标题使用本机思源宋体Heavy，正文使用Noto Sans SC；去掉眉标、编号与英文小标签等模板化小字；视频卡片使用真实首帧封面；实验页配置与校准信息折叠；响应式布局在960 px以下转为纵排，390 px设备视口无横向溢出。",
            "**缺陷修复与展示层清理。** 修复“点击刷新后真实首帧退回占位字”：根因是watch监听返回新数组导致每次列表刷新都把ready重置，而<video>并未重新加载；改为监听id@rev字符串并加入回归断言，刷新前后coversReady均为5/5。新增utils/text.ts的tidyOcrText，仅对展示层的OCR文本去除纯数字/符号行、单双字符碎片与重复行，不改动索引与原始文本；同窗画面从30+行缩为一行，超过110字符时默认3行截断并可展开。",
            "**配套讲义与AI助教页面。** 实现/handout/:id讲义书页（封面、目录、章节、关键帧、课件原文、老师原话、课后自测、下载HTML/Word/Markdown与打印/存为PDF）与/assistant页面（默认知识点闯关学习地图、基础题、答错展示原文依据、整轮重练、一次全对解锁下一章、外接API进阶题；“问一句”“排个计划”、同学回答评议、N天学习计划与五角色收进二级入口）；顶栏提供“AI助教”入口，工作台与视频卡片提供“配套讲义”入口；两页在1366 px与窄屏下完成响应式适配，走查无console.error。",
            "**前端回归。** 维护web/scripts/ui-e2e.mjs真实套件（26项）与mock套件（28项），补充ui-capture.mjs走查学习页面；保存真实截图与e2e报告。",
        ],
        "files": [
            "**页面与组件：** web/src/views/{LibraryView,WatchView,HandoutView,AssistantView,ExperimentsView}.vue；web/src/components/{AgentPanel,AppHeader,EvidenceCard,HealthBadge,VideoCard,VideoCover,PracticePanel,Icon}.vue；web/src/{api.ts,types.ts,router.ts,style.css}；web/src/utils/text.ts。",
            "**测试与截图：** web/scripts/{ui-e2e.mjs,ui-capture.mjs}；web/screenshots/real-*.png；web/screenshots/e2e-report-{real,mock}.json。",
            "**构建产物：** web/dist/（由FastAPI同源托管；typecheck、build与verify:dist通过）。",
            "**文档配图：** docs/figures_v3/中图6（证据工作台）、图7（证据卡详情）、图16（视频库）、图17（实验报告）、图18（逐题明细）及对应截图；本说明图1取自web/screenshots/real-watch-seek.png。",
        ],
        "files_style": "term",
        "tests": [
            "**类型检查与构建：** npm run typecheck、npm run build通过；npm run verify:dist通过，构建产物无mock残留、无外部资源请求。",
            "**真实后端UI套件：** node web/scripts/ui-e2e.mjs --suite real --base http://127.0.0.1:8000 → 26/26，覆盖URL自动检索、seeked误差0 ms、关键帧加载、输入法防误触、过期响应丢弃、刷新后真实封面保持、空查询提示等（记录：web/screenshots/e2e-report-real.json，26项通过、0失败、0 console error）。",
            "**mock套件：** node web/scripts/ui-e2e.mjs --suite mock --base http://127.0.0.1:8010 → 28/28，覆盖单通道模式禁用与文字提示、空结果引导、筛选/展开/查看视频、重试轮询、上传缓存与上传轮询等（记录：web/screenshots/e2e-report-mock.json，28项通过、0失败、0 console error）。",
            "**响应式：** 390 px设备视口经CDP实测innerWidth=390、scrollWidth=390，三个核心页面无横向溢出；960 px以下转为纵排布局；1366×768下首屏可见播放器、输入框与首条命中（真实套件已断言）。",
            "**新页面走查：** /handout/demo为4章 / 4个关键帧 / 5个目录项 / 3个下载入口 / 6道自测；/assistant五角色折叠核对、3条出处，学习计划7天 / 5个角色 / 4个学习日+3个复盘日；均无页面JS异常与console.error。",
        ],
        "tests_style": "term",
        "problems": [
            "**刷新后真实封面丢失。** 点击“刷新”后，真实首帧退回“李/N/从/模”占位字。排查发现watch的监听源写成返回新数组的getter，列表刷新时必然触发回调并把ready置为false，而<video>元素并未重新加载（readyState=4），loadeddata不会再次触发，导致占位一直显示。将监听源改为id@rev字符串，只在视频身份或索引版本真正变化时重置，并在ui-e2e.mjs中加入“刷新列表不丢已加载的真实封面”回归断言；CDP实测刷新前后coversReady均为5/5。",
            "**同窗画面OCR噪声过长。** 真实公开课中0/1网格被OCR拆成几十行，把证据卡撑得很长。新增展示层函数tidyOcrText，丢弃纯数字/符号行、单双字符碎片与重复行，保留有信息的文字；同窗画面从30+行缩为一行（“Simplification 1 3 x3 x3 weights Receptive field”），超过110字符时默认3行截断并可展开/收起；索引文本、hit.ocr_text与检索指标均未改动。",
            "**证据卡选中态与页面滚动。** 选中OCR证据时，只滚动左侧“关键画面”列表内部，不把整页或播放器顶出视口；选中态同时使用墨色描边与“已选中”文字，不只依赖颜色。上述行为均由真实套件断言覆盖。",
        ],
        "gaps": [
            "移动端仅完成基础响应式适配（960 px以下纵排、390 px无横向溢出），尚未实现触屏手势与独立的移动端布局。",
            "证据卡未提供导出为图片或离线打印样式；讲义页的打印样式仅覆盖讲义本身。",
            "前端回归基于Edge headless与mock服务，尚未覆盖多浏览器矩阵与可访问性自动审计。",
            "后续计划：补充Firefox/Safari冒烟测试与axe可访问性检查；为EvidenceCard等组件补充组件级单测；完善讲义页与助教页的键盘导航与焦点管理。",
        ],
    },
    "D": {
        "role": "测试、运行与材料复核",
        "scope": "负责工程验收、系统运行说明、一键启动、交付材料整理与数字一致性复核，以及演示脚本与备用回放。",
        "done": [
            "**工程验收：** 组织并复核 pytest 81 项（含配套讲义/多智能体/学习计划 7 项、补充统计 4 项与外接 API 11 项；其中 Kcc44 的回归与修复测试经复核合入）、交接包排序夹具 10/10、`scripts.doctor --offline` 8/8、`scripts.e2e_check --port 8010` 26/26；核对上传/解析/检索/重启复用与 Range 200/206/416。",
            "**运行与演示：** 编写/更新系统运行说明与启动步骤；制作 `启动演示.bat`（检查模型与 8000 端口、启动后端、打开浏览器与健康检查）；整理预置演示问题与操作卡，生成备用截图回放视频（约 49 秒）。",
            "**真实素材外测复核：** 复核 real_ext_v1 的 24 题文字、目标页与区间；发现 rx16 原区间按页起点 220 s 切，而 ASR 答案句从 218.78 s 开始，导致 1.22 s 边界误判；复核 ASR 单元边界后改为 218000–256500 并重跑四模式。",
            "**评测脚本小修：** 为 `scripts/evaluate.py` 增加 `--no-latest`、让 `run_frozen_test` 支持 `update_latest`，并把 `app/services/reports.py::latest_experiment` 改为优先读取 `reports/latest.json` 指针（原先只按时间取最新目录，外测会被误当成官方报告）；保证真实外测不改写 latest，`/experiments` 仍指向 test_frozen_v1。",
            "**材料与一致性：** 维护 `交付材料/README_提交前必读.md`；核对材料清单、命名（组号_项目题目_…）、纸质/电子要求；逐项核对文档与 reports 的关键数字（fusion 83.3%、oracle 24/24、real_ext 83.3% 等）与截图/表格编号。",
            "**答辩材料：** 参与更新答辩提纲与演示脚本（12分钟、侯烁主讲并演示、追问清单）；准备现场操作卡与异常处理方案。",
            "**学习功能验收：** 编写 `tests/test_handout_assistant.py` 基础 4 项（抽取式讲义三格式、五角色答疑、同学回答评议与拒答、学习计划覆盖/复盘日）与 `tests/test_practice_extension.py` 的基础测试（外接 API 配置、调用、缓存、鉴权/缺 Key、输出校验）；复核并入 Kcc44 的 `test_extra_stats.py` 4 项、学习计划 3 项与进阶题多轮校验、迟到回复等回归测试后，pytest 合计 81 项；用 `ui-capture.mjs` 走查 `/handout/:id` 与 `/assistant`（讲义 4 章/4 帧/3 下载；闯关地图/基础题/外接 API 进阶；答疑 5 角色；计划 7 天），核对无 console.error；复核 requirements 增加 python-docx。",
        ],
        "files": [
            "`tests/`（12 个文件、81 项，含 `test_handout_assistant.py`、`test_extra_stats.py`、`test_practice_extension.py`、`test_check_new_features.py`）、`scripts/e2e_check.py`、`scripts/doctor.py`",
            "`交付材料/README_提交前必读.md`、`启动演示.bat`、`docs/演示操作卡.md`",
            "`docs/答辩提纲与演示脚本.md`；`交付材料/07组_..._系统运行说明.docx`（与既有版本核对）",
            "`reports/e2e/e2e_20261222_235223.json`、`reports/{pytest.txt,doctor.txt,check_ranking.txt}`、`web/screenshots/e2e-report-*.json`",
            "`reports/real_ext_v1/`、`data/real_ext_v1/`（复核记录）",
        ],
        "tests": [
            "`python -m pytest -q` → 81 passed；`python docs/handoff/check_ranking.py --module app.services.rank` → 10/10。",
            "`python -m scripts.doctor --offline` → 8/8；`python -m scripts.e2e_check --port 8010` → 26/26。",
            "`python -m scripts.evaluate_real_ext` → 24 题；核对 rx16 修正后 fusion 83.3%、Hit@3 94.4%、无答案误报 0/6；`reports/latest.json` 仍为 test_frozen_v1。",
            "核对交付文件：项目文档40页/34表/23图（含14个编号公式；配套讲义与AI助教为主要功能与创新）；PPT 19页/19页备注（17页主讲+2页备查；页1–16 8分15秒+演示3分钟+页17收束15秒）；源码ZIP目录结构；材料命名与README清单一致。",
        ],
        "problems": [
            "**真实外测把最新运行指针改走。** 首轮用 `--run-id real_ext_v1` 评测时，`run_frozen_test` 把 `reports/latest.json` 写成 real_ext，`/experiments` 会显示外测；发现后恢复为 test_frozen_v1，并加 `--no-latest` 开关与 latest 指针优先读取逻辑，令真实外测与正式冻结测试彻底分离；复验 `/api/experiments/latest` 返回 test_frozen_v1（30 题），pytest 仍全过。",
            "**rx16 区间边界误差 1.22 s。** 初始按目标页起点 220 s 标注，但答案 ASR 句 a94 从 218.78 s 起、a107 至 256.24 s；按页面切会误伤正确命中。按证据单元边界修正区间后重跑，并在文档中注明区间标注依据。",
        ],
        "gaps": [
            "验收主要在本机完成，未在第二台机器上从零复建模型与依赖；真实外测 24 题由项目组标注、未做第二人独立盲标——错误分析仍有主观成分。",
        ],
    },
}


SHOTS = {
    "A": [
        (ROOT / "web" / "screenshots" / "real-experiments.png",
         "图1 真实后端实验报告：test_frozen_v1主表（fusion Hit@1 83.3%、Hit@3 100%、无答案误报0/6；本人负责的冻结评测与报告）", 12.8),
        (ROOT / "docs" / "figures_v3" / "fig6_type_heatmap.png",
         "图2 分题型Hit@1热图（项目文档图20；仅画面题ASR 16.7% → OCR 100%；本人负责的补充统计与误差分析）", 11.8),
    ],
    "B": [
        (ROOT / "web" / "screenshots" / "real-watch-detail.png",
         "图1 真实后端证据详情：关键画面（关键帧）、OCR原文与三路分数（本人负责的OCR、证据单元与关键帧生成）", 15.6),
    ],
    "C": [
        (ROOT / "web" / "screenshots" / "real-watch-seek.png",
         "图1 真实后端工作台证据联动示例（锚点48.0 s，预播1 s，seeked误差0 ms）", 15.2),
    ],
    "D": [
        (ROOT / "web" / "screenshots" / "real-experiments.png",
         "图1 修复latest指针后，真实后端/experiments仍显示test_frozen_v1（30题/120条明细；本人负责的评测脚本小修与验收复核）", 9.8),
    ],
}

FIGURE_NOTES = {
    "C": "注：检索“Early Stopping”后，证据卡显示首条为画面证据、锚点00:48.0；点击“回到原片”，播放器定位到预播点00:47.0，定位反馈条显示“已定位到 证据 #1 00:47.0（目标00:47.0，误差0 ms）”。截图为真实后端界面（web/screenshots/real-watch-seek.png），界面文字为系统原始文案。",
}


def add_figure(d, path: Path, caption: str, width_cm: float = 15.6, note: str | None = None):
    """Insert a real screenshot/figure with a caption (keeps image+caption together)."""
    path = Path(path)
    if not path.exists():
        p(d, f"[缺图：{path}]", size=9, color=GRAY, indent=False)
        return
    para = d.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.keep_with_next = True
    para.paragraph_format.space_before = Pt(5)
    para.paragraph_format.space_after = Pt(1)
    para.add_run().add_picture(str(path), width=Cm(width_cm))
    cap = d.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(2 if note else 7)
    r = cap.add_run(caption)
    font(r, size=9.0, bold=True, color=INK)
    if note:
        np = d.add_paragraph()
        np.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        np.paragraph_format.space_after = Pt(7)
        np.paragraph_format.line_spacing = 1.22
        r = np.add_run(note)
        font(r, size=8.2, color=GRAY)


def build_person(key: str):
    info = PEOPLE[key]
    name, number = MEMBERS[key]
    d = new_doc(landscape=False)
    statement_header_footer(d, name)
    para = d.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_after = Pt(3)
    r = para.add_run("个人贡献说明"); font(r, size=20, bold=True, east=HEAD, ascii_font=HEAD)
    p(d, "课程：《深度学习实践》　|　项目题目：" + PROJECT, size=9.0, color=GRAY, align="center", indent=False, after=2)
    p(d, f"组号：{GROUP}　|　姓名：{name}　|　学号：{number}　|　组内角色：{info['role']}", size=9.6, align="center", indent=False, after=10)

    heading(d, "一、负责工作")
    p(d, info["scope"])
    heading(d, "二、完成内容")
    for idx, x in enumerate(info["done"], 1):
        if info.get("numbered_done"):
            numbered_rich(d, idx, x)
        else:
            bullet(d, x)
    heading(d, "三、成果文件与图示" if key == "C" else "三、成果文件与截图")
    for x in info["files"]:
        if info.get("files_style") == "term":
            term_para(d, x, hanging=42)
        else:
            bullet(d, x)
    for shot_path, caption, width_cm in SHOTS.get(key, []):
        add_figure(d, shot_path, caption, width_cm, note=FIGURE_NOTES.get(key))
    heading(d, "四、测试记录")
    for x in info["tests"]:
        if info.get("tests_style") == "term":
            term_para(d, x, hanging=42)
        else:
            bullet(d, x)
    heading(d, "五、遇到的问题与解决")
    for x in info["problems"]:
        if info.get("numbered_done"):
            rich_para(d, x)
        else:
            bullet(d, x)
    heading(d, "六、不足与后续改进")
    for x in info["gaps"]:
        if info.get("numbered_done"):
            rich_para(d, x)
        else:
            bullet(d, x)
    heading(d, "七、承诺与签名")
    p(d, "本人承诺以上内容真实，可接受核验。")
    p(d, "签名：____　　日期：____年__月__日", before=14, after=2)
    out = OUT / f"{GROUP}_TimeSeek知识时光机_个人贡献说明_{name}.docx"
    d.save(out)
    print("written", out)


if __name__ == "__main__":
    build_division()
    for k in ("A", "B", "C", "D"):
        build_person(k)
