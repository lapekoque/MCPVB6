"""Tangkapan gambar (screenshot) jendela VB6 berdasarkan HWND (spesifikasi §6 P1 no. 5).

Dipakai broker (Admin), karena jendela VB6 berjalan sebagai Admin (C9).
- Gambar diambil dengan PrintWindow, sehingga tetap utuh walau jendela tertutup jendela lain.
- C6 Privasi: isi kontrol bisa disamarkan (pikselasi kasar, bukan blur halus yang bisa ditebak).
- File PNG disimpan di folder tetap milik broker; jalur tidak bisa ditentukan pemanggil.
Dipanggil dari: broker/server_broker.py.
"""

import ctypes
import time
from datetime import datetime

import win32gui
import win32ui
from PIL import Image

from vb6_mcp.core import jendela
from vb6_mcp.core.pipa import FOLDER_DATA_PENGGUNA

FOLDER_TANGKAPAN = FOLDER_DATA_PENGGUNA / "tangkapan"
SIMPAN_MAKS = 20                 # hanya 20 tangkapan terakhir yang disimpan (C10: batas jumlah)
PW_RENDERFULLCONTENT = 0x2       # PrintWindow lewat DWM: ikut menggambar isi yang tertutup
UKURAN_PIKSEL_SAMAR = 12         # makin besar makin kasar
PILIHAN_SAMARKAN = ("isian", "semua", "tidak")

# Kelas kontrol yang biasanya memuat data (isi ketikan, daftar, tabel). Label VB6 tidak punya
# HWND (windowless), jadi tidak bisa dikenali di sini; gunakan samarkan="semua" bila perlu.
POTONGAN_KELAS_ISIAN = (
    "textbox", "edit", "richedit", "combobox", "listbox", "flexgrid", "datagrid",
    "dbgrid", "listview", "syslistview32", "systreeview32", "treeview",
    "maskedbox", "msmask", "dtpicker", "datetimepick",
)

user32 = ctypes.WinDLL("user32", use_last_error=True)


class TidakBisaDitangkap(Exception):
    """Jendela tidak bisa/boleh ditangkap; pesannya diteruskan apa adanya ke pemanggil."""


def kelas_isian(kelas):
    nama = (kelas or "").lower()
    return any(potongan in nama for potongan in POTONGAN_KELAS_ISIAN)


def ambil_gambar(hwnd):
    """Bitmap utuh satu jendela (termasuk bingkai) sebagai Image Pillow, lewat PrintWindow."""
    kiri, atas, kanan, bawah = win32gui.GetWindowRect(hwnd)
    lebar, tinggi = kanan - kiri, bawah - atas
    if lebar <= 0 or tinggi <= 0:
        raise TidakBisaDitangkap("ukuran jendela nol (diminimize?)")

    dc_jendela = win32gui.GetWindowDC(hwnd)
    dc_sumber = win32ui.CreateDCFromHandle(dc_jendela)
    dc_memori = dc_sumber.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    try:
        bitmap.CreateCompatibleBitmap(dc_sumber, lebar, tinggi)
        dc_memori.SelectObject(bitmap)
        berhasil = user32.PrintWindow(hwnd, dc_memori.GetSafeHdc(), PW_RENDERFULLCONTENT)
        info = bitmap.GetInfo()
        data = bitmap.GetBitmapBits(True)
        gambar = Image.frombuffer("RGB", (info["bmWidth"], info["bmHeight"]), data, "raw", "BGRX", 0, 1)
    finally:
        win32gui.DeleteObject(bitmap.GetHandle())
        dc_memori.DeleteDC()
        dc_sumber.DeleteDC()
        win32gui.ReleaseDC(hwnd, dc_jendela)
    return gambar, bool(berhasil), (kiri, atas)


def gambar_kosong(gambar):
    """True bila gambar satu warna saja (tanda PrintWindow gagal menggambar)."""
    return gambar.getcolors(1) is not None  # None bila warnanya lebih dari satu


def pikselasi(gambar, kotak):
    """Menyamarkan satu area: dikecilkan lalu dibesarkan lagi (kotak-kotak kasar)."""
    kiri, atas, kanan, bawah = kotak
    if kanan - kiri < 2 or bawah - atas < 2:
        return
    potongan = gambar.crop(kotak)
    kecil = potongan.resize(
        (max(1, (kanan - kiri) // UKURAN_PIKSEL_SAMAR), max(1, (bawah - atas) // UKURAN_PIKSEL_SAMAR)),
        Image.Resampling.BILINEAR,
    )
    gambar.paste(kecil.resize(potongan.size, Image.Resampling.NEAREST), (kiri, atas))


def area_isian(hwnd, exe_vb6, asal):
    """Kotak (dalam koordinat gambar) setiap kontrol isian yang terlihat di bawah jendela."""
    kotak = []
    for kontrol in jendela.daftar_kontrol(hwnd, exe_vb6, 10)["kontrol"]:
        if not kontrol["terlihat"] or not kelas_isian(kontrol["kelas"]):
            continue
        r = kontrol["rect"]
        kiri, atas = r["kiri"] - asal[0], r["atas"] - asal[1]
        kotak.append((kiri, atas, kiri + r["lebar"], atas + r["tinggi"]))
    return kotak


def batasi_jumlah_file():
    """Hapus tangkapan lama, sisakan SIMPAN_MAKS file terbaru."""
    berkas = sorted(FOLDER_TANGKAPAN.glob("tangkapan_*.png"), key=lambda p: p.stat().st_mtime, reverse=True)
    for lama in berkas[SIMPAN_MAKS:]:
        try:
            lama.unlink()
        except OSError:
            pass


def alasan_tidak_tergambar(hwnd):
    """Teks alasan bila jendela tidak bisa ditangkap dengan benar, atau None bila bisa.

    IDE VB6 yang diminimize: VB6 MENYEMBUNYIKAN jendela wndclass_desked_gsk (bukan iconic) dan
    menyisakan IDEOwner di -32000. Gambar jendela tersembunyi tidak bisa dipercaya (kosong/lama).
    MCP tidak memulihkan jendela sendiri agar layar & fokus pengguna tidak berubah (C7).
    """
    kelas = win32gui.GetClassName(hwnd)
    if not win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
        if kelas in (jendela.KELAS_IDE_VB6, "IDEOwner"):
            return ("IDE VB6 sedang diminimize (VB6 menyembunyikan jendela utamanya). Minta pengguna "
                    "memulihkannya dari taskbar; MCP tidak memulihkan sendiri (C7).")
        return "Jendela sedang tersembunyi atau diminimize; tidak bisa ditangkap. Minta pengguna menampilkannya."
    return None


def tangkap_jendela(hwnd, exe_vb6, samarkan="isian"):
    """Memotret jendela VB6, menyamarkan sesuai pilihan, menyimpan PNG. Mengembalikan info file."""
    jendela.pastikan_sasaran(hwnd, exe_vb6)
    if samarkan not in PILIHAN_SAMARKAN:
        raise TidakBisaDitangkap(f"samarkan harus salah satu dari {PILIHAN_SAMARKAN}")
    alasan = alasan_tidak_tergambar(hwnd)
    if alasan:
        raise TidakBisaDitangkap(alasan)

    mulai = time.monotonic()
    gambar, berhasil, asal = ambil_gambar(hwnd)
    if not berhasil or gambar_kosong(gambar):
        raise TidakBisaDitangkap("PrintWindow tidak menghasilkan gambar (jendela belum tergambar?)")

    jumlah_samar = 0
    if samarkan == "semua":
        pikselasi(gambar, (0, 0, gambar.width, gambar.height))
        jumlah_samar = 1
    elif samarkan == "isian":
        for kotak in area_isian(hwnd, exe_vb6, asal):
            kiri, atas = max(0, kotak[0]), max(0, kotak[1])
            kanan, bawah = min(gambar.width, kotak[2]), min(gambar.height, kotak[3])
            if kanan > kiri and bawah > atas:
                pikselasi(gambar, (kiri, atas, kanan, bawah))
                jumlah_samar += 1

    FOLDER_TANGKAPAN.mkdir(parents=True, exist_ok=True)
    nama = f"tangkapan_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{hwnd}.png"
    jalur = FOLDER_TANGKAPAN / nama
    gambar.save(jalur, "PNG", optimize=True)
    batasi_jumlah_file()

    return {
        "file": str(jalur),
        "lebar": gambar.width,
        "tinggi": gambar.height,
        "judul": win32gui.GetWindowText(hwnd),
        "samarkan": samarkan,
        "area_disamarkan": jumlah_samar,
        "catatan_samar": "Label VB6 tidak punya HWND sehingga tidak ikut disamarkan pada pilihan 'isian'."
        if samarkan == "isian" else None,
        "durasi_detik": round(time.monotonic() - mulai, 2),
    }
