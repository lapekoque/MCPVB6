@echo off
REM Mulai Broker VB6 (bagian Admin MCP-VB6).
REM Cara pakai: klik kanan file ini -> Run as administrator. Biarkan jendelanya terbuka.
REM Broker mati sendiri setelah menganggur 2 jam, atau tutup jendela ini.
title Broker VB6 (MCP)
"%~dp0.venv\Scripts\python.exe" "%~dp0jalankan_broker.py" %*
echo.
pause
