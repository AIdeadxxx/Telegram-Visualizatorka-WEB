$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$UvicornExe = Join-Path $BackendDir ".venv\Scripts\uvicorn.exe"

if (!(Test-Path $UvicornExe)) {
    Write-Error "Не найден $UvicornExe. Сначала создайте venv и установите зависимости (см. README.md)."
    exit 1
}

Write-Host "Запуск локального Backend (http://127.0.0.1:8000)..." -ForegroundColor Magenta
$backendProc = Start-Process -FilePath $UvicornExe -ArgumentList "app.main:app --host 127.0.0.1 --port 8000" -WorkingDirectory $BackendDir -PassThru

Write-Host "Запуск локального Frontend (http://127.0.0.1:5173)..." -ForegroundColor Magenta
$frontendProc = Start-Process -FilePath "npm.cmd" -ArgumentList "run dev" -WorkingDirectory $FrontendDir -PassThru

Write-Host "Telegram Analyzer запущен! Откройте http://127.0.0.1:5173" -ForegroundColor Green
Write-Host "Нажмите Enter для остановки серверов..."
[void][System.Console]::ReadLine()

if (!$backendProc.HasExited) { Stop-Process -Id $backendProc.Id -Force }
if (!$frontendProc.HasExited) { Stop-Process -Id $frontendProc.Id -Force }
