"""Titik masuk vb6-broker. Jangan dijalankan oleh AI/harness: broker dinyalakan PENGGUNA.
- Mode kembangkan: mulai_broker.cmd di repo (klik kanan -> Run as administrator).
- Mode pakai: Start Menu -> "Broker VB6 (MCP)" atau "Atur Folder Project (MCP)" (--atur-folder).
"""

import ctypes
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from vb6_mcp.broker.server_broker import main  # noqa: E402
from vb6_mcp.core import compat, manifest  # noqa: E402
from vb6_mcp.core.konfigurasi import FOLDER_KODE, MODE  # noqa: E402


def _kotak_galat(judul, pesan):
    ctypes.windll.user32.MessageBoxW(None, str(pesan), str(judul), 0x10)


def _jalankan_pengelola_folder():
    if MODE == "pakai":
        masalah = manifest.periksa(FOLDER_KODE)
        if masalah:
            _kotak_galat(
                "Atur Folder Project (MCP)",
                "Kode di Program Files tidak cocok dengan manifest pemasangan.\n"
                "Jalankan pasang.cmd atau pasang_broker.ps1 sebagai Administrator.",
            )
            return 2
        if compat.elevasi_proses_ini() != "admin":
            _kotak_galat(
                "Atur Folder Project (MCP)",
                "Pengelola folder project harus dijalankan sebagai Administrator.",
            )
            return 3
    from vb6_mcp.core import kotak_folder

    return kotak_folder.buka_pengelola_mandiri()


if __name__ == "__main__":
    if "--atur-folder" in sys.argv:
        sys.exit(_jalankan_pengelola_folder())
    try:
        kode = main()
    finally:
        if MODE == "pakai":  # shortcut Start Menu: jendela tidak langsung tertutup (pengganti 'pause' di .cmd)
            try:
                input("\nTekan Enter untuk menutup jendela ini...")
            except (EOFError, KeyboardInterrupt):
                pass
    sys.exit(kode)
