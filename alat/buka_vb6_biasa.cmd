@echo off
rem Buka VB6 sebagai pengguna biasa (bukan Admin) agar bisa dikendalikan MCP (spesifikasi C9).
rem Tidak mengubah registry: paksaan RUNASADMIN di HKLM hanya diabaikan untuk peluncuran ini.
rem Mode kompatibilitas WinXP SP2 tetap dipakai.
set "__COMPAT_LAYER=RunAsInvoker WinXPSp2"
start "" "C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE" %*
