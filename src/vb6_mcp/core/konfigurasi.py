"""Membaca konfigurasi vb6-mcp.

Urutan: nilai bawaan → config.json di folder MCP (bila ada) → variabel lingkungan VB6_EXE_PATH.
config.json tidak masuk git; contohnya config.example.json.
Dipanggil dari: tools/health.py, server.py.
"""

import json
import os
from pathlib import Path

# Folder utama MCP (C:\MCPVB6): tiga tingkat di atas file ini (core → vb6_mcp → src → root)
FOLDER_MCP = Path(__file__).resolve().parents[3]
FILE_CONFIG = FOLDER_MCP / "config.json"

VB6_EXE_BAWAAN = r"C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE"

# Nama pipe broker Admin (rancangan C9). Broker belum dibuat; health_check hanya memeriksa ada/tidaknya.
NAMA_PIPE_BROKER = r"\\.\pipe\vb6-mcp-broker"


def baca_konfigurasi():
    """Mengembalikan dict konfigurasi yang berlaku, plus asal tiap nilai penting."""
    konfigurasi = {
        "vb6": {"exe_path": VB6_EXE_BAWAAN},
        "projects": [],
    }
    asal = "bawaan"

    if FILE_CONFIG.is_file():
        with open(FILE_CONFIG, encoding="utf-8") as berkas:
            dari_file = json.load(berkas)
        konfigurasi["vb6"].update(dari_file.get("vb6", {}))
        konfigurasi["projects"] = dari_file.get("projects", [])
        asal = "config.json"

    dari_env = os.environ.get("VB6_EXE_PATH")
    if dari_env:
        konfigurasi["vb6"]["exe_path"] = dari_env
        asal = "VB6_EXE_PATH"

    konfigurasi["_asal_exe_path"] = asal
    return konfigurasi
