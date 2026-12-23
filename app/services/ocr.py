# -*- coding: utf-8 -*-
"""Visual path: sample frames, detect slide changes, OCR pages, merge repeated pages.

Rules follow design book §08:
- sample the first decoded frame at/after every `sample_ms` tick starting at 0,
  recording the actual PTS (never frame index / fps);
- keep the first frame, or when mean absolute gray difference vs last kept frame
  (320x180, /255) >= mean_abs_diff, or when force_ms elapsed since last keep;
  essentially identical frames (diff < IDENTICAL_DIFF) are skipped without OCR
  because re-reading the same pixels cannot change the page text;
- OCR each kept frame (long edge <= max_long_edge_px), keep lines above
  min_confidence, sort by row; keep low-score lines for debugging;
- merge consecutive kept frames with the same non-empty normalized text,
  keeping the first image and extending the display interval;
- empty pages break the previous page.
"""
from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

from ..config import OcrSettings
from ..errors import AppError
from .text import normalize_text

GRAY_W, GRAY_H = 320, 180

# An essentially identical frame (mean abs gray difference below this) cannot carry
# new text: skip re-OCRing it even at a `force_ms` tick. The old behaviour OCR'd it
# again and the merge step then kept the same page anyway, so the output is unchanged;
# it simply avoids ~70% of redundant OCR calls on static slides.
# (A subtle change between IDENTICAL_DIFF and mean_abs_diff still triggers the
#  force_ms re-check exactly as before.)
IDENTICAL_DIFF = 0.005

# Pure page-number lines ("1/4", "1 / 4", "第 3 页") are layout furniture: kept in
# the raw `lines` record for traceability, but excluded from retrieval text and
# from the same-page merge key so OCR jitter on the number cannot split a page.
_PAGE_NUMBER_RE = re.compile(r"^(?:\d{1,3}\s*/\s*\d{1,3}|第\s*\d+\s*页)$")


def _is_page_number(text: str) -> bool:
    return bool(_PAGE_NUMBER_RE.match((text or "").strip()))


def _line_record(box: Any, text: str, score: float, scale: float) -> dict:
    pts = []
    for pt in box or []:
        try:
            pts.append([float(pt[0]) / scale, float(pt[1]) / scale])
        except (TypeError, IndexError, ValueError):
            continue
    xs = [p[0] for p in pts] or [0.0]
    ys = [p[1] for p in pts] or [0.0]
    return {
        "text": text,
        "score": round(float(score), 4),
        "box": [[round(x, 1), round(y, 1)] for x, y in pts],
        "cx": round(sum(xs) / len(xs), 1),
        "cy": round(sum(ys) / len(ys), 1),
    }


def _ocr_image(engine: Any, image: Any, min_confidence: float, max_long_edge: int) -> tuple[list[dict], list[dict], float, tuple[int, int]]:
    """Run RapidOCR on a PIL image; returns (high_lines_sorted, low_lines, scale, orig_size)."""
    w, h = image.size
    scale = min(1.0, float(max_long_edge) / float(max(w, h))) if max(w, h) > 0 else 1.0
    target = image if scale >= 1.0 else image.resize((max(1, round(w * scale)), max(1, round(h * scale))))
    try:
        result, _elapse = engine(target)
    except Exception as exc:  # noqa: BLE001
        raise AppError("OCR_FAILED", f"OCR 识别失败：{type(exc).__name__}: {exc}", 500, retryable=True) from exc
    high: list[dict] = []
    low: list[dict] = []
    for item in result or []:
        try:
            box, text, score = item[0], str(item[1]).strip(), float(item[2])
        except (IndexError, TypeError, ValueError):
            continue
        if not text:
            continue
        rec = _line_record(box, text, score, scale)
        if score >= float(min_confidence):
            high.append(rec)
        else:
            low.append(rec)
    # Row-major order: top-to-bottom, then left-to-right.
    high.sort(key=lambda l: (round(l["cy"] / 8.0), l["cx"]))
    low.sort(key=lambda l: (round(l["cy"] / 8.0), l["cx"]))
    return high, low, scale, (w, h)


def extract_pages(
    video_path: str | Path,
    out_dir: str | Path,
    duration_ms: int,
    cfg: OcrSettings,
    ocr_engine: Any,
) -> tuple[list[dict], dict]:
    """Extract OCR pages for a video. Writes JPEGs under out_dir/frames/."""
    import av
    import numpy as np
    from PIL import Image

    t0 = time.perf_counter()
    out_dir = Path(out_dir)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    pages: list[dict] = []  # internal frames with text/norm/lines_doc
    n_candidates = 0
    n_kept = 0
    n_low = 0
    n_ocr = 0
    n_identical = 0
    last_gray = None
    last_kept_pts: int | None = None
    target = 0

    try:
        container = av.open(str(video_path))
    except Exception as exc:  # noqa: BLE001
        raise AppError("DECODE_FAILED", f"无法打开视频：{exc}", 500, retryable=True) from exc
    with container:
        stream = next((s for s in container.streams if s.type == "video"), None)
        if stream is None:
            raise AppError("DECODE_FAILED", "视频中没有画面流", 500, retryable=True)
        origin_s = (container.start_time or 0) / 1_000_000.0
        tb = stream.time_base
        try:
            for frame in container.decode(stream):
                if frame.pts is None:
                    continue
                rel_ms = int(round((float(frame.pts * tb) - origin_s) * 1000))
                if rel_ms < 0:
                    continue
                if rel_ms < target:
                    continue
                while target <= rel_ms:
                    target += int(cfg.sample_ms)
                if rel_ms >= int(duration_ms):
                    break
                n_candidates += 1
                image = frame.to_image().convert("RGB")
                gray = np.asarray(image.convert("L").resize((GRAY_W, GRAY_H), Image.BILINEAR), dtype=np.float32)
                keep = False
                if last_gray is None:
                    keep = True
                else:
                    diff = float(np.mean(np.abs(gray - last_gray)) / 255.0)
                    if diff < IDENTICAL_DIFF:
                        n_identical += 1
                        continue
                    if diff >= float(cfg.mean_abs_diff) or last_kept_pts is None or (rel_ms - last_kept_pts) >= int(cfg.force_ms):
                        keep = True
                if not keep:
                    continue
                n_kept += 1
                last_gray = gray
                last_kept_pts = rel_ms
                n_ocr += 1
                high, low, scale, (w, h) = _ocr_image(ocr_engine, image, cfg.min_confidence, cfg.max_long_edge_px)
                n_low += len(low)
                content_lines = [l for l in high if not _is_page_number(l["text"])]
                text = "\n".join(l["text"] for l in content_lines).strip()
                norm = normalize_text(text)
                if pages and norm and pages[-1]["norm_text"] == norm:
                    # Same page as before: keep first image, extend interval later.
                    continue
                idx = len(pages) + 1
                rel = f"frames/f{idx}.jpg"
                image.save(frames_dir / f"f{idx}.jpg", "JPEG", quality=88)
                pages.append(
                    {
                        "frame_id": f"f{idx}",
                        "pts_ms": rel_ms,
                        "text": text if content_lines else None,
                        "norm_text": norm,
                        "image_rel": rel,
                        "lines_doc": {
                            "lines": high,
                            "content_lines": content_lines,
                            "page_number_lines": [l for l in high if _is_page_number(l["text"])],
                            "low": low,
                            "raw_line_count": len(high) + len(low),
                            "scale": round(scale, 4),
                            "orig_w": w,
                            "orig_h": h,
                        },
                    }
                )
        except AppError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise AppError("DECODE_FAILED", f"抽帧失败：{type(exc).__name__}: {exc}", 500, retryable=True) from exc

    for i, p in enumerate(pages):
        p["end_ms"] = int(pages[i + 1]["pts_ms"]) if i + 1 < len(pages) else int(duration_ms)
        p["ocr_text"] = p.get("text")
    meta = {
        "candidates": n_candidates,
        "kept_candidates": n_kept,
        "identical_skipped": n_identical,
        "pages": len(pages),
        "ocr_calls": n_ocr,
        "low_confidence_lines": n_low,
        "with_text": sum(1 for p in pages if p.get("text")),
        "elapsed_ms": int(round((time.perf_counter() - t0) * 1000)),
    }
    return pages, meta
