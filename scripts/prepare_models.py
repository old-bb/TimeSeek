# -*- coding: utf-8 -*-
"""Download TimeSeek local models (first-time online preparation) and record revisions.

Usage:
    python -m scripts.prepare_models --root models
    python -m scripts.prepare_models --root models --endpoint https://hf-mirror.com
    python -m scripts.prepare_models --root models --only asr
    python -m scripts.prepare_models --root models --verify   # no network, local check only

The app itself never downloads models; it loads these local directories.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODELS = {
    "asr": {
        "repo": "Systran/faster-whisper-small",
        "dir": "faster-whisper-small",
        "required": ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"],
        "allow_patterns": None,
    },
    "embed": {
        "repo": "BAAI/bge-small-zh-v1.5",
        "dir": "bge-small-zh-v1.5",
        "required": ["config.json", "model.safetensors", "tokenizer.json", "1_Pooling/config.json"],
        "allow_patterns": [
            "*.json", "*.txt", "*.safetensors", "1_Pooling/*", "README.md",
        ],
    },
}


def _record_path(root: Path) -> Path:
    return root / "models.json"


def load_record(root: Path) -> dict:
    p = _record_path(root)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"models": {}}


def verify_local(root: Path, keys=None) -> tuple[bool, list[str]]:
    """Check that required files exist for each model; no network."""
    rec = load_record(root)
    ok = True
    problems: list[str] = []
    for key, spec in DEFAULT_MODELS.items():
        if keys and key not in keys:
            continue
        d = root / spec["dir"]
        missing = [name for name in spec["required"] if not (d / name).exists()]
        entry = rec.get("models", {}).get(key, {})
        if missing:
            ok = False
            problems.append(f"{key}: missing {missing} under {d}")
        if not entry.get("revision"):
            ok = False
            problems.append(f"{key}: models.json has no recorded revision")
    return ok, problems


def download(root: Path, endpoint: str | None, keys: list[str] | None, force: bool = False) -> int:
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    from huggingface_hub import HfApi, snapshot_download

    root.mkdir(parents=True, exist_ok=True)
    rec = load_record(root)
    rec.setdefault("models", {})
    api = HfApi(endpoint=endpoint) if endpoint else HfApi()
    failed = 0
    for key, spec in DEFAULT_MODELS.items():
        if keys and key not in keys:
            continue
        dest = root / spec["dir"]
        existing = rec["models"].get(key, {})
        already = bool(existing.get("revision")) and all((dest / name).exists() for name in spec["required"])
        if not force and already:
            print(f"[skip] {key}: already prepared ({existing.get('repo')} @ {existing.get('revision')})")
            continue
        try:
            info = api.model_info(spec["repo"], revision="main")
            sha = info.sha
            print(f"[download] {key}: {spec['repo']} @ {sha} -> {dest}", flush=True)
            kwargs = dict(
                repo_id=spec["repo"],
                revision=sha,
                local_dir=str(dest),
                local_dir_use_symlinks=False,
                endpoint=endpoint,
            )
            if spec.get("allow_patterns"):
                kwargs["allow_patterns"] = spec["allow_patterns"]
            snapshot_download(**kwargs)
            files = []
            total = 0
            for f in sorted(dest.rglob("*")):
                if f.is_file() and ".cache" not in f.parts and f.name != ".gitattributes":
                    files.append(str(f.relative_to(dest)).replace("\\", "/"))
                    total += f.stat().st_size
            rec["models"][key] = {
                "repo": spec["repo"],
                "revision": sha,
                "local_dir": spec["dir"],
                "endpoint": endpoint or "https://huggingface.co",
                "downloaded_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
                "files": files,
                "total_bytes": total,
            }
            _record_path(root).write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
            missing = [name for name in spec["required"] if not (dest / name).exists()]
            if missing:
                print(f"[warn] {key}: required files missing after download: {missing}")
                failed += 1
            else:
                print(f"[ok] {key}: {total/1e6:.1f} MB, {len(files)} files, revision {sha}", flush=True)
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"[fail] {key}: {type(exc).__name__}: {exc}", flush=True)
    return 1 if failed else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(ROOT / "models"), help="local model root (default: <project>/models)")
    ap.add_argument("--endpoint", default=os.environ.get("HF_ENDPOINT", "https://hf-mirror.com"),
                    help="HuggingFace endpoint; use empty string for official site")
    ap.add_argument("--only", default="all", choices=["all", "asr", "embed"])
    ap.add_argument("--force", action="store_true", help="re-download even if recorded")
    ap.add_argument("--verify", action="store_true", help="only verify local files, no network")
    args = ap.parse_args(argv)
    root = Path(args.root)
    keys = None if args.only == "all" else [args.only]
    if args.verify:
        ok, problems = verify_local(root, keys)
        for p in problems:
            print("[problem]", p)
        print("VERIFY", "PASS" if ok else "FAIL", root)
        return 0 if ok else 1
    endpoint = args.endpoint or None
    rc = download(root, endpoint, keys, force=args.force)
    ok, problems = verify_local(root, keys)
    for p in problems:
        print("[problem]", p)
    print("VERIFY", "PASS" if ok else "FAIL", root)
    return 0 if rc == 0 and ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
