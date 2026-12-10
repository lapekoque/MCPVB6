@echo off
REM Mulai Broker VB6 - MODE KEMBANGKAN (kode dari repo, HANYA untuk menguji perubahan broker).
REM Pemakaian sehari-hari: Start Menu -> "Broker VB6 (MCP)" (mode pakai, dipasang pasang_broker.ps1).
REM Cara pakai file ini: klik kanan -> Run as administrator. Biarkan jendelanya terbuka.
REM Broker mati sendiri setelah menganggur 2 jam, atau tutup jendela ini.
title Broker VB6 (MCP) - MODE KEMBANGKAN
echo PERHATIAN: mode kembangkan menjalankan kode dari repo (bisa diubah tanpa Admin).
echo Untuk pemakaian biasa pakai Start Menu - Broker VB6 (MCP).
echo.
"%~dp0.venv\Scripts\python.exe" "%~dp0jalankan_broker.py" %*
echo.
pause
