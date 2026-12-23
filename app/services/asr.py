# -*- coding: utf-8 -*-
"""Speech recognition with faster-whisper (local small model)."""
from __future__ import annotations

from typing import Any

from ..config import AsrSettings
from ..errors import AppError


def _ms(seconds: float) -> int:
    return int(round(float(seconds) * 1000))


def transcribe_audio(model_manager: Any, audio: Any, duration_ms: int, cfg: AsrSettings, offset_ms: int = 0) -> tuple[list[dict], dict]:
    """Transcribe mono 16k float32 audio into segments on the player timeline.

    Returns (segments, info). Each segment:
      {start_ms, end_ms, text, words: [{word, start_ms, end_ms, probability}]}
    Timestamps are shifted once by the audio stream offset and clamped to [0, D).
    """
    import numpy as np

    if audio is None or len(audio) == 0:
        return [], {"language": cfg.language, "duration_ms": 0, "empty": True}
    audio = np.asarray(audio, dtype=np.float32)
    try:
        model = model_manager.get_asr()
    except AppError:
        raise
    try:
        segments_iter, info = model.transcribe(
            audio,
            language=cfg.language,
            beam_size=cfg.beam_size,
            vad_filter=cfg.vad_filter,
            word_timestamps=True,
            condition_on_previous_text=False,
        )
        segments: list[dict] = []
        for seg in segments_iter:
            text = (seg.text or "").strip()
            if not text:
                continue
            start = max(0, _ms(seg.start) + offset_ms)
            end = min(int(duration_ms), _ms(seg.end) + offset_ms)
            if end <= start:
                continue
            words: list[dict] = []
            for w in getattr(seg, "words", None) or []:
                w_text = w.word or ""
                if not w_text:
                    continue
                ws = max(0, _ms(w.start) + offset_ms)
                we = min(int(duration_ms), _ms(w.end) + offset_ms)
                if we <= ws:
                    continue
                words.append(
                    {
                        "word": w_text,
                        "start_ms": ws,
                        "end_ms": we,
                        "probability": round(float(getattr(w, "probability", 0.0) or 0.0), 4),
                    }
                )
            segments.append({"start_ms": start, "end_ms": end, "text": text, "words": words})
    except AppError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise AppError("ASR_FAILED", f"语音转写失败：{type(exc).__name__}: {exc}", 500, retryable=True) from exc
    segments.sort(key=lambda s: (s["start_ms"], s["end_ms"]))
    info_out = {
        "language": getattr(info, "language", cfg.language),
        "language_probability": round(float(getattr(info, "language_probability", 0.0) or 0.0), 4),
        "duration_ms": int(round(float(getattr(info, "duration", 0.0) or 0.0) * 1000)),
        "audio_duration_ms": int(round(len(audio) / 16000 * 1000)),
        "device": cfg.device,
        "compute_type": cfg.compute_type,
        "beam_size": cfg.beam_size,
        "vad_filter": cfg.vad_filter,
    }
    return segments, info_out
