# -*- coding: utf-8 -*-
"""Lazy, local-only model loading (ASR, OCR, embedding).

The application never downloads models while serving. Missing models make
`*_ready` false and raise MODEL_NOT_READY at the point of use.
"""
from __future__ import annotations

import importlib.util
import threading
from pathlib import Path

from ..config import Settings
from ..errors import AppError


class ModelManager:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._lock = threading.RLock()
        self._asr = None
        self._embed = None
        self._ocr = None

    # ---------------- readiness ----------------
    @property
    def asr_dir(self) -> Path:
        return self.settings.models_path / "faster-whisper-small"

    @property
    def embed_dir(self) -> Path:
        return self.settings.models_path / "bge-small-zh-v1.5"

    def asr_ready(self) -> bool:
        d = self.asr_dir
        return all((d / name).exists() for name in ("model.bin", "config.json", "tokenizer.json"))

    def embed_ready(self) -> bool:
        d = self.embed_dir
        weights = (d / "model.safetensors").exists() or (d / "pytorch_model.bin").exists()
        return weights and (d / "config.json").exists() and (d / "tokenizer.json").exists() or (
            weights and (d / "config.json").exists() and (d / "vocab.txt").exists()
        )

    def ocr_ready(self) -> bool:
        try:
            return importlib.util.find_spec("rapidocr_onnxruntime") is not None
        except (ImportError, ValueError):
            return False

    def readiness(self) -> dict:
        return {
            "asr_ready": self.asr_ready(),
            "ocr_ready": self.ocr_ready(),
            "embed_ready": self.embed_ready(),
        }

    # ---------------- loading ----------------
    def get_asr(self):
        if self._asr is not None:
            return self._asr
        with self._lock:
            if self._asr is not None:
                return self._asr
            if not self.asr_ready():
                raise AppError(
                    "MODEL_NOT_READY",
                    f"语音模型未就绪：缺少 {self.asr_dir}。请运行 python -m scripts.prepare_models --root models",
                    503,
                    retryable=True,
                )
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:  # pragma: no cover
                raise AppError("MODEL_NOT_READY", f"缺少 faster-whisper 依赖：{exc}", 503, retryable=True) from exc
            cfg = self.settings.asr
            model = WhisperModel(
                str(self.asr_dir),
                device=cfg.device,
                compute_type=cfg.compute_type,
                local_files_only=True,
            )
            self._asr = model
            return model

    def get_embed(self):
        if self._embed is not None:
            return self._embed
        with self._lock:
            if self._embed is not None:
                return self._embed
            if not self.embed_ready():
                raise AppError(
                    "MODEL_NOT_READY",
                    f"向量模型未就绪：缺少 {self.embed_dir}。请运行 python -m scripts.prepare_models --root models",
                    503,
                    retryable=True,
                )
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:  # pragma: no cover
                raise AppError("MODEL_NOT_READY", f"缺少 sentence-transformers 依赖：{exc}", 503, retryable=True) from exc
            self.settings.apply_offline_env()
            cfg = self.settings.embedding
            try:
                model = SentenceTransformer(str(self.embed_dir), device=cfg.device, local_files_only=True)
            except TypeError:  # older signature without local_files_only
                model = SentenceTransformer(str(self.embed_dir), device=cfg.device)
            self._embed = model
            return model

    def get_ocr(self):
        if self._ocr is not None:
            return self._ocr
        with self._lock:
            if self._ocr is not None:
                return self._ocr
            if not self.ocr_ready():
                raise AppError("MODEL_NOT_READY", "OCR 引擎未安装（rapidocr-onnxruntime）", 503, retryable=True)
            try:
                from rapidocr_onnxruntime import RapidOCR
            except ImportError as exc:  # pragma: no cover
                raise AppError("MODEL_NOT_READY", f"缺少 RapidOCR 依赖：{exc}", 503, retryable=True) from exc
            self._ocr = RapidOCR()
            return self._ocr

    # ---------------- high-level helpers ----------------
    def embed_texts(self, texts: list[str], *, is_query: bool = False) -> "object":
        """Return float32 normalized embeddings (n, dim) using the BGE model."""
        import numpy as np

        if not texts:
            model = self.get_embed()
            dim = int(model.get_sentence_embedding_dimension() or 0)
            return np.zeros((0, dim), dtype=np.float32)
        model = self.get_embed()
        cfg = self.settings.embedding
        with self._lock:
            if is_query:
                payload = [cfg.query_prefix + t for t in texts]
            else:
                payload = list(texts)
            vecs = model.encode(
                payload,
                batch_size=32,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=bool(cfg.normalize_embeddings),
            )
        arr = np.asarray(vecs, dtype=np.float32)
        if not np.all(np.isfinite(arr)):  # pragma: no cover - defensive
            raise AppError("EMBED_FAILED", "向量编码结果包含非有限值", 500, retryable=True)
        return arr
