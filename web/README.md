# TimeSeek 知识时光机 · 前端（`web/`）

> 基于多模态语义融合的长视频知识定位与智能追溯系统 —— 前端五页面：
> **视频库 `/`** · **证据工作台 `/watch/:id`** · **配套讲义 `/handout/:id`**（新增）· **AI 助教 `/assistant`**（新增）· **实验报告 `/experiments`**。

> AI 助教默认是「知识点闯关」：基础题、问一句、排计划都走本地规则；每章过关后的选做「拓展题」走外接 DeepSeek API（需联网与项目根目录 `.env` 中的 API Key，`.env` 不提交）。未配置 Key 或断网只影响拓展题，基础闯关照常。
>
> 技术栈：Vue 3 + TypeScript + Vite（手写配置、原生 CSS 变量、无 UI 库、无外部字体/图标/网络请求）。
> 生产构建由 FastAPI 在 `http://127.0.0.1:8000` 同源托管（`web/dist`，`base: '/'`，history 回退）。

---

## 1. 技术栈与锁定版本

| 包 | 版本 | 说明 |
| --- | --- | --- |
| `vue` | 3.5.48 | 运行时框架（`<script setup>` + Composition API） |
| `vue-router` | 4.6.5 | `createWebHistory()`；`/`、`/watch/:id`、`/handout/:id`、`/assistant`、`/experiments`、404 |
| `vite` | 7.3.8 | 构建与开发服务器（Node ≥20.19；本机 Node v24.21） |
| `@vitejs/plugin-vue` | 6.1.2 | SFC 编译 |
| `typescript` | 5.9.3 | 严格模式（`strict` / `noUnusedLocals` / `verbatimModuleSyntax`） |
| `vue-tsc` | 3.4.4 | `npm run typecheck`，与 TS 5.9 组合验证通过 |

> npmmirror 上已有更新的大版本（Vite 8 / TypeScript 7 / vue-router 5），本项目**有意锁定**上表这组已实测互相兼容的稳定版本，避免工具链大版本变动风险。
> `web/.npmrc` 已写入 `registry=https://registry.npmmirror.com`，`npm install` 会走镜像；也可 `npm_config_registry=https://registry.npmmirror.com npm install`。
> 依赖数量很少：`npm install` 共 52 个包（含传递依赖）。

---

## 2. 快速开始

本机环境：Node 在 `C:\db\node.exe`，npm CLI 在 `C:\db\node_modules\npm\bin\npm-cli.js`（`npm.ps1` 被执行策略禁用，请用 `node npm-cli.js` 或 `npm.cmd`）。在 `web/` 目录执行：

```powershell
# 安装依赖（.npmrc 已指向 npmmirror）
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' install

# 类型检查（vue-tsc --noEmit）
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' run typecheck

# 生产构建 → web/dist（构建前自动清空旧产物）
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' run build

# 开发服务器：http://127.0.0.1:5173，/api → http://127.0.0.1:8000
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' run dev

# 预览构建产物：http://127.0.0.1:4173，/api 同样代理到 8000
& 'C:\db\node.exe' 'C:\db\node_modules\npm\bin\npm-cli.js' run preview
```

也可直接 `npm install` / `npm run build` / `npm run typecheck`（只要 `node`、`npm` 在 PATH 中）。

### 与真实后端联调

1. 后端由 lead 在 `127.0.0.1:8000` 启动（FastAPI，同源托管 `web/dist` + `/api`）。
2. **生产模式**：直接访问 `http://127.0.0.1:8000/`。`npm run build` 后刷新即可，FastAPI 会读取最新 `dist`（无需重启服务；已实测 `index.html` 指向最新 hash 产物）。
3. **开发模式**：`npm run dev`，Vite 把 `/api` 代理到 `127.0.0.1:8000`；`/watch/{id}`、`/experiments` 由 Vite history fallback 处理。
4. 直接刷新 `/watch/{id}`、`/watch/{id}?q=...` 已用真实后端实测通过。

### 环境变量

| 变量 | 作用范围 | 默认 | 说明 |
| --- | --- | --- | --- |
| `VITE_API_BASE` | 构建期 | `/api` | 可选。仅当 API 不在同源 `/api` 时覆盖（如 `VITE_API_BASE=http://127.0.0.1:8000/api`）。一般**不需要**。`media_url` 仍优先后端返回值。 |
| `PORT` / `HOST` | 仅 `dev-mock-server.mjs` | `8000` / `127.0.0.1` | mock 监听端口；**平时建议 `PORT=8010`**，不要占用真实后端 8000。 |
| `MOCK_EXPERIMENTS` | 仅 `dev-mock-server.mjs` | `ready` | 设为 `empty` 时 `/api/experiments/latest` 返回空状态，用于走查「尚未运行实验」页。 |
| `EDGE_PATH` | 仅 `scripts/ui-capture.mjs` / `ui-e2e.mjs` | Edge 默认路径 | 截图/E2E 使用的本机 Edge。 |
| `npm_config_registry` | npm | `.npmrc` 的 npmmirror | 可临时覆盖源。 |

> Vite dev/preview 的代理目标固定为 `http://127.0.0.1:8000`（见 `vite.config.ts`）；改端口时需同时改此处（或直接用生产同源模式）。

---

## 3. 路由与深链

| 路由 | 页面 | 说明 |
| --- | --- | --- |
| `/` | 视频库 `LibraryView` | 上传/拖拽、上传进度、任务轮询、状态卡片、重试、空状态 |
| `/watch/:id` | 证据工作台 `WatchView` | 播放器、字幕/关键帧、提问检索、证据卡、失败/处理中状态 |
| `/experiments` | 实验报告 `ExperimentsView` | empty 指引 / ready 全量报告（核心对照、分题型矩阵、逐题明细） |
| 其它 | 404 `NotFoundView` | 返回视频库 / 实验报告 |

- `createWebHistory()`，无 hash；FastAPI 对未知非 `/api` 路径回退 `index.html`。
- **深链** `/watch/:id?q=<问题>&mode=<keyword|asr|ocr|fusion>`：`q` 自动填入输入框；**若带非空 `q`，时间轴就绪后会自动执行一次检索**（仅首次，方便实验页「查看视频」直接复现；也供截图/E2E 使用）。`mode` 若当前视频不可用会回退到 `fusion`/`keyword`。手动清空 `q` 后不会自动检索。
- 文档标题随路由与视频名更新（`视频库 · TimeSeek 知识时光机`、`<视频名> · 证据工作台 · …`）。
- 404 页面：`/:pathMatch(.*)*`。

---

## 4. 页面与功能清单

### 4.1 `/` 视频库

- 品牌 Hero：标题「把长视频，变成可以回看的证据」+ 价值说明 + 主操作 **导入视频**；空状态/有视频时均提供拖拽区；支持**全窗口拖入**（`dragenter/over/leave/drop`，遮罩提示「松开鼠标，导入视频」）。
- 上传：隐藏 `<input type="file" accept=".mp4,video/mp4">`；`POST /api/videos`（`FormData` 字段 `file`，XHR 带真实上传进度）。前端先校验 `.mp4` 扩展名；上传失败读取 `{code,message,retryable}` 并展示 `message`；支持取消（`AbortController` → `xhr.abort()`）；上传组件卸载时中止并清理定时器。
- 上传成功拿到 `{video_id, job_id, cache_hit}` 后：本地占位卡片立即出现 → 每秒轮询 `GET /api/jobs/{job_id}` → `ready`/`failed`/`interrupted` 立刻停止轮询并刷新列表；组件卸载清 `setInterval`。
- 卡片：
  - 封面：就绪视频用 `<video preload="metadata" muted playsinline>` + `#t=0.1` 取首帧（`loadeddata` 后淡入）；未就绪/失败/取帧失败退化为**首字 + 时长**渐变占位（6 套主题，按 id/name 哈希），不依赖不存在的 `poster`；
  - 标题、时长 `mm:ss`、创建时间、状态徽标（排队中 / 解析中 / 已就绪 / 解析失败 / 已中断）；
  - 排队/解析中：**阶段中文 + 阶段码**（`probe`/`asr`/`ocr`/`index`）+ **已用时间**（`mm:ss`）+ 不确定进度条；**不伪造百分比**；
  - 就绪：可用通道徽标「语音 asr」「画面 ocr」；`cache_hit` 时显示「已有可复用索引」提示（处理中/就绪后均保留）；
  - 失败/中断：`error_code` + **`error_message` 优先**（缺失回退 `message`/`detail`/常见码中文兜底）+ `warnings` 列表；`retryable=false` 时重试按钮禁用并说明；`retryable=true` 显示「重试解析」；`POST /api/videos/{id}/retry` → 新 `job_id` → 继续每秒轮询；
  - 操作：就绪「打开工作台」；解析中「继续查看」（进入工作台看进度并自动等待）；失败/中断「重试解析」+「查看详情」。
- 空状态：引导导入 + 三步说明 + 样片提示（仓库 `samples/` 自制课件样片）；加载骨架；加载失败面板（错误码 + message + 重新加载 + 端口提示）。
- 轮询健壮性：单定时器 + 每任务去重（`inFlight` 保护）；`polledJobs` 只保留非终态任务；网络错误保留卡片并显示「状态刷新暂时失败，正在自动重试」；`404` 停止轮询并刷新列表；重试后本地覆盖任务避免被旧 `latest_job` 盖回去；列表短暂未包含刚上传视频时保留本地占位。

### 4.2 `/watch/:id` 证据工作台

**进入与就绪状态机**（`loading / processing / failed / ready / error`）：
- 先 `GET /api/videos/{id}`，再按 `latest_job.state` 分支：
  - `ready` → `GET /api/videos/{id}/timeline`；
  - `queued/processing` → 展示解析进度（阶段 + 码 + 已用时间 + 不确定条），**每秒轮询 `GET /api/jobs/{job_id}`**；就绪后自动重新取 Video + Timeline 进入工作台（无需刷新）；`failed/interrupted` 进入失败卡（`error_message`、`error_code`、warnings、重试按钮 + 返回视频库）；`error` 统一错误面板（404/网络/时间轴失败等，错误码 + message + 重新加载/返回）。
- 解析失败卡上的「重试解析」走 `POST /retry` → 新 `job_id` → 回到 processing 并自动轮询；`retryable=false` 时禁用按钮。
- 时间轴 `409 NOT_READY` / `404` / 网络错误均有可读错误态与重试。
- 进入页面先清空旧选中/旧定位（同路由换 id 时组件按 `$route.path` key 重挂载，状态全清）。

**左列（约 64%）**：
- `<video controls playsinline preload="metadata">`，`src = video.media_url || /api/videos/{id}/media`，带 `?v={active_rev}` 防旧缓存；视频加载失败有遮罩提示。
- 跳转反馈条（`aria-live`）：正在定位 / 已定位 + 目标 & 实际 & 误差 / 自动播放被拒提示 / 超时；`seeked` 后读回位置并校验误差 **≤ 1000 ms**。
- **定位条**：结果命中后显示 `#n 锚点时间 来源` 胶囊（画面=暖橙、语音=青绿，且都有文字标签），点击等同点击对应证据卡。
- 时间轴两个选项卡：
  - **字幕**（`utterances`）：时间 + 文本 + `当前` 高亮 + 命中证据的 `证据 n` 橙色标签；点击跳转 `start_ms` 并尝试播放；
  - **关键画面**（`frames`）：`image_url` 缩略图（失败降级「画面不可用」）、时间、OCR 文本、`当前`/证据高亮与 `证据 n` 标签；点击跳转 `pts_ms` 并尝试播放；选中 OCR 证据时自动切到本页并仅滚动列表内部到对应帧（不把整页/播放器顶出视口）；
  - `timeupdate` 只读取 `currentTime` 做**二分查找**（字幕按中点/区间、关键帧按 `pts_ms ≤ t < end_ms`）高亮当前项；**不在 `timeupdate` 中写 `currentTime`**。
- **跳转联动**（仅用户点击触发）：
  - 点击证据卡 / 「回到原片」/ 锚点胶囊 → 记录 `selectedKey` + `selectedHit` → 若元数据未就绪先等 `loadedmetadata` → `currentTime = seek_ms / 1000` → 等 `seeked` → 读回 `currentTime*1000` 校验误差；>1s 自动校正一次，仍超差则提示并保留实际位置；≤1s 后尝试 `play()`；若被浏览器拒绝 → 保留位置并提示「请点击播放器上的播放按钮」；`seeked`/元数据超时有 5s/8s 超时兜底；旧 seek 回调用 token 丢弃。
  - 选中卡片：墨色描边 + 柔和阴影 + 浅底 + 序号反白 + 「已选中」文字；`回到原片` 按钮变主色。新检索/切换数据时清空选中、展开、定位反馈与待定 seek。

**右列（约 36%）**：
- 搜索面板：输入框（placeholder「为什么训练变好了，新数据却更差」，`maxlength=200`，清空按钮，`Enter` 提交，**IME composing 时不误触**（`isComposing` / `composing` 标志 / keyCode 229 三重保护），空查询不发请求并内联提示）。
- 模式：`keyword 关键词` / `asr 仅语音` / `ocr 仅画面` / `fusion 语音+画面`（默认 `fusion`）四按钮；按 `video.channels` 禁用：
  - 缺 `asr` → 仅语音禁用；缺 `ocr` → 仅画面禁用；两者都缺 → fusion 禁用（keyword 始终可用）；**fusion 单通道仍可用**；禁用按钮带 `disabled` + `title` 原因 + 下方文字提示（如「当前视频仅含画面通道：「仅语音 asr」已禁用，融合模式将只使用画面证据。」）。
- `top_k`：1–5 下拉（默认 3，符合合同 1–10；按任务说明提供小选择）。
- 请求：`POST /api/videos/{id}/search`，body `{query, mode, top_k, rev}`（`rev` 用 timeline/active_rev）。`AbortController` 取消旧请求 + 递增请求序号；**过期响应（含 abort 边界）绝不覆盖新结果**；提交时立即清空旧结果、旧选中并进入骨架 loading；允许 loading 中再次提交（按钮保持可按、显示「检索中…」）；空结果、错误、成功状态分别处理。
- 结果：
  - `ok` → 绿色「证据充分」徽标；
  - `weak` → 暖橙「弱证据 · 请核对原文」徽标 + 说明条（未达充分标准，可能未校准或低于阈值，仅候选、不构成确定答案）；
  - `empty`（或 `hits=[]`）→「没有找到证据」空状态 + 换说法/换模式提示 + 可一键切换可用模式重试；
  - 请求失败 → 错误面板：`message` + `code` + HTTP 状态 + 按码补充建议（`NOT_READY`/`CHANNEL_UNAVAILABLE`/`MODEL_NOT_READY`/`NOT_FOUND`/网络）+ 重试 / 修改问题；空 query 走内联错误而非请求。
  - 结果头：模式、`elapsed_ms`、`rev`、命中数；失败时不会保留旧结果冒充新结果。
- 证据卡（`EvidenceCard.vue`）：
  - 默认展示：序号、来源徽标（「画面证据 ocr」/「语音证据 asr」+ 图标，文字优先不靠色）、锚点时间 `mm:ss.s`、主证据原文（source=asr → `asr_text`；source=ocr → `ocr_text`）、窗口 `mm:ss–mm:ss`、「同窗画面 / 同窗语音」上下文（另一通道存在时）、「回到原片」按钮、「详情与关键帧」、预播点；
  - 详情（按需展开）：关键帧 `<img src="/api/videos/{id}/frames/{frame_id}?rev={result.rev}">`（失败降级文案；无 `frame_id` 说明语音证据）、窗口区间（格式化 + 原始 ms）、证据锚点、`seek_ms`、主来源、三路分数 `asr`/`ocr`/`final` **三位小数** + 进度条 + 提示「相似度不是正确概率」；`window_id`/`unit_id`/`frame_id` 原始 ID；weak 时额外提示；
  - 点击整卡或按钮 = 选中 + 跳转；详情区/展开按钮 `@click.stop`，不误触发跳转；卡片高度随内容自然撑开，**不使用固定高度挡第三张卡**（右列自然流，默认 top_k=3 全部可见；页面整体滚动）。
- 首屏/响应式：1366×768 真实联调测得：播放器 `y 144..610`、输入框 `y 219..259`、首条证据卡 `top=604` 均在同一屏；两列 64.0% / 36.0%（`831px / 467px`）；`<960px` 变纵排（右侧检索区位于播放器下方）；窄屏模式按钮 2×2、卡片单列。

### 4.3 `/experiments` 实验报告

- 数据仅来自 `GET /api/experiments/latest`；**不补造任何指标/题目**，缺失字段显示 `—`。
- `state=empty`：显示「尚未运行实验」+ 两条命令（`python -m scripts.evaluate --split dev --calibrate`、`python -m scripts.evaluate --split test --frozen`，等宽代码块 + 一键复制）+ 流程说明 + 刷新指引。
- `state=ready`：
  - 运行概览：`run_id`（可复制）、`created_at`（本地时间）、`split`、阈值四模式 chips（数值保留 3 位；`null` → **未校准** + 警告；未提供 `thresholds` → **未提供** + 提示）；`notes`；可选 `config` / `calibration`（对象自动展平为键值网格，带中文标签）/ `summary`（字符串或对象）。
  - **01 核心对照表**（`group=all`）：行固定 keyword/asr/ocr/fusion（含文字+色点模式标签），列：Hit@1、Hit@3、无答案误报率、正例拒答率、首条定位误差中位数、延迟中位数 / P95、样本（正例 / 无答案 / 缺锚点）。每个比例下方标注真实分母 `正例 n=` / `无答案 n=`；`null` → `—`；命中率带 CSS 条，误报/拒答用暖橙条；缺失整行显示「未返回，不补造」。
  - **02 分题型矩阵**：行=四模式，列=exact / paraphrase / screen / mixed / absent；可切换 **Hit@1 / Hit@3**（前四列）；`absent` 列始终展示**无答案误报率**（标注「越低越好」）；每格显示百分比 + 条 + `n=`，空分母 `—`；无分题型数据时给出提示但仍保留占位。
  - **03 逐题明细**：默认展示全部（题号自然序、同题四模式相邻）；支持**模式筛选**（全部 + 四模式，含计数）、**题型筛选**（有 `type` 时出现）、**只看失败样例**（`hit1=false`，含计数）、清除筛选、`显示 x / y 题`；表格可横向/纵向滚动（表头 sticky，最大高度 640px），失败行浅红底 + 红色左边条 + `✗ 未命中` 徽标（不只颜色），`✓ 命中` 用符号+文字；列：题号、题型、问题 query（+ `video_alias`）、模式、Hit@1、Hit@3、`top_anchor`（`mm:ss.s`）、状态（充分/弱证据/无结果 + `ok|weak|empty` 代码）、错误/延迟（`error_ms`/`latency_ms`，字段存在时出现列）、查看视频、详情展开。
  - 行尾展开：`intervals_ms` 人工标注区间（格式化 + 原始 ms；无答案题显示「无标注区间」）、`hits`（TrialHit：序号、来源、锚点、主文本、`score` 三位小数）、`error_ms`/`latency_ms`/`video_alias` 以及**未知扩展字段**（自动列出）。
  - 「查看视频」→ `/watch/{video_id}?q={query}&mode={mode}`（自动填 query 并自动检索）。
  - 口径说明卡：Hit@1/Hit@3、误报率、正例拒答率、误差中位数、延迟定义 + 小样本提示。
- 加载骨架 / 加载失败（错误码 + 重试）/ 刷新失败保留旧数据并提示。

### 4.4 顶部品牌栏与健康标识

- 左侧内联 SVG 品牌标 + `TimeSeek 知识时光机`；导航「视频库 / 实验报告」（工作台归属视频库高亮）；移动端折行。
- 右侧 `HealthBadge` 每 30s 调 `GET /api/health`：`服务在线 · 离线` / `部分模型未就绪` / `后端未连接` / `服务检测中`；点击展开面板：版本、离线模式、ASR/OCR/BGE 就绪与设备、说明、手动刷新（`refresh` 带旋转态；展开时暂停轮询；`Escape`/点击外部关闭）；下拉使用 `aria-expanded`。
- 全站无外部字体、无 CDN、无外部图片；图标全部为 `src/components/Icon.vue` 内联手写 SVG。

---

## 5. 与后端的约定与容错

类型集中在 `src/types.ts`，请求封装在 `src/api.ts`（`fetch` + 统一 `ApiError`，上传用 XHR；网络错误统一转成可读中文 `NETWORK_ERROR`；输出 `code/message/retryable/status`）。

**已实现并按 lead 定稿对齐的可选扩展字段**（均为可选，缺失不报错）：

- `Job.error_message`（优先于 `error_code`；另容错 `message`/`detail`）。
- `Experiment.thresholds`（`{keyword,asr,ocr,fusion: number|null}`，容错 `{threshold|value|t|score|min}` 包装形式）、`config`、`calibration`、`split`、`notes`、`summary`。
- `Trial.type`、`intervals_ms`、`error_ms`、`latency_ms`、`video_alias`、`hits`（**TrialHit**：`{window_id, anchor_ms, seek_ms, source, score, unit_id, frame_id, asr_text, ocr_text}`，不是完整 Hit；同时容错 `score/final/scores.final`）。
- 其它未知的 trial 顶层字段会在展开区以 `key value` 形式展示。

**前端行为约定/容错**：

- 所有时间保持整数毫秒；显示格式化不改数据；仅 `video.currentTime = seek_ms / 1000`。
- `channels` 为空时：`asr`/`ocr`/`fusion` 禁用，仅 `keyword` 可用（此时 keyword 若无可检索文本也会按接口返回处理）。
- `search.status` 若为未知值：有 hits → 按 `weak` 展示（不冒充 `ok`）；无 hits → `empty`。
- 搜索错误里的 `retryable` 用于文案建议；仍保留「重试检索」/「修改问题」。
- 阈值 `thresholds`：字段缺失/为 `null` → 展示「未提供」；对象存在但某模式为 `null` 或缺键 → 「未校准」并提示。
- `experiments`：`group=all` 缺失时四模式行仍显示但全部 `—` 并提示；分题型缺失同理。
- 失败任务 `retryable=false` 时重试按钮禁用；`interrupted` 视为可重试（若 `retryable=true`）。
- 实验页排序：前端按 `question_id` 自然序 + 模式固定序（keyword→asr→ocr→fusion）排列；与后端返回顺序无关。

**联调核对结论**：真实后端返回与任务说明/`contract.json` 一致；未发现需要后端改字段的缺口。真实观察：

- `Early Stopping`（fusion，未校准）→ `weak`，3 条：`#1 f3 画面 anchor 48000 / seek 47000 final 0.521`、`#2 f4 画面`、`#3 a2 语音`；UI 正确展示弱证据说明与同窗上下文；证据卡跳转 47000ms 实测误差 0ms；关键帧 `?rev=r2` 真实 JPEG 1280×720。
- 真实 `ocr_text` 由后端 OCR 产生（空格省略，如 `早停EarlyStopping，耐心值5`），前端原样展示、不篡改证据。
- 真实后端 `channels=["asr","ocr"]`；`active_rev=r2`；`timeline=5 utterances / 4 frames`；直接刷新 `/watch/:id` 正常。
- 真实 `/api/experiments/latest` 在实验跑完前为 `empty`，页面展示运行指引（见截图）。

---

## 6. Mock 服务（仅开发用，不打包、不进 dist）

`dev-mock-server.mjs` 是**独立 Node 脚本**（仅内置 `http/fs/path/crypto`），没有被 `src/` 任何文件 import，不参与 Vite 打包；`npm run verify:dist` 会检查产物中无 mock 痕迹。

```powershell
# 推荐端口 8010，避免占用真实后端 8000
$env:PORT='8010'; node dev-mock-server.mjs
# 浏览 http://127.0.0.1:8010/（同源托管 web/dist + mock API）

# 实验页空状态
$env:PORT='8010'; $env:MOCK_EXPERIMENTS='empty'; node dev-mock-server.mjs
```

**它做什么**

- 按契约实现：`GET /api/health`、`GET/POST /api/videos`（解析 multipart `file` 文件名）、`GET /api/videos/:id`、`GET /api/jobs/:id`、`POST /api/videos/:id/retry`、`GET /api/videos/:id/media`（真 Range 206/416）、`GET /api/videos/:id/timeline`、`GET /api/videos/:id/frames/:frameId?rev=`、`POST /api/videos/:id/search`、`GET /api/experiments/latest`；错误统一 `{code,message,retryable}` 且覆盖 404/409/413/415/422 等语义（如 `NOT_READY`、`CHANNEL_UNAVAILABLE`、`ALREADY_PROCESSING`）。
- **内容尽量真实**：读取 `../_work/media/scripts.json` 与 `../samples/manifest.json` 生成字幕/关键帧/时间（manifest 有该视频时用真实 slides 起止与 narration 时间；lecture_main/blind_test 若 manifest 尚未生成则按脚本估算，重启后自动用新 manifest）；关键帧直接返回 `_work/media/slides/<key>/slide_XX.png`（缺失时回退 SVG 幻灯）；媒体直接流式返回 `samples/local/<key>.mp4`（缺失时回退 demo/new_demo）。因此 demo 的播放、seek 到 45s、关键帧都是**真实 90 秒样片**的内容，而不是纯文字假数据。
- **初始 5 条视频**：`demo-90s`（ready，asr+ocr，90s）、`lecture-main`（ready，asr+ocr）、`blind-ocr`（ready，**仅 ocr**）、`math-processing`（processing，不伪造百分比，阶段随时间 ocr→index，不会自动 ready）、`failed-sample`（failed，`ASR_FAILED` + `error_message` + warning，可重试）。
- **重试/上传流程**：重试 `failed-sample` → 新 job（queued → probe → asr → ocr → index → ready，约 6.5s；完成后变 asr+ocr 并带 demo 时间轴，可检索）；上传任意 `.mp4`（mock 不落盘）→ 新视频占位卡片，约 8s 后 ready（复用 `new_demo` 内容/媒体）；文件名含 `new_demo|demo|样片|cache|缓存|复用` → `cache_hit=true` 且约 2.6s 就绪（用于验证「已有可复用索引」提示）。
- **过期响应测试**：搜索 query 含「慢」或 `slow` 时延迟 900ms，其余约 90ms，便于在 mock 上验证快速重复提交时旧响应不覆盖新结果。
- **实验页 mock**：30 道题 × 4 模式 = 120 条 trials（6 题/题型 × 5 题型；24 正例 + 6 无答案），由确定性 PRNG 生成；所有 `metrics`（24 行 = 6 group × 4 mode）**由同一份 trials 精确计算**（含真实分母、中位数、P95、误差、missing）；包含 `thresholds/config/calibration/split/notes/summary` 与 trial 全部扩展字段，便于走查所有可选展示。**这些数字是合成演示数据，不是真实评测结果**，接口返回与页面 `notes` 中均明确标注 `MOCK`。
- **MOCK 可见标记**：mock 托管的 HTML 顶部会注入一条通栏「MOCK 演示数据 · 非真实评测 · 由 dev-mock-server 提供」；mock 的 experiments `notes` 也标注 MOCK。真实 FastAPI 托管的页面没有这条标识。
- mock 状态只在内存，重启即重置；上传内容不写入磁盘；不要把它当作真实后端或真实评测数据。

> **交付/联调注意**：真实后端运行时不要占 8000 端口启动 mock；mock 用完即关（Ctrl+C），不要留常驻进程。当前 `web/dist` 已由真实 FastAPI 验证可服务，未依赖 mock。

---

## 7. 开发检查脚本与验证记录

仅开发用；依赖本机 Edge（`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`）与 Node 24 内置 `fetch`/`WebSocket`，无额外依赖。

```powershell
# 1) 产物自检：dist 存在、无 mock 痕迹、无外链资源
npm run verify:dist

# 2) 三页截图（1366×768 视口 + 整页）+ 页面 JS 异常报告
node scripts/ui-capture.mjs --base http://127.0.0.1:8000 --prefix real
node scripts/ui-capture.mjs --base http://127.0.0.1:8010 --prefix mock --video demo-90s --query "为什么训练变好了，新数据却更差"

# 3) 真实浏览器交互断言
node scripts/ui-e2e.mjs --suite real --base http://127.0.0.1:8000 --video <video_id>
node scripts/ui-e2e.mjs --suite mock --base http://127.0.0.1:8010   # 会触发 mock 的重试/上传（只改 mock 内存状态）
```

（`npm run capture -- ...` / `npm run e2e -- ...` 等价；`ui-capture.mjs` 会自动发现第一条 ready 视频，未传 `--video` 也可。）

**最近一次验证（本机）**

- `npm run typecheck` ✅（vue-tsc 3.4.4 + TS 5.9.3，0 error）
- `npm run build` ✅（vite 7.3.8，62 modules；产物见 `dist/`）
- `npm run verify:dist` ✅（无 mock / 无外链）
- **真实后端 E2E：25 / 25 通过**（报告：`screenshots/e2e-report-real.json`）：
  - 真实 URL 自动填入 + 自动检索、状态徽标与接口 `status` 一致；
  - 1366×768：播放器 `144..610`、输入框 `219..259`、首条证据卡 `top=604`；两列 `0.640`；`<960px` 纵排；
  - 详情：窗口/锚点/预播点/三路分数（三位小数）、真实关键帧 `natural=1280×720`（`/frames/f3?rev=r2`）；
  - 点击证据：仅 1 卡选中 + `rgb(79, 70, 229)` 边框/外环；`已定位到 证据 #1 00:47.0（目标 00:47.0，误差 0 ms） · 已开始播放`；`timeupdate` 期间位置继续前进（47691→48645ms）未反复 set；选中 OCR 证据只滚动关键画面列表，`scrollY=0`、视频仍在视口内；滚动页面时品牌栏 `top=0` 吸顶正常；
  - 输入法 `compositionstart` + Enter 不检索；`compositionend` + Enter 发起新检索并清空旧选中/展开/反馈；空查询内联报错不发请求；无页面 JS 异常。
- **mock 边界 E2E：28 / 28 通过**（报告：`screenshots/e2e-report-mock.json`）：
  - 仅 ocr 视频：asr 按钮禁用 + 文字提示，fusion 仍返回证据；直接 API asr → 409 `CHANNEL_UNAVAILABLE`；
  - `empty` 状态与换模式按钮；含「慢」的过期慢响应不覆盖后发 `Early Stopping` 结果；
  - 实验页：核心表 4 行、数值与接口一致、阈值 4 项、矩阵 4×5 且 Hit@1/Hit@3 切换、120 行、仅语音筛选 30 行、只看失败 71 行且全带 `✗ 未命中`/红行、展开含 intervals/hits/error_ms/latency_ms、清除恢复 120 行、查看视频链接带 q/mode；
  - 失败卡片 error_code/error_message/warnings/重试；重试后 UI 记录到 `is-queued → is-processing → … → is-ready`（约 6.7s）且卡片变可用通道 + 打开工作台；API 侧 active_rev/channels 更新；
  - 选择 `samples/local/new_demo.mp4` 触发上传（进度条出现）→ 新卡片 → 2.6s 就绪 → 显示「已有可复用索引 cache_hit」；无页面 JS 异常。

---

## 8. 截图归档（`web/screenshots/`）

> 真实后端截图不含任何 mock 标记；mock 截图顶部带「MOCK 演示数据 · 非真实评测」通栏，仅用于走查，**不是评测证据**。

| 文件 | 来源 | 说明 |
| --- | --- | --- |
| `real-library.png` / `real-library-full.png` | 真实后端 | 视频库（1366×768 / 整页） |
| `real-watch.png` / `real-watch-full.png` | 真实后端 | 工作台：`?q=Early Stopping&mode=fusion` 自动检索；未校准时 weak 状态 |
| `real-watch-seek.png` | 真实后端 | 点击首条证据后：视频 00:48、绿色定位反馈（目标 00:47.0 / 误差 0 ms）、锚点条选中、关键画面高亮、选中卡 + 详情 |
| `real-watch-detail.png` | 真实后端 | 滚动到选中证据卡：选中边框、关键帧、窗口/锚点/预播点、三路分数 |
| `real-experiments.png` / `real-experiments-full.png` | 真实后端 | 实验报告 ready（dev 校准 → test 冻结后的真实指标 + 逐题明细） |
| `real-experiments-empty.png` / `real-experiments-empty-full.png` | 真实后端 | 实验尚未运行时的空状态与运行命令 |
| `real-watch-query2.png`（如有） | 真实后端 | `?q=为什么训练变好了，新数据却更差` 的校准后结果 |
| `mock-library.png` / `mock-library-full.png` | mock | 5 条 mock 视频：解析中 / 就绪 / 失败 / 仅画面 / 长视频 |
| `mock-watch.png` / `mock-watch-full.png` | mock | 工作台：强证据 + ASR 主证据 + OCR 同窗上下文 + 自动展开关键画面 |
| `mock-experiments.png` / `mock-experiments-full.png` | mock | 实验 ready 全量样例（合成指标） |
| `mock-experiments-failures.png` | mock | 「只看失败样例」筛选结果（红行 + ✗ 未命中） |
| `mock-experiments-detail.png` | mock | 展开逐题详情：标注区间、hits、error_ms/latency_ms |
| `e2e-report-real.json` / `e2e-report-mock.json` | — | 上述交互断言明细（通过/失败/页面异常） |

> 截图会在真实实验就绪后重截 `real-experiments*.png`、校准后的 `real-watch*.png` 与 4 条视频的 `real-library*.png`，以最新文件为准。

---

## 9. 交付注意 / 已知限制

- **真实后端上传/重试**：为避免污染真实视频库，真实后端上**未**由前端自动触发上传/重试（lead 的 `scripts/e2e_check.py` 会真实上传 `new_demo` 验证后端）；上传（XHR + FormData `file` + 进度 + 取消）与重试（新 job → 每秒轮询 → ready/failed/interrupted）已在 mock 上用真实浏览器端到端验证（见 `e2e-report-mock.json`）。前面 `POST /api/videos` 与 `/retry` 的真实响应字段与 mock 一致，前端按契约处理。
- **自动播放被浏览器拒绝**：真实 E2E 的 Edge 带 `--autoplay-policy=no-user-gesture-required`，因此实测走了「已开始播放」分支；被拒分支（保留位置 + 提示点击播放按钮）已实现并由逻辑/代码检查覆盖，未在真实浏览器用默认自动播放策略单独观察。设计上 `seeked` 后的 `play()` 可能因异步失去用户手势而被拒，此时 `seekFeedback` 显示暖橙提示，不会重置位置。
- **长视频（lecture_main / blind_test）**：mock 若在 manifest 生成前启动，会按脚本估算字幕/关键帧时间；真实后端一律以 `/timeline` 为准。真实联调时 `lecture_main` 为 `ready,r1`、`blind_test` 处理中/中断，均由真实后端驱动 UI（截图 `real-library.png` 可见真实「解析中」「已中断」状态）。
- **实验页真实 ready 数据**：截图/断言曾用 mock 全量走查所有扩展字段与交互；真实实验写入后重截 `real-experiments*.png` 并核对数值/分母与接口一致（见最终汇报）。
- **依赖安装提示**：新版 npm 会提示 `esbuild install-scripts not yet covered by allowScripts`（本机 `npm install` 退出时带该 warning）；esbuild 平台二进制随 optionalDependencies 安装，`npm run build` 正常。若在别的机器上遇到 esbuild 二进制缺失，可执行 `npm rebuild esbuild` 或允许该安装脚本后重装。
- `node_modules/` 不进提交包（见 `.gitignore`）；`dist/` 与 `screenshots/` 保留。`dev-mock-server.mjs`、`scripts/` 仅开发用，不会进入 `dist`。
- 若修改前端后需生效：在 `web/` 重新 `npm run build`（FastAPI 无需重启；刷新页面即可）。无后端改动、无 `app/` / `data/` / `samples/` / `scripts/`（项目根）改动。
- 若后续接口字段有变化：集中在 `src/types.ts` 与 `src/utils/labels.ts`（标签/错误码映射）调整；可选字段均按“有则展示、缺失不报错”实现。

---

## 10. 目录结构

```
web/
├─ index.html                 # 入口 HTML（/favicon.svg、/src/main.ts）
├─ package.json / package-lock.json / .npmrc
├─ vite.config.ts             # base:'/', dev+preview 的 /api → 8000 代理
├─ tsconfig.json
├─ dev-mock-server.mjs        # 仅开发用 mock（8010；不打包）
├─ public/favicon.svg
├─ scripts/
│  ├─ ui-capture.mjs          # CDP 截图（1366×768 + 整页）
│  ├─ ui-e2e.mjs              # CDP 交互断言（real / mock 套件）
│  └─ verify-dist.mjs         # dist 自检（无 mock、无外链）
├─ screenshots/               # 真实 + mock 截图、E2E 报告
├─ dist/                      # npm run build 产物（FastAPI 托管）
└─ src/
   ├─ main.ts / App.vue / router.ts / style.css
   ├─ api.ts / types.ts
   ├─ components/ AppHeader.vue HealthBadge.vue Icon.vue VideoCover.vue VideoCard.vue EvidenceCard.vue
   ├─ views/ LibraryView.vue WatchView.vue ExperimentsView.vue NotFoundView.vue
   └─ utils/ format.ts labels.ts
```

---

*TimeSeek 前端 · 只呈现可回看的证据，不生成无出处的答案。*


---

## 11. 2026-12-27 视觉与文案升级（本轮改动）

**设计方向：暖纸 / 墨色 / 朱砂的「阅览室与放映机」编辑风**，取代原先偏 SaaS 模板的靛蓝渐变卡片风。

- 色彩：纸色 `#f3eee4` / 卡片 `#fbf9f4` / 墨色 `#1f1c17` / 朱砂主操作 `#b5452c`；语音证据青绿、画面证据赭石、融合深蓝；去掉渐变光斑与紫蓝大按钮。
- 字体：大标题改用本机 **Source Han Serif SC Heavy（思源宋体 Heavy）**；正文 Noto Sans SC；数字/时间用 Georgia / Cascadia Mono；不引入任何外部字体或网络资源。
- 顶栏：极简品牌标（墨色时钟 + 播放 + 朱砂点）、文字导航 + 当前下划线；健康状态收为轻量圆点胶囊。
- 视频库：编辑式 Hero（两行宋体大标题 + 馆藏统计）；卡片改为「真实首帧封面 + 宋体标题 + 极简通道标签 + 文字链打开工作台」，去掉重复的“时长/创建于/索引已就绪/可用通道”等小字；封面占位改为深色放映卡（真实首帧加载后仍显示真实画面）。
- 证据工作台：保留 64/36 两栏；搜索区更聚焦（宋体标题、48px 输入框、下划线式四模式切换、去掉 `Enter`/`top_k`/模式英文代码等小字）；证据卡改为墨色选中描边、圆形序号、来源徽标、较大正文、极简同窗上下文；按钮改为「回到原片」「详情与关键帧」；详情内隐藏原始 ID 与 raw ms，只保留窗口/锚点/跳转起点/来源与三路分数。弱证据横幅文案收敛。
- 实验报告：改为编辑式数据页（宋体大标题、无卡片壳的细线表格、史册式数字）；去掉 `01/02/03` 编号、`group = all`、`trials · 120 行`、`config/calibration/summary` 等英文小标签与重复口径段落；主表隐藏每格重复的 `正例 n=`（样本列保留真实分母）、模式英文代码；配置快照 / 校准记录改为 `<details>` 折叠（默认收起）；`指标说明` 保留。
- 清除 AI 风格小字：全站隐藏 `.eyebrow` 眉标；删除「TimeSeek · 本地视频知识库」「提问定位」「评测与校准」等 kicker、`kbd Enter`、`按 Enter 提交`、`返回证据数 top_k` 等；必要的数据标签（分母、分数、阈值、口径）保留。
- 文案：`检索证据`→`检索`、`跳到证据`→`回到原片`、`查看详情与关键帧`→`详情与关键帧`、`原始字幕`→`字幕`、`命中锚点`→`定位`；弱证据说明改为一句。
- 验证：`npm run typecheck`、`npm run build` 通过；真实后端 UI 走查 **26/26**（`screenshots/e2e-report-real.json`；含“刷新列表不丢已加载的真实封面”回归断言），mock 套件 **28/28**（`screenshots/e2e-report-mock.json`）；真实截图 `real-*.png` 全部重截；无页面 JS 异常；390px 设备视口无横向溢出（CDP 实测 `scrollWidth=390`）。
- 测试脚本同步：`scripts/ui-capture.mjs` / `ui-e2e.mjs` 的断言同步新文案与墨色选中态；未改后端、未改数据/实验指标。


### 11.1 2026-12-27 下午修复：点「刷新」后真实封面退回占位字的问题

- 现象：视频库首屏封面显示真实首帧；点击「刷新」后封面变成深色首字占位卡（李 / N / 从 / 模）。
- 根因：`VideoCover.vue` 的 `watch(() => [props.video.id, props.video.active_rev], ...)` 返回新数组。Vue 3 对 getter 返回的新数组按引用比较，**每次列表刷新**（`videos.value` 被新对象替换）都会触发回调，把 `ready=false`；但 `<video>` 元素并未重新加载（`readyState=4`、未报错），`loadeddata` 不会再触发，于是 `is-video-ready` 永远为 false，`v-if="!ready"` 的首字占位一直显示。旧版浅色渐变占位也在，只是不明显；换成深色放映卡后暴露。
- 修复：watch 源改为原始字符串 `` `${props.video.id}@${props.video.active_rev ?? ''}` ``，只有身份/索引版本真的变化才重置；`src` 带 `?v=rev`，版本变化时仍会重新加载并触发 `loadeddata`。
- 验证：新增 `ui-e2e.mjs` 回归断言「刷新列表不丢已加载的真实封面」，CDP 实测刷新前后 `coversReady` 均为 5/5、同一 `<video>` 元素保持 `readyState=4`；真实套件 **26/26**。浏览器若缓存了旧 `index.html`，需 **Ctrl+F5** 一次才能拿到新 JS（`index-n3HIcZm0.js`）。


### 11.2 2026-12-27 下午：同窗画面 OCR 噪声展示清理

- 用户反馈：李宏毅课程片段（Simplification 1 页）里「同窗画面」把 0/1 网格的几十行 OCR 原文全铺出来，又长又丑。
- 新增 `src/utils/text.ts` 的 `tidyOcrText()`：**仅展示层**清洗——丢掉纯数字/符号行、单/双字符碎片（L / T / xi / xN…）和重复行，保留有信息的文字并拼成一段；不修改 `hit.ocr_text`、索引、检索或任何指标。
- `EvidenceCard.vue`：OCR 主证据、同窗画面（OCR context）、详情关键帧说明都走 tidy；同窗画面超过 110 字符时默认 3 行截断并提供「展开全文 / 收起」。
- `WatchView.vue`：左侧「关键画面」列表的 OCR 文本与图片 alt 同步 tidy；`ExperimentsView.vue`：逐题明细展开后的 OCR hits 文本同步 tidy。
- 效果：`receptive field` 的同窗画面从 30+ 行变为一行「Simplification 1 3 x3 x3 weights Receptive field」（见 `_analysis/shots/v2/ocrfix-watch-full.png`）。
- 复验：真实套件 **26/26**、mock 套件 **28/28**；新 dist 为 `index-Bg-ogN_K.js` / `index-CIcYQcmr.css`。
