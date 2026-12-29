# TimeSeek 知识时光机

**《基于多模态语义融合的长视频知识定位与智能追溯系统》**

> 学习者只记得“训练集表现越来越好，换一批数据反而变差”，却忘了术语和时间。
> 输入这句话，TimeSeek 在本地教学视频里找到候选片段，给出**讲解原句 + 课件画面 + 关键帧 + 时间**，
> 点击即可回到原视频核对；还提供四模式对照实验，回答“画面信息到底有没有用”。

本项目是《深度学习实践》期末考核的小组项目实现：**本地视频库 + 语音转写 + 关键帧 OCR + BGE 语义向量检索 + 证据回放 + 可复算的实验页**。核心检索、转写、OCR、讲义、基础题、问一句和排计划都在本机完成，断网可演示；只有 AI 助教过关后的**选做拓展题**接入外接大模型 API（默认 DeepSeek，需联网，API Key 只放本地 `.env`）。

> **想让别人也能打开网页 / 传到 GitHub / 数据不放在本地？** 见 [`DEPLOY.md`](DEPLOY.md)：同一 Wi‑Fi 局域网访问、Cloudflare Tunnel 临时公网、云服务器长期部署（数据搬到服务器）、GitHub 推送步骤与 `.gitignore`（模型/运行索引/大 ZIP 不进 Git）。
>
> **前端视觉（2026-12-27 升级）**：暖纸 / 墨色 / 朱砂的编辑式界面；标题用思源宋体 Heavy，正文 Noto Sans SC（均为本机字体、离线可用）；去掉眉标、编号与英文小标签等模板化小字；实验页的配置快照/校准记录改为折叠。按钮「检索证据 / 跳到证据 / 查看详情与关键帧」分别改为「检索 / 回到原片 / 详情与关键帧」；新截图见 `web/screenshots/real-*.png`。
>
> **项目文档重写（2026-12-27 晚）**：按用户提供的《设计方案_学情诊断与个性化学习智能体.pdf》的写法与版式，重写为黑白学术报告。
>
> **第二版增补（2026-12-28）**：新增 **补充统计**（MRR@3、oracle 上界、McNemar 配对检验、ok 精度、错题距离）、**真实素材外测 `real_ext_v1`**（李宏毅 CNN 10 分钟节选 24 题：fusion Hit@1 83.3% / Hit@3 94.4%、无答案误报 0/6 — 另账，不计入主指标）、**Whisper 领域提示 dev 消融**（baseline / initial_prompt / hotwords；hotwords CER 5.5%→19.7% 不采用）、四人分工与四份个人贡献说明、18 页产品讲解 PPT（当时版本；PPT 8 分 30 秒 + 演示 3 分钟）、`启动演示.bat`/演示操作卡/备用回放；并修复 `latest_experiment` 只按时间取最新目录导致 `/experiments` 被外测顶替的问题（现在优先 latest.json 指针）。当时文档为 **36 页、44 表、12 图**（附录 A–F）；旧版 22 页文档与旧 15 / 14 / 17 页 PPT 已备份到 `_analysis/`。
>
> **第三版扩展（2026-12-29）**：新增 **配套讲义**（`/handout/:id`：把长视频按 OCR 课件页编排成一本可下载的书——HTML 自包含可打印 PDF / Word / Markdown；严格只用 OCR 原文 + ASR 原话，不含生成式改写）与 **AI 助教 · 多智能体评议**（`/assistant`：5 个本地规则角色——检索员 / 课程助教 / 事实核查员 / 学习规划师 / 评议主席；答疑评议、同学回答评议、N 天学习计划；不接外部大模型、无证据拒答）。新增 4 个扩展接口（`GET /api/videos/{id}/handout`、`GET .../handout/download?format=html|md|docx`、`POST /api/assistant/qa`、`POST /api/assistant/plan`）、2 个页面和 4 项 pytest（合计 **62 项**）；文档新增附录 F（表 43–44、图 10–12）。验证记录：`reports/new_features_v1.json`（`python -m scripts.check_new_features` 生成）、`web/screenshots/real-handout*.png` / `real-assistant-*.png`；新增 4 项测试见 `tests/test_handout_assistant.py`；完整讲稿 `docs/PPT_逐页讲稿_19页.md`。
>
> **第四版增补（2026-12-29 晚）**：AI 助教改为 **知识点闯关为主**（`/assistant`）：按讲义章节解锁，先看「这一节的知识点」，再做 2 道基础题；**一次全对才过关并解锁下一章**，答错先看原文依据再练一轮。基础题由本地规则从课件原文生成；每章过关后可做 1 道选做的 **「拓展题」**，由**外接大模型 API（DeepSeek，OpenAI 兼容）**根据本章知识点生成并标注原文依据；**2026-12-29 深夜已从本机 Ollama 切换为外接 API**，密钥只保存在本地 `.env`，不进仓库与源码包。「问一句」「排个计划」收进页面右上角二级入口；五个本地角色与同学回答评议仍在二级页面与接口中。新增 2 个接口（`GET /api/videos/{id}/practice`、`POST /api/videos/{id}/practice/extension`）；配置见 §2.2.1。新增 `tests/test_practice_extension.py` 5 项测试：外部调用、`.env` 读取、缺失 Key 不联网、鉴权报错与选项校验。
>
> **第五版增补（2026-12-29 深夜）**：已复核并合入 **Kcc44** 的两个 PR。PR #1 修正外测补充统计的区间边界（左闭右开）：真实外测 keyword MRR@3 由 0.500 改为 **0.389**、ocr 由 0.667 改为 **0.648**，补回 rx14/rx18 两条边界错例。PR #2 修正学习计划：自测题优先按标注页归章、预算按最忙的一天判断、复盘时长计入总用时。新增 `tests/test_extra_stats.py` 4 项，`tests/test_handout_assistant.py` 增至 7 项（+3），pytest 合计 **74 项全部通过**；真实外测 fusion 指标不变。
>
> **第六版增补（2026-12-29 深夜）**：把新功能写进正文与 PPT——项目文档新增 **3.5 节「新增学习功能：配套讲义与 AI 助教」**（原 3.5/3.6 顺序后移为 3.6/3.7），详细说明知识点闯关、外接 DeepSeek API 拓展题、密钥/隐私、学习计划改进与 288 组组合验证；文档现为 **37 页、44 表、12 图**。PPT 末尾新增第 **19 页备查**（三列：知识点闯关 / 外接 API / 学习计划），仍为 **18 页主讲 + 1 页备查**，主讲 8 分 30 秒 + 演示 3 分钟不变；逐页讲稿更新为 `docs/PPT_逐页讲稿_19页.md`。

| 真实入口 | 说明 |
| --- | --- |
| `http://127.0.0.1:8000/` | 视频库（上传 / 任务状态 / 打开工作台） |
| `http://127.0.0.1:8000/watch/{video_id}` | 证据工作台（播放器 + 检索 + 证据卡 + 字幕/关键帧） |
| `http://127.0.0.1:8000/experiments` | 实验报告（四模式 × 分题型指标 + 逐题明细） |
| `http://127.0.0.1:8000/docs` | FastAPI 自动接口文档 |

---

## 1. 目前做到什么程度（如实说明）

- ✅ 端到端真实链路已跑通：MP4 上传 → PyAV 探测 → faster-whisper 中文转写 → 抽帧/判页/RapidOCR → 时间窗对齐 → BGE 向量 → 四模式检索 → 证据卡 → 播放器跳转 → 重启复用。
- ✅ 真实样片：4 段**自制课件 + edge-tts 合成语音**的教学视频（90 秒 demo、12.6 分钟主片、8.9 分钟盲测片、40 秒上传演示片）。**不是真实课堂录像**，文档与界面都明确标注。GitHub 仓库为控制体积不把 mp4 放进 Git：请到 [Releases → v1.0-samples](https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples) 下载 4 个 mp4 放到 `samples/local/`（或运行 `_work/media/build_samples.py` 重建）；课程提交 ZIP 里已含样片。
- ✅ 54 道人工标注题（dev 24 + test 30），已跑通 dev 阈值校准 + 冻结 test 评测，真实结果见 [`reports/`](reports/) 与项目文档。
- ✅ 自动化测试 **74 项全部通过**（含配套讲义/多智能体/学习计划 7 项、补充统计边界 4 项、外接 API 拓展题 5 项：默认配置与 `.env` 读取、外部调用与缓存、OpenAI 兼容请求与鉴权报错、缺失 Key 不联网、选项自纠错/依据校验；另有排序参考夹具 10/10、T01–T06、API/媒体 Range/上传去重/评测指标/校准等）；`scripts/e2e_check.py` 真实 HTTP 上传→解析→检索→重启复用 **26/26 通过**；`scripts/doctor --offline` 8/8 通过。
- ✅ 冻结测试（`reports/test_frozen_v1/`，24 正例 + 6 无答案）：**fusion Hit@1 83.3%、Hit@3 100%、MRR@3 0.910**，ocr 79.2%/95.8%，keyword 75.0%/95.8%，asr 70.8%/87.5%；四模式无答案误报 0/6；fusion 正例拒答 1/24、延迟中位 37ms/P95 40.6ms。仅画面题 asr 16.7% → ocr 100%；改述题 ocr 83.3% > fusion 66.7%（融合并非每题最好）。补充统计：oracle asr∨ocr 24/24 vs fusion 20/24；McNemar 对 keyword/asr/ocr 的 p=.625/.375/1.000（不显著）。完整表格见 `交付材料/XX组_TimeSeek知识时光机_项目文档.docx` 与 `/experiments`。
- ✅ **真实素材外测**（`reports/real_ext_v1/`，李宏毅 CNN 10 分钟节选，24 题 = 18 正例 + 6 无答案；项目组事后标注、非独立盲标）：**fusion Hit@1 83.3% / Hit@3 94.4%、MRR@3 .880、无答案误报 0/6**；keyword 33.3/44.4（MRR .389）、asr 61.1/72.2（.657）、ocr 55.6/77.8（.648），区间按左闭右开；另账、不参与调参、不覆盖 `test_frozen_v1`（`--no-latest`）。
- ✅ **Whisper 领域提示 dev 消融**（`reports/asr_prompt_ablation/`）：baseline CER 5.5% / asr Hit@1 61.1% / fusion 83.3%；initial_prompt 6.3% / 72.2% / 83.3%；hotwords 19.7% / 66.7% / 88.9%——hotwords 的 fusion 略高但转写退化，**不采用、不改主配置**。
- ✅ 文档：设计评审、项目文档（**37 页、44 表、12 图**，六章 + 附录 A–F；新增 3.5 节；源 `docs/build_report_v2.py`）、系统运行说明（8 页，含外接 API 配置与故障排查）、**19 页新版产品讲解 PPT（18 页主讲 + 1 页备查）**（`docs/build_ppt_v2.py`；第 11 页配套讲义 + AI 助教总览，第 19 页备查详解；主讲 8 分 30 秒 + 演示 3 分钟；逐页讲稿见 `docs/PPT_逐页讲稿_19页.md`）、**四成员分工表与四份个人贡献说明**（`docs/build_team_docs.py`；成员A 为组长/项目负责人，A–D 为占位姓名，待补真实姓名/学号）、`docs/答辩提纲与演示脚本.md`、`docs/演示操作卡.md`、`docs/演示备用_截图回放.mp4`。四份个人贡献说明已嵌入真实成果截图（A 2 张、B/C/D 各 1 张）；截图均来自 `web/screenshots/` 与 `docs/figures_v2/`。新增 `web/src/views/{HandoutView,AssistantView}.vue`、`web/src/components/{AgentPanel,PracticePanel}.vue`、`tests/test_handout_assistant.py`、`tests/test_extra_stats.py`、`tests/test_practice_extension.py`；新页面截图见 `web/screenshots/real-handout*.png`、`real-assistant-*.png`。
- ⚠️ **未验证/已知边界**：受控样片仍为干净白底课件+合成语音；真实素材外测只有一段 10 分钟公开课、24 题，项目组事后标注、非独立盲标，阈值沿用合成 dev，只作外部抽测；样本量小（dev 24 / test 30 / 外测 18 正例），结论只作趋势参考；未重训/未微调模型；未实现生成式问答、章节、笔记等 P1。详见项目文档 §4.9。

---

## 2. 快速开始

### 2.1 环境

- 已验证：Windows 11、Python 3.12.9、Node 24.21、RTX 4060 Laptop 8GB（**默认流水线仍用 CPU**，CUDA 非必需）、16GB 内存。
- 依赖见 [`requirements.txt`](requirements.txt)（直接依赖，带版本）与 [`requirements-lock.txt`](requirements-lock.txt)（本机 105 个包的完整快照）。
- **注意（本机踩坑）**：如果工程路径含中文，`python -m venv .venv` 可能卡在 `ensurepip`。本项目把 venv 建在纯英文路径 `D:\TimeSeek_venv`。若你的工程路径全是英文，也可以在工程内建 `.venv` 并按下面把 `$vpy` 换掉。

```powershell
# 1) 独立虚拟环境（不要污染全局 Python）
E:\python\python.exe -m venv --system-site-packages D:\TimeSeek_venv

# 2) 安装依赖（本机 PyPI 下载慢/会卡；用阿里云镜像）
$vpy = "D:\TimeSeek_venv\Scripts\python.exe"
& $vpy -m pip install -i https://mirrors.aliyun.com/pypi/simple/ fastapi uvicorn python-multipart av faster-whisper pytest httpx
& $vpy -m pip install -i https://mirrors.aliyun.com/pypi/simple/ sentence-transformers rapidocr-onnxruntime==1.4.4 onnxruntime opencv-python
# 首次准备样片/文档时才需要：imageio-ffmpeg edge-tts python-docx python-pptx
# torch / torchvision 需按你的机器提前装好（本机为 torch 2.11.0+cu130）；CPU 推理即可
```

> 本次实际使用的 venv 位于 `D:\TimeSeek_venv`（由本机 `E:\python` 继承 torch/numpy/opencv 等，再把上面依赖装进 venv）。`requirements-lock.txt` 里 `torch @ https://mirror.sjtu.edu.cn/...` 是本机当时来源记录，不是硬性要求。

Node 前端依赖：本机 npmjs 不通，用 npmmirror：

```powershell
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' --prefix web config set registry https://registry.npmmirror.com
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' --prefix web ci
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' --prefix web run build
# 也可以直接用仓库里已构建好的 web/dist（FastAPI 会托管）
```

### 2.2 准备模型（首次联网一次，之后离线）

```powershell
Set-Location <本工程目录>   # 例：D:\深度学习实践期末\TimeSeek
& $vpy -m scripts.prepare_models --root models --endpoint https://hf-mirror.com
& $vpy -m scripts.doctor --offline
```

- 本机实测：HuggingFace 直连超时，`https://hf-mirror.com` 可用；PyPI 直连慢，用阿里云镜像。
- 模型与**实际下载修订号**（记录在 [`models/models.json`](models/models.json)）：
  - ASR：`Systran/faster-whisper-small` @ `536b0662742c02347bc0e980a01041f333bce120`（约 486 MB）
  - 向量：`BAAI/bge-small-zh-v1.5` @ `7999e1d3359715c523056ef9478215996d62a620`（约 96 MB，512 维）
  - OCR：`rapidocr-onnxruntime==1.4.4` 自带 PP-OCR 模型（包内，无额外下载）
- 核心检索**不联网**：`config.json` 默认 `offline: true`，三个本地模型只从 `models/` 目录加载；缺失时启动/检索给出 `MODEL_NOT_READY` 与修复命令。`models/` 权重不进源码 ZIP，按 `models/models.json` 的仓库+修订号用脚本重建即可。只有可选拓展题在配置 API Key 后访问外接 API。

### 2.2.1 配置外接大模型 API（只影响 AI 助教·拓展题）

1. 复制 [`.env.example`](.env.example) 为项目根目录的 `.env`，填入自己的 Key：

```powershell
Copy-Item .env.example .env
# 编辑 .env：TIMESEEK_LLM_API_KEY=你的Key；其余默认即可
```

   默认配置（`config.json` 的 `extension`）：`provider=openai_compatible`、`base_url=https://api.deepseek.com`、`model=deepseek-chat`、`api_key_env=TIMESEEK_LLM_API_KEY`、`max_tokens=1800`、`timeout_s=120`。

2. `.env` 已被 `.gitignore` 忽略，源码 ZIP 也不收录；**不要把 Key 写进 `config.json`、README 或提交记录**。启动时读取 `.env`，已存在的系统环境变量优先；也可以用 `TIMESEEK_LLM_MODEL` / `TIMESEEK_LLM_BASE_URL` / `TIMESEEK_LLM_TIMEOUT_S` / `TIMESEEK_LLM_MAX_TOKENS` / `TIMESEEK_LLM_ENABLED` 覆盖。改完需重启后端。
3. 调用 OpenAI 兼容的 `POST {base_url}/chat/completions`，服务端校验选项、答案、依据与 JSON；选项里出现问号或「不，」等自我更正会被判为不合格并重试。密钥错误（401/403）、额度/频率（429）、超时或断网都会给出可读提示；**没配置 Key 或断网只影响拓展题**，基础闯关、讲义、问一句、排计划照常离线可用。
4. 换模型/供应商：保持 OpenAI 兼容接口，改 `TIMESEEK_LLM_BASE_URL` 与 `TIMESEEK_LLM_MODEL` 即可（`deepseek-chat` 默认约 1–2 秒；推理型模型更慢，需要相应调大 `TIMESEEK_LLM_MAX_TOKENS`）。
5. **外发范围**：点“来一道拓展题”只会把本章知识点文本（来自课件 OCR）发给所配置的服务商，不发送视频、音频或整门课程；如不希望外发，不配置 Key 即可，核心功能仍可离线使用。

### 2.3 启动

```powershell
Set-Location <本工程目录>
$vpy = "D:\TimeSeek_venv\Scripts\python.exe"
& $vpy -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# 打开 http://127.0.0.1:8000   （前端 dist 已构建；/docs 为接口文档）
```

首次请求语义检索时若模型尚未预热，约需数秒加载 BGE；服务启动后会在后台预热（日志 `embedding model warmed up`），之后 fusion 检索约 30–100 ms。

### 2.3.1 组员从 GitHub 克隆后怎么跑（2026-12-28）

**先说结论：`git clone` 后不能“一键直接看到 demo 视频”**——仓库已包含**构建好的前端 `web/dist`**、全部前后端源码、题库、报告与文档，但**故意不包含**三类大文件：Python 运行环境/依赖、模型权重（约 580 MB）、运行期索引与样片（`data/timeseek.db`、`data/videos/`、`samples/local/*.mp4`）。**仓库已于 2026-12-28 设为 public**：直接 `git clone https://github.com/old-bb/TimeSeek.git` 即可，无需 collaborator。组长另有一份 **组员离线包**（`models + data + samples`，约 650 MB，由组长发送，不在 GitHub 仓库里）——见 **`docs/组员离线包使用教程.md`**；用离线包可跳过下面第 2、3 步的模型下载与建库。

**最短路径 A（有离线包，约 5 分钟）：** clone → 解压离线包把 `models/`、`data/`、`samples/` 合并到项目根 → 装 Python 依赖（下面第 1 步）→ 双击 `启动演示.bat`（应显示“已就绪 4 条视频”）。详见 `docs/组员离线包使用教程.md`。

**最短路径 B（没有离线包，从 GitHub 自己准备，10–20 分钟）**
1. 安装 **Python 3.12**；在项目根目录建虚拟环境并装依赖（首次一次，建议用镜像）：
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   # torch / torchvision 按平台单独装（CPU 版即可），见 requirements.txt 注释
   ```
   `启动演示.bat` 会自动寻找可用的 Python（`TIMESEEK_PY` → `.venv` → `D:\TimeSeek_venv` → PATH）。
2. 下载模型（首次联网一次，约 580 MB）：
   ```powershell
   python -m scripts.prepare_models --root models --endpoint https://hf-mirror.com
   python -m scripts.doctor --offline
   ```
   或直接向组长要已下载好的 `models/` 文件夹，放到项目根目录。
3. 准备样片与索引（二选一）：
   - **最快**：向组长要打包好的 `data/`（含 `timeseek.db`、`data/videos/`）与 `samples/local/`（4 段 mp4），解压到项目根目录，免建库。
   - **从 GitHub 自己来**：到 [Release `v1.0-samples`](https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples) 下载 `demo.mp4`、`lecture_main.mp4`、`blind_test.mp4`、`new_demo.mp4` 放到 `samples/local/`；双击 `启动演示.bat` 打开首页后逐个“导入视频”等待解析（CPU 约 15–20 分钟）；或命令行：
     ```powershell
     python -m scripts.index_video --file samples/local/demo.mp4 --alias demo
     python -m scripts.index_video --file samples/local/lecture_main.mp4 --alias lecture_main
     python -m scripts.index_video --file samples/local/blind_test.mp4 --alias blind_test
     ```
4. 双击项目根目录 **`启动演示.bat`**（自动找 Python → 检查依赖/模型 → 起 8000 后端 → 健康检查 → 查视频库 → 开浏览器）；脚本会对缺失项给出明确命令。
5. 浏览器 `http://127.0.0.1:8000/`；`/experiments` 为 `test_frozen_v1`。**真实 10 分钟公开课片段未随仓库分发**，所以 clone 后库内只有 4 段自制样片；`reports/real_ext_v1/` 报告仍在，但 `real_ext_v1` 视频与索引只在组长本机。

**只改前端时**才需要 Node 24.21：`cd web; npm ci; npm run dev`（或 `npm run build` 重建 `web/dist`；正常演示直接托管仓库里的 `web/dist`，不需要 Node/npm）。

> 说明：`data/videos.json` 虽在 Git 中，但索引与样片不在；因此 clone 后首次启动 `启动演示.bat` 会提示“库内没有视频”。这是预期行为，按上面第 3 步补齐即可。旧文档里的 `E:\python`、`C:\db\node.exe`、`D:\TimeSeek_venv` 是本机路径示例，组员请用 `.venv` 或自己的环境。

### 2.4 三步验收（设计书第 01 节）

1. **视频库** `/`：点“导入视频”，选 `samples/local/new_demo.mp4`（40 秒，知识蒸馏/剪枝/量化）。等待阶段 `probe → asr → ocr → index` 走完变“已就绪”。（也可直接使用已建库的 demo / lecture_main / blind_test。）
2. **工作台** `/watch/{id}`：输入自己的话，例如 `为什么训练变好了，新数据却更差`。查看前三条证据卡（时间、来源、原话/画面、关键帧、分数），点击卡片/“回到原片”回到原视频位置。
3. **仅画面词 + 四模式对照**：在 demo 或 lecture_main 里搜 `Early Stopping`（口播没有念过），切换 `仅语音 asr` 与 `语音+画面 fusion` 观察差异；再到 `/experiments` 看冻结测试的四模式对比与逐题明细。


### 2.5 配套讲义与 AI 助教（2026-12-29 新增；晚版改为知识点闯关）

- **配套讲义（把长视频变成一本书）**：在工作台右上角或视频卡片点「配套讲义」→ `/handout/{id}`。按课件关键帧（OCR 页）成章，每章给课件原文 + 老师原话（按时间，保留识别原文）+ 关键帧 + 时间范围；与任何课件页不重叠的口播进入“衔接与补充口播”；附录含课后自测（只给题面与时间提示；只取有答案且对应本视频课件页的题，demo 6 题、主片 12 题）。**严格抽取、不含生成式改写**；可下载 HTML（自包含关键帧，内置打印样式，浏览器“打印 → 另存为 PDF”）/ Word / Markdown。页面按书的版式排版：封面、目录、章节扉页、每章课件原页与原文段落、课后自测、版权页；展示层只做去重、加标点与中西文间距，不改写词句。章末「回到这段原片」和课后自测“去看看”都带时间点，点开直接定位到对应秒；助教出处和计划回看同理。讲义顶部有“课后自测”直达，学习计划结果里也有“做课后自测”；目录和章节/自测锚点都会滚到书里对应位置。
- **AI 助教 · 知识点闯关（默认）**：顶栏「AI 助教」→ `/assistant`。按配套讲义的章分成板块，先看「这一节的知识点」，再做基础题；**基础题一次全对才过关并解锁下一章**，答错会先给原文依据（可回看原片），再练一轮。基础题由本地规则从课件原文生成（定义匹配、判断、原文识别），不接大模型；知识点与答案均可回到原文。
- **拓展题（选做，外接 API）**：每章过关后可点「来一道拓展题」，由**外接大模型 API（默认 DeepSeek `deepseek-chat`）**根据本章知识点生成，标注「拓展」与模型名，作答后给出原文依据；不计入过关。需要联网与本地 `.env` 里的 API Key（见 §2.2.1）；没配 Key、断网或额度不足只影响拓展题，基础闯关不受影响。页面在未配置 Key 时会禁用按钮并说明原因。
- **问一句 / 排个计划（二级入口）**：页面右上角保留。答疑只摘录/引用原文、弱证据只给线索、无证据拒答；可附 ≤2000 字同学回答做评议；计划按章排到每天并检查预算。5 个本地规则角色与同学回答评议仍在二级页面和接口中，默认闯关页不显示。
- **边界**：讲义、基础题、问一句、排计划都不调用外部大模型、不联网；只有可选拓展题调用**外接** API，需要网络与 API Key。拓展题属于生成式，可能有偏差，页面明确提示“以视频原文为准”。接口：`GET /api/videos/{id}/practice`、`POST /api/videos/{id}/practice/extension`。

---

## 3. 目录结构

```text
TimeSeek/
  app/                      FastAPI 后端
    main.py                 应用工厂、错误处理、SPA 托管
    config.py               设置与 config_hash（索引/校准身份）
    db.py  schemas.py  serializers.py  errors.py  container.py
    api/routes.py           11 个契约操作
    services/
      media.py              PyAV 探测 / 音频解码
      asr.py                faster-whisper 转写
      ocr.py                抽帧、判页、RapidOCR、同页合并、页码过滤
      align.py              长句切分、证据单元、滑窗分配
      text.py               规范化、字符 n-gram、Jaccard
      embed.py              分块（384/32）与 BGE 编码
      rank.py               融合/排序/去重/阈值（含 check_ranking 适配器 rank_fixture）
      search.py             索引包加载、四模式检索（在线与评测共用）
      pipeline.py           probe→asr→ocr→index，断点续跑、原子发布
      queue.py              单 worker 持久任务队列
      uploads.py            上传、校验、去重/缓存/重试
      models.py             本地模型懒加载
      evaluation.py         标注校验、校准、冻结测试、指标
      reports.py            最近完整实验读取
  scripts/
    prepare_models.py       下载模型 + 记录修订号
    doctor.py               环境/模型/解码自检
    index_video.py          命令行索引入库（写 data/videos.json 别名）
    evaluate.py             --split dev --calibrate / --split test --frozen
    question_audit.py       标注核查（仅画面词是否漏进 ASR 等）
    e2e_check.py            真实 HTTP 端到端验收（启动/重启服务）
  tests/                    pytest：排序夹具、对齐、媒体、API、任务、评测
  web/                      Vue 3 + TS + Vite 前端（src、dist、screenshots）
    src/views/              LibraryView / WatchView / ExperimentsView
    src/components/         Player 相关、EvidenceCard、VideoCard、HealthBadge…
    dev-mock-server.mjs     仅开发用 mock（不打包进生产）
  samples/
    local/*.mp4             自制样片：GitHub 上放 Release v1.0-samples（不随 Git）；提交 ZIP 内含
    manifest.json           实际时长、每页起止毫秒、讲稿与 SHA-256
    README.md               样片来源与用途
  data/
    questions.jsonl         54 题（dev 24 / test 30）
    videos.json             别名 → video_id/rev 映射
    videos/{id}/{rev}/      asr.jsonl, ocr.jsonl, frames/*.jpg, vectors.npy, row_ids.json, manifest.json
    timeseek.db             SQLite（运行后生成）
  reports/
    calibration.json        dev 阈值校准（含候选阈值与目标值）
    dev_predictions.jsonl   开发集原始明细
    <run_id>/               config.json, predictions.jsonl, summary.json（冻结测试）
    e2e/                    端到端验收记录与服务日志
    question_audit.md       标注核查报告
  models/                   本地模型 + models.json（权重不进源码包）
  docs/                     设计评审、设计书原文、交接包参考、项目文档 v2 源（build_report_v2.py）、PPT 源等
  _work/media/              样片生成脚本、讲稿、幻灯片源（可重建）
  PROGRESS.md               开发记录（真实命令/结果/失败/证据）
  交付材料/                  提交材料（docx/pptx/zip，见其 README_提交前必读.md）
```

---

## 4. 系统怎么工作

### 4.1 两条提取路径（统一为整数毫秒、左闭右开）

- **语音**：PyAV 解码为 16k 单声道 → faster-whisper `small`（zh, beam=3, vad_filter, 词时间戳）→ 语句；>10 秒的长句按词时间切短。音轨起点偏移只补一次；夹到 `[0,D)`。
- **画面**：按 2 秒节拍取“首个达到采样时刻的真实 PTS 帧”；320×180 灰度平均绝对差 ≥0.04 或距上次保留 ≥10 秒则保留该帧（首帧必留）；最长边 ≤1600 做 RapidOCR（分数 ≥0.55）；行按行排序；连续保留帧规范化文本相同 → 合并为一页（保留首图、延长区间）；空页截断旧页。**纯页码行**（`1/4`、`第 3 页`）保留在原始 `lines` 记录中，但不参与检索文本/同页合并判定（避免页码 OCR 抖动把同一页拆成两页）。
- **证据单元**：每条 ASR 语句 `aN`，每个非空 OCR 页 `oN`；过长的文本按 384 token / 重叠 32 切块编码，向量行 → 单元映射存 `row_ids.json`。
- **时间窗**：宽 12s、步长 6s，从 0 开始，**第一个末端到达 D 的窗口即停止**（90s → 14 窗，最后 `[78000,90000)`，与 T01 一致）。ASR 按语句中点入窗；OCR 按显示区间与窗口正长度相交入窗。

### 4.2 四模式与融合（与交接包参考实现一致）

| 模式 | 窗内最高分 | 说明 |
| --- | --- | --- |
| `keyword` | 各单元与查询的字符二元组 Jaccard 最大值 | 单字查询双方按单字；空集取 0；零分不返回（确定性基线，无模型） |
| `asr` | 窗内 ASR 单元最高 BGE 余弦 | 只看语音 |
| `ocr` | 窗内 OCR 单元最高 BGE 余弦 | 只看画面 |
| `fusion` | 两路都有：`0.8×max + 0.2×min`；只有一路：取该路原分 | 较强通道决定主证据，另一路作同窗上下文 |

排序：分数降序 → 锚点升序 → 窗口起点升序 → 单元 ID。锚点：ASR=语句起点；OCR=`max(画面开始, 窗口开始)`。`seek_ms = max(0, anchor − 1000)`。去重：同一主单元或锚点相距 <8000ms 跳过。阈值：未校准/低于本模式阈值为 `weak`，否则 `ok`；无候选 `empty`。**四模式共用同一 `SearchService`**（网页与 `scripts/evaluate.py` 同一条检索函数）。

> 实测发现（已写进报告）：fusion 的“单通道取原分”会让同一 OCR 页在**没有 ASR 的窗口**得分（如 0.521）高于**有 ASR 但另一路较弱**的窗口（`0.8×0.521 + 0.2×0.31 = 0.48`），因此 fusion 可能选到同页更靠后的窗口；命中区间不变但锚点可能后移（例：demo 的 `Early Stopping`：ocr 锚点 46s，fusion 锚点 48s）。这是设计公式的真实行为，保留并报告。

### 4.3 索引版本、缓存与恢复

- `config_hash` = 流水线配置（模型修订号、ASR/OCR/向量参数、窗宽/步长/去重/预播/融合权重、`pipeline_version`）的 SHA-256 前 16 位。它同时是索引与阈值校准的身份。
- `POST /api/videos` 按文件 SHA-256 去重：处理中→返回原任务；已就绪且配置一致→200 `cache_hit=true`；已失败/中断→返回失败任务，走重试入口；配置变化→新 rev 重跑（旧 rev 保持可读直到新 rev 发布）。
- 每个 rev 目录写 `asr.jsonl`/`asr.meta.json`、`ocr.jsonl`/`ocr.meta.json`、`frames/`、`units.jsonl`、`windows.jsonl`、`vectors.npy`、`row_ids.json`、`manifest.json`。**重试复用同 rev 已验证阶段**（如 OCR 失败后重试不重跑 ASR）。只有全部校验通过才在一个 SQLite 事务里替换 units/frames/windows、切 `active_rev`、把 job 置 `ready`。
- 启动时：`processing` → `interrupted`（可重试）；`queued` → 重新入队。单进程单 worker；Uvicorn 只起 1 个。
- 任务失败：`error_code` + 中文 `error_message` + `warnings`；`data/videos/{id}/{rev}/error.json` 存 traceback（`data/logs/pipeline.log` 有全过程）。

### 4.4 主要接口（与 `docs/handoff/contract.json` 一致；扩展字段标 *）

| 方法/路径 | 说明 |
| --- | --- |
| `GET /api/health` | 版本、离线标记、三项就绪、ASR/向量设备 |
| `POST /api/videos`（multipart `file`） | 新建 202 / 复用 200：`{video_id, job_id, cache_hit}`；413 过大、415 非 H.264/AAC MP4、503 模型未就绪 |
| `GET /api/videos`、`GET /api/videos/{v}` | 视频库倒序、视频详情（含 `active_rev`、`channels`、`latest_job`） |
| `GET /api/jobs/{j}` | 状态/阶段/已用时间/`error_code`/`error_message`*/`warnings`/`retryable` |
| `POST /api/videos/{v}/retry` | 202 新任务；活跃中/已就绪 409 |
| `GET /api/videos/{v}/media` | 支持 `Range`：200/206/416 + `Content-Range` |
| `GET /api/videos/{v}/timeline?rev=` | ASR 语句 + 关键帧（含图 URL 与 OCR 文本） |
| `GET /api/videos/{v}/frames/{f}?rev=` | 仅已登记 JPEG（`rev` 必填） |
| `POST /api/videos/{v}/search` | `{query, mode, top_k, rev?}` → `{rev, mode, status, elapsed_ms, hits[]}` |
| `GET /api/experiments/latest` | 最近完整实验：`metrics[]` + `trials[]`；无则 `state=empty`；扩展 `thresholds/config/calibration/split/notes`* |

错误统一 `{code, message, retryable}`：404 未知 ID/版本；409 未就绪/通道不可用（显式 `asr`/`ocr` 模式缺通道）/状态冲突；422 校验；413 过大/过长；415 不支持媒体；503 模型未就绪。前端会丢弃过期搜索响应（AbortController + 序号），播放器只在点击时设置 `currentTime = seek_ms/1000`、`seeked` 后尝试 `play()`，不在 `timeupdate` 中反复 seek。

### 4.5 实验口径

- **数据**：dev = demo 8 题 + lecture_main 16 题 = 24 题（正例 18 + 无答案 6）；test = blind_test 30 题（正例 24 = exact/paraphrase/screen/mixed 各 6，无答案 6）。**开发与测试按视频分开**（dev 视频：demo/lecture_main；test 视频：blind_test）。
  > 相对设计书“8 道开发题”的调整：demo 只有 4 页/90 秒，8 题定阈值过不稳；把同样只用于 dev 的 lecture_main 16 题并入开发集（共 24 题），仍严格遵守“测试视频不参与调参”。blind_test 的 30 题在冻结前没有用于任何调参。
- **校准**：对每个模式，候选阈值 = 开发题首条最终分的去重值 + 比最大值高 0.001 的一档；目标 = `[正例(首条命中且 top1≥阈值) 比例]` 与 `[无答案(top1<阈值 或 空) 比例]` 的算术平均；同分取较高阈值；缺正例或无答案样本则阈值 `null`（未校准）。阈值按 `config_hash` 记录在 `reports/calibration.json`；online 搜索只有在索引 `config_hash` 与校准一致时才应用，否则 `weak`。
- **冻结测试**：`--frozen` 必须已有 `calibration.json` 且 `config_hash` 当前有效；每模式先热身一遍（不计时），再逐题重复 3 次取中位延迟；检索结果来自最后一次。逐题保存 `predictions.jsonl`（含 top3 锚点/证据 ID/分数/延迟），`summary.json` 存 24 个 `metric`（4 模式 × all/exact/paraphrase/screen/mixed/absent）。
- **指标**：Hit@1 / Hit@3（锚点落入任一标注区间 `[a,b)` 即命中；空结果算未命中；包含 weak 候选——检索指标基于未拒答的原始排序）；首条定位误差（首个锚点到最近区间距离，区间内 0；仅统计有返回的正例，`missing` = 正例空结果数）；无答案误报率 = absent 中 `status=ok` 占比（weak/empty 不算误报）；正例拒答率 = 正例中 weak/empty 占比；延迟中位数/P95（毫秒）。分母为 0 写 `null`，界面显示“—”。
- **已知与设计的差异/边界**：见 §8。

---

## 5. 命令行

```powershell
$vpy = "D:\TimeSeek_venv\Scripts\python.exe"
Set-Location <本工程目录>

& $vpy -m scripts.doctor --offline                          # 环境/模型/OCR/ASR/解码自检
& $vpy -m scripts.index_video --file samples/local/demo.mp4 --alias demo --title "演示样片"
& $vpy -m scripts.index_video --file samples/local/lecture_main.mp4 --alias lecture_main
& $vpy -m scripts.index_video --file samples/local/blind_test.mp4 --alias blind_test
& $vpy -m scripts.question_audit                           # 标注核查 → reports/question_audit.md
& $vpy -m scripts.evaluate --split dev --calibrate         # → reports/calibration.json + dev_predictions.jsonl
& $vpy -m scripts.evaluate --split test --frozen           # → reports/<run_id>/{config,predictions,summary}
& $vpy -m scripts.e2e_check --port 8010                    # 真实 HTTP 上传/解析/检索/重启验收（自带服务启停）
& $vpy -m pytest -q                                        # 自动化测试
& $vpy docs/handoff/check_ranking.py --module app.services.rank   # 交接包参考夹具 10/10
```

说明：`index_video` 走与网页上传**相同的** `UploadService` + `Queue` + `Pipeline`；完成后写 `data/videos.json` 别名映射。同一别名指向不同文件时必须 `--replace`，不会默默覆盖；别名已存在同文件会更新到当前 rev。`evaluate` 使用已建库视频（不会重新解析）；`--questions/--videos/--reports-dir` 可覆盖默认路径。

### 样片怎么来（GitHub 下载 / 重建）

**GitHub 仓库**：4 段 mp4（约 77MB）不在 Git 历史里，放在 [Release `v1.0-samples`](https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples)（4 个附件）。下载后放到 `samples/local/` 同名位置即可；`samples/manifest.json` 里有 SHA-256 可校验。**课程提交 ZIP 内含这 4 段样片**，无需另外下载。

**或本地重建**（需要联网 TTS，或已有音频缓存）：
```powershell
& $vpy _work/media/build_samples.py            # 依赖 edge-tts；幻灯片用 PIL + 微软雅黑；ffmpeg 用 imageio-ffmpeg
```
样片生成脚本、讲稿 `scripts.json` 位于 `_work/media/`；`samples/manifest.json` 记录实际时长、每页起止毫秒、讲稿与 SHA-256。详见 `samples/README.md`。**样片为自制 + 合成语音，仅用于课程项目开发/演示，不是真实课堂。**

---

## 6. 测试与验收证据

- `pytest -q`：**74 项全部通过**（输出存 `reports/pytest.txt`）。覆盖：T01–T06、融合公式与边界、参考夹具 10 例、媒体 Range 解析、上传去重/缓存/重试/故障、队列与中断恢复、API 契约（11 个契约操作 + 4 个扩展接口、统一错误体、状态码、SPA 回退）、评测指标与校准、冻结守卫、experiments/latest；`tests/test_handout_assistant.py` 7 项（讲义 HTML/Word/Markdown、五角色答疑、同学回答评议/拒答、学习计划覆盖/复盘日；自测按标注页归章、按最忙一天判预算、复盘时长计入总时长）；`tests/test_extra_stats.py` 4 项（MRR@3 右端点、rank、多区间最近距离、边界错例）；`tests/test_practice_extension.py` 5 项（外接 API 的配置、调用、缓存、错误与输出校验，不访问真实网络）。
- `docs/handoff/check_ranking.py --module app.services.rank` → **10/10 passed**（`reports/check_ranking.txt`）。
- 模型自检：`scripts.doctor --offline` **8/8 通过**（`reports/doctor.txt`；BGE 512 维单位范数、RapidOCR 读字、Whisper 本地加载、PyAV 探测）。
- 真实模型端到端：`reports/e2e/e2e_20261222_235223.json`（**26/26**：真实 HTTP 启动→上传 39.96s 新片→73.3s 解析→四模式/证据/关键帧/Range→重复上传缓存命中→停服重启复用）；服务日志同目录。
- 真实 demo：`samples/local/demo.mp4` 90.000s，4 页，OCR 页 0-20/20-46/46-66/66-90s（采样节拍导致 45→46、65→66 的 1s 观测延迟；标注按真实内容 0-20/20-45/45-65/65-90）；ASR 5 段。

### 冻结测试结果（run_id `test_frozen_v1`，blind_test 30 题：24 正例 + 6 无答案）

| 模式 | Hit@1 | Hit@3 | 无答案误报 | 正例拒答 | 首条误差中位数 | 延迟中位 / P95 |
| --- | --- | --- | --- | --- | --- | --- |
| keyword | 75.0% | 95.8% | 0/6 | 16.7% | 0 ms | 6 / 8.0 ms |
| asr | 70.8% | 87.5% | 0/6 | 41.7% | 0 ms | 36 / 39.1 ms |
| ocr | 79.2% | 95.8% | 0/6 | 8.3% | 0 ms | 36 / 39.6 ms |
| **fusion** | **83.3%** | **100%** | **0/6** | **4.2%** | 0 ms | **37 / 40.6 ms** |

分题型 Hit@1：仅画面题 asr 16.7% vs ocr 100% vs fusion 83.3%；两路上下文 fusion 100%；改述题 ocr 83.3% > fusion 66.7%；原词题 keyword/asr 100%。阈值：keyword 0.090909、asr 0.626074、ocr 0.460282、fusion 0.482824（dev 24 题校准，见 `reports/calibration.json`）。失败样例（bt06/bt09/bt10 的 “ok 但首条错”、bt13 唯一 weak、fusion 窗口效应、ASR 错字、阈值迁移）见 `交付材料/XX组_TimeSeek知识时光机_项目文档.docx` 6.5 与 `reports/test_frozen_v1/predictions.jsonl`；`reports/question_audit.md` 为 54 题标注核查（11 道仅画面题关键词 0 泄入 ASR；5 道 exact 因 ASR 同音错字未逐字匹配，未改题）。

## 7. 配置（`config.json`）

| 键 | 含义 | 当前值 |
| --- | --- | --- |
| `offline` | 离线模式：设置 HF/Transformers 离线环境变量，模型仅本地加载 | `true` |
| `asr` | 模型仓库、device、compute_type、language、beam_size、vad_filter | whisper-small, cpu, int8, zh, 3, true |
| `ocr` | 采样 2000ms、强制 10000ms、判页差 0.04、置信度 0.55、最长边 1600 | 如左 |
| `embedding` | bge-small-zh-v1.5、cpu、查询前缀、块 384/重叠 32、归一化 | 如左 |
| `rank` | 窗 12000/步 6000、去重 8000、预播 1000、强权重 0.8、top_k 3、thresholds | 如左（阈值由校准覆盖） |
| `max_upload_bytes` / `max_duration_ms` | 1GiB / 60 分钟 | 首版上限 |
| `models_dir`/`data_dir`/`reports_dir`/`web_dist` | 相对工程根的路径 | models/data/reports/web/dist |

`config_hash` 会随以上流水线相关字段和 `pipeline_version` 改变；改了参数后请重跑 `index_video` 与 `--calibrate`（旧报告仍保留可读，但实验页会显示最新完整报告）。`config.json` 里没有密钥。

## 8. 已知限制与未验证项（写报告/答辩时请照实说）

1. **样片是合成的**：自制 PowerPoint 风格幻灯片 + edge-tts 合成讲解，非真实课堂。真实课堂的噪声、口音、拍摄角度、板书、动画、小字/公式 OCR 等均**未验证**；本实验的 OCR 准确率偏高（干净白底、大字），不能外推到真实录像。
2. **样本量小**：dev 24、test 30（每题型 6 题；1 题≈4.2 个百分点），只作趋势参考；Hit@1 的 Wilson 95% CI：fusion 64.1–93.3%、ocr 59.5–90.8%、keyword 55.1–88.0%、asr 50.8–85.1%，模式间差异不显著、未做显著性检验；无答案误报率仅 6 题分母。
3. **开发集包含 16 道 lecture_main 题**（设计书原为 demo 8 题）；测试视频 blind_test 未参与任何调参/选择（除标注外）。
4. **fusion 的窗口效应**（见 §4.2）：单通道窗口保留原分，可能让 fusion 选到同页更靠后的窗口或让 OCR-only 窗口得分高于两路融合窗口；Hit@k 仍按区间判断，但首条误差可能受影响。
5. **keyword 是大页 Jaccard**：整页文字越长，Jaccard 越低（demo 的 “Early Stopping” 仅 0.19）；它是基线，不代表关键词检索的最佳实现；未见得适合所有场景。
6. **ASR 有错字**：主片男声把“过拟合”写成“过你何”、“正则化”写成“政策化”、“训练集”写成“训练极”、“梯度”写成“T度”，盲测片段还混入繁体；demo 中“换一批样本”被写成“可怀一批样本”。5 道 exact 题因此未在 ASR 中逐字出现（二元组覆盖 0.67–0.93，4 道仍语义命中），题面按讲稿保留未改；模型为 `small`、zh 固定，未做热词/纠错。尝试过领域 `initial_prompt`（3 段 50s 对比，`_analysis/asr_prompt_test.txt`）提升有限，为保持冻结索引一致未采纳。
7. **OCR 页码过滤是工程后处理**：纯页码行保留在 `lines_doc` 原始记录，但检索文本不含；这是为了避免页码抖动拆页（实测有效），属于相对设计书的一处小增强（`pipeline_version=1.1`）。
8. **阈值校准偏弱/迁移有限**：每模式仅 24 道 dev（其中 6 无答案）。选定阈值 fusion 0.482824、ocr 0.460282、asr 0.626074、keyword 0.090909。敏感性：fusion 在 0.433–0.533 之间 test 结果稳定（正确接受 20/24、误报 0/6），降到 0.383 才 3/6 误报；asr 降 0.05 可把正确接受从 13 提到 16 且 test 仍 0 误报（dev 选的阈值对 test 偏保守）。迁移样例：new_demo 上“知识蒸馏”首条本就命中正确页（12.0s，0.469），但低于 fusion 阈值 0.483 → weak。另有 3 道“ok 但首条错”（bt06/bt09/bt10），阈值只能提示“证据是否强”，不能替代人工核对。
9. **生成式问答 / 章节 / 笔记未实现**（P1 砍掉）；没有登录/多人/云端；没有“正确率”意义上的概率，相似度只是排序分。
10. **CPU 延迟**：本机（i7-14650HX，未用 GPU，期间可能有并行负载）实测：40s 新片整体解析 73.3s；12:37 主片 ASR 360.5s + OCR 57.7s（14 页、14 次 OCR）+ 索引 0.7s ≈ 7 分钟；8:56 盲测片 ASR 154.8s + OCR/索引 ≈ 199s（与并行任务抢 CPU，偏高）。瓶颈为 CPU Whisper-small（约 2–8× 实时，负载影响大）；服务检索预热后 30–100ms（keyword ≈ 6ms），服务重启后首次检索含 BGE 冷加载约 5–13s。真实 60 分钟上限视频未实测。
11. **数据核验边界**：题目区间由样片生成时间轴 + 实际 ASR/OCR 核对；`screen` 题已自动检查英文/数字关键词未出现在 ASR 转写；但语义关联不能 100% 排除；`question_audit.md` 如实列出全部 flags。
12. **组号、成员、真实分工、个人贡献**未提供：交付材料中用 `【待填…】`占位，绝不编造；提交前请用户确认（见 `交付材料/README_提交前必读.md`）。

## 9. 数据与模型许可

- 模型：`faster-whisper-small`（MIT，模型卡见 HuggingFace）、`BAAI/bge-small-zh-v1.5`（MIT）、`RapidOCR`（Apache-2.0）。随包不附权重，按 `models/models.json` 的仓库/修订号获取。
- 样片：自制课件与 edge-tts 合成语音（Microsoft 神经语音，仅课程演示用途），未使用任何真实课程录像或第三方素材；详见 `samples/README.md`。若用于公开传播，请替换为自己的录音或取得许可的素材。
- 项目中未包含令牌/密钥/私人视频；`config.json` 无敏感信息。

## 10. 引用设计书与课程材料

- 原始设计书（GPT 产出）与交接包在 `docs/` / `docs/handoff/`；评审意见：`docs/设计评审与选题评估.md`。
- 考核说明原件：`../期末考核说明.pdf`（项目外，工作区根目录）。
- 设计书原文第 19 节“交给下一位 AI 的开发指令”即本工作的起点。
