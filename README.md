# TimeSeek知识时光机

**面向长教学视频的证据检索与学习系统**

> 学习者只记得“训练集表现越来越好，换一批数据反而变差”，却忘了术语和时间。
> 输入这句话，TimeSeek在本地教学视频里找到候选片段，给出**讲解原句+课件画面+关键帧+时间**，点击即可回到原视频核对；还把同一套证据编排为配套讲义、知识点闯关与学习计划。

本项目是《深度学习实践》期末考核的小组项目实现：**本地视频库+语音转写+关键帧OCR+BGE语义向量检索+证据回放+抽取式配套讲义+知识点闯关与学习计划+可复算实验页**。核心检索、转写、OCR、讲义、基础题、问一句和排计划都在本机完成，断网可演示；只有AI助教每章过关后的**进阶题**接入外接大模型API（默认DeepSeek，需联网，API Key只放本地`.env`）。

> **部署说明**：见[`DEPLOY.md`](DEPLOY.md)：局域网访问、Cloudflare Tunnel临时公网、云服务器长期部署、GitHub推送步骤与`.gitignore`（模型/运行索引/大ZIP不进Git）。
>
> **前端视觉**：暖纸/墨色/朱砂的编辑式界面；标题用思源宋体Heavy，正文Noto Sans SC（均为本机字体、离线可用）；无模板化眉标与小标签；实验页配置快照与校准记录折叠。截图见`web/screenshots/real-*.png`。
>
> **文档与答辩**：项目文档为40页升级版定稿（**40页、34表、23图、14个编号公式**，封面含国际关系学院校徽；摘要—引言—相关工作—系统设计—关键方法—系统实现—实验与结果—讨论—结论）；答辩PPT为**19页=17页主讲+2页备查**，深墨与暖纸对照，真实界面、视频帧、语音波形与数据图贯穿；逐页讲稿见`docs/PPT_逐页讲稿_19页.md`。组号、姓名与学号已统一为07组、侯烁（组长）、单议、李新宇、杨子谦。

| 真实入口 | 说明 |
| --- | --- |
| `http://127.0.0.1:8000/` | 视频库（上传 / 任务状态 / 打开工作台） |
| `http://127.0.0.1:8000/watch/{video_id}` | 证据工作台（播放器 + 检索 + 证据卡 + 字幕/关键帧） |
| `http://127.0.0.1:8000/experiments` | 实验报告（四模式 × 分题型指标 + 逐题明细） |
| `http://127.0.0.1:8000/docs` | FastAPI自动接口文档 |

---

## 1. 目前做到什么程度（如实说明）

- ✅ 端到端真实链路已跑通：MP4上传 → PyAV探测 → faster-whisper中文转写 → 抽帧/判页/RapidOCR → 时间窗对齐 → BGE向量 → 四模式检索 → 证据卡 → 播放器跳转 → 重启复用。
- ✅ 真实样片：4段**自制课件+edge-tts合成语音**的教学视频（90秒demo、12分37秒主片、8分56秒盲测片、40秒上传演示片）。**不是真实课堂录像**，文档与界面都明确标注。GitHub仓库为控制体积不把mp4放进Git：请到[Releases→v1.0-samples](https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples)下载4个mp4放到`samples/local/`（或运行`_work/media/build_samples.py`重建）；课程提交ZIP里已含样片。
- ✅ 54道人工标注题（dev 24 + test 30），已跑通dev阈值校准 + 冻结test评测，真实结果见 [`reports/`](reports/) 与项目文档。
- ✅ 自动化测试 **81项全部通过**（含配套讲义/多智能体/学习计划7项、补充统计边界4项、外接API进阶题11项：默认配置与`.env`读取、外部调用与缓存、OpenAI兼容请求与鉴权报错、缺Key时不发起请求、选项自纠错/依据校验、返回模型元数据、多轮计算题拒绝、非文本选项拒绝；另有报告真实性1项、排序参考夹具10/10、T01–T06、API/媒体Range/上传去重/评测指标/校准等）；`scripts/e2e_check.py`真实HTTP上传→解析→检索→重启复用**26/26通过**；`scripts/doctor --offline`8/8通过。
- ✅ 冻结测试（`reports/test_frozen_v1/`，24正例 + 6无答案）：**fusion Hit@1 83.3%、Hit@3 100%、MRR@3 0.910**，ocr 79.2%/95.8%，keyword 75.0%/95.8%，asr 70.8%/87.5%；四模式无答案误报0/6；fusion正例拒答1/24、延迟中位37ms/P95 40.6ms。仅画面题asr 16.7% → ocr 100%；改述题ocr 83.3% > fusion 66.7%（融合并非每题最好）。补充统计：oracle asr∨ocr 24/24 vs fusion 20/24；McNemar对keyword/asr/ocr的p=.625/.375/1.000（不显著）。完整表格见 `交付材料/07组_TimeSeek知识时光机_项目文档.docx` 与 `/experiments`。
- ✅ **真实素材外测**（`reports/real_ext_v1/`，李宏毅CNN 10分钟节选，24题 = 18正例 + 6无答案；项目组事后标注、非独立盲标）：**fusion Hit@1 83.3% / Hit@3 94.4%、MRR@3 .880、无答案误报0/6**；keyword 33.3/44.4（MRR .389）、asr 61.1/72.2（.657）、ocr 55.6/77.8（.648），区间按左闭右开；另账、不参与调参、不覆盖 `test_frozen_v1`（`--no-latest`）。
- ✅ **Whisper领域提示dev消融**（`reports/asr_prompt_ablation/`）：baseline CER 5.5% / asr Hit@1 61.1% / fusion 83.3%；initial_prompt 6.3% / 72.2% / 83.3%；hotwords 19.7% / 66.7% / 88.9%——hotwords的fusion略高但转写退化，**不采用、不改主配置**。
- ✅ 文档：项目文档40页升级版（**40页、34表、23图、14个编号公式**；摘要—引言—相关工作—系统设计—关键方法—系统实现—实验与结果—讨论—结论；`docs/figures_v3/`、`docs/build_ppt_v3.py`）、系统运行说明（8页，含外接API配置与故障排查）、**19页答辩PPT（17页主讲+2页备查）**（`docs/build_ppt_v3.py`、`docs/make_deck_assets_v4.py`；深墨与暖纸对照，思源宋体Heavy大标语、Noto Sans SC标题正文；真实界面、课件与公开课视频帧、语音波形、四模式对照图与数据图；第8–10页为配套讲义、知识点闯关与学习计划，第16页为演示路线，第18–19页为备查；页1–16约8分15秒+演示3分钟+页17收束15秒；逐页讲稿见`docs/PPT_逐页讲稿_19页.md`）、**四成员分工表与四份个人贡献说明**（`docs/build_team_docs.py`；侯烁为组长/项目负责人，单议负责管线，李新宇负责前端与证据交互，杨子谦负责测试、运行与材料复核）、`docs/答辩提纲与演示脚本.md`、`docs/演示操作卡.md`、`docs/演示备用_截图回放.mp4`。页面与测试代码见`web/src/views/{HandoutView,AssistantView}.vue`、`web/src/components/{AgentPanel,PracticePanel}.vue`、`tests/test_handout_assistant.py`、`tests/test_extra_stats.py`、`tests/test_practice_extension.py`。
- ⚠️ **未验证/已知边界**：受控样片仍为干净白底课件+合成语音；真实素材外测只有一段10分钟公开课、24题，项目组事后标注、非独立盲标，阈值沿用合成dev，只作外部抽测；样本量小（dev24/test30/外测18正例），结论只作趋势参考；未重训/未微调模型；未做学习者成绩对照实验；自由生成式问答未纳入核心链路。详见项目文档§7.3。

---

## 2. 快速开始

### 2.1环境

- 已验证：Windows 11、Python 3.12.9、Node 24.21、RTX 4060 Laptop 8GB（**默认流水线仍用CPU**，CUDA非必需）、16GB内存。
- 依赖见 [`requirements.txt`](requirements.txt)（直接依赖，带版本）与 [`requirements-lock.txt`](requirements-lock.txt)（本机105个包的完整快照）。
- **注意（本机踩坑）**：如果工程路径含中文，`python -m venv .venv` 可能卡在 `ensurepip`。本项目把venv建在纯英文路径 `D:\TimeSeek_venv`。若你的工程路径全是英文，也可以在工程内建 `.venv` 并按下面把 `$vpy` 换掉。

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

> 本次实际使用的venv位于 `D:\TimeSeek_venv`（由本机 `E:\python` 继承torch/numpy/opencv等，再把上面依赖装进venv）。`requirements-lock.txt` 里 `torch @ https://mirror.sjtu.edu.cn/...` 是本机当时来源记录，不是硬性要求。

Node前端依赖：本机npmjs不通，用npmmirror：

```powershell
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' --prefix web config set registry https://registry.npmmirror.com
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' --prefix web ci
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' --prefix web run build
# 也可以直接用仓库里已构建好的 web/dist（FastAPI 会托管）
```

### 2.2准备模型（首次联网一次，之后离线）

```powershell
Set-Location <本工程目录>   # 例：D:\深度学习实践期末\TimeSeek
& $vpy -m scripts.prepare_models --root models --endpoint https://hf-mirror.com
& $vpy -m scripts.doctor --offline
```

- 本机实测：HuggingFace直连超时，`https://hf-mirror.com` 可用；PyPI直连慢，用阿里云镜像。
- 模型与**实际下载修订号**（记录在 [`models/models.json`](models/models.json)）：
  - ASR：`Systran/faster-whisper-small` @ `536b0662742c02347bc0e980a01041f333bce120`（约486 MB）
  - 向量：`BAAI/bge-small-zh-v1.5` @ `7999e1d3359715c523056ef9478215996d62a620`（约96 MB，512维）
  - OCR：`rapidocr-onnxruntime==1.4.4` 自带PP-OCR模型（包内，无额外下载）
- 核心检索**可离线运行**：`config.json` 默认 `offline: true`，三个本地模型只从 `models/` 目录加载；缺失时启动/检索给出 `MODEL_NOT_READY` 与修复命令。`models/` 权重不进源码ZIP，按 `models/models.json` 的仓库+修订号用脚本重建即可。只有可选进阶题在配置API Key后访问外接API。

### 2.2.1配置外接大模型API（只影响AI助教进阶题）

1. 复制 [`.env.example`](.env.example) 为项目根目录的 `.env`，填入自己的Key：

```powershell
Copy-Item .env.example .env
# 编辑 .env：TIMESEEK_LLM_API_KEY=你的Key；其余默认即可
```

   默认配置（`config.json` 的 `extension`）：`provider=openai_compatible`、`base_url=https://api.deepseek.com`、`model=deepseek-chat`、`api_key_env=TIMESEEK_LLM_API_KEY`、`max_tokens=1800`、`timeout_s=120`。

2. `.env` 已被 `.gitignore` 忽略，源码ZIP也不收录；**不要把Key写进 `config.json`、README或提交记录**。启动时读取 `.env`，已存在的系统环境变量优先；也可以用 `TIMESEEK_LLM_MODEL` / `TIMESEEK_LLM_BASE_URL` / `TIMESEEK_LLM_TIMEOUT_S` / `TIMESEEK_LLM_MAX_TOKENS` / `TIMESEEK_LLM_ENABLED` 覆盖。改完需重启后端。
3. 调用OpenAI兼容的 `POST {base_url}/chat/completions`，服务端校验选项、答案、依据与JSON；选项里出现问号或「不，」等自我更正会被判为不合格并重试。密钥错误（401/403）、额度/频率（429）、超时或断网都会给出可读提示；**没配置Key或断网只影响进阶题**，基础闯关、讲义、问一句、排计划照常离线可用。
4. 换模型/供应商：保持OpenAI兼容接口，改 `TIMESEEK_LLM_BASE_URL` 与 `TIMESEEK_LLM_MODEL` 即可（`deepseek-chat` 默认约1–2秒；推理型模型更慢，需要相应调大 `TIMESEEK_LLM_MAX_TOKENS`）。
5. **发送范围**：点“来一道进阶题”时，系统只把本章知识点文本（来自课件OCR）发送给所配置的服务商，视频与音频保留在本机；如不希望发送，跳过进阶题即可，核心功能仍可离线使用。

### 2.3启动

```powershell
Set-Location <本工程目录>
$vpy = "D:\TimeSeek_venv\Scripts\python.exe"
& $vpy -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# 打开 http://127.0.0.1:8000   （前端 dist 已构建；/docs 为接口文档）
```

首次请求语义检索时若模型尚未预热，约需数秒加载BGE；服务启动后会在后台预热（日志 `embedding model warmed up`），之后fusion检索约30–100 ms。

### 2.3.1组员从GitHub克隆后怎么跑（2026-12-28）

**先说结论：`git clone` 后不能“一键直接看到demo视频”**——仓库已包含**构建好的前端 `web/dist`**、全部前后端源码、题库、报告与文档，但**故意不包含**三类大文件：Python运行环境/依赖、模型权重（约580 MB）、运行期索引与样片（`data/timeseek.db`、`data/videos/`、`samples/local/*.mp4`）。**仓库已于2026-12-28设为public**：直接 `git clone https://github.com/old-bb/TimeSeek.git` 即可，无需collaborator。组长另有一份 **组员离线包**（`models + data + samples`，约650 MB，由组长发送，不在GitHub仓库里）——见 **`docs/组员离线包使用教程.md`**；用离线包可跳过下面第2、3步的模型下载与建库。

**最短路径A（有离线包，约5分钟）：** clone → 解压离线包把 `models/`、`data/`、`samples/` 合并到项目根 → 装Python依赖（下面第1步）→ 双击 `启动演示.bat`（应显示“已就绪4条视频”）。详见 `docs/组员离线包使用教程.md`。

**最短路径B（没有离线包，从GitHub自己准备，10–20分钟）**
1. 安装 **Python 3.12**；在项目根目录建虚拟环境并装依赖（首次一次，建议用镜像）：
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   # torch / torchvision 按平台单独装（CPU 版即可），见 requirements.txt 注释
   ```
   `启动演示.bat` 会自动寻找可用的Python（`TIMESEEK_PY` → `.venv` → `D:\TimeSeek_venv` → PATH）。
2. 下载模型（首次联网一次，约580 MB）：
   ```powershell
   python -m scripts.prepare_models --root models --endpoint https://hf-mirror.com
   python -m scripts.doctor --offline
   ```
   或直接向组长要已下载好的 `models/` 文件夹，放到项目根目录。
3. 准备样片与索引（二选一）：
   - **最快**：向组长要打包好的 `data/`（含 `timeseek.db`、`data/videos/`）与 `samples/local/`（4段mp4），解压到项目根目录，免建库。
   - **从GitHub自己来**：到 [Release `v1.0-samples`](https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples) 下载 `demo.mp4`、`lecture_main.mp4`、`blind_test.mp4`、`new_demo.mp4` 放到 `samples/local/`；双击 `启动演示.bat` 打开首页后逐个“导入视频”等待解析（CPU约15–20分钟）；或命令行：
     ```powershell
     python -m scripts.index_video --file samples/local/demo.mp4 --alias demo
     python -m scripts.index_video --file samples/local/lecture_main.mp4 --alias lecture_main
     python -m scripts.index_video --file samples/local/blind_test.mp4 --alias blind_test
     ```
4. 双击项目根目录 **`启动演示.bat`**（自动找Python → 检查依赖/模型 → 起8000后端 → 健康检查 → 查视频库 → 开浏览器）；脚本会对缺失项给出明确命令。
5. 浏览器 `http://127.0.0.1:8000/`；`/experiments` 为 `test_frozen_v1`。**真实10分钟公开课片段未随仓库分发**，所以clone后库内只有4段自制样片；`reports/real_ext_v1/` 报告仍在，但 `real_ext_v1` 视频与索引只在组长本机。

**只改前端时**才需要Node 24.21：`cd web; npm ci; npm run dev`（或 `npm run build` 重建 `web/dist`；正常演示直接托管仓库里的 `web/dist`，不需要Node/npm）。

> 说明：`data/videos.json` 虽在Git中，但索引与样片不在；因此clone后首次启动 `启动演示.bat` 会提示“库内没有视频”。这是预期行为，按上面第3步补齐即可。旧文档里的 `E:\python`、`C:\db\node.exe`、`D:\TimeSeek_venv` 是本机路径示例，组员请用 `.venv` 或自己的环境。

### 2.4三步验收（设计书第01节）

1. **视频库** `/`：点“导入视频”，选 `samples/local/new_demo.mp4`（40秒，知识蒸馏/剪枝/量化）。等待阶段 `probe → asr → ocr → index` 走完变“已就绪”。（也可直接使用已建库的demo / lecture_main / blind_test。）
2. **工作台** `/watch/{id}`：输入自己的话，例如 `为什么训练变好了，新数据却更差`。查看前三条证据卡（时间、来源、原话/画面、关键帧、分数），点击卡片/“回到原片”回到原视频位置。
3. **仅画面词 + 四模式对照**：在demo或lecture_main里搜 `Early Stopping`（口播没有念过），切换 `仅语音asr` 与 `语音+画面fusion` 观察差异；再到 `/experiments` 看冻结测试的四模式对比与逐题明细。


### 2.5配套讲义与AI助教

- **配套讲义（把长视频变成一本书）**：在工作台右上角或视频卡片点「配套讲义」→ `/handout/{id}`。按课件关键帧（OCR页）成章，每章给课件原文 + 老师原话（按时间，保留识别原文）+ 关键帧 + 时间范围；与任何课件页不重叠的口播进入“衔接与补充口播”；附录含课后自测（只给题面与时间提示；只取有答案且对应本视频课件页的题，demo 6题、主片12题）。**严格抽取、不含生成式改写**；可下载HTML（自包含关键帧，内置打印样式，浏览器“打印 → 另存为PDF”）/ Word / Markdown。页面按书的版式排版：封面、目录、章节扉页、每章课件原页与原文段落、课后自测、版权页；展示层只做去重、加标点与中西文间距，不改写词句。章末「回到这段原片」和课后自测“去看看”都带时间点，点开直接定位到对应秒；助教出处和计划回看同理。讲义顶部有“课后自测”直达，学习计划结果里也有“做课后自测”；目录和章节/自测锚点都会滚到书里对应位置。
- **AI助教 · 知识点闯关（默认）**：顶栏「AI助教」→ `/assistant`。按配套讲义的章分成板块，先看「这一节的知识点」，再做基础题；**基础题一次全对才过关并解锁下一章**，答错会先给原文依据（可回看原片），再练一轮。基础题由本地规则从课件原文生成（定义匹配、判断、原文识别），不接大模型；知识点与答案均可回到原文。
- **进阶题（可选，外接API）**：每章过关后可点「来一道进阶题」，由**外接大模型API（默认DeepSeek `deepseek-chat`）**根据本章知识点生成，标注「进阶」与模型名，作答后给出原文依据；不计入过关。需要联网与本地 `.env` 里的API Key（见 §2.2.1）；没配Key、断网或额度不足只影响进阶题，基础闯关不受影响。页面在未配置Key时会禁用按钮并说明原因。
- **问一句 / 排个计划（二级入口）**：页面右上角保留。答疑只摘录/引用原文、弱证据只给线索、无证据拒答；可附 ≤2000字同学回答做评议；计划按章排到每天并检查预算。5个本地规则角色与同学回答评议仍在二级页面和接口中，默认闯关页不显示。
- **运行边界**：讲义、基础题、问一句、排计划均由本地规则完成，可离线使用；进阶题（可选）通过**外接** API生成，需要网络与本地API Key。进阶题属于生成式，可能有偏差，页面明确提示“以视频原文为准”。接口：`GET /api/videos/{id}/practice`、`POST /api/videos/{id}/practice/extension`。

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
docs/                     设计评审、设计书原文、交接包参考、答辩PPT源（build_ppt_v3.py及图表/配图脚本）、图表素材与答辩文档等
  _work/media/              样片生成脚本、讲稿、幻灯片源（可重建）
  PROGRESS.md               开发记录（真实命令/结果/失败/证据）
  交付材料/                  提交材料（docx/pptx/zip，见其 README_提交前必读.md）
```

---

## 4. 系统怎么工作

### 4.1两条提取路径（统一为整数毫秒、左闭右开）

- **语音**：PyAV解码为16k单声道 → faster-whisper `small`（zh, beam=3, vad_filter, 词时间戳）→ 语句；>10秒的长句按词时间切短。音轨起点偏移只补一次；夹到 `[0,D)`。
- **画面**：按2秒节拍取“首个达到采样时刻的真实PTS帧”；320×180灰度平均绝对差 ≥0.04或距上次保留 ≥10秒则保留该帧（首帧必留）；最长边 ≤1600做RapidOCR（分数 ≥0.55）；行按行排序；连续保留帧规范化文本相同 → 合并为一页（保留首图、延长区间）；空页截断旧页。**纯页码行**（`1/4`、`第3页`）保留在原始 `lines` 记录中，但不参与检索文本/同页合并判定（避免页码OCR抖动把同一页拆成两页）。
- **证据单元**：每条ASR语句 `aN`，每个非空OCR页 `oN`；过长的文本按384 token / 重叠32切块编码，向量行 → 单元映射存 `row_ids.json`。
- **时间窗**：宽12s、步长6s，从0开始，**第一个末端到达D的窗口即停止**（90s → 14窗，最后 `[78000,90000)`，与T01一致）。ASR按语句中点入窗；OCR按显示区间与窗口正长度相交入窗。

### 4.2四模式与融合（与交接包参考实现一致）

| 模式 | 窗内最高分 | 说明 |
| --- | --- | --- |
| `keyword` | 各单元与查询的字符二元组Jaccard最大值 | 单字查询双方按单字；空集取0；零分不返回（确定性基线，无模型） |
| `asr` | 窗内ASR单元最高BGE余弦 | 只看语音 |
| `ocr` | 窗内OCR单元最高BGE余弦 | 只看画面 |
| `fusion` | 两路都有：`0.8×max + 0.2×min`；只有一路：取该路原分 | 较强通道决定主证据，另一路作同窗上下文 |

排序：分数降序 → 锚点升序 → 窗口起点升序 → 单元ID。锚点：ASR=语句起点；OCR=`max(画面开始, 窗口开始)`。`seek_ms = max(0, anchor − 1000)`。去重：同一主单元或锚点相距 <8000ms跳过。阈值：未校准/低于本模式阈值为 `weak`，否则 `ok`；无候选 `empty`。**四模式共用同一 `SearchService`**（网页与 `scripts/evaluate.py` 同一条检索函数）。

> 实测发现（已写进报告）：fusion的“单通道取原分”会让同一OCR页在**没有ASR的窗口**得分（如0.521）高于**有ASR但另一路较弱**的窗口（`0.8×0.521 + 0.2×0.31 = 0.48`），因此fusion可能选到同页更靠后的窗口；命中区间不变但锚点可能后移（例：demo的 `Early Stopping`：ocr锚点46s，fusion锚点48s）。这是设计公式的真实行为，保留并报告。

### 4.3索引版本、缓存与恢复

- `config_hash` = 流水线配置（模型修订号、ASR/OCR/向量参数、窗宽/步长/去重/预播/融合权重、`pipeline_version`）的SHA-256前16位。它同时是索引与阈值校准的身份。
- `POST /api/videos` 按文件SHA-256去重：处理中→返回原任务；已就绪且配置一致→200 `cache_hit=true`；已失败/中断→返回失败任务，走重试入口；配置变化→新rev重跑（旧rev保持可读直到新rev发布）。
- 每个rev目录写 `asr.jsonl`/`asr.meta.json`、`ocr.jsonl`/`ocr.meta.json`、`frames/`、`units.jsonl`、`windows.jsonl`、`vectors.npy`、`row_ids.json`、`manifest.json`。**重试复用同rev已验证阶段**（如OCR失败后重试不重跑ASR）。只有全部校验通过才在一个SQLite事务里替换units/frames/windows、切 `active_rev`、把job置 `ready`。
- 启动时：`processing` → `interrupted`（可重试）；`queued` → 重新入队。单进程单worker；Uvicorn只起1个。
- 任务失败：`error_code` + 中文 `error_message` + `warnings`；`data/videos/{id}/{rev}/error.json` 存traceback（`data/logs/pipeline.log` 有全过程）。

### 4.4主要接口（与 `docs/handoff/contract.json` 一致；扩展字段标 *）

| 方法/路径 | 说明 |
| --- | --- |
| `GET /api/health` | 版本、离线标记、三项就绪、ASR/向量设备 |
| `POST /api/videos`（multipart `file`） | 新建202 / 复用200：`{video_id, job_id, cache_hit}`；413过大、415非H.264/AAC MP4、503模型未就绪 |
| `GET /api/videos`、`GET /api/videos/{v}` | 视频库倒序、视频详情（含 `active_rev`、`channels`、`latest_job`） |
| `GET /api/jobs/{j}` | 状态/阶段/已用时间/`error_code`/`error_message`*/`warnings`/`retryable` |
| `POST /api/videos/{v}/retry` | 202新任务；活跃中/已就绪409 |
| `GET /api/videos/{v}/media` | 支持 `Range`：200/206/416 + `Content-Range` |
| `GET /api/videos/{v}/timeline?rev=` | ASR语句 + 关键帧（含图URL与OCR文本） |
| `GET /api/videos/{v}/frames/{f}?rev=` | 仅已登记JPEG（`rev` 必填） |
| `POST /api/videos/{v}/search` | `{query, mode, top_k, rev?}` → `{rev, mode, status, elapsed_ms, hits[]}` |
| `GET /api/experiments/latest` | 最近完整实验：`metrics[]` + `trials[]`；无则 `state=empty`；扩展 `thresholds/config/calibration/split/notes`* |

错误统一 `{code, message, retryable}`：404未知ID/版本；409未就绪/通道不可用（显式 `asr`/`ocr` 模式缺通道）/状态冲突；422校验；413过大/过长；415不支持媒体；503模型未就绪。前端会丢弃过期搜索响应（AbortController + 序号），播放器只在点击时设置 `currentTime = seek_ms/1000`、`seeked` 后尝试 `play()`，不在 `timeupdate` 中反复seek。

### 4.5实验口径

- **数据**：dev = demo 8题 + lecture_main 16题 = 24题（正例18 + 无答案6）；test = blind_test 30题（正例24 = exact/paraphrase/screen/mixed各6，无答案6）。**开发与测试按视频分开**（dev视频：demo/lecture_main；test视频：blind_test）。
  > 相对设计书“8道开发题”的调整：demo只有4页/90秒，8题定阈值过不稳；把同样只用于dev的lecture_main 16题并入开发集（共24题），仍严格遵守“测试视频不参与调参”。blind_test的30题在冻结前没有用于任何调参。
- **校准**：对每个模式，候选阈值 = 开发题首条最终分的去重值 + 比最大值高0.001的一档；目标 = `[正例(首条命中且top1≥阈值) 比例]` 与 `[无答案(top1<阈值 或 空) 比例]` 的算术平均；同分取较高阈值；缺正例或无答案样本则阈值 `null`（未校准）。阈值按 `config_hash` 记录在 `reports/calibration.json`；online搜索只有在索引 `config_hash` 与校准一致时才应用，否则 `weak`。
- **冻结测试**：`--frozen` 必须已有 `calibration.json` 且 `config_hash` 当前有效；每模式先热身一遍（不计时），再逐题重复3次取中位延迟；检索结果来自最后一次。逐题保存 `predictions.jsonl`（含top3锚点/证据ID/分数/延迟），`summary.json` 存24个 `metric`（4模式 × all/exact/paraphrase/screen/mixed/absent）。
- **指标**：Hit@1 / Hit@3（锚点落入任一标注区间 `[a,b)` 即命中；空结果算未命中；包含weak候选——检索指标基于未拒答的原始排序）；首条定位误差（首个锚点到最近区间距离，区间内0；仅统计有返回的正例，`missing` = 正例空结果数）；无答案误报率 = absent中 `status=ok` 占比（weak/empty不算误报）；正例拒答率 = 正例中weak/empty占比；延迟中位数/P95（毫秒）。分母为0写 `null`，界面显示“—”。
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

说明：`index_video` 走与网页上传**相同的** `UploadService` + `Queue` + `Pipeline`；完成后写 `data/videos.json` 别名映射。同一别名指向不同文件时必须 `--replace`，不会默默覆盖；别名已存在同文件会更新到当前rev。`evaluate` 使用已建库视频（不会重新解析）；`--questions/--videos/--reports-dir` 可覆盖默认路径。

### 样片怎么来（GitHub下载 / 重建）

**GitHub仓库**：4段mp4（约77MB）不在Git历史里，放在 [Release `v1.0-samples`](https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples)（4个附件）。下载后放到 `samples/local/` 同名位置即可；`samples/manifest.json` 里有SHA-256可校验。**课程提交ZIP内含这4段样片**，无需另外下载。

**或本地重建**（需要联网TTS，或已有音频缓存）：
```powershell
& $vpy _work/media/build_samples.py            # 依赖 edge-tts；幻灯片用 PIL + 微软雅黑；ffmpeg 用 imageio-ffmpeg
```
样片生成脚本、讲稿 `scripts.json` 位于 `_work/media/`；`samples/manifest.json` 记录实际时长、每页起止毫秒、讲稿与SHA-256。详见 `samples/README.md`。**样片为自制 + 合成语音，仅用于课程项目开发/演示，不是真实课堂。**

---

## 6. 测试与验收证据

- `pytest -q`：**81项全部通过**（输出存`reports/pytest.txt`）。覆盖：T01–T06、融合公式与边界、参考夹具10例、媒体Range解析、上传去重/缓存/重试/故障、队列与中断恢复、API契约（11个基础接口+6个学习功能接口、统一错误体、状态码、SPA路由兜底）、评测指标与校准、冻结守卫、experiments/latest；`tests/test_handout_assistant.py`7项（讲义HTML/Word/Markdown、五角色答疑、同学回答评议/拒答、学习计划覆盖/复盘日；自测按标注页归章、按最忙一天判预算、复盘时长计入总时长）；`tests/test_extra_stats.py`4项（MRR@3右端点、rank、多区间最近距离、边界错例）；`tests/test_practice_extension.py`11项（外接API的配置、调用、缓存、错误与输出校验，返回模型元数据、多轮计算题拒绝与非文本选项拒绝，不访问真实网络）；`tests/test_check_new_features.py`1项（HTTP-only报告不把未运行的pytest或浏览器检查算作本次结果）。
- `docs/handoff/check_ranking.py --module app.services.rank` → **10/10 passed**（`reports/check_ranking.txt`）。
- 模型自检：`scripts.doctor --offline` **8/8通过**（`reports/doctor.txt`；BGE 512维单位范数、RapidOCR读字、Whisper本地加载、PyAV探测）。
- 真实模型端到端：`reports/e2e/e2e_20261222_235223.json`（**26/26**：真实HTTP启动→上传39.96s新片→73.3s解析→四模式/证据/关键帧/Range→重复上传缓存命中→停服重启复用）；服务日志同目录。
- 真实demo：`samples/local/demo.mp4` 90.000s，4页，OCR页0-20/20-46/46-66/66-90s（采样节拍导致45→46、65→66的1s观测延迟；标注按真实内容0-20/20-45/45-65/65-90）；ASR 5段。

### 冻结测试结果（run_id `test_frozen_v1`，blind_test 30题：24正例 + 6无答案）

| 模式 | Hit@1 | Hit@3 | 无答案误报 | 正例拒答 | 首条误差中位数 | 延迟中位 / P95 |
| --- | --- | --- | --- | --- | --- | --- |
| keyword | 75.0% | 95.8% | 0/6 | 16.7% | 0 ms | 6 / 8.0 ms |
| asr | 70.8% | 87.5% | 0/6 | 41.7% | 0 ms | 36 / 39.1 ms |
| ocr | 79.2% | 95.8% | 0/6 | 8.3% | 0 ms | 36 / 39.6 ms |
| **fusion** | **83.3%** | **100%** | **0/6** | **4.2%** | 0 ms | **37 / 40.6 ms** |

分题型Hit@1：仅画面题asr 16.7% vs ocr 100% vs fusion 83.3%；两路上下文fusion 100%；改述题ocr 83.3% > fusion 66.7%；原词题keyword/asr 100%。阈值：keyword 0.090909、asr 0.626074、ocr 0.460282、fusion 0.482824（dev 24题校准，见 `reports/calibration.json`）。失败样例（bt06/bt09/bt10的“ok但首条错”、bt13唯一weak、fusion窗口效应、ASR错字、阈值迁移）见 `交付材料/07组_TimeSeek知识时光机_项目文档.docx` 与 `reports/test_frozen_v1/predictions.jsonl`；`reports/question_audit.md` 为54题标注核查（11道仅画面题关键词0泄入ASR；5道exact因ASR同音错字未逐字匹配，未改题）。

## 7. 配置（`config.json`）

| 键 | 含义 | 当前值 |
| --- | --- | --- |
| `offline` | 离线模式：设置HF/Transformers离线环境变量，模型仅本地加载 | `true` |
| `asr` | 模型仓库、device、compute_type、language、beam_size、vad_filter | whisper-small, cpu, int8, zh, 3, true |
| `ocr` | 采样2000ms、强制10000ms、判页差0.04、置信度0.55、最长边1600 | 如左 |
| `embedding` | bge-small-zh-v1.5、cpu、查询前缀、块384/重叠32、归一化 | 如左 |
| `rank` | 窗12000/步6000、去重8000、预播1000、强权重0.8、top_k 3、thresholds | 如左（阈值由校准覆盖） |
| `max_upload_bytes` / `max_duration_ms` | 1GiB / 60分钟 | 首版上限 |
| `models_dir`/`data_dir`/`reports_dir`/`web_dist` | 相对工程根的路径 | models/data/reports/web/dist |

`config_hash` 会随以上流水线相关字段和 `pipeline_version` 改变；改了参数后请重跑 `index_video` 与 `--calibrate`（旧报告仍保留可读，但实验页会显示最新完整报告）。`config.json` 里没有密钥。

## 8. 已知限制与未验证项（写报告/答辩时请照实说）

1. **样片是合成的**：自制PowerPoint风格幻灯片 + edge-tts合成讲解，非真实课堂。真实课堂的噪声、口音、拍摄角度、板书、动画、小字/公式OCR等均**未验证**；本实验的OCR准确率偏高（干净白底、大字），不能外推到真实录像。
2. **样本量小**：dev 24、test 30（每题型6题；1题≈4.2个百分点），只作趋势参考；Hit@1的Wilson 95% CI：fusion 64.1–93.3%、ocr 59.5–90.8%、keyword 55.1–88.0%、asr 50.8–85.1%，模式间差异不显著、未做显著性检验；无答案误报率仅6题分母。
3. **开发集包含16道lecture_main题**（设计书原为demo 8题）；测试视频blind_test未参与任何调参/选择（除标注外）。
4. **fusion的窗口效应**（见 §4.2）：单通道窗口保留原分，可能让fusion选到同页更靠后的窗口或让OCR-only窗口得分高于两路融合窗口；Hit@k仍按区间判断，但首条误差可能受影响。
5. **keyword是大页Jaccard**：整页文字越长，Jaccard越低（demo的 “Early Stopping” 仅0.19）；它是基线，不代表关键词检索的最佳实现；未见得适合所有场景。
6. **ASR有错字**：主片男声把“过拟合”写成“过你何”、“正则化”写成“政策化”、“训练集”写成“训练极”、“梯度”写成“T度”，盲测片段还混入繁体；demo中“换一批样本”被写成“可怀一批样本”。5道exact题因此未在ASR中逐字出现（二元组覆盖0.67–0.93，4道仍语义命中），题面按讲稿保留未改；模型为 `small`、zh固定，未做热词/纠错。尝试过领域 `initial_prompt`（3段50s对比，`_analysis/asr_prompt_test.txt`）提升有限，为保持冻结索引一致未采纳。
7. **OCR页码过滤是工程后处理**：纯页码行保留在 `lines_doc` 原始记录，但检索文本不含；这是为了避免页码抖动拆页（实测有效），属于相对设计书的一处小增强（`pipeline_version=1.1`）。
8. **阈值校准偏弱/迁移有限**：每模式仅24道dev（其中6无答案）。选定阈值fusion 0.482824、ocr 0.460282、asr 0.626074、keyword 0.090909。敏感性：fusion在0.433–0.533之间test结果稳定（正确接受20/24、误报0/6），降到0.383才3/6误报；asr降0.05可把正确接受从13提到16且test仍0误报（dev选的阈值对test偏保守）。迁移样例：new_demo上“知识蒸馏”首条本就命中正确页（12.0s，0.469），但低于fusion阈值0.483 → weak。另有3道“ok但首条错”（bt06/bt09/bt10），阈值只能提示“证据是否强”，不能替代人工核对。
9. **自由生成式问答未纳入核心链路**；未提供登录/多人/云端；没有“正确率”意义上的概率，相似度只是排序分。
10. **CPU延迟**：本机（i7-14650HX，未用GPU，期间可能有并行负载）实测：40s新片整体解析73.3s；12:37主片ASR 360.5s + OCR 57.7s（14页、14次OCR）+ 索引0.7s ≈ 7分钟；8:56盲测片ASR 154.8s + OCR/索引 ≈ 199s（与并行任务抢CPU，偏高）。瓶颈为CPU Whisper-small（约2–8× 实时，负载影响大）；服务检索预热后30–100ms（keyword ≈ 6ms），服务重启后首次检索含BGE冷加载约5–13s。真实60分钟上限视频未实测。
11. **数据核验边界**：题目区间由样片生成时间轴 + 实际ASR/OCR核对；`screen` 题已自动检查英文/数字关键词未出现在ASR转写；但语义关联不能100%排除；`question_audit.md` 如实列出全部flags。
12. **组号、成员、分工与个人贡献**已按项目组确认填入：07组，侯烁（组长/项目负责人）、单议（语音与画面证据管线）、李新宇（前端与证据交互）、杨子谦（测试、运行与材料复核）；组号、姓名、学号与分工见项目文档、PPT、运行说明、分工表与四份个人贡献说明。个人贡献说明打印前由本人核对并手写签名。

## 9. 数据与模型许可

- 模型：`faster-whisper-small`（MIT，模型卡见HuggingFace）、`BAAI/bge-small-zh-v1.5`（MIT）、`RapidOCR`（Apache-2.0）。随包不附权重，按 `models/models.json` 的仓库/修订号获取。
- 样片：自制课件与edge-tts合成语音（Microsoft神经语音，仅课程演示用途），未使用任何真实课程录像或第三方素材；详见 `samples/README.md`。若用于公开传播，请替换为自己的录音或取得许可的素材。
- 项目中未包含令牌/密钥/私人视频；`config.json` 无敏感信息。

## 10. 引用设计书与课程材料

- 原始设计书（GPT产出）与交接包在 `docs/` / `docs/handoff/`；评审意见：`docs/设计评审与选题评估.md`。
- 考核说明原件：`../期末考核说明.pdf`（项目外，工作区根目录）。
- 设计书原文第19节“交给下一位AI的开发指令”即本工作的起点。
