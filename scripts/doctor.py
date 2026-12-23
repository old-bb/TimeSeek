# -*- coding: utf-8 -*-
"""Environment / model self-check for TimeSeek (no network in --offline mode).

Run:
    python -m scripts.doctor --offline
    python -m scripts.doctor --offline --video samples/local/demo.mp4
Exit code 0 only if all checked items pass.
"""
from __future__ import annotations

import argparse
import io
import os
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import load_settings  # noqa: E402


def main(argv=None) -> int:
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true", help="assert offline model loading only")
    ap.add_argument("--video", default=None, help="optional video path for decode/probe check")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--skip-asr", action="store_true", help="skip ASR load/inference check (slow)")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    settings = load_settings(root=root)
    if args.offline:
        settings.offline = True
        settings.apply_offline_env()
    print("=" * 66)
    print("TimeSeek doctor")
    print("=" * 66)
    print(f"root            : {root}")
    print(f"python          : {sys.version.split()[0]}  ({sys.executable})")
    print(f"platform        : {platform.platform()}")
    print(f"config_hash     : {settings.config_hash}")
    print(f"offline mode    : {settings.offline}   HF_HUB_OFFLINE={os.environ.get('HF_HUB_OFFLINE', '<unset>')}")
    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, bool(ok), detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  — {detail}" if detail else ""))

    # --- packages ---
    versions = {}
    try:
        import torch

        versions["torch"] = torch.__version__
        versions["cuda_available"] = bool(torch.cuda.is_available())
        versions["gpu"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    except Exception as exc:  # noqa: BLE001
        versions["torch"] = f"import failed: {exc}"
    for mod in ("faster_whisper", "ctranslate2", "rapidocr_onnxruntime", "sentence_transformers", "av", "fastapi", "uvicorn", "pydantic"):
        try:
            m = __import__(mod)
            versions[mod] = getattr(m, "__version__", "installed")
        except Exception as exc:  # noqa: BLE001
            versions[mod] = f"import failed: {exc}"
    print("versions        : " + ", ".join(f"{k}={v}" for k, v in versions.items() if k not in ("gpu",)))
    if versions.get("gpu"):
        print(f"gpu             : {versions['gpu']} (CUDA available; default pipeline still CPU per config)")
    required_mods = ("faster_whisper", "rapidocr_onnxruntime", "sentence_transformers", "av", "fastapi", "uvicorn")
    missing_mods = [m for m in required_mods if str(versions.get(m, "")).startswith("import failed")]
    check("Python 依赖可导入", not missing_mods, "缺少/导入失败: " + ", ".join(missing_mods) if missing_mods else "faster-whisper / rapidocr / sentence-transformers / av / fastapi / uvicorn")

    # --- directories ---
    ok_dirs = True
    details = []
    for p in (settings.data_path, settings.reports_path, settings.logs_path, settings.models_path):
        try:
            p.mkdir(parents=True, exist_ok=True)
            probe = p / f".write_test_{os.getpid()}"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            details.append(f"{p.name}=OK")
        except OSError as exc:
            ok_dirs = False
            details.append(f"{p.name}=FAIL({exc})")
    check("数据/报告/模型目录可读写", ok_dirs, "，".join(details))

    # --- model files ---
    from app.services.models import ModelManager

    mm = ModelManager(settings)
    ready = mm.readiness()
    check("模型文件就绪（ASR/OCR/向量）", all(ready.values()), f"{ready}")
    revs = settings.model_revisions()
    rec_path = settings.models_path / "models.json"
    check("models.json 记录模型修订号", rec_path.exists() and all(v != "unrecorded" for v in revs.values()), f"asr={revs['asr'][:12]}… embed={revs['embed'][:12]}…")

    # --- embedding load/encode ---
    if ready["embed_ready"]:
        try:
            t0 = time.perf_counter()
            m = mm.get_embed()
            v = mm.embed_texts(["早停 Early Stopping 耐心值 5", "训练集、验证集与测试集"], is_query=False)
            import numpy as np

            norms = np.linalg.norm(v, axis=1)
            ok = v.ndim == 2 and v.shape[1] == int(m.get_sentence_embedding_dimension()) and np.all(np.isfinite(v)) and np.allclose(norms, 1.0, atol=1e-2)
            check("BGE 向量模型本地加载与编码", ok, f"dim={v.shape[1]}, norms={[round(float(x), 4) for x in norms]}, {time.perf_counter() - t0:.1f}s")
        except Exception as exc:  # noqa: BLE001
            check("BGE 向量模型本地加载与编码", False, f"{type(exc).__name__}: {exc}")
    else:
        check("BGE 向量模型本地加载与编码", False, "模型文件缺失")

    # --- OCR ---
    if ready["ocr_ready"]:
        try:
            from PIL import Image, ImageDraw, ImageFont

            img = Image.new("RGB", (960, 300), "white")
            d = ImageDraw.Draw(img)
            font = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 52)
            d.text((40, 60), "TimeSeek 模型检查", font=font, fill=(20, 20, 50))
            d.text((40, 160), "早停 Early Stopping 耐心值 5", font=font, fill=(20, 20, 50))
            eng = mm.get_ocr()
            t0 = time.perf_counter()
            res, _ = eng(img)
            text = " ".join(str(x[1]) for x in (res or []))
            ok = bool(res) and ("TimeSeek" in text or "模型" in text) and "Early" in text
            check("RapidOCR 本地读字", ok, f"读到 {len(res or [])} 行: {text[:80]!r} ({time.perf_counter() - t0:.2f}s)")
        except Exception as exc:  # noqa: BLE001
            check("RapidOCR 本地读字", False, f"{type(exc).__name__}: {exc}")
    else:
        check("RapidOCR 本地读字", False, "rapidocr-onnxruntime 未安装")

    # --- ASR ---
    if ready["asr_ready"] and not args.skip_asr:
        try:
            import numpy as np

            t0 = time.perf_counter()
            model = mm.get_asr()
            load_s = time.perf_counter() - t0
            t0 = time.perf_counter()
            segs, info = model.transcribe(np.zeros(16000, dtype=np.float32), language=settings.asr.language, beam_size=1, vad_filter=False)
            list(segs)
            check("Whisper 本地加载与推理", True, f"load={load_s:.1f}s, silent-1s inference={time.perf_counter() - t0:.1f}s, device={settings.asr.device}/{settings.asr.compute_type}")
        except Exception as exc:  # noqa: BLE001
            check("Whisper 本地加载与推理", False, f"{type(exc).__name__}: {exc}")
    elif not args.skip_asr:
        check("Whisper 本地加载与推理", False, "模型文件缺失")

    # --- media probe ---
    video_path = Path(args.video) if args.video else (root / "samples" / "local" / "demo.mp4")
    if video_path.exists():
        try:
            from app.services.media import decode_audio_16k, probe_media

            info = probe_media(video_path)
            audio, off = decode_audio_16k(video_path)
            detail = f"{video_path.name}: {info['duration_ms']}ms, {info['video_codec']}/{info['audio_codec']}, {info['width']}x{info['height']}, audio={None if audio is None else round(len(audio) / 16000, 1)}s, offset={off}ms"
            check("PyAV 探测与音轨解码", True, detail)
        except Exception as exc:  # noqa: BLE001
            check("PyAV 探测与音轨解码", False, f"{type(exc).__name__}: {exc}")
    else:
        print(f"[SKIP] 未找到样片 {video_path}（可选：--video 指定已有 MP4）")

    failed = [r for r in results if not r[1]]
    print("-" * 66)
    print(f"DOCTOR {'PASS' if not failed else 'FAIL'}  ({len(results) - len(failed)}/{len(results)} checks passed)")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
