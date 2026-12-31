# -*- coding: utf-8 -*-
"""Build the 系统运行说明 and call the team division/contribution builders.

Run:  python docs/build_report.py
Outputs: 交付材料/07组_TimeSeek知识时光机_系统运行说明.docx (plus team docs via build_team_docs.py)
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
    para(doc, "文档版本：2026-12-31　|　组号：07组　|　成员：侯烁、单议、李新宇、杨子谦", align="center", size=9.5, color=GRAY)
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
    numbered(doc, "打开 http://127.0.0.1:8000/ → 视频库。使用作者本机的组内演示数据时，库中有 5 条就绪记录（组员离线包为 4 条）：4 段自制样片（demo、lecture_main、blind_test、new_demo）与 1 段公开课节选；若从提交的源码 ZIP 解压，ZIP 不含运行期数据库与索引，首次启动库为空，请直接上传 `samples/local` 下的 4 段样片，或按 6.4 用命令行导入（CPU 约 15–20 分钟），完成后即可见就绪卡片。")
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
    bullet(doc, "断网演练（使用作者本机的组内演示数据时）：关闭服务 → 重新启动 → `/` 仍能看到 5 条视频（4 段自制样片 + 李宏毅公开课节选；组员离线包为 4 条；实为 SQLite/磁盘数据）→ 打开工作台检索仍命中；`scripts.e2e_check.py` 停服/重启后验证了复用（e2e 报告）。断网时基础闯关仍可完成；点进阶题会得到连接失败提示。")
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

    out = OUT / "07组_TimeSeek知识时光机_系统运行说明.docx"
    doc.save(str(out))
    print("written", out)
    return out


# =========================================================================== 分工表 + 个人贡献模板
if __name__ == "__main__":
    import runpy

    # The formal 40-page project report is the upgraded version maintained in 交付材料;
    # build_report_v3.py only builds the earlier 34-page draft and must not overwrite it.
    build_runbook()
    runpy.run_path(str(Path(__file__).with_name("build_team_docs.py")), run_name="__main__")
