# -*- coding: utf-8 -*-
"""Remove Han–Latin/digit spaces, stray Markdown markers and automatic East-Asian/Latin spacing in deliverable DOCX files.

Run after any document builder. This applies to runbook, team and personal documents as well
as the main report (the main report is already normalized by its builder).
Inline Markdown markers (backticks and **) left in Word prose are stripped so that no raw
Markdown syntax survives into the printed documents.
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "交付材料"


def is_han(ch: str) -> bool:
    return "\u3400" <= ch <= "\u9fff"


def is_alnum(ch: str) -> bool:
    return bool(ch) and ch.isascii() and (ch.isalnum() or ch == "%")


def normalize_paragraph(p_el) -> None:
    nodes = list(p_el.iter(qn("w:t")))
    if not nodes:
        return
    texts = [(n.text or "").replace("`", "").replace("**", "") for n in nodes]
    chars: list[tuple[str, int]] = []
    for idx, text in enumerate(texts):
        for ch in text:
            chars.append((ch, idx))
    remove = [False] * len(chars)
    i = 0
    while i < len(chars):
        if chars[i][0] in " \t\u3000":
            j = i
            while j < len(chars) and chars[j][0] in " \t\u3000":
                j += 1
            k = i - 1
            while k >= 0 and chars[k][0] in " \t\u3000":
                k -= 1
            prev = chars[k][0] if k >= 0 else ""
            nxt = chars[j][0] if j < len(chars) else ""
            if (is_han(prev) and is_alnum(nxt)) or (is_alnum(prev) and is_han(nxt)):
                for x in range(i, j):
                    remove[x] = True
            i = j
        else:
            i += 1
    parts = [""] * len(texts)
    for (ch, idx), rem in zip(chars, remove):
        if not rem:
            parts[idx] += ch
    for node, new in zip(nodes, parts):
        if (node.text or "") != new:
            node.text = new

    pPr = p_el.find(qn("w:pPr"))
    if pPr is None:
        pPr = OxmlElement("w:pPr")
        p_el.insert(0, pPr)
    successors = [
        "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
        "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
        "w:textDirection", "w:textAlignment", "w:textboxTightWrap", "w:outlineLvl",
        "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
    ]
    successor_tags = {qn(x) for x in successors}
    for tag in ("w:autoSpaceDE", "w:autoSpaceDN"):
        el = pPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            idx = len(pPr)
            for i, child in enumerate(pPr):
                if child.tag in successor_tags:
                    idx = i
                    break
            pPr.insert(idx, el)
        el.set(qn("w:val"), "0")


def sanitize(path: Path) -> None:
    doc = Document(str(path))
    parts = [doc.element.body]
    for sec in doc.sections:
        parts += [
            sec.header._element, sec.footer._element,
            sec.first_page_header._element, sec.first_page_footer._element,
        ]
    for root in parts:
        for p_el in root.iter(qn("w:p")):
            normalize_paragraph(p_el)
    doc.save(str(path))


if __name__ == "__main__":
    files = sorted(OUT.glob("*.docx"))
    for f in files:
        sanitize(f)
        print("sanitized", f.name)
