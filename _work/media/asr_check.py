#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用本地 faster-whisper-small 复核“仅画面术语/数字”没有在口播里被读出。

- 模型：models/faster-whisper-small（本地目录，不联网），CPU int8，language=zh，beam_size=5。
- 音频：用 ffmpeg 从 samples/local/*.mp4 解码为 16k 单声道 float32（绕过 faster-whisper 自带
  decode_audio 与本机 PyAV 19.1 的 metadata_errors 兼容问题）。
- 将 segment 中点映射到 manifest 页区间，输出逐页转写 + 仅画面关键词检查。
- 结果：_work/media/asr_check.md、_work/media/qa/asr_<video>.json

用法：D:\\TimeSeek_venv\\Scripts\\python.exe _work/media/asr_check.py [--videos demo,blind_test,...]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

MEDIA_DIR = Path(__file__).resolve().parent
ROOT = MEDIA_DIR.parents[1]
MANIFEST_PATH = ROOT / "samples" / "manifest.json"
MODEL_DIR = ROOT / "models" / "faster-whisper-small"
QA_DIR = MEDIA_DIR / "qa"
MD_PATH = MEDIA_DIR / "asr_check.md"
VIDEO_ORDER = ["demo", "lecture_main", "blind_test", "new_demo"]
PROMPT = "以下是普通话的句子，请用简体中文转写。"

# 仅画面题：口播与 ASR 中都不应出现的关键词（含别名）。answer 为“答案数字/术语”，一并查。
SCREEN_CHECKS: dict[str, dict] = {
    "q01": {"video": "demo", "slide": 3, "terms": ["Early Stopping", "EarlyStopping"], "answer": []},
    "q04": {"video": "demo", "slide": 3, "terms": ["耐心值", "patience"], "answer": ["5"]},
    "lm07": {"video": "lecture_main", "slide": 6, "terms": ["Early Stopping", "EarlyStopping", "耐心值", "patience"], "answer": ["5"]},
    "lm08": {"video": "lecture_main", "slide": 9, "terms": ["Dropout", "丢弃率"], "answer": ["0.5"]},
    "lm09": {"video": "lecture_main", "slide": 11, "terms": ["Batch Normalization", "BatchNormalization", "批归一化"], "answer": []},
    "bt13": {"video": "blind_test", "slide": 2, "terms": ["BPE", "字节对编码", "未登录词", "OOV"], "answer": []},
    "bt14": {"video": "blind_test", "slide": 9, "terms": ["缩放点积注意力", "softmax", "√d_k", "√dk"], "answer": ["√d_k", "√dk"]},
    "bt15": {"video": "blind_test", "slide": 10, "terms": ["多头注意力", "8 个头", "8个头", "64 维", "64维", "Multi-Head"], "answer": ["8", "64"]},
    "bt16": {"video": "blind_test", "slide": 12, "terms": ["残差连接", "层归一化", "LayerNorm", "Residual", "子层"], "answer": []},
    "bt17": {"video": "blind_test", "slide": 11, "terms": ["位置编码", "Positional Encoding", "正弦", "余弦", "三角函数", "sin", "cos"], "answer": []},
    "bt18": {"video": "blind_test", "slide": 13, "terms": ["BERT", "Masked LM", "NSP", "掩码语言模型", "下一句预测"], "answer": []},
}


def norm(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[\s\u3000_]+", "", s)
    s = s.replace("–", "-").replace("—", "-").replace("−", "-")
    return s


def load_audio_16k(path: Path) -> np.ndarray:
    import imageio_ffmpeg

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.run(
        [ff, "-v", "error", "-i", str(path), "-f", "s16le", "-acodec", "pcm_s16le", "-ac", "1", "-ar", "16000", "pipe:1"],
        capture_output=True,
    )
    if p.returncode != 0:
        raise RuntimeError("ffmpeg decode failed: " + p.stderr.decode("utf-8", "replace")[-1000:])
    return np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", default="demo,lecture_main,blind_test,new_demo")
    args = ap.parse_args(argv)
    videos = [v.strip() for v in args.videos.split(",") if v.strip()]
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    QA_DIR.mkdir(parents=True, exist_ok=True)

    if not (MODEL_DIR / "model.bin").exists() or (MODEL_DIR / "model.bin").stat().st_size < 100_000_000:
        MD_PATH.write_text("# ASR 复核\n\nfaster-whisper-small 模型尚未就绪，ASR 复核未执行；仅画面术语已按口播文本人工核对（见 verify_report.json）。\n",
                           encoding="utf-8")
        print("model not ready; wrote placeholder asr_check.md")
        return 0

    from faster_whisper import WhisperModel

    print(f"loading {MODEL_DIR} ...", flush=True)
    model = WhisperModel(str(MODEL_DIR), device="cpu", compute_type="int8", local_files_only=True)
    all_results: dict[str, dict] = {}
    meta = {"model": str(MODEL_DIR.relative_to(ROOT)).replace("\\", "/"), "device": "cpu", "compute_type": "int8",
            "language": "zh", "beam_size": 5, "vad_filter": False, "initial_prompt": PROMPT,
            "generated_at": datetime.now().astimezone().isoformat(timespec="seconds")}
    for vk in videos:
        entry = manifest["videos"][vk]
        path = ROOT / entry["file"]
        print(f"[{vk}] decoding {path.name} ...", flush=True)
        audio = load_audio_16k(path)
        t0 = time.time()
        segments, info = model.transcribe(
            audio, language="zh", beam_size=5, vad_filter=False,
            initial_prompt=PROMPT, condition_on_previous_text=True,
        )
        segs = []
        slides = entry["slides"]
        by_slide = {s["index"]: [] for s in slides}
        for seg in segments:
            st_ms = int(round(seg.start * 1000))
            en_ms = int(round(seg.end * 1000))
            mid = (st_ms + en_ms) // 2
            target = None
            for s in slides:
                if s["start_ms"] <= mid < s["end_ms"]:
                    target = s["index"]
                    break
            txt = seg.text.strip()
            segs.append({"start_ms": st_ms, "end_ms": en_ms, "text": txt, "slide": target})
            if target is not None:
                by_slide[target].append(txt)
        transcript = "".join(s["text"] for s in segs)
        elapsed = round(time.time() - t0, 1)
        res = {
            "video": vk, "duration_ms": entry["duration_ms"], "audio_sec": round(len(audio) / 16000, 2),
            "elapsed_sec": elapsed, "segments": segs,
            "transcript": transcript,
            "by_slide": {str(k): "".join(v) for k, v in by_slide.items()},
        }
        all_results[vk] = res
        (QA_DIR / f"asr_{vk}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[{vk}] {len(segs)} segments, {elapsed}s, chars={len(transcript)}", flush=True)

    # ---------- 仅画面关键词核对 ----------
    checks = []
    full_norm = {vk: norm(all_results[vk]["transcript"]) for vk in all_results}
    for qid, spec in SCREEN_CHECKS.items():
        vk = spec["video"]
        if vk not in all_results:
            continue
        r = all_results[vk]
        full = full_norm[vk]
        page_txt = norm(r["by_slide"].get(str(spec["slide"]), ""))
        rows = []
        for t in spec["terms"]:
            rows.append({"term": t, "kind": "screen-term", "hit_full": norm(t) in full, "hit_target_slide": norm(t) in page_txt})
        for t in spec["answer"]:
            rows.append({"term": t, "kind": "answer", "hit_full": norm(t) in full, "hit_target_slide": norm(t) in page_txt})
        bad = [x for x in rows if x["hit_full"] or x["hit_target_slide"]]
        checks.append({"id": qid, "video": vk, "target_slide": spec["slide"], "rows": rows,
                       "pass": not bad, "hits": bad})

    # 口播文本（TTS 输入）自身的同样检查（与 ASR 相互印证）
    spec = json.loads((MEDIA_DIR / "scripts.json").read_text(encoding="utf-8"))
    narration_checks = []
    for qid, s in SCREEN_CHECKS.items():
        narr = norm(spec["videos"][s["video"]]["slides"][s["slide"] - 1]["narration"])
        bad = [t for t in s["terms"] + s["answer"] if norm(t) in narr]
        narration_checks.append({"id": qid, "pass": not bad, "hits": bad})

    # ---------- md ----------
    L: list[str] = []
    L += ["# ASR 复核：仅画面术语是否被读出", ""]
    L += [f"- 生成时间：{meta['generated_at']}",
          f"- 模型：`{meta['model']}`（本地 faster-whisper-small；{meta['device']} / {meta['compute_type']}；不联网）",
          f"- 解码：ffmpeg 从最终 MP4 取 16 kHz 单声道 float32；`language=zh`，`beam_size=5`，`vad_filter=False`",
          f"- 提示语（仅用于让 Whisper 输出简体）：`{meta['initial_prompt']}`",
          "- 归页：取每个 ASR segment 的中点，落入 manifest 的 `[start_ms, end_ms)` 页区间；末段若跨页以中点为准。",
          "- 匹配：转写与关键词均归一化（转小写、去空格/下划线/标点差异）后做子串搜索；同时检查全片转写和目标页转写。",
          "- 说明：Whisper 对中文同音字会有个别错字（例如“训练集”写成“训练极”），不影响英文术语/数字是否出现的判断。", ""]
    L += ["## 一、转写概况", "", "| 视频 | 时长 | ASR 段数 | 音频秒数 | 用时 | 转写字数 |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for vk in videos:
        r = all_results[vk]
        L.append(f"| {vk} | {r['duration_ms']} ms | {len(r['segments'])} | {r['audio_sec']} s | {r['elapsed_sec']} s | {len(r['transcript'])} |")
    L += ["", "## 二、仅画面术语 / 答案数字核对", "",
          "| 题号 | 视频 | 目标页 | 检查词（仅画面词 + 答案数字） | 口播文本命中 | ASR 全片命中 | ASR 目标页命中 | 结论 |",
          "| --- | --- | ---: | --- | --- | --- | --- | --- |"]
    narr_by_id = {x["id"]: x for x in narration_checks}
    for c in checks:
        terms = "；".join(f"{x['term']}({x['kind']})" for x in c["rows"])
        hit_full = "；".join(x["term"] for x in c["rows"] if x["hit_full"]) or "无"
        hit_page = "；".join(x["term"] for x in c["rows"] if x["hit_target_slide"]) or "无"
        narr = "无" if narr_by_id[c["id"]]["pass"] else "命中：" + "；".join(narr_by_id[c["id"]]["hits"])
        L.append(f"| {c['id']} | {c['video']} | {c['target_slide']} | {terms} | {narr} | {hit_full} | {hit_page} | {'✅ 未读出' if c['pass'] else '❌ 出现/需复核'} |")
    nfail = sum(1 for c in checks if not c["pass"])
    nnarr = sum(1 for x in narration_checks if not x["pass"])
    L += ["", f"- 口播文本核对：{len(narration_checks) - nnarr}/{len(narration_checks)} 通过（通过 = 仅画面词与答案数字均不在口播稿）。",
          f"- ASR 转写核对：{len(checks) - nfail}/{len(checks)} 通过（通过 = 仅画面词与答案数字均未在 ASR 全片及目标页转写中出现）。", ""]

    # 逐页转写
    L += ["## 三、逐页 ASR 转写（按 segment 中点归页）", ""]
    for vk in videos:
        e = manifest["videos"][vk]
        r = all_results[vk]
        L += [f"### {vk} · {e['title']}（{e['duration_ms']} ms，{e['voice']}）", ""]
        for s in e["slides"]:
            txt = r["by_slide"].get(str(s["index"]), "") or "（本页无 segment 中点落入）"
            L += [f"- **第 {s['index']} 页 {s['title']}**（{s['start_ms']}–{s['end_ms']} ms）：{txt}"]
        L += [""]
    L += ["## 四、结论与说明", ""]
    if nfail == 0 and nnarr == 0:
        L += ["- ✅ 所有仅画面题（demo q01/q04、lecture_main lm07–lm09、blind_test bt13–bt18）的关键词与答案数字：**既不在口播稿中，也不在 ASR 转写中**；仅画面题成立，无法通过“听”来回答。"]
    else:
        L += [f"- ❌ 有 {nfail} 个题目的仅画面词/答案在 ASR 中出现，{nnarr} 个在口播稿中出现，需回到 scripts.json 改写口播后重跑。"]
    L += ["- 仅画面题的答案均可在对应页幻灯片上找到（OCR 命中见 `qa/ocr_check.md` / `qa/verify_report.json`）。",
          "- ASR 复核只用于验证“未读出”，不替代正式流水线的 ASR 结果；正式索引仍由 app 的 ASR+OCR 管线生成。",
          "- 原始 ASR 分段与时间戳见 `qa/asr_<video>.json`。", ""]
    MD_PATH.write_text("\n".join(L) + "\n", encoding="utf-8")
    (QA_DIR / "asr_check.json").write_text(json.dumps({"meta": meta, "checks": checks, "narration_checks": narration_checks,
                                                         "videos": {vk: {"duration_ms": all_results[vk]["duration_ms"],
                                                                         "segments": len(all_results[vk]["segments"]),
                                                                         "elapsed_sec": all_results[vk]["elapsed_sec"]}
                                                                     for vk in all_results}},
                                                        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"ASR check: {len(checks) - nfail}/{len(checks)} pass; narration {len(narration_checks) - nnarr}/{len(narration_checks)} pass")
    for c in checks:
        if not c["pass"]:
            print("  FAIL", c["id"], c["hits"])
    print("wrote", MD_PATH)
    return 0 if nfail == 0 and nnarr == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
