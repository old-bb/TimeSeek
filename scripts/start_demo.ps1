# TimeSeek 一键演示启动脚本（Windows PowerShell）
# 用法：双击项目根目录的「启动演示.bat」；或在 PowerShell 执行：
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_demo.ps1
# 行为：检查模型 → 检查/启动 8000 端口后端 → 等 /api/health → 打开浏览器。
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root

Write-Host ''
Write-Host '  TimeSeek 知识时光机 · 一键演示' -ForegroundColor DarkYellow
Write-Host '  ----------------------------------------' -ForegroundColor DarkGray

$py = $env:TIMESEEK_PY
if (-not $py) { $py = 'D:\TimeSeek_venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $py)) {
    Write-Host "[错误] 未找到 Python 环境：$py" -ForegroundColor Red
    Write-Host '       请安装依赖并设置环境变量 TIMESEEK_PY，或修改本脚本。' -ForegroundColor Yellow
    Read-Host '按回车退出'
    exit 1
}

$need = @(
    'models\faster-whisper-small\model.bin',
    'models\faster-whisper-small\config.json',
    'models\bge-small-zh-v1.5\model.safetensors',
    'models\bge-small-zh-v1.5\config.json',
    'data\videos.json'
)
$missing = @()
foreach ($f in $need) { if (-not (Test-Path -LiteralPath (Join-Path $root $f))) { $missing += $f } }
if ($missing.Count -gt 0) {
    Write-Host '[错误] 以下必要文件缺失，无法离线演示：' -ForegroundColor Red
    $missing | ForEach-Object { Write-Host "       - $_" -ForegroundColor Yellow }
    Write-Host '       请先按《系统运行说明》准备模型与索引（python -m scripts.prepare_models --root models）。' -ForegroundColor Yellow
    Read-Host '按回车退出'
    exit 1
}
Write-Host '[1/4] 模型与数据文件检查：通过' -ForegroundColor Green

$port = 8000
$healthUrl = "http://127.0.0.1:$port/api/health"
$healthy = $false
try {
    $r = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 3
    if ($r.StatusCode -eq 200) { $healthy = $true }
} catch { }

if ($healthy) {
    Write-Host "[2/4] 服务已在 http://127.0.0.1:$port 运行" -ForegroundColor Green
} else {
    Write-Host "[2/4] 正在启动后端（首次加载模型约 5–15 秒）..." -ForegroundColor Cyan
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
        Write-Host '[错误] 90 秒内后端未就绪。请查看自动打开的最小化“uvicorn”窗口输出。' -ForegroundColor Red
        Read-Host '按回车退出'
        exit 1
    }
    Write-Host '[2/4] 后端已就绪' -ForegroundColor Green
}

try {
    $h = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 5 | ConvertFrom-Json
    $asr = if ($h.asr_ready) { '就绪' } else { '未就绪' }
    $ocr = if ($h.ocr_ready) { '就绪' } else { '未就绪' }
    $emb = if ($h.embed_ready) { '就绪' } else { '未就绪' }
    Write-Host "[3/4] 健康检查：ASR $asr · OCR $ocr · BGE $emb" -ForegroundColor Cyan
} catch {
    Write-Host '[3/4] 健康检查返回异常，但服务已在响应；继续打开页面。' -ForegroundColor Yellow
}

Write-Host '[4/4] 打开浏览器：http://127.0.0.1:8000/' -ForegroundColor Green
Start-Process 'http://127.0.0.1:8000/'
Write-Host ''
Write-Host '演示提示：'
Write-Host '  1) 视频库 → 打开 demo（模型评估与早停）' -ForegroundColor Gray
Write-Host '  2) 输入 Early Stopping → 检索 → 点“回到原片”（预期跳到 0:47，证据充分）' -ForegroundColor Gray
Write-Host '  3) 输入“校园停车费是多少” → 应得弱证据/空结果（不编答案）' -ForegroundColor Gray
Write-Host '  4) 顶栏“实验报告” → 查看 test_frozen_v1 主表与失败行' -ForegroundColor Gray
Write-Host '  更全的脚本与备用方案见 docs\演示操作卡.md、docs\答辩提纲与演示脚本.md' -ForegroundColor Gray
Write-Host ''
Read-Host '演示结束后，按回车关闭本窗口（后端服务仍在后台运行）'
