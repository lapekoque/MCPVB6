"""Log terstruktur tool MCP (§14) dengan penyamaran identitas pasien.

Mencatat satu baris JSONL per panggilan tool MCP ke `%LOCALAPPDATA%\\vb6-mcp\\tool_log.jsonl`
(rotasi ke `tool_log.1.jsonl` bila >= 2 MB). Ditempatkan di `tools/` (bukan `core/` atau `broker/`)
agar sidik kode broker terpasang tidak berubah.
DILARANG mencatat isi field yang memuat data pribadi/isi kode/teks kontrol.
"""

import functools
import inspect
import json
import os
import re
import threading
import time
from datetime import datetime
from pathlib import Path

from vb6_mcp.core import kotak_konsultasi
from vb6_mcp.core.pipa import FOLDER_DATA_PENGGUNA

FILE_LOG = FOLDER_DATA_PENGGUNA / "tool_log.jsonl"
UKURAN_MAKS_BYTE = 2 * 1024 * 1024

_KUNCI = threading.Lock()
_POLA_LABEL = re.compile(
    r"\b(NIK|No\.?\s*RM|NoCM|No\.?\s*CM|No\.?\s*BPJS|No\.?\s*Pendaftaran|NoPendaftaran"
    r"|No\.?\s*Rekam\s*Medis|Rekam\s*Medis)\b\s*[:=]?\s*\d{4,}",
    re.IGNORECASE,
)
_POLA_ANGKA_PANJANG = re.compile(r"\d(?:[\d .\-/]*\d){9,}")
_ARG_TERLARANG = {"text", "old_string", "new_string", "content", "keys", "question", "options", "reason"}


def samarkan_teks(teks, batas=300):
    """Samarkan pola identitas pasien (NIK/No RM/NoCM/No BPJS/angka >=10 digit) dan potong panjangnya."""
    hasil = str(teks or "")
    hasil = _POLA_LABEL.sub("<DISAMARKAN>", hasil)
    hasil = _POLA_ANGKA_PANJANG.sub(
        lambda m: "<ANGKA_DISAMARKAN>" if len(re.sub(r"\D", "", m.group())) >= 10 else m.group(),
        hasil,
    )
    if kotak_konsultasi.tampak_identitas_pasien(hasil):
        return "[disamarkan: tampak memuat identitas pasien]"
    if len(hasil) > batas:
        return hasil[: batas - 3] + "..."
    return hasil


def _ekstrak_konteks(bound_args, res):
    """Ambil metadata aman saja (tanpa isi text/kode/pertanyaan/path penuh)."""
    konteks = {}
    if bound_args:
        path_val = bound_args.get("path")
        if path_val is not None and str(path_val).strip():
            konteks["file"] = samarkan_teks(Path(str(path_val)).name, batas=80)
        hwnd_val = bound_args.get("hwnd")
        if isinstance(hwnd_val, int):
            konteks["hwnd"] = hwnd_val

    payload = res[0] if isinstance(res, list) and res and isinstance(res[0], dict) else (res if isinstance(res, dict) else {})
    detail = payload.get("detail")
    if isinstance(detail, dict):
        if detail.get("form"):
            konteks["form"] = samarkan_teks(detail["form"], batas=80)
        if detail.get("tombol"):
            konteks["tombol"] = samarkan_teks(detail["tombol"], batas=80)
    hasil_obj = payload.get("hasil")
    if isinstance(hasil_obj, dict) and hasil_obj.get("status") is not None:
        konteks["status"] = samarkan_teks(hasil_obj["status"], batas=80)
    return konteks


def tulis_entri(entri):
    """Tulis satu baris JSONL ke FILE_LOG dengan rotasi jika ukuran >= UKURAN_MAKS_BYTE."""
    try:
        target = Path(FILE_LOG)
        arsip = target.with_name(f"{target.stem}.1{target.suffix}")
        baris = json.dumps(entri, ensure_ascii=False) + "\n"
        with _KUNCI:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and target.stat().st_size >= UKURAN_MAKS_BYTE:
                os.replace(target, arsip)
            with open(target, "a", encoding="utf-8", newline="\n") as berkas:
                berkas.write(baris)
    except Exception:  # noqa: BLE001 - gagal tulis log tidak boleh mematahkan tool MCP
        pass


def _tentukan_status(ret):
    payload = ret[0] if isinstance(ret, list) and ret and isinstance(ret[0], dict) else (ret if isinstance(ret, dict) else {})
    if payload.get("ok") is False:
        if payload.get("menunggu_izin"):
            return "menunggu", None
        galat = payload.get("galat")
        return "gagal", samarkan_teks(galat) if galat else None
    hasil_obj = payload.get("hasil")
    if isinstance(hasil_obj, dict) and hasil_obj.get("status") in ("berjalan", "menunggu", "menunggu_dialog"):
        return "menunggu", None
    return "ok", None


def catat(fn):
    """Dekorator untuk mencatat pemanggilan tool MCP ke tool_log.jsonl tanpa mengubah signature FastMCP."""
    sig = inspect.signature(fn)

    @functools.wraps(fn)
    def pembungkus(*args, **kwargs):
        mulai = time.monotonic()
        bound_args = {}
        try:
            bound = sig.bind_partial(*args, **kwargs)
            bound.apply_defaults()
            bound_args = {k: v for k, v in bound.arguments.items() if k not in _ARG_TERLARANG}
        except Exception:  # noqa: BLE001
            bound_args = {}

        ret = None
        hasil_status = "ok"
        pesan_error = None
        try:
            ret = fn(*args, **kwargs)
            hasil_status, pesan_error = _tentukan_status(ret)
            return ret
        except Exception as galat:
            hasil_status = "gagal"
            pesan_error = samarkan_teks(f"{type(galat).__name__}: {galat}")
            raise
        finally:
            durasi_ms = int(round((time.monotonic() - mulai) * 1000))
            entri = {
                "waktu": datetime.now().astimezone().isoformat(timespec="seconds"),
                "tool": fn.__name__,
                "hasil": hasil_status,
                "durasi_ms": durasi_ms,
            }
            konteks = _ekstrak_konteks(bound_args, ret)
            if konteks:
                entri["konteks"] = konteks
            if pesan_error:
                entri["pesan_error"] = pesan_error
            tulis_entri(entri)

    return pembungkus
