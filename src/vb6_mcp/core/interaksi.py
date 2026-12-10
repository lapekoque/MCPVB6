"""Interaksi UI & keyboard ke jendela VB6 (spesifikasi §6 P1 no. 3). Dijalankan di broker (Admin).

Urutan cara (spesifikasi §2): pesan HWND dulu (tidak merebut kursor/fokus pengguna);
klik fisik / keyboard fisik hanya bila perlu, dengan pagar:
- C7: hanya saat pengguna diam (tidak menyentuh mouse/keyboard ±1,5 detik), jendela sasaran
  dipastikan aktif sebelum input dikirim, posisi kursor & jendela pengguna dikembalikan;
- C5: tombol/aksi data (Simpan/Hapus/Ubah/Posting/Save/Delete/Update, daftar bisa diatur)
  diblokir saat aplikasi berjalan (IDE status run/break). Persetujuan pengguna belum tersedia,
  jadi untuk sekarang aksi data SELALU ditolak.
Dipanggil dari: broker/server_broker.py.
"""

import ctypes
import re
import time
from ctypes import wintypes

import win32api
import win32con
import win32gui

from vb6_mcp.core import jendela

user32 = ctypes.WinDLL("user32", use_last_error=True)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


DIAM_MIN_DETIK = 1.5
PANJANG_TOMBOL_MAKS = 200
BATAS_SETTEXT_MILIDETIK = 2000

# Kelas kontrol yang menerima teks (VB6 desain/IDE: Thunder*, hasil compile: ThunderRT6*)
POLA_KELAS_TEKS = re.compile(r"(Edit|TextBox|ComboBox)", re.IGNORECASE)
POLA_KELAS_TOMBOL = re.compile(r"(Button|CheckBox|OptionButton)", re.IGNORECASE)


class AksiDitolak(Exception):
    """Aksi ditolak pagar (C5/C7) atau sasaran tidak cocok. Pesannya bahasa sederhana."""


class ButuhIzin(Exception):
    """C5: aksi data boleh dilakukan hanya setelah PENGGUNA mengizinkan di kotak izin broker.

    `detail` ditampilkan di kotak izin (core/kotak_izin.py) dan dikirim ke vb6-mcp.
    """

    def __init__(self, pesan, detail):
        super().__init__(pesan)
        self.detail = detail


# ---------------------------------------------------------------- pagar

def detik_pengguna_diam():
    """Berapa detik sejak pengguna terakhir menyentuh mouse/keyboard."""
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(LASTINPUTINFO)
    user32.GetLastInputInfo(ctypes.byref(info))
    return (win32api.GetTickCount() - info.dwTime) / 1000.0


def pastikan_pengguna_diam():
    """C7: input fisik hanya dikirim saat pengguna tidak sedang memakai mouse/keyboard."""
    diam = detik_pengguna_diam()
    if diam < DIAM_MIN_DETIK:
        raise AksiDitolak(
            f"Pengguna sedang memakai mouse/keyboard ({diam:.1f} dtk lalu). "
            "Aksi fisik dibatalkan; coba lagi saat pengguna diam."
        )


def teks_tanpa_akselerator(teks):
    """'&Simpan' -> 'simpan' (tanda & di caption VB6 = huruf garis bawah)."""
    return (teks or "").replace("&", "").strip().lower()


def adalah_aksi_data(teks, daftar_kata):
    """True bila caption mengandung salah satu kata aksi data sebagai kata utuh."""
    bersih = teks_tanpa_akselerator(teks)
    return any(re.search(rf"\b{re.escape(kata.lower())}\b", bersih) for kata in daftar_kata)


def status_ide_proses(pid):
    """Status IDE (design/run/break/...) dari jendela utama VB6 milik proses `pid`; None bila tidak ada."""
    hasil = []

    def periksa(hwnd, _):
        if jendela.pid_jendela(hwnd) == pid and win32gui.GetClassName(hwnd) == jendela.KELAS_IDE_VB6:
            hasil.append(jendela.status_ide(win32gui.GetWindowText(hwnd))["status"])
        return True

    win32gui.EnumWindows(periksa, None)
    return hasil[0] if hasil else None


def tombol_pemicu_aksi(tombol):
    """True bila urutan tombol berisi Enter atau Alt+huruf/angka (keputusan pengguna 07-12-2026:
    saat aplikasi berjalan keduanya bisa memicu Simpan lewat tombol Default / akselerator).
    Alt+tombol khusus (mis. %{F4} menutup form, %{DOWN} membuka ComboBox) tidak termasuk."""
    return bool(re.search(r"\{ENTER|~|%[A-Za-z0-9]", tombol, re.IGNORECASE))


def pastikan_bukan_aksi_data(hwnd, keamanan, izin_pengguna=False, teks=None, nama_aksi=None, paksa=False):
    """C5: aksi pada tombol data saat aplikasi berjalan.

    `teks` = teks yang diperiksa (bawaan: caption kontrol `hwnd`; untuk dialog: isi pesannya).
    `paksa` = anggap aksi data tanpa melihat teks (Enter / Alt+huruf saat aplikasi berjalan).
    1. db_target_declared bukan "uji" -> selalu ditolak (dibaca ulang dari config setiap kali).
    2. belum ada izin pengguna -> ButuhIzin (broker menampilkan kotak izin, core/kotak_izin.py).
    3. ada izin pengguna (hanya dari kotak izin; izin dari pemanggil dibuang broker) -> boleh.
    """
    if teks is None:
        teks = jendela.baca_teks(hwnd) or ""
    if not paksa and not adalah_aksi_data(teks, keamanan["data_action_words"]):
        return False
    status = status_ide_proses(jendela.pid_jendela(hwnd))
    if status == "design":
        return False  # di mode desain, klik hanya memilih kontrol; tidak ada data yang berubah

    from vb6_mcp.core.konfigurasi import baca_konfigurasi

    target_db = baca_konfigurasi()["safety_guardrails"]["db_target_declared"]
    nama_tombol = nama_aksi or teks_tanpa_akselerator(teks)
    if target_db != "uji":
        raise AksiDitolak(
            f"'{nama_tombol}' adalah aksi data (C5) dan aplikasi sedang {status or 'berjalan'}. "
            f"Ditolak: database belum dinyatakan database uji (db_target_declared = '{target_db}')."
        )
    if not izin_pengguna:
        raise ButuhIzin(
            f"'{nama_tombol}' adalah aksi data (C5): butuh persetujuan pengguna.",
            {
                "tombol": nama_tombol,
                "form": win32gui.GetWindowText(akar(hwnd)),
                "status_aplikasi": status,
                "db_target_declared": target_db,
            },
        )
    return True


def pastikan_bisa_dipakai(hwnd):
    if not win32gui.IsWindowVisible(hwnd):
        if win32gui.GetClassName(akar(hwnd)) in (jendela.KELAS_IDE_VB6, "IDEOwner"):
            raise AksiDitolak(jendela.PESAN_IDE_DIMINIMIZE)
        raise AksiDitolak(f"HWND {hwnd} tidak terlihat.")
    if not win32gui.IsWindowEnabled(hwnd):
        raise AksiDitolak(f"HWND {hwnd} tidak aktif (disabled).")


def akar(hwnd):
    return win32gui.GetAncestor(hwnd, win32con.GA_ROOT)


def jadikan_aktif(hwnd):
    """Membawa jendela puncak sasaran ke depan, lalu memastikan benar-benar aktif (C7)."""
    from pywinauto.controls.hwndwrapper import HwndWrapper

    puncak = akar(hwnd)
    HwndWrapper(puncak).set_focus()
    time.sleep(0.05)
    aktif = win32gui.GetForegroundWindow()
    if akar(aktif) != puncak:
        raise AksiDitolak("Jendela sasaran tidak bisa diaktifkan; input fisik dibatalkan agar tidak salah sasaran.")


def kembalikan_jendela_pengguna(sebelumnya, exe_vb6):
    """Mengembalikan jendela yang tadi dipakai pengguna, bila itu bukan jendela VB6."""
    if sebelumnya and win32gui.IsWindow(sebelumnya) and not jendela.jendela_milik_vb6(sebelumnya, exe_vb6):
        try:
            from pywinauto.controls.hwndwrapper import HwndWrapper

            HwndWrapper(sebelumnya).set_focus()
        except Exception:
            pass  # tidak fatal: hanya kenyamanan pengguna


# ---------------------------------------------------------------- aksi

def klik(hwnd, exe_vb6, keamanan, x=None, y=None, fisik=False, izin_pengguna=False):
    """Klik sebuah kontrol.

    - Tanpa x/y & bukan fisik: tombol -> BM_CLICK; kontrol lain -> klik kiri di tengah lewat pesan.
    - x/y = titik relatif terhadap pojok kiri-atas kontrol, dalam piksel (mis. sel MSFlexGrid).
    - fisik=True: kursor sungguhan (C7), untuk kontrol yang tidak menanggapi pesan HWND.
    Semua lewat PostMessage, sehingga broker tidak ikut tertahan bila klik membuka MsgBox.
    """
    jendela.pastikan_sasaran(hwnd, exe_vb6)
    pastikan_bisa_dipakai(hwnd)
    pastikan_bukan_aksi_data(hwnd, keamanan, izin_pengguna)

    kiri, atas, kanan, bawah = win32gui.GetWindowRect(hwnd)
    lebar, tinggi = kanan - kiri, bawah - atas
    rel_x = lebar // 2 if x is None else int(x)
    rel_y = tinggi // 2 if y is None else int(y)
    if not (0 <= rel_x < lebar and 0 <= rel_y < tinggi):
        raise AksiDitolak(f"Titik ({rel_x},{rel_y}) di luar kontrol ({lebar}x{tinggi}).")

    if fisik:
        pastikan_pengguna_diam()
        posisi_awal = win32api.GetCursorPos()
        sebelumnya = win32gui.GetForegroundWindow()
        try:
            jadikan_aktif(hwnd)
            win32api.SetCursorPos((kiri + rel_x, atas + rel_y))
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
        finally:
            win32api.SetCursorPos(posisi_awal)
        kembalikan_jendela_pengguna(sebelumnya, exe_vb6)
        return {"cara": "fisik", "titik": [rel_x, rel_y]}

    if x is None and y is None and POLA_KELAS_TOMBOL.search(win32gui.GetClassName(hwnd)):
        win32gui.PostMessage(hwnd, win32con.BM_CLICK, 0, 0)
        return {"cara": "BM_CLICK"}

    # Titik klien = titik layar dikurangi pojok area klien
    klien_x, klien_y = win32gui.ScreenToClient(hwnd, (kiri + rel_x, atas + rel_y))
    lparam = win32api.MAKELONG(klien_x & 0xFFFF, klien_y & 0xFFFF)
    win32gui.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
    win32gui.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, lparam)
    return {"cara": "pesan_mouse", "titik": [rel_x, rel_y]}


def isi_teks(hwnd, exe_vb6, teks):
    """Mengganti isi TextBox/Edit/ComboBox lewat WM_SETTEXT, lalu membaca ulang untuk bukti."""
    jendela.pastikan_sasaran(hwnd, exe_vb6)
    pastikan_bisa_dipakai(hwnd)
    kelas = win32gui.GetClassName(hwnd)
    if not POLA_KELAS_TEKS.search(kelas):
        raise AksiDitolak(f"Kelas '{kelas}' bukan kontrol teks (Edit/TextBox/ComboBox).")
    teks = str(teks)
    if len(teks) > 4000:
        raise AksiDitolak("Teks lebih dari 4000 huruf.")

    penampung = ctypes.create_unicode_buffer(teks)
    hasil = ctypes.c_size_t()
    berhasil = jendela.user32.SendMessageTimeoutW(
        hwnd, win32con.WM_SETTEXT, 0, ctypes.addressof(penampung),
        win32con.SMTO_ABORTIFHUNG, BATAS_SETTEXT_MILIDETIK, ctypes.byref(hasil),
    )
    if not berhasil:
        raise AksiDitolak("Kontrol tidak menjawab dalam 2 detik (mungkin sedang menampilkan pesan).")
    terbaca = jendela.baca_teks(hwnd)
    return {"cara": "WM_SETTEXT", "terverifikasi": terbaca == teks[: jendela.PANJANG_TEKS_MAKS] or (
        terbaca is not None and terbaca.endswith("…") and teks.startswith(terbaca[:-1]))}


def kirim_tombol(hwnd, exe_vb6, keamanan, tombol, izin_pengguna=False):
    """Mengirim tombol keyboard (sintaks pywinauto: {F5}, {F8}, ^{BREAK}, {TAB}, {ENTER}, {ESC}, teks biasa).

    Butuh fokus, jadi termasuk input fisik: pagar C7 berlaku. Bila sasaran tombol data dan
    tombolnya Enter/Spasi saat aplikasi berjalan, C5 berlaku.
    """
    jendela.pastikan_sasaran(hwnd, exe_vb6)
    pastikan_bisa_dipakai(hwnd)
    tombol = str(tombol)
    if not tombol or len(tombol) > PANJANG_TOMBOL_MAKS:
        raise AksiDitolak(f"Tombol kosong atau lebih dari {PANJANG_TOMBOL_MAKS} karakter.")
    if tombol_pemicu_aksi(tombol):
        # Enter / Alt+huruf saat aplikasi berjalan: selalu dianggap aksi data (C5)
        pastikan_bukan_aksi_data(hwnd, keamanan, izin_pengguna, paksa=True,
                                 nama_aksi=f"tombol keyboard {tombol}")
    elif re.search(r"\{SPACE| ", tombol, re.IGNORECASE):
        # Spasi pada tombol data yang sedang fokus = menekan tombol itu
        pastikan_bukan_aksi_data(hwnd, keamanan, izin_pengguna)

    pastikan_pengguna_diam()
    sebelumnya = win32gui.GetForegroundWindow()
    jadikan_aktif(hwnd)
    if akar(hwnd) != hwnd:
        # Kontrol anak: arahkan fokus keyboard ke kontrol itu (lewat thread jendela sasaran)
        from pywinauto.controls.hwndwrapper import HwndWrapper

        HwndWrapper(hwnd).set_keyboard_focus()

    from pywinauto.keyboard import send_keys

    send_keys(tombol, pause=0.02, with_spaces=True, with_tabs=True, with_newlines=True)
    time.sleep(0.1)
    kembalikan_jendela_pengguna(sebelumnya, exe_vb6)
    return {"cara": "keyboard", "tombol": tombol}
