# TimeSeek 一键演示启动脚本（Windows PowerShell，兼容 5.1 / 7）
# 用法：双击项目根目录的「启动演示.bat」；或在 PowerShell 执行：
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_demo.ps1
# 行为：自动找可用 Python → 检查依赖 → 检查模型 → 起 8000 后端 → 等 /api/health → 查视频库 → 开浏览器。
# 可用环境变量 TIMESEEK_PY 指定 Python 解释器（如 D:\TimeSeek_venv\Scripts\python.exe）。
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root

Write-Host ''
Write-Host '  TimeSeek 知识时光机 · 一键演示' -ForegroundColor DarkYellow
Write-Host '  ----------------------------------------' -ForegroundColor DarkGray

# ---------- 1) find Python ----------
function Test-Py([string]$exe) {
    if (-not $exe) { return $false }
    if (-not (Test-Path -LiteralPath $exe)) { return $false }
    & $exe -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}
$cands = @()
if ($env:TIMESEEK_PY) { $cands += $env:TIMESEEK_PY }
$cands += @(
    (Join-Path $root '.venv\Scripts\python.exe'),
    (Join-Path $root 'venv\Scripts\python.exe'),
    'D:\TimeSeek_venv\Scripts\python.exe'
)
foreach ($name in @('python', 'py')) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source) { $cands += $cmd.Source }
}
$py = $null
$fallback = $null
foreach ($c in $cands) {
    if (-not (Test-Py $c)) { continue }
    if (-not $fallback) { $fallback = $c }
    & $c -c "import fastapi, uvicorn, faster_whisper, rapidocr_onnxruntime, sentence_transformers, av, numpy, cv2" 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $py = $c; break }
}
if (-not $py) {
    if ($fallback) {
        Write-Host "[1/5] 找到 Python 但依赖不完整：$fallback" -ForegroundColor Yellow
        Write-Host '       请在项目根目录安装依赖（首次一次）：' -ForegroundColor Yellow
        Write-Host "       & '$fallback' -m pip install -r requirements.txt" -ForegroundColor Gray
        Write-Host '       注：torch / torchvision 需按平台单独装（CPU 版即可），见 requirements.txt 注释与 README §2.1。' -ForegroundColor Gray
        Write-Host '       若你用 .venv：先 .venv\Scripts\Activate.ps1，再 pip install -r requirements.txt。' -ForegroundColor Gray
    } else {
        Write-Host '[错误] 没找到可用的 Python（>=3.10）。' -ForegroundColor Red
        Write-Host '       请安装 Python 3.12，并在项目根目录建虚拟环境；例如：' -ForegroundColor Yellow
        Write-Host '       py -3.12 -m venv .venv' -ForegroundColor Gray
        Write-Host '       然后重新运行本脚本（会自动使用 .venv\Scripts\python.exe）；' -ForegroundColor Gray
        Write-Host '       或设置环境变量 TIMESEEK_PY=D:\你的venv\Scripts\python.exe 再运行。' -ForegroundColor Gray
    }
    Read-Host '按回车退出'
    exit 1
}
Write-Host "[1/5] Python：$py" -ForegroundColor Green
Write-Host '[2/5] Python 依赖：通过' -ForegroundColor Green

# ---------- 3) models ----------
$need = @(
    'models\faster-whisper-small\model.bin',
    'models\faster-whisper-small\config.json',
    'models\bge-small-zh-v1.5\model.safetensors',
    'models\bge-small-zh-v1.5\config.json'
)
$missing = @()
foreach ($f in $need) { if (-not (Test-Path -LiteralPath (Join-Path $root $f))) { $missing += $f } }
if ($missing.Count -gt 0) {
    Write-Host '[错误] 模型权重缺失（约 580 MB；GitHub 仓库不包含权重）。' -ForegroundColor Red
    Write-Host '       请联网后执行（首次下载一次，之后可离线）：' -ForegroundColor Yellow
    Write-Host "       & '$py' -m scripts.prepare_models --root models --endpoint https://hf-mirror.com" -ForegroundColor Gray
    Write-Host "       & '$py' -m scripts.doctor --offline" -ForegroundColor Gray
    Write-Host '       或向组长要已下载好的 models\ 文件夹，放到项目根目录。' -ForegroundColor Gray
    Read-Host '按回车退出'
    exit 1
}
if (-not (Test-Path -LiteralPath (Join-Path $root 'web\dist\index.html'))) {
    Write-Host '[错误] 找不到 web\dist\index.html。请运行：cd web; npm ci; npm run build' -ForegroundColor Red
    Read-Host '按回车退出'
    exit 1
}
Write-Host '[3/5] 模型与前端构建：通过（web/dist 已构建，正常演示无需 Node/npm）' -ForegroundColor Green

# ---------- 4) start backend if needed & health ----------
$port = 8000
$healthUrl = "http://127.0.0.1:$port/api/health"
$healthy = $false
try {
    $r = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 3
    if ($r.StatusCode -eq 200) { $healthy = $true }
} catch { }
if ($healthy) {
    Write-Host "[4/5] 服务已在 http://127.0.0.1:$port 运行" -ForegroundColor Green
} else {
    Write-Host "[4/5] 正在启动后端（首次加载模型约 5–15 秒）..." -ForegroundColor Cyan
    Start-Process -FilePath $py -ArgumentList @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', "$port") `
        -WorkingDirectory $root -WindowStyle Minimized | Out-Null
    for ($i = 0; $i -lt 90; $i++) {
        Start-Sleep -Milliseconds 1000
        try {
            $r = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 2
            if ($r.StatusCode -eq 200) { $healthy = $true; break }
        } catch { }
    }
    if (-not $healthy) {
        Write-Host '[错误] 90 秒内后端未就绪。请查看最小化的 uvicorn 窗口；或先运行 scripts.doctor --offline。' -ForegroundColor Red
        Read-Host '按回车退出'
        exit 1
    }
    Write-Host '[4/5] 后端已就绪' -ForegroundColor Green
}
try {
    $h = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 5 | ConvertFrom-Json
    $asr = if ($h.asr_ready) { '就绪' } else { '未就绪' }
    $ocr = if ($h.ocr_ready) { '就绪' } else { '未就绪' }
    $emb = if ($h.embed_ready) { '就绪' } else { '未就绪' }
    Write-Host "[5/5] 健康检查：ASR $asr · OCR $ocr · BGE $emb" -ForegroundColor Cyan
} catch {
    Write-Host '[5/5] 健康检查返回异常，但服务已在响应；继续打开页面。' -ForegroundColor Yellow
}

# ---------- data / index status & guidance ----------
$videoCount = -1
try {
    $vj = Invoke-WebRequest -Uri "http://127.0.0.1:$port/api/videos" -UseBasicParsing -TimeoutSec 8 | ConvertFrom-Json
    $videoCount = @($vj.items).Count
} catch { }
$hasDb = Test-Path -LiteralPath (Join-Path $root 'data\timeseek.db')
$mp4s = @(Get-ChildItem -LiteralPath (Join-Path $root 'samples\local') -Filter '*.mp4' -ErrorAction SilentlyContinue)
if ($videoCount -le 0) {
    Write-Host ''
    Write-Host '  [提示] 当前库内没有视频。' -ForegroundColor Yellow
    Write-Host '  git clone 只带代码、题集、报告与 web/dist；不带模型、样片与运行期索引。' -ForegroundColor Gray
    Write-Host '  第一次跑通，二选一：' -ForegroundColor Gray
    Write-Host '   A. 最快：向组长要打包好的 data\ 和 samples\local\（含 timeseek.db、四段样片与索引），解压到项目根目录；' -ForegroundColor Gray
    Write-Host '   B. 从 GitHub Release v1.0-samples 下载 4 个 mp4 放到 samples\local\，打开首页逐个“导入视频”等待解析（CPU 约 15–20 分钟）；' -ForegroundColor Gray
    Write-Host '      或命令行：python -m scripts.index_video --file samples\local\demo.mp4 --alias demo（其余 3 段同理）。' -ForegroundColor Gray
    Write-Host '  样片 Release：https://github.com/old-bb/TimeSeek/releases/tag/v1.0-samples' -ForegroundColor Gray
    if ($mp4s.Count -eq 0) { Write-Host '  （当前 samples\local 下也没有 mp4 文件。）' -ForegroundColor Gray }
    Write-Host '  真实 10 分钟公开课片段未随仓库分发；只影响真实外测复现，不影响 4 段自制样片演示。' -ForegroundColor Gray
    Write-Host ''
} else {
    Write-Host "      视频库：已就绪 $videoCount 条视频" -ForegroundColor Green
    if ($mp4s.Count -eq 0) {
        Write-Host '      [提示] data 里有索引但 samples\local 没有 mp4：播放会 404；请补齐样片文件。' -ForegroundColor Yellow
    }
}

Write-Host ''
Write-Host '打开浏览器：http://127.0.0.1:8000/' -ForegroundColor Green
Start-Process 'http://127.0.0.1:8000/'
Write-Host ''
Write-Host '演示提示（有 4 段自制样片时）：'
Write-Host '  1) 视频库 → 打开 demo（模型评估与早停）'
Write-Host '  2) 输入 Early Stopping → 检索 → 点“回到原片”（预期跳到 0:47，证据充分；仅画面 0:46；仅语音 weak）'
Write-Host '  3) 输入“校园停车费是多少” → 应得弱证据/空结果（不编答案）'
Write-Host '  4) 顶栏“实验报告” → test_frozen_v1 主表与失败行'
Write-Host '  更全的脚本与备用方案见 docs\演示操作卡.md、docs\答辩提纲与演示脚本.md'
Write-Host ''
Read-Host '演示结束后，按回车关闭本窗口（后端服务仍在后台运行）'
