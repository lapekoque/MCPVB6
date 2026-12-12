<#
Membuat folder paket_offline\ untuk PC tim RS yang internetnya terbatas/offline.
Jalankan sekali di komputer yang tersambung internet:
    powershell -ExecutionPolicy Bypass -File C:\MCPVB6\buat_paket_offline.ps1

Hasilnya di C:\MCPVB6\paket_offline\:
  - python-3.12.10-amd64.exe
  - wheels\*.whl (semua paket di requirements.txt beserta dependensinya)

Salin folder C:\MCPVB6 (termasuk paket_offline\) ke flashdisk/share tim RS.
Di komputer tujuan, cukup klik 2x pasang.cmd: pemasang otomatis memakai paket_offline\.
#>
param([string]$Repo = $PSScriptRoot)

$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path $Repo).Path
$OfflineDir = Join-Path $Repo 'paket_offline'
$WheelsDir = Join-Path $OfflineDir 'wheels'
$PythonUrl = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe'
$PythonExeInstaller = Join-Path $OfflineDir 'python-3.12.10-amd64.exe'
$VenvPy = Join-Path $Repo '.venv\Scripts\python.exe'

if (-not (Test-Path $VenvPy)) {
    throw "Tidak ada $VenvPy. Jalankan di komputer yang sudah punya .venv Python 3.12."
}

New-Item -ItemType Directory -Path $OfflineDir -Force | Out-Null
New-Item -ItemType Directory -Path $WheelsDir -Force | Out-Null

Write-Host "== 1. Mengunduh installer Python 3.12.10 (64-bit)..." -ForegroundColor Cyan
if (-not (Test-Path $PythonExeInstaller)) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $PythonUrl -OutFile $PythonExeInstaller -UseBasicParsing
} else {
    Write-Host "   Sudah ada: $PythonExeInstaller" -ForegroundColor Gray
}

Write-Host "`n== 2. Mengunduh semua wheels dari requirements.txt..." -ForegroundColor Cyan
& $VenvPy -m pip download -r (Join-Path $Repo 'requirements.txt') -d $WheelsDir
if ($LASTEXITCODE -ne 0) { throw "pip download gagal." }

$ukuranBytes = (Get-ChildItem -Path $OfflineDir -Recurse -File | Measure-Object -Property Length -Sum).Sum
$ukuranMB = [math]::Round($ukuranBytes / 1MB, 1)
Write-Host "`nSELESAI. Paket offline siap di $OfflineDir ($ukuranMB MB)." -ForegroundColor Green
Write-Host "Di komputer tujuan: salin C:\MCPVB6 beserta paket_offline\, lalu klik 2x pasang.cmd."
