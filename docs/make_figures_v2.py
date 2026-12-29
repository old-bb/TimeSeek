# -*- coding: utf-8 -*-
"""Black-and-white figures for the rewritten project document (v2).

Run: python docs/make_figures_v2.py
Outputs: docs/figures_v2/*.png
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures_v2"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

INK = "#1a1a1a"
GRAY = "#555555"
LIGHT = "#e8e8e8"
MID = "#bdbdbd"
summary = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))
cal = json.loads((ROOT / "reports" / "calibration.json").read_text(encoding="utf-8"))
modes = ["keyword", "asr", "ocr", "fusion"]
MODE_CN = {"keyword": "关键词 keyword", "asr": "仅语音 asr", "ocr": "仅画面 ocr", "fusion": "语音+画面 fusion"}
TYPES = ("exact", "paraphrase", "screen", "mixed")
TYPE_CN = {"exact": "原词 exact", "paraphrase": "改述 paraphrase", "screen": "仅画面 screen", "mixed": "两路上下文 mixed"}


def metric(m, g):
    return next(x for x in summary["metrics"] if x["mode"] == m and x["group"] == g)


# ------------------------------------------------------------------ fig1 architecture
def architecture():
    fig, ax = plt.subplots(figsize=(13.0, 6.6), dpi=170)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 50)
    ax.axis("off")

    def box(x, y, w, h, title, sub="", fc="#ffffff", ec=INK, fs=9.5, tfs=11.5, lw=1.2):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8", fc=fc, ec=ec, lw=lw))
        if sub:
            ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=tfs, weight="bold", color=INK)
            ax.text(x + w / 2, y + h * 0.27, sub, ha="center", va="center", fontsize=fs, color=GRAY, linespacing=1.5)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=tfs, weight="bold", color=INK)

    def arrow(x1, y1, x2, y2, color=INK, ls="-", lw=1.3, style="-|>"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=13, lw=lw, color=color, linestyle=ls, shrinkA=1, shrinkB=1))

    box(1.5, 27, 20.5, 15, "Vue 3 前端（5 页）", "视频库 · 工作台 · 实验报告\n配套讲义 · AI 助教 · 同源托管", fc="#ffffff")
    ax.text(11.75, 45.4, "HTTP /api（JSON · Range）", ha="center", fontsize=8.8, color=GRAY)

    ax.add_patch(FancyBboxPatch((25, 9), 73.5, 35, boxstyle="round,pad=0.3,rounding_size=1.1", fc="#fafafa", ec="#888888", lw=1.1, ls="--"))
    ax.text(26.6, 41.9, "FastAPI 单进程（127.0.0.1:8000）· 11 契约 + 4 扩展接口", fontsize=10.2, weight="bold", color=INK)

    box(27, 29, 15, 9.2, "上传 / 去重", "SHA-256 · cache_hit\n失败重试 · 大小/时长校验", fc="#ffffff", tfs=10.5, fs=7.7)
    box(44.5, 29, 14.5, 9.2, "单 worker 队列", "queued → processing\n→ ready / failed", fc="#ffffff", tfs=10.5, fs=7.7)
    box(61.5, 28, 35.5, 11.2, "处理管线 pipeline（逐阶段落盘 · 断点续跑）", "probe → ASR → OCR → index（对齐 / 向量 / 窗口）\n失败保留 checkpoint；rev 原子发布", fc="#f1f1f1", tfs=10.2, fs=8.5)

    box(27, 13.2, 21.5, 11.0, "SQLite 6 表 + 版本目录", "videos · jobs · revisions\nunits · frames · windows\nasr/ocr/frames/vectors/manifest", fc="#ffffff", tfs=10.5, fs=7.7)
    box(50.5, 13.2, 22.5, 11.0, "本地模型 models/（离线）", "Whisper-small（ASR）\nRapidOCR（画面文字）\nBGE-small-zh（512 维向量）", fc="#ffffff", tfs=10.5, fs=8.3)
    box(75, 13.2, 22, 11.0, "SearchService", "网页与评测共用\nkeyword / asr / ocr / fusion\n证据卡 + 锚点 + 预播点", fc="#f1f1f1", tfs=10.5, fs=8.2)

    arrow(22.3, 34.5, 26.8, 33.7)
    arrow(42.2, 33.6, 44.3, 33.6)
    arrow(59.2, 33.6, 61.3, 33.6)
    arrow(38.0, 28.8, 37.0, 24.4, color=GRAY)
    arrow(55.0, 28.0, 60.5, 24.4, color=GRAY)
    arrow(84.0, 28.0, 85.0, 24.4, color=GRAY)
    arrow(88.0, 24.3, 88.0, 27.8, color=GRAY, ls="--")
    ax.text(89.0, 25.8, "在线调用", fontsize=7.2, color=GRAY)

    ax.text(50, 5.7, "统一时间口径：整数毫秒、区间左闭右开；所有接口、数据表、评测共用同一条 SearchService。", ha="center", fontsize=9.3, color=INK)
    ax.text(50, 3.2, "核心离线：模型仅从 models/ 加载；重启后复用 active_rev 索引；弱证据只供核对。", ha="center", fontsize=9.3, color=GRAY)
    ax.text(50, 1.1, "AI 助教仅选做拓展题调用外接 API（需网络与本地 Key）；基础题、问答、计划仍为本地规则。", ha="center", fontsize=9.1, color=GRAY)
    fig.savefig(FIG / "fig1_architecture.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ fig2 data flow
def dataflow():
    fig, ax = plt.subplots(figsize=(13.2, 5.8), dpi=170)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 44)
    ax.axis("off")

    def box(x, y, w, h, title, lines, fc="#ffffff", tfs=11.5, fs=8.6):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8", fc=fc, ec=INK, lw=1.2))
        ax.text(x + w / 2, y + h - 3.1, title, ha="center", va="center", fontsize=tfs, weight="bold", color=INK)
        for i, line in enumerate(lines):
            ax.text(x + w / 2, y + h - 7.4 - i * 3.35, line, ha="center", va="center", fontsize=fs, color=GRAY if i else INK, linespacing=1.45)

    def arrow(x1, x2, y=27.5):
        ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>", mutation_scale=15, lw=1.6, color=INK))

    box(1.5, 15.0, 16.5, 27.0, "L0 原始输入", ["MP4（H.264 + AAC）", "≤ 1 GiB / ≤ 60 分钟", "SHA-256 文件去重", "", "4 段自制样片", "+ 1 段公开课节选"])
    box(22.0, 15.0, 26.5, 27.0, "L1 双路证据提取", ["语音：faster-whisper-small", "zh · CPU int8 · beam 3 · VAD", "5 / 203 / 170 / 257 句（aN）", "画面：2 s 采样 + RapidOCR", "判页 0.04 / 10 s 强制 / 置信 0.55", "4 / 14 / 14 / 25 页（oN）"], fs=8.4)
    box(52.0, 15.0, 23.0, 27.0, "L2 单元、窗口与向量", ["aN / oN 统一为整数毫秒", "滑窗 12 s / 步长 6 s", "14 / 126 / 89 / 99 窗", "BGE-small-zh-v1.5 · 512 维", "384 token / 重叠 32 · L2 归一化"])
    box(78.5, 15.0, 20.0, 27.0, "L3 检索与证据", ["四模式：keyword / asr /", "ocr / fusion（0.8 强 + 0.2 弱）", "阈值 → ok / weak / empty", "证据卡：时间窗、锚点、", "原话/画面原文、关键帧"], fs=8.4)
    arrow(18.2, 22.0)
    arrow(48.7, 52.0)
    arrow(75.2, 78.3)

    ax.text(50, 8.0, "数值顺序：demo / lecture_main / blind_test / 真实公开课节选（new_demo 另为 7 句、3 页、6 窗，不计入实验）。", ha="center", fontsize=8.4, color=GRAY)
    ax.text(50, 3.6, "统一时间轴：ASR 取语句首；OCR 取首见页面的实测 PTS；锚点用于命中判断，seek = max(0, anchor − 1000 ms) 用于预播。", ha="center", fontsize=8.9, color=INK)
    fig.savefig(FIG / "fig2_dataflow.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ fig3 calibration
def calibration_curve():
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.0), dpi=170)
    for ax, m, title in zip(axes, ("fusion", "ocr"), ("（a）fusion", "（b）ocr")):
        info = cal["modes"][m]
        cands = info["candidates"]
        ts = [c["threshold"] for c in cands]
        obj = [c["objective"] * 100 for c in cands]
        pos = [c["positive_ok"] * 100 for c in cands]
        neg = [c["negative_ok"] * 100 for c in cands]
        ax.plot(ts, obj, "-", lw=2.0, color=INK, marker="o", ms=2.4, label="目标值（两者均值）")
        ax.plot(ts, pos, "--", lw=1.3, color="#777777", label="正例通过率")
        ax.plot(ts, neg, ":", lw=1.6, color="#444444", label="无答案拦截率")
        t = info["threshold"]
        ax.axvline(t, color="#999999", lw=1.0, ls="--")
        ax.text(t, 3, f" 选定 {t:.3f}", color=INK, fontsize=8.2, rotation=90, va="bottom")
        ax.set_xlabel("阈值", fontsize=9.6)
        ax.set_ylabel("比例（%）", fontsize=9.4)
        ax.set_ylim(0, 105)
        ax.set_title(title, fontsize=11.2, color=INK, loc="left")
        ax.grid(alpha=0.18)
        ax.spines[["top", "right"]].set_visible(False)
        if m == "fusion":
            ax.legend(fontsize=7.8, frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG / "fig3_calibration.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ fig4 hit bars
def hit_bars():
    fig, ax = plt.subplots(figsize=(8.6, 4.2), dpi=170)
    x = range(len(modes))
    w = 0.34
    h1 = [metric(m, "all")["hit_at_1"] * 100 for m in modes]
    h3 = [metric(m, "all")["hit_at_3"] * 100 for m in modes]
    b1 = ax.bar([i - w / 2 for i in x], h1, width=w, color="#333333", label="Hit@1")
    b3 = ax.bar([i + w / 2 for i in x], h3, width=w, color="#ffffff", edgecolor="#333333", hatch="////", label="Hit@3")
    for bars in (b1, b3):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"{b.get_height():.1f}", ha="center", va="bottom", fontsize=9.2, color=INK)
    ax.set_xticks(list(x))
    ax.set_xticklabels([MODE_CN[m] for m in modes], fontsize=9.8)
    ax.set_ylim(0, 112)
    ax.set_ylabel("正例命中率（%，n=24）", fontsize=9.8)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(FIG / "fig4_hit_bars.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ fig5 heatmap
def heatmap():
    import numpy as np

    data = np.array([[metric(m, t)["hit_at_1"] * 100 for t in TYPES] for m in modes])
    fig, ax = plt.subplots(figsize=(8.2, 4.2), dpi=170)
    im = ax.imshow(data, cmap="Greys", vmin=0, vmax=110, aspect="auto")
    ax.set_xticks(range(len(TYPES)))
    ax.set_xticklabels([TYPE_CN[t] for t in TYPES], fontsize=9.2)
    ax.set_yticks(range(len(modes)))
    ax.set_yticklabels([MODE_CN[m] for m in modes], fontsize=9.4)
    for i in range(len(modes)):
        for j in range(len(TYPES)):
            v = data[i, j]
            ax.text(j, i, f"{v:.1f}%", ha="center", va="center", fontsize=11, weight="bold", color="white" if v >= 70 else INK)
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("Hit@1（%）", fontsize=8.8)
    cb.ax.tick_params(labelsize=8)
    ax.set_xlabel("题型（每题型 6 题）", fontsize=9.2)
    fig.tight_layout()
    fig.savefig(FIG / "fig5_type_heatmap.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    dataflow()
    calibration_curve()
    hit_bars()
    heatmap()
    print("figures written to", FIG)
    for f in sorted(FIG.glob("*.png")):
        print(" ", f.name, f.stat().st_size)
