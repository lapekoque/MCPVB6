@echo off
REM SPIKE tanpa input fisik (lanjutan 33). Klik kanan -> Run as administrator.
REM Syarat: IDE ProyekTes terbuka, design, tidak diminimize. Jangan sentuh VB6 selama berjalan (+-30 dtk).
title SPIKE tanpa input fisik (MCP-VB6)
"%~dp0..\..\.venv\Scripts\python.exe" "%~dp0spike_tanpa_fisik.py"
echo.
pause
