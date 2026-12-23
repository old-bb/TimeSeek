# ASR 复核状态：由 lead 用正式索引结果复核

- 生成时间：2026-12-22（收尾阶段）
- 结论：**本次样片制作阶段未对最终 4 段视频运行 faster-whisper ASR 复核**；按 lead 安排，ASR 复核改由 lead 用与入库同一遍的**正式索引 ASR 结果**完成（更准、同口径）。
- 原因：收尾时 lead 的 `lecture_main` / `blind_test` 正式索引正在占用 CPU，为避免抢 CPU、拖慢索引，未对最终视频跑 ASR；`verify_samples.py` 的完整逐页 OCR/抽帧核对也同步停止（见 `samples/README.md` §5）。
- 本文件记录：① 已完成的**文本级**仅画面词预检结果；② 建议 lead 在正式 ASR 结果上复核的关键词清单；③ 本地 ASR 复核脚本 `asr_check.py` 的可用状态与烟测记录。

## 一、已完成的文本级预检（全部通过，`build_questions.py` 自动断言）

对 4 个视频的 **TTS 讲稿文本** 与 **幻灯片文本** 做归一化（去空格、转小写、去下划线）子串核对：

- 11 道 screen 题的仅画面关键词/答案数字：**全部不在对应视频任何一页的口播稿中**，并且**全部出现在目标页幻灯片文本中**；
- 9 道 mixed 题：口播锚点在目标页口播中出现，画面锚点只在目标页幻灯片中出现；
- 6+6+3 道 exact 题：是目标页口播原样子串，且全片仅出现于目标页；paraphrase 题不与任何一页口播逐字相同。

| 题号 | 视频 | 目标页 | 仅画面关键词 / 答案数字（口播稿命中 = 0） |
| --- | --- | ---: | --- |
| q01 | demo | 3 | `Early Stopping`（英文名只在幻灯片；口播仅“这项方法的英文名”） |
| q04 | demo | 3 | `耐心值`、`5`（口播无“耐心值”，也未念 5） |
| lm07 | lecture_main | 6 | `Early Stopping`、`patience`、`耐心值`、`5`（口播只说“早停/容忍轮数/连续多少轮”） |
| lm08 | lecture_main | 9 | `Dropout`、`丢弃率`、`p`、`0.5`（口播只说“随机失活/关闭一半/关闭比例”） |
| lm09 | lecture_main | 11 | `Batch Normalization`、`批归一化`（口播只说“这种归一化层/让每层输入分布更稳定”；“归一化”单独出现，不含“批归一化”） |
| bt13 | blind_test | 2 | `BPE`、`字节对编码`、`未登录词`、`OOV`（口播只说“把不常见的词拆成更小的片段/没见过的词/未知符号”） |
| bt14 | blind_test | 9 | `缩放点积注意力`、`softmax`、`√d_k`（口播只说“自注意力/做内积/缩放因子/归一化”） |
| bt15 | blind_test | 10 | `多头注意力`、`8 个头`、`64 维`、`Multi-Head`、`8`、`64`（口播只说“并行地做多组注意力/每一组的维度相应变小”） |
| bt16 | blind_test | 12 | `残差连接`、`层归一化`、`LayerNorm`、`Residual`、`子层`（口播只说“把这个模块的输入直接加到它的输出上/做归一化”；“归一化”单独出现，不含“层归一化”） |
| bt17 | blind_test | 11 | `位置编码`、`Positional Encoding`、`正弦`、`余弦`、`三角函数`、`sin`、`cos`（口播只说“位置信息/位置向量/周期函数”） |
| bt18 | blind_test | 13 | `BERT`、`Masked LM`、`NSP`、`掩码语言模型`、`下一句预测`（口播只说“有一类很有代表性的模型/把一些词遮住猜回来/判断两句话是否前后相连”） |

> 说明：上表是**对 TTS 输入文本**的核对结果，不是对 ASR 转写的核对；ASR 可能因同音字出现个别错字，但英文术语与答案数字在口播稿中确实没有读出。正式 ASR 复核只需确认这些词在 ASR 全片转写中同样不出现（尤其是 `5`、`0.5`、`8`、`64`、`softmax`、`BPE`、`BERT` 等）。

## 二、建议 lead 在正式索引 ASR 结果上复核的口径

1. 对每道 screen 题，取对应视频的**全量 ASR 转写**（文本归一化：转小写、去空格/下划线、统一连字符），搜索上表“仅画面关键词 / 答案数字”；
2. 期望结果：全部 0 命中。可重点看目标页对应时间段的 ASR 文本，例如：
   - demo 第 3 页（45000–65000 ms）应只有“请记下这项方法的英文名和参数”相关转写，不应出现 Early Stopping / 早停英文 / 耐心值 / 5；
   - lecture_main 第 6 页（247600–290400 ms）应只有“早停/容忍轮数/连续多少轮”，不应出现 Early Stopping / patience / 耐心值 / 5；
   - lecture_main 第 9 页（406480–462800 ms）不应出现 Dropout / 丢弃率 / p / 0.5；
   - lecture_main 第 11 页（522600–577040 ms）不应出现 Batch Normalization / 批归一化；
   - blind_test 第 2 页（31600–67400 ms）不应出现 BPE / 子词 / 未登录词 / OOV；
   - blind_test 第 9 页（303960–343480 ms）不应出现 缩放点积注意力 / softmax / √d_k；
   - blind_test 第 10 页（343480–376200 ms）不应出现 多头注意力 / 8 个头 / 64 维；
   - blind_test 第 11 页（376200–410800 ms）不应出现 位置编码 / Positional Encoding / 正弦 / 余弦 / 三角函数 / sin / cos；
   - blind_test 第 12 页（410800–447320 ms）不应出现 残差连接 / 层归一化 / LayerNorm / Residual / 子层；
   - blind_test 第 13 页（447320–489720 ms）不应出现 BERT / Masked LM / NSP / 掩码语言模型 / 下一句预测；
3. 若正式 ASR 出现某个词：优先确认是否为同音误识别（例如把“容忍轮数”听成“耐心值”之类的低概率事件），若是真实读出，则回到 `_work/media/scripts.json` 改写该页 `narration`，重跑 `build_samples.py --only <video>` 与 `build_questions.py`。
4. 可顺带复核 exact 题：口播原句片段应能在 ASR 中近似找到（ASR 的同音错字不要求逐字一致）；paraphrase 题不应与口播逐字相同（文本级已核对）。

## 三、`asr_check.py`（已写好，本次未对最终视频运行）

- 路径：`_work/media/asr_check.py`；输出：`_work/media/asr_check.md`（本文件由脚本运行时覆盖）、`_work/media/qa/asr_<video>.json`、`_work/media/qa/asr_check.json`。
- 做法：本地 `models/faster-whisper-small`（不联网）、CPU int8、`language=zh`、`beam_size=5`、`vad_filter=False`、`initial_prompt="以下是普通话的句子，请用简体中文转写。"`（仅用于让 Whisper 输出简体中文，不提示任何关键词）；ffmpeg 从最终 MP4 解码 16 kHz 单声道 float32；按 segment 中点落入 manifest 页区间归页；对全片与目标页转写做归一化子串检查。
- **兼容性修复记录**：faster-whisper 自带的 `decode_audio` 调用 `av.open(..., metadata_errors="ignore")` 与本机 PyAV 19.1.0 不兼容（`TypeError: open() got an unexpected keyword argument 'metadata_errors'`）。已改为用 ffmpeg 解码为 numpy float32 后直接传入 `model.transcribe(audio, ...)`，绕开该问题；这是环境兼容问题，不是模型或网络问题。
- **烟测记录（仅 2 条非最终试音，不构成最终复核）**：2026-12-22 23:13 左右，本地模型加载 1.4 s；11.47 s 试音转写 2.6 s，27.22 s 试音转写 4.7 s；使用简体提示后中文输出为简体；英文/希腊符号处理正常（口播里的 `λ` 被识别为 `Lambda`，与 `lm10` 口播“λ”读法一致）。当时试音文本为模型能力测试，不含最终视频内容。
- 若 CPU 空闲、lead 想自行运行：`& "D:\TimeSeek_venv\Scripts\python.exe" _work/media/asr_check.py`（四段合计约 23.7 分钟音频；按本机 CPU 估算约 4–6 分钟；会覆盖本文件，请按需备份）。按 lead 指示，本次收尾**不运行**。

## 四、结论

- 仅画面题在**口播稿文本**层面已确认成立（0 命中）；
- **ASR 层面复核由 lead 用正式索引结果完成**，关键词清单见上表；
- 其余核对（容器/编码/时长/faststart、页边界、题目草稿一致性）已在 `samples/README.md` §5 记录；完整逐页 OCR 与 ASR 均以 lead 正式索引结果为准。
