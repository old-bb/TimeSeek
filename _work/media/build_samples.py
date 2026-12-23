#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TimeSeek 自制教学样片一键重建脚本。

用法（在 TimeSeek 项目根目录或任意目录均可）：
    D:\\TimeSeek_venv\\Scripts\\python.exe _work/media/build_samples.py
    D:\\TimeSeek_venv\\Scripts\\python.exe _work/media/build_samples.py --only demo
    D:\\TimeSeek_venv\\Scripts\\python.exe _work/media/build_samples.py --only demo,blind_test
    D:\\TimeSeek_venv\\Scripts\\python.exe _work/media/build_samples.py --only new_demo --force-tts

流程：读取 _work/media/scripts.json
      -> 用 Pillow 生成每页 1280x720 幻灯片 PNG（_work/media/slides/<video>/）
      -> 每页用 edge-tts 合成中文口播，按 (voice, rate, pitch, text) 哈希缓存到 _work/media/audio/
      -> 按实际合成时长计算页起止（demo 固定 20/45/65/90s），拼接 48k 单声道 PCM
      -> PyAV 逐帧编码 H.264 (yuv420p, 25fps)，ffmpeg 混入 AAC 音轨并 +faststart
      -> 用 PyAV 回读实测时长/编码/像素格式，写 samples/manifest.json（保留未重建视频的条目）

设计约束：
  * 重跑幂等：已有音频缓存时不再联网；幻灯片、音轨、视频按内容重新生成。
  * demo 精确 90.0 秒：固定页长 20000/45000/65000/90000 ms；口播在每页开始后 300 ms 起播，
    其余补静音，页边界严格落在 20/45/65/90 s。
  * 其他视频：页长 = 300ms 起播留白 + 实际口播时长 + 约 1.0–1.3s 尾部停顿，
    向上取整到 40ms（25fps 一帧）；页起止完全由实际合成音频时长决定，并写入 manifest。
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
import wave
import warnings
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore", category=DeprecationWarning)

import numpy as np
from PIL import Image, ImageDraw, ImageFont

MEDIA_DIR = Path(__file__).resolve().parent
ROOT = MEDIA_DIR.parents[1]
AUDIO_DIR = MEDIA_DIR / "audio"
SLIDES_DIR = MEDIA_DIR / "slides"
BUILD_DIR = MEDIA_DIR / "build"
QA_DIR = MEDIA_DIR / "qa"
SAMPLES_DIR = ROOT / "samples"
LOCAL_DIR = SAMPLES_DIR / "local"
MANIFEST_PATH = SAMPLES_DIR / "manifest.json"
SCRIPTS_PATH = MEDIA_DIR / "scripts.json"
CACHE_PATH = AUDIO_DIR / "cache.json"
LOG_PATH = BUILD_DIR / "build.log"

SAMPLE_RATE = 48000
FPS = 25
FRAME_SAMPLES = SAMPLE_RATE // FPS  # 1920 samples = 40 ms
FRAME_MS = 1000 // FPS

FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

VIDEO_ORDER = ["demo", "lecture_main", "blind_test", "new_demo"]

PALETTE = {
    "bg": "#FFFFFF",
    "ink": "#14213D",
    "muted": "#55647C",
    "accent": "#1D3FA8",
    "accent_soft": "#EDF3FF",
    "accent_line": "#B8CCF7",
    "warm": "#9A3412",
    "warm_soft": "#FFF4E8",
    "warm_line": "#F0CCAB",
    "rule": "#D9E0EC",
    "footer": "#5B697E",
    "white": "#FFFFFF",
}

# 视频级别的硬性/推荐检查阈值（毫秒）
CHECKS = {
    "demo": {"exact_ms": 90000, "slides": 4, "bounds": [0, 20000, 45000, 65000, 90000]},
    "lecture_main": {"hard_min": 600000, "recommended": (660000, 780000), "slides": 14, "narration": (40000, 60000)},
    "blind_test": {"hard_min": 480000, "hard_max": 600000, "recommended": (510000, 570000), "slides": (12, 14)},
    "new_demo": {"hard_min": 30000, "hard_max": 40000, "recommended": (30000, 40000), "slides": (2, 3)},
}


# --------------------------------------------------------------------------------------
# 基础工具
# --------------------------------------------------------------------------------------
def log(msg: str) -> None:
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


def die(msg: str) -> "None":
    log("ERROR: " + msg)
    raise SystemExit(2)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ffmpeg_exe() -> str:
    import imageio_ffmpeg

    exe = imageio_ffmpeg.get_ffmpeg_exe()
    if not Path(exe).exists():
        # 兜底：直接找 imageio-ffmpeg 自带的二进制
        cand = list(Path(imageio_ffmpeg.__file__).parent.glob("binaries/ffmpeg*.exe"))
        if cand:
            return str(cand[0])
        die(f"找不到 ffmpeg：{exe}")
    return exe


def run(cmd: list[str], *, binary: bool = False, what: str = "ffmpeg") -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=not binary)
    if proc.returncode != 0:
        err = proc.stderr if binary else (proc.stderr or "")
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace")
        die(f"{what} 失败（exit {proc.returncode}）：{' '.join(map(str, cmd))}\n{err[-2000:]}")
    return proc


# --------------------------------------------------------------------------------------
# 幻灯片渲染
# --------------------------------------------------------------------------------------
FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if kind == "bold" else FONT_REGULAR
    key = (path, size)
    if key not in FONT_CACHE:
        if not Path(path).exists():
            die(f"字体不存在：{path}")
        FONT_CACHE[key] = ImageFont.truetype(path, size=size)
    return FONT_CACHE[key]


_MEASURE_IMG = Image.new("RGB", (16, 16))
_MEASURE_DRAW = ImageDraw.Draw(_MEASURE_IMG)
_ASCII_ATOM = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-+^/()=<>*'\"%")
_CLOSING = set("，。；：、）】」》〉！？,.;:)]}%")


def _tokens(text: str) -> list[str]:
    toks: list[str] = []
    buf = ""
    for ch in text:
        if ch.isascii() and (ch.isalnum() or ch in "._-+^/()=<>*'\"%"):
            buf += ch
        else:
            if buf:
                toks.append(buf)
                buf = ""
            toks.append(ch)
    if buf:
        toks.append(buf)
    return toks


def wrap_text(text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """按像素宽度折行；英文单词/公式片段尽量不拆，标点不落行首。"""
    toks = _tokens(text)
    lines: list[str] = []
    cur = ""
    for tok in toks:
        if tok == " " and not cur:
            continue
        cand = cur + tok
        if not cur or _MEASURE_DRAW.textlength(cand, font=fnt) <= max_width:
            cur = cand
            continue
        if tok in _CLOSING and cur:
            cur = cand
            lines.append(cur.rstrip())
            cur = ""
        else:
            lines.append(cur.rstrip())
            cur = tok.lstrip()
    if cur.strip():
        lines.append(cur.rstrip())
    return lines or [""]


def _fit_title(draw: ImageDraw.ImageDraw, title: str, max_width: int) -> ImageFont.FreeTypeFont:
    for size in range(62, 40, -2):
        fnt = font("bold", size)
        if draw.textlength(title, font=fnt) <= max_width:
            return fnt
    return font("bold", 40)


def _draw_frame(draw: ImageDraw.ImageDraw, ctx: dict) -> None:
    """极简页面装饰：仅一条顶部细色带 + 右下角小页码；合成声明只在第 1 页左下角出现一次。

    这样每页 OCR 文本只包含本页教学内容（+页码），避免重复页眉页脚稀释 BGE / keyword 分数。
    """
    pal = PALETTE
    draw.rectangle([0, 0, ctx["width"], 8], fill=pal["accent"])
    draw.text((ctx["width"] - 72, ctx["height"] - 40), f"{ctx['index']} / {ctx['total']}",
              font=font("regular", 20), fill=pal["footer"], anchor="rm")
    if ctx["index"] == 1:
        draw.text((72, ctx["height"] - 40), ctx["disclaimer"],
                  font=font("regular", 20), fill=pal["footer"], anchor="lm")


def _draw_title(draw: ImageDraw.ImageDraw, title: str, ctx: dict) -> None:
    pal = PALETTE
    fnt = _fit_title(draw, title, ctx["width"] - 144)
    draw.text((72, 102), title, font=fnt, fill=pal["ink"], anchor="lm")
    draw.rounded_rectangle([72, 158, 170, 166], radius=4, fill=pal["accent"])


def _plan_bullets(bullets: list[dict], normal_size: int, key_size: int, text_width_normal: int, text_width_key: int):
    f_n = font("regular", normal_size)
    f_k = font("bold", key_size)
    lh_n = int(round(normal_size * 1.46))
    lh_k = int(round(key_size * 1.34))
    pad_y = 15
    gap = 14
    plan = []
    total = 0
    for i, b in enumerate(bullets):
        item = b if isinstance(b, dict) else {"text": str(b), "kind": "normal"}
        kind = item.get("kind", "normal")
        if kind == "key":
            lines = wrap_text(item["text"], f_k, text_width_key)
            h = len(lines) * lh_k + 2 * pad_y
            plan.append({"kind": "key", "lines": lines, "h": h, "lh": lh_k, "font": f_k, "pad_y": pad_y})
        else:
            lines = wrap_text(item["text"], f_n, text_width_normal)
            h = len(lines) * lh_n
            plan.append({"kind": "normal", "lines": lines, "h": h, "lh": lh_n, "font": f_n})
        total += h
        if i:
            total += gap
    return plan, total, gap


def render_standard(slide: dict, ctx: dict) -> Image.Image:
    pal = PALETTE
    img = Image.new("RGB", (ctx["width"], ctx["height"]), pal["bg"])
    draw = ImageDraw.Draw(img)
    _draw_frame(draw, ctx)
    _draw_title(draw, slide["title"], ctx)

    bullets = slide.get("bullets", [])
    start_y = 200
    bottom = 640
    chosen = None
    for normal_size, key_size in [(39, 47), (38, 46), (37, 45), (36, 44), (35, 43), (34, 42), (33, 41), (32, 40), (31, 39)]:
        plan, total, gap = _plan_bullets(bullets, normal_size, key_size, 1096, 1082)
        if start_y + total <= bottom:
            chosen = (plan, total, gap)
            break
    if chosen is None:
        die(f"幻灯片内容过多，无法排入 1280x720：{slide['title']}")
    plan, total, gap = chosen
    y = start_y
    for i, item in enumerate(plan):
        if item["kind"] == "key":
            draw.rounded_rectangle([68, y, ctx["width"] - 68, y + item["h"]], radius=16,
                                   fill=pal["accent_soft"], outline=pal["accent_line"], width=2)
            ty = y + item["pad_y"]
            for line in item["lines"]:
                draw.text((98, ty + item["lh"] / 2), line, font=item["font"], fill=pal["accent"], anchor="lm")
                ty += item["lh"]
        else:
            cy = y + item["lh"] / 2
            draw.rounded_rectangle([80, cy - 5, 90, cy + 5], radius=3, fill=pal["accent"])
            ty = y
            for line in item["lines"]:
                draw.text((112, ty + item["lh"] / 2), line, font=item["font"], fill=pal["ink"], anchor="lm")
                ty += item["lh"]
        y += item["h"]
        if i < len(plan) - 1:
            y += gap
    return img


def render_matrix(slide: dict, ctx: dict) -> Image.Image:
    """混淆矩阵页：左侧 2x2 矩阵，右侧分类指标。"""
    pal = PALETTE
    img = Image.new("RGB", (ctx["width"], ctx["height"]), pal["bg"])
    draw = ImageDraw.Draw(img)
    _draw_frame(draw, ctx)
    _draw_title(draw, slide["title"], ctx)
    m = slide["matrix"]

    draw.text((72, 214), m["label"], font=font("bold", 27), fill=pal["accent"], anchor="lm")

    row_header_w = 116
    cell_w = 214
    cell_h = 92
    gap = 8
    x_cells = [72 + row_header_w + gap, 72 + row_header_w + gap + cell_w + gap]
    y_head = 266
    y_rows = [288, 288 + cell_h + gap]
    col_centers = [x + cell_w / 2 for x in x_cells]
    for cx, head in zip(col_centers, m["col_headers"]):
        draw.text((cx, y_head), head, font=font("bold", 27), fill=pal["muted"], anchor="mm")
    fills = [[pal["accent_soft"], pal["warm_soft"]], [pal["warm_soft"], pal["accent_soft"]]]
    outlines = [[pal["accent_line"], pal["warm_line"]], [pal["warm_line"], pal["accent_line"]]]
    for r, row in enumerate(m["cells"]):
        yy = y_rows[r]
        draw.text((72, yy + cell_h / 2), m["row_headers"][r], font=font("bold", 27), fill=pal["ink"], anchor="lm")
        for c, text in enumerate(row):
            box = [x_cells[c], yy, x_cells[c] + cell_w, yy + cell_h]
            draw.rounded_rectangle(box, radius=14, fill=fills[r][c], outline=outlines[r][c], width=2)
            draw.text((x_cells[c] + cell_w / 2, yy + cell_h / 2), text, font=font("bold", 32),
                      fill=pal["ink"], anchor="mm")
    note_lines = wrap_text(m.get("note", ""), font("regular", 20), 580)
    ny = 500
    for line in note_lines:
        draw.text((72, ny), line, font=font("regular", 20), fill=pal["muted"], anchor="lm")
        ny += 29

    # 右侧指标
    bullets = slide.get("bullets", [])
    x0 = 660
    chosen = None
    for normal_size, key_size in [(33, 35), (32, 34), (31, 33), (30, 32), (29, 31)]:
        plan, total, gap2 = _plan_bullets(bullets, normal_size, key_size, 512, 500)
        if 208 + total <= 644:
            chosen = (plan, total, gap2)
            break
    if chosen is None:
        die("混淆矩阵页右侧指标排不下")
    plan, total, gap2 = chosen
    y = 208
    for i, item in enumerate(plan):
        if item["kind"] == "key":
            draw.rounded_rectangle([x0 - 6, y, ctx["width"] - 68, y + item["h"]], radius=14,
                                   fill=pal["accent_soft"], outline=pal["accent_line"], width=2)
            ty = y + item["pad_y"]
            for line in item["lines"]:
                draw.text((x0 + 22, ty + item["lh"] / 2), line, font=item["font"], fill=pal["accent"], anchor="lm")
                ty += item["lh"]
        else:
            cy = y + item["lh"] / 2
            draw.rounded_rectangle([x0 + 8, cy - 5, x0 + 18, cy + 5], radius=3, fill=pal["accent"])
            ty = y
            for line in item["lines"]:
                draw.text((x0 + 38, ty + item["lh"] / 2), line, font=item["font"], fill=pal["ink"], anchor="lm")
                ty += item["lh"]
        y += item["h"]
        if i < len(plan) - 1:
            y += gap2
    return img


def render_slides(video_key: str, video: dict, defaults: dict) -> list[Path]:
    out_dir = SLIDES_DIR / video_key
    if out_dir.exists():
        # 只清理旧 PNG，保留目录；确保页数变化后没有残留旧页
        for old in out_dir.glob("slide_*.png"):
            old.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)
    slides = video["slides"]
    out: list[Path] = []
    for i, slide in enumerate(slides, start=1):
        ctx = {
            "width": defaults["width"],
            "height": defaults["height"],
            "index": i,
            "total": len(slides),
            "kicker": video.get("kicker", ""),
            "footer": defaults["footer"],
            "disclaimer": defaults["disclaimer"],
        }
        if slide.get("layout") == "matrix" or "matrix" in slide:
            img = render_matrix(slide, ctx)
        else:
            img = render_standard(slide, ctx)
        p = out_dir / f"slide_{i:02d}.png"
        img.save(p, format="PNG", optimize=True)
        out.append(p)
    return out


# --------------------------------------------------------------------------------------
# edge-tts + 音频缓存
# --------------------------------------------------------------------------------------
def cache_key(text: str, voice: str, rate: str, pitch: str, volume: str) -> str:
    raw = json.dumps([voice, rate, pitch, volume, text], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def load_cache() -> dict:
    if CACHE_PATH.exists():
        try:
            data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "entries" in data:
                return data
        except Exception as exc:  # noqa: BLE001
            log(f"WARN: 音频缓存损坏，将忽略：{exc}")
    return {"version": 1, "entries": {}}


def save_cache(cache: dict) -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, CACHE_PATH)


async def _tts_once(text: str, voice: str, rate: str, pitch: str, volume: str, dest: Path) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume)
    await asyncio.wait_for(comm.save(str(dest)), timeout=120)


def synth_with_retry(text: str, voice: str, rate: str, pitch: str, volume: str, dest: Path, attempts: int = 5) -> None:
    part = dest.with_suffix(".mp3.part")
    last_err = None
    for attempt in range(1, attempts + 1):
        try:
            if part.exists():
                part.unlink()
            asyncio.run(_tts_once(text, voice, rate, pitch, volume, part))
            if not part.exists() or part.stat().st_size < 1500:
                raise RuntimeError(f"edge-tts 返回文件过小或为空：{part.stat().st_size if part.exists() else 'missing'} bytes")
            os.replace(part, dest)
            return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            log(f"WARN: edge-tts 第 {attempt}/{attempts} 次失败：{type(exc).__name__}: {exc}")
            if part.exists():
                try:
                    part.unlink()
                except OSError:
                    pass
            time.sleep(2.0 * attempt)
    raise RuntimeError(f"edge-tts 连续 {attempts} 次失败：{last_err}")


def decode_pcm(mp3_path: Path) -> np.ndarray:
    """用 ffmpeg 解码成 48kHz 单声道 s16le PCM。"""
    proc = run(
        [ffmpeg_exe(), "-v", "error", "-i", str(mp3_path), "-f", "s16le", "-acodec", "pcm_s16le",
         "-ac", "1", "-ar", str(SAMPLE_RATE), "pipe:1"],
        binary=True, what="ffmpeg 解码 TTS",
    )
    pcm = np.frombuffer(proc.stdout, dtype=np.int16).copy()
    if pcm.size == 0:
        die(f"TTS 音频解码为空：{mp3_path}")
    return pcm


def prepare_audio(video_key: str, video: dict, defaults: dict, force_tts: bool = False) -> list[dict]:
    """返回每页的 {audio_path, samples, narration_ms, narr_samples}；按需联网并更新缓存。"""
    cache = load_cache()
    entries = cache.setdefault("entries", {})
    rate = video.get("rate", defaults["rate"])
    pitch = video.get("pitch", defaults["pitch"])
    volume = video.get("volume", defaults["volume"])
    voice = video["voice"]
    result = []
    for idx, slide in enumerate(video["slides"], start=1):
        text = slide["narration"]
        key = cache_key(text, voice, rate, pitch, volume)
        entry = entries.get(key)
        audio_path: Path | None = None
        if entry and not force_tts:
            cand = AUDIO_DIR / entry.get("file", "")
            if cand.exists() and cand.stat().st_size > 1500:
                audio_path = cand
        if audio_path is None:
            AUDIO_DIR.mkdir(parents=True, exist_ok=True)
            fname = f"{video_key}_{idx:02d}_{key[:8]}.mp3"
            audio_path = AUDIO_DIR / fname
            log(f"[{video_key}] TTS {idx}/{len(video['slides'])} {voice}：{text[:28]}…")
            try:
                synth_with_retry(text, voice, rate, pitch, volume, audio_path)
            except Exception as exc:  # noqa: BLE001
                die(f"[{video_key}] 第 {idx} 页 edge-tts 合成失败：{exc}")
            entries[key] = {
                "file": fname,
                "voice": voice,
                "rate": rate,
                "pitch": pitch,
                "volume": volume,
                "text": text,
                "chars": len(text),
                "bytes": audio_path.stat().st_size,
                "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            }
            save_cache(cache)
        pcm = decode_pcm(audio_path)
        n = int(pcm.size)
        result.append({"audio_path": audio_path, "samples": n, "narration_ms": int(round(n * 1000 / SAMPLE_RATE)), "pcm": pcm})
    return result


def plan_timeline(video_key: str, video: dict, audio_info: list[dict], defaults: dict) -> tuple[list[dict], list[int]]:
    """计算每页起止（ms）；返回 slides 时间计划和每页采样点数。"""
    lead_ms = int(defaults["lead_ms"])
    lead_samples = lead_ms * SAMPLE_RATE // 1000
    fixed = video.get("fixed_durations_ms")
    slides_plan: list[dict] = []
    page_samples: list[int] = []
    cursor = 0
    for idx, (slide, info) in enumerate(zip(video["slides"], audio_info), start=1):
        narr_samples = info["samples"]
        narr_ms = info["narration_ms"]
        if fixed:
            page_ms = int(fixed[idx - 1])
            ps = page_ms * SAMPLE_RATE // 1000
            tail = page_ms - lead_ms - narr_ms
            if tail < 300:
                die(f"[{video_key}] 第 {idx} 页口播过长：{narr_ms}ms + 300ms 起播超出固定页长 {page_ms}ms（剩余 {tail}ms）")
        else:
            tail_ms = int(defaults["tail_ms"])
            need = lead_samples + narr_samples + tail_ms * SAMPLE_RATE // 1000
            frames = math.ceil(need / FRAME_SAMPLES)
            ps = frames * FRAME_SAMPLES
            page_ms = ps * 1000 // SAMPLE_RATE
            tail = page_ms - lead_ms - narr_ms
        cursor_ms = cursor * 1000 // SAMPLE_RATE
        slides_plan.append({
            "index": idx,
            "title": slide["title"],
            "start_ms": cursor_ms,
            "end_ms": cursor_ms + page_ms,
            "narration": slide["narration"],
            "narration_start_ms": cursor_ms + lead_ms,
            "narration_ms": narr_ms,
            "tail_ms": tail,
            "audio": str(info["audio_path"].relative_to(ROOT)).replace("\\", "/"),
        })
        page_samples.append(ps)
        cursor += ps
    return slides_plan, page_samples


def build_audio_wav(video_key: str, audio_info: list[dict], page_samples: list[int], defaults: dict) -> tuple[Path, int]:
    lead_samples = int(defaults["lead_ms"]) * SAMPLE_RATE // 1000
    total_samples = sum(page_samples)
    out = np.zeros(total_samples, dtype=np.int16)
    cursor = 0
    for idx, (info, ps) in enumerate(zip(audio_info, page_samples), start=1):
        narr = info["pcm"]
        end = lead_samples + narr.size
        if end > ps:
            die(f"[{video_key}] 第 {idx} 页口播越界：{narr.size} > {ps - lead_samples}")
        out[cursor + lead_samples: cursor + end] = narr
        cursor += ps
    assert cursor == total_samples
    wav_path = BUILD_DIR / f"{video_key}_audio.wav"
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(out.tobytes())
    return wav_path, total_samples


# --------------------------------------------------------------------------------------
# H.264 逐帧编码 + ffmpeg 混流
# --------------------------------------------------------------------------------------
def encode_video_only(slide_paths: list[Path], page_samples: list[int], out_path: Path, defaults: dict) -> None:
    import av

    from fractions import Fraction

    w, h = int(defaults["width"]), int(defaults["height"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    container = av.open(str(out_path), mode="w", format="mp4")
    try:
        stream = container.add_stream("libx264", rate=FPS)
        stream.width = w
        stream.height = h
        stream.pix_fmt = "yuv420p"
        stream.time_base = Fraction(1, FPS)
        stream.options = {
            "crf": "20",
            "preset": "medium",
            "profile": "high",
            "g": "50",
            "keyint_min": "25",
            "sc_threshold": "0",
        }
        pts = 0
        for png, ps in zip(slide_paths, page_samples):
            nframes, rem = divmod(ps, FRAME_SAMPLES)
            if rem != 0:
                die(f"页采样数 {ps} 不能被每帧采样数 {FRAME_SAMPLES} 整除")
            img = Image.open(png).convert("RGB")
            arr = np.asarray(img)
            for _ in range(nframes):
                frame = av.VideoFrame.from_ndarray(arr, format="rgb24")
                frame.pts = pts
                frame.time_base = Fraction(1, FPS)
                for packet in stream.encode(frame):
                    container.mux(packet)
                pts += 1
        for packet in stream.encode():
            container.mux(packet)
        log(f"  H.264 编码完成：{pts} 帧 ({pts / FPS:.3f}s)")
    finally:
        container.close()


def mux_audio_video(video_only: Path, wav_path: Path, out_path: Path, title: str, notice: str) -> None:
    ff = ffmpeg_exe()
    tmp = out_path.with_name(out_path.stem + ".mux.tmp.mp4")
    cmd = [
        ff, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(video_only), "-i", str(wav_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        "-map_metadata", "-1",
        "-metadata", f"title=TimeSeek 自制教学样片 · {title}",
        "-metadata", f"comment={notice}",
        "-metadata:s:a:0", "language=zho",
        "-shortest",
        str(tmp),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        die(f"ffmpeg 混流失败（exit {proc.returncode}）：\n{proc.stderr[-2000:]}")
    os.replace(tmp, out_path)


def probe_mp4(path: Path) -> dict:
    import av

    with av.open(str(path)) as c:
        dur_us = c.duration
        info = {
            "format": c.format.name if c.format else None,
            "duration_ms": int(round(dur_us / 1000)) if dur_us is not None else None,
            "start_time_ms": int(round((c.start_time or 0) / 1000)),
            "streams": {},
        }
        for st in c.streams:
            cc = st.codec_context
            if st.type == "video":
                tb = float(st.time_base)
                info["streams"]["video"] = {
                    "codec": cc.name,
                    "pix_fmt": cc.pix_fmt,
                    "width": cc.width,
                    "height": cc.height,
                    "avg_frame_rate": str(st.average_rate) if st.average_rate else None,
                    "fps": float(st.average_rate) if st.average_rate else None,
                    "frames": int(st.frames) if st.frames is not None else None,
                    "duration_ms": int(round(st.duration * tb * 1000)) if st.duration else None,
                }
            elif st.type == "audio":
                tb = float(st.time_base)
                info["streams"]["audio"] = {
                    "codec": cc.name,
                    "sample_rate": int(getattr(cc, "sample_rate", 0) or 0),
                    "channels": int(getattr(cc, "channels", 0) or 0),
                    "frames": int(st.frames) if st.frames is not None else None,
                    "duration_ms": int(round(st.duration * tb * 1000)) if st.duration else None,
                }
    data = path.read_bytes()
    moov, mdat = data.find(b"moov"), data.find(b"mdat")
    info["faststart"] = bool(moov != -1 and mdat != -1 and moov < mdat)
    info["moov_offset"] = moov
    info["mdat_offset"] = mdat
    return info


# --------------------------------------------------------------------------------------
# 构建单个视频
# --------------------------------------------------------------------------------------
def build_one(video_key: str, spec: dict, defaults: dict, force_tts: bool = False) -> dict:
    log(f"===== 构建 {video_key}：{spec['title']}（{len(spec['slides'])} 页，{spec['voice']}）=====")
    t0 = time.time()
    slide_paths = render_slides(video_key, spec, defaults)
    log(f"  幻灯片已生成：{len(slide_paths)} 张 -> {SLIDES_DIR / video_key}")
    audio_info = prepare_audio(video_key, spec, defaults, force_tts=force_tts)
    plan, page_samples = plan_timeline(video_key, spec, audio_info, defaults)
    wav_path, total_samples = build_audio_wav(video_key, audio_info, page_samples, defaults)
    expected_ms = total_samples * 1000 // SAMPLE_RATE
    log(f"  音轨已拼接：{expected_ms} ms = {expected_ms / 1000:.2f} s；各页口播：" +
        ", ".join(f"{s['narration_ms']}ms" for s in plan))
    video_only = BUILD_DIR / f"{video_key}_video_only.mp4"
    encode_video_only(slide_paths, page_samples, video_only, defaults)
    final_path = ROOT / spec["file"]
    final_path.parent.mkdir(parents=True, exist_ok=True)
    mux_audio_video(video_only, wav_path, final_path, spec["title"], defaults.get("notice", ""))
    probe = probe_mp4(final_path)
    size_bytes = final_path.stat().st_size
    digest = sha256_file(final_path)
    log(f"  MP4 已生成：{final_path} ({size_bytes / 1024 / 1024:.2f} MB)；PyAV 实测 {probe['duration_ms']} ms")

    # ---------- 校验 ----------
    v = probe["streams"].get("video", {})
    a = probe["streams"].get("audio", {})
    if v.get("codec") != "h264":
        die(f"[{video_key}] 视频编码不是 h264：{v.get('codec')}")
    if v.get("pix_fmt") != "yuv420p":
        die(f"[{video_key}] 像素格式不是 yuv420p：{v.get('pix_fmt')}")
    if a.get("codec") != "aac":
        die(f"[{video_key}] 音频编码不是 aac：{a.get('codec')}")
    if not probe["faststart"]:
        die(f"[{video_key}] 未启用 faststart（moov 不在 mdat 之前）")
    if probe["duration_ms"] != expected_ms:
        die(f"[{video_key}] 实测时长 {probe['duration_ms']} ms != 规划时长 {expected_ms} ms")
    chk = CHECKS.get(video_key, {})
    if "exact_ms" in chk and probe["duration_ms"] != chk["exact_ms"]:
        die(f"[{video_key}] 时长必须精确为 {chk['exact_ms']} ms，实测 {probe['duration_ms']} ms")
    if chk.get("bounds") and [s["start_ms"] for s in plan] + [plan[-1]["end_ms"]] != chk["bounds"]:
        die(f"[{video_key}] 页边界与规定不符：{[s['start_ms'] for s in plan] + [plan[-1]['end_ms']]}")
    if chk.get("slides") and len(plan) not in (chk["slides"] if isinstance(chk["slides"], (list, tuple)) else [chk["slides"]]):
        die(f"[{video_key}] 页数 {len(plan)} 不符合要求 {chk['slides']}")
    if chk.get("hard_min") and probe["duration_ms"] < chk["hard_min"]:
        die(f"[{video_key}] 时长 {probe['duration_ms']} ms 小于下限 {chk['hard_min']} ms")
    if chk.get("hard_max") and probe["duration_ms"] > chk["hard_max"]:
        die(f"[{video_key}] 时长 {probe['duration_ms']} ms 超过上限 {chk['hard_max']} ms")
    if chk.get("recommended"):
        lo, hi = chk["recommended"]
        if not (lo <= probe["duration_ms"] <= hi):
            log(f"WARN: [{video_key}] 时长 {probe['duration_ms']} ms 不在推荐区间 {lo}–{hi} ms，请调整口播文字。")
    if chk.get("narration"):
        lo, hi = chk["narration"]
        bad = [(s["index"], s["narration_ms"]) for s in plan if not (lo <= s["narration_ms"] <= hi)]
        if bad:
            log(f"WARN: [{video_key}] 以下页口播时长不在 {lo}–{hi} ms：{bad}")
    if "exact_ms" not in chk:
        # 非 demo：页起止累计必须等于实测时长
        if plan[-1]["end_ms"] != probe["duration_ms"]:
            die(f"[{video_key}] 页尾 {plan[-1]['end_ms']} ms != 实测时长 {probe['duration_ms']} ms")
    else:
        if plan[-1]["end_ms"] != probe["duration_ms"]:
            die(f"[{video_key}] 页尾 {plan[-1]['end_ms']} ms != 实测时长 {probe['duration_ms']} ms")

    entry = {
        "title": spec["title"],
        "file": spec["file"],
        "duration_ms": probe["duration_ms"],
        "voice": spec["voice"],
        "size_bytes": size_bytes,
        "sha256": digest,
        "width": v.get("width"),
        "height": v.get("height"),
        "fps": v.get("fps"),
        "slide_count": len(plan),
        "video_codec": v.get("codec"),
        "pix_fmt": v.get("pix_fmt"),
        "audio_codec": a.get("codec"),
        "audio_sample_rate": a.get("sample_rate"),
        "audio_channels": a.get("channels"),
        "faststart": probe["faststart"],
        "slides": plan,
    }
    log(f"  完成 {video_key}：{probe['duration_ms']} ms / {len(plan)} 页 / {size_bytes} bytes / {time.time() - t0:.1f}s")
    return entry


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        try:
            return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            log(f"WARN: 现有 manifest 无法解析，将重建：{exc}")
    return {}


def write_manifest(manifest: dict) -> None:
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, MANIFEST_PATH)


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="TimeSeek 自制教学样片一键重建")
    parser.add_argument("--only", default=None,
                        help="只重建指定视频，逗号分隔：demo,lecture_main,blind_test,new_demo；默认全部")
    parser.add_argument("--force-tts", action="store_true", help="忽略音频缓存，强制重新调用 edge-tts")
    parser.add_argument("--list", action="store_true", help="列出脚本中的视频与页数后退出")
    args = parser.parse_args(argv)

    if not SCRIPTS_PATH.exists():
        die(f"找不到内容源：{SCRIPTS_PATH}")
    spec_all = json.loads(SCRIPTS_PATH.read_text(encoding="utf-8"))
    defaults = dict(spec_all["slide"])
    defaults["notice"] = spec_all["notice"]
    videos = spec_all["videos"]
    for k in videos:
        if k not in VIDEO_ORDER:
            die(f"scripts.json 中存在未知视频键：{k}")
    if args.list:
        for k in VIDEO_ORDER:
            if k in videos:
                print(f"{k}: {videos[k]['title']} | {len(videos[k]['slides'])} 页 | {videos[k]['voice']}")
        return 0
    if args.only:
        keys = [x.strip() for x in args.only.split(",") if x.strip()]
        bad = [k for k in keys if k not in videos]
        if bad:
            die(f"--only 含未知视频：{bad}；可选：{', '.join(VIDEO_ORDER)}")
        keys = [k for k in VIDEO_ORDER if k in keys]
    else:
        keys = [k for k in VIDEO_ORDER if k in videos]

    old = load_manifest()
    old_videos = old.get("videos", {}) if isinstance(old.get("videos"), dict) else {}
    results = dict(old_videos)
    for key in keys:
        results[key] = build_one(key, videos[key], defaults, force_tts=args.force_tts)

    manifest = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "notice": spec_all["notice"],
        "videos": {k: results[k] for k in VIDEO_ORDER if k in results},
    }
    write_manifest(manifest)
    log("manifest 已写入：" + str(MANIFEST_PATH))
    print("\n===== 构建摘要 =====")
    for k in VIDEO_ORDER:
        if k in results:
            e = results[k]
            print(f"{k:12s} {e['duration_ms']:>7d} ms  {e['slide_count']:>2d} 页  {e['voice']:22s} "
                  f"{e['size_bytes'] / 1024 / 1024:6.2f} MB  {e['file']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
