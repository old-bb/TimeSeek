# -*- coding: utf-8 -*-
"""Typed settings for TimeSeek.

`config.json` at the project root is the single source of runtime defaults.
All paths are resolved relative to the project root (`root_dir`).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
APP_VERSION = "1.0.0"
# Bump when code changes alter index artifacts (checkpoint / calibration identity).
PIPELINE_VERSION = "1.1"
MODES: tuple[str, ...] = ("keyword", "asr", "ocr", "fusion")
GROUPS: tuple[str, ...] = ("all", "exact", "paraphrase", "screen", "mixed", "absent")

DEFAULT_CONFIG: dict = {
    "host": "127.0.0.1",
    "port": 8000,
    "offline": True,
    "enable_qa": False,
    "max_upload_bytes": 1073741824,
    "max_duration_ms": 3600000,
    "workers": 1,
    "asr": {
        "repo": "Systran/faster-whisper-small",
        "device": "cpu",
        "compute_type": "int8",
        "language": "zh",
        "beam_size": 3,
        "vad_filter": True,
    },
    "ocr": {
        "engine": "rapidocr-onnxruntime",
        "sample_ms": 2000,
        "force_ms": 10000,
        "mean_abs_diff": 0.04,
        "min_confidence": 0.55,
        "max_long_edge_px": 1600,
    },
    "embedding": {
        "repo": "BAAI/bge-small-zh-v1.5",
        "device": "cpu",
        "query_prefix": "为这个句子生成表示以用于检索相关文章：",
        "max_chunk_tokens": 384,
        "overlap_tokens": 32,
        "normalize_embeddings": True,
    },
    "extension": {
        "enabled": True,
        "provider": "openai_compatible",
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
        "api_key_env": "TIMESEEK_LLM_API_KEY",
        "max_tokens": 1800,
        "timeout_s": 120,
    },
    "rank": {
        "window_ms": 12000,
        "step_ms": 6000,
        "dedup_ms": 8000,
        "preroll_ms": 1000,
        "strong_weight": 0.8,
        "top_k": 3,
        "thresholds": {"keyword": None, "asr": None, "ocr": None, "fusion": None},
    },
    "models_dir": "models",
    "data_dir": "data",
    "reports_dir": "reports",
    "web_dist": "web/dist",
}


class AsrSettings(BaseModel):
    repo: str
    device: str = "cpu"
    compute_type: str = "int8"
    language: str = "zh"
    beam_size: int = 3
    vad_filter: bool = True


class OcrSettings(BaseModel):
    engine: str = "rapidocr-onnxruntime"
    sample_ms: int = 2000
    force_ms: int = 10000
    mean_abs_diff: float = 0.04
    min_confidence: float = 0.55
    max_long_edge_px: int = 1600


class EmbeddingSettings(BaseModel):
    repo: str = "BAAI/bge-small-zh-v1.5"
    device: str = "cpu"
    query_prefix: str = "为这个句子生成表示以用于检索相关文章："
    max_chunk_tokens: int = 384
    overlap_tokens: int = 32
    normalize_embeddings: bool = True


class ExtensionSettings(BaseModel):
    """Optional external LLM API used only for the "拓展题" tier.

    The API key is never stored here or in config.json; it is read from the
    environment variable named by ``api_key_env`` (normally loaded from .env).
    """

    enabled: bool = True
    provider: str = "openai_compatible"
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"
    api_key_env: str = "TIMESEEK_LLM_API_KEY"
    max_tokens: int = 1800
    timeout_s: int = 120


class RankSettings(BaseModel):
    window_ms: int = 12000
    step_ms: int = 6000
    dedup_ms: int = 8000
    preroll_ms: int = 1000
    strong_weight: float = 0.8
    top_k: int = 3
    thresholds: dict[str, float | None] = Field(
        default_factory=lambda: {"keyword": None, "asr": None, "ocr": None, "fusion": None}
    )


class Settings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8000
    offline: bool = True
    enable_qa: bool = False
    max_upload_bytes: int = 1073741824
    max_duration_ms: int = 3600000
    workers: int = 1
    asr: AsrSettings
    ocr: OcrSettings
    embedding: EmbeddingSettings
    extension: ExtensionSettings = Field(default_factory=ExtensionSettings)
    rank: RankSettings
    models_dir: str = "models"
    data_dir: str = "data"
    reports_dir: str = "reports"
    web_dist: str = "web/dist"
    hostname: str = "TimeSeek"
    version: str = APP_VERSION
    root_dir: str = str(ROOT)

    # ---- resolved paths -------------------------------------------------
    @property
    def root(self) -> Path:
        return Path(self.root_dir)

    @property
    def models_path(self) -> Path:
        return (self.root / self.models_dir).resolve()

    @property
    def data_path(self) -> Path:
        return (self.root / self.data_dir).resolve()

    @property
    def reports_path(self) -> Path:
        return (self.root / self.reports_dir).resolve()

    @property
    def web_dist_path(self) -> Path:
        return (self.root / self.web_dist).resolve()

    @property
    def db_path(self) -> Path:
        return self.data_path / "timeseek.db"

    @property
    def videos_path(self) -> Path:
        return self.data_path / "videos"

    @property
    def sources_path(self) -> Path:
        return self.data_path / "sources"

    @property
    def uploads_path(self) -> Path:
        return self.data_path / "uploads"

    @property
    def logs_path(self) -> Path:
        return self.data_path / "logs"

    # ---- model revisions ------------------------------------------------
    def model_revisions(self) -> dict:
        rec_path = self.models_path / "models.json"
        out = {"asr": "unrecorded", "embed": "unrecorded"}
        if rec_path.exists():
            try:
                rec = json.loads(rec_path.read_text(encoding="utf-8"))
                models = rec.get("models", {})
                for key in ("asr", "embed"):
                    entry = models.get(key, {})
                    if entry.get("revision"):
                        out[key] = entry["revision"]
            except (OSError, ValueError):
                pass
        return out

    def pipeline_config(self) -> dict:
        """Configuration that affects index content or ranking results.

        Included in revisions / calibration identity. Excludes host/port/paths.
        """
        revs = self.model_revisions()
        return {
            "pipeline_version": PIPELINE_VERSION,
            "asr": {
                "repo": self.asr.repo,
                "revision": revs["asr"],
                "device": self.asr.device,
                "compute_type": self.asr.compute_type,
                "language": self.asr.language,
                "beam_size": self.asr.beam_size,
                "vad_filter": self.asr.vad_filter,
            },
            "ocr": {
                "engine": self.ocr.engine,
                "sample_ms": self.ocr.sample_ms,
                "force_ms": self.ocr.force_ms,
                "mean_abs_diff": self.ocr.mean_abs_diff,
                "min_confidence": self.ocr.min_confidence,
                "max_long_edge_px": self.ocr.max_long_edge_px,
            },
            "embedding": {
                "repo": self.embedding.repo,
                "revision": revs["embed"],
                "device": self.embedding.device,
                "query_prefix": self.embedding.query_prefix,
                "max_chunk_tokens": self.embedding.max_chunk_tokens,
                "overlap_tokens": self.embedding.overlap_tokens,
                "normalize_embeddings": self.embedding.normalize_embeddings,
            },
            "rank": {
                "window_ms": self.rank.window_ms,
                "step_ms": self.rank.step_ms,
                "dedup_ms": self.rank.dedup_ms,
                "preroll_ms": self.rank.preroll_ms,
                "strong_weight": self.rank.strong_weight,
            },
        }

    @property
    def config_hash(self) -> str:
        blob = json.dumps(self.pipeline_config(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]

    def apply_offline_env(self) -> None:
        """When offline, stop HuggingFace libraries from reaching the network."""
        if self.offline:
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
            os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
            os.environ.setdefault("HF_DATASETS_OFFLINE", "1")
            os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")


def _deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def _load_env_file(path: Path) -> None:
    """Load KEY=VALUE pairs from a local .env file without overriding the process env.

    Kept deliberately small (no dependency): comments, ``export`` prefixes,
    quoted values and blank lines are handled. The file is gitignored and is
    only read from the project root at startup.
    """
    if not path.is_file():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key or ""):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        else:
            value = re.sub(r"\s+#.*$", "", value)
        os.environ.setdefault(key, value)


def load_settings(root: str | os.PathLike | None = None, config_path: str | os.PathLike | None = None) -> Settings:
    """Load config.json at project root (or a custom config file) and validate it."""
    root_path = Path(root).resolve() if root is not None else ROOT
    # Local secrets (e.g. TIMESEEK_LLM_API_KEY) live in .env and never in Git.
    _load_env_file(root_path / ".env")
    cfg_path = Path(config_path).resolve() if config_path is not None else root_path / "config.json"
    data = json.loads(json.dumps(DEFAULT_CONFIG))
    if cfg_path.exists():
        try:
            override = json.loads(cfg_path.read_text(encoding="utf-8"))
        except ValueError as exc:  # pragma: no cover - operator error
            raise SystemExit(f"配置文件不是合法 JSON: {cfg_path}: {exc}")
        data = _deep_merge(data, override)
    data["root_dir"] = str(root_path)
    settings = Settings.model_validate(data)
    settings.apply_offline_env()
    return settings
