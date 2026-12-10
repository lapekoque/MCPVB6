"""Compile project VB6 dengan `VB6.EXE /make` (rancangan P2-6). Dijalankan BROKER (Admin),
karena VB6.EXE hanya jalan sebagai Admin (C9).

Pagar:
- .vbp harus di folder project terdaftar (penjaga.periksa_jalur) dan Type=Exe. Project ActiveX
  (OleDll/OleExe/Control) ditolak: compile-nya mendaftarkan komponen COM ke registry.
- Folder keluaran ditentukan broker sendiri, bukan argumen: `C:\\MCPVB6\\uji\\<nama .vbp>\\`.
- Satu compile dalam satu waktu. Proses VB6 dimatikan paksa setelah BATAS_DETIK (batas yang
  benar-benar memotong, C8); hasilnya dibaca dengan panggilan terpisah (status_buat).
Dipanggil dari: broker/server_broker.py.
"""

import re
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
POLA_TYPE = re.compile(r"^Type=(\w+)", re.MULTILINE | re.IGNORECASE)
POLA_EXE = re.compile(r'^ExeName32="?([^"\r\n]*)"?', re.MULTILINE | re.IGNORECASE)

_PEKERJAAN = {}   # id -> data satu compile (hanya di memori broker)
_KUNCI = threading.Lock()


class BuatDitolak(Exception):
    """Permintaan compile ditolak pagar (pesannya dikirim ke AI apa adanya)."""


def _berjalan():
    return [p for p in _PEKERJAAN.values() if p["proses"].poll() is None]


def _matikan_bila_lewat(id_pekerjaan):
    pekerjaan = _PEKERJAAN.get(id_pekerjaan)
    if pekerjaan and pekerjaan["proses"].poll() is None:
        pekerjaan["dihentikan"] = f"lewat batas waktu {BATAS_DETIK} detik"
        pekerjaan["proses"].kill()


def mulai(jalur_vbp, exe_vb6):
    """Menjalankan VB6.EXE /make di latar. Mengembalikan data pekerjaan (id, pid, log, exe)."""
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

    with _KUNCI:
        if _berjalan():
            raise BuatDitolak("Masih ada compile lain yang berjalan; tunggu selesai (vb6_make_status).")
        folder_keluar = FOLDER_UJI / vbp.stem
        folder_keluar.mkdir(parents=True, exist_ok=True)
        waktu = datetime.now()
        log = folder_keluar / f"make_{waktu.strftime('%Y%m%d-%H%M%S')}.log"
        nama_exe = Path((POLA_EXE.search(teks) or [None, ""])[1].strip() or f"{vbp.stem}.exe").name
        exe = folder_keluar / nama_exe
        proses = subprocess.Popen(
            [exe_vb6, "/make", str(vbp), "/outdir", str(folder_keluar), "/out", str(log)],
            cwd=str(vbp.parent), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        id_pekerjaan = uuid.uuid4().hex[:12]
        _PEKERJAAN[id_pekerjaan] = {
            "proses": proses, "vbp": str(vbp), "log": log, "exe": exe, "dihentikan": None,
            "mulai": time.monotonic(), "mulai_waktu": waktu.timestamp(),
        }
        pewaktu = threading.Timer(BATAS_DETIK, _matikan_bila_lewat, args=(id_pekerjaan,))
        pewaktu.daemon = True
        pewaktu.start()
        for lama in list(_PEKERJAAN)[:-SIMPAN_RIWAYAT]:
            if _PEKERJAAN[lama]["proses"].poll() is not None:
                del _PEKERJAAN[lama]
    return {"id": id_pekerjaan, "pid": proses.pid, "vbp": str(vbp), "log": str(log), "exe": str(exe),
            "folder_keluaran": str(folder_keluar), "batas_detik": BATAS_DETIK}


def status(id_pekerjaan, hentikan=False):
    """Keadaan satu compile. Setelah selesai: kode keluar, isi log, dan info EXE hasil."""
    pekerjaan = _PEKERJAAN.get(str(id_pekerjaan))
    if pekerjaan is None:
        raise BuatDitolak(f"Compile id {id_pekerjaan} tidak dikenal broker (broker dinyalakan ulang?).")
    proses = pekerjaan["proses"]
    if hentikan and proses.poll() is None:
        pekerjaan["dihentikan"] = "dihentikan atas permintaan"
        proses.kill()
        try:
            proses.wait(3)
        except subprocess.TimeoutExpired:
            pass
    hasil = {"id": id_pekerjaan, "pid": proses.pid, "vbp": pekerjaan["vbp"],
             "durasi_detik": round(time.monotonic() - pekerjaan["mulai"], 1),
             "selesai": proses.poll() is not None, "dihentikan": pekerjaan["dihentikan"]}
    if not hasil["selesai"]:
        return hasil
    hasil["kode_keluar"] = proses.returncode
    log = pekerjaan["log"]
    if log.is_file():
        data = log.read_bytes()
        hasil["log"] = io_vb6.dekode(data[:LOG_MAKS_BYTE])
        hasil["log_terpotong"] = len(data) > LOG_MAKS_BYTE
    else:
        hasil["log"] = None
    exe = pekerjaan["exe"]
    hasil["exe"] = {"jalur": str(exe), "ada": exe.is_file()}
    if exe.is_file():
        info = exe.stat()
        hasil["exe"]["ukuran_byte"] = info.st_size
        # EXE dianggap hasil compile ini hanya bila ditulis setelah compile dimulai
        hasil["exe"]["baru"] = info.st_mtime >= pekerjaan["mulai_waktu"] - 2
    hasil["log_file"] = str(log)
    return hasil
