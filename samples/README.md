# TimeSeek 自制教学样片（`samples/`）

> **合成声明**：本目录全部视频都是 **自绘 PPT 样式幻灯片 + edge-tts 合成中文讲解**，**不是真实课堂录像**，不含真人录音、真实学生/教师画面或第三方视频素材。仅用于 TimeSeek 课程项目的开发、演示与对照实验。同一句声明也写入 `samples/manifest.json` 的 `notice` 字段。
>
> **版权/用途**：幻灯片文案、版式与讲稿为项目组自制；语音由 edge-tts（Microsoft 在线语音）合成。可随课程作业分发与展示；不得声称为真实课堂录像，不用于商业再分发。若在课程之外复用，请自行确认 edge-tts 语音服务条款，或替换为自录音频后重新合成。
>
> **GitHub 上的样片**：4 段 mp4（约 77MB）不在 Git 历史中，放在 Release [`v1.0-samples`](https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples)；下载后放到 `samples/local/` 同名位置并用 `manifest.json` 里的 SHA-256 校验。课程提交 ZIP 内已包含这 4 段样片。

## 1. 文件一览

| 别名 | 文件 | 主题 | 页数 | 实测时长 | voice（edge-tts） | 大小 | SHA256（前 16 位） |
| --- | --- | --- | ---: | ---: | --- | ---: | --- |
| `demo` | [`local/demo.mp4`](local/demo.mp4) | 模型评估（90 秒固定脚本） | 4 | **90.000 s**（90000 ms） | `zh-CN-XiaoxiaoNeural`（女） | 3,199,790 B（3.05 MiB） | `455fc1f37a52eecd` |
| `lecture_main` | [`local/lecture_main.mp4`](local/lecture_main.mp4) | 模型评估、过拟合与正则化 | 14 | **757.000 s**（12 分 37 秒） | `zh-CN-YunxiNeural`（男） | 44,198,435 B（42.15 MiB） | `72992c3cc0a269b0` |
| `blind_test` | [`local/blind_test.mp4`](local/blind_test.mp4) | 从词袋到 Transformer：文本表示与注意力机制（NLP） | 14 | **536.320 s**（8 分 56.32 秒） | `zh-CN-YunyangNeural`（男） | 31,064,033 B（29.62 MiB） | `6fcd6a54149ae927` |
| `new_demo` | [`local/new_demo.mp4`](local/new_demo.mp4) | 知识蒸馏与模型压缩（上传演示） | 3 | **39.960 s** | `zh-CN-XiaoyiNeural`（女） | 2,368,674 B（2.26 MiB） | `2cced65dc0da9407` |

- 完整 SHA256、每页标题、起止毫秒、讲稿（`narration`）、口播起播点、口播实际时长、停顿都写在 [`manifest.json`](manifest.json) 中；`generated_at = 2026-12-22T23:35:03+08:00`。
- 四段视频均为 **1280×720、25 fps、H.264 (High) / yuv420p + AAC 48 kHz 双声道、faststart**（`moov` 在 `mdat` 之前），PyAV 实测时长与 manifest 完全一致；`demo` 精确为 90.000 s（2250 帧）。
- 所有口播语速均为 edge-tts 默认 `rate=+0%`；每页口播从该页开始后 **300 ms** 起播，`narration_start_ms = start_ms + 300`。

### 页区间速查（左闭右开 `[start_ms, end_ms)`，单位 ms）

- `demo`：`0 / 20000 / 45000 / 65000 / 90000`（严格按设计书 90 秒脚本；页内剩余时间补静音）
- `lecture_main`：`0 / 46600 / 96840 / 144880 / 196160 / 247600 / 290400 / 348800 / 406480 / 462800 / 522600 / 577040 / 636600 / 696600 / 757000`
- `blind_test`：`0 / 31600 / 67400 / 98640 / 139120 / 181200 / 224320 / 264320 / 303960 / 343480 / 376200 / 410800 / 447320 / 489720 / 536320`
- `new_demo`：`0 / 11840 / 26680 / 39960`

## 2. 内容与“仅画面”设计

### `demo`（4 页 / 90 s / Xiaoxiao）
严格采用设计书 90 秒脚本的 4 页与 4 段口播（见 manifest）。第 3 页同时出现 `早停 Early Stopping` 与 `耐心值 5`；该页口播只有“请记下这项方法的英文名和参数。”，**不念** Early Stopping / 耐心值 / 5。其余口播与设计书逐字一致。

### `lecture_main`（14 页 / 12 分 37 秒 / Yunxi）
模型评估专题，每页 3–5 条要点、白底深字、大标题；口播 41.5–59.1 s/页，页尾停顿约 1.0 s，页起止由实际合成音频时长决定。

| 页 | 标题 | 口播时长 | 页长 | 仅画面要点（口播不念） |
| ---: | --- | ---: | ---: | --- |
| 1 | 模型评估：不只看训练误差 | 45.3 s | 46.6 s | — |
| 2 | 训练集、验证集与测试集 | 48.9 s | 50.2 s | — |
| 3 | 欠拟合与过拟合 | 46.7 s | 48.0 s | — |
| 4 | 偏差与方差 | 49.9 s | 51.3 s | — |
| 5 | 学习曲线与训练曲线诊断 | 50.1 s | 51.4 s | — |
| 6 | 早停法：什么时候停下来 | 41.5 s | 42.8 s | `早停 Early Stopping`、`patience = 5`、`耐心值 5`（口播只说“早停/容忍轮数/连续多少轮”，不念数字 5） |
| 7 | L2 正则化：让权重更小 | 57.1 s | 58.4 s | `L2 正则化（权重衰减）`、`λ = 0.01（示例）`（口播说“在损失里加参数平方和”“惩罚项”“λ”，不念 L2/权重衰减/0.01） |
| 8 | L1 正则化与稀疏性 | 56.4 s | 57.7 s | `L1 正则化`、`Σ|w|`、稀疏解 |
| 9 | Dropout：随机失活 | 55.0 s | 56.3 s | `Dropout 丢弃率 p = 0.5`（口播只说“随机失活/关闭一半/关闭比例”，不念 Dropout/丢弃率/p/0.5） |
| 10 | 数据增强：让样本更多样 | 58.5 s | 59.8 s | `数据增强 Data Augmentation` |
| 11 | 批归一化：让每层输入更稳定 | 53.1 s | 54.4 s | `批归一化 Batch Normalization`；放置位置“卷积层/全连接层之后、激活函数之前”（口播不念英文名/中文名，只说“这种归一化层”“让每层输入分布更稳定”） |
| 12 | 学习率调度：预热与余弦退火 | 58.2 s | 59.6 s | `余弦退火 Cosine Annealing`（口播说“先预热再按余弦曲线下降”，不念 Cosine Annealing/余弦退火） |
| 13 | 混淆矩阵与分类指标 | 58.7 s | 60.0 s | `TP / FP / FN / TN`、`F1 = 2PR / (P + R)`（口播只用中文说真正例/假正例/假负例/真负例、精确率、召回率，不念 F1、TP/FP/FN/TN） |
| 14 | 总结：评估流程与易错点 | 59.1 s | 60.4 s | 强调“验证集只用于调参，测试集只能用一次” |

### `blind_test`（14 页 / 8 分 56 秒 / Yunyang）
NLP 专题，与 `lecture_main` 不重复知识点；覆盖分词与词表、词袋、TF-IDF、Word2Vec、RNN/LSTM、Seq2Seq、注意力、Transformer 自注意力、多头注意力、位置编码、残差连接与层归一化、BERT 预训练/微调、总结。

仅画面术语/数字（口播全部避开，见 §4 文本级核对）：
- 第 2 页：`子词切分 BPE（字节对编码）`、`未登录词 OOV`；
- 第 9 页：`缩放点积注意力 Scaled Dot-Product Attention`、`softmax(QK^T / √d_k) V`、`√d_k`；
- 第 10 页：`多头注意力 Multi-Head Attention`、`8 个头，每个头 64 维（d_model = 512）`；
- 第 11 页：`位置编码 Positional Encoding`、`正弦与余弦两个三角函数`、`sin / cos`；
- 第 12 页：`残差连接 Residual Connection`、`层归一化 LayerNorm`、`LayerNorm(x + Sublayer(x))`；
- 第 13 页：`BERT`、`掩码语言模型 Masked LM`、`下一句预测 NSP`；
- 第 14 页总结页还列出 `RNN / LSTM / Seq2Seq / Transformer / BERT` 等（不构成新的仅画面题）。

口播用“把生词拆成更小的片段”“做内积、除以缩放因子、归一化”“并行地做多组注意力、每一组的维度”“位置信息/位置向量/周期函数”“把这个模块的输入直接加到输出上、做归一化”“有一类很有代表性的模型、把词遮住猜回来、判断两句是否前后相连”等表述替代。

### `new_demo`（3 页 / 39.96 s / Xiaoyi）
知识蒸馏与模型压缩：`教师模型 Teacher → 学生模型 Student`、`软标签 Soft Label`、`温度 T = 4`、`模型剪枝 Pruning`、`量化 FP32 → INT8`。用于现场“上传新视频”演示；页长 11.8 / 14.8 / 13.3 s。

## 3. 版式与检索友好性（已按 lead 反馈修订）

- **每页不再有重复页眉/页脚声明**：无顶部 kicker 横幅，无 “TimeSeek / 教学样片 / 合成语音 / 第 n 页” 等固定字样；每页右下角只保留小字页码（`3 / 14`）。
- **合成声明只在第 1 页出现一次**：第 1 页左下角小字 `自制课件 · 合成语音 · 非真实课堂`；第 2 页起没有任何声明文字。
- 目的：避免重复文本占 OCR 近一半、稀释 BGE 语义相似度与 keyword Jaccard，使每页 OCR 文本基本只含本页教学内容（+ 页码；第 1 页 + 声明）。
- 仍为白底深字：标题 60–62 px 粗体、正文 30–39 px、关键术语放在浅蓝高亮框内 42–47 px 粗体；页面 1280×720，16:9；页脚仅页码。
- 内容、页边界、音轨未因版式调整改变（音频缓存复用，未重新 TTS）；`demo` 新哈希见 §1。

## 4. 生成方式与复现

所有写入均在 `TimeSeek/_work/media/**` 与 `TimeSeek/samples/**` 内；未改 `app/`、`web/`、`data/`、`scripts/`、`docs/`。

### 4.1 内容源
[`_work/media/scripts.json`](../_work/media/scripts.json) 是唯一内容源：视频标题、voice、`fixed_durations_ms`（仅 demo）、每页 `title / bullets(kind=key|normal) / narration`、版式参数与声明。改文案后重跑脚本即可。

### 4.2 一键重建命令
```powershell
cd "D:\深度学习实践期末\TimeSeek"
$py = "D:\TimeSeek_venv\Scripts\python.exe"

# 全部重建（有音频缓存时不联网）；输出 4 个 MP4 + manifest
& $py _work/media/build_samples.py

# 只重建某一段（manifest 保留其余视频条目）
& $py _work/media/build_samples.py --only demo
& $py _work/media/build_samples.py --only lecture_main,blind_test,new_demo

# 忽略音频缓存，强制重新调用 edge-tts
& $py _work/media/build_samples.py --only new_demo --force-tts
```
- 依赖：`D:\TimeSeek_venv` 中的 Pillow、edge-tts 7.4.2、PyAV 19.1.0、numpy、imageio-ffmpeg（ffmpeg 9.0.2）。字体 `C:\Windows\Fonts\msyh.ttc / msyhbd.ttc`。
- **音频缓存**：[`_work/media/audio/`](../_work/media/audio/) 下按 `sha1(voice|rate|pitch|volume|text)` 缓存每页 MP3，`cache.json` 记录文本/voice/文件/字节数；同一文案重跑不联网。修改讲稿会生成新缓存文件（旧文件保留）。当前缓存目录含早期迭代稿，属于缓存残留，不影响最终 manifest。
- 流程：`scripts.json` → Pillow 生成 `_work/media/slides/<video>/slide_XX.png` → edge-tts 每页（缓存）→ ffmpeg 解码为 48 kHz 单声道 PCM → 按页拼接（demo 固定页长；其他按实际口播 + 300 ms 起播 + 约 1.0 s 尾静音，并向上取整到 40 ms 帧网格）→ PyAV 逐帧 H.264 编码（1280×720、25 fps、yuv420p、CRF 20、GOP 50）→ ffmpeg 混 AAC 160 k / 48 kHz / 双声道并 `+faststart` → PyAV 回读校验 → 写 `samples/manifest.json`。
- **时长口径**：demo 固定 20000/25000/20000/25000 ms 四页（边界 0/20/45/65/90 s）；其他视频 `页长 = 300 ms + 口播实际采样时长 + 约 1.0 s 尾停顿`，再向上取整到 40 ms；口播在每页 `start_ms+300` 起播；`end_ms` 来自实际 TTS 音频时长，整段 `duration_ms` 为 PyAV 实测 MP4 时长，且等于末页 `end_ms`。构建脚本对 demo 精确 90000、lecture_main ≥600000、blind_test 480000–600000、new_demo 30000–40000 做硬校验并全部通过；lecture_main 每页口播 41.5–59.1 s（40–60 s 内）。
- 版式细节：无顶部文字横幅；顶部仅 8 px 靛蓝色带；每页右下角页码；第 1 页左下角声明。文字框与关键术语框为可读的高对比配色。

### 4.3 题目草稿
```powershell
& $py _work/media/build_questions.py
```
读取 `samples/manifest.json` 的**实际页区间**生成 [`_work/media/question_drafts.jsonl`](../_work/media/question_drafts.jsonl)，并做字段/题型/原句/改述/仅画面词/区间一致性断言。`manifest` 更新后请重跑本命令。

### 4.4 目录结构
```text
TimeSeek/
  samples/
    README.md                 本文件
    manifest.json             4 段视频：时长、大小、SHA256、voice、逐页起止/讲稿
    local/
      demo.mp4  lecture_main.mp4  blind_test.mp4  new_demo.mp4
  _work/media/
    scripts.json              幻灯片文案 + 口播讲稿 + voice + 时间策略（内容源）
    build_samples.py          一键重建（幻灯片/TTS 缓存/音轨/H.264+AAC/manifest）
    build_questions.py        由 manifest 生成题目草稿并自检
    question_drafts.jsonl     54 题草稿（demo 8 + lecture_main 16 + blind_test 30）
    verify_samples.py         技术/抽帧/OCR/题目一致性核对脚本（见 §5 状态）
    asr_check.py              本地 faster-whisper 仅画面词复核脚本（本次未对最终片运行）
    asr_check.md              ASR 复核状态说明（由 lead 用正式索引复核）
    audio/                    每页 TTS 缓存（*.mp3 + cache.json）
    slides/<video>/           每页最终幻灯片 PNG
    build/                    中间音轨 WAV、纯视频 MP4、build.log
    qa/                       contact sheet、部分最终版中点抽帧、核对产物（见 §5）
```

## 5. 质量核对与当前状态（如实记录）

### 5.1 已通过：构建期容器/编码/时长校验（`build_samples.py` 每次构建自动执行）
- 四段视频均由 PyAV 实测：`h264` / `yuv420p` / 1280×720 / 25 fps、`aac` 48 kHz 双声道、`moov` 在 `mdat` 之前（faststart）；帧数 = 时长 × 25（demo 2250 帧、lecture_main 18925 帧、blind_test 13408 帧、new_demo 999 帧）；实测时长 = manifest = 末页 `end_ms`，依次为 **90000 / 757000 / 536320 / 39960 ms**。
- demo 页边界严格 `[0, 20000, 45000, 65000, 90000]`；四段页区间首尾相接、无空洞无重叠；每段 `size_bytes`、`sha256` 已写入 manifest 并与文件核对。
- 音频：每页口播起点 `start_ms+300`；lecture_main 口播 41.5–59.1 s/页；`tail_ms` 见 manifest（约 1.0 s；demo 为固定页长下的剩余静音）。

### 5.2 OCR 抽帧核对（部分完成，完整版交由正式索引）
- 版式修订前曾用 **RapidOCR**（`rapidocr_onnxruntime` 默认模型）对关键页 PNG 做烟测，关键术语均被正确读出，例如：
  - demo 第 3 页：`早停EarlyStopping，耐心值5`、`早停 Early Stopping`、`耐心值5：连续5轮没有改善就停下来`；
  - lecture_main 第 6 页：`早停EarlyStopping`、`patience = 5`、`耐心值5：容忍5轮没有进步`；
  - blind_test 第 9 页：`缩放点积注意力ScaledDot-ProductAttention`、`softmax(QK^T / √d k) V`、`缩放因子√d k：防止点积过大、softmax 饱和`。
- 最终版只删除了页眉页脚/声明（以及把 blind_test 第 11 页一条要点改为“用正弦与余弦两个三角函数生成固定位置向量”），上述关键术语的字号、文案与高亮框未变；删除重复声明后 OCR 文本更干净。
- **完整逐页自动核对 `_work/media/verify_samples.py`**（PyAV 容器校验 + 每页中点/页首尾/边界前后抽帧 + RapidOCR 全页 + 题目一致性）已写好，但收尾时正式索引正在占用 CPU，**为不与 lead 的索引抢 CPU，未跑完即停止**（lead 已强制结束该进程）。`qa/frames/` 保留了当时从**最终版 MP4** 解出的 demo 全部 4 页中点帧与 lecture_main 前 5 页中点帧；`qa/*_contact.png` 为最终版全部幻灯片的缩略拼图。
- **完整 OCR 与“仅画面术语”命中情况请以 lead 正式索引的 OCR 结果为准**（正式索引抽帧范围与参数才是一致口径）。预计无问题：关键术语均为高对比大字号，且在早前烟测中已识别。

### 5.3 ASR 仅画面词复核（由 lead 用正式索引复核）
- 本次**未对最终视频运行 faster-whisper 复核**（收尾阶段让出 CPU；详见 [`_work/media/asr_check.md`](../_work/media/asr_check.md)）。`asr_check.py` 已写好：本地 `models/faster-whisper-small`、CPU int8、ffmpeg 解码最终 MP4 为 16 kHz，按 segment 中点归页，以归一化子串检查仅画面词/答案数字是否出现在 ASR 中。
- 已完成的**文本级**核对（`build_questions.py` 自动断言，全部通过）：
  - 11 道 screen 题的仅画面关键词/答案数字均 **不出现在对应视频任何一页口播稿**，且 **出现在目标页幻灯片文本**；
  - 9 道 mixed 题的口播锚点出现在目标页口播、画面锚点只出现在目标页幻灯片；
  - exact 题为口播原样子串且全片仅出现在目标页；paraphrase 题不与任何一页口播逐字相同。
- 早期只拿 2 条非最终试音（11.47 s、27.22 s）做模型可用性烟测：local 模型加载 1.4 s、转写约 2.6 s / 4.7 s，能正确输出简体中文与英文术语（如把 `λ` 读作 `Lambda`），证明模型/解码路径可用；**不构成最终视频的 ASR 复核**。正式复核由 lead 用与入库同一遍的 ASR 结果完成。

### 5.4 题目草稿自检（已通过）
- [`question_drafts.jsonl`](../_work/media/question_drafts.jsonl)：54 行、UTF-8、每行 1 个 JSON；字段严格为 `id, video, split, type, query, intervals_ms, target_slide, rationale`。
- 数量/题型：demo 8 = exact 1 / paraphrase 2 / screen 2 / mixed 1 / absent 2（`split=dev`）；lecture_main 16 = exact 3 / paraphrase 3 / screen 3 / mixed 3 / absent 4（`split=dev`）；blind_test 30 = exact 6 / paraphrase 6 / screen 6 / mixed 6 / absent 6（`split=test`）。
- 全部正例 `intervals_ms` 与 manifest 实际页区间一致（左闭右开）；absent 为 `[]` 且 `target_slide=null`；无重复 id / query；正例题面不含页码或时间提示。
- demo 的 q01–q08 沿用交接包 `questions.example.jsonl` 的 query 与区间（只补 `target_slide` 与 `rationale`；q04 原文“哪一页显示耐心值 5”保留，如需彻底避免“页”字可改为“课件上耐心值 5 对应哪项设置？”）。
- 生成结果已供 lead 复核并复制为 `data/questions.jsonl`（该文件不在本次写入范围；本目录不修改 `data/`）。

## 6. 已知事项 / 遗留
1. **完整 OCR 逐页报告**：因收尾 CPU 让位未跑完 `verify_samples.py`；由 lead 正式索引的 OCR 结果复核。`verify_samples.py` 可直接在 CPU 空闲时重跑（约需数分钟，RapidOCR 逐页 + 全帧解码）。
2. **ASR 仅画面词复核**：由 lead 用正式索引 ASR 结果复核；`asr_check.md` 已注明状态与文本级预检结果。
3. `samples/manifest.json` 的 `generated_at` 为 2026-12-22T23:35:03+08:00（blind_test 最后一次重渲染后）；请以该文件为准。`sha256` 列于 manifest，`demo` 最终哈希 `455FC1F37A52EECD8E380D961AC9FF29E0590845ABB57E4E9FC28B1E0C780DB5`。
4. 音频缓存含早期迭代稿（修改讲稿前的旧 MP3），仅占空间，不影响构建结果；如需精简可只保留 `cache.json` 中当前引用的文件。
5. 若后续发现某项仅画面词被正式 ASR 误读出：回到 `scripts.json` 改写对应页 `narration`（避开该词/数字），重跑 `build_samples.py --only <video>`（TTS 会为新讲稿生成新缓存，旧缓存可复用），再跑 `build_questions.py` 更新区间与 `asr_check` 复核。
