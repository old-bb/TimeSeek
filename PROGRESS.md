# TimeSeek 开发记录（PROGRESS）

> 所有状态只在**实际运行并核对证据后**才标为通过。时间均为Asia/Shanghai（UTC+8）。
> 2026-12-31之前的页面数、章节名与功能命名属于当时版本；当前交付以2026-12-31升级版、2027-01-01去重记录为准。
> 组号、成员与分工已确认：07组，侯烁（A，组长/项目负责人）、单议（B，语音与画面证据管线）、李新宇（C，前端与证据交互）、杨子谦（D，测试、运行与材料复核）。此前记录中的占位文字保留为当时状态。

## 阶段总览

| 阶段 | 状态 | 通过条件 | 实际证据 |
| --- | --- | --- | --- |
| 方案评审 | ✅ | 选题与考核要求逐项对照、风险清单 | `docs/设计评审与选题评估.md` |
| G0 环境 | ✅ | 真实素材可播放，模型可在本地加载 | `scripts/doctor --offline` 8/8；`models/models.json` |
| G1 首条结果 | ✅ | 一条语音查询有可核对的字幕与毫秒时间戳 | 真实 demo 索引：ASR 5 段；`Early Stopping` 查询返回原话+画面+时间；见 §2 |
| G2 工作台 | ✅ | 新片导入、题目查询、点击跳转可复现 | `scripts/e2e_check.py`（真实 HTTP 上传 new_demo → ready → 检索 → 重启复用）；前端三页 `web/screenshots/` |
| G3 多模态 | ✅ | 画面独有的词能命中、原帧可查看 | demo `Early Stopping`：ocr 命中原帧、asr 仅低分；`reports/question_audit.md`；`tests` T01–T06 |
| G4 实验 | ✅ | 四模式逐题明细、指标、失败样例、参数快照可复算 | `reports/calibration.json`、`reports/<run_id>/`、`/experiments` |
| G5 发布 | 🔄 | 重启复用、离线演练、解压复建、材料核对 | 重启复用已由 e2e 验证；文档/PPT/提交包见 `交付材料/`；真实课堂/他人机器复建未验证（如实标明） |

## 2026-12-22 开发记录

### 22:32–22:45 方案评审与工作区
- 读取：`TimeSeek设计书.md`（497 行）、`期末考核说明.pdf`（3 页）、`TimeSeek开发交接包.zip`（contract.json 等）。
- 工作区 Windows 文件权限异常已按 `diagnose-windows-sandbox-acl` 修复（`D:\深度学习实践期末_acl_recovery` 有备份与恢复脚本）。
- 评审结论写入 `docs/设计评审与选题评估.md`：选题契合；主要风险=范围/深度学习含量/实测数据缺失。

### 22:45–23:10 环境与模型（G0）
- 创建 ASCII 路径 venv `D:\TimeSeek_venv`（含中文的工程路径里 `venv` 的 `ensurepip` 失败；`pip --python` 亦空转，已定位并绕开）。
- 安装：fastapi 0.168.4、uvicorn 0.58.0、python-multipart 0.0.37、av 19.1.0、faster-whisper 1.2.1、ctranslate2 4.9.4、rapidocr-onnxruntime 1.4.4、pytest 9.2.0、httpx 0.29.0、edge-tts 7.4.2、imageio-ffmpeg 0.8.2；复用系统 torch 2.11.0+cu130、sentence-transformers 2.7.0。PyPI 直连卡顿 → 用 `https://mirrors.aliyun.com/pypi/simple/`。
- 模型：`scripts/prepare_models.py --endpoint https://hf-mirror.com` 下载并记录修订号（Whisper-small `536b066…`，BGE-small-zh `7999e1d…`）；`models/models.json`。
- 验证：`scripts.doctor --offline` → DOCTOR PASS 8/8（BGE 512 维单位范数、RapidOCR 读字、Whisper 加载、PyAV 探测）。

### 23:10–23:25 工程实现
- 后端：`app/` 全部模块（config/db/schemas/serializers/errors/container/main、api/routes、services 11 个）；`scripts/`（prepare_models/doctor/index_video/evaluate/question_audit/e2e_check）；`tests/` 58 项。
- 排序参考：`docs/handoff/check_ranking.py --module app.services.rank` → **10/10 passed**。
- 测试：`python -m pytest -q` → **58 passed**（详见 §2）。
- 前端（协作 agent）：`web/` Vue 3 + TS + Vite 三页面、播放器联动、证据卡、实验页；`npm run typecheck`、`npm run build` 通过；产出 `web/dist`。
- 样片（协作 agent）：`_work/media/build_samples.py` + 4 段 mp4 + `samples/manifest.json` + 54 题草稿；`samples/README.md`。

### 23:19–23:35 真实 demo 索引与两处真实问题修复
- 第一次真实索引 demo（旧版幻灯片，每页带重复页眉页脚）：成功，但 BGE 分数被稀释（`Early Stopping` OCR 仅 0.548、keyword 仅 0.115），且“仅画面”页文本被页脚占据 → 反馈样片负责人**去掉每页重复页眉页脚、合成声明只留第 1 页**、重新渲染。
- 第二次索引（无页眉页脚版）：发现 OCR 把页码 `1/4` 识别为 `1/ 4` 导致同一页被拆成两页（5 页）→ 在 `app/services/ocr.py` 增加**纯页码行过滤**（只影响检索文本与合并键；原始行保存在 `lines_doc.lines`）；`pipeline_version` 升 1.1；重索引 demo → 4 页、9 行向量。
- 结果：`Early Stopping` fusion 首条 `w09` anchor=48000 seek=47000 ocr final=0.521；`为什么训练变好了，新数据却更差` fusion 首条 `w03` anchor=20400 asr final=0.638；`校园停车费是多少` fusion 首条 final=0.371（未校准 → weak）。
- 观察（真实数据）：fusion 单通道取原分 → 同一 OCR 页在无 ASR 的窗口（w09=0.521）高于有弱 ASR 的窗口（w07=0.8×0.521+0.2×0.323=0.480）；fusion 选中同页更靠后的窗口，锚点从 46s 变 48s。记录为设计行为，写入报告。
- 真实 HTTP：`uvicorn app.main:app --port 8000`（pid 记录 `data/logs/server.pid`）；health/videos/search/timeline/frames/Range/SPA 均核对；前端真实联调 + 截图 `web/screenshots/real-*.png`。

### 23:33–23:45 主片 / 盲测片索引（G1–G3）
- 样片定稿：4 段（demo 90.000s/4 页、lecture_main 757.000s/14 页、blind_test 536.32s/14 页、new_demo 39.96s/3 页），全部去掉重复页眉页脚、仅保留第 1 页合成声明与小页码；`samples/manifest.json`、`samples/README.md`、`_work/media/question_drafts.jsonl`（54 题）到位；`data/questions.jsonl` 落盘并补 `screen_terms`。
- lecture_main 真实索引：ASR 194 段 → 203 单元（360.5s，CPU int8）；OCR 14 页 57.7s（静态帧复用后仅 14 次 OCR；发现并修复 OCR 对相同静态帧重复识别、OCR 耗时 72s→58s 量级）；索引/向量 0.7s；126 窗、217 行；配置 hash 不变（`pipeline_version=1.1`）。
- blind_test 真实索引：ASR 168 段 → 170 单元（154.8s）；OCR 14 页（197.2s，期间与 ASR 领域提示对比实验并行抢 CPU，数值偏高）；89 窗、184 行；总 354s。
- 人工中断/重试验证：lecture_main OCR 进行中手动 kill → job interrupted → `index_video` 自动调用 retry 复用 ASR checkpoint（`asr.meta.json`），仅重跑 OCR/index 后 ready；说明断点续跑生效。
- 标注核查：`scripts/question_audit.py` → `reports/question_audit.md`；54 题 0 区间错误；11 道 screen 题关键词均未出现在 ASR 且均在目标页 OCR；仅 5 道 exact（lm02/lm03/bt02/bt04/bt06）因 ASR 同音错字未逐字匹配（二元组覆盖 0.67–0.93），未改题面、保留并在报告分析。
- ASR 质量观察：demo（女声）近完美；主片（Yunxi 男声）错字多（过拟合→过你何、正则化→政策化、训练集→训练极、梯度→T度）；blind 部分片段混入繁体。50 秒片段×3 对比实验（`_analysis/asr_prompt_test.txt`）：加领域 initial_prompt + 简体约束能修正部分词但仍有同音错字，提升有限；为保持冻结索引一致未采纳，列为改进项（见 `docs/` 项目文档 6.5/8.4）。

### 23:45–00:00 实验、e2e 与交付材料（G4–G5）
- dev 校准：`scripts.evaluate --split dev --calibrate` → 阈值 keyword 0.090909、asr 0.626074、ocr 0.460282、fusion 0.482824；目标值 0.8889/0.75/0.8056/0.9167；无答案拦截四模式均 6/6；`reports/calibration.json`、`reports/dev_predictions.jsonl`。
- 冻结测试：`--split test --frozen --run-id test_frozen_v1 --repeats 3` → 24 正例+6 无答案。fusion Hit@1 83.3%、Hit@3 100%、误报 0/6、拒答 1/24、延迟 37/40.6ms；ocr 79.2/95.8/0/2/24/36/39.6；keyword 75.0/95.8/0/4/24/6/8；asr 70.8/87.5/0/10/24/36/39.1。分题型：screen asr 16.7% vs ocr 100% vs fusion 83.3%；paraphrase ocr 83.3% > fusion 66.7%；mixed fusion 100%。失败样例 bt06/bt09/bt10（fusion ok 但首条错，OCR 模式首条对）、bt13（唯一 weak 正例）、demo fusion 窗口效应（46s→48s）逐题记录。`reports/test_frozen_v1/{summary,predictions,config}`。
- 真实 e2e：`scripts.e2e_check --port 8010` → 26/26 PASS；上传 new_demo（39.96s）73.3s 完成（ASR 29.3s、OCR 41.1s、index 0.9s）；时间轴 7 段/3 页、关键帧 JPEG、Range 206/416、四模式、缓存命中、两次启动停服复用；`reports/e2e/e2e_20261222_235223.json`。new_demo 实测“知识蒸馏”0.469 < 0.483 → weak（top1 正确），记录为阈值迁移样例。
- 前端：真实后端联调 24/24（Edge headless + CDP）；真实截图 `web/screenshots/real-*.png`（23:55 重截：4 视频库、Early Stopping ok 工作台、test_frozen_v1 实验页）；typecheck/build 通过；无 mock 串入 dist。负责前端协作者收尾时 STREAM_CLOSED 失败，但交付完整；复核后 task-2 由 lead 接管并 complete。
- 交付材料：`docs/make_figures.py` → 5 图；`docs/build_report.py` → 项目文档（22 页）、系统运行说明、小组任务分工表、个人贡献说明模板；`docs/build_ppt.py` → 15 页 PPT（含讲稿备注）；`docs/答辩提纲与演示脚本.md`；`docs/明日待办与当前状态.md`（暂停点交接）。
- 2026-12-23 00:00 暂停点：服务已停止（8000/8010 空闲），无后台任务。**剩余**：最终验证证据落盘、`交付材料/README_提交前必读.md`、源码 ZIP、README 数字小修、补组号/成员/分工后改名与提交。

### 2026-12-23 13:14–13:35 最终收尾（完成）
- 最终验证落盘：`reports/pytest.txt`（58 tests passed，exit 0）、`reports/check_ranking.txt`（10/10 passed，exit 0）、`reports/doctor.txt`（DOCTOR PASS 8/8，exit 0）。e2e 沿用 2026-12-22 的 26/26 报告（后端未再改动；前端 dist 于 23:55 重建后由静态托管正常服务，本日复核 `/`、`/watch/x`、`/experiments` 均 200）。
- README 修正：测试数 58、RapidOCR 1.4.4、补充冻结测试主表/分题型/阈值/CI/敏感性/真实解析耗时/ASR 错字与 prompt 试验；文档引用改为 `交付材料/…_项目文档.docx`。
- `交付材料/README_提交前必读.md`：6 类材料、命名（组号两位+组+题目）、提交时间/邮箱、占位符清单、提交前 checklist、源码 ZIP 包含/排除与重建步骤、演示启动、局限口径、证据索引、重建命令。
- 源码 ZIP：`交付材料/07组_TimeSeek知识时光机_完整源代码.zip`，**77.0 MB / 158 files / integrity OK**；含 app/scripts/tests/web(源码+dist+截图+README)/docs/样片 4 段+manifest/题集/报告/e2e/模型元数据/`_work/media` 生成脚本/`交付材料` 的 docx+pptx+readme；排除 `.venv`、`node_modules`、模型权重、运行 DB/索引/日志、音频/幻灯片缓存、ZIP 自身。校验：无禁止项；必需文件齐全。
- 交付材料目录终态：`README_提交前必读.md`、项目文档（22 页）、项目展示 PPT（15 页/15 页备注）、系统运行说明、小组任务分工表、个人贡献说明模板、完整源代码 ZIP。
- 已确认 docx/pptx 可被 python-docx/python-pptx 读取并可被 LibreOffice 渲染；PPT 第 10 页图表注释重叠已修正并复核；当时仅余组号与成员信息待确认（已在 README_提交前必读 §2 列出定位方式）。
- 服务保持停止（8000/8010 空闲），无后台任务。**至此目标内可自动完成的交付全部完成；真实组号/成员/分工与最终提交须由本人完成。**

### 2026-12-27 补充：真实课程素材冒烟测试 & 前端视觉升级
- **GitHub 发布**：`old-bb/TimeSeek`（private）通过 Git Data API 推送 157 文件；4 段样片放 Release `v1.0-samples`；本机直连 `github.com` 时 git push 被重置，改由 API 上传 + fetch 同步；本地 main 与远端一致。
- **真实素材冒烟测试（非受控）**：下载 B 站李宏毅 CNN 第 9 讲（公开课，`no_reprint=1`，仅本地验证）→ 裁 00:07:30–00:17:30 → 600s/960×720/H.264/AAC 12.18MB → 上传成功（库中第 5 条 `李宏毅_CNN_10分钟节选.mp4`）。解析 611.1s（ASR 319.1s、OCR 290.6s/25 页/跳过 265 近同帧、index 1.0s）；257 ASR、25 OCR、99 窗、282 行。19 条手挑问题 × 4 模式粗测：fusion top-1 相关 15/16、ok 15/16、3 条无答案全 weak；`Need to see the whole image?` fusion 被 ASR 带偏（21.5s 错，OCR 单路 146s 对）；`卷积核的典型大小是多少` top-1 对但 0.459 判 weak；ASR 术语错字/繁体、0/1 网格噪声 452 token。**未计入 test_frozen_v1**。证据在 `_analysis/bili_search_results.json`、`bili_asr_transcript.txt`、`_analysis/shots/v2/`。
- **前端视觉升级（2026-12-27）**：暖纸/墨/朱砂编辑风（思源宋体 Heavy 标题 + Noto Sans SC 正文）；顶栏极简品牌标与下划线导航；视频库真实首帧封面卡片 + Hero 统计；工作台 48px 搜索框、下划线模式切换、墨色选中证据卡、「回到原片」「详情与关键帧」；实验页细线数据表、去编号/英文小标签、配置与校准 `<details>` 折叠、指标说明保留；全站隐藏 `.eyebrow` 等 AI 风小字；弱证据/元信息文案收敛。改 `web/src/style.css`、`AppHeader/HealthBadge/VideoCover/VideoCard/EvidenceCard`、三视图与 `web/README.md` §11；`typecheck`+`build` 通过。
- **前端验证**：`scripts/ui-e2e.mjs` 真实套件 **26/26**（`web/screenshots/e2e-report-real.json`，含封面刷新回归断言）、mock 套件 **28/28**（`e2e-report-mock.json`，重跑前需重启 mock 保证初始状态）；`ui-capture` 重截 `real-*` / `mock-*` 截图（删旧版 empty 截图与临时 redesign 文件）；390px 设备视口 CDP 实测 `scrollWidth=390`（无横向溢出）、`<960px` 纵排、首屏可见播放器/输入框/首条命中、点击 seek 误差 0ms、IME 防误触、过期响应丢弃等均通过。`ui-e2e.mjs` 断言同步新文案/墨色选中态（原断言依赖已删的英文代码与靛蓝色）。
- 因 `real-watch.png` / `real-experiments.png` 换新，已用 `docs/build_report.py` & `docs/build_ppt.py` 重生成 docx/PPT（PPT 第 7、13 页新截图已渲染复核）；系统运行说明/项目文档中旧按钮名（跳到证据/检索证据等）同步改为新名；README、web/README 已加升级说明；源码 ZIP 将重建（见下条）。


### 2026-12-27 下午：修复点刷新后真实封面变首字占位
- 现象：首屏卡片显示真实首帧，点「刷新」后全部变回深色「李/N/从/模」首字占位。
- 根因：`VideoCover.vue` 的 `watch(() => [id, active_rev])` 返回新数组，Vue 3 按引用比较 → 每次列表刷新都触发，`ready=false`；但 `<video>` 没重载（readyState=4），`loadeddata` 不再触发，`is-video-ready` 永远为 false。旧版浅色渐变下不明显，新版深色占位暴露。
- 修复：watch 源改为字符串 `` `${id}@${active_rev}` ``；仅 id/rev 变化才重置（rev 变化时 src 的 `?v=` 变化会重载并触发 loadeddata）。
- 验证：加入 e2e 断言「刷新列表不丢已加载的真实封面」→ 真实套件 **26/26**；CDP 刷新前后 coversReady 5/5、同一 video 元素 readyState=4。
- 同时说明：卡片上的「语音」「画面」是两条已建好的证据通道（asr 语音字幕 / ocr 课件文字）；悬停有 title；两者都有时 fusion 才用双路。
- 重新构建后 dist 为 `index-n3HIcZm0.js` / `index-Cra7wcKE.css`；需 Ctrl+F5 或强刷一次。


### 2026-12-27 下午：同窗画面 OCR 噪声美化
- 问题：「同窗画面」把 0/1 网格 OCR 原文（30+ 行）全铺出来，页面过长。
- 加入 `web/src/utils/text.ts` `tidyOcrText()` 展示层清洗（纯数字/符号行、单双字符碎片、重复行丢弃；保留有信息行），不改 `hit.ocr_text`/索引/指标。
- `EvidenceCard` 主 OCR 证据/同窗画面/关键帧说明、`WatchView` 关键画面列表、`ExperimentsView` 展开 hits 统一 tidy；同窗画面 >110 字默认 3 行截断 + 展开全文。
- 效果：`receptive field` 同窗画面 30+ 行 → 一行「Simplification 1 3 x3 x3 weights Receptive field」；验证真实 26/26、mock 28/28；dist `index-Bg-ogN_K.js` / `index-CIcYQcmr.css`。


### 2026-12-27 晚：项目文档按课程设计样例重写（22 页 → 27 页）
- 参考设计样例`D:\ai+pdf\设计方案_学情诊断与个性化学习智能体.pdf`（20页、约37表、15图）与《期末考核说明》的写法，确认了项目文档/运行说明.docx、PPT.pptx、源码.zip、分工表/个人贡献纸质等材料格式。
- 新写 `docs/build_report_v2.py`（python-docx）：黑白学术版式（宋体正文、黑体标题、页眉页码、三线表、图注表注），重构为：标题+产品速览 → 1 需求分析 → 2 方案设计（2.1 架构 / 2.2 数据流 / 2.3 时间轴 / 2.4 四模式融合 / 2.5 校准冻结 / 2.6 索引恢复 / 2.7 OCR 采样 / 2.8 深度学习模型与技术选型）→ 3 功能说明 → 4 结果验证（4.1 框架 / 4.2 样片题库 / 4.3 主结果 / 4.4 分题型与敏感性 / 4.5 失败样例 / 4.6 工程验证 / 4.7 真实素材冒烟 / 4.8 局限）→ 5 创新点（6 项，明确“非新模型”）→ 6 平台/完成方式/数据范围/结果依据/来源登记 → 参考文献 → 附录 A 编号约定 / B 文件索引 / C 复现命令。
- 新写 `docs/make_figures_v2.py` 生成黑白图 1–5（架构、数据流、校准曲线、Hit 柱状、分题型热图）到 `docs/figures_v2/`；图 4–7 为真实新版截图（video library / watch / detail / experiments）。共 **36 表、9 图、27 页**（LibreOffice 渲染；`_analysis/report_v2_preview.pdf`）。
- 数据核对：修正 q01 解释（46 s 窗含弱 ASR 0.323，融合≈0.482；48 s 窗无 ASR 取 OCR 单路 0.5215 → fusion 选 48 s）；0/1 噪声是片段共 452 个（单页 33–36 个），非单页 452；bt14 的 `√d_k` OCR 成 `√d k`（screen 词 11 题 0 进 ASR；10 题全命中 OCR，bt14 公式项变形）；其余数字全部取自 reports/ 与真实运行。
- 旧版 22 页文档备份 `_analysis/backup_项目文档_v1.docx`；`docs/build_report.py` 的 `build_project_report()` 已停用并抛错，main 改为 `runpy` 调用 v2 后再生成运行说明/分工表/贡献模板；`docs/figures/` 旧彩色图保留给 PPT，不覆盖。
- 同步更新 `README.md`、`交付材料/README_提交前必读.md`、`docs/答辩提纲与演示脚本.md`、`docs/明日待办与当前状态.md`；重建 `完整源代码.zip`、`GitHub 快照`；提交并 API 推送 GitHub。


### 2026-12-28：P0 全量 + P1 两项增补（第二版）
- **补充统计**：加入 `scripts/extra_stats.py` → `reports/{test_frozen_v1,real_ext_v1}/extra_stats.json`。冻结 test：MRR@3 fusion .910 / ocr .868 / keyword .833 / asr .785；oracle asr∨ocr 24/24 vs fusion 20/24（差 4 题）；McNemar 对 keyword/asr/ocr：3胜1负 p=.625、4胜1负 p=.375、4胜3负 p=1.000；ok 首条正确 fusion 20/23；错题距离 280.5/190.3/71.1/41.9 s。已写入文档 §4.3/§5.2/附录 D 表 39。
- **真实素材外测 real_ext_v1**：`data/real_ext_v1/` 24 题（exact 4 / paraphrase 5 / screen 5 / mixed 4 / absent 6；18 正例 + 6 无答案），按李宏毅 CNN 第 9 讲 07:30–17:30 幻灯片/ASR 事后标注；加入 `scripts/evaluate_real_ext.py`、`scripts/evaluate.py --no-latest`、`run_frozen_test(update_latest=...)`；结果：fusion Hit@1 83.3% / Hit@3 94.4% / MRR .880 / 误报 0/6，keyword 33.3/44.4，asr 61.1/72.2，ocr 55.6/77.8；oracle 17/18；fusion vs keyword 9胜0负 p=.0039。rx16 区间按 ASR 证据边界修正为 218000–256500 后重跑；`reports/latest.json` 保持 test_frozen_v1。写入文档 §4.7/表 28/附录 E 表 42。
- **Whisper 领域提示 dev 消融**：加入 `scripts/asr_prompt_ablation.py`；demo+lecture_main；baseline CER 5.5%，initial_prompt 6.3%（asr Hit@1 61.1→72.2%，fusion 83.3/88.9 不变），hotwords 19.7%（fusion 88.9/94.4，但转写退化、keyword 83.3→66.7）；**不采用 hotwords，不改主配置**。写入文档 §4.8/附录 D 表 41。
- **项目文档第二版**：32 页、42 表、9 图；加入 §4.7 真实外测、§4.8 领域提示、§4.9 局限；增补 4.2 泄漏检查、4.3 补充统计、5.2 oracle 差距、6.2 四人分工、6.3/6.4 数据与依据；加入附录 D（关键设计取舍、方案对比、补充统计、术语、ASR 消融）与附录 E（real_ext 24 题）；正文补 [1]–[10] 引用。PDF 预览 `_analysis/report_v2_preview.pdf`。
- **新版 PPT**：`docs/build_ppt_v2.py` → 14 页暖纸/墨色/朱砂编辑式（旧 15 页版备份 `_analysis/backup_项目展示_old.pptx`）；含深度学习技术地图、oracle 差距、真实外测、ASR 消融、四人分工与讲稿备注；PPTX→PDF 14 页逐页渲染检查。
- **演示保底**：`启动演示.bat` + `scripts/start_demo.ps1`（自检模型、起 8000、健康检查、开浏览器；用当前已启动服务验证）；`docs/演示操作卡.md`（预置链接、期望锚点、Q&A、回退）；`docs/演示备用_截图回放.mp4`（7 帧 ×7 s ≈49 s，截图+字幕无声版，`docs/demo_backup/` 源帧）。
- **四人分工与四份个人贡献说明**：`docs/build_team_docs.py`；侯烁（组长/项目负责人，方案+检索评测+真实外测+文档统稿，篇幅与交付更重）、单议（语音/画面管线）、李新宇（前端/交互）、杨子谦（测试/运行/材料）；当时姓名学号待确认，不设“贡献度/占比/百分比/多少”类字段；`docs/build_report.py` 与 `docs/build_ppt.py` 旧生成器已停用并转调 v2/团队脚本；旧模板备份 `_analysis/backup_个人贡献说明_模板.docx`、旧分工表备份。
- **新版答辩脚本**：重写 `docs/答辩提纲与演示脚本.md`（14 页逐页要点、两人 12 分钟分配、20 条追问、数字速查、回退）。
- 复验：`pytest` 58 未改；`scripts.evaluate_real_ext`、`scripts.extra_stats`、`scripts.asr_prompt_ablation` 成功；`docs/build_report_v2.py` → 32 页/42 表/9 图；`docs/build_ppt_v2.py` → 14 页；四个 personal docs 渲染 2 页/份。

- **补充修复（2026-12-28 15:2x）**：真实外测写进 `reports/real_ext_v1/` 后，`/api/experiments/latest` 曾返回 real_ext_v1（`latest_experiment` 只按 created_at 取最新目录、忽略 `reports/latest.json`）。已改为优先读取 latest.json 指针（回退到最新目录），重启后验证 `/api/experiments/latest` 返回 `test_frozen_v1`（30 题、fusion 83.3/100）、58 项 pytest 通过；`--no-latest` 语义现在成立。该小修写入项目文档 §4.7、§4.6 与成员 D 贡献说明。


### 2026-12-28 傍晚：组员从 GitHub 克隆运行的可移植性修正
- `scripts/start_demo.ps1` 重写：自动在 `TIMESEEK_PY` → 项目 `.venv` → `D:\TimeSeek_venv` → PATH 中寻找**依赖完整**的 Python（不再硬编码只认本机 venv）；缺依赖/缺模型/缺前端 dist 时给出准确命令；启动后查询 `/api/videos`，若库内 0 条则明确提示“clone 不带模型/样片/索引”，并给出 Release v1.0-samples、组长数据包与 index_video 三条路径；保留 UTF-8 BOM 以兼容 Windows PowerShell 5.1，已实测。
- `README.md` 加入 **§2.3.1 组员从 GitHub 克隆后怎么跑**：说明仓库包含 `web/dist`（无需 Node/npm 即可演示）、不包含模型(~580MB)/样片(~77MB)/索引(DB+videos)，private 仓库需先加 collaborator；给出最短路径（向组长要 `models/ + data/ + samples/local/`，或自行 prepare_models + 下载 Release 样片 + 首页导入/命令行建库）与只改前端时的 Node 路径。
- 结论：**clone 后不能零准备一键看到 demo 视频**；但按 README §2.3.1 可跑通；最快是组长直接发 `models/`、`data/`、`samples/local/` 三个目录给组员覆盖到项目根。


### 2026-12-28 晚：仓库公开 + 组员离线包与教程
- **仓库公开**：`old-bb/TimeSeek` 由 private 改为 public（公开前审计 tracked 文件无 token/密钥/.env/模型/样片/真实片段；Git 历史未含 `_analysis` 与运行期数据）。
- **组员离线包**：`D:\深度学习实践期末\组员离线包\TimeSeek_组员离线包_v1.zip`，打包 `models/`（faster-whisper-small + bge-small-zh-v1.5，约 556MB）、`data/timeseek.db` + `data/videos/`（**仅 4 段自制样片**，真实 10 分钟公开课片段按 no_reprint 不放入）、`samples/local/`（4 mp4，约 77MB）与教程/说明；`data/timeseek.db` 用 SQLite backup 复制后删除真实片段行并 VACUUM；**不含** Python 依赖（首次安装依赖仍需联网）。
- **教程**：加入 `docs/组员离线包使用教程.md`（也在压缩包内）：公开 clone → 合并 models/data/samples → `.venv` + requirements → `启动演示.bat` → 验收 4 条视频/Early Stopping/无答案/实验页；含常见问题与边界。README §2.3.1 补充 public 与离线包路径；DEPLOY.md 的 private 描述更新为 public。
- **验证**：将离线包解压到干净 clone 的临时副本，用独立端口启动，`/api/videos` 应为 4 条、`/api/experiments/latest` 为 test_frozen_v1、demo 搜 Early Stopping 正常；详见最终校验记录。
- 注：离线包与教程的完整校验记录同步在 `D:\深度学习实践期末\组员离线包\`。

- **离线包最终成品（2026-12-28 晚）**：`D:\深度学习实践期末\组员离线包\TimeSeek_组员离线包_v1.zip`，**653.8 MB（Windows 显示 623.6 MB）**，SHA-256 `0c1aa075e75a85283b8214cb310f1a7998585dc091af14913003994f53b618bb`，解压约 751 MB / 122 个文件；含 `models/`（582.6 MB）、`data/`（87.3 MB：4 条自制视频索引，真实课片段行已删）、`samples/local/`（80.8 MB，4 mp4）、教程 md + **教程 PDF（0.5 MB）** + `先看这里.txt`。同目录有 `SHA256SUMS.txt`、`验证记录.txt`（副本 `docs/组员离线包验证记录.txt`）。
- **验证**：`git archive HEAD` 到空目录（195 文件）→ 覆盖离线包（121 文件）→ 独立端口 8001 启动：health 全 ready、`/api/videos` 4 条、`/api/experiments/latest` test_frozen_v1（30 题 / 120 trials）、demo 搜 Early Stopping `ok` 48000ms / OCR 0.521、`/media` Range 206、首页 200；无真实片段；SQLite integrity ok；VALIDATION PASS。随后只在包内补了教程 PDF（数据未变）。
- **公开仓库**：`old-bb/TimeSeek` 已由 private 改为 **public**（2026-12-28 18:4x）；匿名 API/raw 教程/Release 均 200；README §2.3.1、DEPLOY 的 private 描述与离线包尺寸已更新；`docs/组员离线包使用教程.md`、`docs/组员离线包使用教程.pdf`、`docs/组员离线包验证记录.txt` 已入库。


### 2026-12-28 晚：PPT 产品讲解版（17 页）——加厚设计背景/设计思路/产品功能/创新点
- 课程《期末考核说明》每组现场 PRE 共 12 分钟，两名成员（汇报 + 演示）。新 PPT 方案：**PPT 主讲 8 分 30 秒（17 页，含收束）+ 现场演示 3 分钟 = 11 分 30 秒**，留 30 秒转场，正好 12 分钟；逐页用时与 4 个硬计时点见 `docs/PPT_逐页讲稿_17页.md`、`docs/答辩提纲与演示脚本.md`、`docs/演示操作卡.md`。
- 重排为 17 页“像给客户讲产品”：1 封面；2–3 设计背景（一个真实复习瞬间/三重断点 → 三种现有解法各差一块 → 机会：给可核对的证据）；4–5 设计思路（先证据后答案四条原则/设计取舍 → 四步闭环 + 三层架构）；6–10 产品功能（全景三页面 → 视频库 → 工作台四模式 → 证据卡解剖 + 三态 → 实验报告可复算）；11 现场演示（3 min）；12–13 可信度（协议+主结果+oracle/McNemar/分题型 → 真实外测+ASR 消融+自我检查）；14–15 创新点（3 条产品级 + 3 条工程级 + 与 RAG/字幕/向量检索对比）；16 边界与下一步；17 团队与收束。每页含完整客户式讲稿备注。
- 实现：重写 `docs/build_ppt_v2.py`（保留 helpers；旧 14 页脚本/PPT 备份 `_analysis/backup_build_ppt_v2_14页.py`、`backup_项目展示_14页_设计前.pptx`）；PPTX→PDF 17 页逐页渲染检查，修了 3 处（McNemar 大数字重叠、真实外测表下注释压行、收束页大字与“谢谢”重叠）。
- 同步：README、README_提交前必读、演示操作卡、答辩提纲（17 页版，含 12 分钟分配与计时点）、`docs/PPT_逐页讲稿_17页.md`（从备注自动生成）、项目文档附录 B 与团队文档 D 的“14 页→17 页”、组员教程；项目文档重建仍 32 页/42 表/9 图，团队文档重建；源码 ZIP 重建并推 GitHub。
- 说明：17 页只是 PPT 页数，**不是 17 分钟**；建议严格按 8:30 + 3:00 排练，别把“客户讲解”讲成逐页念稿。

- **离线包 20:10 重建**：仅更新教程/PDF 以同步 PPT 17 页产品讲解版（PPT 第 11 页、17 页新版）；模型/数据/样片/索引未变；新 SHA-256 `0e7ed449107f2a2f9cc59439534055259f12c4e4f3976d88bc6e5c33964329fd`（653.8 MB / 122 文件）；`SHA256SUMS.txt`、`验证记录.txt` 与 `docs/组员离线包验证记录.txt` 已更新。


### 2026-12-28 晚：个人贡献说明补真实成果截图
- 个人贡献说明需附成果截图。核对《期末考核说明》附录：“个人贡献说明……成果截图等”，确实要求成果截图/等。原先只在“三、成果文件与截图”列了文件路径，未嵌入图片——已补。
- `docs/build_team_docs.py` 加入 `SHOTS` + `add_figure()`：A 嵌入 2 张（`web/screenshots/real-experiments.png` test_frozen_v1 主表 + `docs/figures_v2/fig5_type_heatmap.png` 分题型热图）；B 1 张（`real-watch-detail.png`：关键帧/OCR 原文/三路分数）；C 1 张（`real-watch-seek.png`：点击后 00:47、seeked 误差 0 ms）；D 1 张（`real-experiments.png`：修复 latest 指针后实验页仍为 test_frozen_v1）。四份均有真实成果截图；每张图下有说明与对应成员工作。
- 重新生成 4 份 docx 并渲染检查：A 3 页（2 图）；B 2 页、C 2 页、D 2 页（D 截图缩至 9.8cm 并合并一条不足，避免第 3 页只剩一行）；A 仍承担最多内容；仍无“贡献度/占比/百分比/多少”类字段，姓名/学号仍占位。
- README_提交前必读已更新为“已嵌入真实成果截图（A 2 张、B/C/D 各 1 张）”，并加核对项；`_analysis/team_{A,B,C,D}_preview.pdf` 已更新；源码 ZIP 重建并推 GitHub。


### 2026-12-29：第三版扩展——配套讲义（视频 → 一本书）+ AI 助教 · 多智能体评议
- **配套讲义**：加入 `app/services/handout.py`（`GET /api/videos/{v}/handout` 与 `/handout/download?format=html|md|docx`）：以课件关键帧（OCR 页）成章，标题取该页首行，每章含时间范围、关键帧、**课件原文（OCR，仅展示层去纯页码/0-1 噪声）**、**老师原话（ASR，按重叠最大归页，保留识别原文）**；不重叠口播入“衔接与补充口播”；课后自测只取本题库中有答案且对应本视频课件页的题（仅题面+时间提示；demo 6 题、主片 12 题，无答案题留给评测）。HTML 自包含 base64 关键帧、内置打印样式（可存 PDF）；Word 嵌图；Markdown 纯文本。**严格抽取、不含生成式改写**；demo 4 章 / 主片 14 章 / 真实课 25 页均可用；接口只读索引与 `frames/` 已登记关键帧、全部转义、中文文件名 RFC 5987。`requirements.txt` 增加 `python-docx==1.2.0`。
- **多智能体评议**：加入 `app/services/assistant.py`（`POST /api/assistant/qa`、`POST /api/assistant/plan`）：5 个**本地规则角色**（检索员 / 课程助教 / 事实核查员 / 学习规划师 / 评议主席），由本地规则驱动、可离线运行。答疑只摘录/引用原文；ok/weak/empty 三态门控；可附 ≤2000 字同学回答，由核查员按原文二元组覆盖、时间/页码引用、证据外术语、未覆盖句作评议（supported/partial/unsupported/unverifiable；启发式非语义评分）。学习计划按章估算分钟、均分 N 天、多出天数变复盘日、每任务带原片时间段+自测、预算不足标 tight 并建议加时；**不是教师官方安排**。
- **前端**：加入 `/handout/:id`（`HandoutView.vue`：书页封面/目录/章节/自测/下载打印）与 `/assistant`（`AssistantView.vue` + `AgentPanel.vue`：「问一句」/「排个计划」，五角色收进折叠面板）；顶栏加入“AI 助教”；工作台与视频卡片加入“配套讲义”入口；`ui-capture.mjs` 扩展为 5 页走查，`real-{handout,assistant-*}.png` 截图；`ui-e2e` real 26/26、mock 28/28 仍通过；typecheck/build 通过；无 console.error。
- **测试/验证**：加入 `tests/test_handout_assistant.py` 4 项（三格式讲义、五角色答疑、同学回答评议与拒答、学习计划覆盖/复盘日），pytest **62 项全过**（`reports/pytest.txt` 重存）；`scripts/check_new_features.py` → `reports/new_features_v1.json`（demo/main 讲义计数、下载大小、QA 三态、同学回答支持/不支持、全库问答、3 天/紧预算计划、浏览器走查摘要）；真实接口实测：demo 讲义 HTML 472 KB / DOCX 298 KB / MD 3.6 KB；主片 14 章/203 条口播、12 道自测、HTML 2.16 MB / DOCX 1.37 MB；全库查“什么是注意力机制？”命中 blind_test 00:04 证据充分；紧预算 1 天×10 分钟 → “时间偏紧 · 建议加时”。
- **文档/PPT**：项目文档 **36 页、44 表、12 图**（加入附录 F 表 43–44、图 10–12；§1 摘要/表 1、表 15/16、§3.1、§6.2 更新）；PPT 17→**18 页**（加入第 11 页“配套讲义 + AI 助教”；后续页与时间重排：PPT 8:30 + 演示 3:00 = 11:30，4 个硬计时点 1:30/3:00/6:05/9:05/11:30）；`docs/PPT_逐页讲稿_18页.md`（旧 17 页文件删除）；`答辩提纲`（18 页、增 5 条功能追问）、`演示操作卡`、`组员离线包使用教程`、README/README_提交前必读/团队文档/四份个人贡献说明（加入功能分工，A 3 页/B/C/D 3 页（A 2 图/B/C/D 各 1 图））、系统运行说明（加入 7.1 使用说明）同步；旧 17 页 PPT/脚本备份 `_analysis/backup_*_17页*`。

- **离线包 17:43 重建**：仅同步最新教程（36 页/44 表/12 图、PPT 18 页、pytest 62 项、加入配套讲义 + AI 助教说明）；模型/数据/样片/索引未变；新 SHA-256 `2339a355d8d384af9873a3d8850c803825a97d638a5d35c381f6ffe6d6b5eb7c`（653.8 MB / 122 文件）；`SHA256SUMS.txt`、`验证记录.txt`、`docs/组员离线包验证记录.txt` 已更新。


### 2026-12-29 晚：配套讲义书页化 + AI 助教视觉与文案调整
- **讲义**：从“灰色卡片罗列”改为**一本书的版式**：封面题签、目录（章号 + 标题 + 点线 + 起始时间）、每章扉页、课件原页图、「课件上写着」去重连句后的原文段落、「老师讲」原话（时间上标）、章末回看、书末“课后自测”与“关于这本讲义”版权页；去掉英文装饰小标题与成排灰框。只做去重、加标点、中西文间距与排版，不改写词句；课后自测只留有答案且对应本页的题（demo 6 / 主片 12），无答案题不放进书里。
- **AI 助教**：动态问候“早上好/下午好/晚上好，今天怎么样？”；只保留「问一句」「排个计划」两个页签；去除“不是让大模型自由发挥…五个角色…”长标题、policy bar、逐条解释与小字；结果优先：一段干净原文 + 3 条出处 + 回看链接；五角色收进“助教团核对过”折叠面板。回答文案改为自然短句，OCR 回答做展示层去重/连句/中西文间距（不改词句），不再把第二段长引用塞进回答，也不显示同窗上下文长段；计划卡片改为“日号 + 章节/分钟 + 任务”，并修正标题换行。
- **测试**：pytest 62 项全过；`reports/new_features_v1.json` 更新（讲义 demo 6 题/主片 12 题；QA 3 条出处；浏览器走查 7 天/3 个自测徽标）；真实 UI e2e 26/26、mock 28/28；typecheck/build 通过；5 个页面走查无 console.error。
- **文档/PPT**：项目文档、答辩提纲、演示操作卡、团队文档、个人贡献说明、PPT 第 11 页与讲稿同步；项目文档仍 36 页 / 44 表 / 12 图，PPT 仍 18 页。

### 2026-12-29 晚（续）：修复讲义/助教“回看不到视频位置”
- **问题**：讲义章末「回到这段原片」只链到 `/watch/{id}`，课后自测“去看看”只带 `?q=`；点开只到工作台顶部，没有定位到对应时间。助教出处与学习计划“回看原片”同理。
- **修复**：`WatchView.vue` 增加 `?t=<毫秒>` 深链（也接受 `46s` / `00:46`），视频与检索结果就绪后自动 `seek` 到目标时间，暂停等待用户播放，并显示“已定位到 讲义位置 / 回答出处 / 学习计划 00:46.0”；目标正好等于当前时间（如 0 秒）时直接完成，避免浏览器不发 `seeked` 导致“定位超时”假警告。
- **链接**：讲义每章“回到这段原片”带该章 `start_ms`（第 3 章 46000 → 00:46）；课后自测“去看看”带时间提示起点并保留检索 query（“Early Stopping” 45000 → 00:45，自动带出 3 张证据卡）；助教出处带 `start_ms`（00:48）；学习计划“回看原片”带第一个学习任务起点（00:00）。
- **验证**：真实浏览器深链检查通过（章末回看 46s、自测 45s + 3 卡、助教出处 48s、计划 0s，均显示定位成功且无页面异常）；真实 UI e2e **26/26**、mock e2e **28/28**；typecheck/build 通过。README、演示操作卡同步补充“点开即定位”的说明与演示口径。

### 2026-12-29 晚（续 2）：把“同学回答”和“课后自测”入口说明白
- **同学回答框**：这是 AI 助教的**可选**“回答评议”功能（不是自测题）：先在「问一句」里提问，再把一份同学的回答贴进去，结果里会多一张卡，对照视频原文说“证据支持 / 部分支持 / 证据不足 / 无法核对”，列出还可补的要点、视频里没出现的词。默认折叠；标题写得更明确：“顺便检查一份同学的回答（可选）”。
- **自测入口**：自测题在**配套讲义书末**（“课后自测”，demo 6 题 / 主片 12 题），不在 AI 助教页。加入：讲义顶部工具栏“课后自测”直达；学习计划结果按钮“做课后自测”；目录“课后自测”和章节目录都走页内平滑滚动。直接打开 `/handout/{id}#selftest` 或 `/handout/{id}#ch3` 也会滚动到目标。
- **修了两个隐蔽问题**：① 原生 `#anchor` 在 SPA 里会被路由滚动重置回顶部，改为 `@click.prevent + scrollIntoView`（同时用 `replaceState` 保留 hash）；② 课件图懒加载后撑高页面，会把已滚到的目标顶歪，给课件图加 16:9 占位，并给章节/自测加 86px `scroll-margin-top`。
- **验证**：浏览器检查通过——直接 `#selftest`、顶部按钮、计划“做课后自测”、计划任务“#ch1”四处都滚到目标（`#selftest` top=86，`#ch1` top=86）；标题显示“顺便检查一份同学的回答（可选）”；截图已重拍。真实 UI e2e 26/26、mock 28/28（核心页面）仍通过；typecheck/build 通过。

### 2026-12-29 深夜：AI 助教采用“知识点闯关”为主（本地规则基础题 + 选做进阶题）
- **交互**：`/assistant` 默认改为学习地图：按讲义章节解锁 → 看本节知识点 → 答 2 道基础题 → 答错先给原文依据、再练一轮 → **一轮全对才过关**并解锁下一章。每章过关后可点“来一道进阶题”；「问一句」「排个计划」收进右上角二级入口，五角色与同学回答评议仍在二级页面/接口中，默认不显示。
- **本地基础题**：加入 `app/services/practice.py` + `GET /api/videos/{id}/practice`。从课件 OCR 行去重抽知识点（最多 4 条/章）；用概念定义匹配、判断（否定/数字/方向改错）、原文识别三种模板生成基础题，题干/选项/答案/依据句/时间范围一并返回；不调用大模型、不引入视频外内容。demo 实测 4 章 / 13 个知识点 / 8 道基础题（主片 14 章）。
- **进阶题**：`POST /api/videos/{id}/practice/extension` 基于本章知识点出 1 道四选一应用题并逐字引用一条知识点；服务端校验题面/选项/答案/依据，只把匹配的原文句作为依据；不计入过关。
- **前端**：加入 `web/src/components/PracticePanel.vue`（学习地图、章节知识点、基础题、答错依据、整轮重练、过关解锁、进阶题、本地进度 `localStorage`）；`AssistantView.vue` 默认闯关，右上角保留二级入口；`ui-capture.mjs` 增加闯关地图/题目截图，并仍走查二级 QA/计划；`real-assistant*.png` 重拍。
- **验证**：浏览器完整流程通过（答错→依据→再试；未全对不保存进度；再练一轮全对→过关→解锁下一章；过关后进阶题生成并带原文依据）；真实 UI e2e 26/26、mock 28/28；typecheck/build 通过；5 页走查无 console.error；pytest 仍 **62 项全过**；`reports/new_features_v1.json` 增加 `practice_demo`（4 章/13 知识点/8 基础题）与 `practice_extension_demo`（带 basis）。
- **文档/PPT**：项目文档附录 F.2 重写为“知识点闯关、可选进阶与五角色评议”，图 11/12 换为闯关地图/基础题；仍 **36 页 / 44 表 / 12 图**；PPT 第 11 页右卡改为“AI 助教·知识点闯关”，仍 18 页、主讲 8:30 + 演示 3:00；README、演示操作卡、答辩提纲、提交前必读同步；团队/个人文档保留五角色/同学回答的历史描述，默认入口以新 README 为准。

### 2026-12-29 晚：落地页首屏文案调整：品牌名 + 一句说明
- 首屏改为大标题“TimeSeek”+ 一句说明；旧文案为“把长视频，变成可以回看的证据”+“上传一段本地教学视频，问一句你记得的话——定位到第几分钟、原话与课件原文，点开证据回到原片。”
- 现改为：**大标题“TimeSeek”**；下面一句“上传一段教学视频，复习时不用记时间、也不用拖进度条：问一句你记得的话，就能找到老师讲过的原话、课件上的字，回到那一段原片。”标题放大到 48–88px 的衬线字，说明在冒号处断行；删掉“变成可以回看的证据”这类口号。
- 重拍 `real-library*.png`；项目文档图 4 与 PPT 第 6 页视频库截图同步；报告仍 36 页 / 44 表 / 12 图，PPT 仍 18 页；typecheck/build、ui-capture 走查、真实 e2e 26/26、mock 28/28 通过。

### 2026-12-29 深夜（续）：AI 助教选做进阶题接入外接 DeepSeek API
- **接入**：选做进阶题通过外接 DeepSeek API 生成，API Key 保存在本地 `.env`。改动前检查 GitHub：Kcc44 已开 PR #1（外测 MRR 边界修正），尚未合入 `main`；未触碰/覆盖该 PR。
- **配置**：`app/config.py` 的 `ExtensionSettings` 改为 `provider=openai_compatible`、`base_url=https://api.deepseek.com`、`model=deepseek-chat`、`api_key_env=TIMESEEK_LLM_API_KEY`、`max_tokens=1800`、`timeout_s=120`；`config.json` 同步，**不存 Key**。加入 `.env.example` 模板；`.env` 已加入 `.gitignore`，源码 ZIP 不收录；`load_settings` 启动时读取 `.env`（不覆盖已有环境变量）。支持 `TIMESEEK_LLM_ENABLED / PROVIDER / BASE_URL / MODEL / API_KEY / TIMEOUT_S / MAX_TOKENS` 覆盖。
- **调用**：`app/services/practice.py` 使用 OpenAI 兼容的 `_call_llm`（`POST {base_url}/chat/completions`、Bearer 鉴权、`response_format=json_object`）。保留缓存与一次重试；加入 401/403、429、5xx、超时、断网、空返回（含推理模型 `finish_reason=length`）等可读错误；缺 Key 时 `extension.configured=false`，前端禁用进阶题按钮并提示，基础闯关不受影响。
- **输出质量**：生成约束为“不要自拟多轮数值序列”、选项只写结论、核对答案与解析；`_parse_extension` 拒绝选项含问号或「不，」「其实」等自我更正、题干内嵌选项、依据不匹配、布尔答案等情况。4 章 demo 实测 **deepseek-chat**（服务端实际返回 `deepseek-flash`）每次约 **1–2 秒**，题干、选项、答案、basis 均正常；`deepseek-v4-pro` 需更大 token 预算且约 15–30 秒，未设为默认，只保留配置切换。
- **测试**：加入 `tests/test_practice_extension.py` 5 项（默认配置与 `.env` 读取、外部调用与缓存、OpenAI 兼容请求与 401 映射、缺 Key 不联网、解析校验），**不访问真实网络**；pytest 由 62 增至 **67 项全过**；真实 API 端到端与浏览器完整闯关流程通过（答错→依据→再练→过关→进阶题）。
- **前端/文档**：`PracticePanel.vue` 文案改为“外接 API / AI 正在出题…”并处理未配置状态；README、运行说明、演示操作卡、答辩提纲、离线包教程、项目文档、PPT 第 11 页与相关边界页同步；报告仍 **36 页 / 44 表 / 12 图**，PPT 仍 **18 页**；真实 UI e2e **26/26**、mock **28/28**，ui-capture 走查无 console.error。
- **隐私边界**：只有选做进阶题会调用外接 API，且只发送本章知识点文本（课件 OCR），不发视频/音频；不配 Key 或断网时基础题、讲义、问一句、计划仍可离线使用；现场演示可直接跳过进阶题。

### 2026-12-29 深夜（续 2）：复核并合入 Kcc44 的 PR #1、PR #2（测试/指标与学习计划修复）
- **GitHub**：推送前检查发现 Kcc44 又开了 PR #2；两个 PR 都基于 `76f7546`，均已复核并合入当前 `main`：
  - **PR #1 → merge `74acdbc`**：外测补充统计改为主评测同一套左闭右开 `in_intervals` / `distance_to_intervals`；真实外测 keyword MRR@3 0.500→**0.389**、ocr 0.667→**0.648**，补回 rx14/rx18 两条右端点错例。`scripts.extra_stats` 重新生成后与 PR 文件 SHA-256 完全一致；冻结 test 的 `extra_stats.json` 无变化。
  - **PR #2 → merge `34c3e5d`**：学习计划自测题优先按标注页归章（缺失时按重叠最长，边界不重复）；预算改按最忙的一天判断；复盘时长计入总用时，摘要直接指出超时日期与分钟数。
- **独立验证**：4 段自制视频 × 9 种天数 × 8 种每日分钟数 = **288 组**；42 道自测题归章 0 不一致，预算/裁决、总用时、复盘日与天数不变量 0 错误。90 秒样片 7 天×30 分钟 → 4 学习日各 3 分钟 + 3 复盘日各 10 分钟、共 42 分钟；主片 3 天×30 分钟 → 29/33/25 分钟，第 2 天超 3 分钟，正确判为“时间偏紧”。
- **测试**：pytest 由 67 增至 **74 项全过**（加入 `tests/test_extra_stats.py` 4 项；`tests/test_handout_assistant.py` 由 4 增至 7 项）。`reports/pytest.txt` 重存；`reports/new_features_v1.json` 按修正后的计划逻辑刷新。
- **文档/数据**：真实外测表与正文的 MRR@3 更新（keyword 0.389、ocr 0.648、asr 0.657、fusion 0.880）；README、项目文档（仍 36 页 / 44 表 / 12 图，测试表与验证段落更新为 74 项）、系统运行说明（仍 8 页，含外接 API 配置与故障排查）、答辩提纲、组员离线包教程及 PDF、提交前必读、团队/个人文档同步；源码 ZIP 含 `tests/test_extra_stats.py`，共 226 个文件。

### 2026-12-29 深夜（续 3）：把功能补进项目文档正文与 PPT
- **报告**：在功能说明中设 **3.5 节「学习功能：配套讲义与 AI 助教」**，系统说明配套讲义、知识点闯关、外接 DeepSeek API 进阶题（`.env` 密钥 / 校验 / 错误与离线边界 / 仅发送本章知识点文本）、问一句与学习计划（自测按标注页归章、最忙一天判预算、复盘计入总用时、288 组组合验证）；原 3.5/3.6 顺序后移为 3.6/3.7 并同步交叉引用。仍 44 表 / 12 图，页数增至 **37 页**。
- **PPT**：保留 18 页主讲（8:30 + 演示 3:00）节奏不变，末尾设 **第 19 页备查**“AI 助教：本地出题、外接 API、按天排计划”，三列拆解知识点闯关 / 外接 API 进阶 / 学习计划，并标注 74 项测试与统计边界修正；页脚总页数改为 `/19`。第 11 页总览、第 12 页演示等原页码不变。
- **配套**：逐页讲稿由 18 页版更新为 `docs/PPT_逐页讲稿_19页.md`（第 19 页备查 0:00、不计时），删除旧 18 页讲稿；README、答辩提纲、演示操作卡、组员离线包教程及 PDF、提交前必读、团队/个人文档全部同步“37 页 / 19 页（18+1）/ 附录 D–F 第 30–37 页”的新定位。
- **验证**：pytest 仍 74 项全过；本次未改业务代码，真实 UI e2e 26/26、mock 28/28 复核通过；报告 37 页 / 44 表 / 12 图，PPT 19 页，源码 ZIP 保持 226 个文件（删旧讲稿、增新讲稿）。

### 2026-12-30 凌晨：正式文档、PPT 与配套说明的措辞统一
- 正式文档和 PPT 去掉更新提示语与过程性表述：项目文档的标题、表格行、正文、附录与验证段落改为当前功能与技术描述，3.5 节标题为“学习功能：配套讲义与 AI 助教”；PPT 第 11 页为“03 产品功能 · 学习”，第 19 页为“备查 AI 助教 · 功能详解”；讲稿与备注同步。主答辩仍 18 页 8:30 + 演示 3:00，第 19 页备查不计时。
- 同步统一 README、README_提交前必读、答辩提纲、演示操作卡、组员离线包教程/PDF、团队与个人文档的表述；生成的项目文档、PPT、讲稿与团队文档不再包含更新提示语或迁移过程说明。PPT 19 页、74 项 pytest 结果不变，源包重新打包。

### 2026-12-30 凌晨：项目文档与答辩PPT整体重写
- **项目文档**：按研究论文结构重写为摘要/Abstract、引言、相关工作、系统总体设计、关键方法、系统实现、实验与结果、讨论、结论、参考文献与附录A–B；**34页、34表、12图**，TOC页码按原生Word实际分页校准。配套讲义、知识点闯关与学习计划写入摘要、方法、实验、讨论（主要创新）与结论主线，不再作为附属章节；学习功能单列验证，并明确未做学习者成绩对照实验。表7/9/11、图5/6/8等直接呈现学习功能规则、界面与训练计划。
- **答辩PPT**：整体改写为**19页=17页主讲+2页备查**，短标题、大字号、真实截图与数据图；学习功能主线（页8–10）与学习功能验证（页11）进入主讲；页1–16约8分15秒，随后现场演示3分钟，演示后页17收束15秒；页18–19为技术实现与失败样例备查。经原生PowerPoint导出并逐页检查遮挡、裁切与间距；界面按钮/提示统一为“进阶题”，重建前端dist。
- **配套材料**：重写19页逐页讲稿、答辩提纲与演示操作卡；同步README、提交前必读、系统运行说明、团队与个人文档、离线教程及PDF、前端README；所有交付Word关闭中西文自动间距并去除汉字与数字/字母间空格；报告目录页码、PPT页数与讲稿时间互相校验。pytest **74项通过**（`reports/pytest.txt`）；ZIP重建为**252个文件 / 约85.0MB**，不含`.env`、模型权重与真实公开课；生成新的报告/PPT预览PDF用于检查。

### 2026-12-30 凌晨：答辩PPT视觉升级
- **版式与字体**：19页改为深墨与暖纸交替的编辑式版式；封面与页面大标语用思源宋体Heavy，页标题与正文用Noto Sans SC，数据用较大字号；保留短标题、留白与页脚页码，标题、页序、备注与时间均未变（仍为17页主讲+2页备查）。封面标题拆为“TimeSeek / 知识时光机”两行。
- **配图**：`docs/make_deck_assets_v4.py`生成demo语音波形（00:42–00:54窗口）、四模式检索对照图、讲义封面与关键界面裁切；页面使用真实界面截图、课件页与公开课视频帧、波形、命中率图与四模式对照。学习功能三页（讲义、闯关、学习计划）与验证页均配真实界面。
- **质量检查**：用原生PowerPoint导出PDF并逐页检查；修正封面标题换行、第3页中段留白、第5页口径表述、第11/13/15页断行、第18页正文越界等问题；导出后复核页数、页序与备注；讲稿由`docs/make_ppt_script_v3.py`重新生成。
- **交付与验证**：讲稿19页标题、页序、备注与时间表保持一致（仍为8:15+3:00+0:15）；并入远端Kcc44的三个修复提交（进阶题多轮计算题拒绝、返回模型元数据、导航后迟到回复忽略、HTTP-only报告不冒充实测）后，`pytest` **81项通过**（`reports/pytest.txt`重存）；`docs/build_submission.py`跳过Office临时锁文件，源码ZIP重建为**272个文件 / 约88.6MB**，不含`.env`与模型权重；PPT预览PDF（19页）由原生PowerPoint导出。

### 2026-12-30：对照《期末考核说明》复核项目文档与系统运行说明
- **项目文档**：将第3章3.1节标题明确为“需求分析与设计目标”，目录与正文同步，页码保持7；逐项复核项目背景、需求分析、系统架构、技术方案、功能实现、测试结果、总结与不足均有对应章节；仍为34页、34表、12图、81项测试。
- **系统运行说明**：版本日期更新为2026-12-30；安装步骤改为通用的`py -3.12 -m venv`、`requirements.txt`与标准`npm ci / run build`命令并保留本机路径说明；补充一键启动与首次约20–30秒等待提示、浏览器空白排查行，以及源码ZIP解压后空库的导入说明；明确配套讲义与AI助教主体功能、进阶题为可选，仍为8页。
- **版式清理**：统一排版脚本清除Word文档中残留的Markdown反引号与星号，四份个人贡献说明与分工表页数不变；源码ZIP与GitHub快照重新生成。

### 2026-12-30：明确侯烁的配套讲义与“排个计划”贡献
- 按项目组确认，侯烁除总体方案、检索与评测外，负责**配套讲义功能**与 AI 助教“排个计划”功能的实现：`app/services/handout.py`（按课件页成章、HTML / Word / Markdown 三种导出）与 `app/services/assistant.py`（按天分配章节、按最忙一天检查预算、复盘计入总时长、`POST /api/assistant/plan` 接口与五角色规则评议）；李新宇保留配套讲义与AI助教前端页面实现表述。
- 同步更新侯烁个人贡献说明、小组任务分工表（A行任务、预期交付物与实际完成）、项目文档§5.5表19与答辩PPT第17页团队分工、备注及答辩提纲Q32；表19内容增加后§6起始页由第22页移至第23页，已同步`docs/toc_pages_v3.json`并复核报告仍34页、目录页码一致。

### 2026-12-31：采用40页升级版并统一组员信息
- **项目文档**：采用项目组提供的40页升级版作为正式项目文档，补入11张新图与14个编号公式（共23图、34个内容表，Word统计48个表格含14个公式排版块）；封面与团队表填入07组、侯烁（组长/项目负责人）、单议、李新宇、杨子谦及学号（20247209/20247204/20247307/20247125）；修正后端6,102行、前端16,362行；修正图4显示区间与索引首见区间、图9题注、图10样片标注说明、4.2首条锚点表述、附录A.2的`app/db.py`与构建脚本、7.3真实外测18道正例口径；自动目录49条在Word中更新并逐条核对，导出40页PDF复核，清除汉字与数字/字母间空格。
- **PPT**：采用新19页演示文稿，填入演示人侯烁，备注讲者统一为侯烁；保留“学习流程/学习支持”、6,102/16,362与最新团队分工；`docs/ppt_notes_v4.json`、`docs/build_ppt_v3.py`与`docs/PPT_逐页讲稿_19页.md`同步，重新导出并逐页检查。
- **运行说明与团队材料**：系统运行说明更新为2026-12-31/07组/成员，清理6.1重复表述与断网演练口径，仍8页；分工表填入全员姓名学号并更新A行40页、23图、14公式与C行交付物，仍2页；四份个人贡献说明改用07组与姓名+学号，李新宇的说明按新版重写（3页，含真实工作台截图），A/B/D页数仍为3/2/2，页眉页脚统一。
- **打包**：源码ZIP与GitHub快照重建，提交目录只保留正式文件；`.env`未进入源码包；pytest 81项通过。

### 2027-01-01：去掉封面与团队材料中重复的成员名单
- **PPT**：第1页只保留“07组　侯烁（组长） / 单议 / 李新宇 / 杨子谦”一行，删除重复的“组长：侯烁　组员：单议、李新宇、杨子谦”；第17页团队分工页与第16页演示人不变。
- **项目文档**：封面保留“07组”、组长行（侯烁20247209）与组员行（单议20247204 / 李新宇20247307 / 杨子谦20247125），删除重复的姓名行；5.5节导语不再提前列出四名成员，表注不再重复“侯烁为组长”，成员与角色只保留在表19中。仍40页，目录49条页码保持正确。
- **分工表与贡献说明**：分工表删除标题下的“组长：侯烁”与表前重复名单，姓名、角色只保留在表格中；四份个人贡献说明页眉改为“个人贡献说明”，姓名只保留在个人信息行。分工表仍2页，贡献说明仍为3/2/3/2页；源码ZIP、GitHub快照与提交文件夹同步更新。

### 2027-01-01：项目文档第一页加入国际关系学院校徽
- **范围**：只修改40页项目文档第一页（封面），PPT、系统运行说明、分工表与四份个人贡献说明均未改动。
- **设计**：在“《深度学习实践》期末项目”上方居中放置国际关系学院官方标识（校徽+中文校名+英文校名），校徽保留官方蓝色，校名与英文采用与报告正文一致的墨色；宽8.0cm，正文仍为“07组 / 组长：侯烁20247209 / 组员：单议20247204 / 李新宇20247307 / 杨子谦20247125 / 2026年12月”。
- **校验**：项目文档仍40页，目录49条页码0错；内嵌图片由23增至24（23张内容图+1张封面校徽）。源码ZIP、GitHub快照与提交文件夹同步更新。
