"""Membaca konfigurasi vb6-mcp.

Urutan: nilai bawaan → config.json di folder MCP (bila ada) → variabel lingkungan VB6_EXE_PATH.
config.json tidak masuk git; contohnya config.example.json.
Dipanggil dari: tools/health.py, server.py.
"""

import ctypes
import json
import os
from pathlib import Path

# Folder kode: tiga tingkat di atas file ini (core → vb6_mcp → src → akar). Repo C:\MCPVB6 (mode
# kembangkan) atau C:\Program Files\vb6-mcp-bundle\app (mode pakai, dipasang pasang_broker.ps1).
FOLDER_KODE = Path(__file__).resolve().parents[3]


def folder_khusus(csidl):
    """Folder khusus Windows (SHGetFolderPathW), BUKAN variabel lingkungan yang mudah dibelokkan.
    0x26 = CSIDL_PROGRAM_FILES, 0x1C = CSIDL_LOCAL_APPDATA."""
    penampung = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, penampung)
    return Path(penampung.value).resolve()


def _folder_program_files():
    return folder_khusus(0x26)


# Mode pakai (C9 §3 no. 5): kode berjalan dari Program Files (hanya bisa diubah Admin).
MODE = "pakai" if _folder_program_files() in FOLDER_KODE.parents else "kembangkan"

if MODE == "pakai":
    # Config milik broker ada di Program Files (hanya Admin yang bisa mengubah): path VB6.EXE dan
    # db_target_declared tidak bisa dibelokkan AI. Isinya juga menyebut folder repo (uji\, tes\).
    FILE_CONFIG = FOLDER_KODE.parent / "config.json"
    with open(FILE_CONFIG, encoding="utf-8") as _berkas:
        FOLDER_MCP = Path(json.load(_berkas)["folder_repo"])
else:
    FOLDER_MCP = FOLDER_KODE  # folder utama MCP (C:\MCPVB6): uji\, tes\, config.json
    FILE_CONFIG = FOLDER_MCP / "config.json"

# Config milik broker TERPASANG (mode pakai), apa pun mode proses ini. vb6-mcp (pengguna biasa, berjalan dari repo)
# juga membaca daftar folder project dari sini, karena hanya Admin yang bisa mengubahnya (keputusan "2 ya" 12-12-2026).
FILE_CONFIG_TERPASANG = _folder_program_files() / "vb6-mcp-bundle" / "config.json"


class FolderProjectDitolak(ValueError):
    """Isi folder_project di config tidak diterima (bukan jalur lengkap, akar drive, folder sistem)."""


def _periksa_folder_project(teks):
    jalur = Path(str(teks).strip().strip('"'))
    if not jalur.is_absolute() or str(jalur).startswith(("\\\\", "//")):
        raise FolderProjectDitolak(f"bukan jalur lengkap lokal: {teks}")
    nyata = jalur.resolve()
    if len(nyata.parts) < 2 or nyata.parent == nyata:
        raise FolderProjectDitolak(f"akar drive tidak boleh: {teks}")
    terlarang = [folder_khusus(0x24), folder_khusus(0x26), folder_khusus(0x2A)]   # Windows, Program Files (x86)
    for f in terlarang:
        if nyata == f or f in nyata.parents:
            raise FolderProjectDitolak(f"folder sistem tidak boleh: {teks}")
    return nyata


def folder_project_terdaftar():
    """(daftar Path, asal, galat). Folder uji repo (tes\\proyek_vb6) selalu ada. Folder project lain HANYA dari
    `folder_project` di config broker terpasang (Program Files, hanya Admin bisa mengubah; diisi pasang_broker.ps1
    -TambahFolderProject). Broker belum terpasang -> hanya folder uji. Dibaca sekali saat proses menyala."""
    folder = [FOLDER_MCP / "tes" / "proyek_vb6"]
    galat = []
    if not FILE_CONFIG_TERPASANG.is_file():
        return tuple(folder), "belum terpasang (hanya folder uji)", galat
    try:
        with open(FILE_CONFIG_TERPASANG, encoding="utf-8") as berkas:
            daftar = json.load(berkas).get("folder_project", [])
    except (OSError, ValueError) as kesalahan:
        return tuple(folder), str(FILE_CONFIG_TERPASANG), [f"config tidak terbaca: {kesalahan}"]
    for teks in daftar if isinstance(daftar, list) else []:
        try:
            folder.append(_periksa_folder_project(teks))
        except FolderProjectDitolak as kesalahan:
            galat.append(str(kesalahan))
    return tuple(folder), str(FILE_CONFIG_TERPASANG), galat


VB6_EXE_BAWAAN = r"C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE"

# Spesifikasi §8 C5: Simpan/Hapus/Ubah/Posting/Save/Delete/Update (daftar dapat diatur, hanya ditambah).
# Ditambah 07-12-2026 dari pencarian kode SIMRS (Aplikasi System Administration): tombol yang
# handler _Click-nya terbukti menulis ke database (INSERT/UPDATE/DELETE/Execute/sp_).
KATA_AKSI_DATA_BAWAAN = (
    "simpan", "hapus", "ubah", "posting", "save", "delete", "update",
    "closing", "proses", "eksekusi", "set harga", "perbaiki",
)

# Nama pipe broker Admin (rancangan C9). Broker belum dibuat; health_check hanya memeriksa ada/tidaknya.
NAMA_PIPE_BROKER = r"\\.\pipe\vb6-mcp-broker"


def sidik_kode():
    """Sidik (hash pendek) seluruh kode src/vb6_mcp. Broker mencatatnya saat menyala;
    health_check membandingkan dengan kode sekarang untuk tahu broker perlu dinyalakan ulang."""
    import hashlib

    # Hanya kode yang DIJALANKAN broker (__init__, core\, broker\; broker tidak mengimpor tools\, dicek
    # lanjutan 31), agar perubahan sisi vb6-mcp saja tidak memaksa pengguna memasang ulang broker.
    hash_kode = hashlib.sha256()
    akar = FOLDER_KODE / "src" / "vb6_mcp"
    for berkas in sorted([akar / "__init__.py", *(akar / "core").rglob("*.py"), *(akar / "broker").rglob("*.py")]):
        hash_kode.update(berkas.relative_to(FOLDER_KODE).as_posix().encode("utf-8"))
        hash_kode.update(berkas.read_bytes())
    return hash_kode.hexdigest()[:12]


def baca_konfigurasi():
    """Mengembalikan dict konfigurasi yang berlaku, plus asal tiap nilai penting."""
    konfigurasi = {
        "vb6": {"exe_path": VB6_EXE_BAWAAN},
        "projects": [],
        # C5: kata pada caption tombol yang dianggap aksi data; db_target_declared harus "uji"
        "safety_guardrails": {
            "data_action_words": list(KATA_AKSI_DATA_BAWAAN),
            "db_target_declared": "belum",
        },
    }
    asal = "bawaan"

    if FILE_CONFIG.is_file():
        with open(FILE_CONFIG, encoding="utf-8") as berkas:
            dari_file = json.load(berkas)
        konfigurasi["vb6"].update(dari_file.get("vb6", {}))
        konfigurasi["projects"] = dari_file.get("projects", [])
        pagar = dari_file.get("safety_guardrails", {})
        # Daftar kata hanya boleh DITAMBAH dari config, tidak bisa dikurangi di bawah daftar bawaan
        tambahan = [str(kata) for kata in pagar.get("data_action_words", [])]
        konfigurasi["safety_guardrails"]["data_action_words"] = sorted(set(KATA_AKSI_DATA_BAWAAN) | set(tambahan))
        if "db_target_declared" in pagar:
            konfigurasi["safety_guardrails"]["db_target_declared"] = str(pagar["db_target_declared"])
        asal = "config.json"

    dari_env = os.environ.get("VB6_EXE_PATH")
    if dari_env and MODE == "kembangkan":  # mode pakai: variabel lingkungan pengguna diabaikan (C9)
        konfigurasi["vb6"]["exe_path"] = dari_env
        asal = "VB6_EXE_PATH"

    konfigurasi["_asal_exe_path"] = asal
    return konfigurasi
