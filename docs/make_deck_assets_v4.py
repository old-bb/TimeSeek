# -*- coding: utf-8 -*-
"""Build visual assets for the v4 presentation (waveform, UI crops, mode tiles)."""
from __future__ import annotations

from pathlib import Path

import av
import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "figures_v3"
OUT.mkdir(parents=True, exist_ok=True)
SHOT = ROOT / "web" / "screenshots"
AN = ROOT.parent / "_analysis"
FONT_SERIF = r"C:\Windows\Fonts\Source Han Serif SC Heavy (TrueType).ttf"
FONT_SANS = r"C:\Windows\Fonts\Noto Sans SC (TrueType).otf"
FONT_SANS_B = r"C:\Windows\Fonts\Noto Sans SC Bold (TrueType).otf"
PAPER = (248, 244, 235)
INK = (30, 27, 23)
ACCENT = (180, 68, 43)
GOLD = (198, 160, 96)

plt.rcParams["font.sans-serif"] = ["Noto Sans SC", "Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def crop(src: Path, dst: str, box: tuple[int, int, int, int], size: tuple[int, int] | None = None):
    im = Image.open(src).convert("RGB").crop(box)
    if size:
        im = im.resize(size, Image.LANCZOS)
    im.save(OUT / dst)
    return OUT / dst


def load_audio() -> tuple[np.ndarray, int]:
    container = av.open(str(ROOT / "samples" / "local" / "demo.mp4"))
    stream = container.streams.audio[0]
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    for frame in container.decode(stream):
        for out in resampler.resample(frame):
            chunks.append(out.to_ndarray().reshape(-1))
    for out in resampler.resample(None):
        chunks.append(out.to_ndarray().reshape(-1))
    data = np.concatenate(chunks).astype(np.float32) / 32768.0
    return data, 16000


def waveform(ax, x: np.ndarray, sr: int, *, color=INK, accent=ACCENT, window=(42, 54), alpha_band=0.18, lw=0.55):
    t = np.arange(len(x)) / sr
    step = max(1, len(x) // 3600)
    tt = t[::step]
    xx = x[::step]
    ax.axvspan(*window, color=accent, alpha=alpha_band, lw=0)
    ax.plot(tt, xx, color=color, lw=lw)
    ax.vlines(window[0], -0.95, 0.95, color=accent, lw=1.3)
    ax.vlines(window[1], -0.95, 0.95, color=accent, lw=0.9, alpha=0.6)
    ax.set_xlim(0, t[-1])
    ax.set_ylim(-1.0, 1.0)
    ax.axis("off")


def main():
    audio, sr = load_audio()
    # dark waveform for the dual-channel panel
    fig, ax = plt.subplots(figsize=(6.15, 1.95), dpi=260)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    waveform(ax, audio, sr, color="#F5EEDD", accent="#C99A58", alpha_band=0.23)
    ax.text(42.7, 0.92, "窗口 00:42–00:54", color="#E7C78D", fontsize=8.6, va="top")
    ax.text(0.2, -0.93, "00:00", color="#CFC3AF", fontsize=7.4, va="bottom")
    ax.text(89.6, -0.93, "01:30", color="#CFC3AF", fontsize=7.4, va="bottom", ha="right")
    fig.subplots_adjust(0, 0.12, 1, 0.96)
    fig.savefig(OUT / "wave_dark.png", transparent=True, pad_inches=0.03)
    plt.close(fig)

    # 16:9 mode tile: ASR waveform on paper
    fig, ax = plt.subplots(figsize=(4.0, 2.25), dpi=260)
    fig.patch.set_facecolor("#F8F4EB")
    ax.set_facecolor("#F8F4EB")
    waveform(ax, audio, sr, color="#2A261F", accent="#B4442B", alpha_band=0.16, lw=0.45)
    ax.text(42.8, 0.88, "00:42–00:54", color="#B4442B", fontsize=8.0, va="top")
    fig.subplots_adjust(0.04, 0.06, 0.98, 0.98)
    fig.savefig(OUT / "mode_asr.png", facecolor="#F8F4EB")
    plt.close(fig)

    # copied slide / frame assets
    crop(ROOT / "_work/media/slides/demo/slide_02.png", "demo_slide_02.png", (0, 0, 1280, 720))
    crop(ROOT / "_work/media/slides/demo/slide_03.png", "demo_slide_03.png", (0, 0, 1280, 720))
    crop(ROOT / "_work/media/slides/blind_test/slide_05.png", "blind_slide_05.png", (0, 0, 1280, 720), (1200, 675))
    crop(
        ROOT / "data/videos/b621384b-2fbf-4e6c-98f5-60eea8edbb32/r1/frames/f14.jpg",
        "real_frame_f14.jpg",
        (0, 0, 960, 720),
        (1200, 900),
    )
    crop(SHOT / "real-handout.png", "handout_cover.png", (250, 130, 1120, 700), (1200, 786))
    crop(SHOT / "real-watch-seek.png", "ev_card_crop.png", (833, 470, 1340, 768), (1200, 704))
    crop(AN / "practice-01-map.png", "ui_map.png", (0, 0, 1366, 768), (1366, 768))
    crop(AN / "practice-02-intro.png", "ui_intro.png", (0, 0, 1366, 768), (1366, 768))
    crop(AN / "practice-03-quiz.png", "ui_quiz_tile.png", (0, 0, 1366, 690), (1200, 675))
    crop(SHOT / "real-handout-full.png", "ui_handout_tile.png", (0, 760, 1366, 1528), (1366, 768))
    crop(SHOT / "real-experiments-full.png", "ui_experiments_tile.png", (0, 0, 1366, 768), (1366, 768))
    crop(ROOT / "data/videos/b621384b-2fbf-4e6c-98f5-60eea8edbb32/r1/frames/f14.jpg",
         "real_frame_16x9.jpg", (0, 90, 960, 630), (1200, 675))

    # mode tile: OCR page (16:9)
    im = Image.open(OUT / "demo_slide_03.png").convert("RGB").resize((1200, 675), Image.LANCZOS)
    im.save(OUT / "mode_ocr.png")

    # mode tile: keyword typographic card
    im = Image.new("RGB", (1200, 675), PAPER)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1200, 675), outline=(222, 211, 192), width=3)
    f = ImageFont.truetype(FONT_SERIF, 122)
    d.text((185, 165), "Early", font=f, fill=INK)
    d.text((185, 285), "Stopping", font=f, fill=INK)
    d.line((190, 478, 1020, 478), fill=ACCENT, width=7)
    d.text((190, 520), "字面重合，无需模型", font=ImageFont.truetype(FONT_SANS, 38), fill=(110, 101, 88))
    im.save(OUT / "mode_keyword.png")

    # mode tile: evidence card (fusion)
    shot = Image.open(SHOT / "real-watch-seek.png").convert("RGB").resize((1200, 675), Image.LANCZOS)
    shot.save(OUT / "mode_fusion.png")

    print("written deck assets")


if __name__ == "__main__":
    main()
