"""Inspeksi jendela & kontrol lewat HWND (spesifikasi §6 P1 no. 2). Hanya membaca.

Dipakai broker (Admin) agar bisa membaca jendela VB6 yang juga Admin.
Sasaran dibatasi ke jendela milik proses VB6.EXE (rancangan C9 §3 no. 2).
Dipanggil dari: broker/server_broker.py.
"""

import ctypes
import os
import re
from ctypes import wintypes

import win32api
import win32con
import win32gui
import win32process

from vb6_mcp.core import compat

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.SendMessageTimeoutW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
]
user32.SendMessageTimeoutW.restype = wintypes.LPARAM

KELAS_IDE_VB6 = "wndclass_desked_gsk"
PESAN_IDE_DIMINIMIZE = ("IDE VB6 sedang diminimize (VB6 menyembunyikan jendela utamanya). Minta pengguna "
                        "memulihkannya dari taskbar; MCP tidak memulihkan sendiri (C7).")
PANJANG_TEKS_MAKS = 200   # teks kontrol dipotong agar jawaban tetap kecil
KONTROL_MAKS = 500        # batas jumlah kontrol per inspeksi (C8: tetap cepat)
BATAS_PESAN_MILIDETIK = 200

# Judul IDE VB6: "<Project> - Microsoft Visual Basic [design]" / "[run]" / "[break]"
POLA_JUDUL_IDE = re.compile(r"^(?:(?P<project>.*?) - )?Microsoft Visual Basic(?: \[(?P<status>\w+)\])?")


class SasaranDitolak(Exception):
    """HWND bukan milik proses yang diizinkan."""


def nama_exe_proses(pid):
    """Path lengkap EXE sebuah proses, atau '' bila tidak terbaca."""
    try:
        handle = win32api.OpenProcess(win32con.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    except win32api.error:
        return ""
    try:
        return win32process.GetModuleFileNameEx(handle, None)
    except win32api.error:
        return ""
    finally:
        win32api.CloseHandle(handle)


def pid_jendela(hwnd):
    return win32process.GetWindowThreadProcessId(hwnd)[1]


def jendela_milik_vb6(hwnd, exe_vb6):
    """True bila HWND milik proses yang EXE-nya sama dengan VB6.EXE yang dikonfigurasi."""
    if not win32gui.IsWindow(hwnd):
        return False
    path = nama_exe_proses(pid_jendela(hwnd))
    return bool(path) and os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(exe_vb6))


def pastikan_sasaran(hwnd, exe_vb6):
    if not jendela_milik_vb6(hwnd, exe_vb6):
        raise SasaranDitolak(f"HWND {hwnd} bukan jendela VB6.EXE (atau sudah tertutup).")


def baca_teks(hwnd):
    """Teks kontrol lewat WM_GETTEXT dengan batas waktu (tidak macet bila jendela hang)."""
    panjang = ctypes.c_size_t()
    if not user32.SendMessageTimeoutW(hwnd, win32con.WM_GETTEXTLENGTH, 0, 0,
                                      win32con.SMTO_ABORTIFHUNG, BATAS_PESAN_MILIDETIK, ctypes.byref(panjang)):
        return None
    ukuran = min(panjang.value, 4096) + 1
    penampung = ctypes.create_unicode_buffer(ukuran)
    hasil = ctypes.c_size_t()
    if not user32.SendMessageTimeoutW(hwnd, win32con.WM_GETTEXT, ukuran, ctypes.addressof(penampung),
                                      win32con.SMTO_ABORTIFHUNG, BATAS_PESAN_MILIDETIK, ctypes.byref(hasil)):
        return None
    teks = penampung.value
    return teks if len(teks) <= PANJANG_TEKS_MAKS else teks[:PANJANG_TEKS_MAKS] + "…"


def info_jendela(hwnd):
    """Data dasar satu jendela/kontrol: kelas, id, teks, rect layar, terlihat, aktif."""
    kiri, atas, kanan, bawah = win32gui.GetWindowRect(hwnd)
    return {
        "hwnd": hwnd,
        "kelas": win32gui.GetClassName(hwnd),
        "id": win32gui.GetDlgCtrlID(hwnd) if win32gui.GetParent(hwnd) else None,
        "teks": baca_teks(hwnd),
        "rect": {"kiri": kiri, "atas": atas, "lebar": kanan - kiri, "tinggi": bawah - atas},
        "terlihat": bool(win32gui.IsWindowVisible(hwnd)),
        "aktif": bool(win32gui.IsWindowEnabled(hwnd)),
    }


def status_ide(judul):
    """Membaca nama project dan status IDE (design/run/break) dari judul jendela utama VB6."""
    cocok = POLA_JUDUL_IDE.match(judul or "")
    if not cocok:
        return {"project": None, "status": None}
    return {"project": cocok.group("project"), "status": cocok.group("status") or "tanpa_project"}


def daftar_jendela_vb6(exe_vb6, termasuk_tersembunyi=False):
    """Semua jendela tingkat atas milik VB6.EXE, plus status IDE untuk jendela utamanya.

    Jendela utama IDE yang diminimize (disembunyikan VB6) tetap dicantumkan walau
    termasuk_tersembunyi=False, dengan ide.diminimize = True (temuan 07-12-2026).
    """
    milik_vb6 = []

    def kumpulkan(hwnd, _):
        if jendela_milik_vb6(hwnd, exe_vb6):
            milik_vb6.append(hwnd)
        return True

    win32gui.EnumWindows(kumpulkan, None)
    pid_minimize = compat.pid_ide_diminimize({pid_jendela(h) for h in milik_vb6})

    hasil = []
    for hwnd in milik_vb6:
        kelas = win32gui.GetClassName(hwnd)
        terlihat = win32gui.IsWindowVisible(hwnd)
        ide_minimize = kelas == KELAS_IDE_VB6 and not terlihat and pid_jendela(hwnd) in pid_minimize
        if not termasuk_tersembunyi and not terlihat and not ide_minimize:
            continue
        data = info_jendela(hwnd)
        data["pid"] = pid_jendela(hwnd)
        if kelas == KELAS_IDE_VB6:
            data["ide"] = {**status_ide(data["teks"]), "diminimize": ide_minimize}
        hasil.append(data)
    return hasil


def daftar_kontrol(hwnd, exe_vb6, kedalaman_maks=3):
    """Pohon kontrol di bawah sebuah jendela VB6, sampai kedalaman tertentu.

    Hasil berupa daftar datar; setiap kontrol membawa `induk` dan `kedalaman`
    agar pohonnya bisa disusun ulang tanpa jawaban bertingkat yang besar.
    """
    pastikan_sasaran(hwnd, exe_vb6)
    kedalaman_maks = max(1, min(int(kedalaman_maks), 10))
    hasil = []
    terpotong = False

    def telusuri(induk, kedalaman):
        nonlocal terpotong
        anak = win32gui.GetWindow(induk, win32con.GW_CHILD)
        while anak:
            if len(hasil) >= KONTROL_MAKS:
                terpotong = True
                return
            data = info_jendela(anak)
            data["induk"] = induk
            data["kedalaman"] = kedalaman
            hasil.append(data)
            if kedalaman < kedalaman_maks:
                telusuri(anak, kedalaman + 1)
            anak = win32gui.GetWindow(anak, win32con.GW_HWNDNEXT)

    telusuri(hwnd, 1)
    return {"jendela": info_jendela(hwnd), "kontrol": hasil, "jumlah": len(hasil), "terpotong": terpotong}
