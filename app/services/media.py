# -*- coding: utf-8 -*-
"""Container probing and audio decoding with PyAV (no external ffmpeg binary needed)."""
from __future__ import annotations

from pathlib import Path

from ..errors import AppError

ALLOWED_VIDEO_CODECS = {"h264"}
ALLOWED_AUDIO_CODECS = {"aac"}


def probe_media(path: str | Path) -> dict:
    """Probe a local MP4: container, codecs, duration, streams.

    Raises AppError(415) for unsupported container/codecs and 413 for over-long
    videos. Duration is taken from the video stream when available so it matches
    what the browser can seek in; falls back to container/decoded frame PTS.
    """
    import av

    p = Path(path)
    if not p.exists() or p.stat().st_size == 0:
        raise AppError("UNSUPPORTED_MEDIA", "上传的文件为空或不存在", 415)
    try:
        container = av.open(str(p))
    except Exception as exc:  # noqa: BLE001
        raise AppError("UNSUPPORTED_MEDIA", f"无法解析该视频文件（需要可播放的 H.264 MP4）：{exc}", 415) from exc
    with container:
        fmt = (container.format.name or "").lower()
        video = next((s for s in container.streams if s.type == "video"), None)
        audio = next((s for s in container.streams if s.type == "audio"), None)
        if video is None:
            raise AppError("UNSUPPORTED_MEDIA", "文件中没有视频画面流", 415)
        vcodec = (video.codec_context.name or "").lower()
        acodec = (audio.codec_context.name or "").lower() if audio is not None else None
        if not any(tag in fmt for tag in ("mp4", "mov", "m4a", "3gp")):
            raise AppError("UNSUPPORTED_MEDIA", f"容器格式 {fmt or '未知'} 不受支持，请上传 MP4", 415)
        if vcodec not in ALLOWED_VIDEO_CODECS:
            raise AppError("UNSUPPORTED_MEDIA", f"视频编码 {vcodec} 不受支持，请转码为 H.264 MP4", 415)
        if acodec is not None and acodec not in ALLOWED_AUDIO_CODECS:
            raise AppError("UNSUPPORTED_MEDIA", f"音轨编码 {acodec} 不受支持，请导出 AAC 音轨或去除音轨", 415)

        width = int(video.codec_context.width or 0)
        height = int(video.codec_context.height or 0)
        fps = float(video.average_rate) if getattr(video, "average_rate", None) else None

        duration_ms: int | None = None
        try:
            if video.duration is not None and video.time_base is not None:
                duration_ms = int(round(float(video.duration * video.time_base) * 1000))
        except (TypeError, ValueError, OverflowError):
            duration_ms = None
        if not duration_ms or duration_ms <= 0:
            if container.duration:
                duration_ms = int(round(container.duration / 1000.0))
        if not duration_ms or duration_ms <= 0:
            raise AppError("UNSUPPORTED_MEDIA", "无法读取视频时长，请更换可正常播放的 MP4", 415)

        # Verify the first video frame can actually be decoded.
        try:
            frame = next(container.decode(video=0))
            if frame is None:
                raise ValueError("empty first frame")
        except Exception as exc:  # noqa: BLE001
            raise AppError("UNSUPPORTED_MEDIA", f"视频画面无法解码：{exc}", 415) from exc

        origin_ms = int(round((container.start_time or 0) / 1000.0))
        return {
            "container_format": fmt,
            "duration_ms": int(duration_ms),
            "video_codec": vcodec,
            "width": width,
            "height": height,
            "fps": round(fps, 3) if fps else None,
            "has_audio": audio is not None,
            "audio_codec": acodec,
            "origin_ms": origin_ms,
        }


def decode_audio_16k(path: str | Path) -> tuple["object | None", int]:
    """Decode the first audio stream to mono 16 kHz float32.

    Returns (audio, audio_offset_ms). audio is None when there is no audio stream.
    The offset is the audio stream start relative to the container timeline
    (positive means audio starts later than video 0); it is added once to ASR
    timestamps so both channels share the player timeline.
    """
    import av
    import numpy as np

    with av.open(str(path)) as container:
        stream = next((s for s in container.streams if s.type == "audio"), None)
        if stream is None:
            return None, 0
        origin_s = (container.start_time or 0) / 1_000_000.0
        try:
            astart = float(stream.start_time * stream.time_base) if stream.start_time is not None else origin_s
        except (TypeError, ValueError):
            astart = origin_s
        offset_ms = max(0, int(round((astart - origin_s) * 1000)))
        resampler = av.AudioResampler(format="fltp", layout="mono", rate=16000)
        chunks: list = []
        for frame in container.decode(stream):
            outs = resampler.resample(frame)
            if outs:
                for out in outs:
                    arr = out.to_ndarray().reshape(-1)
                    chunks.append(arr)
        try:
            tail = resampler.resample(None)
            if tail:
                for out in tail:
                    chunks.append(out.to_ndarray().reshape(-1))
        except Exception:  # noqa: BLE001 - flush not supported in some versions
            pass
        if not chunks:
            return np.zeros(0, dtype=np.float32), offset_ms
        audio = np.concatenate(chunks).astype(np.float32)
        return audio, offset_ms
