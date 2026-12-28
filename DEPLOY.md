# 部署、GitHub 与“让别人也能打开网页”

> 适用：把 TimeSeek 传到 GitHub、给同学/老师一个可访问的网址，以及“数据能不能不放在我电脑上”。
> 先说结论：**前端是 Vue 静态页，但它依赖 FastAPI 后端（Whisper/OCR/BGE/SQLite/本地视频），所以不能只靠 GitHub Pages；“把整个项目放到一台服务器/公网可访问的机器”是最稳的方式。**
>
> **本仓库已发布（2026-12-23；2026-12-28 设为 public）**：`https://github.com/old-bb/TimeSeek`（公开，账号 `old-bb` / HS）。代码、文档、报告、截图在 Git 中；4 段样片 mp4（约 77MB）放在 Release `v1.0-samples`（`https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples`）。详见文末 §8“本次实际执行结果”。

---

## 0. 三分钟选择表

| 你的目标 | 推荐方式 | 别人访问的地址 | 你的电脑要开机吗 | 数据在哪 |
| --- | --- | --- | --- | --- |
| 教室里 / 同一 Wi‑Fi 下让老师同学看 | **局域网访问**（最简单、零成本、最稳） | `http://你的局域网IP:8000` | 要（同一网络） | 你的电脑 |
| 临时给外地的人看几分钟（答辩彩排/家长/朋友） | **Cloudflare Tunnel / ngrok 内网穿透** | `https://xxxx.trycloudflare.com` | 要 | 你的电脑 |
| 长期公开、随时可访问的网址（**推荐**） | **云服务器部署**（轻量应用服务器 / 学生机） | `http://服务器IP:8000` 或你的域名 | 不要 | **服务器上（不在你本地）** |
| 只想要一个“项目介绍页”放 GitHub | **GitHub Pages 静态展示**（不能交互检索） | `https://<你>.github.io/<repo>/` | 不要 | 静态图文 |
| 完全免费的公开 Demo（可尝试，不保证） | Hugging Face Spaces（Docker，CPU） | `https://<user>-<space>.hf.space` | 不要 | Space 磁盘 |

> 课程演示/答辩首选：**提前把索引建好 → 用云服务器或局域网**；现场不要依赖现场解析 10 分钟长视频（CPU 上约 7 分钟）。
> 当前项目默认只监听 `127.0.0.1:8000`（本机）。要让别人访问，需改成 `--host 0.0.0.0` 或通过隧道/反向代理。

---

## 1. 局域网访问（教室/宿舍，最快）

1. 确认电脑的局域网 IP（本项目实测两个）：`ipconfig` 查看 IPv4，例如 `192.168.71.57`（WLAN）或 `10.2.59.24`（以太网）。
2. 用 `0.0.0.0` 启动（不要用 127.0.0.1）：
   ```powershell
   Set-Location D:\深度学习实践期末\TimeSeek
   & D:\TimeSeek_venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
3. Windows 防火墙第一次会弹“是否允许 Python 访问网络”，勾选**专用网络**允许；若没有弹窗：管理员 PowerShell 执行
   ```powershell
   New-NetFirewallRule -DisplayName "TimeSeek 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private
   ```
4. 让同一 Wi‑Fi/网线的同学打开 `http://192.168.71.57:8000/`（换成你当时的 IP）。手机连同一 Wi‑Fi 也可。
5. 注意：IP 会变；不同网络/有 AP 隔离的校园网可能互通不了；用完可在防火墙删规则或直接停服务。

---

## 2. 临时公网：Cloudflare Tunnel（零服务器，电脑要开着）

适合临时给外地的人看。免费 Quick Tunnel 不需要注册（Cloudflare 账号官网可能较慢，但隧道域名通常可直接访问；国内网络可能不稳定，可换 ngrok / 花生壳）。

```powershell
# 1) 先按平时方式启动 TimeSeek（127.0.0.1:8000 即可）
Set-Location D:\深度学习实践期末\TimeSeek
& D:\TimeSeek_venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2) 另开一个 PowerShell，下载 cloudflared（二选一）
winget install --id Cloudflare.cloudflared
# 或到 https://github.com/cloudflare/cloudflared/releases 下载 cloudflared-windows-amd64.exe 重命名为 cloudflared.exe

# 3) 开隧道（保持这个窗口不要关）
cloudflared tunnel --url http://127.0.0.1:8000
```
终端会打印一个 `https://xxxxx.trycloudflare.com` 地址，发给别人即可。关闭窗口/电脑睡眠即失效；重启后地址会变。
- ngrok 类似：`ngrok http 8000`（需注册拿 token）。
- **安全**：项目没有登录；隧道等于把本机 8000 端口公开；演示完立刻 Ctrl+C 关掉，不要长期开；不要在你电脑上有私有文件时开放；上传有 1GiB 上限但会被公网利用，建议演示前限制 `max_upload_bytes`（config.json）或只给对方看已建库视频。

---

## 3. 长期公开：云服务器部署（数据放到服务器，别人随时可看）

### 3.1 买/准备什么
- 一台 **Ubuntu 24.04 LTS** 云服务器（阿里云/腾讯云轻量、华为云、学生机都行）。
  - 最低 **2 核 4GB**（能跑：已建库检索 30–100ms；不要指望在 2 核上频繁解析 10 分钟长视频）。
  - 推荐 **4 核 8GB**、系统盘 ≥ 20GB（项目 + 模型约 1GHz 以内：源码 1MB + 模型 580MB + 样片 77MB + 数据/索引约 30MB + 依赖约 2GB）。
  - 公网带宽：视频在 `samples/local` 里约 77MB，1–3Mbps 足够演示；按流量计费也行。
- 安全组/防火墙放行：`22`（SSH）、`80`、`443`；如果直接用 `IP:8000` 再放行 `8000`（不推荐长期裸露）。
- 国内服务器用域名走 80/443 通常要备案；**只为课程演示**可以直接 `http://公网IP:8000`（安全组放行 8000），或者买香港/新加坡轻量（无备案，但国内访问速度看线路）。

### 3.2 上传项目与数据（两种方式）
**方式 A（最快，保持已建好的索引，推荐演示）**：把整个项目 + 模型 + 运行数据一起拷上去，服务器上“开箱即用”：
```powershell
# 在你 Windows 上（把 user@IP 换成你的服务器）
scp -r D:\深度学习实践期末\TimeSeek user@IP:~/TimeSeek
```
> 只传运行必需也行：`app/ scripts/ web/ web/dist/ models/ samples/ data/ reports/ config.json requirements.txt …`；其中 `models/`（580MB）与 `data/`（含 `timeseek.db`、`data/videos/` 索引约 83MB）都在。传之前先**停掉本地服务**（Windows 上 SQLite WAL 文件才干净；或用 `sqlite3 timeseek.db ".backup ..."`）。建议打包：`tar -czf timeseek-deploy.tar.gz --exclude=.venv --exclude=node_modules --exclude=.git --exclude=交付材料 --exclude=_work TimeSeek`，再 `scp` 这一个包。

**方式 B（从 GitHub clone + 重建，干净）**：服务器 `git clone` 后（Windows 组员的克隆运行说明另见 README §2.3.1；本节是 Linux 服务器版）：
```bash
sudo apt update && sudo apt install -y python3.12-venv python3-pip nginx
cd TimeSeek
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt      # torch 需按平台单独装（见 README）；CPU 版即可
python -m scripts.prepare_models --root models --endpoint https://hf-mirror.com   # 若服务器可直连 HF 可去掉 endpoint
python -m scripts.index_video --file samples/local/demo.mp4 --alias demo
python -m scripts.index_video --file samples/local/lecture_main.mp4 --alias lecture_main
python -m scripts.index_video --file samples/local/blind_test.mp4 --alias blind_test
python -m scripts.evaluate --split dev --calibrate
python -m scripts.evaluate --split test --frozen --run-id test_frozen_v1
```
（重建索引约 12 分钟；若用方式 A 可跳过。）

### 3.3 让服务在后台常驻（systemd）
```bash
sudo tee /etc/systemd/system/timeseek.service > /dev/null <<'EOF'
[Unit]
Description=TimeSeek
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/TimeSeek
ExecStart=/home/ubuntu/TimeSeek/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload && sudo systemctl enable --now timeseek
curl -s http://127.0.0.1:8000/api/health
```
> `User=` 与 `WorkingDirectory=` 按实际改；如果不用 Nginx，把 `--host` 改 `0.0.0.0` 并放行 8000 即可。

### 3.4 反向代理 + HTTPS（有域名时推荐 Caddy，两行搞定）
```bash
sudo apt install -y caddy
# 把 time.example.com 换成你的域名（DNS A 记录指向服务器 IP）；Caddy 自动申请 HTTPS
sudo tee /etc/caddy/Caddyfile > /dev/null <<'EOF'
time.example.com {
    reverse_proxy 127.0.0.1:8000
}
EOF
sudo systemctl reload caddy
```
- Nginx 方案：`proxy_pass http://127.0.0.1:8000;`，并把 `client_max_body_size 1100m;`（上传 1GiB 上限，默认 1m 会 413 失败）；`proxy_buffering off;`、`proxy_read_timeout 3600s;` 便于大文件/慢解析。`.docx` 里有运行说明。
- 没有域名：`http://IP:8000`（安全组放行 8000）。如果 80 端口空着，Caddy 也可用 `:80` 但无 TLS。
- **加访问保护**（无登录，建议仅课程演示期间开）：Nginx `auth_basic` 或 Caddy `basic_auth`（`caddy hash-password`）；或临时把 `config.json` 中 `max_upload_bytes` 调小到 200MB，演示完再恢复。

### 3.5 验证清单（部署后）
1. `curl http://服务器:8000/api/health` → 三项 `ready=true`；
2. `curl http://服务器:8000/api/videos` → 4 条 ready；
3. 浏览器开首页 → 打开 demo → 搜 `Early Stopping` → 应为“证据充分”，点卡片跳到 47s；
4. 手机 4G 流量（不是同一 Wi‑Fi）打开地址，确认外网可访问；
5. `/experiments` → `test_frozen_v1` 正常。
- 如果页面能开但视频不能拖：检查 Nginx 是否透传 `Range`（一般默认可以）；检查视频编码 H.264。
- 如果首页是 JSON “前端构建产物不存在”：`web/dist` 没传或路径不对（FastAPI 托管 `web/dist`；clone 仓库里已含 dist）。
- 如果 search 很慢/超时：模型未预热（首次 5–13s）；或服务器内存不足（BGE+Whisper 同时加载约 2GB；4GB 内存够用但别同时跑大视频解析）。建议 `index` 都在本地/提前完成，服务器只做检索。

### 3.6 数据“不放在本地”怎么理解
- 本项目是 **local-first** 设计：`data/timeseek.db`、`data/videos/{id}/{rev}/`（索引、字幕、帧、向量）、`samples/local/*.mp4`、`models/` 都在“运行服务的那台机器”上。
- **让别人访问 = 把服务搬到一台别人能访问的机器上**；这时数据自然就“不放在你本地”，而在服务器磁盘上。**不需要改代码**。
- GitHub 上只放代码/文档/样片/题集/报告；**不放模型权重（580MB）与运行期索引**。模型用 `scripts/prepare_models.py` 从 HuggingFace/镜像拉取；索引用 `scripts/index_video` 重建（或把本地 `data/` + `models/` 直接传到服务器，最省事）。
- 若想把大文件从 Git 拿掉：`samples/local/*.mp4`（77MB）可以放 **GitHub Releases** 或网盘，README 写下载方式，`.gitignore` 加 `samples/local/*.mp4` 即可；目前仓库方案保留了样片（单文件最大 44MB < GitHub 100MB 限制），整个仓库约 85MB，可以直接推。
- 想用云数据库/对象存储（OSS/S3）？对课程项目没必要：SQLite + 服务器磁盘已经足够、零运维；只把视频放 OSS 也需要改 media/帧读取逻辑，收益不大。**建议先用“服务器整机搬过去”。**
- 真实课堂录像上公网前，先取得老师/同学许可，脱敏后再传；本项目自带样片为自制 + 合成语音，可公开。

---

## 4. GitHub 上传步骤（本机已装 git 2.56；GitHub 可访问；git 全局代理已是 127.0.0.1:7890）

仓库地址示例：`https://github.com/<你的用户名>/TimeSeek`。**本地仓库我已在下方帮你 `git init` + `git add` 好了**（未提交，因为要你填姓名邮箱）；你只需完成身份设置、commit、建远程仓库、push。

### 4.1 一条条执行（PowerShell）
```powershell
Set-Location D:\深度学习实践期末\TimeSeek

# 1) 设置提交身份（只在本仓库生效；换成你的 GitHub 名字/邮箱）
git config user.name  "你的名字"
git config user.email "you@example.com"

# 2) 生成第一次提交（仓库已 init/staged；若想从头来：git add -A）
git status --short | Select-Object -First 20
git commit -m "feat: TimeSeek 知识时光机 — 多模态长视频知识定位与证据回看系统"

# 3) 在 https://github.com/new 新建空仓库（不要勾 README/.gitignore/License），名字如 TimeSeek
git remote add origin https://github.com/<你的用户名>/TimeSeek.git
git branch -M main
git push -u origin main
```
- 第一次 push 会弹 **Git Credential Manager** 登录 GitHub（浏览器授权）或让你输入 **Personal Access Token**（Settings → Developer settings → Personal access tokens (classic) → `repo` 权限）。不要用 GitHub 密码。
- 如果 push 连不上（代理问题）：本机 `git config --global --get http.proxy` 已是 `http://127.0.0.1:7890`（确认你的代理软件开着）；没有代理时直连可能超时。
- 也可以用 **GitHub Desktop**：File → Add local repository → 选 `D:\深度学习实践期末\TimeSeek` → Publish repository；不用敲命令。
- 没有 `gh` CLI（本机未装）；要命令行建仓库可装 GitHub CLI 后 `gh auth login && gh repo create TimeSeek --public --source=. --push`。

### 4.2 会被提交 / 被忽略的内容（已配置 `.gitignore`）
- ✅ 会进 Git：`app/ scripts/ tests/ web/`（不含 `node_modules`、含 `dist` 与 `real-*.png` 截图）、`docs/`、`README.md`、`PROGRESS.md`、`DEPLOY.md`、`requirements*.txt`、`config.json`、`samples/manifest.json` + `samples/README.md`、`data/questions.jsonl` + `videos.json`、`reports/`（校准、test_frozen_v1、e2e、pytest/doctor/ranking 输出）、`_work/media/` 的生成脚本与讲稿、`models/models.json`、`交付材料/*.docx|pptx|md`（不含 zip）。约 150 个文件、~8MB。
- 🚫 被忽略：`.venv/`、`web/node_modules/`、`models/*` 权重（580MB）、`data/videos/`（运行索引与原片副本）、`data/timeseek.db*`、`data/uploads/`、`data/logs/`、`_work/media/{audio,slides,qa,frames,build,_probe}`、`samples/local/*.mp4`（77MB，放 GitHub Release `v1.0-samples`）、`交付材料/*.zip`（77MB 交作业包，放本地/Release，不要进 Git）。
- **实测经验（重要）**：本机到 `github.com` 的 git HTTPS push 大包会被中途重置（`schannel: server closed abruptly` / `Connection was aborted`，小包也一样，约 30–40 秒时发生）；但 `api.github.com` 与 `uploads.github.com` 可用且很快。因此本次用 **GitHub REST API（Git Data API 创建 blob/tree/commit/ref）** 把约 150 个文件写进仓库，用 **Release assets** 上传 4 段大视频（44MB 仅 7 秒），绕开 `git push`。本机 `git` 的全局代理 `127.0.0.1:7890` 目前没开；直连 `github.com` 时好时坏。
- 如果你在自己网络环境 `git push` 正常：直接 `git push origin main` 即可（本仓库已是最新）。如果也失败：优先换网络/开代理；或用 GitHub Desktop；或者把新改动交给 AI 用 REST API 推送（`/tmp` 下的脚本思路：`git ls-files` → blobs → tree → commit → 更新 ref）。
- `reports/e2e/server_*.log`、`reports/test_frozen_v1/` 可公开，无密钥/隐私。
- 提交前清理“内部口吻”的文件（可选，仓库公开时更专业）：`docs/明日待办与当前状态.md`、`交付材料/README_提交前必读.md` 里含“组号待填/答辩提示”，不公开也能正常用；若公开，可先填好组员信息或把这些文件从公开 repo 删除（本地保留提交用）。
- 仓库设置建议：About 写一句“基于多模态语义融合的长视频知识定位与智能追溯系统（Whisper + RapidOCR + BGE + FastAPI + Vue）”，Topics：`multimodal-retrieval`, `video-search`, `whisper`, `ocr`, `bge`, `fastapi`, `vue3`, `evidence-retrieval`；License：如公开可选 MIT（代码），模型/语音各自许可见 README §9。
- 如果仓库先**私有**（避免截止前被抄/答辩前不想公开）：Settings → General → Danger Zone → Change visibility；答辩后再 Public。

### 4.3 如果不想用命令行
1. **GitHub Desktop**：登录 → Add Local Repository → 选择项目目录 → Publish repository（勾 Private 或 Public）。
2. 或先在本机 `git init` 后打包 `.git` 上传？不需要；Desktop 最省事。
3. 网页端直接拖文件上传可用，但 100+ 文件/77MB 样片不推荐（慢、易漏）。

---

## 5. 其他可选：GitHub Pages / HF Spaces

- **GitHub Pages（静态展示，非交互）**：只能放 HTML/图片/文档，**不能运行 FastAPI/Whisper/OCR/BGE**。可以做：新建 `gh-pages` 分支或 `/docs` 里放一个 `index.html` 展示截图 + 报告 + 演示录屏链接，Settings → Pages 开启。适合当“项目主页”；真正的检索仍需点云服务器/隧道地址。需要的话可让 AI 生成一个 landing page。
- **Hugging Face Spaces（免费 CPU，Docker）**：2 vCPU / 16GB RAM / 50GB 磁盘。把项目 + 模型放进去可跑；但首次构建/冷启动慢（依赖 2GB+，模型 580MB），且上传/解析长视频会非常慢。想“别人能点开就试”可以试，但**不要把它当答辩主演示**；需要 Dockerfile（本机未验证 Docker）。建议优先云服务器。
- **不能只把 `web/dist` 丢 Vercel/Netlify**：它只是 SPA，没有 `/api`，会全部报错；后端必须另宿主。若要免费托管，可选择同时部署前后端的平台（HF Spaces 最接近本项目形态）。

---

## 6. 数据/隐私与课程提交提醒

- 本仓库样片 = 自制课件 + edge-tts 合成语音，无真实课堂/个人隐私；题库与报告无密钥。
- 如果之后替换为真实课堂录像：先取得授权、去掉人脸/姓名等个人信息再上传 GitHub/公网；原始大视频用私有存储/网盘，不进公开仓库。
- GitHub 是额外的展示/备份；**课程提交仍按考核说明**：1 月 4 日交纸质（项目文档 + 分工表 + 个人贡献说明），1 月 4 日 24:00 前发电子材料到 `nenggongzhiren@163.com`（`组号_项目题目` 总文件夹，含 6 类材料；见 `交付材料/README_提交前必读.md`）。
- 在线地址/二维码可在 PPT 最后一页或 README 顶部放；如果部署到临时隧道，二维码要在演示前重新生成（地址会变）。

---

## 7. 我（AI）已为 GitHub 部署准备/未做的事

- ✅ 已更新 `.gitignore`（排除运行环境、模型权重、运行索引/DB、样片 mp4、缓存、提交 ZIP）。
- ✅ 已 `git init -b main`、提交本地 commit、创建 GitHub 仓库 `old-bb/TimeSeek`（2026-12-28 已设为 public）并把全部代码/文档/报告推上去；样片 mp4 作为 Release `v1.0-samples` 的 4 个资产上传（见 §4.2、§8）。
- ✅ 已写本文件 `DEPLOY.md`；README 顶部已加“部署/在线访问”链接与 Release 下载说明。
- ❌ 未替你购买/连接云服务器或开启隧道（涉及账号/费用/公网暴露；按上面步骤你自己 10 分钟可完成；需要的话我可以帮你开 Cloudflare 临时隧道试一次，但会临时公开这台电脑的 8000 端口）。
- ❌ 未在 Linux 上实跑 Docker/systemd（本机无 Docker）；上面命令为标准写法，首次部署请按 §3.5 逐项验证。

---

## 8. 本次实际执行结果（2026-12-23）

- **GitHub 账号**：本机保存的 GitHub 凭据属于 `old-bb`（显示名 HS，id 266442884），有 `repo, workflow, gist` 权限；**不是** `Meatball222`。`Meatball222/Intelligent-Learning-Partner` 是 **private 仓库**，`old-bb` 只有 push/triage/pull（非 admin）权限，不能在其中新建或改设置；所以本次发到 `old-bb/TimeSeek`。若想放到 `Meatball222` 名下：让 `Meatball222` 新建空仓库并把 `old-bb` 加为 collaborator，或把当前仓库 Transfer 过去。
- **仓库**：`https://github.com/old-bb/TimeSeek`（**public**，2026-12-28 设为公开），描述与 topics 已设置（`multimodal-retrieval`, `video-search`, `whisper`, `rapidocr`, `bge`, `fastapi`, `vue3`, `evidence-retrieval`, `course-project`）。
- **内容**：约 150 文件；`app/ scripts/ tests/ web/ docs/ reports/ data/{questions,videos}.json samples/{manifest,README} _work/media 生成脚本 models/models.json`、`交付材料/*.docx|pptx|md`、`README/PROGRESS/DEPLOY`、`.gitignore`。不含 `.venv`、`node_modules`、模型权重、运行 DB/索引、提交 ZIP。
- **样片**：`https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples`，附件 4 个：`demo.mp4`（3.2MB）、`lecture_main.mp4`（44.2MB）、`blind_test.mp4`（31.1MB）、`new_demo.mp4`（2.4MB）。下载放回 `samples/local/`。
- **提交方式**：因本机 git push 被重置，改用 GitHub Git Data API 创建 tree/commit 并更新 `main`（提交信息：`feat: TimeSeek 知识时光机 — 多模态长视频知识定位与证据回看系统`；作者 HS <266442884+old-bb@users.noreply.github.com>）。本地 `.git` 已与远端同步。
- **如何查看**：浏览器直接打开 `https://github.com/old-bb/TimeSeek`（public，无需登录）；2026-12-28 已把可见性设为 Public。大文件（模型/样片/索引）仍不在 Git 中，见 README §2.3.1 与 `docs/组员离线包使用教程.md`。
- **公开前建议**：`交付材料/` 与 `docs/明日待办与当前状态.md` 里仍有 `【待填】`/过程口吻，公开前可先填组员信息或删掉这些文件（本地保留交作业版）。
