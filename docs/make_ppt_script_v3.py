# -*- coding: utf-8 -*-
"""Generate the 19-page speaker script from the final deck's notes.

Run:  python docs/make_ppt_script_v3.py
Out:  docs/PPT_逐页讲稿_19页.md
"""
from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "交付材料" / "07组_TimeSeek知识时光机_项目展示.pptx"
OUT = ROOT / "docs" / "PPT_逐页讲稿_19页.md"

TITLES = [
    "封面",
    "复习的断点",
    "学习流程",
    "系统结构",
    "双路证据",
    "四模式检索",
    "证据卡",
    "配套讲义",
    "知识点闯关",
    "学习计划",
    "学习功能验证",
    "评测协议",
    "检索结果",
    "主要创新",
    "边界与下一步",
    "现场演示",
    "团队",
    "技术实现（备查）",
    "失败样例（备查）",
]
SECONDS = [15, 40, 30, 35, 35, 30, 35, 35, 35, 35, 25, 30, 35, 35, 20, 25, 15]
DEMO = 180

CJK = r"\u3400-\u9fff"
ALNUM = r"A-Za-z0-9%"


def tight(s: str) -> str:
    s = str(s)
    s = re.sub(r"[ \t\u3000]*\*\*[ \t\u3000]*", "**", s)
    s = re.sub(rf"(?<=[{CJK}])[ \t\u3000]+(?=[{ALNUM}])", "", s)
    s = re.sub(rf"(?<=[{ALNUM}])[ \t\u3000]+(?=[{CJK}])", "", s)
    return s


def mmss(sec: int) -> str:
    return f"{sec // 60}:{sec % 60:02d}"


prs = Presentation(str(DECK))
assert len(prs.slides) == 19
notes = [s.notes_slide.notes_text_frame.text.strip() for s in prs.slides]

# page windows for pages 1-16; the 3-minute live demo follows page 16; page 17 closes.
starts = []
t = 0
for sec in SECONDS[:16]:
    starts.append(t)
    t += sec
page17_start = t + DEMO

lines = []
lines.append("# TimeSeek知识时光机｜19页逐页讲稿")
lines.append("")
lines.append("> 对应 `交付材料/07组_TimeSeek知识时光机_项目展示.pptx`：**19页=17页主讲+2页备查**。每页备注与本稿同步。")
lines.append("> 现场安排：页1–16约8分15秒；随后现场演示3分钟；演示结束后翻到页17收束约15秒；合计约11分30秒，留30秒缓冲。")
lines.append("> 页18–19为备查，不计时。现场由侯烁主讲并演示，其他成员协助。")
lines.append("")
lines.append("## 一、12分钟时间轴")
lines.append("")
lines.append("| 时间窗 | 页码 | 内容 | 建议用时 | 讲者 |")
lines.append("|---|---|---|---|---|")
for i in range(16):
    lines.append(f"| {mmss(starts[i])}–{mmss(starts[i] + SECONDS[i])} | 第{i + 1}页 | {TITLES[i]} | {mmss(SECONDS[i])} | 侯烁 |")
lines.append(f"| {mmss(page17_start - DEMO)}–{mmss(page17_start)} | 现场演示 | 视频库→工作台→讲义→闯关→计划/报告 | 3:00 | 侯烁 |")
lines.append(f"| {mmss(page17_start)}–{mmss(page17_start + SECONDS[16])} | 第17页 | 团队与收束 | {mmss(SECONDS[16])} | 侯烁 |")
lines.append("| 11:30–12:00 | — | 转场与缓冲 | 0:30 | — |")
lines.append("| 提问时 | 第18–19页 | 技术实现、失败样例 | 备查 | 侯烁 |")
lines.append("")
lines.append("**关键计时点**：`0:55`讲完问题；`2:00`讲完系统结构；`5:25`讲完学习计划；`7:50`进入演示页；`11:15`演示结束、回到第17页收束。")
lines.append("")
lines.append("## 二、主讲逐页讲稿")
lines.append("")
for i in range(17):
    if i == 15:
        lines.append("### 第16页｜现场演示｜7:50–8:15")
    elif i == 16:
        lines.append("### 第17页｜团队｜11:15–11:30（演示结束后）")
    else:
        lines.append(f"### 第{i + 1}页｜{TITLES[i]}｜{mmss(starts[i])}–{mmss(starts[i] + SECONDS[i])}")
    lines.append("")
    for para in notes[i].splitlines():
        if para.strip():
            lines.append(tight(para.strip()))
            lines.append("")
lines.append("## 三、现场演示脚本（第16页后，3:00）")
lines.append("")
lines.append("- **0:00–0:25　视频库与工作台**：打开`#/`，指出5条就绪视频与首帧封面；打开demo《模型评估与早停》证据工作台。")
lines.append("- **0:25–1:05　检索、证据卡与回看**：以融合模式搜索`Early Stopping`；首条为课件证据，锚点00:48；点“回到原片”，视频从00:47播放，定位条显示误差0毫秒。")
lines.append("- **1:05–1:35　对照两路证据（可选）**：切“仅画面”搜索，首条为46.0秒课件证据；切“仅语音”搜索，展示口播弱证据。时间不足时跳过本步，直接进入讲义。")
lines.append("- **1:35–2:05　配套讲义**：打开“配套讲义”，指出目录、4章、关键帧、课件原文与老师原话；展开书末自测，点“保存HTML”。")
lines.append("- **2:05–2:35　知识点闯关**：进入AI助教，故意答错1道基础题，展示原文依据；再练一轮并一次全对过关。进阶题视现场网络展示，不把外接API作为必经环节。")
lines.append("- **2:35–3:00　学习计划与实验报告**：查看7天、每天30分钟计划；最后切到实验报告，指出主表、分题型与失败行。")
lines.append("")
lines.append("**演示保底**：①现场网络或外接API异常时，跳过进阶题，基础闯关与其余本地功能不受影响；②页面或服务异常时，直接播放`docs/演示备用_截图回放.mp4`（约49秒）；③若检索变慢，先展示已预热的demo，再讲证据卡。")
lines.append("")
lines.append("## 四、备查页")
lines.append("")
for i in range(17, 19):
    lines.append(f"### 第{i + 1}页｜{TITLES[i]}｜备查")
    lines.append("")
    for para in notes[i].splitlines():
        if para.strip():
            lines.append(tight(para.strip()))
            lines.append("")
lines.append("## 五、排练提示")
lines.append("")
lines.append("- 数据只用确定值：冻结测试融合Hit@1为83.3%、Hit@3为100%、无答案误报0/6、正例拒答4.2%、延迟中位37毫秒；真实公开课外测融合Hit@1为83.3%、Hit@3为94.4%、无答案误报0/6。")
lines.append("- “证据充分”不等于“首条正确”：冻结测试有3道证据充分但首条错、1道弱证据正例，均保留；oracle上界仅作诊断，不作为成绩。")
lines.append("- 学习功能验证是规则与可用性验证，不是学习成绩实验；被问到时如实说明未做学习者对照实验。")
lines.append("- 页面或服务异常时，仍可用截图回放完成演示；不把外接API或网络作为必须条件。")

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written", OUT, "chars", len("\n".join(lines)))
