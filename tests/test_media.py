# -*- coding: utf-8 -*-
from __future__ import annotations

import pytest

from app.api.routes import parse_range
from app.errors import AppError
from app.services.media import decode_audio_16k, probe_media
from tests.helpers import make_tiny_mp4


def test_probe_tiny_mp4(tmp_path):
    p = make_tiny_mp4(tmp_path / "a.mp4", with_audio=True, seconds=1.0)
    info = probe_media(p)
    assert info["video_codec"] == "h264"
    assert info["audio_codec"] == "aac"
    assert info["has_audio"] is True
    assert info["duration_ms"] == 1000
    assert info["width"] == 320 and info["height"] == 180
    assert "mp4" in info["container_format"]


def test_probe_no_audio(tmp_path):
    p = make_tiny_mp4(tmp_path / "b.mp4", with_audio=False, seconds=1.0)
    info = probe_media(p)
    assert info["has_audio"] is False and info["audio_codec"] is None
    audio, off = decode_audio_16k(p)
    assert audio is None and off == 0


def test_decode_audio(tmp_path):
    p = make_tiny_mp4(tmp_path / "c.mp4", with_audio=True, seconds=1.0)
    audio, off = decode_audio_16k(p)
    assert audio is not None and len(audio) == 16000 and off == 0
    assert audio.dtype.name == "float32"


def test_probe_rejects_non_video(tmp_path):
    p = tmp_path / "fake.mp4"
    p.write_text("this is not an mp4", encoding="utf-8")
    with pytest.raises(AppError) as ei:
        probe_media(p)
    assert ei.value.status == 415
    empty = tmp_path / "empty.mp4"
    empty.write_bytes(b"")
    with pytest.raises(AppError) as ei:
        probe_media(empty)
    assert ei.value.status == 415


def test_parse_range_cases():
    assert parse_range("bytes=0-99", 1000) == (0, 99)
    assert parse_range("bytes=100-", 1000) == (100, 999)
    assert parse_range("bytes=-100", 1000) == (900, 999)
    assert parse_range("bytes=0-", 1000) == (0, 999)
    assert parse_range("bytes=0-5000", 1000) == (0, 999)
    assert parse_range("bytes=999-999", 1000) == (999, 999)
    assert parse_range("bytes=1000-", 1000) is None
    assert parse_range("bytes=500-400", 1000) is None
    assert parse_range("bytes=-0", 1000) is None
    assert parse_range("items=0-5", 1000) is None
    assert parse_range("bytes=0-1,3-4", 1000) is None
    assert parse_range("bytes=-", 1000) is None
    assert parse_range("bytes=0-10", 0) is None
