"""Penjaga folder project VB6 (rancangan P2-2, bagian pertama dibuat di P2-1).

Tugas sekarang: memastikan jalur yang dibaca/ditulis MCP berada di dalam folder project
terdaftar, sesudah jalur dinormalisasi (`..\\`, symlink/junction keluar folder ditolak).
Lockfile, backup, dan jurnal hash menyusul di P2-2.
Dipanggil dari: core/io_vb6.py, tools/berkas.py.
"""

import os
from pathlib import Path

from vb6_mcp.core.konfigurasi import FOLDER_MCP

# Keputusan pengguna 07-12-2026 (rancangan P2 no. 2): selama P2 hanya ProyekTes yang terdaftar.
# D:\RunningSource\Aplikasi System Administration\ baru ditambahkan setelah P2 lulus DAN
# pengguna menyatakannya. Jangan menambah folder di sini tanpa keputusan pengguna.
FOLDER_TERDAFTAR = (FOLDER_MCP / "tes" / "proyek_vb6",)


class JalurDitolak(Exception):
    """Jalur di luar folder terdaftar, tidak ada, atau bentuknya tidak diterima."""


def _nyata(jalur):
    """Jalur absolut yang sudah dinormalisasi (symlink/junction diikuti), huruf kecil untuk dibandingkan."""
    return os.path.normcase(os.path.realpath(jalur))


def folder_terdaftar():
    """Daftar folder project terdaftar (string) untuk dilaporkan ke AI."""
    return [str(folder) for folder in FOLDER_TERDAFTAR]


def periksa_jalur(jalur):
    """Mengembalikan Path yang sudah dinormalisasi bila berada di dalam folder terdaftar.

    Ditolak: jalur relatif, jalur perangkat/UNC (\\\\?\\, \\\\server\\), aliran data NTFS (file:aliran),
    dan jalur yang sesudah dinormalisasi keluar dari folder terdaftar.
    """
    teks = str(jalur).strip().strip('"')
    if not teks:
        raise JalurDitolak("Jalur kosong.")
    if teks.startswith(("\\\\", "//")):
        raise JalurDitolak("Jalur jaringan/perangkat (\\\\...) tidak diterima.")
    if ":" in teks[2:]:
        raise JalurDitolak("Tanda ':' hanya boleh setelah huruf drive (aliran data NTFS ditolak).")
    if not Path(teks).is_absolute():
        raise JalurDitolak("Pakai jalur lengkap, mis. C:\\MCPVB6\\tes\\proyek_vb6\\FormTes.frm.")

    nyata = _nyata(teks)
    for folder in FOLDER_TERDAFTAR:
        akar = _nyata(folder)
        if nyata == akar or nyata.startswith(akar.rstrip(os.sep) + os.sep):
            return Path(os.path.realpath(teks))
    raise JalurDitolak(
        f"Jalur di luar folder project terdaftar. Terdaftar: {folder_terdaftar()}. "
        "Folder lain baru bisa dipakai setelah pengguna menyatakannya."
    )
