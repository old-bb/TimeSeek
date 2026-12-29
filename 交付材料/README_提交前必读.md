# 提交前必读（TimeSeek 知识时光机 · 深度学习实践期末）

> 生成时间：2026-12-23；2026-12-29 深夜同步外接 API 改动，合入 Kcc44 的 PR #1（补充统计区间边界）与 PR #2（学习计划自测归属/每日预算/复盘时长），并把新功能补入项目文档 3.5 节与 PPT 第 19 页备查。**本目录已包含除“组号/姓名/真实分工”外的全部材料初稿**；下面这些空必须由你本人补，不能编。
> 依据原件：`..\期末考核说明.pdf`（3 页）。请以学校/老师最新通知为准。

---

## 1. 这个目录里现在有什么

| 文件 | 内容 | 状态 |
| --- | --- | --- |
| `XX组_TimeSeek知识时光机_项目文档.docx` | **37 页（2026-12-29 增补版）**：产品速览、需求分析、方案设计、功能说明（新增 **3.5 节**“配套讲义与 AI 助教”）、结果验证（真实外测与补充统计）、创新点、平台与来源登记、参考文献、附录 A–F；**44 表 12 图**；3.5 节与**附录 F** 说明配套讲义与 AI 助教（知识点闯关 / 可选外接 DeepSeek API 拓展 / 学习计划改进 / 五角色评议）；黑白学术报告版式 | 已完成，**组号、成员姓名/学号待填** |
| `XX组_TimeSeek知识时光机_项目展示.pptx` | **19 页（18 页主讲 + 1 页备查），16:9，暖纸/墨色/朱砂编辑式新版**；设计背景、设计思路、产品功能、创新点扩写；**第 11 页为新增“配套讲义 + AI 助教·知识点闯关”总览，第 19 页为备查详解**（知识点闯关 / 外接 API / 学习计划）；含每页**讲稿备注**与逐页时间；**PPT 主讲 8 分 30 秒 + 现场演示 3 分钟 = 12 分钟** | 已完成，**组号、成员姓名待填** |
| `XX组_TimeSeek知识时光机_系统运行说明.docx` | 环境、依赖安装、模型准备、配置、启动、核心功能使用、离线演示、故障恢复、数据/文件 | 已完成 |
| `XX组_TimeSeek知识时光机_小组任务分工表.docx` | **四名成员（成员A 组长/项目负责人、成员B 管线、成员C 前端、成员D 测试运行）已写好**：具体任务、预期交付物、难度建议、工作量说明、实际完成情况；横幅 2 页 | 已完成分工稿，**姓名/学号待填、请本人确认** |
| `XX组_TimeSeek知识时光机_个人贡献说明_成员A.docx` 等 4 份 | **四份已写好的个人贡献说明**（A 为组长/项目负责人；B/C/D 分工见文档）：负责工作、完成内容、成果文件与截图、测试记录、问题与解决、不足；**已嵌入真实成果截图**（A：2 张；B/C/D：各 1 张；A 3 页、B/C/D 3 页）；已写入新增配套讲义/AI 助教工作 | **核对本人实际参与、补姓名学号并手写签名；可按本人更直接的操作截图替换/追加** |
| `XX组_TimeSeek知识时光机_完整源代码.zip` | 源码、测试、样片、题集、报告、文档源（含 v2 文档脚本与 figures_v2）、构建脚本、`.env.example`（不含 `.env`；约 87.5MB / 226 个文件；见 §5） | 见 §5 |

配套（不必放进提交总目录，用于答辩/备份）：
- `../docs/答辩提纲与演示脚本.md`：新版 19 页（18 主讲 + 1 备查）逐页要点、两人 12 分钟分配（PPT 8.5 min + 演示 3 min）、29 条高频追问答案。
- `../docs/PPT_逐页讲稿_19页.md`：19 页完整讲稿（18 页主讲 + 第 19 页备查）、每页用时与排练提示。
- `../docs/演示操作卡.md`：预置演示链接、3 分钟演示步骤、预期锚点与失败回退。
- `../docs/演示备用_截图回放.mp4`：约 49 秒的截图+字幕备用回放（无声，现场不可实时演示时使用）。
- `启动演示.bat`（项目根目录）/ `scripts/start_demo.ps1`：自检模型 → 起后端 → 健康检查 → 开浏览器。
- `../docs/设计评审与选题评估.md`：最早对 GPT 方案/选题的评审结论（过程资料）。
- `../docs/明日待办与当前状态.md`：暂停点交接（过程资料）。
- `../web/screenshots/real-*.png`：真实后端截图（视频库、工作台、实验页）。
- `../reports/`：原始实验结果与 e2e 证据（可复算）。
- `../PROGRESS.md`：真实开发记录（含失败与修复）。

---

## 2. 必须由你补的信息（全文搜索 `待填` / `XX组`）

请把以下位置全部换成真实信息；**不要保留 `XX`、`【待填】`**：

1. **组号**（两位数字，如 `01组`）：出现在所有文件名与文档封面/页眉。考核说明示例为 `01组_智能知识问答系统_项目文档.docx`（`01组` 与题目之间用下划线，**“组”前无空格**；以考核说明原文为准）。
2. **项目题目**：本材料统一用 `TimeSeek知识时光机`（正式全称《基于多模态语义融合的长视频知识定位与智能追溯系统》写在封面/摘要）。建议总目录与文件名统一用 `组号_TimeSeek知识时光机`；若老师要求用全称，则全部文件同步替换，别只改一部分。
3. **成员姓名、学号、组内角色**：项目文档封面“组号 / 小组成员”、分工表“成员 A–D 姓名”、个人贡献说明“姓名/学号/组号/角色”、PPT 封面、系统运行说明封面。
4. **真实分工与个人贡献**：
   - 核对 `小组任务分工表.docx`：可合并/拆分角色、可改人数；把“实际完成情况”“难度建议/工作量”写成真实情况。
   - 每人一份 `个人贡献说明`：已按成员A–D 写成四份（`个人贡献说明_成员A…D.docx`），请每人核对本人实际参与、补姓名学号、补充自己的截图并手写签名；不要保留与事实不符的内容。
   - **若实际只有你一人完成**：如实写一人；不要把 AI/协作者的工作包装成其他组员做的。本项目开发过程是“用户授权、AI 编程助手主要实现 + 两个协作 agent（样片、前端）+ 主 agent 集成与实验”；请按你对项目的实际投入、理解与答辩表现如实填写。
5. **可选**：课程名称/班级/指导教师/日期（封面目前为“深度学习实践”“2026 年 12 月 22 日”）。
6. 提交前在 Word 里刷新目录/页码（若有），并**通读一遍**：确认没有残留“待填/XX组/占位”等字样。

> 快速定位占位符（PowerShell，Word 先另存为纯文本或直接搜索）：
> `Select-String -Path '交付材料\*.md','README.md','PROGRESS.md' -Pattern '待填|XX组'`
> docx/pptx 需在 Office/WPS 里搜索“待填”“XX组”“【待填】”。

---

## 3. 考核说明要求的 6 类材料与命名（以原件为准）

考核说明要求一个总文件夹（`组号_项目题目`），内含 6 类材料：

| # | 材料 | 形式 | 命名建议 | 本目录对应 |
| --- | --- | --- | --- | --- |
| 1 | 项目文档 | **纸质 + 电子** | `01组_TimeSeek知识时光机_项目文档.docx` | `项目文档.docx`（改名前缀） |
| 2 | 项目展示 PPT | 电子 | `01组_TimeSeek知识时光机_项目展示.pptx` | `项目展示.pptx` |
| 3 | 完整源代码 | 电子 ZIP | `01组_TimeSeek知识时光机_完整源代码.zip` | `完整源代码.zip` |
| 4 | 系统运行说明 | 电子 | `01组_TimeSeek知识时光机_系统运行说明.docx` | `系统运行说明.docx` |
| 5 | 小组任务分工表 | **纸质** | 文件名自定（建议 `01组_TimeSeek知识时光机_小组任务分工表.docx` 打印） | `小组任务分工表.docx` |
| 6 | 个人贡献说明 | **纸质**（每人一份） | 建议 `01组_TimeSeek知识时光机_个人贡献说明_姓名.docx` 打印 | `个人贡献说明_成员A–D.docx`（改名前缀、补姓名，逐份打印签名） |

**建议最终提交文件夹结构（示例，组号 `01`、题目 `TimeSeek知识时光机`）：**

```text
01组_TimeSeek知识时光机/
  01组_TimeSeek知识时光机_项目文档.docx
  01组_TimeSeek知识时光机_项目展示.pptx
  01组_TimeSeek知识时光机_完整源代码.zip
  01组_TimeSeek知识时光机_系统运行说明.docx
  01组_TimeSeek知识时光机_小组任务分工表.docx          ← 打印用
  01组_TimeSeek知识时光机_个人贡献说明_成员A.docx       ← 每人一份，补姓名后打印签字
  01组_TimeSeek知识时光机_个人贡献说明_成员B.docx
  01组_TimeSeek知识时光机_个人贡献说明_成员C.docx
  01组_TimeSeek知识时光机_个人贡献说明_成员D.docx
```

**时间与提交方式（考核说明原文）：**
- **纸质材料**：1 月 4 日现场提交 —— 项目文档 + 小组任务分工表 + 每位成员的个人贡献说明（组长收齐）。
- **电子材料**：1 月 4 日晚 12 点前发送至 **`nenggongzhiren@163.com`**；把整个 `组号_项目题目` 文件夹打包发送；纸质与电子内容保持一致。
- **现场 PRE**：每组 12 分钟，派两名成员：一名项目介绍与技术汇报，一名系统演示；其余成员等待提问。分工表/个人贡献必须真实可核验。

---

## 4. 提交前逐项检查（建议打印出来打勾）

- [ ] 所有文件名与文档封面的组号、题目、成员已改为真实值；全文无 `待填` / `XX` 占位。
- [ ] 分工表 4 个角色按实际人数与分工改好；“实际完成情况”不是照抄预期。
- [ ] 每位成员已核对 `个人贡献说明_成员A–D.docx` 中自己的部分、补姓名学号、手写签名；内容与本人实际参与一致；**确认每份里的成果截图（A 2 张、B/C/D 各 1 张）能打开、与本人成果对应**，如不直接可换成自己的操作截图。
- [ ] 项目文档、PPT、系统运行说明里的数字与 `reports/test_frozen_v1/` 一致：**fusion Hit@1 83.3%、Hit@3 100%、无答案误报 0/6、正例拒答 4.2%、延迟中位 37ms**；别改这些数字，除非重新跑实验。
- [ ] 已明确写出“样片为自制课件 + 合成语音，非真实课堂”“仅画面题 6 题、样本量小、未独立盲标”等局限（文档/PPT/答辩都要主动说）。
- [ ] 文档中图表显示正常（新版项目文档 **37 页、44 表、12 图**；附录 D–F 约在第 30–37 页；Word 分页会随字体略变；PDF 预览见 `_analysis/report_v2_preview.pdf`。PPT **19 页（18 页主讲 + 1 页备查）**在 PowerPoint/WPS 打开检查，备注里是讲稿；主讲约 8.5 分钟 + 演示 3 分钟；第 11 页为新增功能总览，第 19 页为备查详解；备用回放见 `docs/演示备用_截图回放.mp4`）。
- [ ] 系统运行说明中的启动命令在本机再验证一次（见 §6）；演示前试放视频/检索/跳转。
- [ ] PPT 中 `web/screenshots/real-*.png` 截图是最新真实后端（2026-12-27 新版 UI；含 ok/weak 状态与 `test_frozen_v1` 实验页）。
- [ ] 补充数字与报告一致：oracle 24/24 vs fusion 20/24、MRR@3 0.910、真实外测 fusion 83.3%/94.4%、ASR hotwords 不采用（详见项目文档 §4.3、§4.7、§4.8、附录 D）。
- [ ] 电子文件夹里包含全部 6 类材料；纸质材料与电子版一致。
- [ ] 发送前核对收件邮箱、附件大小；若邮件超限，见 §5 的拆分/网盘方案（但文件名与清单保持一致，并在邮件正文说明）。
- [ ] 打印：项目文档 + 分工表 + 个人贡献说明（其余材料以电子版为主，按老师要求打印）。

---

## 5. 完整源代码 ZIP 说明

`XX组_TimeSeek知识时光机_完整源代码.zip` 已打好在同目录（约 87.5 MB，主要是 4 段样片 77 MB；mp4 不可再压缩；含教程 PDF 与验证记录）。

**包含**：`app/`、`scripts/`、`tests/`、`web/`（源码 + 构建产物 `dist` + 真实截图 + README）、`docs/`（评审/设计书/交接参考/图表/构建脚本/答辩脚本）、`samples/local/*.mp4` + `samples/manifest.json` + `samples/README.md`、`data/questions.jsonl` + `data/videos.json`、`reports/`（校准、逐题预测、e2e、审计、pytest/doctor/ranking 输出、new_features 记录）、`_work/media/` 的生成脚本/讲稿/题目草稿、`models/models.json`、`README.md`、`PROGRESS.md`、`requirements*.txt`、`config.json`、`.env.example`、`pytest.ini`。

**不包含（需要按 README 重建）**：
- Python 虚拟环境 `D:\TimeSeek_venv`、`web/node_modules`（`requirements.txt` + `package-lock.json` 可恢复）；
- 模型权重 `models/faster-whisper-small`、`models/bge-small-zh-v1.5`（约 580MB；按 `models/models.json` 的仓库+修订号运行 `python -m scripts.prepare_models --root models --endpoint https://hf-mirror.com` 重建；无网络时请拷贝已下好的 models 目录）；
- 运行索引 `data/videos/`、`data/timeseek.db`、日志（解压后按 README §5 运行 `scripts/index_video` 三次或直接上传样片即可重建；报告/题集/样片都在包内）；
- 音频缓存/幻灯片 PNG 等 `_work/media/{audio,slides,qa,frames,build}`（`build_samples.py` + `scripts.json` 可重建）；
- **`.env` 与外接 API Key**：`.env` 被 `.gitignore` 忽略，构建脚本不收录。要演示「拓展题」，在项目根目录把 `.env.example` 复制为 `.env` 并填自己的 `TIMESEEK_LLM_API_KEY`（默认 DeepSeek）；不配也能完成基础闯关、讲义、问答与计划。**不要把 Key 放入提交 ZIP、仓库或文档。**

**解压后最短复现路径**（详见 `README.md`）：
```powershell
# 1) 建环境（纯英文路径）并安装 requirements.txt（见 README §2）
# 2) 下载模型（首次联网）：python -m scripts.prepare_models --root models --endpoint https://hf-mirror.com
python -m scripts.doctor --offline
python -m scripts.index_video --file samples/local/demo.mp4 --alias demo
python -m scripts.index_video --file samples/local/lecture_main.mp4 --alias lecture_main
python -m scripts.index_video --file samples/local/blind_test.mp4 --alias blind_test
python -m scripts.evaluate --split dev --calibrate
python -m scripts.evaluate --split test --frozen --run-id test_frozen_v1
python -m pytest -q
# 可选：启用 AI 助教「拓展题」——Copy-Item .env.example .env，填 TIMESEEK_LLM_API_KEY 后重启后端
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000    # 打开 http://127.0.0.1:8000/
```
> 注：全新重建的索引 `rev` 与 `config_hash` 会与本机一致（模型修订号、参数相同），但 `video_id` 会不同；`data/videos.json` 由 `index_video` 重写即可。本包内 `data/videos.json` 指向本机 `video_id`（仅本机 DB 有效），解压后需重新 `index_video` 或直接上传样片。
> 若只想先看结果：`reports/` 中有全部原始明细；`samples/local/demo.mp4` 等可直接上传网页。

**邮件附件超限的备选**：① 把 4 段样片单独放到网盘/课程平台，源码 ZIP 保留其余内容，邮件正文写清样片获取方式与 SHA-256（见 `samples/manifest.json`）；② 拆成 `..._完整源代码_源码.zip`（不含样片，约 3–5MB）与 `..._完整源代码_样片.zip` 两个附件，并说明两份合起来才是完整包。无论哪种，都要保留 `组号_项目题目_完整源代码` 的命名前缀并在邮件里说明。

---

## 6. 打开与现场演示（演示前先跑 `启动演示.bat` 自检）

```powershell
Set-Location D:\深度学习实践期末\TimeSeek
& D:\TimeSeek_venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# 浏览器：http://127.0.0.1:8000/    接口文档：/docs
```
- 库内已有 5 条就绪视频（demo、lecture_main、blind_test、new_demo + 李宏毅公开课节选）；`/experiments` 为 `test_frozen_v1`。
- 推荐直接双击项目根目录 **`启动演示.bat`**（自检模型 → 起 8000 → 健康检查 → 开浏览器）；或运行下方手动命令。
- 现场演示顺序与兜底见 `../docs/演示操作卡.md`（预置链接、预期锚点、失败回退）与 `../docs/答辩提纲与演示脚本.md`。
- 快速检查：`/api/health` 三项 ready；`/api/videos` 5 条；`/api/experiments/latest` state=ready；在 demo 搜 `Early Stopping` 应为“证据充分”，点卡片跳到约 47s（锚点 48.0 s）；无答案“校园停车费是多少”应为弱证据。
- 若演示前重启：等待日志出现 `embedding model warmed up`（或先搜一次预热），否则首次语义检索会多花 5–13 秒。
- 不要在现场改 `config.json` 的流水线参数/模型；改了 `config_hash` 会需要重新索引+校准。

---

## 7. 必须如实说明的边界（答辩/报告都已有）

- 样片 = 自制课件（PIL 绘制白底幻灯片）+ edge-tts 合成语音，**不是真实课堂录像**；真实口音/噪声/拍摄/动画/小字公式 OCR 未验证。
- 样本小：dev 24（demo 8 + 主片 16）、test 30（各题型 6 + 无答案 6）；1 题≈4.2pp；Hit@1 的 95% CI 很宽（fusion 64.1–93.3%），模式差异不显著；无答案仅 6 题。
- 标注由脚本 + AI 双人核对，**没有第二位同学独立盲标**；5 道 exact 因 ASR 同音错字未逐字匹配（保留并分析）。
- ASR 男声错字明显（过拟合→过你何、正则化→政策化等）；OCR 把 λ 读成“入”、公式/上下标不可靠。
- fusion 固定 0.8/0.2、单通道取原分，有窗口效应；改述题上 fusion 66.7% < ocr 83.3%；有 3 道“ok 但首条错”（bt06/bt09/bt10）。
- 阈值迁移：new_demo “知识蒸馏” top1 正确但 0.469 < 0.483 → weak。
- CPU 慢：12:37 主片约 7 分钟、40s 新片 73s；GPU/60 分钟上限未测。
- P1（生成式问答、章节、笔记）未实现；未在他人电脑上完整复建。
- 选题评审时已指出：深度学习含量主要在预训练模型 + 自制的对齐/融合/校准/评测；如实说明“没重训大模型”。

---

## 8. 证据在哪（可复算）

| 要证明的事 | 文件 |
| --- | --- |
| 冻结测试主结果/逐题明细 | `reports/test_frozen_v1/{summary.json,predictions.jsonl,config.json}` |
| dev 阈值校准 | `reports/calibration.json`（含候选/目标值）、`reports/dev_predictions.jsonl` |
| 真实 e2e（上传/解析/检索/Range/重启） | `reports/e2e/e2e_20261222_235223.json` + `server_*.log` |
| 测试/自检 | `reports/pytest.txt`（74 passed）、`reports/check_ranking.txt`（10/10）、`reports/doctor.txt`（8/8） |
| 标注核查 | `reports/question_audit.md`（54 题；11 screen 题 0 泄漏；5 exact flags） |
| 索引证据 | `data/videos/{id}/{rev}/manifest.json`、`asr.jsonl`、`ocr.jsonl`、`vectors.npy`、`row_ids.json` |
| 截图 | `web/screenshots/real-*.png` |
| 开发过程 | `PROGRESS.md`（真实命令/结果/失败/修复） |

---

## 9. 修改后如何重建材料

- 重新生成项目文档的图 1–5（黑白）：`python docs/make_figures_v2.py`（输出 `docs/figures_v2/`）；旧彩色图 `docs/make_figures.py` 仅留给旧版 PPT 备份，不再被新文档/新 PPT 使用。
- 重新生成项目文档：`python docs/build_report_v2.py`（或 `python docs/build_report.py`：main 会先调用 v2，再生成系统运行说明与团队文档）。
- 重新生成新版 PPT：`python docs/build_ppt_v2.py`（`build_ppt.py` 的 main 已自动转到 v2）。
- 重新生成分工表与四份个人贡献说明：`python docs/build_team_docs.py`。
- 重新生成补充统计 / 真实外测 / ASR 消融：`python -m scripts.extra_stats`、`python -m scripts.evaluate_real_ext`、`python -m scripts.asr_prompt_ablation --stage all`（均不改变 `test_frozen_v1`；真实外测带 `--no-latest`）。
- 重新生成备用回放：`python _analysis/make_backup_demo.py`（过程脚本，非必需）。
- 截图：先启服务，用 Edge headless 重截；现有 `web/screenshots/real-*.png` 已够用。
- 改了姓名/组号后直接改 docx/pptx 源脚本里的固定文案亦可；或直接用 Word/WPS 编辑生成好的文件（更省事）。
- 重新打 ZIP：见 `docs/build_submission.py`（或解压/压缩现有 ZIP 并在文件名中替换 `XX组`）。

---

## 10. 一句话提醒

**分数来自真实运行**：`test_frozen_v1` 的 24 正例 + 6 无答案、fusion 83.3%/100%/0 误报、失败样例 bt06/bt09/bt10/bt13 都在 `reports/` 可逐条核对；请不要为了“好看”改数字或删失败题——答辩时被追问能当场翻 `predictions.jsonl` 是最有说服力的。
