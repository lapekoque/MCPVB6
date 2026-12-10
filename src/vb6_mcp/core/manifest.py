"""Manifest hash kode broker mode pakai (rancangan C9 §3 no. 5).

pasang_broker.ps1 (dijalankan pengguna sebagai Admin) membuat manifest.json di folder app sesudah menyalin
kode. Broker mode pakai memeriksanya saat menyala: file berubah, hilang, atau BERTAMBAH -> menolak menyala.
__pycache__ tidak dihitung (broker dijalankan dengan -B, tidak menulis .pyc).
Dipanggil dari: broker/server_broker.py, pasang_broker.ps1.
"""

import hashlib
import json
from pathlib import Path

NAMA_MANIFEST = "manifest.json"


def _daftar_file(folder):
    folder = Path(folder)
    for berkas in sorted(folder.rglob("*")):
        relatif = berkas.relative_to(folder)
        if berkas.is_file() and "__pycache__" not in relatif.parts and relatif.as_posix() != NAMA_MANIFEST:
            yield relatif.as_posix(), berkas


def hitung(folder):
    """{jalur relatif: sha256} semua file kode di folder."""
    return {relatif: hashlib.sha256(berkas.read_bytes()).hexdigest() for relatif, berkas in _daftar_file(folder)}


def buat(folder):
    """Tulis manifest.json (dipanggil pemasang). Mengembalikan jumlah file."""
    isi = hitung(folder)
    (Path(folder) / NAMA_MANIFEST).write_text(json.dumps(isi, indent=1, sort_keys=True), encoding="utf-8")
    return len(isi)


def periksa(folder):
    """Daftar masalah (kosong = cocok dengan manifest)."""
    jalur = Path(folder) / NAMA_MANIFEST
    if not jalur.is_file():
        return [f"{NAMA_MANIFEST} tidak ada"]
    tercatat = json.loads(jalur.read_text(encoding="utf-8"))
    sekarang = hitung(folder)
    masalah = [f"berubah: {f}" for f in tercatat if f in sekarang and sekarang[f] != tercatat[f]]
    masalah += [f"hilang: {f}" for f in tercatat if f not in sekarang]
    masalah += [f"bertambah: {f}" for f in sekarang if f not in tercatat]
    return masalah
