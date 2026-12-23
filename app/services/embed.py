# -*- coding: utf-8 -*-
"""Chunking and embedding of evidence units (BGE-small-zh-v1.5)."""
from __future__ import annotations

from typing import Any

import numpy as np

from ..config import EmbeddingSettings


def chunk_text(tokenizer: Any, text: str, max_tokens: int = 384, overlap_tokens: int = 32) -> list[str]:
    """Split one unit text by tokenizer tokens with overlap; short text stays whole."""
    text = text or ""
    if not text.strip():
        return []
    ids = tokenizer.encode(text, add_special_tokens=False)
    if len(ids) <= max_tokens:
        return [text]
    overlap = max(0, min(int(overlap_tokens), int(max_tokens) - 1))
    stride = int(max_tokens) - overlap
    chunks: list[str] = []
    start = 0
    while start < len(ids):
        piece = ids[start : start + int(max_tokens)]
        chunks.append(tokenizer.decode(piece, skip_special_tokens=True))
        if start + int(max_tokens) >= len(ids):
            break
        start += stride
    return chunks


def build_embeddings(model_manager: Any, units: list[dict], cfg: EmbeddingSettings) -> tuple[np.ndarray, list[dict]]:
    """Encode every unit (chunked); returns (vectors float32 [N,d], row_ids).

    Mutates each unit's `row_no` to the index of its first row (-1 if it had no
    embeddable text). Vector row i belongs to `row_ids[i]["unit_id"]`.
    """
    model = model_manager.get_embed()
    tokenizer = model.tokenizer
    chunk_texts: list[str] = []
    row_ids: list[dict] = []
    for u in units:
        u["row_no"] = -1
        chunks = chunk_text(tokenizer, u.get("norm_text") or u.get("text") or "", cfg.max_chunk_tokens, cfg.overlap_tokens)
        if not chunks:
            continue
        u["row_no"] = len(chunk_texts)
        for j, c in enumerate(chunks):
            chunk_texts.append(c)
            row_ids.append({"row": len(row_ids), "unit_id": u["unit_id"], "chunk": j})
    if not chunk_texts:
        dim = int(model.get_sentence_embedding_dimension() or 0)
        return np.zeros((0, dim), dtype=np.float32), []
    vectors = model_manager.embed_texts(chunk_texts, is_query=False)
    vectors = np.asarray(vectors, dtype=np.float32)
    if vectors.ndim != 2 or vectors.shape[0] != len(row_ids):
        raise RuntimeError(f"向量行数与 ID 数不一致: {vectors.shape} vs {len(row_ids)}")
    if not np.all(np.isfinite(vectors)):
        raise RuntimeError("向量包含非有限值")
    # Validate unit norm (BGE retrieval uses dot product == cosine after L2 norm).
    norms = np.linalg.norm(vectors, axis=1)
    if len(norms):
        bad = int(np.sum(np.abs(norms - 1.0) > 1e-2))
        if bad:
            # Normalise defensively; record nothing silently - vectors remain valid.
            vectors = vectors / np.maximum(norms[:, None], 1e-12)
    return vectors.astype(np.float32), row_ids
