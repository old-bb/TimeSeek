# -*- coding: utf-8 -*-
"""Local, deterministic multi-agent review for study plans and student questions.

No external LLM / no network: five local rule-driven roles (retriever, tutor, evidence
auditor, study planner, chair) operate on the same evidence and the extractive handout.
Every answer is a quotation or a direct pointer to evidence; when evidence is weak or
absent the panel refuses to assert an answer.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from ..errors import AppError
from .handout import fmt_range, fmt_time
from .text import bigram_set, compact_text

POLICY = (
    "本地规则多智能体：5 个角色由确定性规则 + 检索证据驱动；不调用外部大模型、不联网；"
    "回答只摘录或引用视频原文；无充分证据时拒答或只给线索。"
)
CAVEATS = [
    "多智能体是本地规则角色（检索员 / 课程助教 / 事实核查员 / 学习规划师 / 评议主席），不是大模型生成的自由文本。",
    "所有回答只引用视频原话或课件原文；相似度只用于排序，不是正确概率；以原片为准。",
]
_SRC_CN = {"asr": "老师原话", "ocr": "课件原文"}
_COMP_CN = {"asr": "老师原话", "ocr": "课件原文"}
_STATUS_RANK = {"ok": 0, "weak": 1, "empty": 2}
_LATIN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_\-]{2,}")
_CLAUSE_RE = re.compile(r"[^。；!?！？\n]+[。；!?！？]?")
_CITE_RE = re.compile(r"\b\d{1,2}\s*[:：]\s*\d{2}\b|第\s*\d+\s*[页章]|00:\d{2}|回原片")


def _now() -> tuple[str, str]:
    now = datetime.now().astimezone()
    return now.isoformat(timespec="seconds"), now.strftime("%Y-%m-%d %H:%M")


def _agent(aid: str, name: str, role: str, tone: str, verdict_label: str, summary: str, findings: list[str]) -> dict:
    return {"id": aid, "name": name, "role": role, "tone": tone, "verdict_label": verdict_label, "summary": summary, "findings": findings}


def _clauses(text: str) -> list[str]:
    return [m.group(0).strip(" \t\r\n。；;，,") for m in _CLAUSE_RE.finditer(text or "") if len(m.group(0).strip()) >= 4]


def _plain_key(text: str) -> str:
    """Normalised text for spotting OCR lines that repeat each other."""
    return re.sub(r"[\s，,。.；;：:、!?！？「」“”\"'()（）]+", "", text or "").lower()


def _typeset(text: str) -> str:
    """Add the usual spacing between Chinese characters and Latin/digits (visual only)."""
    out = re.sub(r"([\u4e00-\u9fff])([A-Za-z0-9])", r"\1 \2", text)
    out = re.sub(r"([A-Za-z0-9])([\u4e00-\u9fff])", r"\1 \2", out)
    return re.sub(r" {2,}", " ", out)


def _readable_text(text: str) -> str:
    """Presentation-only pass over extracted OCR/ASR text.

    OCR often returns a slide as short visual lines, with a repeated heading and a
    continuation line that begins with a comma. Deduplicate those lines and join
    the rest into a readable paragraph. No words are added or rewritten.
    """
    keep: list[str] = []
    for raw in (text or "").splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        line = re.sub(r"^[•·▪‣\-–—*]\s*", "", line)
        line = re.sub(r"^[，,。.；;：:\s]+", "", line)
        line = re.sub(r"[，,；;：:]+$", "", line)
        if not line:
            continue
        if re.match(r"^(自制课件|合成语音|非真实课堂|仅供|本页)", line):
            continue
        key = _plain_key(line)
        if not key:
            continue
        if any(_plain_key(x) == key for x in keep):
            continue
        if any(key in _plain_key(x) and len(key) >= 3 for x in keep):
            continue
        shorter = -1
        # If the new line extends an earlier short fragment, keep the fuller one.
        for i, old in enumerate(keep):
            old_key = _plain_key(old)
            if old_key and old_key in key and len(old_key) >= 3:
                shorter = i
                break
        if shorter >= 0:
            keep[shorter] = line
        else:
            keep.append(line)
    if not keep:
        return _typeset((text or "").strip())
    out = ""
    for line in keep:
        out += line
        if not re.search(r"[。！？；.!?;，,、：:]$", line):
            out += "。"
    return _typeset(out)


def _label_for_score(e: dict) -> str:
    return f'{e["time"]} · {"画面" if e["source"] == "ocr" else "语音"} · {e["score"]:.3f}'


def _quiz_chapter(question: dict, chapters: list[dict]) -> int | None:
    """Prefer the annotated slide. Rounded hints can overlap the preceding page."""
    slide = question.get("target_slide")
    if slide is not None:
        for chapter in chapters:
            if chapter.get("page") == slide:
                return chapter["index"]

    best = None
    longest = 0
    for hint in question.get("time_hints") or []:
        match = re.match(r"(\d+):(\d+)[–-](\d+):(\d+)", hint)
        if not match:
            continue
        m1, s1, m2, s2 = map(int, match.groups())
        start, end = (60 * m1 + s1) * 1000, (60 * m2 + s2) * 1000
        for chapter in chapters:
            overlap = min(end, chapter["end_ms"]) - max(start, chapter["start_ms"])
            if overlap > longest:
                longest = overlap
                best = chapter["index"]
    return best


class AssistantService:
    def __init__(self, settings: Any, db: Any, search: Any, handout: Any):
        self.settings = settings
        self.db = db
        self.search = search
        self.handout = handout

    # ------------------------------------------------------------------ helpers
    def _collect(self, query: str, video_id: str | None, mode: str, top_k: int) -> tuple[list[dict], list[dict]]:
        if video_id:
            v = self.db.get_video(video_id)
            if not v:
                raise AppError("VIDEO_NOT_FOUND", "视频不存在", 404)
            videos = [v]
        else:
            videos = self.db.list_videos()
        videos = [v for v in videos if v.get("active_rev")]
        if not videos:
            raise AppError("NOT_READY", "还没有已就绪的视频，请先在视频库导入并等待解析", 409, retryable=True)
        evidence: list[dict] = []
        per_video: list[dict] = []
        for v in videos:
            try:
                res = self.search.search(v["id"], query, mode, top_k=top_k)
            except AppError as exc:
                if video_id:
                    raise
                if exc.code in ("NOT_READY", "CHANNEL_UNAVAILABLE"):
                    continue
                raise
            per_video.append({"video_id": v["id"], "name": v.get("name") or v["id"], "status": res["status"], "hits": len(res["hits"]), "mode": mode})
            for i, h in enumerate(res["hits"]):
                src = h["source"]
                primary = h["ocr_text"] if src == "ocr" else h["asr_text"]
                companion = h["asr_text"] if src == "ocr" else h["ocr_text"]
                if not (primary or "").strip():
                    primary = companion or ""
                    companion = None
                primary = _readable_text(primary or "")
                companion = _readable_text(companion or "")
                evidence.append(
                    {
                        "video_id": v["id"],
                        "video_name": v.get("name") or v["id"],
                        "anchor_ms": int(h["anchor_ms"]),
                        "start_ms": int(h["start_ms"]),
                        "end_ms": int(h["end_ms"]),
                        "time": fmt_time(int(h["anchor_ms"])),
                        "time_range": fmt_range(int(h["start_ms"]), int(h["end_ms"])),
                        "source": src,
                        "source_label": _SRC_CN.get(src, src),
                        "text": (primary or "").strip(),
                        "companion": (companion or "").strip() or None,
                        "companion_label": _COMP_CN.get("asr" if src == "ocr" else "ocr", ""),
                        "score": float((h.get("scores") or {}).get("final") or 0.0),
                        "scores": h.get("scores") or {},
                        "status": res["status"],
                        "window_id": h.get("window_id"),
                        "unit_id": h.get("unit_id"),
                        "frame_id": h.get("frame_id"),
                    }
                )
        evidence.sort(key=lambda e: (_STATUS_RANK.get(e["status"], 9), -e["score"], e["anchor_ms"], e["video_id"]))
        evidence = evidence[:top_k]
        for i, e in enumerate(evidence, 1):
            e["evidence_id"] = f"E{i}"
        return evidence, per_video

    def _handout_for(self, video_id: str | None) -> dict | None:
        try:
            if video_id:
                return self.handout.build(video_id)
            vids = [v for v in self.db.list_videos() if v.get("active_rev")]
            if not vids:
                return None
            # prefer a video with a real alias / the demo clip when no video is specified
            alias = self.handout._alias_map()
            for v in vids:
                if v["id"] in alias:
                    return self.handout.build(v["id"])
            return self.handout.build(vids[0]["id"])
        except AppError:
            return None

    @staticmethod
    def _next_step(handout: dict | None, anchor_ms: int | None, fallback: str | None = None) -> dict:
        if not handout or not handout.get("chapters"):
            return {"chapter": None, "title": "先看配套讲义目录", "time_range": None, "anchor_ms": None, "text": fallback or "先读配套讲义的目录，确认问题属于哪一页。"}
        chs = handout["chapters"]
        chosen = None
        if anchor_ms is not None:
            for c in chs:
                if int(c["start_ms"]) <= anchor_ms < int(c["end_ms"]):
                    chosen = c
                    break
            if chosen is None:
                chosen = min(chs, key=lambda c: abs((int(c["start_ms"]) + int(c["end_ms"])) / 2 - anchor_ms))
        if chosen is None:
            chosen = chs[0]
        text = f'先读《配套讲义》第 {chosen["index"]} 章「{chosen["title"]}」（{chosen["time_range"]}），再回看原片 {chosen["time_range"]}；合上讲义复述课件原文，并做配套自测。'
        if fallback:
            text = fallback + " " + text
        return {"chapter": chosen["index"], "title": chosen["title"], "time_range": chosen["time_range"], "anchor_ms": chosen["start_ms"], "text": text}

    # ------------------------------------------------------------------ Q&A review
    def qa(
        self,
        *,
        query: str,
        video_id: str | None = None,
        student_answer: str | None = None,
        mode: str = "fusion",
        top_k: int = 5,
    ) -> dict:
        query = (query or "").strip()
        if not query or len(query) > 200:
            raise AppError("VALIDATION_ERROR", "query 去空白后须为 1–200 字符", 422)
        student_answer = (student_answer or "").strip() or None
        if student_answer and len(student_answer) > 2000:
            raise AppError("VALIDATION_ERROR", "同学回答最多 2000 字符", 422)
        evidence, per_video = self._collect(query, video_id, mode, top_k)
        ok_hits = [e for e in evidence if e["status"] == "ok"]
        weak_hits = [e for e in evidence if e["status"] == "weak"]
        has_strong = bool(ok_hits)
        has_weak = bool(weak_hits)
        top = evidence[0] if evidence else None
        generated_iso, generated_label = _now()

        # ---- tutor: extractive answer, never free-form
        if has_strong:
            t = ok_hits[0]
            answer = f'《{t["video_name"]}》{t["time"]}，{t["source_label"]}：\n「{t["text"]}」'
            answer_tone = "good"
        elif has_weak:
            t = weak_hits[0]
            answer = (
                f'视频里没有找到很确定的答案。最接近的是 {t["time"]} 的{t["source_label"]}'
                f'（相似度偏低，仅供参考）：「{t["text"]}」\n'
                "可以换一种说法，或切换“仅语音 / 仅画面”再试。"
            )
            answer_tone = "warn"
        else:
            t = None
            answer = "视频里没有讲到这个问题，我就不乱猜了。可以换一种说法，或换一个视频再问。"
            answer_tone = "bad"

        # ---- student answer review (optional)
        student_review = None
        if student_answer:
            # Judge against the single strongest evidence card: it is the one shown first
            # in the UI and the fairest target for a short student answer.
            basis = (ok_hits or weak_hits or evidence)[:1]
            ev_text = " ".join((e.get("text") or "") + " " + (e.get("companion") or "") for e in basis)
            ans_grams = bigram_set(student_answer)
            ev_grams = bigram_set(ev_text)
            coverage = (len(ans_grams & ev_grams) / len(ev_grams)) if ev_grams else 0.0
            q_grams = bigram_set(query)
            q_recall = (len(q_grams & ans_grams) / len(q_grams)) if q_grams else 0.0
            has_citation = bool(_CITE_RE.search(student_answer))
            missing: list[str] = []
            for e in basis:
                for cl in _clauses(e.get("text") or ""):
                    cg = bigram_set(cl)
                    if len(cg) >= 3 and (len(cg & ans_grams) / len(cg)) < 0.18:
                        missing.append(cl)
            # de-duplicate and keep short clauses only
            seen: set[str] = set()
            missing_u = []
            for m in missing:
                k = compact_text(m)
                if k not in seen:
                    seen.add(k)
                    missing_u.append(m[:80])
            missing = missing_u[:4]
            ev_compact = compact_text(ev_text)
            q_compact = compact_text(query)
            unsupported = []
            for tok in _LATIN_RE.findall(student_answer):
                low = tok.lower()
                if low not in ev_compact and low not in q_compact:
                    unsupported.append(tok)
            unsupported = list(dict.fromkeys(unsupported))[:8]

            if not has_strong:
                s_verdict, s_tone, s_label = "unverifiable", "bad", "无法核对：视频中没有充分证据"
                s_summary = "当前只有弱证据或没有证据，不能判断同学回答是否正确；请先补充检索或换一种问法。"
            elif coverage >= 0.42 and has_citation and not unsupported:
                s_verdict, s_tone, s_label = "supported", "good", "证据支持 · 可采纳"
                s_summary = "回答的主要内容能在视频原文中找到依据，并给出了回看线索；建议保留原片时间。"
            elif coverage >= 0.18:
                s_verdict, s_tone, s_label = "partial", "warn", "部分支持 · 建议补证"
                s_summary = "回答覆盖了部分证据，但还有未覆盖的原文要点、缺少时间引用或出现证据外的术语，建议对照原片补全。"
            else:
                s_verdict, s_tone, s_label = "unsupported", "bad", "证据不足 · 建议重答"
                s_summary = "回答与视频原文的重合度低；请先看证据卡与配套讲义，再引用原话作答。"
            student_review = {
                "verdict": s_verdict,
                "verdict_label": s_label,
                "tone": s_tone,
                "summary": s_summary,
                "coverage": round(coverage * 100, 1),
                "question_recall": round(q_recall * 100, 1),
                "has_citation": has_citation,
                "missing_clauses": missing,
                "unsupported_terms": unsupported,
                "answer_length": len(student_answer),
            }

        # ---- planner next step (when searching all videos, align with the top evidence's video)
        handout_video_id = video_id or (top["video_id"] if top is not None else None)
        handout = self._handout_for(handout_video_id) if handout_video_id else None
        if top is not None:
            next_step = self._next_step(handout, top["anchor_ms"])
        else:
            next_step = {"chapter": None, "title": "先读配套讲义目录", "time_range": None, "anchor_ms": None, "text": "先翻配套讲义目录，确认问题是否属于本视频；或换一种说法、切换检索模式再问。"}

        # ---- five agents
        retr_tone = "good" if has_strong else ("warn" if has_weak else "bad")
        retr_label = "证据充分" if has_strong else ("仅弱证据" if has_weak else "未找到证据")
        retr_findings = [f'《{e["video_name"]}》 {_label_for_score(e)} · {e["status"]}' for e in evidence[:3]] or ["所有目标视频均未返回候选"]
        agents = [
            _agent("retriever", "检索员", "在视频库里找候选证据", retr_tone, retr_label,
                   f'检索「{query}」：{len(evidence)} 条候选，来自 {len(per_video)} 条已就绪视频（{mode} 模式）。', retr_findings),
            _agent("tutor", "课程助教", "起草回答：只摘录原文", answer_tone,
                   {"good": "已起草（原文摘录）", "warn": "仅给线索", "bad": "拒答"}[answer_tone],
                   "回答完全由证据原文拼成，不添加视频之外的结论。" if has_strong else ("只给最接近的弱线索，不作确定回答。" if has_weak else "没有证据，明确拒答。"),
                   [f"引用 {1 if has_strong else 0} 条证据原文" + ("（附同窗上下文）" if has_strong and top and top.get("companion") else ""), "不使用生成式补写"]),
        ]
        aud_findings: list[str] = []
        if student_review:
            aud_tone = {"supported": "good", "partial": "warn"}.get(student_review["verdict"], "bad")
            aud_label = student_review["verdict_label"]
            aud_summary = f'对同学回答的评议：{student_review["summary"]}（原文覆盖 {student_review["coverage"]}%，引用时间/页码：{"有" if student_review["has_citation"] else "无"}）'
            aud_findings.append(f'原文覆盖 {student_review["coverage"]}%；问题相关词覆盖 {student_review["question_recall"]}%；时间/页码引用：{"有" if student_review["has_citation"] else "无"}')
            if student_review["missing_clauses"]:
                aud_findings.append("未覆盖的证据要点：" + "；".join(student_review["missing_clauses"][:2]))
            if student_review["unsupported_terms"]:
                aud_findings.append("证据外术语：" + "、".join(student_review["unsupported_terms"]))
        else:
            aud_tone = "good" if has_strong else ("bad" if has_weak else "bad")
            aud_label = "通过：有据可查" if has_strong else ("不通过：仅弱证据" if has_weak else "不通过：无证据")
            aud_summary = "逐条核对：回答只引用证据原文并附时间戳/页，未发现无依据的断言。" if has_strong else ("最接近的证据低于阈值，不能作为确定回答；按从严原则只给线索。" if has_weak else "没有任何候选证据支持回答；主席应拒答。")
            aud_findings.append("全部引用来自检索命中原文，已标出时间与来源" if has_strong else "证据状态为 weak/empty，未当作确定答案")
            aud_findings.append("不把相似度当作正确概率")
        agents.append(_agent("auditor", "事实核查员", "检查每句话是否有证据", aud_tone, aud_label, aud_summary, aud_findings))
        agents.append(_agent("planner", "学习规划师", "给出下一步学习行动", "info", "下一步学习建议", next_step["text"],
                            [f'定位到：{next_step["title"]}（{next_step["time_range"] or "—"}）', "配套讲义同章可读原文与关键帧"]))
        if student_review:
            chair_tone = student_review["tone"]
            chair_label = student_review["verdict_label"]
            chair_summary = f'5 个角色完成评议；主席采纳事实核查员的结论：{student_review["verdict_label"]}。'
        else:
            chair_tone = "good" if has_strong else ("warn" if has_weak else "bad")
            chair_label = {"good": "证据充分 · 可回答", "warn": "弱证据 · 仅提供线索", "bad": "无依据 · 拒答"}[chair_tone]
            chair_summary = {"good": "检索员、助教与核查员意见一致：有充分原文依据，可回答并回看原片核对。", "warn": "检索员发现弱线索；核查员认为不足以作答，主席采纳从严意见，只展示线索。", "bad": "没有证据支持回答；按“不编答案”原则，主席裁定拒答。"}[chair_tone]
        agents.append(_agent("chair", "评议主席", "汇总裁决与保留意见", chair_tone, chair_label, chair_summary,
                            ["一致意见：证据优先、原文可核对", "无重大分歧" if not student_review or student_review["verdict"] == "supported" else "少数/保留意见：建议补证后再采纳"]))
        consensus = chair_summary
        dissent = ["无重大分歧"] if chair_tone == "good" else ["核查员从严：弱证据/证据外断言不得当作结论"]
        final_tone = student_review["tone"] if student_review else chair_tone
        final_label = student_review["verdict_label"] if student_review else chair_label
        final_verdict = student_review["verdict"] if student_review else {"good": "pass", "warn": "caution", "bad": "reject"}[chair_tone]
        return {
            "mode": "qa",
            "query": query,
            "mode_used": mode,
            "video_id": video_id,
            "generated_at": generated_iso,
            "generated_label": generated_label,
            "policy": POLICY,
            "caveats": CAVEATS,
            "final": {
                "verdict": final_verdict,
                "verdict_label": final_label,
                "tone": final_tone,
                "answer": answer,
                "citations": evidence[:3],
                "next_step": next_step,
                "student_review": student_review,
            },
            "student_review": student_review,
            "evidence": evidence,
            "per_video": per_video,
            "agents": agents,
            "consensus": consensus,
            "dissent": dissent,
        }

    # ------------------------------------------------------------------ study plan
    def plan(self, *, video_id: str | None = None, days: int = 7, minutes_per_day: int = 30, goal: str = "期末速成") -> dict:
        if not video_id:
            vids = [v for v in self.db.list_videos() if v.get("active_rev")]
            if not vids:
                raise AppError("NOT_READY", "还没有已就绪的视频，请先在视频库导入并等待解析", 409, retryable=True)
            video_id = vids[0]["id"]
        video = self.db.get_video(video_id)
        if not video:
            raise AppError("VIDEO_NOT_FOUND", "视频不存在", 404)
        if not video.get("active_rev"):
            raise AppError("NOT_READY", "视频尚未解析完成，请等待就绪后再生成学习计划", 409, retryable=True)
        handout = self.handout.build(video_id)
        chapters = handout["chapters"]
        n = len(chapters)
        if n == 0:
            raise AppError("NOT_READY", "没有可用于生成计划的章节", 409, retryable=True)
        budget = int(days) * int(minutes_per_day)

        est: list[int] = []
        q_by_ch: dict[int, list[dict]] = {c["index"]: [] for c in chapters}
        for q in handout.get("self_test", []):
            chapter = _quiz_chapter(q, chapters)
            if chapter is not None:
                q_by_ch[chapter].append(q)
        for c in chapters:
            dur_min = max(0.0, (int(c["end_ms"]) - int(c["start_ms"])) / 60000.0)
            read = max(1.5, len(c["ocr_lines"]) * 0.35 + len(c["asr"]) * 0.22)
            est.append(max(3, int(round(dur_min * 0.7 + read))))
        study_minutes = sum(est)

        # distribute chapters across min(days, n) days by balanced count
        study_days = min(int(days), n)
        base, extra = divmod(n, study_days)
        groups: list[list[int]] = []
        pos = 0
        for gi in range(study_days):
            size = base + (1 if gi < extra else 0)
            groups.append(list(range(pos, pos + size)))
            pos += size
        schedule: list[dict] = []
        all_self_test = handout.get("self_test", [])
        for di, grp in enumerate(groups, 1):
            tasks = []
            for ci in grp:
                c = chapters[ci]
                qs = q_by_ch.get(c["index"], [])
                acts = [
                    f'读《配套讲义》第 {c["index"]} 章「{c["title"]}」（{c["time_range"]}）',
                    f'回看原片 {c["time_range"]}，对照课件原文与老师原话',
                    "合上讲义，用自己的话复述本页要点，再回原片核对",
                ]
                if qs:
                    acts.append("做本章配套自测：" + "、".join(q["id"] for q in qs))
                tasks.append({
                    "chapter": c["index"],
                    "title": c["title"],
                    "time_range": c["time_range"],
                    "start_ms": c["start_ms"],
                    "anchor_ms": c["start_ms"],
                    "est_minutes": est[ci],
                    "actions": acts,
                    "self_test": [{"id": q["id"], "query": q["query"], "type_cn": q["type_cn"], "time_hints": q["time_hints"]} for q in qs],
                })
            day_est = sum(t["est_minutes"] for t in tasks)
            first, last = grp[0], grp[-1]
            title = f'第 {di} 天 · 第 {chapters[first]["index"]}–{chapters[last]["index"]} 章' if len(grp) > 1 else f'第 {di} 天 · 第 {chapters[first]["index"]} 章'
            schedule.append({
                "day": di,
                "title": title,
                "kind": "study",
                "minutes": day_est,
                "tasks": tasks,
                "checkpoint": "合上讲义，用 1 分钟复述本章要点；完成配套自测；回原片核对错处。",
            })
        # extra days beyond chapter count: spaced review / self-test days
        for di in range(study_days + 1, int(days) + 1):
            review_min = max(10, min(int(minutes_per_day), int(round(study_minutes / study_days))))
            schedule.append({
                "day": di,
                "title": f"第 {di} 天 · 复盘与自测",
                "kind": "review",
                "minutes": review_min,
                "tasks": [{
                    "chapter": None,
                    "title": "总复盘：回看讲义目录与全部自测",
                    "time_range": fmt_range(0, int(handout["video"]["duration_ms"])),
                    "start_ms": 0,
                    "anchor_ms": 0,
                    "est_minutes": review_min,
                    "actions": [
                        "遮住讲义，按目录回忆每章要点；标记想不起来的章节",
                        "重做配套自测，回到对应原片片段核对",
                        "把仍然混淆的 1–2 处写进错题本，考前只看它们",
                    ],
                    "self_test": [{"id": q["id"], "query": q["query"], "type_cn": q["type_cn"], "time_hints": q["time_hints"]} for q in all_self_test],
                }],
                "checkpoint": "只看错题与讲义目录；能合上材料复述每一章标题与要点即过关。",
            })

        # A free minute on another day cannot cover an overloaded study day.
        total_est = sum(day["minutes"] for day in schedule)
        busiest = max(schedule, key=lambda day: day["minutes"])
        peak = busiest["minutes"]
        tight = peak > minutes_per_day
        timing = (
            f'第 {busiest["day"]} 天需 {peak} 分钟，超出当天预算 {peak - minutes_per_day} 分钟。建议增加每天时间或重新分配任务。'
            if tight else "每天的任务都在预算内。"
        )
        planner_tone = "warn" if tight else "good"
        planner_label = "时间偏紧 · 建议加时" if tight else "预算可行"
        planner_summary = f'{days} 天 × {minutes_per_day} 分钟 = {budget} 分钟预算，覆盖 {n} 章，含复盘共约 {total_est} 分钟。' + timing
        planner_findings = [
            f"总预算 {budget} 分钟；章节预计 {study_minutes} 分钟（逐章估算：原片时长 + 读讲义 + 复述）",
            f"共 {n} 章，分到 {study_days} 个学习日" + (f"，另 {int(days) - study_days} 个复盘日" if int(days) > study_days else ""),
            "每章都有对应的原片时间段与讲义章节，学完可立即回看核对",
        ]
        planner_findings.append(timing)
        # tutor: most content-heavy chapters & self-test
        ranked = sorted(range(n), key=lambda i: (-(len(q_by_ch.get(chapters[i]["index"], []))), -est[i], i))
        focus = [chapters[i] for i in ranked[:2]]
        tutor_findings = [f'第 {c["index"]} 章「{c["title"]}」（{c["time_range"]}）' + (f' · {len(q_by_ch.get(c["index"], []))} 道自测' if q_by_ch.get(c["index"]) else "") for c in focus]
        tutor_summary = f'全片共 {n} 章、讲义 {handout["meta"]["n_pages"]} 页课件 + {handout["meta"]["n_asr"]} 条老师原话；建议按“读讲义 → 回看原片 → 合上复述 → 自测”的顺序。'
        auditor_findings = [
            f"覆盖检查：{n}/{n} 章均被安排，无遗漏",
            "每个任务都有对应的讲义章节与原片时间范围",
            f"时间检查：总预算 {budget} 分钟，计划用时 {total_est} 分钟。{timing}",
        ]
        review_tip = (
            f"第 {study_days + 1} 天起复盘错题与目录。"
            if days > study_days else "本次没有单独的复盘日，请在每天学习后核对错题。"
        )
        agents = [
            _agent("planner", "学习规划师", "把章节分到每天", planner_tone, planner_label, planner_summary, planner_findings),
            _agent("tutor", "课程助教", "指出内容重点与学法", "info", "先读讲义，再回看", tutor_summary, tutor_findings),
            _agent("auditor", "事实核查员", "检查计划覆盖与预算", "warn" if tight else "good", "时间不足 · 需调整" if tight else "覆盖完整 · 预算可行", "逐项核对章节覆盖、原片时间与分钟预算；所有任务都能落到视频原文或讲义。", auditor_findings),
            _agent("coach", "督学教练", "给出执行节奏与复盘", "info", "先复述，再自测", "学完一章先合上讲义复述，再回原片核对，最后做自测。", ["读讲义 → 回看原片 → 合上复述 → 配套自测", review_tip]),
            _agent("chair", "评议主席", "汇总裁决", "warn" if tight else "good", "时间偏紧 · 建议加时" if tight else "计划可执行", "评议一致：章节覆盖完整、任务有据可查。" + ("但时间预算不足，建议加时或延长时间，否则容易赶进度。" if tight else "按每天建议分钟执行即可。"), ["一致意见：先读讲义 + 回看原片 + 自测", "保留意见：" + ("时间不足，需调整预算" if tight else "无重大分歧")]),
        ]
        final_label = "计划可执行" if not tight else "时间偏紧 · 建议加时"
        return {
            "mode": "plan",
            "generated_at": _now()[0],
            "generated_label": _now()[1],
            "policy": POLICY,
            "caveats": CAVEATS + ["学习计划按视频页数、原片时长与内容量自动估算，不是教师官方安排，也不猜测考试范围；请按自己的考试范围与作息调整。"],
            "params": {"video_id": video_id, "days": int(days), "minutes_per_day": int(minutes_per_day), "goal": goal},
            "video": {"id": video_id, "name": video.get("name") or video_id, "duration_ms": int(handout["video"]["duration_ms"]), "rev": video.get("active_rev")},
            "goal": goal,
            "final": {
                "verdict": "tight" if tight else "feasible",
                "verdict_label": final_label,
                "tone": "warn" if tight else "good",
                "summary": planner_summary,
                "total_estimated_minutes": total_est,
                "budget_minutes": budget,
                "chapters": n,
                "days": int(days),
                "study_days": study_days,
                "review_days": int(days) - study_days,
                "self_test_total": len(all_self_test),
            },
            "schedule": schedule,
            "agents": agents,
            "consensus": "5 个角色完成评议：" + ("章节覆盖完整、时间充足，按计划执行。" if not tight else "章节覆盖完整，但时间偏紧；主席建议增加每天分钟数或天数后再执行。"),
            "dissent": [] if not tight else ["事实核查员：预算不足，不能保证按量完成"],
            "handout": {"title": handout["title"], "meta": handout["meta"]},
        }
