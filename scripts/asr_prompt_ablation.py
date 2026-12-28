# -*- coding: utf-8 -*-
"""Dev-only ASR domain-prompt ablation (Whisper-small, faster-whisper 1.2.1).

Compares the frozen baseline ASR against two domain-bias variants on the two *dev*
videos (demo + lecture_main) only:
  - prompt:   initial_prompt with a course glossary
  - hotwords: hotwords list of domain terms
For each variant we report: (1) character error rate (CER) against the TTS narration
reference in _work/media/scripts.json; (2) character-bigram coverage of the four dev
"exact" questions inside their target intervals; (3) dev-only retrieval metrics when the
alternate ASR units replace the baseline ASR units (OCR & thresholds unchanged).

Nothing here modifies test_frozen_v1, the frozen thresholds, or the production index.
Run: python -m scripts.asr_prompt_ablation --variants prompt,hotwords --videos demo,lecture_main
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.services.align import assign_window_units, build_units, build_windows, split_long_asr_segments  # noqa: E402
from app.services.embed import build_embeddings  # noqa: E402
from app.services.media import decode_audio_16k  # noqa: E402
from app.services.search import IndexBundle, SearchService  # noqa: E402
from app.container import ServiceContainer  # noqa: E402

OUT = ROOT / "reports" / "asr_prompt_ablation"
TRANS = OUT / "transcripts"
TRANS.mkdir(parents=True, exist_ok=True)
PROMPT = (
    "以下是机器学习课程的中文讲解，内容涉及模型评估、训练集、验证集、测试集、欠拟合、过拟合、"
    "偏差、方差、早停 Early Stopping、L2 正则化、L1 正则化、Dropout、数据增强、批归一化 Batch Normalization、"
    "学习率调度、余弦退火 Cosine Annealing、混淆矩阵、精确率、召回率、F1。"
)
# faster-whisper 1.2.1 expects a single string for hotwords (joined by spaces/commas).
HOTWORDS = (
    "Early Stopping, patience, Dropout, Batch Normalization, Cosine Annealing, "
    "L1, L2, F1, TP, FP, FN, TN, ReLU"
)
VARIANTS = {"prompt": {"initial_prompt": PROMPT}, "hotwords": {"hotwords": HOTWORDS}}


def _ms(sec: float) -> int:
    return int(round(float(sec) * 1000))


def run_transcribe(model, audio, duration_ms: int, offset_ms: int, cfg, extra: dict):
    """Same post-processing as app.services.asr.transcribe_audio, plus extra kwargs."""
    t0 = time.perf_counter()
    it, info = model.transcribe(
        audio, language=cfg.language, beam_size=cfg.beam_size, vad_filter=cfg.vad_filter,
        word_timestamps=True, condition_on_previous_text=False, **extra,
    )
    segments = []
    for seg in it:
        text = (seg.text or "").strip()
        if not text:
            continue
        start = max(0, _ms(seg.start) + offset_ms)
        end = min(int(duration_ms), _ms(seg.end) + offset_ms)
        if end <= start:
            continue
        words = []
        for w in getattr(seg, "words", None) or []:
            wt = w.word or ""
            if not wt:
                continue
            ws = max(0, _ms(w.start) + offset_ms)
            we = min(int(duration_ms), _ms(w.end) + offset_ms)
            if we <= ws:
                continue
            words.append({"word": wt, "start_ms": ws, "end_ms": we, "probability": round(float(getattr(w, "probability", 0.0) or 0.0), 4)})
        segments.append({"start_ms": start, "end_ms": end, "text": text, "words": words})
    segments.sort(key=lambda s: (s["start_ms"], s["end_ms"]))
    elapsed = int(round((time.perf_counter() - t0) * 1000))
    return segments, {"language": getattr(info, "language", cfg.language), "elapsed_ms": elapsed}


def norm(s: str) -> str:
    return re.sub(r"[^0-9a-zA-Z\u4e00-\u9fff]", "", (s or "").lower())


def grams(s: str) -> set[str]:
    s = norm(s)
    if len(s) < 2:
        return set(s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


class AltSearchService(SearchService):
    """SearchService whose bundles come from the alternate ASR units (same code path)."""

    def __init__(self, base: SearchService, alt_bundles: dict):
        super().__init__(base.settings, base.db, base.models, base.bundles)
        self._alt = alt_bundles

    def resolve_target(self, video_id, rev=None):
        return None, "alt", self._alt[video_id]


def metrics_for(questions: list[dict], search_fn) -> dict:
    out = {}
    for mode in ("keyword", "asr", "ocr", "fusion"):
        h1 = h3 = 0
        n_pos = 0
        statuses = {"ok": 0, "weak": 0, "empty": 0}
        for q in questions:
            if q["type"] == "absent":
                continue
            n_pos += 1
            res = search_fn(q, mode)
            anchor = res["hits"][0]["anchor_ms"] if res["hits"] else None
            ivs = q["intervals_ms"]
            hit1 = anchor is not None and any(a <= anchor < b for a, b in ivs)
            hit3 = any(any(a <= h["anchor_ms"] < b for a, b in ivs) for h in res["hits"][:3])
            h1 += int(hit1)
            h3 += int(hit3)
            statuses[res["status"]] = statuses.get(res["status"], 0) + 1
        out[mode] = {"hit_at_1": round(h1 / n_pos, 4) if n_pos else None,
                     "hit_at_3": round(h3 / n_pos, 4) if n_pos else None,
                     "hits1": h1, "hits3": h3, "n_positive": n_pos, "status_counts": statuses}
    return out


def main():
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", default="prompt,hotwords")
    ap.add_argument("--videos", default="demo,lecture_main")
    ap.add_argument("--stage", choices=["all", "transcribe", "evaluate"], default="all")
    args = ap.parse_args()
    variant_names = [v.strip() for v in args.variants.split(",") if v.strip()]
    videos = [v.strip() for v in args.videos.split(",") if v.strip()]

    settings = load_settings(root=ROOT)
    container = ServiceContainer(settings, run_worker=False)
    vmap = json.loads((ROOT / "data" / "videos.json").read_text(encoding="utf-8"))["videos"]

    # ---------------- stage 1: transcription (resumable per variant/video)
    if args.stage in ("all", "transcribe"):
        model = container.models.get_asr()
        for alias in videos:
            entry = vmap[alias]
            vid, rev = entry["video_id"], entry["rev"]
            base_dir = ROOT / "data" / "videos" / vid / rev
            manifest = json.loads((base_dir / "manifest.json").read_text(encoding="utf-8"))
            source = ROOT / entry["file"]
            audio, offset = decode_audio_16k(source)
            print(f"audio {alias}: {len(audio)/16000:.1f}s offset={offset} ref={base_dir}", flush=True)
            for vname in variant_names:
                path = TRANS / f"{vname}__{alias}.json"
                if path.exists():
                    print("skip existing", path.name, flush=True)
                    continue
                print(f"[{alias}/{vname}] transcribing...", flush=True)
                segs, info = run_transcribe(model, audio, manifest["duration_ms"], offset, settings.asr, VARIANTS[vname])
                split = split_long_asr_segments(segs, max_seg_ms=max(4000, min(10000, int(settings.rank.window_ms) - 2000)))
                rec = {"variant": vname, "video": alias, "video_id": vid, "rev": rev,
                       "duration_ms": manifest["duration_ms"], "offset_ms": offset,
                       "info": info, "segments_count": len(segs), "split_count": len(split),
                       "split_segments": [{"start_ms": int(s["start_ms"]), "end_ms": int(s["end_ms"]), "text": s["text"]} for s in split]}
                path.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
                print(f"[{alias}/{vname}] done: {len(segs)} segs -> {len(split)} units in {info['elapsed_ms']/1000:.1f}s; saved {path.name}", flush=True)
                # free the large raw segments list (words are not stored)
                del segs

    if args.stage == "transcribe":
        return

    # ---------------- stage 2: text metrics + dev retrieval evaluation
    scripts = json.loads((ROOT / "_work" / "media" / "scripts.json").read_text(encoding="utf-8"))["videos"]
    qs = [json.loads(l) for l in (ROOT / "data" / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    dev_qs = [q for q in qs if q["split"] == "dev"]
    exact_qs = [q for q in dev_qs if q["type"] == "exact"]

    def reference_text(alias):
        return "".join(s.get("narration", "") for s in scripts[alias]["slides"])

    baseline = {}
    for alias in videos:
        entry = vmap[alias]
        vid, rev = entry["video_id"], entry["rev"]
        base_dir = ROOT / "data" / "videos" / vid / rev
        units = [json.loads(l) for l in (base_dir / "units.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        raw_asr = [json.loads(l) for l in (base_dir / "asr.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        text = "".join(s["text"] for s in raw_asr)
        ref = reference_text(alias)
        dist = levenshtein(norm(text), norm(ref))
        baseline[alias] = {"cer": round(dist / max(1, len(norm(ref))), 4), "ref_chars": len(norm(ref)),
                           "asr_chars": len(norm(text)), "segments": len(raw_asr),
                           "units": len([u for u in units if u["kind"] == "asr"]), "text": text}

    results = {"meta": {
        "date": "2026-12-28", "dev_only": True,
        "note": "仅用 demo + lecture_main（dev）做领域提示消融；不触碰 test_frozen_v1、阈值、生产索引与 config_hash。",
        "prompt": PROMPT, "hotwords": HOTWORDS, "variants": variant_names,
        "reference": "_work/media/scripts.json 的 slides[].narration（TTS 输入原稿），去标点/空白后全片 CER",
    }, "baseline": {}, "variants": {}}

    # baseline text metrics
    for alias in videos:
        text = baseline[alias]["text"]
        cov = {}
        for q in exact_qs:
            if q["video"] != alias:
                continue
            a, b = q["intervals_ms"][0]
            units = [json.loads(l) for l in (ROOT / "data" / "videos" / vmap[alias]["video_id"] / vmap[alias]["rev"] / "units.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
            seg_text = "".join(u["text"] for u in units if u["kind"] == "asr" and a <= u["start_ms"] < b)
            gq, gt = grams(q["query"]), grams(seg_text)
            cov[q["id"]] = round(len(gq & gt) / len(gq), 3) if gq else None
        results["baseline"][alias] = {"cer": baseline[alias]["cer"], "ref_chars": baseline[alias]["ref_chars"],
                                       "asr_chars": baseline[alias]["asr_chars"], "segments": baseline[alias]["segments"],
                                       "units": baseline[alias]["units"], "exact_coverage": cov}

    # baseline retrieval
    warm = {"done": False}

    def base_search(q, mode):
        if not warm["done"]:
            for m in ("keyword", "asr", "ocr", "fusion"):
                container.search.search(vmap["demo"]["video_id"], "预热", mode=m, top_k=3, rev=vmap["demo"]["rev"])
            warm["done"] = True
        e = vmap[q["video"]]
        return container.search.search(e["video_id"], q["query"], mode=mode, top_k=3, rev=e["rev"])

    results["baseline"]["retrieval"] = metrics_for(dev_qs, base_search)
    # baseline exact coverage in retrieval table matches above

    for vname in variant_names:
        bundles = {}
        vres = {"videos": {}, "exact_coverage": {}}
        ok = True
        for alias in videos:
            p = TRANS / f"{vname}__{alias}.json"
            if not p.exists():
                print("missing", p, flush=True)
                ok = False
                break
            entry = vmap[alias]
            vid, rev = entry["video_id"], entry["rev"]
            base_dir = ROOT / "data" / "videos" / vid / rev
            manifest = json.loads((base_dir / "manifest.json").read_text(encoding="utf-8"))
            existing = [json.loads(l) for l in (base_dir / "units.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
            ocr_units = [u for u in existing if u["kind"] == "ocr"]
            frames = [{"pts_ms": u["start_ms"], "end_ms": u["end_ms"], "frame_id": u.get("frame_id"),
                       "text": u["text"], "norm_text": u["norm_text"]} for u in ocr_units]
            rec = json.loads(p.read_text(encoding="utf-8"))
            split_segs = rec["split_segments"]
            alt_units = build_units(split_segs, frames)
            windows = assign_window_units(build_windows(manifest["duration_ms"], settings.rank.window_ms, settings.rank.step_ms), alt_units)
            vectors, row_ids = build_embeddings(container.models, alt_units, settings.embedding)
            bundle = IndexBundle(
                video_id=vid, rev="alt", config_hash=str(manifest["config_hash"]), duration_ms=int(manifest["duration_ms"]),
                channels=["asr", "ocr"], units=alt_units, frames=frames, windows=windows,
                vectors=vectors.astype(np.float32), row_ids=row_ids, manifest={},
            )
            bundles[vid] = bundle
            text = "".join(s["text"] for s in split_segs)
            ref = reference_text(alias)
            dist = levenshtein(norm(text), norm(ref))
            vres["videos"][alias] = {"cer": round(dist / max(1, len(norm(ref))), 4),
                                     "ref_chars": len(norm(ref)), "asr_chars": len(norm(text)),
                                     "segments": rec["segments_count"], "split_units": len(split_segs),
                                     "transcribe_elapsed_ms": rec["info"].get("elapsed_ms")}
            for q in exact_qs:
                if q["video"] != alias:
                    continue
                a, b = q["intervals_ms"][0]
                seg_text = "".join(u["text"] for u in alt_units if u["kind"] == "asr" and a <= u["start_ms"] < b)
                gq, gt = grams(q["query"]), grams(seg_text)
                vres["exact_coverage"][q["id"]] = round(len(gq & gt) / len(gq), 3) if gq else None
        if not ok:
            continue
        alt_svc = AltSearchService(container.search, bundles)

        def alt_search(q, mode):
            return alt_svc.search(bundles[vmap[q["video"]]["video_id"]].video_id, q["query"], mode=mode, top_k=3, rev="alt")

        vres["retrieval"] = metrics_for(dev_qs, alt_search)
        results["variants"][vname] = vres

    results["baseline"]["exact_coverage"] = {k: v for a in results["baseline"].values() if isinstance(a, dict) for k, v in (a.get("exact_coverage") or {}).items()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n==== ASR domain-prompt ablation (dev only) ====", flush=True)
    print("CER (lower is better):", flush=True)
    for vname in ["baseline"] + variant_names:
        if vname == "baseline":
            rs = results["baseline"]
            print(f"  baseline: " + ", ".join(f"{a}={rs[a]['cer']:.4f}" for a in videos), flush=True)
        elif vname in results["variants"]:
            rs = results["variants"][vname]["videos"]
            print(f"  {vname}: " + ", ".join(f"{a}={rs[a]['cer']:.4f}" for a in videos), flush=True)
    print("dev retrieval Hit@1/Hit@3 by variant:", flush=True)
    for vname in ["baseline"] + variant_names:
        if vname == "baseline":
            r = results["baseline"]["retrieval"]
        elif vname in results["variants"]:
            r = results["variants"][vname]["retrieval"]
        else:
            continue
        print("  " + vname + ": " + " | ".join(f"{m} {r[m]['hit_at_1']*100:.1f}/{r[m]['hit_at_3']*100:.1f}" for m in ("keyword", "asr", "ocr", "fusion")), flush=True)
    print("exact coverage:", flush=True)
    print("  baseline:", results["baseline"]["exact_coverage"], flush=True)
    for vname in variant_names:
        if vname in results["variants"]:
            print(f"  {vname}:", results["variants"][vname]["exact_coverage"], flush=True)
    print("summary written:", OUT / "summary.json", flush=True)


if __name__ == "__main__":
    main()
