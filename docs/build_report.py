# -*- coding: utf-8 -*-
"""Build the Word deliverables (项目文档 / 系统运行说明 / 分工表 / 个人贡献模板) from real reports.

Run:  python docs/build_report.py
Outputs: 交付材料/XX组_TimeSeek知识时光机_*.docx
"""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "交付材料"
OUT.mkdir(parents=True, exist_ok=True)
FIG = ROOT / "docs" / "figures"
SHOT = ROOT / "web" / "screenshots"
DATE = "2026 年 12 月 22 日"

NAVY = RGBColor(0x1E, 0x1B, 0x4B)
INDIGO = RGBColor(0x4F, 0x46, 0xE5)
GRAY = RGBColor(0x64, 0x74, 0x8B)
DARK = RGBColor(0x1F, 0x29, 0x37)
CN = "微软雅黑"


# --------------------------------------------------------------------------- data
summary = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))
cal = json.loads((ROOT / "reports" / "calibration.json").read_text(encoding="utf-8"))
preds = [json.loads(l) for l in (ROOT / "reports" / "test_frozen_v1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
devpreds = [json.loads(l) for l in (ROOT / "reports" / "dev_predictions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
e2e = json.loads((ROOT / "reports" / "e2e" / "e2e_20261222_235223.json").read_text(encoding="utf-8"))
audit_text = (ROOT / "reports" / "question_audit.md").read_text(encoding="utf-8")
MODES = ["keyword", "asr", "ocr", "fusion"]
MODE_CN = {"keyword": "关键词 keyword", "asr": "仅语音 asr", "ocr": "仅画面 ocr", "fusion": "语音+画面 fusion"}
TYPE_CN = {"exact": "原词 exact", "paraphrase": "改述 paraphrase", "screen": "仅画面 screen", "mixed": "两路上下文 mixed", "absent": "无答案 absent"}
TYPE_SHORT = {"exact": "原词", "paraphrase": "改述", "screen": "仅画面", "mixed": "两路上下文", "absent": "无答案"}


def M(mode: str, group: str) -> dict:
    return next(x for x in summary["metrics"] if x["mode"] == mode and x["group"] == group)


def pct(v, digits=1):
    if v is None:
        return "—"
    return f"{v * 100:.{digits}f}%"


def ms(v, digits=0):
    if v is None:
        return "—"
    return f"{v:.{digits}f}"


# --------------------------------------------------------------------------- docx helpers
def set_font(run, name=CN, size=None, bold=None, color=None, italic=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color


def shade(cell, hexcolor: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def set_cell_margins(cell, top=40, bottom=40, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for k, v in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{k}")
        el.set(qn("w:w"), str(v))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcPr.append(mar)


def add_page_number_footer(doc: Document, label: str = "TimeSeek 知识时光机 · 深度学习实践期末项目"):
    for section in doc.sections:
        footer = section.footer
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(label + "　·　第 ")
        set_font(r, size=8, color=GRAY)
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        rr = OxmlElement("w:r")
        t = OxmlElement("w:t")
        t.text = "1"
        rr.append(t)
        fld.append(rr)
        p._p.append(fld)
        r2 = p.add_run(" 页")
        set_font(r2, size=8, color=GRAY)


def new_doc(margins=(2.1, 2.0, 2.1, 2.0)):
    doc = Document()
    sec = doc.sections[0]
    sec.page_height = Cm(29.7)
    sec.page_width = Cm(21.0)
    sec.top_margin, sec.bottom_margin, sec.left_margin, sec.right_margin = [Cm(x) for x in margins]
    st = doc.styles["Normal"]
    st.font.name = CN
    st.font.size = Pt(10.5)
    st.font.color.rgb = DARK
    st.element.rPr.rFonts.set(qn("w:eastAsia"), CN)
    st.paragraph_format.line_spacing = 1.28
    st.paragraph_format.space_after = Pt(4)
    for lvl, size, color in ((1, 17, NAVY), (2, 13.5, NAVY), (3, 11.5, INDIGO)):
        hs = doc.styles[f"Heading {lvl}"]
        hs.font.name = CN
        hs.font.size = Pt(size)
        hs.font.bold = True
        hs.font.color.rgb = color
        hs.element.rPr.rFonts.set(qn("w:eastAsia"), CN)
        hs.paragraph_format.space_before = Pt(14 if lvl == 1 else 10)
        hs.paragraph_format.space_after = Pt(6)
    return doc


def para(doc, text="", *, size=10.5, bold=False, color=DARK, align=None, space_after=4, indent=None, italic=False):
    p = doc.add_paragraph()
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    elif align == "justify":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(space_after)
    if indent is not None:
        p.paragraph_format.first_line_indent = Cm(indent)
    r = p.add_run(text)
    set_font(r, size=size, bold=bold, color=color, italic=italic)
    return p


def bullet(doc, text, *, size=10.5, bold_prefix=None, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(2.5)
    if bold_prefix:
        r = p.add_run(bold_prefix)
        set_font(r, size=size, bold=True, color=NAVY)
    r = p.add_run(text)
    set_font(r, size=size, color=DARK)
    return p


def numbered(doc, text, *, size=10.5, bold_prefix=None):
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.space_after = Pt(2.5)
    if bold_prefix:
        r = p.add_run(bold_prefix)
        set_font(r, size=size, bold=True, color=NAVY)
    r = p.add_run(text)
    set_font(r, size=size, color=DARK)
    return p


def h1(doc, text):
    return doc.add_heading(text, level=1)


def h2(doc, text):
    return doc.add_heading(text, level=2)


def h3(doc, text):
    return doc.add_heading(text, level=3)


def table(doc, headers, rows, *, widths=None, header_fill="4F46E5", font_size=8.8, first_col_bold=False, align_center=True, note=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    hdr = t.rows[0].cells
    for i, htext in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(str(htext))
        set_font(r, size=font_size, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        shade(hdr[i], header_fill)
        set_cell_margins(hdr[i])
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for ci, val in enumerate(row):
            cells[ci].text = ""
            p = cells[ci].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (align_center and ci > 0) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(val))
            set_font(r, size=font_size, bold=(first_col_bold and ci == 0), color=DARK)
            if ri % 2 == 1:
                shade(cells[ci], "F1F5F9")
            set_cell_margins(cells[ci])
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    if note:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(note)
        set_font(r, size=8.2, color=GRAY)
    else:
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    set_font(r, size=8.6, color=GRAY)
    return p


def figure(doc, image_path: Path, cap: str, width_cm=15.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    if image_path.exists():
        p.add_run().add_picture(str(image_path), width=Cm(width_cm))
        caption(doc, cap)
    else:
        r = p.add_run(f"[图片缺失：{image_path.name}]")
        set_font(r, size=9, color=GRAY)


def callout(doc, title, body, *, fill="EEF2FF", title_color=INDIGO):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    cell = t.rows[0].cells[0]
    shade(cell, fill)
    set_cell_margins(cell, top=90, bottom=90, left=140, right=140)
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(title)
    set_font(r, size=10, bold=True, color=title_color)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    r2 = p2.add_run(body)
    set_font(r2, size=9.6, color=DARK)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def regen_scripts(doc):
    pass


# =========================================================================== 项目文档
def build_project_report():
    # 旧版（22 页靛蓝版式）已停用；项目文档由 docs/build_report_v2.py 生成（27 页学术报告版式）。
    raise RuntimeError("旧版项目文档生成器已停用：请运行 docs/build_report_v2.py；python docs/build_report.py 的 main 已自动调用 v2。")
    doc = new_doc()
    add_page_number_footer(doc)

    # ---- cover ----
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("深度学习实践 · 期末项目文档")
    set_font(r, size=14, bold=True, color=INDIGO)
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("TimeSeek 知识时光机")
    set_font(r, size=34, bold=True, color=NAVY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("面向长教学视频的证据检索与学习系统")
    set_font(r, size=16, bold=True, color=RGBColor(0x33, 0x41, 0x55))
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("记得内容，找得到时间，回得到原片。")
    set_font(r, size=13, color=GRAY)
    for _ in range(5):
        doc.add_paragraph()
    info = table(
        doc,
        ["项目信息", "内容"],
        [
            ["课程", "深度学习实践"],
            ["项目题目", "TimeSeek知识时光机——面向长教学视频的证据检索与学习系统"],
            ["组号 / 小组成员", "【待填：两位组号；成员姓名】"],
            ["完成日期", DATE],
            ["提交材料", "项目文档（本文档）、项目展示 PPT、完整源代码 ZIP、系统运行说明、小组任务分工表、个人贡献说明"],
        ],
        widths=[4.0, 11.5], font_size=10, first_col_bold=True, align_center=False,
    )
    page_break(doc)

    # ---- abstract ----
    h1(doc, "摘要")
    para(
        doc,
        "针对学习者“记得讲过什么、却找不到第几分钟讲过”的真实困境，本项目设计并实现了本地多模态视频知识定位系统 TimeSeek（知识时光机）。"
        "系统对本地教学视频做两路证据提取：faster-whisper-small 中文语音转写，以及 PyAV 按真实 PTS 采样、画面差分判页与 RapidOCR 课件读字；"
        "两路统一到整数毫秒时间轴，切分为 ASR 语句与 OCR 页面两类证据单元，并以 12 秒宽、6 秒步长的滑窗组织。"
        "检索端用 BAAI/bge-small-zh-v1.5 编码语义，比较关键词（字符二元组 Jaccard）、仅语音、仅画面、语音+画面融合四种模式；"
        "前端以“证据卡 + 关键帧 + 原话/画面原文 + 时间锚点 + 预播点”的方式呈现，点击即可跳回原视频核对，不做无依据的生成式回答。",
    )
    para(
        doc,
        "实验使用 4 段自制课件 + 合成语音样片（90 秒 demo、12 分 37 秒主片、8 分 56 秒盲测片、40 秒上传演示片）和 54 道人工构造标注题。"
        "开发集 24 题上完成四模式阈值校准后冻结，在独立视频的 30 题盲测集（6 类题型各 6 题）上得到："
        "fusion Hit@1 83.3%、Hit@3 100%，ocr 79.2%/95.8%，keyword 75.0%/95.8%，asr 70.8%/87.5%；"
        "四模式无答案误报率均为 0/6，fusion 正例拒答率最低（1/24）；预热后 fusion 检索延迟中位 37ms、P95 40.6ms。"
        "仅画面题上 asr Hit@1 仅 16.7%、ocr 达 100%，直接回答了“画面信息有没有用”。"
        "同时如实分析了 fusion 并非每题最优、ASR 同音错字、融合窗口效应、阈值向新视频迁移等失败样例，并给出置信区间与样本量限制。",
    )
    para(doc, "关键词：多模态检索；长视频定位；语音识别；OCR；中文句向量；证据追溯；可复现实验", size=10, color=GRAY)

    # ---- 1 background ----
    h1(doc, "1　项目背景与问题定义")
    h2(doc, "1.1　真实问题")
    para(
        doc,
        "复习课程录像时，常见的情形是：只记得老师讲过“训练集表现越来越好，换一批数据反而变差”，却想不起这句话出现在第几分钟、哪一页课件；"
        "或者只记得课件上写过一个术语（例如 Early Stopping、Batch Normalization），老师口头讲的时候只说了中文描述。"
        "传统做法有三类明显不足：① 拖进度条逐段翻找，长视频成本高；② 只搜字幕：字幕转写会漏掉/听错，且完全搜不到只出现在课件画面上的术语；"
        "③ 直接把整段视频交给大模型问答：容易编造没有依据的答案，也无法精确回看原片核对。",
    )
    para(
        doc,
        "因此我们把问题定义为：给定本地教学视频与一句自然语言提问，在视频时间轴上定位“讲了/写了相关内容”的片段，"
        "返回可核对的原始证据（讲解原话、课件画面文字、关键帧、时间），让用户一键回到原片确认；"
        "同时用对照实验量化“语音、画面、关键词、融合”各自的价值，回答“画面信息到底有没有用、融合是否一定更好”。",
    )
    h2(doc, "1.2　项目目标与取舍")
    para(
        doc,
        "首版验收动作：选取一段新视频，解析后用自己的话提问；前三条结果给出证据、点击能跳转；再搜一个只在课件中出现的词，切换纯语音/纯画面/融合模式比较差异；"
        "对片中无答案的问题应明确给出弱证据或空结果，而不是编造答案。",
    )
    para(
        doc,
        "技术取舍：核心检索不做生成式问答、章节标题、分段笔记等 P1；不在核心链路使用外部云服务；不训练大模型；把精力放在“两路证据 + 时间对齐 + 可验证的对照实验”上。"
        "核心推理在本机完成，断网可演示；只有 AI 助教过关后的选做进阶题接入外接大模型 API（默认 DeepSeek，需联网与本地 Key）。结果可复算、失败样例完整保留。",
    )

    # ---- 2 requirements ----
    h1(doc, "2　需求分析")
    h2(doc, "2.1　功能性需求")
    table(
        doc,
        ["优先级", "需求", "完成判据 / 验收方式"],
        [
            ["P0", "本地视频库与解析任务", "上传 MP4 后返回 video/job；状态机 queued→processing→ready/failed/interrupted；页面轮询到终态；重启后可复用；失败可定位、可重试"],
            ["P0", "带时间戳字幕与关键帧", "ASR 语句含起止毫秒与原话；抽帧保留真实 PTS、画面文字、关键帧图；两路共用同一时间原点"],
            ["P0", "四模式语义检索", "keyword / asr / ocr / fusion 可切换；返回证据卡（原话、画面原文、关键帧、锚点、预播点、分数、来源）；弱证据/空结果有明确状态"],
            ["P0", "证据回看联动", "点击证据卡/回到原片：currentTime=seek_ms/1000，seeked 后校验位置并播放；字幕、关键帧随播放高亮；过期响应不覆盖新结果"],
            ["P0", "可复算实验页", "dev 校准阈值 → 冻结 test；四模式 × 六组指标 + 逐题明细；报告文件可复算；空分母显示“—”；失败样例保留"],
            ["P0", "核心离线与可复现", "本地模型加载、核心链路无外网请求；仅 AI 助教选做进阶题访问外接 API（需本地 Key）；doctor 自检；pytest；真实 e2e；全部命令与证据写入 README/PROGRESS"],
            ["P1（未做）", "有出处的问答、章节标题、分段笔记", "时间不足；首版明确不实现，也不留空按钮"],
        ],
        widths=[1.7, 4.0, 9.8], font_size=8.8,
    )
    h2(doc, "2.2　非功能需求")
    bullet(doc, "所有接口、数据表、标注与评测统一使用整数毫秒，时间区间左闭右开；前端只在写入播放器时除以 1000。", bold_prefix="时间口径一致：")
    bullet(doc, "每个片段都能给出时间、原话/画面原文、关键帧与证据 ID；不把相似度标为“正确概率”；未校准或低分只给 weak 供浏览。", bold_prefix="可追溯、反幻觉：")
    bullet(doc, "同一视频同一配置只解析一次（SHA-256 + config_hash）；索引按版本原子发布；重试复用已验证阶段。", bold_prefix="可复现、可缓存：")
    bullet(doc, "单进程 FastAPI + 单 worker；SQLite；默认只监听 127.0.0.1；不登录、不上传视频/音频到云端；只有选做进阶题会把本章知识点文本发给所配置的外接 API。", bold_prefix="单机、核心离线：")
    bullet(doc, "阈值只用 dev 选、test 只用一次；保留全部失败题，不删除分母；报告真实数字与样本量。", bold_prefix="评测诚实：")

    # ---- 3 architecture ----
    h1(doc, "3　系统架构与技术选型")
    h2(doc, "3.1　总体架构")
    figure(doc, FIG / "fig_architecture.png", "图 1　TimeSeek 系统架构：本地单进程、两路证据、共用检索函数、版本化索引与可追溯输出", 16.0)
    para(
        doc,
        "浏览器访问 Vue 3 单页应用（视频库 / 工作台 / 实验页），由 FastAPI 同时托管静态产物与 /api 接口。"
        "上传后的视频按 SHA-256 去重并写入本地 data/；任务经单 worker 队列进入 probe → asr → ocr → index 四个阶段；"
        "每阶段把产物和元数据写入 data/videos/{video_id}/{rev}/，重试时优先复用已完成阶段；"
        "只有 manifest、向量行数与 ID 数校验通过后，才在一个 SQLite 事务里替换版本数据、切换 active_rev、把任务置 ready。"
        "检索由 SearchService 完成：网页接口与离线评测调用同一个函数，避免“评测路径被单独优化”。",
    )
    h2(doc, "3.2　技术栈与模型（实际使用版本）")
    table(
        doc,
        ["模块", "选型与版本", "选择理由"],
        [
            ["语音识别 ASR", "faster-whisper 1.2.1；Systran/faster-whisper-small（修订 536b066…）；CTranslate2 4.9.4；CPU int8；zh；beam=3；VAD；词时间戳", "中文效果与速度平衡；CPU 可离线运行；small 模型约 486MB，本机可接受"],
            ["画面 OCR", "PyAV 19.1.0 解码；OpenCV/PIL 处理；RapidOCR 1.4.4（onnxruntime 1.30，自带 PP-OCR 模型）", "中文印刷体识别好，完全离线；能读标题/要点/公式等画面文字"],
            ["语义向量", "sentence-transformers 2.7.0；BAAI/bge-small-zh-v1.5（修订 7999e1d…）；512 维；CPU；查询加 BGE 检索指令", "中文语义检索强、体量小（约 96MB）；可离线；本机单次编码 30–100ms"],
            ["服务端", "FastAPI 0.168.4、Uvicorn 0.58.0、Starlette、Pydantic 2.13.5、python-multipart 0.0.37", "自带 OpenAPI；流式 Range；异步上传；类型校验"],
            ["存储", "SQLite（WAL）+ 每版本目录（JSONL / NPY / JPEG）+ manifest", "零运维、可移植；数据库与文件都可直接检查；便于断点续跑与复盘"],
        ["前端", "Vue 3.5.48、Vue Router 4.6.5、Vite 7.3.8、TypeScript 5.9.3、原生 CSS", "五页面轻量应用；无重 UI 框架；核心离线自包含；可控样式"],
        ["测试/工程", "pytest 9.2.0、httpx 0.29.0、imageio-ffmpeg 0.8.2、edge-tts 7.4.2（仅样片制作）", "81 项自动化测试；真实 HTTP 验收；样片可重建"],
        ],
        widths=[2.2, 6.8, 6.5], font_size=8.4, first_col_bold=True,
    )
    h2(doc, "3.3　代码结构（本次实际实现）")
    table(
        doc,
        ["位置", "文件 / 行数（约）", "职责"],
        [
            ["app/", "25 个 Python 文件，约 3,970 行", "配置、SQLite、契约模型、API 路由、11 个服务（媒体/ASR/OCR/对齐/文本/向量/排序/检索/管线/队列/上传/模型/评测/报告）"],
            ["scripts/", "7 个脚本，约 1,140 行", "prepare_models、doctor、index_video、evaluate、question_audit、e2e_check"],
            ["tests/", "8 个文件，约 1,510 行", "排序夹具、T01–T06、对齐、媒体 Range、API 契约、任务/上传状态、指标/校准/冻结"],
            ["web/src/", "18 个源文件，约 11,840 行（含样式/类型/组件）", "视频库、工作台（播放器+证据卡+时间轴）、实验页；API 封装与 XHR 上传进度"],
            ["docs/", "评审、设计书、交接参考、图表、构建脚本", "方案评审、原始设计、参考夹具、项目文档与 PPT 生成脚本"],
            ["_work/media/", "build_samples.py（约 850 行）+ scripts.json + 样片", "自制样片、54 题草稿、QA 拼图；可一键重建"],
        ],
        widths=[2.0, 3.6, 9.9], font_size=8.6, first_col_bold=True,
    )

    # ---- 4 key methods ----
    h1(doc, "4　关键技术与实现")
    h2(doc, "4.1　双路证据提取与时间对齐")
    para(
        doc,
        "时间轴以播放器零点为原点、整数毫秒表示、区间左闭右开。语音与画面都必须落到同一个时间原点，才能把“原话”和“那页课件”放进同一个检索窗口。",
    )
    bullet(doc, "PyAV 读出容器/音轨起点，统一减去容器原点；语音时间只补一次音轨偏移；所有时间夹到 [0, D)。句子过短/过长的处理：超过 10 秒的 ASR 语句按模型给出的词时间戳切短，缺词时间则保留原段。demo 90s 得到 5 段语句；主片 757s 得到 203 段单元。", bold_prefix="语音路径：")
    bullet(doc, "从 0 起每 2 秒取“首个达到采样时刻的有效帧”，记录实际 PTS（不用帧号 ÷ 帧率）；缩为 320×180 灰度，与上一保留帧的平均绝对差 ≥0.04 或距上次保留 ≥10 秒则保留（首帧必留）。保留帧按最长边 ≤1600 送 RapidOCR（置信度 ≥0.55），行按行/列排序。", bold_prefix="画面路径：")
    bullet(doc, "连续保留帧的非空规范化文本相同则合并为一页，保留首图并延长显示区间；空页截断旧页。**纯页码行**（如 `1/4`、`第 3 页`）保留在原始 `lines` 记录中，但不进入检索文本与合并键——实测 OCR 会把 `1/4` 识别成 `1/ 4`，若不处理，同一页会被拆成两页（demo 曾因此出现 5 页）。", bold_prefix="合并与页码过滤：")
    bullet(doc, "与上一保留帧几乎完全相同（灰度差 <0.005）的帧不再重复 OCR：重新读同一画面不可能得到新文字，而旧逻辑会在 `force` 时刻重读再合并，结果不变。demo 的 OCR 调用由 10 次降到 4 次；主片 14 页只用 14 次 OCR（57.7 秒）。", bold_prefix="静态帧复用：")
    bullet(doc, "每条 ASR 语句 `aN`、每个非空 OCR 页 `oN`；过长文本按 BGE 分词器 384 token、重叠 32 切块，向量行→单元映射记录在 `row_ids.json`，保证长句也能被检索到。", bold_prefix="证据单元与分块：")
    bullet(doc, "宽 12s、步长 6s，从 0 开始，第一个末端到达 D 的窗口即停止（90s→14 窗，最后 [78000,90000)，对应验收 T01）；ASR 按语句中点入窗，OCR 按显示区间与窗口有正长度交集入窗。", bold_prefix="时间窗：")
    para(
        doc,
        "对齐实测（demo）：真实页区间 0–20/20–45/45–65/65–90s；采样节拍使 OCR 实际观测到新页的 PTS 为 0/20/46/66s，"
        "标注按真实内容时间，OCR 证据锚点取 max(页开始, 窗口开始)，因此“Early Stopping”的 OCR 锚点为 46s、预播点 45s——与设计书样例一致。"
        "主片 14 页 OCR 起始时刻均落在真实页起点后 0.2–1.6s 内。",
    )
    h2(doc, "4.2　四种检索模式与融合")
    table(
        doc,
        ["模式", "每个窗口的分数", "主证据来源", "设计意图"],
        [
            ["keyword", "各单元与查询的字符二元组集合 Jaccard 最大值；单字查询双方按单字；空集取 0；零分不返回", "最佳单元（asr 或 ocr）", "无模型的确定性基线，检验“只按字面匹配”能走多远"],
            ["asr", "窗内 ASR 单元最高 BGE 余弦相似度 A", "对应语句", "只用语音；检验口播信息是否足够"],
            ["ocr", "窗内 OCR 单元最高 BGE 余弦相似度 O", "对应页面", "只用画面；检验课件/板书文字的价值（仅画面词）"],
            ["fusion", "两路都有：0.8×max(A,O)+0.2×min(A,O)；只有一路：取该路原分", "较强通道决定跳转；另一通道只作同窗上下文", "用较强证据定位，同时保留另一路作为上下文与互补"],
        ],
        widths=[1.7, 6.7, 3.4, 4.2], font_size=8.5, first_col_bold=True,
    )
    para(
        doc,
        "排序与去重：候选按最终分降序 → 锚点升序 → 窗口起点升序 → 单元 ID；锚点：ASR 取语句起点，OCR 取 max(画面开始, 窗口开始)；"
        "预播点 `seek_ms = max(0, anchor − 1000)`；已保留相同主单元或锚点相距 <8000ms 的候选跳过；每窗最多返回 top_k（默认 3）。"
        "证据卡同时携带两路文本（另一路作为同窗上下文）与最佳 OCR 关键帧。"
        "阈值状态：无候选 `empty`；未校准或首条最终分 < 阈值 `weak`（只供浏览、提示核对原文）；达到阈值 `ok`。",
    )
    para(
        doc,
        "一致性保证：`app/services/rank.py` 的 `select_hits` 是唯一排序实现；交接包参考脚本 `check_ranking.py --module app.services.rank` 对 10 个确定性夹具 **10/10 通过**；"
        "网页接口与 `scripts/evaluate.py` 共用 `SearchService.search`。",
    )
    h2(doc, "4.3　版本、缓存与恢复")
    bullet(doc, "`config_hash` = 流水线配置（模型修订号、ASR/OCR/向量参数、窗口/去重/预播/融合权重、`pipeline_version`）的 SHA-256 前 16 位；同时作为索引、阈值校准的身份。改模型或参数会使旧校准自动失效（不匹配时检索保持 weak）。", bold_prefix="配置身份：")
    bullet(doc, "上传按 SHA-256 去重：处理中返回原任务；已就绪且配置一致返回 200 `cache_hit=true`；已失败/中断返回失败任务指向重试；配置变化开新 rev 并重跑，旧 rev 在新 rev 发布前仍可读。", bold_prefix="去重与缓存：")
    bullet(doc, "每个 rev 的 asr/ocr 阶段各有 `.meta.json` 记录 config_hash、sha256、耗时、警告；重试/中断恢复复用同 rev 已验证阶段（实测：OCR 阶段被人工中断后重试，7 分钟 ASR 直接复用，只重跑 OCR 与索引）。", bold_prefix="断点续跑：")
    bullet(doc, "全部校验通过后在一个 SQLite 事务里替换 units/frames/windows、切 active_rev 并把 job 置 ready；任务状态 queued / processing / ready / failed / interrupted；失败写 error_code、中文 error_message、warnings 与 traceback 日志。", bold_prefix="原子发布：")
    bullet(doc, "启动时把遗留 processing 标为 interrupted（可重试），queued 重新入队；单 worker 串行消费；后台线程预热 BGE。", bold_prefix="重启恢复：")
    h2(doc, "4.4　前后端与证据联动")
    bullet(doc, "核心三页面：视频库 `/`（拖拽上传、真实进度、1s 轮询阶段与耗时、失败原因、重试、缓存提示）；工作台 `/watch/{id}`（播放器 + 字幕/关键画面页签 + 提问框 + 四模式 + 证据卡）；实验页 `/experiments`（阈值、四模式主表、分题型矩阵、逐题明细、失败标记）；另提供配套讲义 `/handout/:id` 与 AI 助教 `/assistant` 两页（见 §7.1）。2026-12-27 前端完成视觉升级（暖纸编辑风；标题用思源宋体；实验表改为编辑式排版；配置/校准折叠），并精简了界面小字。", bold_prefix="页面：")
    bullet(doc, "点击证据卡才设置 `currentTime = seek_ms/1000`，`seeked` 后校验位置（误差 ≤1s）再尝试播放；不在 `timeupdate` 中反复 seek。用 AbortController + 请求序号丢弃过期响应；切换视频清空旧选中；输入法 composing 时不误触发 Enter。", bold_prefix="播放器：")
    bullet(doc, "宽屏约 64%/36% 两列（实测 64.0/36.0），<960px 纵排；1366×768 首屏同时可见播放器、输入框与首条证据；标签不只靠颜色（语音/画面/弱证据均有文字）；离线自包含，无外部字体/图标。", bold_prefix="布局：")
    bullet(doc, "11 个接口与交接 `contract.json` 对齐；统一错误体 `{code,message,retryable}`；404/409/413/415/422/503 状态语义；`error_message`、`thresholds`、`hits` 等为向后兼容的兼容字段。", bold_prefix="接口：")
    h2(doc, "4.5　相对设计书的差异与增强（如实列出）")
    table(
        doc,
        ["设计书原定", "本次实际", "原因 / 影响"],
        [
            ["dev 8 题（demo）+ test 24+6", "dev 24 题（demo 8 + lecture_main 16）+ test 30 题（blind_test）", "8 题（正例仅 6）选阈值过不稳；把只用于开发的 lecture_main 纳入 dev；盲测视频仍完全隔离，测试题在冻结前未参与任何调参"],
            ["保留所有失败样例，不按测试集调参", "完全遵守；test 只跑一次（run_id=test_frozen_v1）后才查看结果", "报告保留全部失败题与“ok 但错误”的样例"],
            ["每页 OCR 文本参与检索", "过滤纯页码行（原始行仍保存在 lines_doc.lines）；并跳过几乎相同的重复帧 OCR", "页码识别抖动会把同页拆成两页（实测）；属于等价/更稳的工程增强，pipeline_version=1.1；不改变模型/参数语义"],
            ["帧采样 2s、判页 0.04、强制 10s 等为初始值", "全部保持 config.json 初值；未针对 test 调参", "只在 dev 上校准阈值；敏感性与边界在报告中讨论"],
            ["生成式问答 P1", "未实现（ENABLE_QA=false；界面无空按钮）", "优先保 P0 闭环与真实评测"],
            ["4 人 × 10 天排期", "实际开发约 1 天（AI 辅助 + 用户授权）", "样片自制+合成语音；真实课堂/多人分工未验证；组号与成员待用户补"],
        ],
        widths=[4.2, 5.3, 6.5], font_size=8.4, first_col_bold=False,
    )

    # ---- 5 experiment design ----
    h1(doc, "5　实验设计")
    h2(doc, "5.1　样片与题目")
    table(
        doc,
        ["视频（别名）", "时长 / 页数", "语音", "用途", "是否参与调参"],
        [
            ["demo", "90.00s / 4 页", "zh-CN-XiaoxiaoNeural（女）", "开发集 8 题；现场教学样例、首版验收", "dev（是）"],
            ["lecture_main", "757.00s（12:37）/ 14 页", "zh-CN-YunxiNeural（男）", "开发集 16 题；现场主片（长视频）", "dev（是）"],
            ["blind_test", "536.32s（8:56）/ 14 页", "zh-CN-YunyangNeural（男）", "冻结测试 30 题（不同主题：NLP 文本表示与注意力）", "test（否）"],
            ["new_demo", "39.96s / 3 页", "zh-CN-XiaoyiNeural（女）", "端到端上传验收：知识蒸馏/剪枝/量化", "不参与评测"],
        ],
        widths=[2.0, 3.3, 3.6, 4.3, 2.5], font_size=8.3, first_col_bold=True,
        note="全部为自制课件（PIL 绘制 1280×720 幻灯片）+ edge-tts 合成语音，H.264 yuv420p + AAC、faststart；非真实课堂录像。合成声明只在每页第 1 页出现一次，每页仅有小页码；样片脚本、讲稿与音频缓存可重建（_work/media/）。",
    )
    para(
        doc,
        "题目构造与标注：使用样片生成时的讲稿/幻灯片时间轴得到真实页区间；每道正例题先确定唯一目标页，再由样片脚本、正式索引的 ASR 文本与 OCR 文本逐题核对："
        "exact 为题面口播原句片段；paraphrase 用不同措辞；screen 的关键词/答案只写在幻灯片、口播不读出（11 道 screen 题逐词核对：均不在 ASR 转写中、均在目标页 OCR 文本中）；"
        "mixed 需要口播定位 + 画面读数/术语；absent 为片中完全无关的问题。全过程由脚本 + 双人（样片负责 agent 与集成 agent）审核，**未由第二位同学独立盲标**——这是标注局限。",
    )
    table(
        doc,
        ["split", "视频", "exact", "paraphrase", "screen", "mixed", "absent", "合计"],
        [
            ["dev", "demo + lecture_main", 4, 5, 5, 4, 6, 24],
            ["test", "blind_test", 6, 6, 6, 6, 6, 30],
            ["合计", "—", 10, 11, 11, 10, 12, 54],
        ],
        widths=[1.4, 4.0, 1.6, 2.0, 1.6, 1.6, 1.6, 1.5], font_size=9,
    )
    h2(doc, "5.2　指标与口径")
    table(
        doc,
        ["指标", "定义 / 计算方式"],
        [
            ["Hit@1 / Hit@3", "正例首条锚点落入任一标注区间 [a,b) 即命中（Hit@1）；top-3 任一命中即 Hit@3。空结果计未命中；基于未拒答的原始排序，包含 weak 候选"],
            ["无答案误报率（false_accept）", "absent 题中 status=ok 的比例；weak 与 empty 均不计为误报"],
            ["正例拒答率（positive_reject）", "正例中 status ∈ {weak, empty} 的比例"],
            ["首条定位误差（median_error_ms）", "首条锚点到最近标注区间的距离（区间内记 0；右边界不算区间内）；只在有返回的正例上取中位数；missing = 正例空结果数"],
            ["延迟（median_ms / p95_ms）", "每模式先热身一遍（不计时），再逐题重复 3 次取中位延迟；聚合该组全部题目的 trial 延迟中位数与 P95；P95 用线性插值"],
            ["样本量 / 置信区间", "test 正例 24、无答案 6；每题型 6 题（1 题≈4.2 个百分点）。Hit@1 的 Wilson 95% CI：fusion 64.1–93.3%，ocr 59.5–90.8%，keyword 55.1–88.0%，asr 50.8–85.1%；差异不显著，仅作趋势参考"],
        ],
        widths=[3.6, 12.2], font_size=8.5, first_col_bold=True,
    )
    h2(doc, "5.3　阈值校准与冻结协议")
    para(
        doc,
        "对每个模式分别校准：候选阈值 = 各开发题首条最终分的不同取值 + 比最大值高 0.001 的一档；目标函数 = [正例(首条命中且 top1≥阈值) 比例] 与 [无答案(top1<阈值 或 空) 比例] 的算术平均；"
        "同分取较高阈值；缺正例或无答案开发样本时阈值置 null（未校准）。阈值与 `config_hash` 一起写入 `reports/calibration.json`。"
        "冻结测试前检查校准存在且 `config_hash` 与当前索引一致，否则报错拒绝运行；测试运行结束才查看结果，未据此回头调参。"
        "阈值作用于在线 `SearchService`（与网页同一路径）；开发集自身仅做无阈值排序诊断与选阈值，不报告“调参后的 dev 成绩”。",
    )

    # ---- 6 results ----
    h1(doc, "6　实验结果与分析")
    h2(doc, "6.1　开发集阈值校准")
    cal_rows = []
    for m in MODES:
        info = cal["modes"][m]
        cal_rows.append([MODE_CN[m], f"{info['threshold']:.6f}" if info["threshold"] is not None else "—", pct(info["objective"], 1), f"{info['positive_ok']*18:.0f}/18", f"{info['negative_ok']*6:.0f}/6"])
    table(doc, ["模式", "选定阈值", "目标值", "正例通过（hit1 且过阈）", "无答案拦截"], cal_rows, widths=[3.8, 2.8, 2.4, 3.6, 3.2], font_size=9)
    para(
        doc,
        "开发集原始排序表现（阈值未应用，仅用于诊断与选阈值）：Hit@1 / Hit@3 = keyword 83.3% / 100%，fusion 83.3% / 88.9%，ocr 61.1% / 88.9%，asr 61.1% / 77.8%；"
        "开发集 fusion 未命中的 3 道正例为 q06（demo 改述）、lm04（主片改述）、lm05（主片改述），均为改述困难样本，保留未改。"
        "融合阈值 0.483、OCR 0.460、ASR 0.626、keyword 0.091；四个模式无答案拦截均为 6/6。",
    )
    figure(doc, FIG / "fig_calibration.png", "图 2　fusion 与 ocr 的开发集阈值校准曲线（dev 24 题；正例通过率、无答案拦截率与目标值）", 15.6)
    h2(doc, "6.2　冻结测试主结果（n=24 正例 + 6 无答案，blind_test，run_id=test_frozen_v1）")
    main_rows = []
    for m in MODES:
        r = M(m, "all")
        main_rows.append([MODE_CN[m], pct(r["hit_at_1"]), pct(r["hit_at_3"]), pct(r["false_accept"]), pct(r["positive_reject"]), ms(r["median_error_ms"]), f"{r['median_ms']:.1f} / {r['p95_ms']:.1f}", f"{r['n_positive']}+ / {r['n_absent']}−"])
    table(doc, ["模式", "Hit@1", "Hit@3", "无答案误报率", "正例拒答率", "首条误差中位数", "延迟中位/P95 (ms)", "样本"], main_rows,
          widths=[3.3, 1.7, 1.7, 2.1, 2.1, 2.1, 2.7, 1.8], font_size=8.6)
    figure(doc, FIG / "fig_hit_bars.png", "图 3　冻结测试四种模式 Hit@1 / Hit@3（真实运行结果，n=24）", 14.6)
    para(
        doc,
        "读法：① 按 Hit@1，fusion 83.3% 最高，ocr 79.2%、keyword 75.0%、asr 70.8%；按 Hit@3，fusion 24/24=100% 最高，ocr/keyword 95.8%，asr 87.5%。"
        "② 四模式无答案误报率都是 0/6；阈值下 fusion 只把 1 道正例判为 weak（bt13），key word 4 道、ocr 2 道、asr 10 道。"
        "③ 25 道高置信输出中 fusion 有 3 道“ok 但首条定位错误”（bt06、bt09、bt10），说明阈值只能提示“证据是否强”，不能代替人工核对；界面用“相似度/证据充分”而非“正确概率”表述。"
        "④ 首条误差中位数为 0ms（所有有返回的正例首条均落在正确页；只有未命中题的 top1 在区间外）；missing 全为 0。",
    )
    h2(doc, "6.3　分题型分析：画面信息有没有用？")
    hrow = []
    for m in MODES:
        hrow.append([MODE_CN[m]] + [pct(M(m, t)["hit_at_1"]) for t in ("exact", "paraphrase", "screen", "mixed")])
    table(doc, ["模式", "原词 exact", "改述 paraphrase", "仅画面 screen", "两路上下文 mixed"], hrow, widths=[3.7, 2.9, 3.0, 2.9, 3.0], font_size=9)
    figure(doc, FIG / "fig_type_heatmap.png", "图 4　冻结测试各题型 Hit@1 热力图（每题型 6 题）", 13.8)
    para(doc, "几个直接结论：")
    bullet(doc, "仅画面题上，asr Hit@1 仅 16.7%（1/6），ocr 100%（6/6），fusion 83.3%（5/6）；关键词 66.7%。——**画面 OCR 通道对“老师没念、课件上写”的术语是决定性的**。", bold_prefix="① 画面信息有用：")
    bullet(doc, "原词题上 keyword 与 asr 均 100%，fusion 83.3%，ocr 仅 50%——纯画面缺少口播里的连接词与原句细节；字面匹配对“原词”非常强。", bold_prefix="② 原词并非融合最好：")
    bullet(doc, "改述题上 ocr 83.3% 最高，fusion/keyword/asr 均 66.7%——本数据上融合没有超过纯 OCR。原因见 6.5：融合的 0.8 权重让 ASR 的弱证据/同义词误匹配压过 OCR 的正确页（bt09、bt10）。", bold_prefix="③ 融合不是万能：")
    bullet(doc, "两路上下文题 fusion 100%（6/6）——当问题同时需要“老师说的那一项 + 屏幕上的术语/数字”时，融合最稳。", bold_prefix="④ 两路上下文融合最好：")
    bullet(doc, "盲测无答案题 6 题四模式全部未达到阈值（最高分 0.353–0.483 < 各模式阈值；fusion 最高 0.423 < 0.4828）；但只有 6 题，不能推断真实误报率。", bold_prefix="⑤ 无答案：")
    h2(doc, "6.4　状态、阈值与敏感性")
    status_rows = []
    from collections import Counter
    for m in MODES:
        rows = [p for p in preds if p["mode"] == m]
        pos = [p for p in rows if p["type"] != "absent"]
        neg = [p for p in rows if p["type"] == "absent"]
        ok = sum(1 for p in pos if p["status"] == "ok")
        ok_wrong = [p["question_id"] for p in pos if p["status"] == "ok" and not p["hit1"]]
        status_rows.append([MODE_CN[m], f"{ok} ok / {24-ok} weak", f"{len(ok_wrong)}（{'、'.join(ok_wrong) or '—'}）", f"{sum(1 for p in neg if p['status']=='ok')}/6", f"{sum(1 for p in neg if p['status']=='weak')}/6"])
    table(doc, ["模式", "正例状态（n=24）", "ok 但首条错", "无答案 ok", "无答案 weak"], status_rows, widths=[3.6, 3.2, 4.8, 1.9, 1.9], font_size=8.8)
    para(
        doc,
        "阈值敏感性（用保存的 test 预测离线重算，仅改阈值；不是重新检索）：",
    )
    sens_rows = []
    for m, offs in (("fusion", (-0.05, -0.02, 0.0, 0.05)), ("ocr", (-0.05, 0.0, 0.05)), ("asr", (-0.05, 0.0, 0.05)), ("keyword", (-0.05, 0.0, 0.05))):
        t0 = cal["thresholds"][m]
        for off in offs:
            t = t0 + off
            pos = [p for p in preds if p["mode"] == m and p["type"] != "absent"]
            neg = [p for p in preds if p["mode"] == m and p["type"] == "absent"]
            reject = sum(1 for p in pos if p["top_score"] is None or p["top_score"] < t)
            correct = sum(1 for p in pos if p["hit1"] is True and p["top_score"] is not None and p["top_score"] >= t)
            fa = sum(1 for p in neg if p["top_score"] is not None and p["top_score"] >= t)
            sens_rows.append([MODE_CN[m], f"{t:.3f}" + ("（选定）" if abs(off) < 1e-9 else f"（{off:+.2f}）"), f"{correct}/24", f"{reject}/24", f"{fa}/6"])
    table(doc, ["模式", "阈值", "正确接受（hit1 且 ok）", "正例拒答", "无答案误报"], sens_rows, widths=[3.5, 3.3, 3.8, 2.6, 2.6], font_size=8.6)
    para(
        doc,
        "观察：fusion 在 0.433–0.533 区间结果稳定（正确接受 20/24、拒答 1/24、误报 0/6），阈值再降到 0.383 才出现 3/6 误报；ocr/asr 对阈值更敏感（asr 降 0.05 可把正确接受从 13 提到 16、拒答 10→6 而仍无 test 误报——说明 dev 选的 asr 阈值对 test 偏保守，校准迁移性有限）。"
        "上传样例也出现阈值迁移问题：new_demo 上“知识蒸馏”的首条本就在正确页（12.0s，OCR，0.469），但 fusion 阈值 0.483 使其显示 weak（首条仍可浏览）；“剪枝与量化”0.598 为 ok。说明统一阈值有“宁可让用户核对”的保守倾向，不代表内容错误。",
    )
    h2(doc, "6.5　失败样例分析（全部保留，不删题）")
    fail_rows = []
    for qid in ("bt06", "bt09", "bt10", "bt13"):
        p = next(x for x in preds if x["mode"] == "fusion" and x["question_id"] == qid)
        top = p["hits"][0] if p["hits"] else None
        fail_rows.append([
            qid, TYPE_SHORT[p["type"]], p["query"][:26] + ("…" if len(p["query"]) > 26 else ""),
            f"{p['top_anchor_ms']/1000:.1f}s", f"{p['error_ms']/1000:.1f}s" if p["error_ms"] is not None else "—",
            p["status"], f"{top['score']:.3f} / {(top['asr_text'] or top['ocr_text'] or '')[:20]}" if top else "—",
            (p["hits"][1]["anchor_ms"] / 1000 if len(p["hits"]) > 1 else None),
        ])
    table(doc, ["题号", "题型", "查询", "首条锚点", "误差", "状态", "首条分 / 证据", "正确页次条锚点"], fail_rows,
          widths=[1.1, 1.7, 4.1, 1.3, 1.2, 1.0, 3.6, 2.2], font_size=8.2)
    bullet(doc, "目标页为第 14 页总结 [489.72,536.32]，ASR 模式首条正确（530.3s，0.715）；fusion 首条却落在第 13 页“预训练与微调：BERT”（447.8s，0.673）——第 13 页开头也有“预训练加微调的范式”，语义高度相近；融合窗口里 OCR 分数拖低了正确窗口，使错误页胜出。属于“近义重复内容”的真实难题。", bold_prefix="bt06（exact，首条错但 top3 正确）：")
    bullet(doc, "目标页第 6 页 [181.2,224.32]；ocr 模式首条正确（186.0s，0.586），fusion 却把第 14 页“再后来是循环网络”（504.8s，0.628）排到第一——总结页的概括性表述与查询语义更接近，且 ASR 占 0.8 权重。", bold_prefix="bt09（paraphrase）：")
    bullet(doc, "目标页第 9 页 [303.96,343.48]；ocr 首条正确（304.0s，0.500），fusion 首条是第 12 页“Transformer 在每个模块外面…”（414.6s，0.579），该句含“Transformer”且口播较长；融合被 ASR 带偏。", bold_prefix="bt10（paraphrase）：")
    bullet(doc, "目标页第 2 页 [31.6,67.4]；ocr 首条正确（32.0s，0.405），但 ASR 把无关页（“为了在解码时能回看输入的各个位置”）打成 0.426，融合后排第一；阈值 0.483 又把这条错误结果判为 weak。这是唯一被 fusion 拒答的正例，也暴露了仅画面题在 OCR 分数不高时会被 ASR 噪声压过。", bold_prefix="bt13（screen，唯一 fusion weak）：")
    bullet(doc, "demo 的 Early Stopping：ocr 首条锚点 46.0s（0.521）；fusion 首条为 w09 锚点 48.0s（同为 o3，0.521）。因 w09 只有 OCR（原分 0.521），而 w07 含 ASR 但 ASR 较弱（0.8×0.521+0.2×0.323=0.480），单通道窗口胜出；命中区间不变（45–65s），但预播点从 45s 变为 47s。", bold_prefix="fusion 窗口效应（真实观察）：")
    bullet(doc, "主片男声（Yunxi）转写错字明显：“过拟合”写成“过你何/过你合”，“训练集”写成“训练极”，“正则化”写成“政策化/政则化”，“梯度”写成“T度”，“稀疏”写成“西书”，部分盲测片片段还混入繁体；“换一批样本”在 demo 写成“可怀一批样本”。5 道 exact 题因此未在 ASR 中逐字出现（二元组覆盖率 0.67–0.93），其中 4 道仍语义命中；bt06 首条错。我们尝试了初始提示（含领域词 + 简体中文提示）在 3 段 50 秒片段上对比（见 `_analysis/asr_prompt_test.txt`）：能修正“训练集/验证集/测试集”等部分词，但仍有“过你合/政策化/T度”等错字，提升有限；为保持已冻结索引一致，本次未采纳，列为改进项。", bold_prefix="ASR 误差：")
    bullet(doc, "主片 λ 被 OCR 读成“入”（如“入=0.01”）；L1 公式 `|w|` 读成 `|wl`；盲测片 `√d_k` 读成 `√d k`。这些仍能靠其它词命中（lm10 的“λ 是多少” hit1 正确、bt14 命中）；说明 OCR 对公式/希腊字母仍需人工核对。", bold_prefix="OCR 误差：")
    h2(doc, "6.6　延迟与解析耗时")
    figure(doc, FIG / "fig_latency.png", "图 5　冻结测试检索延迟（预热后、每题 3 次中位）", 13.6)
    table(
        doc,
        ["视频", "时长", "ASR（CPU int8）", "OCR", "索引/向量", "总解析（实测）", "备注"],
        [
            ["new_demo（e2e 上传验收）", "39.96s / 3 页", "约 29s", "约 41s", "约 0.9s", "73.3s", "无并行负载；含 3 页 OCR（含首次加载）"],
            ["lecture_main", "757.00s / 14 页", "360.5s", "57.7s（14 次 OCR）", "0.7s", "约 7.0 min", "ASR 期间本机有其它重负载；静态帧复用后 OCR 仅 14 次"],
            ["blind_test", "536.32s / 14 页", "154.8s", "197.2s（受并行负载影响）", "1.8s", "约 5.9 min", "OCR 跑在领域提示对比实验并行时，数值偏高；单独 OCR 估计约 1 min"],
            ["demo", "90.00s / 4 页", "5–35s（视负载）", "4 页；复用后 4 次调用", "0.4s", "首次约 88s（旧逻辑 10 次 OCR，并行负载）", "同一视频不同负载耗时差异大，列为量级参考"],
        ],
        widths=[2.6, 2.2, 2.0, 2.8, 1.5, 2.1, 3.4], font_size=8.1, first_col_bold=True,
        note="所有数值为本机 Windows 11 / i7-14650HX / RTX 4060 Laptop 8GB（未用 GPU）/ 16GB 的实测；CPU 上 Whisper-small 对长音频较慢（约 2–8× 实时，受负载影响很大）。检索延迟为服务端 elapsed_ms：预热后 keyword 中位 6ms、语义三模式 36–37ms、P95 39–41ms；服务重启后首次检索含 BGE 冷加载约 5–13s（实测 e2e 12.45s），随后恢复毫秒级。未实现 GPU 推理；60 分钟上限视频未实测。",
    )

    # ---- 7 testing ----
    h1(doc, "7　软件测试与验收")
    h2(doc, "7.1　自动化测试（pytest 81 项全部通过）")
    table(
        doc,
        ["测试文件", "数量", "覆盖重点"],
        [
            ["tests/test_alignment.py", "10", "T01 窗口（90000→14 窗、最后 [78000,90000)）；长句按词切分；单元构造；中点/正长度相交入窗；文本规范化与 Jaccard（单字/二元组）"],
            ["tests/test_ranking.py", "20", "参考夹具 10 例（并实际运行交接脚本）；T02 同页去重；T03 融合 0.42/0.92→0.82；T04 7999/8000ms 边界；T05 单通道/空/未校准；T06 预播下限；锚点边界；平局规则；top_k"],
            ["tests/test_media.py", "5", "真实 H.264/AAC 小视频探测、无音轨、音频解码；坏文件 415；Range 解析 15 种边界"],
            ["tests/test_jobs.py", "5", "队列 FIFO；恢复（processing→interrupted、queued 重入队）；上传去重/缓存/重试/配置变更新 rev；拒收与静音视频；未知视频 404"],
            ["tests/test_api.py", "12", "health/视频库/任务/时间轴/关键帧/媒体 200·206·416/校验 422/四模式检索与融合分数/单通道 409/未就绪/重试/上传流程/413/实验页/SPA 与 OpenAPI 11 操作"],
            ["tests/test_evaluation.py", "6", "百分位与边界；指标计算；校准选阈与平分；端到端 dev 校准→冻结测试→latest 报告；未校准/版本不匹配守卫；最新完整报告选择"],
            ["tests/test_handout_assistant.py", "7", "讲义三格式与五角色答疑/同学回答评议/拒答；学习计划覆盖/复盘日；自测按标注页归章、按最忙一天判预算、复盘时长计入总时长"],
            ["tests/test_extra_stats.py", "4", "补充统计沿用左闭右开区间：MRR@3 右端点不计命中、保留原 rank；多区间取最近距离；边界错例补回"],
            ["tests/test_practice_extension.py", "11", "外接 API：默认配置与 .env、外部调用与缓存、OpenAI 兼容请求与 401、缺 Key 不联网、选项/依据校验、返回模型元数据、多轮计算题拒绝、非文本选项（不访问真实网络）"],
            ["tests/test_check_new_features.py", "1", "HTTP-only 冒烟报告只把 pytest、浏览器检查标为 not_run，不把旧结果算作本次运行"],
        ],
        widths=[3.6, 1.2, 11.0], font_size=8.3, first_col_bold=True,
        note="另：docs/handoff/check_ranking.py --module app.services.rank → 10/10 passed；scripts.doctor --offline → 8/8 checks passed（依赖、目录、模型文件与修订号、BGE 512 维单位范数、RapidOCR 读字、Whisper 本地加载、PyAV 探测）。",
    )
    h2(doc, "7.2　真实 HTTP 端到端验收（scripts/e2e_check.py，26/26 通过）")
    er = e2e["checks"]
    erows = []
    for c in er:
        if c["name"] in ("服务启动 /api/health", "前端首页由 FastAPI 托管", "history 路由 /watch/abc 回退 index.html", "history 路由 /experiments 回退 index.html", "OpenAPI 可读且包含 10 条路径",
                         "上传新视频（multipart）", "新视频真实解析完成（ASR→OCR→index）", "视频详情：active_rev/channels", "时间轴含字幕与关键帧", "关键帧图片可回看",
                         "媒体 Range 206", "非法 Range 返回 416", "新视频语义检索：知识蒸馏", "新视频语义检索：剪枝与量化", "四模式均可调用", "重复上传命中缓存（cache_hit=true）",
                         "服务重启后健康检查", "重启后已建库视频仍可读且就绪", "重启后检索复用旧索引", "重启后时间轴可读"):
            erows.append([c["name"], "通过" if c["ok"] else "失败", c["detail"][:110] + ("…" if len(c["detail"]) > 110 else "")])
    table(doc, ["验收项", "结果", "实测输出（截断）"], erows, widths=[4.4, 1.2, 10.2], font_size=7.8)
    para(
        doc,
        "真实流程：e2e 在 8010 端口自行启动/停止 Uvicorn 两次；上传 39.96s 新片 new_demo.mp4 → 轮询到 queued/probe → processing/asr（29.3s）→ ocr（41.1s）→ index → ready（总计 73.3s）；"
        "随后验证时间轴（7 段 ASR、3 页 OCR、关键帧 JPEG 200）、媒体完整读取与 Range 206/416、两条语义查询、四模式调用、重复上传 cache_hit=true；"
        "停服重启后健康检查通过、该视频仍 ready、时间轴与检索复用旧索引。首次重启后检索 12.45s（BGE 冷加载），其余检索 66–97ms。"
        "验收报告：reports/e2e/e2e_20261222_235223.json；服务日志同目录。",
    )
    h2(doc, "7.3　标注核查与可复现证据")
    para(
        doc,
        "`scripts/question_audit.py` 对 54 题逐题检查：区间是否越界、目标区间内实际 ASR/OCR 证据、screen 题关键词是否漏进 ASR、mixed 是否两路都有证据、四模式未加阈值诊断；输出 reports/question_audit.md。"
        "结果：54 题区间全部有效；11 道 screen 题的英文/数字/中文关键词均**未出现在 ASR 全片转写**且均出现在目标页 OCR 文本；"
        "仅 5 道 exact 题因 ASR 同音错字未逐字出现（二元组覆盖率 0.67–0.93，属于 ASR 误差而非标注错误；题面仍按讲稿原句保留，未按 ASR 反向改写）。"
        "所有报告文件与索引产物（manifest、asr/ocr.jsonl、vectors.npy、row_ids.json）均可直接检查复算。",
    )

    # ---- 8 conclusion ----
    h1(doc, "8　总结、不足与改进方向")
    h2(doc, "8.1　完成情况")
    para(
        doc,
        "完成了从本地视频上传/解析、两路证据提取与时间对齐、四模式语义检索、证据工作台、离线实验页到真实端到端验收与文档材料的完整闭环；"
        "所有功能均有实际运行证据，所有实验数字来自真实模型与真实索引（并非手算样例），失败样例完整保留并逐题分析。"
        "项目实现了“不生成、只定位、可回看”的克制路线：每个回答都是带时间、原话、画面与关键帧的证据卡。",
    )
    h2(doc, "8.2　特色与亮点")
    bullet(doc, "同一时间轴上的语音/画面双证据 + 可核对关键帧；锚点与预播点分离，按 seek_ms 回到原片。", bold_prefix="证据可追溯：")
    bullet(doc, "四模式共用同一检索函数与同一批视频/窗口/去重/阈值；dev 校准→冻结 test；指标含分题型、拒答、误报、延迟与逐题证据。", bold_prefix="对照实验：")
    bullet(doc, "config_hash 版本化、断点续跑、原子发布、SHA-256 缓存、重启恢复、核心单进程离线；只有选做进阶题按需调用外接 API。", bold_prefix="工程可复现：")
    bullet(doc, "如实报告：fusion 不是每题最好；仅画面题 ASR 弱而 OCR 强；ASR 错字、阈值迁移、窗口效应与“ok 但错误”均有量化与样例。", bold_prefix="诚实报告：")
    h2(doc, "8.3　不足（请答辩时主动说明）")
    numbered(doc, "样片为自制白底课件 + 合成语音，并非真实课堂：真实录像的口音、噪声、拍摄角度、动画、小字/公式 OCR 均未验证；本实验 OCR 偏高、ASR 难度偏低。", bold_prefix="素材真实性：")
    numbered(doc, "样本量小：dev 24、test 30；1 题≈4.2pp；Wilson 95% CI 很宽（fusion Hit@1 64.1–93.3%），模式间差异不显著；未做显著性检验；无答案仅 6 题，误报率 0% 不能外推。", bold_prefix="统计力度：")
    numbered(doc, "标注由脚本与 AI 双人核对，未由第二位同学独立盲标；exact 题以讲稿为准，ASR 错字导致 5 题未逐字匹配（已在报告中说明）。", bold_prefix="标注独立复核：")
    numbered(doc, "ASR 对男声 TTS 错字多（过拟合→过你何、正则化→政策化等）；未采用领域 initial_prompt（片段试验提升有限，且会改变已冻结索引）；未用更大模型/GPU。", bold_prefix="语音质量：")
    numbered(doc, "fusion 固定 0.8/0.2 且单通道取原分，存在窗口效应与 ASR 权重偏大；本数据上改述题甚至不如纯 OCR。可学习权重/按分数标准化/门控融合未做。", bold_prefix="融合策略：")
    numbered(doc, "OCR 把 λ 读成“入”、公式/上下标/希腊字母不可靠；OCR 文本含整页标题/页脚残片；仅支持 H.264 MP4 + AAC；数字/否定词保留但公式检索不可靠。", bold_prefix="OCR 边界：")
    numbered(doc, "CPU 解析慢（长片约 5–7 分钟；60 分钟上限未实测）；首次检索/重启后冷启动 5–13s；e2e 首条“知识蒸馏”因全局阈值偏保守被 weak。", bold_prefix="性能与阈值迁移：")
    numbered(doc, "未实现 P1 生成式问答/章节/笔记；组号、成员、真实分工与个人贡献须由用户补充；未在他人电脑上完整复建（本机之外的安装未验证）。", bold_prefix="范围与交付：")
    h2(doc, "8.4　下一步")
    bullet(doc, "用真实课堂录像/小组自录讲解做外部验证；扩大题量与多人独立标注；报告置信区间与显著性检验。", bold_prefix="数据：")
    bullet(doc, "ASR 加领域 initial_prompt + 简体约束、尝试 small/medium 或 GPU；保留词时间戳；OCR 加公式/希腊字母专用后处理与人工核对入口。", bold_prefix="模型：")
    bullet(doc, "在 dev 上学习融合权重（网格/logistic 或按通道分数标准化），或按问题类型自适应路由（仅画面词→OCR 优先）；做消融。", bold_prefix="融合：")
    bullet(doc, "阈值按任务/视频分布校准或给出置信度区间；对跨视频迁移做温度缩放；增加 GPU 路径与批量编码；长视频分段并行 ASR。", bold_prefix="阈值与性能：")

    # ---- 9 roles ----
    h1(doc, "9　小组分工与个人贡献（待核实填写）")
    para(
        doc,
        "说明：本次开发由用户授权、AI 编程助手完成大部分实现与文档初稿；样片与前端由两个协作 agent 分别完成，集成与实验由主 agent 完成。"
        "**以下角色仅作工作包参考，真实成员、任务归属与工作量必须由用户据实填写；不得照抄。**",
    )
    table(
        doc,
        ["角色（建议）", "实际工作包", "对应产物 / 证据", "需用户填写"],
        [
            ["A 语音与视频 / 数据", "上传校验、任务状态机、PyAV 探测、ASR 转写与时间偏移、样例生成与题目草稿", "app/services/{media,asr,uploads,pipeline,queue}.py；_work/media/；_work/media/question_drafts.jsonl", "成员姓名、实际负责比例"],
            ["B 画面识别", "抽帧/判页/RapidOCR/同页合并/页码过滤/静态帧复用、关键帧查看", "app/services/ocr.py；frames/*.jpg；tests；reports/question_audit.md", "成员姓名、实际负责比例"],
            ["C 检索与实验", "BGE 向量、四模式、融合/去重、阈值校准、冻结测试、指标与逐题明细", "app/services/{embed,rank,search,evaluation}.py；reports/calibration.json；reports/test_frozen_v1/", "成员姓名、实际负责比例"],
            ["D 应用集成 / 文档", "FastAPI 契约与 SPA 托管、Vue 页面与播放器联动、e2e、图表/PPT/文档/打包", "app/{main,api/routes}.py；web/；scripts/e2e_check.py；docs/；交付材料/", "成员姓名、实际负责比例"],
        ],
        widths=[2.8, 5.2, 5.0, 3.0], font_size=8.3, first_col_bold=True,
    )
    para(
        doc,
        "个人贡献说明请按考核说明逐人填写“本人负责的任务、具体完成工作、对应代码/功能/文档位置、测试调试记录、问题与解决、成果截图”；模板见 交付材料 中 `个人贡献说明_模板.docx`。如实际只有一位成员完成全部工作，请如实填写；不要写“参与开发/协助组长”等无法核验的表述。",
        size=9.6,
    )

    # ---- appendix ----
    h1(doc, "附录 A　复现命令")
    code_lines = [
        "Set-Location <工程目录>      # 例：D:\\深度学习实践期末\\TimeSeek",
        "$vpy = \"D:\\TimeSeek_venv\\Scripts\\python.exe\"",
        "& $vpy -m scripts.doctor --offline",
        "& $vpy -m scripts.prepare_models --root models --endpoint https://hf-mirror.com   # 首次联网",
        "& $vpy -m scripts.index_video --file samples/local/demo.mp4 --alias demo",
        "& $vpy -m scripts.index_video --file samples/local/lecture_main.mp4 --alias lecture_main",
        "& $vpy -m scripts.index_video --file samples/local/blind_test.mp4 --alias blind_test",
        "& $vpy -m scripts.question_audit",
        "& $vpy -m scripts.evaluate --split dev --calibrate",
        "& $vpy -m scripts.evaluate --split test --frozen --run-id test_frozen_v1",
        "& $vpy -m scripts.e2e_check --port 8010",
        "& $vpy -m pytest -q",
        "& $vpy docs/handoff/check_ranking.py --module app.services.rank",
        "& $vpy -m uvicorn app.main:app --host 127.0.0.1 --port 8000",
    ]
    for line in code_lines:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.left_indent = Cm(0.5)
        r = p.add_run(line)
        set_font(r, name="Consolas", size=8.8, color=RGBColor(0x0F, 0x17, 0x2A))
    h1(doc, "附录 B　证据文件索引")
    table(
        doc,
        ["路径", "内容"],
        [
            ["reports/calibration.json", "dev 阈值校准：每模式阈值、目标值、正/负通过率、全部候选阈值"],
            ["reports/dev_predictions.jsonl", "开发集 4 模式 × 24 题原始明细（含 top_score、锚点、延迟）"],
            ["reports/test_frozen_v1/summary.json", "冻结测试 24 条指标 + 阈值 + 校准摘要 + 说明"],
            ["reports/test_frozen_v1/predictions.jsonl", "120 条逐题明细（4 模式 × 30 题）：锚点、证据、分数、延迟、错误、状态"],
            ["reports/test_frozen_v1/config.json", "运行配置快照（模型修订、参数、阈值、题集 SHA-256）"],
            ["reports/e2e/e2e_20261222_235223.json", "真实 HTTP 端到端验收 26 项 + 状态 + 服务日志路径"],
            ["reports/question_audit.md", "54 题标注核查与四模式未加阈值诊断"],
            ["data/videos.json", "视频别名 → video_id / rev / sha256"],
            ["data/videos/{id}/{rev}/manifest.json", "索引版本、计数、耗时、config_hash、模型修订号"],
            ["web/screenshots/real-*.png", "真实后端截图（视频库、证据工作台、实验页）"],
            ["PROGRESS.md", "每个阶段的真实命令、结果、失败与修复记录"],
        ],
        widths=[6.0, 9.8], font_size=8.4, first_col_bold=False,
    )

    out = OUT / "XX组_TimeSeek知识时光机_项目文档.docx"
    doc.save(str(out))
    print("written", out)
    return out


# =========================================================================== 系统运行说明
def build_runbook():
    doc = new_doc()
    add_page_number_footer(doc)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("TimeSeek 知识时光机 · 系统运行说明")
    set_font(r, size=24, bold=True, color=NAVY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("操作系统及环境要求 · 依赖安装 · 模型准备 · 启动命令 · 配置方法 · 核心功能使用步骤 · 故障恢复")
    set_font(r, size=10.5, color=GRAY)
    para(doc, "文档版本：2026-12-30　|　组号 / 成员：【待填】", align="center", size=9.5, color=GRAY)
    para(
        doc,
        "本说明对应已实际跑通的工程（Windows 11 单机，核心链路离线可演示；配套讲义与 AI 助教基础闯关、学习计划均在本地运行，只有过关后的进阶题可选接外接 API）。所有命令均在本机验证过；耗时与结果见 README、PROGRESS 与 reports/。",
        size=9.8, color=GRAY,
    )

    h1(doc, "1　环境要求")
    table(doc, ["项目", "要求 / 本机实测"], [
        ["操作系统", "Windows 11（本机 Windows-11-10.0.22621）；Linux/macOS 未验证"],
        ["硬件", "i7-14650HX、16GB 内存、RTX 4060 Laptop 8GB（默认流水线用 CPU，CUDA 非必需）；建议 ≥10GB 空闲磁盘（模型 ~0.6GB + 样片 ~0.08GB + 索引/缓存）"],
        ["Python", "3.12（本机 3.12.9 / 3.12.14 可用）；独立虚拟环境建议放**纯英文路径**（本机为 D:\\TimeSeek_venv）"],
        ["Node", "≥20.19（本机 24.21）；仅前端构建/开发需要；仓库已附构建好的 web/dist，可直接运行"],
        ["网络", "首次安装依赖与下载模型需要联网（可用 PyPI 阿里云镜像与 https://hf-mirror.com）；核心运行期离线；AI 助教过关后的进阶题需联网调用外接 API"],
        ["浏览器", "Chrome/Edge 等现代浏览器；已用 Edge headless 真实截图与交互测试"],
    ], widths=[2.4, 13.4], font_size=9, first_col_bold=True)

    h1(doc, "2　安装步骤")
    h2(doc, "2.1　虚拟环境与 Python 依赖")
    for line in [
        "# 工程路径含中文时，venv 建在纯英文路径可避免 ensurepip 卡住（本项目实测 D:\\TimeSeek_venv）",
        "py -3.12 -m venv D:\\TimeSeek_venv",
        "$vpy = \"D:\\TimeSeek_venv\\Scripts\\python.exe\"",
        "# 先按平台安装 torch / torchvision（CPU 版即可；本机 torch 2.11.0+cu130，装法见 README §2.1）",
        "& $vpy -m pip install -i https://mirrors.aliyun.com/pypi/simple/ -r requirements.txt",
        "# 完整包快照见 requirements-lock.txt（本机 105 个包）",
    ]:
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(1); p.paragraph_format.left_indent = Cm(0.4)
        r = p.add_run(line); set_font(r, name="Consolas", size=8.4, color=RGBColor(0x0F, 0x17, 0x2A))
    para(doc, "本机 PyPI 直连下载会卡顿，使用阿里云镜像后正常；requirements.txt 固定了直接依赖版本，requirements-lock.txt 为 105 个包的完整快照。", size=9.5, color=GRAY)

    h2(doc, "2.2　前端（可选，若直接用已构建 web/dist 可跳过）")
    for line in [
        "cd web",
        "npm config set registry https://registry.npmmirror.com",
        "npm ci",
        "npm run build",
        "cd ..",
    ]:
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(1); p.paragraph_format.left_indent = Cm(0.4)
        r = p.add_run(line); set_font(r, name="Consolas", size=8.4, color=RGBColor(0x0F, 0x17, 0x2A))
    para(doc, "本机使用便携 Node 24.21（C:\\db\\node.exe）验证；系统已安装 Node ≥20.19 时用上面的通用 npm 命令即可。仓库已带构建好的 web/dist，正常演示无需重新构建。", size=9.5, color=GRAY)

    h1(doc, "3　模型准备（首次联网一次）")
    para(doc, "本机 HuggingFace 直连会超时；使用镜像 https://hf-mirror.com。脚本会下载模型、记录实际修订号到 models/models.json，并校验必需文件。")
    for line in [
        "Set-Location <工程目录>",
        "& $vpy -m scripts.prepare_models --root models --endpoint https://hf-mirror.com",
        "& $vpy -m scripts.doctor --offline",
    ]:
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(1); p.paragraph_format.left_indent = Cm(0.4)
        r = p.add_run(line); set_font(r, name="Consolas", size=8.6, color=RGBColor(0x0F, 0x17, 0x2A))
    table(doc, ["模型", "仓库", "实际修订号", "大小"], [
        ["语音 ASR", "Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120", "约 486 MB"],
        ["语义向量", "BAAI/bge-small-zh-v1.5", "7999e1d3359715c523056ef9478215996d62a620", "约 96 MB"],
        ["画面 OCR", "rapidocr-onnxruntime 1.4.4 包内 PP-OCR", "随包版本", "包内"],
    ], widths=[2.2, 5.0, 6.6, 2.0], font_size=8.8)
    para(doc, "重要：模型权重不随源码 ZIP 分发；models/models.json 记录了仓库、修订号与文件清单，用上面的 prepare_models 即可重建。缺少模型时 /api/health 对应 ready=false，上传/检索返回 503 MODEL_NOT_READY 与修复命令。", size=9.4, color=GRAY)

    h1(doc, "4　配置方法（config.json）")
    table(doc, ["键", "说明", "默认/实测值"], [
        ["offline", "离线模式；设置 HF/Transformers 离线环境变量，模型只从本地加载", "true"],
        ["host / port", "监听地址；默认只监听本机", "127.0.0.1 / 8000"],
        ["max_upload_bytes / max_duration_ms", "上传大小 / 时长上限", "1 GiB / 60 分钟"],
        ["asr", "repo、device、compute_type、language、beam_size、vad_filter", "whisper-small；cpu；int8；zh；beam=3；VAD=true"],
        ["ocr", "sample_ms=2000、force_ms=10000、mean_abs_diff=0.04、min_confidence=0.55、max_long_edge_px=1600", "如左（初始参数未针对性调优）"],
        ["embedding", "repo、device、query_prefix、max_chunk_tokens=384、overlap_tokens=32、normalize_embeddings", "bge-small-zh-v1.5；cpu；BGE 中文检索前缀；如左"],
        ["extension", "仅 AI 助教过关后的进阶题（可选）：provider、base_url、model、api_key_env、max_tokens、timeout_s；Key 不在此文件", "openai_compatible；https://api.deepseek.com；deepseek-chat；TIMESEEK_LLM_API_KEY；1800；120"],
        ["rank", "window_ms=12000、step_ms=6000、dedup_ms=8000、preroll_ms=1000、strong_weight=0.8、top_k=3、thresholds", "如左；阈值由 dev 校准覆盖（reports/calibration.json）"],
        ["models_dir / data_dir / reports_dir / web_dist", "相对工程根目录的路径", "models / data / reports / web/dist"],
    ], widths=[3.4, 7.2, 5.2], font_size=8.3, first_col_bold=False)
    para(doc, "改配置提示：config_hash 由流水线相关参数（模型修订号、ASR/OCR/向量参数、窗口/去重/预播/融合权重、pipeline_version）计算；改后旧索引升级为新 rev 重跑，旧 calibration 自动失效（需重新 --calibrate）。只改 host/port/路径不影响 config_hash。", size=9.4)
    para(doc, "外接 API 的密钥不写进 config.json：复制 `.env.example` 为项目根目录的 `.env`，填 `TIMESEEK_LLM_API_KEY`（`.env` 已被 `.gitignore` 忽略，源码包也不收录）。启动时读取 `.env`，已存在的系统环境变量优先；`TIMESEEK_LLM_BASE_URL` / `TIMESEEK_LLM_MODEL` / `TIMESEEK_LLM_MAX_TOKENS` / `TIMESEEK_LLM_TIMEOUT_S` / `TIMESEEK_LLM_ENABLED` 可覆盖默认值。未配置 Key 或断网只影响进阶题；AI 助教基础闯关、配套讲义、问一句与排计划不受影响。", size=9.4)

    h1(doc, "5　启动命令")
    bullet(doc, "推荐演示：双击项目根目录的“启动演示.bat”。脚本会检查依赖与模型，启动 8000 端口并等 `/api/health` 通过后自动打开浏览器；首次约需 20–30 秒（冷启动或首次加载更久），请等窗口出现“后端已就绪”（有数据时还会显示“视频库：已就绪 N 条视频”）后再操作。就绪前手动打开页面会暂时空白或无法连接。")
    para(doc, "手动启动（PowerShell）：", size=9.6, color=GRAY)
    for line in [
        "Set-Location <工程目录>",
        "$vpy = \"D:\\TimeSeek_venv\\Scripts\\python.exe\"",
        "& $vpy -m uvicorn app.main:app --host 127.0.0.1 --port 8000",
        "# 浏览器打开： http://127.0.0.1:8000/    （接口文档 /docs）",
    ]:
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(1); p.paragraph_format.left_indent = Cm(0.4)
        r = p.add_run(line); set_font(r, name="Consolas", size=8.8, color=RGBColor(0x0F, 0x17, 0x2A))
    para(doc, "启动后服务会：① 初始化 SQLite；② 把上次遗留 processing 的任务标 interrupted、queued 的重入队；③ 启动单 worker 与后台 BGE 预热（日志 data/logs/pipeline.log 出现 embedding model warmed up）。首次请求若早于预热完成，需等 5–13s；之后语义检索 30–100ms。")

    h1(doc, "6　核心功能使用步骤")
    h2(doc, "6.1　视频库（/）与导入")
    numbered(doc, "打开 http://127.0.0.1:8000/ → 视频库。使用组内演示数据时，库中有 5 条就绪记录：4 段自制样片（demo、lecture_main、blind_test、new_demo）与 1 段公开课节选；若从提交的源码 ZIP 解压，ZIP 不含运行期数据库与索引，首次启动库为空，请直接上传 `samples/local` 下的 4 段样片，或按 6.4 用命令行导入（CPU 约 15–20 分钟），完成后即可见就绪卡片。")
    numbered(doc, "点击“导入视频”或把 MP4 拖入虚线区；只支持 H.264 视频 + AAC 音轨（或无音轨）的 MP4。上传有真实进度条；完成后卡片显示阶段（probe/asr/ocr/index）与已用时间，每秒刷新；不伪造百分比。")
    numbered(doc, "成功：卡片显示“已就绪”、时长与可用通道（语音 asr / 画面 ocr）、索引版本；点击“打开工作台”。失败：显示 error_code、中文 error_message 与 warnings，可点击重试；重试复用已验证阶段。重复上传同一文件会提示缓存命中（已有可复用索引）。")
    h2(doc, "6.2　证据工作台（/watch/{id}）")
    numbered(doc, "左侧为原生播放器（支持拖动/全屏；媒体接口支持 HTTP Range），下方有两个页签：“字幕”（ASR 语句，点击可跳转）与“关键画面”（关键帧缩略图 + OCR 原文，点击可看原帧）。")
    numbered(doc, "右侧输入问题（中文自然语言，例如“为什么训练变好了，新数据却更差”“Early Stopping”），选择模式：关键词 / 仅语音 / 仅画面 / 语音+画面（默认 fusion），显示结果默认 3 条。按 Enter 或点“检索”。")
    numbered(doc, "结果卡：时间窗、锚点、跳转起点、来源（语音/画面）、原话与画面原文、相似度（展开详情保留三位小数）、关键帧。状态：绿色“证据充分”、橙色“弱证据·请核对原文”、空结果提示。")
    numbered(doc, "点击卡片或“回到原片”：播放器跳到 `seek_ms/1000`（目标前 1 秒预播），`seeked` 后校验位置并尝试播放；若浏览器阻止自动播放，保留位置并提示点播放。播放时字幕/关键帧随 currentTime 高亮；顶部显示本次定位的锚点标记。展开“详情与关键帧”可看原帧、窗口与三路分数。")
    numbered(doc, "快速连续搜索会取消旧请求/丢弃过期响应；切换视频清空旧选中。直接刷新 /watch/{id} 可正常恢复。")
    h2(doc, "6.3　实验页（/experiments）")
    numbered(doc, "打开“实验报告”：显示最近一次完整报告（run_id test_frozen_v1）、生成时间、split=test、各模式阈值，以及“证据充分/弱证据”口径说明。")
    numbered(doc, "主表：模式 × Hit@1/Hit@3/无答案误报率/正例拒答率/首条定位误差中位数/延迟中位数·P95/样本数；下方分题型矩阵与逐题明细（可按模式筛选，标注 hit1/hit3、状态、错误、延迟），失败样例有醒目标记，可点击“查看视频”回到工作台。")
    numbered(doc, "想重新实验：运行 `python -m scripts.evaluate --split dev --calibrate` 再 `--split test --frozen`；刷新实验页即可看到最新完整报告。页面对空分母显示“—”，不展示虚构数据。")
    h2(doc, "6.4　命令行（与网页同一条流水线）")
    for line in [
        "& $vpy -m scripts.doctor --offline",
        "& $vpy -m scripts.index_video --file samples/local/demo.mp4 --alias demo",
        "# 其余样片同理（lecture_main / blind_test / new_demo）",
        "& $vpy -m scripts.question_audit",
        "& $vpy -m scripts.evaluate --split dev --calibrate",
        "& $vpy -m scripts.evaluate --split test --frozen --run-id test_frozen_v1",
        "& $vpy -m scripts.e2e_check --port 8010",
    ]:
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(1); p.paragraph_format.left_indent = Cm(0.4)
        r = p.add_run(line); set_font(r, name="Consolas", size=8.6, color=RGBColor(0x0F, 0x17, 0x2A))

    h1(doc, "7　演示与重启复用（核心离线；进阶题可选联网）")
    bullet(doc, "一键启动：双击项目根目录 `启动演示.bat`（调用 `scripts/start_demo.ps1`）：检查模型与数据 → 若 8000 未运行则后台启动 uvicorn → 等 `/api/health` → 打开浏览器；现场演示前推荐先运行它。")
    bullet(doc, "核心模型、前端资源、字体都在本地；连接器只监听 127.0.0.1；`offline=true` 会设置 HF_HUB_OFFLINE=1；代码中没有遥测。只有AI助教过关后的进阶题按需请求外接DeepSeek API（OpenAI兼容），无Key或断网时只影响进阶题。")
    bullet(doc, "断网演练（使用组内演示数据时）：关闭服务 → 重新启动 → `/` 仍能看到 5 条视频（4 段自制样片 + 李宏毅公开课节选；实为 SQLite/磁盘数据）→ 打开工作台检索仍命中；`scripts.e2e_check.py` 停服/重启后验证了复用（e2e 报告）。断网时基础闯关仍可完成；点进阶题会得到连接失败提示。")
    bullet(doc, "演示新上传：选 `samples/local/new_demo.mp4`（40 秒，知识蒸馏/剪枝/量化），等待 1–2 分钟解析；搜索“知识蒸馏”/“剪枝与量化”，或切换模式比较。")
    h2(doc, "7.1　配套讲义与 AI 助教")
    bullet(doc, "配套讲义（视频 → 一本书）：工作台右上角「配套讲义」或视频卡片入口 → `/handout/{id}`。按课件关键帧（OCR 页）成章，每章给出课件原文、老师原话（按时间）、关键帧、时间范围；不重叠的口播入“衔接与补充口播”；附录 A 为本题库配套自测。严格抽取、不含生成式改写。可下载 HTML（自包含关键帧、内置打印样式，浏览器“打印 → 另存为 PDF”）/ Word / Markdown。接口：`GET /api/videos/{id}/handout`、`GET /api/videos/{id}/handout/download?format=html|md|docx`。")
    bullet(doc, "AI 助教 · 知识点闯关（默认）：顶栏「AI 助教」→ `/assistant`。按讲义的章分成板块，先看本章2–4个知识点，再做最多2道基础题（demo每章2道）；答错先看原文依据（可回原片），本轮有题没一次答对时要再练一轮；一轮全对才过关并解锁下一章。基础题由本地规则从课件原文生成（不接大模型）；进度保存在浏览器 localStorage。接口：`GET /api/videos/{id}/practice`。")
    bullet(doc, "进阶题（可选，外接 API）：每章过关后可点「来一道进阶题」。复制 `.env.example` 为 `.env` 并填 `TIMESEEK_LLM_API_KEY`；默认 `https://api.deepseek.com`、`deepseek-chat`（OpenAI 兼容 `/chat/completions`，需联网），可在 `config.json` 的 `extension` 或 `TIMESEEK_LLM_BASE_URL` / `TIMESEEK_LLM_MODEL` / `TIMESEEK_LLM_MAX_TOKENS` 修改。服务端校验题面/选项/答案/依据，拒绝带问号或自我更正的选项，只保留与本章知识点匹配的一句作为依据；未配置 Key、断网或额度不足只影响进阶题，基础闯关不受影响。进阶题不计入过关。接口：`POST /api/videos/{id}/practice/extension`。")
    bullet(doc, "问一句 / 排个计划（二级入口）：页面右上角进入。5 个本地规则角色（检索员 / 课程助教 / 事实核查员 / 学习规划师 / 评议主席）：答疑只摘录原文；可附 ≤2000 字同学回答做逐条评议；学习计划按天数 × 每天分钟数把章分到每天并做覆盖/预算检查。它们由本地规则驱动、可离线运行；无充分证据即拒答或只给线索。接口：`POST /api/assistant/qa`、`POST /api/assistant/plan`。")
    bullet(doc, "验收：`python -m pytest -q` → 81 项（含 `tests/test_handout_assistant.py` 7 项、`tests/test_extra_stats.py` 4 项、`tests/test_practice_extension.py` 11 项与 `tests/test_check_new_features.py` 1 项）；`node web/scripts/ui-capture.mjs --base http://127.0.0.1:8000 --prefix real` 走查 5 个页面（含 `/handout/:id`、`/assistant` 的知识点闯关地图与基础题，以及二级 QA/计划）无 console.error；截图 `web/screenshots/real-handout*.png`、`real-assistant*.png`；`python -m scripts.check_new_features` 的 JSON 记录基础题计数与进阶题实测。")
    bullet(doc, "如需完全断网（禁用网卡）演示：先确保依赖、模型与数据已就绪，再断网启动；核心检索、讲义、基础闯关、问一句、计划仍可用，进阶题跳过即可。若新上传含音轨且 ASR 模型缺失，会返回 503 并提示修复。")

    h1(doc, "8　常见故障与恢复")
    table(doc, ["现象", "先检查", "恢复办法"], [
        ["启动后浏览器空白 / 暂时打不开", "黑窗口是否已显示“后端已就绪”；首次启动的依赖检查与模型加载约需 20–30 秒", "等脚本打印就绪后再刷新；超过 90 秒脚本会报超时，查看最小化的 uvicorn 窗口或 data/logs/server.err.log，并先运行 scripts.doctor --offline"],
        ["页面提示无法连接后端 / 网络错误", "服务是否在 8000 启动；端口是否被占用", "重新启动 uvicorn；检查 data/logs/server.err.log；端口占用时换端口并同步 web 的 VITE_API_BASE/代理"],
        ["/api/health 有 ready=false", "models/ 下模型文件与 models/models.json；run scripts.doctor --offline", "联网后运行 prepare_models --root models --endpoint https://hf-mirror.com；勿把模型目录改名"],
        ["上传返回 415 不支持媒体", "是否 H.264 + AAC 的 MP4；文件是否损坏", "用 ffmpeg 转码为 H.264 yuv420p + AAC；或换可正常播放的 MP4"],
        ["上传返回 413 / TOO_LONG", "max_upload_bytes / max_duration_ms", "压缩/裁剪视频，或提高 config.json 上限后重启"],
        ["上传返回 503 MODEL_NOT_READY", "缺哪个模型（报错列出）", "运行 prepare_models；或先只用已就绪视频"],
        ["任务 failed", "页面 error_code 与 error_message；data/logs/pipeline.log；data/videos/{id}/{rev}/error.json", "修正素材/模型后点“重试”；同 rev 已验证阶段（如 ASR）会复用"],
        ["任务 interrupted", "服务是否曾被关闭/重启；是否手动中断", "页面点重试；从已验证阶段继续"],
        ["检索提示 409 CHANNEL_UNAVAILABLE", "视频 channels 是否只有 asr 或 ocr", "切换到可用模式；fusion 单通道可用；纯口播无 OCR、纯课件无 ASR"],
        ["检索提示 409 NOT_READY", "视频是否已就绪、active_rev 是否有值", "等解析完成或点重试；查看任务状态"],
        ["进阶题按钮灰色 / 提示未配置 Key、鉴权失败、超时或额度不足", "项目根目录 .env 是否有 TIMESEEK_LLM_API_KEY；网络/代理是否可用；base_url 与模型名；是否 429", "填好 .env 后重启后端；检查网络、Key、模型名与额度；仍不可用可跳过进阶题，基础闯关、讲义、问答、计划不受影响"],
        ["视频能播但拖动回开头 / 无画面", "媒体是否 H.264/AAC、Range 是否 206", "换支持编码的 MP4；用浏览器开发者工具看 206/Content-Range"],
        ["展示顺序与预期不符或卡顿", "CPU 是否有其它重负载；Whisper 在 CPU 上对长音频较慢", "等当前解析结束；关闭其它重任务；先预热再演示；演示时可用已建库主片"],
        ["改了参数后实验结果旧 / 报 config_hash 不匹配", "calibration.json 与当前 config_hash", "重新 index（新 rev）→ --split dev --calibrate → --split test --frozen"],
        ["无法创建 venv / pip 卡死", "工程路径是否含中文；是否直连 PyPI", "venv 建在纯英文路径；pip 用阿里云镜像；参见 README §2"],
        ["重启后首次检索要十几秒", "BGE 冷加载（正常）", "等待后台预热完成或先做一次检索；之后 30–100ms"],
    ], widths=[3.2, 5.2, 7.5], font_size=8.0)
    h1(doc, "9　数据与文件（运行后）")
    table(doc, ["路径", "说明"], [
        ["data/timeseek.db", "SQLite：videos / jobs / revisions / units / frames / windows"],
        ["data/videos.json", "实验用别名 → video_id / rev / sha256"],
        ["data/questions.jsonl", "54 题（dev 24 / test 30）"],
        ["data/videos/{id}/{rev}/", "asr.jsonl、ocr.jsonl、frames/*.jpg、units.jsonl、windows.jsonl、vectors.npy、row_ids.json、manifest.json；失败时 error.json"],
        ["data/videos/{id}/source.mp4", "上传原片（私有素材请勿外传）；data/uploads 为临时区；data/logs 为日志"],
        ["reports/", "calibration.json、dev_predictions.jsonl、test_frozen_v1/、e2e/、question_audit.md"],
        ["models/", "模型文件 + models.json（修订号）；不随源码包提供"],
        ["web/dist/", "已构建前端；FastAPI 直接托管"],
        ["_work/media/", "样片生成脚本/讲稿/幻灯片/音频缓存（可重建）"],
    ], widths=[4.2, 11.6], font_size=8.5, first_col_bold=False)
    para(doc, "安全与隐私：默认只监听 127.0.0.1；核心链路不上传云端；只有过关后的进阶题会把本章知识点文本发给所配置的外接 API（不发视频/音频）；不记录完整请求正文；原片/提取帧/字幕可能含课程内容，分享交付包时请勿包含未授权私人素材与真实密钥。清理数据请按明确 video_id 操作并保留用户原始文件。", size=9.2, color=GRAY)

    out = OUT / "XX组_TimeSeek知识时光机_系统运行说明.docx"
    doc.save(str(out))
    print("written", out)
    return out


# =========================================================================== 分工表 + 个人贡献模板
def build_division_and_contribution():
    # 旧版分工表/空白贡献模板已停用：四成员分工表与四份个人贡献说明由 docs/build_team_docs.py 生成。
    raise RuntimeError("旧版团队文档生成器已停用：请运行 docs/build_team_docs.py；python docs/build_report.py 的 main 已自动调用。")
    # --- 分工表 ---
    doc = new_doc()
    add_page_number_footer(doc, "TimeSeek 知识时光机 · 小组任务分工表")
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("小组任务分工表"); set_font(r, size=22, bold=True, color=NAVY)
    para(doc, "课程：深度学习实践　|　项目题目：TimeSeek知识时光机——面向长教学视频的证据检索与学习系统", align="center", size=10, color=GRAY)
    para(doc, "组号：【待填】　组长：【待填】　日期：2026 年 12 月 22 日", align="center", size=10, color=GRAY)
    para(
        doc,
        "填写说明：请组长按实际情况填写每位成员的具体负责任务、预期交付物、实际完成情况、难度建议与工作量说明；下表“职责参考”来自本项目实际工作包，可据实删改，但**不得把未参与的工作写成参与**。提交前删除本段说明。",
        size=9.4, color=GRAY,
    )
    table(
        doc,
        ["成员", "具体负责任务", "预期交付物", "实际完成情况", "难度建议 / 工作量"],
        [
            ["成员 A\n姓名：【待填】", "语音与视频 / 数据：上传校验、任务状态机、PyAV 探测、ASR 转写与时间偏移、样片与题目草稿", "app/services/{media,asr,uploads,pipeline,queue}.py；_work/media/ 样片；题目草稿", "【待填：本人实际完成了哪些】", "【待填：中/高；约 __ 小时】"],
            ["成员 B\n姓名：【待填】", "画面识别：抽帧/判页/RapidOCR/同页合并/页码过滤/静态帧复用、关键帧查看", "app/services/ocr.py；frames/*.jpg；相关测试；question_audit.md", "【待填】", "【待填】"],
            ["成员 C\n姓名：【待填】", "检索与实验：BGE 向量、四模式、融合/去重、阈值校准、冻结测试、指标/逐题明细、失败分析", "app/services/{embed,rank,search,evaluation}.py；reports/calibration.json；reports/test_frozen_v1/", "【待填】", "【待填】"],
            ["成员 D\n姓名：【待填】", "应用集成与文档：FastAPI 契约、Vue 页面与播放器联动、e2e、图表、项目文档/PPT/运行说明/打包", "app/{main,api/routes}.py；web/；scripts/e2e_check.py；docs/；交付材料/", "【待填】", "【待填】"],
        ],
        widths=[2.4, 4.8, 4.2, 2.7, 2.0], font_size=8.0, first_col_bold=False, align_center=False,
    )
    para(doc, "说明：本项目实际开发由用户授权、AI 编程助手完成大部分实现与文档初稿；上表为工作包参考。请按真实参与情况调整成员数量（可合并角色、可增删），并如实填写“实际完成情况”。", size=9, color=GRAY)
    out = OUT / "XX组_TimeSeek知识时光机_小组任务分工表.docx"
    doc.save(str(out)); print("written", out)

    # --- 个人贡献说明模板 ---
    doc = new_doc()
    add_page_number_footer(doc, "TimeSeek 知识时光机 · 个人贡献说明")
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("个人贡献说明"); set_font(r, size=22, bold=True, color=NAVY)
    para(doc, "课程：深度学习实践　|　项目题目：TimeSeek知识时光机——面向长教学视频的证据检索与学习系统", align="center", size=10, color=GRAY)
    para(doc, "姓名：【待填】　学号：【待填】　组号：【待填】　组内角色：【待填】", align="center", size=10, color=GRAY)
    para(doc, "（每位成员单独填写并打印；要求具体、可核验，避免“参与开发”“协助组长”“负责部分代码”等表述。以下为模板与写作要点，请替换为本人真实内容。）", size=9.4, color=GRAY)
    sections = [
        ("一、本人负责的任务", "用 1–3 句话说明你在项目中的职责范围与边界（例如：“负责 OCR 画面证据链：抽帧、判页、RapidOCR 与同页合并”）。"),
        ("二、具体完成的工作", "按条目列出你实际完成的工作，每条尽量对应到文件、函数、页面或数据。示例（请按实际修改）：\n① 实现 app/services/ocr.py 的抽帧/判页/RapidOCR/同页合并，并修复页码识别抖动导致拆页的问题；\n② 编写 tests/test_media.py、参与 tests/test_alignment.py；\n③ 生成 4 段样片与 54 题标注草稿；\n④ 编写 Vue 工作台与播放器证据联动。"),
        ("三、对应代码 / 功能模块 / 文档位置", "列出文件路径与关键行/函数，例如：app/services/ocr.py::extract_pages；web/src/views/WatchView.vue；reports/test_frozen_v1/predictions.jsonl；docs/项目文档 第 6.5 节。"),
        ("四、测试与调试情况", "写出你实际运行过的命令、环境、结果与问题复现。示例：`python -m pytest -q` → 81 passed；`python -m scripts.e2e_check --port 8010` → 26/26；`bash/ps` 某次失败现象、定位过程与修复后复测。可附截图编号。"),
        ("五、遇到的问题及解决方法", "至少写 1 个真实问题：现象 → 定位（日志/数据）→ 原因 → 修复 → 复测。示例：OCR 把页码“1/4”读成“1/ 4”导致同一页被拆成两页；在 ocr.py 过滤纯页码行后 demo OCR 从 5 页回到 4 页。"),
        ("六、成果截图与证据", "附工作台/实验页/测试输出/代码片段截图；标注文件路径与运行时间。可引用 web/screenshots/ 与 reports/ 中的证据。"),
        ("七、贡献自评与不足", "说明自己工作的完成度、对项目整体的作用、未完成或做得不够好的地方（例如未用真实课堂录像验证、标注未由第二人独立复核）。"),
    ]
    for title, hint in sections:
        h2(doc, title)
        para(doc, hint, size=9.6, color=DARK)
        for _ in range(2):
            p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(8)
            p.add_run(" " * 80).font.size = Pt(10)
        para(doc, "答：", size=10, bold=True, color=GRAY)
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(14)
        p.add_run(" " * 90).font.size = Pt(10)
    para(doc, "本人承诺以上内容真实，可接受核验。　　签名：____________　　日期：____________", size=10, color=DARK)
    out = OUT / "XX组_TimeSeek知识时光机_个人贡献说明_模板.docx"
    doc.save(str(out)); print("written", out)


if __name__ == "__main__":
    import runpy

    runpy.run_path(str(Path(__file__).with_name("build_report_v3.py")), run_name="__main__")
    build_runbook()
    runpy.run_path(str(Path(__file__).with_name("build_team_docs.py")), run_name="__main__")
