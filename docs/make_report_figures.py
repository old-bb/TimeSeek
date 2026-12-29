# -*- coding: utf-8 -*-
"""Print-sized figures for the v3 project document.

All diagrams are drawn at roughly the final print width (about 6.3 inches), so
labels remain legible when placed in A4 at 15–16 cm. The slide deck uses native
PowerPoint shapes and the separate ppt_results.png.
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

plt.rcParams.update(
    {
        "font.sans-serif": ["Noto Sans SC", "Microsoft YaHei", "SimHei", "DejaVu Sans"],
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
    fig = plt.figure(figsize=(w, h), dpi=300)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title="", sub="", *, fc="#FFFFFF", ec=INK, lw=0.65, ts=8.0, ss=6.6,
        accent=None, dash=False, align="center", title_color=INK, sub_color=MUTED, pad=0.07):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h, boxstyle="square,pad=0",
            facecolor=fc, edgecolor=ec, linewidth=lw,
            linestyle=(0, (2.2, 1.6)) if dash else "-",
        )
    )
    if accent:
        ax.plot([x, x + w], [y + h, y + h], color=accent, lw=1.7, solid_capstyle="butt")
    cx = x + w / 2 if align == "center" else x + pad
    ha = "center" if align == "center" else "left"
    if sub:
        ax.text(cx, y + h - 0.08, title, ha=ha, va="top", fontsize=ts, fontweight="bold", color=title_color)
        ax.text(cx, y + h - 0.29, sub, ha=ha, va="top", fontsize=ss, color=sub_color, linespacing=1.38)
    else:
        ax.text(cx, y + h / 2, title, ha=ha, va="center", fontsize=ts, fontweight="bold", color=title_color)


def arrow(ax, x1, y1, x2, y2, *, color=INK2, lw=0.65):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=7, lw=lw,
                                 color=color, shrinkA=0, shrinkB=0))


def fig_learning_loop():
    fig, ax = canvas(6.4, 1.62)
    stages = [
        ("导入", "视频库", "本地视频\n可检索索引"),
        ("定位", "证据工作台", "一句提问\n证据卡·回原片"),
        ("学会", "配套讲义·AI助教", "成书·闯关·计划\n同一证据贯穿"),
        ("复核", "实验报告", "冻结指标\n逐题明细与失败"),
    ]
    x0, w, gap = 0.08, 1.42, 0.21
    for i, (stage, page, desc) in enumerate(stages):
        x = x0 + i * (w + gap)
        hi = i == 2
        ax.text(x, 1.40, stage, fontsize=7.0, fontweight="bold", color=ACCENT if hi else MUTED, va="top")
        ax.plot([x, x + w - 0.08], [1.29, 1.29], color=ACCENT if hi else INK, lw=0.9 if hi else 0.7)
        ax.text(x, 1.18, page, fontsize=8.1, fontweight="bold", color=INK, va="top")
        ax.text(x, 0.93 if len(page) < 7 else 0.80, desc, fontsize=6.8, color=INK2, va="top", linespacing=1.35)
        if i < len(stages) - 1:
            arrow(ax, x + w - 0.02, 0.90, x + w + gap - 0.03, 0.90, color=RULE, lw=0.7)
    ax.set_ylim(0.55, 1.52)
    fig.savefig(OUT / "rep1_learning_loop.png", transparent=True, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def fig_architecture():
    fig, ax = canvas(6.4, 4.18)
    x_content, w_content = 0.74, 5.55
    ax.text(0.06, 3.94, "界面层", fontsize=7.2, fontweight="bold", va="top")
    box(ax, x_content, 3.62, w_content, 0.46, "视频库 · 证据工作台 · 配套讲义 · AI助教 · 实验报告", ts=7.4, fc=CREAM, ec=RULE)
    arrow(ax, 3.55, 3.62, 3.55, 3.38)

    ax.text(0.06, 3.28, "服务层", fontsize=7.2, fontweight="bold", va="top")
    sw = (w_content - 2 * 0.10) / 3
    svc = [
        ("索引与检索", "上传与队列\n双路提取·四模式检索", False),
        ("学习支持", "配套讲义·知识点闯关\n学习计划·五角色评议", True),
        ("评测与报告", "开发集校准·冻结测试\n逐题明细与失败样例", False),
    ]
    for i, (head, body, hi) in enumerate(svc):
        x = x_content + i * (sw + 0.10)
        box(ax, x, 2.61, sw, 0.70, head, body, ts=7.5, ss=6.2, fc="#FFFFFF", ec=ACCENT if hi else RULE,
            lw=0.8 if hi else 0.6, accent=ACCENT if hi else None)
    arrow(ax, 3.55, 2.61, 3.55, 2.37)

    ax.text(0.06, 2.00, "模型与\n数据层", fontsize=7.2, fontweight="bold", va="top", linespacing=1.2)
    data = [
        ("本地模型", "Whisper-small / RapidOCR\nBGE-small-zh", False),
        ("持久化", "SQLite六表·版本目录\n关键帧 / 向量 / 清单", False),
        ("外接API", "仅AI助教进阶题\n逐字依据校验", True),
    ]
    for i, (head, body, dash) in enumerate(data):
        x = x_content + i * (sw + 0.10)
        box(ax, x, 1.54, sw, 0.70, head, body, ts=7.5, ss=6.2, fc="#FFFFFF" if not dash else CREAM,
            ec=MUTED if dash else RULE, dash=dash, lw=0.65)
    ax.text(0.06, 0.78, "核心流程本地运行；只有AI助教每章过关后的进阶题按需调用外接API。", fontsize=6.6, color=MUTED)
    ax.set_ylim(0.68, 4.08)
    fig.savefig(OUT / "rep2_architecture.png", transparent=True, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def fig_pipeline():
    fig, ax = canvas(6.4, 2.62)
    y, h = 0.78, 1.47
    box(ax, 0.08, y, 1.06, h, "视频输入", "MP4\nH.264+AAC\n≤1GiB·≤60min", ts=7.2, ss=6.1, fc=CREAM, ec=RULE)
    box(ax, 1.36, y, 1.50, h, "双路证据", "语音：Whisper-small\n画面：2秒采样+RapidOCR\n主片18,925帧→14页", ts=7.2, ss=6.0, fc="#FFFFFF", ec=INK)
    box(ax, 3.08, y, 1.48, h, "统一时间轴与索引", "整数毫秒·左闭右开\n12秒窗·6秒步\nBGE-small-zh→512维", ts=6.9, ss=6.0, fc="#FFFFFF", ec=INK, accent=ACCENT)
    box(ax, 4.78, y, 1.53, h, "证据与学习", "证据卡·配套讲义\n知识点闯关·学习计划\n一键回到原片", ts=7.2, ss=6.0, fc=CREAM, ec=INK)
    for x1, x2 in ((1.16, 1.34), (2.88, 3.06), (4.58, 4.76)):
        arrow(ax, x1, 1.51, x2, 1.51)
    ax.text(3.2, 0.42, "ASR取句首，OCR取首见PTS；锚点用于命中，预播点=锚点前1秒。", ha="center", fontsize=6.4, color=MUTED)
    ax.set_ylim(0.32, 2.34)
    fig.savefig(OUT / "rep3_pipeline.png", transparent=True, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def fig_learning_flow():
    fig, ax = canvas(6.4, 3.9)
    box(ax, 0.28, 3.12, 5.84, 0.54, "证据来源：课件OCR页 · 老师ASR原话 · 关键帧", ts=7.2, fc=CREAM, ec=RULE)
    arrow(ax, 3.20, 3.12, 3.20, 2.82)
    box(ax, 0.28, 2.22, 5.84, 0.58, "配套讲义", "按课件页成章 · 原文不改写 · 关键帧内嵌 · 书末自测 · HTML/Word/Markdown", ts=7.3, ss=6.2, fc="#FFFFFF", ec=INK, accent=ACCENT)
    for x in (1.23, 3.20, 5.17):
        arrow(ax, 3.20, 2.22, x, 1.92)
    row = [
        ("知识点闯关", "2–4个知识点/章 → 基础题\n一次全对过关；进阶题校验依据"),
        ("学习计划", "章节→天数；按最忙一天判预算\n复盘计入总时长；288组零错判"),
        ("问一句·五角色评议", "弱证据给线索；无证据拒答\n检索/助教/核查/规划/评议"),
    ]
    for i, (head, body) in enumerate(row):
        box(ax, 0.28 + i * 1.98, 0.72, 1.86, 1.18, head, body, ts=6.9, ss=5.9, fc="#FFFFFF", ec=RULE,
            accent=ACCENT if i == 0 else None)
    ax.text(0.28, 0.30, "讲义、题目与计划共享同一套章节、原文与时间证据；每一步都能回到原片。", fontsize=6.4, color=MUTED)
    ax.set_ylim(0.18, 3.74)
    fig.savefig(OUT / "rep4_learning_flow.png", transparent=True, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def fig_frozen_results():
    fig, ax = plt.subplots(figsize=(5.9, 3.0), dpi=300)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    modes = [("关键词", "keyword"), ("仅语音", "asr"), ("仅画面", "ocr"), ("语音+画面", "fusion")]
    ys = list(range(len(modes)))[::-1]  # keyword at top, fusion at bottom
    for y, (label, key) in zip(ys, modes):
        m = metric(key)
        h1, h3 = m["hit_at_1"] * 100, m["hit_at_3"] * 100
        if key == "fusion":
            ax.axhspan(y - 0.31, y + 0.31, color=ACCENT_LIGHT, zorder=0)
        ax.plot([h1, h3], [y, y], color=ACCENT if key == "fusion" else RULE, lw=1.25, zorder=1)
        ax.scatter([h1], [y], s=46, color=INK, zorder=3)
        ax.scatter([h3], [y], s=46, facecolor=PAPER, edgecolor=INK, linewidth=1.0, zorder=3)
        ax.text(h1, y + 0.20, f"{h1:.1f}", ha="center", va="bottom", fontsize=7.2, color=INK)
        ax.text(h3, y + 0.20, f"{h3:.1f}", ha="center", va="bottom", fontsize=7.2, color=INK)
    ax.set_yticks(ys)
    ax.set_yticklabels([m[0] for m in modes], fontsize=7.9)
    ax.set_xlim(0, 103)
    ax.set_ylim(-0.55, 3.65)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.tick_params(axis="x", labelsize=7.1, length=2, colors=MUTED)
    ax.tick_params(axis="y", length=0, pad=6)
    ax.set_xlabel("命中率（%）", fontsize=7.3, labelpad=4)
    ax.grid(axis="x", color=RULE, alpha=0.5, linewidth=0.45)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.scatter([], [], s=34, color=INK, label="Hit@1")
    ax.scatter([], [], s=34, facecolor=PAPER, edgecolor=INK, linewidth=1.0, label="Hit@3")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.17), ncol=2, frameon=False, fontsize=7.4,
              handletextpad=0.35, columnspacing=1.3)
    fig.tight_layout(pad=0.10)
    fig.savefig(OUT / "rep5_frozen_results.png", transparent=True, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def fig_type_heatmap():
    fig, ax = plt.subplots(figsize=(5.9, 2.65), dpi=300)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    types = [("原词", "exact"), ("改述", "paraphrase"), ("仅画面", "screen"), ("两路上下文", "mixed")]
    modes = [("关键词", "keyword"), ("仅语音", "asr"), ("仅画面", "ocr"), ("语音+画面", "fusion")]
    data = np.array([[metric(m, g)["hit_at_1"] * 100 for _, g in types] for _, m in modes])
    cmap = LinearSegmentedColormap.from_list("paper_verm", ["#F3EEE4", "#E7D2C4", "#C67962", "#A6402B"])
    im = ax.imshow(data, cmap=cmap, vmin=50, vmax=100, aspect="auto")
    ax.set_xticks(range(len(types)))
    ax.set_xticklabels([t[0] for t in types], fontsize=7.4)
    ax.set_yticks(range(len(modes)))
    ax.set_yticklabels([m[0] for m in modes], fontsize=7.6)
    ax.tick_params(length=0)
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=7.8,
                    color="#FFFFFF" if v >= 85 else INK, fontweight="bold")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(types), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(modes), 1), minor=True)
    ax.grid(which="minor", color=PAPER, linewidth=1.6)
    ax.tick_params(which="minor", bottom=False, left=False)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.03)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=6.3, colors=MUTED, length=1.5)
    cb.set_ticks([50, 60, 70, 80, 90, 100])
    cb.set_label("Hit@1（%）", fontsize=6.6, color=MUTED)
    fig.tight_layout(pad=0.10)
    fig.savefig(OUT / "rep6_type_heatmap.png", transparent=True, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


if __name__ == "__main__":
    fig_learning_loop()
    fig_architecture()
    fig_pipeline()
    fig_learning_flow()
    fig_frozen_results()
    fig_type_heatmap()
    print("written report figures")
