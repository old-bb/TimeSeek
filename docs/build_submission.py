# -*- coding: utf-8 -*-
"""Package the complete source ZIP for course submission.

Run:  python docs/build_submission.py
Output: 交付材料/07组_TimeSeek知识时光机_完整源代码.zip

Excludes: virtualenv, node_modules, model weights, runtime DB/index caches,
audio/slide build caches, and the 交付材料 folder itself.

The source package ships the current builders only; obsolete draft builders,
old figure sets and superseded tutorial PDFs stay in local history.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "交付材料"
OUT.mkdir(parents=True, exist_ok=True)
TARGET = OUT / "07组_TimeSeek知识时光机_完整源代码.zip"

TOP_FILES = ["README.md", "PROGRESS.md", "DEPLOY.md", "requirements.txt", "requirements-lock.txt", "config.json", ".env.example", "pytest.ini", ".gitignore", "启动演示.bat"]
TREES = {
    "app": ["__pycache__", ".pytest_cache"],
    "scripts": ["__pycache__", ".pytest_cache"],
    "tests": ["__pycache__", ".pytest_cache"],
    "docs": ["__pycache__"],
    "samples": [],
    "reports": [],
    "data": [],
}
DATA_FILES = ["questions.jsonl", "videos.json"]
WEB_EXCLUDE_PARTS = {"node_modules", ".vite", "__pycache__"}
WEB_EXCLUDE_NAMES = {"_npm-install.log"}
WORK_MEDIA_FILES = ["build_samples.py", "build_questions.py", "asr_check.py", "verify_samples.py", "scripts.json", "question_drafts.jsonl", "asr_check.md"]
DOC_EXCLUDE_FILES = {
    "build_ppt.py",
    "build_ppt_v2.py",
    "build_report_v2.py",
    "build_report_v3.py",
    "make_figures.py",
    "make_figures_v2.py",
    "toc_pages_v3.json",
    "组员离线包使用教程.pdf",
    "handoff/PROGRESS.template.md",
}
DOC_EXCLUDE_DIRS = ("figures/", "figures_v2/")


def add(zf: zipfile.ZipFile, rel: str, arc: str | None = None) -> None:
    p = ROOT / rel
    if not p.is_file():
        print("  [warn] missing", rel)
        return
    zf.write(p, arc or rel)


def main() -> None:
    if TARGET.exists():
        TARGET.unlink()
    files: list[tuple[str, str]] = []  # (abs rel, arc prefix)
    for f in TOP_FILES:
        files.append((f, f))
    for tree, excludes in TREES.items():
        base = ROOT / tree
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(ROOT).as_posix()
            if any(part in excludes for part in p.parts):
                continue
            if p.suffix in (".pyc", ".pyo") or p.name == ".DS_Store":
                continue
            if tree == "data":
                if p.parent == ROOT / "data" and p.name in DATA_FILES:
                    pass
                elif p.parent == ROOT / "data" / "real_ext_v1" and p.name in ("questions.jsonl", "videos.json", "meta.json", "README.md"):
                    pass
                else:
                    continue
            if tree == "samples":
                if p.parent.name == "local" and p.suffix.lower() == ".mp4":
                    pass
                elif p.parent == ROOT / "samples" and p.name in ("manifest.json", "README.md"):
                    pass
                else:
                    continue
            if tree == "reports":
                if p.name.startswith("."):
                    continue
            if tree == "docs":
                rel_doc = p.relative_to(base).as_posix()
                if rel_doc in DOC_EXCLUDE_FILES or rel_doc.startswith(DOC_EXCLUDE_DIRS):
                    continue
            files.append((rel, rel))
    # web: everything except node_modules / temp logs
    for p in sorted((ROOT / "web").rglob("*")):
        if not p.is_file():
            continue
        if any(part in WEB_EXCLUDE_PARTS for part in p.parts):
            continue
        if p.name in WEB_EXCLUDE_NAMES or p.suffix in (".pyc", ".log"):
            continue
        files.append((p.relative_to(ROOT).as_posix(), p.relative_to(ROOT).as_posix()))
    # selected _work/media sources
    for name in WORK_MEDIA_FILES:
        files.append((f"_work/media/{name}", f"_work/media/{name}"))
    # models metadata only
    files.append(("models/models.json", "models/models.json"))
    # include generated Word/PPT drafts + submission readme (but not the ZIP itself)
    for p in sorted((ROOT / "交付材料").iterdir()):
        if p.name.startswith("~$"):
            continue
        if p.is_file() and p.suffix in (".docx", ".pptx", ".md"):
            files.append((f"交付材料/{p.name}", f"交付材料/{p.name}"))
    # dedupe preserve order
    seen = set()
    uniq = []
    for rel, arc in files:
        if rel in seen:
            continue
        seen.add(rel)
        uniq.append((rel, arc))

    print(f"packing {len(uniq)} files -> {TARGET}")
    with zipfile.ZipFile(TARGET, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel, arc in uniq:
            zf.write(ROOT / rel, arc)
    size = TARGET.stat().st_size
    print(f"done: {size/1024/1024:.1f} MB, {len(uniq)} files")
    # summary by top-level dir
    from collections import defaultdict
    agg: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    with zipfile.ZipFile(TARGET) as zf:
        for info in zf.infolist():
            top = info.filename.split("/")[0] if "/" in info.filename else "(top)"
            agg[top][0] += 1
            agg[top][1] += info.file_size
    for k in sorted(agg):
        print(f"  {k:<16} {agg[k][0]:>4} files  {agg[k][1]/1024/1024:>7.1f} MB raw")
    # integrity
    with zipfile.ZipFile(TARGET) as zf:
        bad = zf.testzip()
    print("integrity:", "OK" if bad is None else f"BAD {bad}")


if __name__ == "__main__":
    main()
