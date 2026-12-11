$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Server = "root@124.221.3.176"

Write-Host "=== 1. 构建前端静态产物 ===" -ForegroundColor Cyan
Push-Location "$Root\frontend"
pnpm.cmd build
if ($LASTEXITCODE -ne 0) { throw "前端构建失败" }
Pop-Location

Write-Host "=== 2. 打包并上传前后端代码 ===" -ForegroundColor Cyan
$WebTar = "$env:TEMP\vamos-v2-web.tar.gz"
$BackendTar = "$env:TEMP\vamos-v2-backend.tar.gz"
if (Test-Path $WebTar) { Remove-Item $WebTar -Force }
if (Test-Path $BackendTar) { Remove-Item $BackendTar -Force }

tar -czf $WebTar -C "$Root\frontend\dist" .
tar -czf $BackendTar -C "$Root\backend" --exclude=".venv" --exclude="__pycache__" --exclude="data" --exclude=".env" .

scp $WebTar "$($Server):/tmp/vamos-v2-web.tar.gz"
scp $BackendTar "$($Server):/tmp/vamos-v2-backend.tar.gz"

Write-Host "=== 3. 远端解压并平滑重启 vamos-v2 ===" -ForegroundColor Cyan
@'
set -euo pipefail
rm -rf /www/vamos-v2/web/*
mkdir -p /www/vamos-v2/web /www/vamos-v2/backend /www/vamos-v2/data/uploads
tar -xzf /tmp/vamos-v2-web.tar.gz -C /www/vamos-v2/web
tar -xzf /tmp/vamos-v2-backend.tar.gz -C /www/vamos-v2/backend
rm -f /tmp/vamos-v2-web.tar.gz /tmp/vamos-v2-backend.tar.gz
cd /www/vamos-v2/backend
/www/vamos-v2/venv/bin/pip install -q -e .
systemctl restart vamos-v2
systemctl is-active --quiet vamos-v2 && echo "vamos-v2 service is ACTIVE!"
'@ | ssh $Server "bash -s"

Remove-Item $WebTar, $BackendTar -Force -ErrorAction SilentlyContinue
Write-Host "=== 部署完成：https://gxd99999.cn ===" -ForegroundColor Green
