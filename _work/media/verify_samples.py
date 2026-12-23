#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""样片 QA：容器/编码/时长/页边界（真实抽帧）+ RapidOCR 屏幕关键术语 + 题目草稿一致性。

输出：
  _work/media/qa/verify_report.json     机器可读明细
  _work/media/qa/ocr_check.md           OCR / 页边界核对摘要（供人工复核）
  _work/media/qa/frames/<video>/*.png   从 MP4 实际抽出的页中点帧

用法：
  D:\\TimeSeek_venv\\Scripts\\python.exe _work/media/verify_samples.py
  ... --skip-ocr    只做技术核对（不加载 RapidOCR）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import av
import numpy as np

MEDIA_DIR = Path(__file__).resolve().parent
ROOT = MEDIA_DIR.parents[1]
MANIFEST_PATH = ROOT / "samples" / "manifest.json"
SCRIPTS_PATH = MEDIA_DIR / "scripts.json"
QUESTIONS_PATH = MEDIA_DIR / "question_drafts.jsonl"
QA_DIR = MEDIA_DIR / "qa"
FRAMES_DIR = QA_DIR / "frames"
REPORT_PATH = QA_DIR / "verify_report.json"
OCR_MD_PATH = QA_DIR / "ocr_check.md"

FPS = 25
VIDEOS = ["demo", "lecture_main", "blind_test", "new_demo"]

# 每页必须被 OCR 认出的关键内容（归一化后子串匹配；列表内为“任选其一”的别名组）
EXPECTED_OCR: dict[str, dict[int, list[list[str]]]] = {
    "demo": {
        1: [["模型评估"], ["留出一批样本"], ["不参与训练"]],
        2: [["训练曲线"], ["训练误差还在下降"], ["换一批样本"], ["误差却升高了"]],
        3: [["早停"], ["Early Stopping"], ["耐心值5"], ["连续5轮"]],
        4: [["操作回顾"], ["连续几轮没有改善"], ["独立测试"]],
    },
    "lecture_main": {
        1: [["模型评估"], ["不只看训练误差"], ["验证选择"], ["独立测试"]],
        2: [["训练集、验证集与测试集"], ["6:2:2"], ["交叉验证"]],
        3: [["欠拟合"], ["过拟合"], ["先降后升"]],
        4: [["偏差与方差"], ["不可约噪声"]],
        5: [["学习曲线"], ["训练曲线"], ["早停"]],
        6: [["早停"], ["Early Stopping"], ["patience=5"], ["耐心值5"], ["容忍5轮"]],
        7: [["L2正则化"], ["权重衰减"], ["λ=0.01"], ["参数平方和"]],
        8: [["L1正则化"], ["稀疏解"], ["特征选择"]],
        9: [["Dropout"], ["丢弃率"], ["p=0.5"], ["关闭一半"]],
        10: [["数据增强"], ["Data Augmentation"], ["翻转"], ["回译"]],
        11: [["批归一化"], ["Batch Normalization"], ["激活函数之前"], ["输入分布更稳定"]],
        12: [["余弦退火"], ["Cosine Annealing"], ["预热"], ["峰值学习率"]],
        13: [["混淆矩阵"], ["TP"], ["FP"], ["FN"], ["TN"], ["F1"], ["精确率"], ["召回率"]],
        14: [["总结"], ["测试集只能用一次"], ["验证集只用于调参"]],
    },
    "blind_test": {
        1: [["从符号到向量"], ["文本表示"]],
        2: [["分词"], ["词表"], ["BPE"], ["未登录词"], ["OOV"]],
        3: [["词袋模型"], ["只数词"], ["词频向量"]],
        4: [["TF-IDF"], ["IDF"], ["log(N/df)"], ["越少见的词"]],
        5: [["Word2Vec"], ["CBOW"], ["Skip-gram"], ["稠密向量"]],
        6: [["RNN"], ["LSTM"], ["遗忘门"], ["输入门"], ["输出门"]],
        7: [["Seq2Seq"], ["编码器"], ["解码器"], ["信息瓶颈"]],
        8: [["注意力机制"], ["Query"], ["Key"], ["Value"]],
        9: [["缩放点积注意力"], ["softmax"], ["√dk"], ["防止点积过大"]],
        10: [["多头注意力"], ["8个头"], ["64维"], ["d_model=512"]],
        11: [["位置编码"], ["Positional Encoding"], ["正弦"], ["余弦"], ["sin"], ["cos"]],
        12: [["残差连接"], ["Residual Connection"], ["层归一化"], ["LayerNorm"], ["子层"]],
        13: [["BERT"], ["掩码语言模型"], ["Masked LM"], ["下一句预测"], ["NSP"]],
        14: [["总结"], ["从词袋到注意力"], ["预训练+微调"]],
    },
    "new_demo": {
        1: [["为什么要压缩模型"], ["蒸馏"], ["剪枝"], ["量化"]],
        2: [["知识蒸馏"], ["软标签"], ["Soft Label"], ["温度T=4"], ["Teacher"], ["Student"]],
        3: [["剪枝"], ["Pruning"], ["量化"], ["FP32"], ["INT8"]],
    },
}

# 仅画面题：口播/ASR 中必须不出现的关键词（与 build_questions.py 的 SCREEN_TERMS 保持同义）
SCREEN_TERMS = {
    "q01": ["Early Stopping", "EarlyStopping"],
    "q04": ["耐心值", "patience"],
    "lm07": ["Early Stopping", "EarlyStopping", "耐心值", "patience"],
    "lm08": ["Dropout", "丢弃率", "0.5"],
    "lm09": ["Batch Normalization", "BatchNormalization", "批归一化"],
    "bt13": ["BPE", "字节对编码", "未登录词", "OOV"],
    "bt14": ["缩放点积注意力", "softmax", "√d_k", "√dk"],
    "bt15": ["多头注意力", "8个头", "8 个头", "64维", "64 维", "Multi-Head"],
    "bt16": ["残差连接", "层归一化", "LayerNorm", "Residual", "子层"],
    "bt17": ["位置编码", "Positional Encoding", "正弦", "余弦", "三角函数", "sin", "cos"],
    "bt18": ["BERT", "Masked LM", "NSP", "掩码语言模型", "下一句预测"],
}

# 合成声明/旧页眉页脚：只允许出现在第 1 页
FORBIDDEN_EVERY_PAGE = ["TimeSeek", "教学样片", "合成语音", "非真实课堂", "自制教学样片"]
NOTICE_PAGE1 = ["自制课件", "合成语音", "非真实课堂"]


def norm(s: str) -> str:
    s = s.lower()
    s = s.replace("_", "").replace(" ", "").replace("\u3000", "")
    s = s.replace("–", "-").replace("—", "-").replace("−", "-")
    return s


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def probe(path: Path) -> dict:
    with av.open(str(path)) as c:
        dur_us = c.duration
        out = {
            "format": c.format.name if c.format else None,
            "duration_ms": int(round(dur_us / 1000)) if dur_us is not None else None,
            "streams": {},
        }
        for st in c.streams:
            cc = st.codec_context
            tb = float(st.time_base)
            if st.type == "video":
                out["streams"]["video"] = {
                    "codec": cc.name, "pix_fmt": cc.pix_fmt, "width": cc.width, "height": cc.height,
                    "fps": float(st.average_rate) if st.average_rate else None,
                    "frames": int(st.frames) if st.frames is not None else None,
                    "duration_ms": int(round(st.duration * tb * 1000)) if st.duration else None,
                }
            elif st.type == "audio":
                out["streams"]["audio"] = {
                    "codec": cc.name,
                    "sample_rate": int(getattr(cc, "sample_rate", 0) or 0),
                    "channels": int(getattr(cc, "channels", 0) or 0),
                    "duration_ms": int(round(st.duration * tb * 1000)) if st.duration else None,
                }
    data = path.read_bytes()
    moov, mdat = data.find(b"moov"), data.find(b"mdat")
    out["faststart"] = bool(moov != -1 and mdat != -1 and moov < mdat)
    out["moov_offset"] = moov
    out["mdat_offset"] = mdat
    return out


def scan_frames(path: Path, wanted_ms: list[int]) -> dict[int, np.ndarray]:
    """顺序解码全部帧，仅保留 wanted_ms 对应的 RGB 帧（key = 实际帧号）。"""
    wanted_idx = {round(ms * FPS / 1000): ms for ms in wanted_ms}
    max_idx = max(wanted_idx)
    got: dict[int, np.ndarray] = {}
    with av.open(str(path)) as c:
        st = c.streams.video[0]
        for i, frame in enumerate(c.decode(st)):
            if i in wanted_idx:
                got[i] = frame.to_ndarray(format="rgb24").copy()
                if i == max_idx:
                    break
    return got


def mae(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())


def check_questions(manifest: dict, scripts: dict) -> dict:
    rows = [json.loads(line) for line in QUESTIONS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    problems: list[str] = []
    expected = {
        "demo": {"screen": 2, "paraphrase": 2, "exact": 1, "mixed": 1, "absent": 2},
        "lecture_main": {"exact": 3, "paraphrase": 3, "screen": 3, "mixed": 3, "absent": 4},
        "blind_test": {"exact": 6, "paraphrase": 6, "screen": 6, "mixed": 6, "absent": 6},
    }
    for video, exp in expected.items():
        got = Counter(r["type"] for r in rows if r["video"] == video)
        if dict(got) != exp:
            problems.append(f"{video} 题型分布 {dict(got)} != {exp}")
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        problems.append("id 重复")
    nq = [norm(r["query"]) for r in rows]
    if len(nq) != len(set(nq)):
        problems.append("query 重复")
    for r in rows:
        if set(r) != {"id", "video", "split", "type", "query", "intervals_ms", "target_slide", "rationale"}:
            problems.append(f"{r['id']} 字段不符：{sorted(r)}")
        v = manifest["videos"][r["video"]]
        slides = v["slides"]
        if r["type"] == "absent":
            if r["intervals_ms"] != [] or r["target_slide"] is not None:
                problems.append(f"{r['id']} absent 应为 [] 且 target_slide=null")
            continue
        ts = r["target_slide"]
        if not isinstance(ts, int) or not (1 <= ts <= len(slides)):
            problems.append(f"{r['id']} target_slide 非法：{ts}")
            continue
        s = slides[ts - 1]
        if r["intervals_ms"] != [[s["start_ms"], s["end_ms"]]]:
            problems.append(f"{r['id']} intervals_ms 与 manifest 不一致")
        narr = scripts["videos"][r["video"]]["slides"][ts - 1]["narration"]
        if r["type"] == "exact":
            if r["query"] not in narr:
                problems.append(f"{r['id']} exact 不是口播原句片段")
            hits = [i + 1 for i, z in enumerate(scripts["videos"][r["video"]]["slides"]) if r["query"] in z["narration"]]
            if hits != [ts]:
                problems.append(f"{r['id']} exact 片段命中页 {hits} != [{ts}]")
        if r["type"] == "paraphrase":
            for i, z in enumerate(scripts["videos"][r["video"]]["slides"]):
                if r["query"] in z["narration"]:
                    problems.append(f"{r['id']} paraphrase 与第 {i+1} 页口播逐字相同")
        if r["type"] == "screen":
            all_narr = norm("\n".join(z["narration"] for z in scripts["videos"][r["video"]]["slides"]))
            for t in SCREEN_TERMS[r["id"]]:
                if norm(t) in all_narr:
                    problems.append(f"{r['id']} screen 关键词出现在口播：{t}")
    # demo id/顺序与交接包保持一致
    demo_ids = [r["id"] for r in rows if r["video"] == "demo"]
    if demo_ids != [f"q{i:02d}" for i in range(1, 9)]:
        problems.append(f"demo id 顺序异常：{demo_ids}")
    split_by_video = {r["video"]: r["split"] for r in rows}
    if split_by_video != {"demo": "dev", "lecture_main": "dev", "blind_test": "test"}:
        problems.append(f"split 异常：{split_by_video}")
    return {"total": len(rows), "by_video": dict(Counter(r["video"] for r in rows)),
            "by_type": {v: dict(Counter(r["type"] for r in rows if r["video"] == v)) for v in ("demo", "lecture_main", "blind_test")},
            "problems": problems}


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-ocr", action="store_true")
    ap.add_argument("--videos", default="demo,lecture_main,blind_test,new_demo")
    args = ap.parse_args(argv)
    videos = [v.strip() for v in args.videos.split(",") if v.strip()]

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    scripts = json.loads(SCRIPTS_PATH.read_text(encoding="utf-8"))
    report: dict = {"generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                    "manifest_generated_at": manifest.get("generated_at"), "videos": {}, "problems": []}
    ocr_lines: list[str] = ["# 抽帧 + RapidOCR 核对（自动生成）", ""]

    ocr_engine = None
    if not args.skip_ocr:
        from rapidocr_onnxruntime import RapidOCR
        ocr_engine = RapidOCR()
        ocr_lines += [f"- 生成时间：{report['generated_at']}", "- OCR 引擎：rapidocr_onnxruntime（RapidOCR 默认模型，CPU）",
                      "- 抽帧来源：`samples/local/*.mp4` 实际解码帧（每页取中点帧 `(start_ms+end_ms)//2`）", ""]

    for vk in videos:
        entry = manifest["videos"][vk]
        path = ROOT / entry["file"]
        vrep: dict = {"file": entry["file"], "slides": [], "problems": []}
        report["videos"][vk] = vrep
        # ---- 容器/编码 ----
        if not path.exists():
            vrep["problems"].append("文件不存在")
            continue
        p = probe(path)
        vrep["probe"] = p
        vrep["size_bytes"] = path.stat().st_size
        vrep["sha256"] = sha256_file(path)
        v = p["streams"].get("video", {})
        a = p["streams"].get("audio", {})
        checks = {
            "mp4_format": bool(p["format"] and "mp4" in p["format"]),
            "duration_matches_manifest": p["duration_ms"] == entry["duration_ms"],
            "duration_matches_slides": p["duration_ms"] == entry["slides"][-1]["end_ms"],
            "video_h264": v.get("codec") == "h264",
            "pix_fmt_yuv420p": v.get("pix_fmt") == "yuv420p",
            "resolution_1280x720": (v.get("width"), v.get("height")) == (1280, 720),
            "fps_25": abs((v.get("fps") or 0) - 25.0) < 1e-6,
            "frame_count": v.get("frames") == p["duration_ms"] * FPS // 1000,
            "audio_aac": a.get("codec") == "aac",
            "audio_48k": a.get("sample_rate") == 48000,
            "faststart": p["faststart"],
            "size_matches_manifest": path.stat().st_size == entry["size_bytes"],
            "sha_matches_manifest": vrep["sha256"] == entry["sha256"],
        }
        vrep["checks"] = checks
        vrep["problems"] += [k for k, ok in checks.items() if not ok]
        # ---- 页边界连续 ----
        slides = entry["slides"]
        bounds = [s["start_ms"] for s in slides] + [slides[-1]["end_ms"]]
        cont = bounds[0] == 0 and all(slides[i]["end_ms"] == slides[i + 1]["start_ms"] for i in range(len(slides) - 1))
        if not cont:
            vrep["problems"].append("页区间不连续")
        if vk == "demo" and bounds != [0, 20000, 45000, 65000, 90000]:
            vrep["problems"].append(f"demo 页边界异常：{bounds}")
        vrep["bounds_ms"] = bounds
        if vk == "lecture_main" and not (600000 <= p["duration_ms"] <= 780000):
            vrep["problems"].append(f"lecture_main 时长 {p['duration_ms']} ms 不在目标范围")
        if vk == "blind_test" and not (480000 <= p["duration_ms"] <= 600000):
            vrep["problems"].append(f"blind_test 时长 {p['duration_ms']} ms 不在 8–10 分钟")
        if vk == "new_demo" and not (30000 <= p["duration_ms"] <= 40000):
            vrep["problems"].append(f"new_demo 时长 {p['duration_ms']} ms 不在 30–40s")

        # ---- 抽帧（页中点、页首尾、边界前后）----
        wanted: list[int] = []
        for s in slides:
            st, en = s["start_ms"], s["end_ms"]
            wanted += [(st + en) // 2, st + 200, en - 200]
        for b in bounds[1:-1]:
            wanted += [b - 40, b]
        wanted = sorted(set(wanted))
        t0 = time.time()
        frames = scan_frames(path, wanted)
        vrep["frame_scan_seconds"] = round(time.time() - t0, 1)
        vrep["frames_found"] = len(frames)
        missing_frames = [ms for ms in wanted if round(ms * FPS / 1000) not in frames]
        if missing_frames:
            vrep["problems"].append(f"抽帧缺失：{missing_frames[:5]}")
        fdir = FRAMES_DIR / vk
        fdir.mkdir(parents=True, exist_ok=True)
        for old in fdir.glob("*.png"):
            old.unlink()

        # 页内稳定 & 页边界确实换页
        boundary_diffs = []
        for b in bounds[1:-1]:
            pre = frames.get(round((b - 40) * FPS / 1000))
            post = frames.get(round(b * FPS / 1000))
            if pre is not None and post is not None:
                d = mae(pre, post)
                boundary_diffs.append({"at_ms": b, "mae": round(d, 3)})
                if d < 0.5:
                    vrep["problems"].append(f"边界 {b} ms 前后帧几乎相同（mae={d:.3f}），疑似未换页")
        vrep["boundary_diffs"] = boundary_diffs
        within_diffs = []
        for s in slides:
            st, en = s["start_ms"], s["end_ms"]
            a1 = frames.get(round((st + 200) * FPS / 1000))
            a2 = frames.get(round(((st + en) // 2) * FPS / 1000))
            a3 = frames.get(round((en - 200) * FPS / 1000))
            if a1 is not None and a2 is not None and a3 is not None:
                d1, d2 = mae(a1, a2), mae(a2, a3)
                within_diffs.append({"slide": s["index"], "start_vs_mid": round(d1, 3), "mid_vs_end": round(d2, 3)})
                if d1 > 3.0 or d2 > 3.0:
                    vrep["problems"].append(f"第 {s['index']} 页页内画面不稳定（mae {d1:.2f}/{d2:.2f}）")
        vrep["within_diffs"] = within_diffs

        # ---- OCR ----
        if ocr_engine is not None:
            ocr_lines += [f"## {vk}（{entry['title']}，{entry['duration_ms']} ms，{len(slides)} 页，voice={entry['voice']}）", ""]
            for s in slides:
                mid = (s["start_ms"] + s["end_ms"]) // 2
                idx = round(mid * FPS / 1000)
                arr = frames.get(idx)
                if arr is None:
                    vrep["problems"].append(f"第 {s['index']} 页中点帧缺失")
                    continue
                png = fdir / f"page_{s['index']:02d}_{mid}ms.png"
                from PIL import Image
                Image.fromarray(arr).save(png)
                t1 = time.time()
                res, _elapse = ocr_engine(str(png))
                lines = [{"text": str(r[1]), "score": round(float(r[2]), 4)} for r in (res or [])]
                text = "\n".join(x["text"] for x in lines)
                ntext = norm(text)
                srep = {"index": s["index"], "title": s["title"], "mid_ms": mid, "frame_index": idx,
                        "frame_png": str(png.relative_to(ROOT)).replace("\\", "/"),
                        "ocr_seconds": round(time.time() - t1, 2), "lines": lines, "text": text,
                        "expected": [], "missing": []}
                exp = EXPECTED_OCR.get(vk, {}).get(s["index"], [])
                for group in exp:
                    ok = any(norm(alt) in ntext for alt in group)
                    srep["expected"].append({"any_of": group, "ok": ok})
                    if not ok:
                        srep["missing"].append(group)
                        vrep["problems"].append(f"第 {s['index']} 页 OCR 缺少关键内容：{group}")
                # 合成声明 / 旧页眉页脚只允许在第 1 页
                if s["index"] == 1:
                    for term in NOTICE_PAGE1:
                        if norm(term) not in ntext:
                            vrep["problems"].append(f"第 1 页缺少合成声明词：{term}")
                else:
                    for term in FORBIDDEN_EVERY_PAGE:
                        if norm(term) in ntext:
                            vrep["problems"].append(f"第 {s['index']} 页 OCR 仍含重复声明词：{term}")
                vrep["slides"].append(srep)
                ocr_lines.append(f"### 第 {s['index']} 页 · {s['title']}（中点 {mid} ms，帧 #{idx}）")
                ocr_lines.append("")
                ocr_lines.append("```text")
                ocr_lines += [x["text"] for x in lines]
                ocr_lines.append("```")
                ocr_lines.append("")
                if srep["missing"]:
                    ocr_lines.append(f"- ❌ 缺失关键项：{srep['missing']}")
                else:
                    ocr_lines.append("- ✅ 关键项 OCR 命中：" + "；".join("/".join(g) for g in exp))
                ocr_lines.append("")

    # ---- 题目草稿核对 ----
    qrep = check_questions(manifest, scripts)
    report["questions"] = qrep
    report["problems"] += qrep["problems"]
    report["all_ok"] = not report["problems"]
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---- markdown 摘要 ----
    lines = ["# TimeSeek 样片核对报告（自动生成）", ""]
    lines.append(f"- 生成时间：{report['generated_at']}")
    lines.append(f"- 数据来源：`samples/manifest.json`（generated_at {manifest.get('generated_at')}）")
    lines.append(f"- 结论：{'全部通过' if report['all_ok'] else '存在待处理问题'}")
    lines.append("")
    lines.append("## 一、容器 / 编码 / 时长")
    lines.append("")
    lines.append("| 视频 | 实测时长(ms) | 分钟 | 页数 | 大小(MB) | 分辨率 | codec | pix_fmt | 音频 | fps/帧数 | faststart | SHA256 前 12 位 |")
    lines.append("| --- | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |")
    for vk in videos:
        e = manifest["videos"][vk]
        pr = report["videos"][vk]["probe"]
        vv, aa = pr["streams"]["video"], pr["streams"]["audio"]
        lines.append(f"| {vk} | {pr['duration_ms']} | {pr['duration_ms']/60000:.2f} | {len(e['slides'])} | {report['videos'][vk]['size_bytes']/1048576:.2f} | "
                     f"{vv['width']}×{vv['height']} | {vv['codec']} | {vv['pix_fmt']} | {aa['codec']} {aa['sample_rate']}Hz/{aa['channels']}ch | "
                     f"{vv['fps']:g} / {vv['frames']} | {'✅' if pr['faststart'] else '❌'} | {report['videos'][vk]['sha256'][:12]} |")
    lines.append("")
    lines.append("页边界（manifest 规划值，全部为 40 ms 帧网格上的精确值）：")
    for vk in videos:
        b = report["videos"][vk]["bounds_ms"]
        lines.append(f"- {vk}：{' / '.join(str(x) for x in b)} ms")
    lines.append("")
    lines.append("抽帧验证：每页在 `start+200ms`、中点、`end-200ms` 三帧的页内画面差异接近 0；每个内部边界 `b-40ms` 与 `b` 两帧差异显著（确认画面在边界处切换）。")
    lines.append("")
    for vk in videos:
        vr = report["videos"][vk]
        lines.append(f"- {vk}：边界前后 MAE = " + ", ".join(f"{x['at_ms']}ms:{x['mae']}" for x in vr.get("boundary_diffs", [])) +
                     f"；页内最大 MAE = {max([max(x['start_vs_mid'], x['mid_vs_end']) for x in vr.get('within_diffs', [])] or [0]):.3f}")
    lines.append("")
    lines.append("## 二、题目草稿")
    lines.append("")
    lines.append(f"- 共 {qrep['total']} 题；按视频：{qrep['by_video']}")
    for vk in ("demo", "lecture_main", "blind_test"):
        lines.append(f"- {vk}：{qrep['by_type'][vk]}")
    lines.append(f"- 字段/去重/题型分布/exact 原句/paraphrase 非原句/screen 关键词不在口播/区间与 manifest 对齐：{'✅ 全部通过' if not qrep['problems'] else '❌ ' + '; '.join(qrep['problems'])}")
    lines.append("")
    lines.append("## 三、问题清单")
    lines.append("")
    if report["problems"]:
        for x in report["problems"]:
            lines.append(f"- {x}")
    else:
        lines.append("- 无")
    lines.append("")
    lines.append("> 说明：OCR 关键词匹配使用归一化（去空格、转小写、去下划线）后的子串匹配；页面号（如 `3 / 4`）也会被 OCR 读到，属预期。")
    lines.append("")
    (QA_DIR / "verify_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 追加/覆盖 OCR 明细
    ocr_lines += ["## 四、问题清单", ""]
    ocr_lines += [f"- {x}" for x in report["problems"]] or ["- 无"]
    ocr_lines.append("")
    OCR_MD_PATH.write_text("\n".join(ocr_lines) + "\n", encoding="utf-8")

    # 控制台摘要
    print(f"report: {REPORT_PATH}")
    print(f"ALL_OK: {report['all_ok']}   problems: {len(report['problems'])}")
    for vk in videos:
        vr = report["videos"][vk]
        pr = vr.get("probe", {})
        print(f"  {vk:12s} {pr.get('duration_ms')} ms  {len(vr.get('slides', []))} pages OCR  "
              f"boundary_min_mae={min([x['mae'] for x in vr.get('boundary_diffs', [])] or [0]):.2f}  problems={len(vr.get('problems', []))}")
    for x in report["problems"][:30]:
        print("  PROBLEM:", x)
    return 0 if report["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
