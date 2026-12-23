#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 TimeSeek 题面草稿：_work/media/question_drafts.jsonl。

- demo：沿用交接包 questions.example.jsonl 的 q01–q08（query 原文保留，补充 target_slide 与 rationale）。
- lecture_main：16 题（exact 3 / paraphrase 3 / screen 3 / mixed 3 / absent 4）。
- blind_test：30 题（exact 6 / paraphrase 6 / screen 6 / mixed 6 / absent 6）。

intervals_ms 从 samples/manifest.json 的实际页边界读取（左闭右开 [start_ms, end_ms)）；
absent 题为 []，target_slide 为 null。所有题目不写页码/时间提示，不用视频标题原句。
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

MEDIA_DIR = Path(__file__).resolve().parent
ROOT = MEDIA_DIR.parents[1]
MANIFEST_PATH = ROOT / "samples" / "manifest.json"
OUT_PATH = MEDIA_DIR / "question_drafts.jsonl"
SCRIPTS_PATH = MEDIA_DIR / "scripts.json"

# 仅画面题：必须只出现在幻灯片、不能被口播（或 ASR）读出的关键词
SCREEN_TERMS = {
    "q01": ["Early Stopping", "EarlyStopping"],
    "q04": ["耐心值", "5"],
    "lm07": ["Early Stopping", "耐心值", "patience"],
    "lm08": ["Dropout", "丢弃率", "0.5"],
    "lm09": ["Batch Normalization", "批归一化"],
    "bt13": ["BPE", "字节对编码", "未登录词", "OOV"],
    "bt14": ["缩放点积注意力", "softmax", "√d_k"],
    "bt15": ["多头注意力", "8 个头", "64 维", "Multi-Head"],
    "bt16": ["残差连接", "层归一化", "LayerNorm", "Residual", "子层"],
    "bt17": ["位置编码", "Positional Encoding", "正弦", "余弦", "三角函数", "sin", "cos"],
    "bt18": ["BERT", "Masked LM", "NSP", "掩码语言模型", "下一句预测"],
}

# mixed 题：口播锚点（应在目标页口播出现）与画面锚点（只应在目标页幻灯片出现）
MIXED_ANCHORS = {
    "q05": {"oral": ["记下", "英文名", "参数"], "screen": ["早停", "Early Stopping"]},
    "lm10": {"oral": ["参数平方和", "惩罚项", "λ"], "screen": ["0.01", "λ = 0.01"]},
    "lm11": {"oral": ["预热", "余弦"], "screen": ["Cosine Annealing", "余弦退火"]},
    "lm12": {"oral": ["精确率", "召回率", "合起来"], "screen": ["F1 = 2PR / (P + R)", "F1"]},
    "bt19": {"oral": ["总文档数", "取对数"], "screen": ["IDF = log(N / df)", "IDF"]},
    "bt20": {"oral": ["上下文", "预测中心词", "预测它周围的词"], "screen": ["CBOW", "Skip-gram"]},
    "bt21": {"oral": ["按顺序", "门控单元"], "screen": ["遗忘门", "输入门", "输出门"]},
    "bt22": {"oral": ["固定长度", "瓶颈"], "screen": ["信息瓶颈"]},
    "bt23": {"oral": ["加权求和", "查询", "键和值"], "screen": ["Query", "Key", "Value"]},
    "bt24": {"oral": ["捷径", "梯度"], "screen": ["残差连接", "Residual Connection"]},
}

# type, query, target_slide, rationale
DEMO = [
    ("screen", "Early Stopping", 3,
     "仅出现在第 3 页幻灯片（标题与要点）；口播只说“请记下这项方法的英文名和参数”，未念出 Early Stopping。沿用交接包 q01。"),
    ("paraphrase", "为什么训练效果变好，换一批数据反而差了", 2,
     "改述第 2 页口播“训练误差还在下降，可换一批样本后误差却升高了”，指向过拟合现象；与口播不逐字相同。沿用交接包 q02。"),
    ("exact", "一批样本留出来，不参与训练", 1,
     "第 1 页口播原句片段（“我们把一批样本留出来，不参与训练”）。沿用交接包 q03。"),
    ("screen", "哪一页显示耐心值 5", 3,
     "“耐心值 5”只在第 3 页幻灯片出现；口播没有“耐心值”，也没有念出数字 5。沿用交接包 q04。"),
    ("mixed", "在哪里提示记下早停方法的英文名称和参数", 3,
     "口播“请记下这项方法的英文名和参数” + 幻灯片“早停 Early Stopping”；需结合两路上下文。沿用交接包 q05。"),
    ("paraphrase", "模型没再提升时应该保留哪一版", 4,
     "改述第 4 页口播“保留验证表现最好的那个版本”。沿用交接包 q06。"),
    ("absent", "校园停车费是多少", None,
     "片中没有任何停车收费信息，且不使用片中术语。沿用交接包 q07。"),
    ("absent", "期末考场安排在哪栋教学楼", None,
     "片中没有任何考试安排信息，且不使用片中术语。沿用交接包 q08。"),
]

LECTURE = [
    ("exact", "训练误差持续下降，而验证误差先降后升", 3,
     "第 3 页口播原句片段，直接描述过拟合的直观信号。"),
    ("exact", "验证损失连续若干轮都没有再下降", 6,
     "第 6 页口播原句片段，描述早停的触发条件。"),
    ("exact", "测试集只能用一次", 14,
     "第 14 页口播原句片段（“记住，测试集只能用一次，验证集才是用来调参的”）。"),
    ("paraphrase", "训练集上很准的模型，为什么换一批新数据就不行了？", 3,
     "改述第 3 页“模型在训练集上表现非常好……换一批没见过的数据，误差却升高了”，非口播原句。"),
    ("paraphrase", "想让模型自动挑出真正有用的特征，可以加哪种惩罚项？", 8,
     "改述第 8 页 L1 正则化的效果“很多特征对应的权重是零，相当于自动做了一次特征选择”，非口播原句。"),
    ("paraphrase", "训练样本不够多时，怎样用已有的数据变出更多样本？", 10,
     "改述第 10 页数据增强的动机与做法“对已有的样本做一些不改变语义的变换，生成更多样的训练数据”。"),
    ("screen", "课件里把 Early Stopping 的耐心值设成了几轮？", 6,
     "仅画面题：Early Stopping、耐心值与数字 5 只写在第 6 页幻灯片；口播只说“早停/容忍轮数/连续多少轮”，未念出这些词或数字。"),
    ("screen", "Dropout 的丢弃率 p 取了多少？", 9,
     "仅画面题：Dropout、丢弃率 p 与 0.5 只写在第 9 页幻灯片；口播只说“随机失活/关闭一半”，未念 Dropout、丢弃率或 p。"),
    ("screen", "Batch Normalization 一般放在网络的什么位置？", 11,
     "仅画面题：英文名 Batch Normalization 只在第 11 页幻灯片；口播用“这种归一化层”指代。答案（卷积层/全连接层之后、激活函数之前）也只写在幻灯片。"),
    ("mixed", "老师说的在损失里加参数平方和的那个惩罚项，屏幕上给的 λ 是多少？", 7,
     "口播说明“在损失函数里加参数平方和的惩罚项”并提到 λ，但取值 0.01 只写在幻灯片；需口播定位 + 画面读数。"),
    ("mixed", "老师提到先预热再按余弦下降，屏幕上给的这个调度方法英文名是什么？", 12,
     "口播描述“先预热再按余弦曲线下降”，英文名 Cosine Annealing 只写在幻灯片。"),
    ("mixed", "老师说的那个把精确率和召回率合起来的指标，屏幕上的公式怎么写？", 13,
     "口播提到“用一个指标把精确率和召回率合起来，具体公式写在屏幕上”；F1 公式只在幻灯片。"),
    ("absent", "食堂中午几点开始供应午饭？", None,
     "片中只讲模型评估与正则化，没有任何食堂供餐信息，且不使用片中术语。"),
    ("absent", "学校图书馆周末几点闭馆？", None,
     "片中没有图书馆开放时间信息，且不使用片中术语。"),
    ("absent", "校园网密码忘了应该去哪里重置？", None,
     "片中没有校园网或密码重置信息，且不使用片中术语。"),
    ("absent", "这学期期中考试的考场安排在哪栋教学楼？", None,
     "片中没有考试安排信息，且不使用片中术语。"),
]

BLIND = [
    # ---- exact 6：口播原句片段 ----
    ("exact", "意思相近的词，向量也应该相近", 1,
     "第 1 页口播原句片段，说明好的文本表示应保留语义相似性。"),
    ("exact", "只统计每个词出现了多少次", 3,
     "第 3 页口播原句片段，描述词袋模型的核心做法。"),
    ("exact", "编码器先把输入的整句话读进去", 7,
     "第 7 页口播原句片段，描述 Seq2Seq 编码器的动作。"),
    ("exact", "查询和每个键算相似度", 8,
     "第 8 页口播原句片段，描述注意力权重的计算。"),
    ("exact", "把句子的词打乱，只要每个词还在，结果几乎一样", 11,
     "第 11 页口播原句片段，说明自注意力不感知顺序、需要位置信息。"),
    ("exact", "预训练加微调的范式，把大规模语料上学到的语言知识迁移到下游任务", 14,
     "第 14 页口播原句片段（总结页；第 13 页只说“预训练加微调的范式”，不含后半句，可唯一指向第 14 页）。"),
    # ---- paraphrase 6：改述，不与口播逐字相同 ----
    ("paraphrase", "分词切得太粗或者太细，各会带来什么问题？", 2,
     "改述第 2 页“切得太粗，词表会很大……切得太细，序列变长，语义也会变弱”，非口播原句。"),
    ("paraphrase", "一个词在很多篇文档里都出现，为什么它的权重反而要降低？", 4,
     "改述第 4 页“如果它在很多文档里都出现，说明太普通，权重就该降下来”，非口播原句。"),
    ("paraphrase", "循环网络为什么记不住很早之前出现的信息？", 6,
     "改述第 6 页“序列一长，误差反向传播要经过很多步……模型就很难记住很早之前的内容”，非口播原句。"),
    ("paraphrase", "Transformer 为什么能一次并行处理整个序列？", 9,
     "改述第 9 页“完全依赖注意力”“所有位置可以并行计算”，非口播原句。"),
    ("paraphrase", "同时做多组注意力，比只做一组好在哪里？", 10,
     "改述第 10 页“单一一种注意力只能关注一种关系……增加了模型容量”，非口播原句。"),
    ("paraphrase", "为什么现在通常先在海量文本上训练，再针对具体任务调整？", 13,
     "改述第 13 页“现在可以先在海量文本上做预训练……再针对具体任务做微调”，非口播原句。"),
    # ---- screen 6：关键词只在幻灯片，口播（及 ASR）读不出 ----
    ("screen", "BPE 是为了解决什么问题？", 2,
     "仅画面题：BPE、字节对编码、未登录词 OOV 只写在第 2 页幻灯片；口播只说“把不常见的词拆成更小的片段”“没见过的词”，未念 BPE/子词/未登录词。"),
    ("screen", "缩放点积注意力里，softmax 之前要先除以什么？", 9,
     "仅画面题：缩放点积注意力、softmax、√d_k 只写在第 9 页幻灯片；口播只说“自注意力/做内积/缩放因子/归一化”，未念这些术语。"),
    ("screen", "多头注意力一共用了几个头？每个头多少维？", 10,
     "仅画面题：多头注意力、8 个头、64 维只写在第 10 页幻灯片；口播只说“并行地做多组注意力”“每一组的维度”，未说“头”、8 或 64。"),
    ("screen", "残差连接和层归一化组合后，子层的输出写成什么形式？", 12,
     "仅画面题：残差连接、层归一化、LayerNorm、子层只写在第 12 页幻灯片；口播只说“把这个模块的输入直接加到它的输出上”“做归一化”，未念这些词；公式只在幻灯片。"),
    ("screen", "位置编码 Positional Encoding 用了哪两个三角函数？", 11,
     "仅画面题：位置编码、Positional Encoding、正弦与余弦只写在第 11 页幻灯片；口播只说“位置信息/位置向量/周期函数”，未念这些术语或 sin/cos。"),
    ("screen", "BERT 预训练时用了哪两个任务？", 13,
     "仅画面题：BERT、Masked LM、NSP、掩码语言模型、下一句预测只写在第 13 页幻灯片；口播只说“有一类很有代表性的模型”“把词遮住猜回来”“判断两句话是否前后相连”。"),
    # ---- mixed 6：口播 + 画面 ----
    ("mixed", "老师说的那个由总文档数和包含该词的文档数算出来的权重，屏幕上的公式怎么写？", 4,
     "口播说“逆文档频率用总文档数除以包含该词的文档数，再取对数”，公式 IDF = log(N / df) 只写在幻灯片；需口播定位 + 画面读公式。"),
    ("mixed", "老师说的用上下文预测中心词、以及反过来用中心词预测上下文，屏幕上分别给这两种任务起了什么名字？", 5,
     "口播描述了两种训练任务但未说名字；CBOW 与 Skip-gram 只写在第 5 页幻灯片。"),
    ("mixed", "老师说的那种按顺序逐词读取的网络，屏幕上列出了哪三个门？", 6,
     "口播说“按顺序一个词一个词地读”“几个门控单元，分别决定忘掉、写入、输出”，但未说门名；遗忘门、输入门、输出门只写在第 6 页幻灯片。"),
    ("mixed", "老师说的编码器压缩出来的固定长度向量，屏幕上把它称作什么瓶颈？", 7,
     "口播说“压缩成一个固定长度的上下文向量”“有一个明显的瓶颈”；“信息瓶颈”只写在第 7 页幻灯片。"),
    ("mixed", "老师说的用权重对值做加权求和时，屏幕上把查询、键、值写成了哪三个英文词？", 8,
     "口播说“查询、键和值”“对值做加权求和”，但只用了中文；Query、Key、Value 只写在第 8 页幻灯片。"),
    ("mixed", "老师说的那条让信息和梯度直接绕过去的捷径，屏幕上把它叫什么？", 12,
     "口播说“让信息有一条捷径可以绕过去，反向传播时梯度能更顺畅地流回前面的层”；“残差连接 Residual Connection”只写在第 12 页幻灯片。"),
    # ---- absent 6：片中无答案，不用片中术语 ----
    ("absent", "学校游泳馆周末开放到几点？", None,
     "片中只讲 NLP 文本表示与注意力，没有游泳馆开放时间，且不使用片中术语。"),
    ("absent", "课程期末报告的截止日期是哪一天？", None,
     "片中没有课程报告或截止日期信息，且不使用片中术语。"),
    ("absent", "校车从东门到火车站要多久？", None,
     "片中没有校车或交通信息，且不使用片中术语。"),
    ("absent", "图书馆借的书过期了要交多少罚款？", None,
     "片中没有图书馆借阅或罚款信息，且不使用片中术语。"),
    ("absent", "这学期线性代数课在哪个教室上课？", None,
     "片中没有课程教室信息，且不使用片中术语。"),
    ("absent", "校园卡丢了应该去哪个办公室补办？", None,
     "片中没有校园卡补办信息，且不使用片中术语。"),
]

EXPECTED = {
    "demo": {"screen": 2, "paraphrase": 2, "exact": 1, "mixed": 1, "absent": 2},
    "lecture_main": {"exact": 3, "paraphrase": 3, "screen": 3, "mixed": 3, "absent": 4},
    "blind_test": {"exact": 6, "paraphrase": 6, "screen": 6, "mixed": 6, "absent": 6},
}


def slide_text(slide: dict) -> str:
    parts = [slide.get("title", "")]
    for b in slide.get("bullets", []):
        parts.append(b["text"] if isinstance(b, dict) else str(b))
    m = slide.get("matrix")
    if m:
        parts.extend(m.get("col_headers", []))
        parts.extend(m.get("row_headers", []))
        for row in m.get("cells", []):
            parts.extend(row)
        parts.append(m.get("note", ""))
        parts.append(m.get("label", ""))
    return "\n".join(parts)


def norm(s: str) -> str:
    return re.sub(r"\s+", "", s).lower()


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    spec = json.loads(SCRIPTS_PATH.read_text(encoding="utf-8"))
    rows = []
    qid = 0

    def add(video: str, split: str, qtype: str, query: str, target: int | None, rationale: str):
        nonlocal qid
        qid += 1
        if video == "demo":
            qid -= 1  # demo 保持 q01–q08 命名，单独处理
            raise RuntimeError("demo ids are assigned separately")
        v = manifest["videos"][video]
        slides = v["slides"]
        if target is None:
            intervals = []
            assert qtype == "absent", f"{video} 只有 absent 可为 null target：{query}"
        else:
            assert 1 <= target <= len(slides), f"target 超界：{video} {target}"
            assert qtype != "absent", f"absent 题不应有 target：{query}"
            s = slides[target - 1]
            intervals = [[int(s["start_ms"]), int(s["end_ms"])]]
        rows.append({
            "id": "",
            "video": video,
            "split": split,
            "type": qtype,
            "query": query,
            "intervals_ms": intervals,
            "target_slide": target,
            "rationale": rationale,
        })

    for i, (qtype, query, target, rationale) in enumerate(DEMO, start=1):
        s = manifest["videos"]["demo"]["slides"][target - 1] if target else None
        rows.append({
            "id": f"q{i:02d}",
            "video": "demo",
            "split": "dev",
            "type": qtype,
            "query": query,
            "intervals_ms": [[int(s["start_ms"]), int(s["end_ms"])]] if s else [],
            "target_slide": target,
            "rationale": rationale,
        })
    for i, (qtype, query, target, rationale) in enumerate(LECTURE, start=1):
        add("lecture_main", "dev", qtype, query, target, rationale)
        rows[-1]["id"] = f"lm{i:02d}"
    for i, (qtype, query, target, rationale) in enumerate(BLIND, start=1):
        add("blind_test", "test", qtype, query, target, rationale)
        rows[-1]["id"] = f"bt{i:02d}"

    # ---------- 基本自检 ----------
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "id 重复"
    queries = [norm(r["query"]) for r in rows]
    assert len(queries) == len(set(queries)), "query 重复"
    for video, exp in EXPECTED.items():
        got = Counter(r["type"] for r in rows if r["video"] == video)
        assert dict(got) == exp, f"{video} 题型分布不符：{dict(got)} != {exp}"
    # exact 必须是目标页口播的原样子串；paraphrase 不得是口播逐字子串
    for r in rows:
        v = spec["videos"][r["video"]]
        narr = v["slides"][r["target_slide"] - 1]["narration"] if r["target_slide"] else ""
        if r["type"] == "exact":
            assert r["query"] in narr, f"exact 不是口播原句片段：{r['id']} {r['query']}"
            # 唯一性：整个视频里只应出现在目标页
            hits = [i + 1 for i, s in enumerate(v["slides"]) if r["query"] in s["narration"]]
            assert hits == [r["target_slide"]], f"exact 片段跨页出现：{r['id']} -> {hits}"
        if r["type"] == "paraphrase":
            assert r["query"] not in narr, f"paraphrase 与口播逐字相同：{r['id']}"
            for i, s in enumerate(v["slides"]):
                assert r["query"] not in s["narration"], f"paraphrase 是第 {i+1} 页原句：{r['id']}"
    # 仅画面题：关键词不在任何口播里，但在目标页幻灯片里
    for r in rows:
        if r["type"] != "screen":
            continue
        terms = SCREEN_TERMS[r["id"]]
        all_narr = norm("\n".join(s["narration"] for s in spec["videos"][r["video"]]["slides"]))
        target_txt = norm(slide_text(spec["videos"][r["video"]]["slides"][r["target_slide"] - 1]))
        for t in terms:
            assert norm(t) not in all_narr, f"screen 关键词出现在口播：{r['id']} / {t}"
            assert norm(t) in target_txt, f"screen 关键词不在目标页幻灯片：{r['id']} / {t}"
    # mixed：口播锚点在目标页口播，画面锚点在目标页幻灯片
    for r in rows:
        if r["type"] != "mixed":
            continue
        anchors = MIXED_ANCHORS[r["id"]]
        narr = norm(spec["videos"][r["video"]]["slides"][r["target_slide"] - 1]["narration"])
        st = norm(slide_text(spec["videos"][r["video"]]["slides"][r["target_slide"] - 1]))
        assert any(norm(a) in narr for a in anchors["oral"]), f"mixed 口播锚点缺失：{r['id']}"
        assert all(norm(a) in st for a in anchors["screen"]), f"mixed 画面锚点缺失：{r['id']}: {anchors['screen']}"
    # 目标页不重复且是实际页边界
    for r in rows:
        if r["target_slide"]:
            v = manifest["videos"][r["video"]]
            s = v["slides"][r["target_slide"] - 1]
            assert r["intervals_ms"] == [[s["start_ms"], s["end_ms"]]], f"区间与 manifest 不一致：{r['id']}"
    # 题面不含页码/时间提示
    for r in rows:
        assert not re.search(r"第\s*\d+\s*页|\d+\s*(秒|分钟|s\b|ms\b)|时间戳", r["query"]), f"query 含页码/时间提示：{r['id']} {r['query']}"

    OUT_PATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"写入 {OUT_PATH}：{len(rows)} 题")
    for video in ("demo", "lecture_main", "blind_test"):
        sub = [r for r in rows if r["video"] == video]
        c = Counter(r["type"] for r in sub)
        print(f"  {video:13s} {len(sub):2d} 题：{dict(c)}")
    print("  正例题目标页覆盖：", {video: sorted({r['target_slide'] for r in rows if r['video'] == video and r['target_slide']}) for video in ('demo', 'lecture_main', 'blind_test')})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
