# 提交前必读（07组 · TimeSeek知识时光机 · 深度学习实践期末）

> 更新时间：2026-12-31。当前正式材料：项目文档**40页、34个内容表、23图、14个编号公式**（Word将14个公式排版块计入表格，共显示48个表格）；答辩PPT**19页=17页主讲+2页备查**；系统运行说明**8页**；小组任务分工表**2页**；个人贡献说明侯烁**3页**、单议**2页**、李新宇**3页**、杨子谦**2页**。
> 本文件是提交自查清单，**不是老师要求的正式提交材料**；正式提交材料为下文列出的9个文件。
> 依据原件：`期末考核说明.pdf`（3页）。请以学校/老师最新通知为准。

---

## 1. 交付目录里有什么

| 文件 | 内容 | 状态 |
| --- | --- | --- |
| `07组_TimeSeek知识时光机_项目文档.docx` | **40页**升级版定稿：摘要与Abstract、引言、相关工作、系统总体设计、关键方法、系统实现、实验与结果、讨论、结论、参考文献、附录A–B；**34个内容表、23图、14个编号公式**；自动目录49条，Word导出后逐条核对；封面含国际关系学院校徽与校名；黑白为主的学术报告版式 | 已完成；组号、姓名、学号已填 |
| `07组_TimeSeek知识时光机_项目展示.pptx` | **19页（17页主讲+2页备查）**，16:9；第1页为07组与四名成员，第3页“学习流程”、第14页“学习支持”，第16页演示人侯烁，第17页团队分工，第18页行数6,102/16,362；每页备注为讲稿 | 已完成；与逐页讲稿同步 |
| `07组_TimeSeek知识时光机_完整源代码.zip` | 源码、测试、样片、题集、报告、当前构建脚本与文档；约**88.6MB / 253个文件**；不含`.env`、模型权重和真实公开课；见§5 | 已完成 |
| `07组_TimeSeek知识时光机_系统运行说明.docx` | 环境、依赖安装、模型准备、配置、启动、核心功能使用、离线演示、故障恢复、数据文件；文档版本2026-12-31、组号07组 | 已完成，8页 |
| `07组_TimeSeek知识时光机_小组任务分工表.docx` | 四名成员的具体任务、预期交付物、难度建议、工作量、实际完成情况；已填姓名、学号与日期 | 已完成，2页 |
| `07组_TimeSeek知识时光机_个人贡献说明_侯烁.docx` | 组长/项目负责人：总体方案、检索与评测、配套讲义与“排个计划”实现、外测、统稿；2张截图 | 3页；打印前本人签名 |
| `07组_TimeSeek知识时光机_个人贡献说明_单议.docx` | 语音与画面证据管线、抽帧判页、时间对齐、样片与题库、真实素材整理；1张截图 | 2页；打印前本人签名 |
| `07组_TimeSeek知识时光机_个人贡献说明_李新宇.docx` | 前端与证据交互：五页面、播放器与证据联动、证据卡、视觉升级、OCR展示清理、浏览器回归；1张真实工作台截图 | 3页；打印前本人签名 |
| `07组_TimeSeek知识时光机_个人贡献说明_杨子谦.docx` | 测试与验收、系统运行说明、一键演示、材料清单与数字一致性复核；1张截图 | 2页；打印前本人签名 |
| `README_提交前必读.md` | 本自查清单 | 非提交材料 |
| `TimeSeek_GitHub快照_不含样片.zip` | GitHub仓库备份（不含样片与重量级文件） | 备用，不提交 |

**本版更新要点**：项目文档采用升级版（原12图基础上新增11图；14个编号公式；全文重写与统稿）；已修正后端/前端行数、图4显示区间与索引首见区间、图9题注、图10样片标注说明、4.2首条锚点表述、附录A.2的`app/db.py`与构建脚本、7.3真实外测18道正例口径。PPT、系统运行说明、分工表、四份个人贡献说明均已同步真实姓名与最新页数。李新宇的贡献说明按新版重写，其他三份补齐姓名学号并统一页眉页脚。

---

## 2. 已确认的组员信息

| 角色 | 姓名 | 学号 | 分工 |
| --- | --- | --- | --- |
| A（组长/项目负责人） | 侯烁 | 20247209 | 总体方案、检索与评测主线、配套讲义与“排个计划”功能实现、真实素材外测、统稿与答辩 |
| B | 单议 | 20247204 | 语音与画面证据管线、抽帧判页、时间对齐、样片与题库、真实素材整理 |
| C | 李新宇 | 20247307 | 前端与证据交互：核心三页面、播放器与证据联动、证据卡、视觉升级、OCR展示清理、浏览器回归 |
| D | 杨子谦 | 20247125 | 测试与验收、系统运行说明、一键演示、材料清单与数字一致性复核 |

- 组号统一为**07组**（两位数字），所有正式文件名前缀均为`07组_TimeSeek知识时光机_`。
- 姓名、学号、组号已写入项目文档封面与§5.5团队表、PPT封面与第17页、系统运行说明封面、分工表以及四份个人贡献说明；正式材料中不再保留旧组号、待补字段或角色字母占位。
- 打印前请每位成员核对本人内容，**手写签名与日期**；如本人有更直接的操作截图，可在Word中替换或追加。

---

## 3. 考核说明要求的材料与命名

考核说明要求一个总文件夹（`组号_项目题目`），内含6类材料：

| # | 材料 | 形式 | 本目录对应文件 |
| --- | --- | --- | --- |
| 1 | 项目文档 | **纸质 + 电子** | `07组_TimeSeek知识时光机_项目文档.docx` |
| 2 | 项目展示PPT | 电子 | `07组_TimeSeek知识时光机_项目展示.pptx` |
| 3 | 完整源代码 | 电子ZIP | `07组_TimeSeek知识时光机_完整源代码.zip` |
| 4 | 系统运行说明 | 电子 | `07组_TimeSeek知识时光机_系统运行说明.docx` |
| 5 | 小组任务分工表 | **纸质** | `07组_TimeSeek知识时光机_小组任务分工表.docx` |
| 6 | 个人贡献说明 | **纸质**（每人一份） | `07组_TimeSeek知识时光机_个人贡献说明_侯烁.docx`、`_单议.docx`、`_李新宇.docx`、`_杨子谦.docx` |

**建议的电子提交文件夹（把以下9个文件放进`07组_TimeSeek知识时光机`）：**

```text
07组_TimeSeek知识时光机/
  07组_TimeSeek知识时光机_项目文档.docx
  07组_TimeSeek知识时光机_项目展示.pptx
  07组_TimeSeek知识时光机_完整源代码.zip
  07组_TimeSeek知识时光机_系统运行说明.docx
  07组_TimeSeek知识时光机_小组任务分工表.docx
  07组_TimeSeek知识时光机_个人贡献说明_侯烁.docx
  07组_TimeSeek知识时光机_个人贡献说明_单议.docx
  07组_TimeSeek知识时光机_个人贡献说明_李新宇.docx
  07组_TimeSeek知识时光机_个人贡献说明_杨子谦.docx
```

**时间与提交方式（考核说明原文）：**
- **纸质材料**：1月4日现场提交——项目文档 + 小组任务分工表 + 每位成员的个人贡献说明（组长收齐）。
- **电子材料**：1月4日晚12点前发送至 **`nenggongzhiren@163.com`**；把整个`07组_TimeSeek知识时光机`文件夹打包发送；纸质与电子内容保持一致。
- **现场PRE**：每组12分钟。课程要求两名成员上台（一名项目介绍与技术汇报，一名系统演示）；本次PPT按侯烁主讲并演示编排，如现场要求第二名成员上台，可由组内其他成员协助操作演示，其他成员在旁准备提问。

---

## 4. 提交前逐项检查

- [ ] 姓名、学号、组号在项目文档、PPT、运行说明、分工表与四份贡献说明中完全一致；正式材料无旧组号、待补字段或角色字母占位。
- [ ] 项目文档：40页、34个内容表、23图、14个编号公式；目录49条与正文标题实际页码一致；图表编号与文内引用一致；Word/WPS通读一遍。
- [ ] PPT：19页（17页主讲+2页备查）；第16页“演示人：侯烁”；第3页“学习流程”、第14页“学习支持”；第18页6,102/16,362；备注与`docs/PPT_逐页讲稿_19页.md`同步。
- [ ] 系统运行说明8页；小组任务分工表2页；四份个人贡献说明分别为3/2/3/2页；每份已由本人核对并手写签名。
- [ ] 源码ZIP：253个文件、约88.6MB；包含当前正式文档，不含`.env`、模型权重、运行期数据库与真实公开课；`README_提交前必读.md`已随包更新。
- [ ] 项目文档、PPT、运行说明与`reports/test_frozen_v1/`的数字一致：**fusion Hit@1 83.3%、Hit@3 100%、无答案误报0/6、正例拒答4.2%、延迟中位37ms/P95 40.6ms**；不要为好看改数字或删失败题。
- [ ] 已写明边界：样片为自制课件+合成语音，非真实课堂；真实外测仅1段10分钟公开课、24题（18正例+6无答案），项目组事后标注、非独立盲标；冻结测试24正例上1题≈4.2个百分点，真实外测18正例上1题≈5.6个百分点。
- [ ] 现场演示前运行`启动演示.bat`，确认`/api/health`三项ready、`/api/videos`有5条、`/api/experiments/latest`为test_frozen_v1；在demo上预热一次。
- [ ] 纸质打印：项目文档 + 小组任务分工表 + 四份个人贡献说明（已签名）；其余材料以电子版为准，按老师要求打印。
- [ ] 电子总文件夹包含上述9个文件；发送前核对收件邮箱与附件大小。

---

## 5. 完整源代码ZIP说明

`07组_TimeSeek知识时光机_完整源代码.zip` 已打好在同目录（约**88.6MB / 253个文件**）。包含4段自制样片约77MB、模型元数据、源代码、测试、报告、当前构建脚本与文档。

**包含**：`app/`、`scripts/`、`tests/`、`web/`（源码+构建产物`dist`+真实截图+README）、`docs/`（当前PPT/运行说明/团队文档构建脚本、图表素材`figures_v3`、答辩提纲与操作卡）、`samples/local/*.mp4`+`manifest.json`+`README.md`、`data/questions.jsonl`+`data/videos.json`+`data/real_ext_v1/`、`reports/`（校准、逐题预测、e2e、审计、pytest/doctor/ranking、new_features记录）、`_work/media/`的生成脚本/讲稿/题目草稿、`models/models.json`、`README.md`、`PROGRESS.md`、`DEPLOY.md`、`requirements*.txt`、`config.json`、`.env.example`、`pytest.ini`、`启动演示.bat`，以及`交付材料/`中的当前正式文档与`README_提交前必读.md`。

**不包含（需要按README重建）：**
- Python虚拟环境`D:\TimeSeek_venv`、`web/node_modules`（`requirements.txt`与`package-lock.json`可恢复）；
- 模型权重`models/faster-whisper-small`、`models/bge-small-zh-v1.5`（约580MB；按`models/models.json`运行`python -m scripts.prepare_models --root models --endpoint https://hf-mirror.com`重建）；
- 运行索引`data/videos/`、`data/timeseek.db`、日志（解压后按README §5运行`scripts/index_video`或上传样片重建）；
- 音频缓存/幻灯片PNG等`_work/media/{audio,slides,qa,frames,build}`（`build_samples.py` + `scripts.json`可重建）；
- **`.env`与外接API Key**：`.env`不进ZIP、不进仓库；需要演示进阶题时，把`.env.example`复制为`.env`并填`TIMESEEK_LLM_API_KEY`（默认DeepSeek）。不配也能完成基础闯关、讲义、问答与计划；
- 旧版34页报告生成器、旧版PPT生成器、旧版图表集与已废弃的离线教程PDF：保留在本地历史与Git提交中，不随源码包分发，避免误覆盖定稿。

**解压后最短复现路径**（详见`README.md`）：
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
# 可选：启用进阶题——Copy-Item .env.example .env，填 TIMESEEK_LLM_API_KEY 后重启后端
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000    # 打开 http://127.0.0.1:8000/
```
> 全新重建的`video_id`会与本机不同；`data/videos.json`由`index_video`重写即可。包内`data/videos.json`指向本机`video_id`（仅本机数据库有效），解压后需重新`index_video`或直接上传样片。

**邮件附件超限的备选**：① 把4段样片单独放网盘/课程平台，源码ZIP保留其余内容，邮件正文写清样片获取方式与SHA-256（见`samples/manifest.json`）；② 拆成`..._完整源代码_源码.zip`（不含样片）与`..._完整源代码_样片.zip`两个附件，并说明两份合起来才是完整包。无论哪种，保留`07组_TimeSeek知识时光机_完整源代码`命名前缀并在邮件中说明。

---

## 6. 打开与现场演示

```powershell
Set-Location D:\深度学习实践期末\TimeSeek
& D:\TimeSeek_venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# 浏览器：http://127.0.0.1:8000/    接口文档：/docs
```
- 库内已有5条就绪视频（demo、lecture_main、blind_test、new_demo + 李宏毅公开课节选）；`/experiments`为`test_frozen_v1`。
- 推荐直接双击项目根目录**`启动演示.bat`**（检查模型与数据 → 起8000 → 健康检查 → 开浏览器）；首次约需20–30秒，请等“后端已就绪”。
- 现场演示顺序与异常处理见`docs/演示操作卡.md`与`docs/答辩提纲与演示脚本.md`。
- 快速检查：`/api/health`三项ready；`/api/videos`5条；`/api/experiments/latest`为test_frozen_v1；在demo搜`Early Stopping`应为“证据充分”，点卡片跳到约47s（锚点48.0s）；无答案“校园停车费是多少”应为弱证据。
- 演示前若重启：等日志出现`embedding model warmed up`（或先搜一次预热），否则首次语义检索会多花5–13秒。
- 现场不要改`config.json`的流水线参数或模型；改了`config_hash`需要重新索引、校准与冻结测试。

---

## 7. 必须如实说明的边界

- 样片 = 自制课件（PIL绘制白底幻灯片）+ edge-tts合成语音，**不是真实课堂录像**；真实口音、噪声、拍摄、动画、小字/公式OCR未验证。
- 样本量小：dev 24（demo 8 + 主片16）、test 30（各题型6 + 无答案6）；冻结测试24正例上1题≈4.2个百分点；真实外测18正例上1题≈5.6个百分点；Hit@1的95% CI很宽（fusion 64.1–93.3%），模式差异不显著；无答案仅6题。
- 真实素材外测只有李宏毅CNN 10分钟片段、24题（18正例+6无答案），项目组事后标注、非独立盲标，另账、不参与调参；mixed仅2/4，rx07、rx15中OCR单路反超。
- 标注由脚本与项目组核对，没有第二位同学独立盲标；5道exact因ASR同音错字未逐字匹配，保留并分析。
- ASR对英文术语、口音与近音词仍会错（kernel→carnal、neuron→NewRoll等）；OCR对公式、上下标、希腊字母与0/1网格不稳定；2秒采样与同页合并可能漏检短时内容。
- fusion固定0.8/0.2、单通道取原分，有窗口效应；改述题上fusion 66.7% < ocr 83.3%；有3道“ok但首条错”（bt06/bt09/bt10）和1道弱证据正例（bt13）。
- 阈值迁移：new_demo“知识蒸馏”top1正确但0.469 < 0.483 → weak；未针对真实课堂重标定。
- CPU慢：12:37主片约7分钟、40s新片约73秒；60分钟上限与GPU未实测。
- 未重训/微调三个预训练模型；自由生成式问答未纳入核心链路；未做学习者成绩对照实验；未在他人电脑上从零完整复建。
- 外接API只承担知识闯关过关后的可选进阶题，只发送本章知识点文本；核心检索、讲义、基础题、问一句、排计划均在本机完成。外接API不可用时跳过进阶题，不影响主体功能。

---

## 8. 证据在哪里（可复算）

| 要证明的事 | 文件 |
| --- | --- |
| 冻结测试主结果/逐题明细 | `reports/test_frozen_v1/{summary.json,predictions.jsonl,config.json}` |
| 真实外测 | `reports/real_ext_v1/{summary.json,predictions.jsonl,extra_stats.json}` |
| dev阈值校准 | `reports/calibration.json`、`reports/dev_predictions.jsonl` |
| 真实e2e（上传/解析/检索/Range/重启） | `reports/e2e/e2e_20261222_235223.json` + `server_*.log` |
| 测试/自检 | `reports/pytest.txt`（81 passed）、`reports/check_ranking.txt`（10/10）、`reports/doctor.txt`（8/8） |
| 标注核查 | `reports/question_audit.md`（54题；11 screen题0泄漏；5 exact flags） |
| 索引证据 | `data/videos/{id}/{rev}/manifest.json`、`asr.jsonl`、`ocr.jsonl`、`vectors.npy`、`row_ids.json` |
| 界面截图 | `web/screenshots/real-*.png`、`docs/figures_v3/` |
| 开发过程 | `PROGRESS.md`（真实命令/结果/失败/修复） |

---

## 9. 修改后如何重建

- **项目文档（正式定稿）**：当前为40页升级版，直接在Word中修改并更新目录、分页与图表编号；不要用旧版脚本覆盖。旧版`build_report_v3.py`只生成34页历史版本，保留在本地历史与Git提交中，不随源码包分发。修改后重新核对页数与目录页码，并同步更新PPT、运行说明与分工表中的相关表述。
- **系统运行说明与团队文档**：`python docs/build_report.py`会生成系统运行说明并调用`docs/build_team_docs.py`（不再生成旧版项目文档）。
- **答辩PPT与逐页讲稿**：`python docs/make_deck_assets_v4.py` → `python docs/build_ppt_v3.py` → `python docs/make_ppt_script_v3.py`。PPT修改后重新用PowerPoint导出检查排版，并同步逐页讲稿与演示操作卡。
- **分工表与四份个人贡献说明**：`python docs/build_team_docs.py`；生成后运行`python docs/sanitize_docx_spacing.py`去除汉字与数字/字母间空格，并用Word刷新页眉页脚页码。
- **源码ZIP**：`python docs/build_submission.py`；会跳过`~$`临时文件并排除旧脚本、旧图表集与过期教程PDF。打包后核对文件数、大小、`.env`不在包内。
- **GitHub快照**：提交后运行`git archive --format=zip -o "交付材料\TimeSeek_GitHub快照_不含样片.zip" HEAD`。
- **补充统计/真实外测/ASR消融**：`python -m scripts.extra_stats`、`python -m scripts.evaluate_real_ext`、`python -m scripts.asr_prompt_ablation --stage all`（均不改变`test_frozen_v1`；真实外测带`--no-latest`）。
- **截图**：先启服务，用Edge headless重截；现有`web/screenshots/real-*.png`已够用。

---

## 10. 一句话提醒

**分数来自真实运行**：`test_frozen_v1`的24正例+6无答案、fusion 83.3%/100%/0误报、失败样例bt06/bt09/bt10/bt13都在`reports/`可逐条核对；不要为了“好看”改数字或删失败题——答辩时能当场翻`predictions.jsonl`是最有说服力的。
