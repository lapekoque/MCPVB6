@echo off
setlocal
set "SKRIP=%~dp0pasang.ps1"

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Meminta izin Administrator ^(UAC^) untuk memasang MCP-VB6...
    powershell -NoProfile -Command "Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File ""%SKRIP%""'"
    exit /b %errorlevel%
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%SKRIP%" %*
exit /b %errorlevel%
