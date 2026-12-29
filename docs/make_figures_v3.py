# -*- coding: utf-8 -*-
"""Figures for the v3 project document and slide deck.

Run:  python docs/make_figures_v3.py
Out:  docs/figures_v3/*.png
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "figures_v3"
OUT.mkdir(parents=True, exist_ok=True)

INK = "#1E1B17"
INK2 = "#4A443A"
MUTED = "#6F6558"
RULE = "#CFC3AF"
PAPER = "#F7F4EC"
CREAM = "#FBF8F1"
ACCENT = "#B0432C"
ACCENT_LIGHT = "#F1E4DC"
SLATE = "#697A82"
TAN = "#B09672"
GRAY = "#A39A8B"

plt.rcParams.update(
    {
        "font.sans-serif": ["Noto Sans SC", "Microsoft YaHei", "SimHei", "DejaVu Sans"],
        "font.serif": ["Source Han Serif SC Heavy", "Noto Serif SC", "SimSun", "DejaVu Serif"],
        "axes.unicode_minus": False,
        "text.color": INK,
        "axes.labelcolor": INK2,
        "xtick.color": INK2,
        "ytick.color": INK2,
    }
)

summary = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))


def metric(mode: str, group: str = "all"):
    return next(x for x in summary["metrics"] if x["mode"] == mode and x["group"] == group)


def canvas(w: float, h: float):
    fig = plt.figure(figsize=(w, h), dpi=220)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title="", sub="", *, fc="#FFFFFF", ec=INK, lw=0.9, ts=10.5, ss=8.6,
        title_weight="bold", accent=None, dash=False, align="center", sub_color=MUTED,
        title_color=INK, pad=0.18):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h, boxstyle="square,pad=0",
            facecolor=fc, edgecolor=ec, linewidth=lw,
            linestyle=(0, (3, 2)) if dash else "-",
        )
    )
    if accent:
        ax.plot([x, x + w], [y + h, y + h], color=accent, lw=2.2, solid_capstyle="butt")
    cx = x + w / 2 if align == "center" else x + pad
    ha = "center" if align == "center" else "left"
    if sub:
        ax.text(cx, y + h - 0.26, title, ha=ha, va="top", fontsize=ts, fontweight=title_weight, color=title_color)
        ax.text(cx, y + h - 0.63, sub, ha=ha, va="top", fontsize=ss, color=sub_color, linespacing=1.45)
    else:
        ax.text(cx, y + h / 2, title, ha=ha, va="center", fontsize=ts, fontweight=title_weight, color=title_color)


def arrow(ax, x1, y1, x2, y2, *, color=INK2, lw=0.9, ls="-", rad=0.0, style="-|>"):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle=style, mutation_scale=10, lw=lw, color=color,
            linestyle=ls, shrinkA=0, shrinkB=0,
            connectionstyle=f"arc3,rad={rad}",
        )
    )


def fig_learning_loop():
    fig, ax = canvas(12.8, 2.62)
    stages = [
        ("导入", "视频库", "本地视频\n解析为可检索索引", False),
        ("定位", "证据工作台", "一句提问\n证据卡·回到原片", False),
        ("学会", "配套讲义·AI助教", "成书·闯关·计划\n同一证据贯穿", True),
        ("复核", "实验报告", "冻结指标\n逐题明细与失败", False),
    ]
    x0, w, gap = 0.25, 2.63, 0.71
    for i, (stage, page, desc, hi) in enumerate(stages):
        x = x0 + i * (w + gap)
        ax.text(x, 2.42, stage, fontsize=12.5, fontweight="bold", color=ACCENT if hi else MUTED, va="top")
        ax.plot([x, x + w], [2.23, 2.23], color=ACCENT if hi else INK, lw=1.3 if hi else 0.9)
        ax.text(x, 1.97, page, fontsize=14.2, fontweight="bold", color=INK, va="top")
        ax.text(x, 1.40, desc, fontsize=9.7, color=INK2, va="top", linespacing=1.5)
        if i < len(stages) - 1:
            arrow(ax, x + w + 0.16, 1.68, x + w + gap - 0.15, 1.68, color=RULE, lw=1.0)
    ax.text(0.25, 0.22, "证据贯穿检索、讲义、闯关与评测；每次学习都能回到原文与原片。", fontsize=9.3, color=MUTED)
    fig.savefig(OUT / "fig1_learning_loop.png", transparent=True, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def fig_architecture():
    fig, ax = canvas(12.8, 6.45)
    left = 0.48
    content_x = 1.42
    content_w = 10.98
    ax.text(0.02, 5.95, "界面层", fontsize=11.2, fontweight="bold", color=INK, va="top")
    names = ["视频库", "证据工作台", "配套讲义", "AI助教", "实验报告"]
    bw = (content_w - 4 * 0.13) / 5
    for i, n in enumerate(names):
        x = content_x + i * (bw + 0.13)
        box(ax, x, 5.10, bw, 0.78, n, ts=11.5, fc=CREAM, ec=RULE)
    ax.text(12.38, 6.02, "浏览器 · 本地回环", fontsize=8.4, color=MUTED, ha="right", va="top")

    ax.text(0.02, 4.72, "服务层", fontsize=11.2, fontweight="bold", color=INK, va="top")
    svc_w = (content_w - 2 * 0.16) / 3
    svc = [
        ("索引与检索", "上传与队列\nASR/OCR双路提取\n统一时间轴·四模式检索"),
        ("学习支持", "配套讲义\n知识点闯关·学习计划\n五角色评议"),
        ("评测与报告", "dev校准·冻结测试\n逐题明细\n误差分析与复现"),
    ]
    for i, (t, sub) in enumerate(svc):
        x = content_x + i * (svc_w + 0.16)
        box(ax, x, 3.04, svc_w, 1.28, t, sub, ts=11.4, ss=8.7, fc="#FFFFFF", ec=INK, lw=0.95, accent=ACCENT if i == 1 else None)
    ax.text(content_x + content_w, 4.48, "FastAPI单进程 · 17个API · SQLite版本化索引", fontsize=8.8, color=MUTED, ha="right")
    arrow(ax, 6.58, 5.10, 6.58, 4.32, color=INK2)
    arrow(ax, 6.58, 3.04, 6.58, 2.61, color=INK2)

    ax.text(0.02, 2.32, "模型与\n数据层", fontsize=11.2, fontweight="bold", color=INK, va="top", linespacing=1.25)
    data_w = (content_w - 2 * 0.16) / 3
    data = [
        ("本地模型", "Whisper-small·语音识别\nRapidOCR·课件读字\nBGE-small-zh·512维语义向量", False),
        ("持久化", "SQLite六表·版本目录\n关键帧 / 向量 / 清单\n原子发布·断点续跑", False),
        ("外接API", "仅AI助教进阶题按需调用\n逐字依据校验\n失败不影响基础闯关", True),
    ]
    for i, (t, sub, dash) in enumerate(data):
        x = content_x + i * (data_w + 0.16)
        box(ax, x, 0.82, data_w, 1.46, t, sub, ts=11.0, ss=8.4, fc="#FFFFFF" if not dash else "#FAF5EE",
            ec=MUTED if dash else INK, dash=dash, lw=0.85)
    ax.text(0.02, 0.23, "核心链路本地运行；只有AI助教每章过关后的进阶题调用外接API。", fontsize=9.0, color=MUTED)
    fig.savefig(OUT / "fig2_architecture.png", transparent=True, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def fig_pipeline():
    fig, ax = canvas(12.8, 4.20)
    box(ax, 0.22, 1.08, 2.12, 2.65, "视频输入", "MP4（H.264+AAC）\n≤1GiB·≤60min\nSHA-256去重", ts=11.2, ss=8.7, fc=CREAM, ec=RULE)
    arrow(ax, 2.40, 2.40, 2.76, 2.40)

    ax.add_patch(FancyBboxPatch((2.82, 1.08), 3.05, 2.65, boxstyle="square,pad=0", facecolor="#FFFFFF", edgecolor=INK, linewidth=0.95))
    ax.text(4.35, 3.46, "双路证据", ha="center", va="top", fontsize=11.2, fontweight="bold", color=INK)
    box(ax, 2.99, 2.22, 2.71, 0.82, "语音：Whisper-small → 语句aN", ts=8.7, ss=7.7, fc=CREAM, ec=RULE, lw=0.7, title_weight="normal")
    box(ax, 2.99, 1.28, 2.71, 0.82, "画面：2s采样 + RapidOCR → 页面oN", ts=8.7, ss=7.7, fc=CREAM, ec=RULE, lw=0.7, title_weight="normal")
    ax.text(4.35, 2.16, "判页0.04·10s强制·同页合并", ha="center", va="center", fontsize=7.4, color=MUTED,
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.2))
    arrow(ax, 5.94, 2.40, 6.26, 2.40)

    box(ax, 6.32, 1.08, 2.82, 2.65, "统一时间轴与索引", "整数毫秒·区间左闭右开\nASR取句首·OCR取首见PTS\n12s窗·6s步\nBGE-small-zh→512维向量", ts=10.8, ss=8.6, fc="#FFFFFF", ec=INK, accent=ACCENT)
    arrow(ax, 9.20, 2.40, 9.52, 2.40)

    box(ax, 9.58, 1.08, 3.00, 2.65, "证据与学习", "证据卡：锚点/预播/三态\n配套讲义：按页成章\n闯关与计划：同一证据\n一键回到原片", ts=10.8, ss=8.6, fc=CREAM, ec=INK)
    ax.text(6.40, 0.38, "统一口径：SearchService → 网页检索与离线评测共用；OCR保留2s观测延迟，锚点≠预播点。", ha="center", fontsize=8.9, color=MUTED)
    fig.savefig(OUT / "fig3_pipeline.png", transparent=True, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def fig_learning_flow():
    fig, ax = canvas(12.8, 4.95)
    box(ax, 0.22, 1.35, 2.95, 3.30, "证据来源", "课件OCR页\n老师ASR原话·关键帧\n同一视频、同一时间轴\n\nOCR页→章；ASR→原话\n全部保留时间范围", ts=11.2, ss=8.8, fc=CREAM, ec=RULE)
    arrow(ax, 3.23, 3.00, 3.60, 3.00)
    box(ax, 3.66, 1.35, 3.28, 3.30, "配套讲义", "按课件页成章\n原文不改写\n关键帧内嵌\nHTML/Word/Markdown\n书末配套自测\n\n证据与学习的第一站", ts=11.2, ss=8.8, fc="#FFFFFF", ec=INK, accent=ACCENT)

    boxes = [
        ("知识点闯关", "2–4个知识点/章 → 2道基础题\n一次全对过关；进阶题校验依据", 3.60, ACCENT),
        ("学习计划", "章节→天数；按最忙的一天判预算\n复盘计入总时长；288组零错判", 2.35, None),
        ("问一句·五角色评议", "检索/助教/核查/规划/评议\n弱证据只给线索；无证据拒答", 1.10, None),
    ]
    for title, sub, y, accent in boxes:
        box(ax, 7.38, y, 5.15, 1.08, title, sub, ts=10.4, ss=8.2, fc="#FFFFFF", ec=RULE, accent=accent, lw=0.85)
        arrow(ax, 6.96, 3.00, 7.30, y + 0.54, color=MUTED, lw=0.85, rad=0.0)
    ax.text(0.22, 0.55, "讲义、题目与计划共享同一套视频、章节与原文证据；每道题、每段原文均可回到原片。", fontsize=9.0, color=MUTED)
    fig.savefig(OUT / "fig4_learning_flow.png", transparent=True, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def fig_frozen_results():
    fig, ax = plt.subplots(figsize=(7.8, 4.15), dpi=240)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    modes = [
        ("语音+画面·融合", "fusion"),
        ("仅画面", "ocr"),
        ("仅语音", "asr"),
        ("关键词", "keyword"),
    ]
    ys = list(range(len(modes)))
    for y, (_, key) in enumerate(modes):
        m = metric(key)
        h1, h3 = m["hit_at_1"] * 100, m["hit_at_3"] * 100
        if key == "fusion":
            ax.axhspan(y - 0.32, y + 0.32, color=ACCENT_LIGHT, zorder=0)
        ax.plot([h1, h3], [y, y], color=RULE if key != "fusion" else ACCENT, lw=1.6, zorder=1)
        ax.scatter([h1], [y], s=64, color=INK, zorder=3)
        ax.scatter([h3], [y], s=64, facecolor=PAPER, edgecolor=INK, linewidth=1.3, zorder=3)
        ax.text(h1, y + 0.26, f"{h1:.1f}", ha="center", va="bottom", fontsize=8.6, color=INK)
        ax.text(h3, y + 0.26, f"{h3:.1f}", ha="center", va="bottom", fontsize=8.6, color=INK)
    ax.set_yticks(ys)
    ax.set_yticklabels([m[0] for m in modes], fontsize=10.2)
    ax.set_xlim(50, 103)
    ax.set_ylim(-0.6, 3.62)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.tick_params(axis="x", labelsize=8.8, length=2, colors=MUTED)
    ax.tick_params(axis="y", length=0, pad=8)
    ax.set_xlabel("命中率（%）", fontsize=9.2, labelpad=6)
    ax.grid(axis="x", color=RULE, alpha=0.55, linewidth=0.6)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.scatter([], [], s=60, color=INK, label="Hit@1")
    ax.scatter([], [], s=60, facecolor=PAPER, edgecolor=INK, linewidth=1.3, label="Hit@3")
    leg = ax.legend(loc="upper center", bbox_to_anchor=(0.46, 1.15), ncol=2, frameon=False, fontsize=9.2,
                    handletextpad=0.4, columnspacing=1.8)
    fig.tight_layout(pad=0.25)
    fig.savefig(OUT / "fig5_frozen_results.png", transparent=True, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def fig_type_heatmap():
    fig, ax = plt.subplots(figsize=(7.6, 3.35), dpi=240)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    types = [("原词", "exact"), ("改述", "paraphrase"), ("仅画面", "screen"), ("两路上下文", "mixed")]
    modes = [("关键词", "keyword"), ("仅语音", "asr"), ("仅画面", "ocr"), ("语音+画面", "fusion")]
    data = np.array([[metric(m, g)["hit_at_1"] * 100 for _, g in types] for _, m in modes])
    cmap = LinearSegmentedColormap.from_list("paper_verm", ["#F3EEE4", "#E7D2C4", "#C67962", "#A6402B"])
    im = ax.imshow(data, cmap=cmap, vmin=50, vmax=100, aspect="auto")
    ax.set_xticks(range(len(types)))
    ax.set_xticklabels([t[0] for t in types], fontsize=9.8)
    ax.set_yticks(range(len(modes)))
    ax.set_yticklabels([m[0] for m in modes], fontsize=9.8)
    ax.tick_params(length=0)
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=10.2,
                    color="#FFFFFF" if v >= 85 else INK, fontweight="bold")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(types), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(modes), 1), minor=True)
    ax.grid(which="minor", color=PAPER, linewidth=2.0)
    ax.tick_params(which="minor", bottom=False, left=False)
    cb = fig.colorbar(im, ax=ax, fraction=0.032, pad=0.035)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8.0, colors=MUTED, length=2)
    cb.set_ticks([50, 60, 70, 80, 90, 100])
    cb.set_label("Hit@1（%）", fontsize=8.6, color=MUTED)
    fig.tight_layout(pad=0.25)
    fig.savefig(OUT / "fig6_type_heatmap.png", transparent=True, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def ppt_results():
    fig, ax = plt.subplots(figsize=(7.15, 3.85), dpi=240)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    modes = [
        ("语音+画面融合", "fusion"),
        ("仅画面", "ocr"),
        ("仅语音", "asr"),
        ("关键词", "keyword"),
    ]
    ys = list(range(len(modes)))
    for y, (_, key) in enumerate(modes):
        m = metric(key)
        h1, h3 = m["hit_at_1"] * 100, m["hit_at_3"] * 100
        if key == "fusion":
            ax.axhspan(y - 0.33, y + 0.33, color=ACCENT_LIGHT, zorder=0)
        ax.plot([h1, h3], [y, y], color=ACCENT if key == "fusion" else RULE, lw=1.9, zorder=1)
        ax.scatter([h1], [y], s=92, color=INK, zorder=3)
        ax.scatter([h3], [y], s=92, facecolor=PAPER, edgecolor=INK, linewidth=1.6, zorder=3)
        ax.text(h1, y + 0.29, f"{h1:.1f}", ha="center", va="bottom", fontsize=11.5, color=INK)
        ax.text(h3, y + 0.29, f"{h3:.1f}", ha="center", va="bottom", fontsize=11.5, color=INK)
    ax.set_yticks(ys)
    ax.set_yticklabels([m[0] for m in modes], fontsize=13.2)
    ax.set_xlim(0, 102)
    ax.set_ylim(-0.58, 3.7)
    ax.set_xticks([50, 60, 70, 80, 90, 100])
    ax.tick_params(axis="x", labelsize=11.0, length=2, colors=MUTED)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.set_xlabel("命中率（%），横轴范围50–100", fontsize=11.2, labelpad=6)
    ax.grid(axis="x", color=RULE, alpha=0.55, linewidth=0.7)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.scatter([], [], s=72, color=INK, label="Hit@1")
    ax.scatter([], [], s=72, facecolor=PAPER, edgecolor=INK, linewidth=1.4, label="Hit@3")
    ax.legend(loc="upper center", bbox_to_anchor=(0.47, 1.17), ncol=2, frameon=False,
              fontsize=12.0, handletextpad=0.4, columnspacing=1.8)
    fig.tight_layout(pad=0.15)
    fig.savefig(OUT / "ppt_results.png", transparent=True, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def ui_assets():
    from PIL import Image

    shots = ROOT / "web" / "screenshots"
    crops = [
        ("real-assistant-question.png", "ui_quiz.png", (0, 0, 1366, 690)),
        ("real-handout-full.png", "ui_handout.png", (0, 760, 1366, 1560)),
        ("real-assistant-full.png", "ui_assistant.png", (0, 0, 1366, 900)),
        ("real-watch-seek.png", "ui_watch.png", (0, 0, 1366, 768)),
        ("real-experiments-full.png", "ui_experiments.png", (0, 0, 1366, 900)),
        ("real-library.png", "ui_library.png", (0, 0, 1366, 768)),
    ]
    for src, dst, box in crops:
        Image.open(shots / src).crop(box).save(OUT / dst)


if __name__ == "__main__":
    fig_learning_loop()
    fig_architecture()
    fig_pipeline()
    fig_learning_flow()
    fig_frozen_results()
    fig_type_heatmap()
    ppt_results()
    ui_assets()
    print("written", sorted(p.name for p in OUT.glob("*.png")))
