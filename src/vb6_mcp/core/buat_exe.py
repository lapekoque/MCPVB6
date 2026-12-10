"""Compile project VB6 dengan `VB6.EXE /make` (rancangan P2-6). Dijalankan BROKER (Admin),
karena VB6.EXE hanya jalan sebagai Admin (C9).

Yang di-compile adalah SALINAN project di `C:\\MCPVB6\\uji\\<nama .vbp>\\sumber\\`, bukan file aslinya:
terbukti di VB6 (10-12-2026) `/make` menolak project yang sedang terbuka di IDE ("The file '...vbp'
is already open."), padahal programmer selalu membuka project-nya. Bonus: file asli tidak pernah
dibuka VB6, dan file SourceSafe (.scc/.vbw) tidak ikut disalin sehingga tidak ada dialog SourceSafe.
Yang disalin: .vbp + semua komponen yang disebut .vbp + pasangan binernya (.frx/.ctx/.dsx/...).

Pagar:
- .vbp harus di folder project terdaftar (penjaga.periksa_jalur) dan Type=Exe. Project ActiveX
  (OleDll/OleExe/Control) ditolak: compile-nya mendaftarkan komponen COM ke registry.
- Komponen harus berada di dalam folder .vbp (struktur relatif dipertahankan di salinan).
- Folder keluaran ditentukan broker sendiri, bukan argumen: `C:\\MCPVB6\\uji\\<nama .vbp>\\`.
- Satu compile dalam satu waktu. Penyalinan + compile berjalan di thread latar; proses VB6
  dimatikan paksa setelah BATAS_DETIK (C8); hasilnya dibaca dengan panggilan terpisah (status_buat).
Dipanggil dari: broker/server_broker.py.
"""

import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

from vb6_mcp.core import io_vb6, penjaga
from vb6_mcp.core.konfigurasi import FOLDER_MCP

FOLDER_UJI = FOLDER_MCP / "uji"
BATAS_DETIK = 5 * 60        # di bawah umur kunci basi (10 menit) di penjaga
LOG_MAKS_BYTE = 32 * 1024   # pesan broker maks 64 KB
SIMPAN_RIWAYAT = 5
PASANGAN_BINER = (".frx", ".ctx", ".pgx", ".dox", ".dsx", ".dca")
POLA_TYPE = re.compile(r"^Type=(\w+)", re.MULTILINE | re.IGNORECASE)
POLA_EXE = re.compile(r'^ExeName32="?([^"\r\n]*)"?', re.MULTILINE | re.IGNORECASE)
POLA_RES = re.compile(r'^ResFile32="?([^"\r\n]*)"?', re.MULTILINE | re.IGNORECASE)

_PEKERJAAN = {}   # id -> data satu compile (hanya di memori broker)
_KUNCI = threading.Lock()


class BuatDitolak(Exception):
    """Permintaan compile ditolak pagar (pesannya dikirim ke AI apa adanya)."""


def _selesai(p):
    return p["galat_salin"] is not None or (p["proses"] is not None and p["proses"].poll() is not None)


def _matikan(p, alasan):
    p["dihentikan"] = alasan
    if p["proses"] is not None and p["proses"].poll() is None:
        p["proses"].kill()


def _matikan_bila_lewat(id_pekerjaan):
    p = _PEKERJAAN.get(id_pekerjaan)
    if p and not _selesai(p):
        _matikan(p, f"lewat batas waktu {BATAS_DETIK} detik")


def daftar_salin(vbp, teks):
    """File yang dibutuhkan compile: .vbp, komponen, pasangan biner, file .res. Semua di dalam folder .vbp."""
    folder = vbp.parent
    hasil, sudah = [vbp], {str(vbp).lower()}
    res = POLA_RES.search(teks)
    utama = io_vb6.komponen_vbp(vbp, teks) + ([Path(os.path.realpath(folder / res.group(1)))] if res and res.group(1) else [])
    for k in utama:
        if folder not in k.parents:
            raise BuatDitolak(f"Komponen {k} berada di luar folder .vbp; salinan untuk compile tidak bisa dibuat.")
        calon = [k] + [k.with_suffix(e) for e in PASANGAN_BINER]
        for c in calon:
            if c.is_file() and str(c).lower() not in sudah:
                sudah.add(str(c).lower())
                hasil.append(c)
    return hasil


def _kerja(id_pekerjaan, exe_vb6, vbp, daftar, salinan):
    """Thread latar: salin file ke folder salinan, lalu jalankan VB6.EXE /make pada salinan."""
    p = _PEKERJAAN[id_pekerjaan]
    try:
        if salinan.exists():
            shutil.rmtree(salinan)
        for f in daftar:
            tujuan = salinan / f.relative_to(vbp.parent)
            tujuan.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, tujuan)
            os.chmod(tujuan, 0o666)  # salinan file read-only (SourceSafe) tetap bisa ditimpa compile berikutnya
        p["jumlah_disalin"] = len(daftar)
        p["detik_salin"] = round(time.monotonic() - p["mulai"], 1)
        with _KUNCI:
            if p["dihentikan"]:
                p["galat_salin"] = "dihentikan sebelum compile dimulai"
                return
            p["proses"] = subprocess.Popen(
                [exe_vb6, "/make", str(salinan / vbp.name), "/outdir", str(p["folder_keluar"]), "/out", str(p["log"])],
                cwd=str(salinan), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
    except Exception as galat:  # dilaporkan lewat status_buat
        p["galat_salin"] = f"Gagal menyiapkan salinan untuk compile: {type(galat).__name__}: {galat}"


def mulai(jalur_vbp, exe_vb6):
    """Siapkan compile di latar. Mengembalikan data pekerjaan (id, log, exe)."""
    try:
        vbp = penjaga.periksa_jalur(jalur_vbp)
    except penjaga.JalurDitolak as galat:
        raise BuatDitolak(str(galat)) from galat
    if vbp.suffix.lower() != ".vbp" or not vbp.is_file():
        raise BuatDitolak(f"{vbp}: bukan file .vbp yang ada.")
    teks = io_vb6.dekode(io_vb6.baca_byte(vbp))
    jenis = (POLA_TYPE.search(teks) or [None, ""])[1]
    if jenis.lower() != "exe":
        raise BuatDitolak(f"Project Type={jenis or '?'}: hanya Type=Exe yang boleh di-compile MCP "
                          "(compile ActiveX mendaftarkan komponen ke registry).")
    daftar = daftar_salin(vbp, teks)

    with _KUNCI:
        if any(not _selesai(p) for p in _PEKERJAAN.values()):
            raise BuatDitolak("Masih ada compile lain yang berjalan; tunggu selesai (vb6_make_status).")
        folder_keluar = FOLDER_UJI / vbp.stem
        folder_keluar.mkdir(parents=True, exist_ok=True)
        waktu = datetime.now()
        log = folder_keluar / f"make_{waktu.strftime('%Y%m%d-%H%M%S')}.log"
        nama_exe = Path((POLA_EXE.search(teks) or [None, ""])[1].strip() or f"{vbp.stem}.exe").name
        id_pekerjaan = uuid.uuid4().hex[:12]
        salinan = folder_keluar / "sumber"
        _PEKERJAAN[id_pekerjaan] = {
            "proses": None, "galat_salin": None, "vbp": str(vbp), "salinan": str(salinan), "asli": str(vbp.parent),
            "log": log, "exe": folder_keluar / nama_exe, "folder_keluar": folder_keluar, "dihentikan": None,
            "mulai": time.monotonic(), "mulai_waktu": waktu.timestamp(),
        }
        for lama in list(_PEKERJAAN)[:-SIMPAN_RIWAYAT]:
            if _selesai(_PEKERJAAN[lama]):
                del _PEKERJAAN[lama]
    threading.Thread(target=_kerja, args=(id_pekerjaan, exe_vb6, vbp, daftar, salinan), daemon=True).start()
    pewaktu = threading.Timer(BATAS_DETIK, _matikan_bila_lewat, args=(id_pekerjaan,))
    pewaktu.daemon = True
    pewaktu.start()
    return {"id": id_pekerjaan, "pid": None, "vbp": str(vbp), "log": str(log), "exe": str(folder_keluar / nama_exe),
            "folder_keluaran": str(folder_keluar), "file_disalin": len(daftar), "batas_detik": BATAS_DETIK}


def _ganti_jalur_salinan(teks, salinan, asli):
    """Jalur salinan di log diganti jalur file asli, agar galat menunjuk file yang diedit AI."""
    return re.sub(re.escape(salinan + os.sep), lambda _: asli + os.sep, teks, flags=re.IGNORECASE)


def status(id_pekerjaan, hentikan=False):
    """Keadaan satu compile. Setelah selesai: kode keluar, isi log, dan info EXE hasil."""
    p = _PEKERJAAN.get(str(id_pekerjaan))
    if p is None:
        raise BuatDitolak(f"Compile id {id_pekerjaan} tidak dikenal broker (broker dinyalakan ulang?).")
    if hentikan and not _selesai(p):
        with _KUNCI:
            _matikan(p, "dihentikan atas permintaan")
        if p["proses"] is not None:
            try:
                p["proses"].wait(3)
            except subprocess.TimeoutExpired:
                pass
    proses = p["proses"]
    hasil = {"id": id_pekerjaan, "pid": proses.pid if proses else None, "vbp": p["vbp"],
             "tahap": "menyalin" if proses is None and p["galat_salin"] is None else "compile",
             "durasi_detik": round(time.monotonic() - p["mulai"], 1),
             "selesai": _selesai(p), "dihentikan": p["dihentikan"],
             "file_disalin": p.get("jumlah_disalin"), "detik_salin": p.get("detik_salin")}
    if not hasil["selesai"]:
        return hasil
    if p["galat_salin"] is not None:
        hasil.update({"kode_keluar": None, "log": None, "galat_salin": p["galat_salin"],
                      "exe": {"jalur": str(p["exe"]), "ada": False}, "log_file": None})
        return hasil
    hasil["kode_keluar"] = proses.returncode
    log = p["log"]
    if log.is_file():
        data = log.read_bytes()
        hasil["log"] = _ganti_jalur_salinan(io_vb6.dekode(data[:LOG_MAKS_BYTE]), p["salinan"], p["asli"])
        hasil["log_terpotong"] = len(data) > LOG_MAKS_BYTE
    else:
        hasil["log"] = None
    exe = p["exe"]
    hasil["exe"] = {"jalur": str(exe), "ada": exe.is_file()}
    if exe.is_file():
        info = exe.stat()
        hasil["exe"]["ukuran_byte"] = info.st_size
        # EXE dianggap hasil compile ini hanya bila ditulis setelah compile dimulai
        hasil["exe"]["baru"] = info.st_mtime >= p["mulai_waktu"] - 2
    hasil["log_file"] = str(log)
    return hasil
