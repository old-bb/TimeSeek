# -*- coding: utf-8 -*-
"""Generate report/PPT figures from the real frozen-test report (matplotlib, CJK font).

Run:  python docs/make_figures.py
Outputs: docs/figures/*.png
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

MODE_CN = {"keyword": "关键词 keyword", "asr": "仅语音 asr", "ocr": "仅画面 ocr", "fusion": "语音+画面 fusion"}
MODE_COLOR = {"keyword": "#64748b", "asr": "#0ea5e9", "ocr": "#f59e0b", "fusion": "#4f46e5"}
TYPES = ("exact", "paraphrase", "screen", "mixed")
TYPE_CN = {"exact": "原词", "paraphrase": "改述", "screen": "仅画面", "mixed": "两路上下文"}

summary = json.loads((ROOT / "reports" / "test_frozen_v1" / "summary.json").read_text(encoding="utf-8"))
cal = json.loads((ROOT / "reports" / "calibration.json").read_text(encoding="utf-8"))
modes = ["keyword", "asr", "ocr", "fusion"]


def metric(m, g):
    return next(x for x in summary["metrics"] if x["mode"] == m and x["group"] == g)


# ---------------------------------------------------------------- fig 1: architecture
def architecture():
    fig, ax = plt.subplots(figsize=(13.2, 6.6), dpi=160)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 50)
    ax.axis("off")

    def box(x, y, w, h, title, sub="", fc="#eef2ff", ec="#4f46e5", fs=11.5, tfs=12.5):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.2", fc=fc, ec=ec, lw=1.6)
        ax.add_patch(p)
        if sub:
            ax.text(x + w / 2, y + h * 0.62, title, ha="center", va="center", fontsize=tfs, weight="bold", color="#1e1b4b")
            ax.text(x + w / 2, y + h * 0.27, sub, ha="center", va="center", fontsize=fs - 1, color="#475569")
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=tfs, weight="bold", color="#1e1b4b")

    def arrow(x1, y1, x2, y2, color="#4f46e5", style="-|>", lw=1.8, ls="-"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=15, lw=lw, color=color, linestyle=ls, shrinkA=2, shrinkB=2))

    ax.text(50, 47.6, "TimeSeek 系统架构：本地、单进程、可追溯", ha="center", fontsize=17, weight="bold", color="#1e1b4b")

    # frontend
    box(1.5, 29, 18.5, 12, "Vue 3 前端", "视频库 · 工作台 · 实验页", fc="#eef2ff", ec="#4f46e5", tfs=12.5, fs=10.2)
    ax.text(10.75, 26.5, "原生 <video> + Range", ha="center", fontsize=8.6, color="#64748b")
    ax.text(10.75, 42.6, "HTTP /api（JSON · Range）", ha="center", fontsize=9.0, color="#4f46e5")
    # FastAPI shell
    rect = FancyBboxPatch((22, 12), 76, 28, boxstyle="round,pad=0.4,rounding_size=1.6", fc="#f8fafc", ec="#94a3b8", lw=1.5, ls="--")
    ax.add_patch(rect)
    ax.text(23.8, 37.6, "FastAPI 单进程（127.0.0.1:8000）", fontsize=11, weight="bold", color="#334155")

    box(24.5, 27.5, 15, 7.2, "上传 / 去重", "SHA-256 · 缓存 · 重试", fc="#ffffff", tfs=11.5)
    box(42.5, 27.5, 15, 7.2, "任务队列", "单 worker · 状态机", fc="#ffffff", tfs=11.5)
    box(60.5, 26.3, 35.5, 9.6, "处理管线 pipeline（按阶段落盘、断点续跑）",
        "probe → ASR 语音 → OCR 画面 → index 对齐 / 向量 / 窗口", fc="#eef2ff", tfs=11.5, fs=9.2)
    # arrows top
    arrow(20.0, 35.5, 24.3, 32.0)
    arrow(39.7, 31.1, 42.3, 31.1)
    arrow(57.7, 31.1, 60.3, 31.1)

    # storage / models row
    box(24.5, 14.4, 19.5, 8.4, "SQLite + 版本目录", "videos · jobs · units · frames · windows", fc="#ecfdf5", ec="#059669", tfs=11, fs=7.8)
    box(47, 14.4, 19.5, 8.4, "本地模型 models/", "Whisper-small · RapidOCR · BGE-small-zh", fc="#fff7ed", ec="#d97706", tfs=11, fs=7.6)
    box(69.5, 14.4, 26.5, 8.4, "SearchService（在线与评测共用）", "keyword / asr / ocr / fusion → 证据 + 锚点 + 预播点", fc="#eef2ff", ec="#4f46e5", tfs=11, fs=8.2)
    arrow(78, 26.0, 80.5, 23.0)
    arrow(86.5, 22.9, 78.0, 32.3, color="#94a3b8", ls="--")
    arrow(44.2, 27.3, 35.5, 23.0, color="#94a3b8")
    arrow(65.5, 26.1, 57.5, 23.0, color="#94a3b8")
    ax.text(12.0, 20.2, "响应回前端：证据卡 / 时间轴 / 实验表", ha="center", fontsize=8.8, color="#64748b")

    # bottom notes
    ax.text(50, 8.1, "统一时间口径：整数毫秒、区间左闭右开；所有接口、表、评测共用同一条 SearchService。",
            ha="center", fontsize=10.2, color="#334155")
    ax.text(50, 4.5, "离线运行：模型只从 models/ 本地加载；不调用外部 API；重启后已建索引直接复用（active_rev）。",
            ha="center", fontsize=10.2, color="#334155")
    ax.text(50, 1.2, "证据可追溯：命中 = 时间窗 + 主证据单元（原话 / 画面原文）+ 关键帧 + 锚点 + 预播点；弱证据只供浏览。",
            ha="center", fontsize=10.2, color="#334155")
    fig.savefig(FIG / "fig_architecture.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- fig 2: Hit@1/Hit@3
def hit_bars():
    fig, ax = plt.subplots(figsize=(9.2, 4.9), dpi=160)
    x = range(len(modes))
    w = 0.36
    h1 = [metric(m, "all")["hit_at_1"] * 100 for m in modes]
    h3 = [metric(m, "all")["hit_at_3"] * 100 for m in modes]
    b1 = ax.bar([i - w / 2 for i in x], h1, width=w, color="#4f46e5", label="Hit@1")
    b3 = ax.bar([i + w / 2 for i in x], h3, width=w, color="#a5b4fc", label="Hit@3")
    for bars in (b1, b3):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"{b.get_height():.1f}%", ha="center", va="bottom", fontsize=10, weight="bold", color="#1e1b4b")
    ax.set_xticks(list(x))
    ax.set_xticklabels([MODE_CN[m] for m in modes], fontsize=10.5)
    ax.set_ylim(0, 112)
    ax.set_ylabel("正例命中率（%，n=24）", fontsize=10.5)
    ax.set_title("冻结测试集：四种检索模式 Hit@1 / Hit@3（真实运行结果）", fontsize=13.5, weight="bold", color="#1e1b4b", pad=12)
    ax.legend(loc="lower right", frameon=False, fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout(rect=[0, 0.06, 1, 1])
    fig.text(0.01, 0.012, "注：无答案 6 题单独统计误报率（四模式均为 0%）；Hit@3 统计 top-3 任一锚点落入标注区间。",
             fontsize=8.4, color="#64748b")
    fig.savefig(FIG / "fig_hit_bars.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- fig 3: per-type heatmap
def heatmap():
    import numpy as np

    data = np.array([[metric(m, t)["hit_at_1"] * 100 for t in TYPES] for m in modes])
    fig, ax = plt.subplots(figsize=(8.4, 4.5), dpi=160)
    im = ax.imshow(data, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(TYPES)))
    ax.set_xticklabels([f"{TYPE_CN[t]}\n({t})" for t in TYPES], fontsize=10.5)
    ax.set_yticks(range(len(modes)))
    ax.set_yticklabels([MODE_CN[m] for m in modes], fontsize=10.5)
    for i in range(len(modes)):
        for j in range(len(TYPES)):
            v = data[i, j]
            ax.text(j, i, f"{v:.1f}%", ha="center", va="center", fontsize=12, weight="bold", color="white" if v > 60 else "#0f172a")
    ax.set_title("冻结测试集：各题型 Hit@1（每题型 6 题）", fontsize=13.5, weight="bold", color="#1e1b4b", pad=12)
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, label="Hit@1（%）")
    ax.set_xlabel("题型（exact 原词 / paraphrase 改述 / screen 仅画面 / mixed 两路上下文）", fontsize=9.5)
    fig.tight_layout()
    fig.savefig(FIG / "fig_type_heatmap.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- fig 4: calibration
def calibration_curve():
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.4), dpi=160)
    for ax, m in zip(axes, ("fusion", "ocr")):
        info = cal["modes"][m]
        cands = info["candidates"]
        ts = [c["threshold"] for c in cands]
        obj = [c["objective"] * 100 for c in cands]
        pos = [c["positive_ok"] * 100 for c in cands]
        neg = [c["negative_ok"] * 100 for c in cands]
        ax.plot(ts, obj, "-o", ms=3, lw=1.8, color="#4f46e5", label="目标值（两者均值）")
        ax.plot(ts, pos, "--", lw=1.2, color="#0ea5e9", label="正例通过率")
        ax.plot(ts, neg, ":", lw=1.4, color="#059669", label="无答案拦截率")
        ax.axvline(info["threshold"], color="#f59e0b", lw=1.4, ls="--")
        ax.text(info["threshold"], 4, f" 选定 {info['threshold']:.3f}", color="#b45309", fontsize=8.8, rotation=90, va="bottom")
        ax.set_xlabel("阈值", fontsize=10)
        ax.set_ylabel("%", fontsize=10)
        ax.set_ylim(0, 105)
        ax.set_title(("fusion" if m == "fusion" else "ocr") + " 的开发集阈值校准（dev 24 题）", fontsize=12, weight="bold", color="#1e1b4b")
        ax.grid(alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
        if m == "fusion":
            ax.legend(fontsize=8.5, frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG / "fig_calibration.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- fig 5: latency
def latency():
    fig, ax = plt.subplots(figsize=(8.6, 4.2), dpi=160)
    med = [metric(m, "all")["median_ms"] for m in modes]
    p95 = [metric(m, "all")["p95_ms"] for m in modes]
    x = range(len(modes))
    w = 0.36
    b1 = ax.bar([i - w / 2 for i in x], med, width=w, color="#4f46e5", label="中位数")
    b2 = ax.bar([i + w / 2 for i in x], p95, width=w, color="#c7d2fe", label="P95")
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{b.get_height():.1f}", ha="center", va="bottom", fontsize=9.5, color="#1e1b4b")
    ax.set_xticks(list(x))
    ax.set_xticklabels([MODE_CN[m] for m in modes], fontsize=10.2)
    ax.set_ylabel("服务端检索耗时（ms，预热后）", fontsize=10.2)
    ax.set_title("冻结测试：检索延迟（每题 3 次取中位；预热不计）", fontsize=13, weight="bold", color="#1e1b4b", pad=10)
    ax.legend(frameon=False, fontsize=9.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.set_ylim(0, max(p95) * 1.22)
    fig.tight_layout(rect=[0, 0.08, 1, 1])
    fig.text(0.01, 0.012, "注：keyword 不加载向量模型（约 6ms）；语义三模式约 36–41ms。服务冷启动后首次检索含 BGE 加载约 5–13s。",
             fontsize=8.2, color="#64748b")
    fig.savefig(FIG / "fig_latency.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    hit_bars()
    heatmap()
    calibration_curve()
    latency()
    print("figures written to", FIG)
    for f in sorted(FIG.glob("*.png")):
        print(" ", f.name, f.stat().st_size)
