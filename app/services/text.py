# -*- coding: utf-8 -*-
"""Text normalisation and lexical similarity helpers."""
from __future__ import annotations

import re
import unicodedata

_WS = re.compile(r"\s+")


def normalize_text(text: str | None) -> str:
    """NFKC + lowercase (Latin) + collapsed whitespace.

    Keeps digits, negation words and operators; only whitespace shape is normalised.
    """
    s = unicodedata.normalize("NFKC", text or "")
    s = s.lower()
    s = _WS.sub(" ", s).strip()
    return s


def compact_text(text: str | None) -> str:
    """Whitespace-free form used for character n-gram overlap."""
    return normalize_text(text).replace(" ", "")


def bigram_set(text: str | None) -> set[str]:
    """Character bigram set of a compacted string. Single-char strings -> char set."""
    t = compact_text(text)
    if len(t) <= 1:
        return set(t)
    return {t[i : i + 2] for i in range(len(t) - 1)}


def query_gram_set(query: str) -> tuple[set[str], bool]:
    """Return (grams, is_single_char_query).

    "单字查询双方按单字": for a one-character query both sides are compared as
    character sets; otherwise both sides use character bigrams.
    """
    q = compact_text(query)
    if len(q) <= 1:
        return set(q), True
    return {q[i : i + 2] for i in range(len(q) - 1)}, False


def jaccard_score(query: str, text: str | None, *, q_grams: set[str] | None = None, single: bool | None = None) -> float:
    """Character n-gram Jaccard between a query and a unit text.

    Empty sets on either side score 0. This is a lexical, deterministic signal
    (no model involved), used by `keyword` mode.
    """
    if q_grams is None or single is None:
        q_grams, single = query_gram_set(query)
    if not q_grams:
        return 0.0
    t = compact_text(text)
    if single:
        t_grams = set(t)
    else:
        t_grams = {t[i : i + 2] for i in range(len(t) - 1)} if len(t) >= 2 else set()
    if not t_grams:
        return 0.0
    inter = len(q_grams & t_grams)
    if inter == 0:
        return 0.0
    return inter / len(q_grams | t_grams)


def preview(text: str | None, limit: int = 120) -> str:
    s = (text or "").strip()
    return s if len(s) <= limit else s[: limit - 1] + "…"
