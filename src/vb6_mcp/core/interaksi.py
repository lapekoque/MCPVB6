"""Interaksi UI & keyboard ke jendela VB6 (spesifikasi §6 P1 no. 3). Dijalankan di broker (Admin).

Urutan cara (spesifikasi §2; keputusan "1 ya 2 hanya saat mengetik/mengklik" 10-12-2026):
1. PESAN ke HWND: klik (BM_CLICK/WM_LBUTTON*) dan KEYBOARD SENDIRI MCP (WM_KEYDOWN/WM_CHAR; Shift/Ctrl/Alt
   dipasang lewat AttachThreadInput + SetKeyboardState di thread VB6). Fokus & kursor pengguna tidak disentuh
   (terbukti spike lanjutan 34), jadi tidak menunggu pengguna diam;
2. perintah MENU IDE lewat UI Automation, lalu fokus dikembalikan ke jendela pengguna (IDE di depan ±0,3 dtk);
3. klik fisik / keyboard fisik hanya sebagai cadangan, dengan pagar:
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

from vb6_mcp.core import jendela, kursor_bayangan

user32 = ctypes.WinDLL("user32", use_last_error=True)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


DIAM_MIN_DETIK = 1.5
PANJANG_TOMBOL_MAKS = 200
JEDA_PENGUBAH = 0.3       # detik: beri VB6 waktu memproses tombol berpengubah sebelum status Shift/Ctrl dipulihkan
SINKRON_PENGUBAH = True   # tunggu VB6 benar-benar memproses tombol berpengubah (WM_NULL bolak-balik) sebelum dipulihkan
VK_PENGUBAH = {win32con.VK_SHIFT: (win32con.VK_SHIFT, win32con.VK_LSHIFT),
               win32con.VK_CONTROL: (win32con.VK_CONTROL, win32con.VK_LCONTROL),
               win32con.VK_MENU: (win32con.VK_MENU, win32con.VK_LMENU)}
PENGUBAH_UTAMA = {  # tombol pengubah apa pun -> VK_SHIFT / VK_CONTROL / VK_MENU
    win32con.VK_SHIFT: win32con.VK_SHIFT, win32con.VK_LSHIFT: win32con.VK_SHIFT, win32con.VK_RSHIFT: win32con.VK_SHIFT,
    win32con.VK_CONTROL: win32con.VK_CONTROL, win32con.VK_LCONTROL: win32con.VK_CONTROL,
    win32con.VK_RCONTROL: win32con.VK_CONTROL,
    win32con.VK_MENU: win32con.VK_MENU, win32con.VK_LMENU: win32con.VK_MENU, win32con.VK_RMENU: win32con.VK_MENU,
}
SEMUA_VK_PENGUBAH = set(PENGUBAH_UTAMA)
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


def _cari_pemilik_ide(hwnd_ide):
    """Temukan jendela IDEOwner milik IDE VB6 ini (lewat GW_OWNER atau PID yang sama)."""
    owner = win32gui.GetWindow(hwnd_ide, win32con.GW_OWNER)
    if owner and win32gui.IsWindow(owner) and win32gui.GetClassName(owner) == "IDEOwner":
        return owner
    pid = jendela.pid_jendela(hwnd_ide)
    ditemukan = []

    def periksa(h, _):
        if win32gui.IsWindowVisible(h) and win32gui.GetClassName(h) == "IDEOwner":
            if jendela.pid_jendela(h) == pid:
                ditemukan.append(h)
        return True

    win32gui.EnumWindows(periksa, None)
    return ditemukan[0] if ditemukan else None


def pulihkan_ide_jika_diminimize(hwnd, exe_vb6):
    """Pulihkan otomatis IDE VB6 yang diminimize lalu kembalikan fokus ke jendela pengguna."""
    if win32gui.IsWindowVisible(hwnd):
        return True
    puncak = akar(hwnd)
    if win32gui.GetClassName(puncak) != jendela.KELAS_IDE_VB6:
        return False
    sebelumnya = jendela_pengguna(exe_vb6)
    owner = _cari_pemilik_ide(puncak)
    win32gui.ShowWindow(owner or puncak, win32con.SW_RESTORE)
    batas = time.monotonic() + 1.5
    dicoba_puncak = owner is None
    while time.monotonic() < batas:
        if win32gui.IsWindowVisible(hwnd):
            break
        if not dicoba_puncak and time.monotonic() >= batas - 1.1:
            win32gui.ShowWindow(puncak, win32con.SW_RESTORE)
            dicoba_puncak = True
        time.sleep(0.05)
    if sebelumnya and not jendela.jendela_milik_vb6(sebelumnya, exe_vb6):
        time.sleep(0.05)
        _kembalikan_depan(sebelumnya)
        jaga_fokus(sebelumnya, exe_vb6)
    return bool(win32gui.IsWindowVisible(hwnd))


def pastikan_bisa_dipakai(hwnd, exe_vb6=None):
    if not win32gui.IsWindowVisible(hwnd):
        if exe_vb6 and pulihkan_ide_jika_diminimize(hwnd, exe_vb6):
            pass
        elif win32gui.GetClassName(akar(hwnd)) in (jendela.KELAS_IDE_VB6, "IDEOwner"):
            raise AksiDitolak(jendela.PESAN_IDE_DIMINIMIZE)
        else:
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
            # set_focus biasa ditolak Windows bila broker bukan jendela depan (uji lanjutan 35): pakai cara
            # AttachThreadInput yang terbukti di spike lanjutan 34
            _kembalikan_depan(sebelumnya)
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
    pastikan_bisa_dipakai(hwnd, exe_vb6)
    pastikan_bukan_aksi_data(hwnd, keamanan, izin_pengguna)

    kiri, atas, kanan, bawah = win32gui.GetWindowRect(hwnd)
    lebar, tinggi = kanan - kiri, bawah - atas
    rel_x = lebar // 2 if x is None else int(x)
    rel_y = tinggi // 2 if y is None else int(y)
    if not (0 <= rel_x < lebar and 0 <= rel_y < tinggi):
        raise AksiDitolak(f"Titik ({rel_x},{rel_y}) di luar kontrol ({lebar}x{tinggi}).")

    kursor_bayangan.tunjuk_kontrol(hwnd, "klik fisik" if fisik else "klik", rel_x, rel_y)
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

    jaga_fokus(jendela_pengguna(exe_vb6), exe_vb6)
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
    pastikan_bisa_dipakai(hwnd, exe_vb6)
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


def rencana_pesan(tombol):
    """Sintaks tombol pywinauto ({F5}, ^o, +{F7}, {HOME}, teks biasa) -> daftar pesan keyboard.

    [{"jenis": "tombol", "vk", "scan", "ext", "pengubah": [VK_SHIFT/VK_CONTROL/VK_MENU]}
     | {"jenis": "huruf", "huruf": "a"}]. Shift/Ctrl/Alt bukan pesan sendiri: dipasang sebagai status.
    """
    from pywinauto.keyboard import KeyAction, parse_keys

    rencana, ditahan = [], []
    for aksi in parse_keys(tombol, with_spaces=True, with_tabs=True, with_newlines=True):
        vk, scan, bendera = aksi._get_key_info()
        if vk in SEMUA_VK_PENGUBAH:
            utama = PENGUBAH_UTAMA[vk]

            if aksi.down and utama not in ditahan:
                ditahan.append(utama)
            if aksi.up and not aksi.down and utama in ditahan:
                ditahan.remove(utama)
            continue
        if type(aksi) is KeyAction and vk == 0 and not ditahan:
            rencana.append({"jenis": "huruf", "huruf": aksi.key})
            continue
        if vk == 0:  # huruf unicode bersama Ctrl/Alt: pakai kode tombolnya
            vk = win32api.VkKeyScan(aksi.key) & 0xFF
            scan = win32api.MapVirtualKey(vk, 0)
        rencana.append({"jenis": "tombol", "vk": vk, "scan": scan, "ext": bool(bendera & 1),
                        "pengubah": list(ditahan)})
    return rencana


def _tunggu_diproses(hwnd, kali=3):
    """Tunggu thread VB6 sampai ke antrean pesannya lagi (WM_NULL dikirim & dijawab beberapa kali), agar
    tombol yang baru di-post sudah diproses sebelum status Shift/Ctrl dipulihkan. Batas 1 dtk per kali."""
    hasil = ctypes.c_size_t()
    for _ in range(kali):
        jendela.user32.SendMessageTimeoutW(hwnd, win32con.WM_NULL, 0, 0, win32con.SMTO_ABORTIFHUNG, 1000,
                                           ctypes.byref(hasil))
        time.sleep(0.03)


PEMANASAN_PENGUBAH = True
# Pengubah yang dipanaskan. Alt TIDAK: pesan Alt saja bisa membuka menu IDE, dan Alt+F4 sudah terbukti jalan.
VK_PEMANASAN = (win32con.VK_SHIFT, win32con.VK_CONTROL)


def _panaskan_pengubah(hwnd, pengubah):
    """Temuan lanjutan 36 (12-12-2026, lewat broker): sesudah IDE menjalankan F5/Alt+F4/muat ulang, Shift+F7 sebagai
    pesan sering TIDAK berpengaruh (0/3). Berhasil 6/6 bila VB6 lebih dulu MEMPROSES pesan tombol Shift selagi status
    Shift masih lepas, seperti keyboard asli yang selalu mengirim Shift-turun sebelum F7. Status Shift dipasang
    sebelum pesan Shift diproses -> tetap gagal (0/3). Jadi: kirim pesan pengubah, tunggu diproses, baru pasang
    status."""
    terkirim = False
    for vk in pengubah:
        if vk not in VK_PEMANASAN:
            continue
        scan = user32.MapVirtualKeyW(vk, 0) & 0xFF
        win32gui.PostMessage(hwnd, win32con.WM_KEYDOWN, vk, 1 | (scan << 16))
        win32gui.PostMessage(hwnd, win32con.WM_KEYUP, vk, 1 | (scan << 16) | 0xC0000000)
        terkirim = True
    if terkirim:
        _tunggu_diproses(hwnd)


def _kirim_rencana(hwnd, rencana):
    """Kirim rencana sebagai PESAN ke `hwnd`. Status pengubah dipasang di antrean input thread VB6
    (AttachThreadInput), lalu dipulihkan. Tidak menyentuh fokus, jendela depan, atau kursor."""
    import win32process

    thread_vb6 = win32process.GetWindowThreadProcessId(hwnd)[0]
    thread_kita = win32api.GetCurrentThreadId()
    tersambung = bool(user32.AttachThreadInput(thread_kita, thread_vb6, True))
    asli = None
    terpasang = False
    try:
        keadaan = (ctypes.c_ubyte * 256)()
        if tersambung and user32.GetKeyboardState(keadaan):
            asli = bytes(keadaan)
        pengubah_kini = None
        for p in rencana:
            if p["jenis"] == "huruf":
                if pengubah_kini and asli is not None:  # lepas pengubah sebelum huruf biasa
                    user32.SetKeyboardState((ctypes.c_ubyte * 256).from_buffer_copy(asli))
                    pengubah_kini = None
                    time.sleep(JEDA_PENGUBAH)
                win32gui.PostMessage(hwnd, win32con.WM_CHAR, ord(p["huruf"]), 1)
                time.sleep(0.01)
                continue
            pengubah = tuple(p["pengubah"])
            if pengubah != (pengubah_kini or ()):
                if not tersambung or asli is None:
                    if pengubah:
                        raise AksiDitolak("Status Shift/Ctrl/Alt tidak bisa dipasang ke VB6 (AttachThreadInput gagal).")
                else:
                    if PEMANASAN_PENGUBAH:
                        _panaskan_pengubah(hwnd, pengubah)
                    baru = (ctypes.c_ubyte * 256).from_buffer_copy(asli)
                    for k in SEMUA_VK_PENGUBAH:
                        baru[k] = 0
                    for k in pengubah:
                        for vk in VK_PENGUBAH[k]:
                            baru[vk] = 0x80
                    terpasang = bool(user32.SetKeyboardState(baru)) or terpasang
                pengubah_kini = pengubah
            alt = win32con.VK_MENU in pengubah
            turun, naik = (win32con.WM_SYSKEYDOWN, win32con.WM_SYSKEYUP) if alt else (win32con.WM_KEYDOWN, win32con.WM_KEYUP)
            dasar = 1 | ((p["scan"] & 0xFF) << 16) | ((1 << 24) if p["ext"] else 0) | ((1 << 29) if alt else 0)
            win32gui.PostMessage(hwnd, turun, p["vk"], dasar)
            win32gui.PostMessage(hwnd, naik, p["vk"], dasar | 0xC0000000)
            if pengubah and SINKRON_PENGUBAH:
                _tunggu_diproses(hwnd)
            time.sleep(JEDA_PENGUBAH if pengubah else 0.02)
        if pengubah_kini:
            time.sleep(JEDA_PENGUBAH)
        return {"tersambung_thread_vb6": tersambung, "pengubah_terpasang": terpasang}
    finally:
        if asli is not None:
            user32.SetKeyboardState((ctypes.c_ubyte * 256).from_buffer_copy(asli))
        if tersambung:
            user32.AttachThreadInput(thread_kita, thread_vb6, False)


def kirim_tombol(hwnd, exe_vb6, keamanan, tombol, izin_pengguna=False, cara="pesan"):
    """Mengirim tombol keyboard (sintaks pywinauto: {F5}, {F8}, ^{BREAK}, {TAB}, {ENTER}, {ESC}, teks biasa).

    cara="pesan" (bawaan): KEYBOARD SENDIRI MCP, tombol dikirim sebagai pesan ke `hwnd`; fokus pengguna tidak
    diambil, jadi tidak menunggu pengguna diam. Pesan tidak membawa jendela ke depan: perintah yang butuh
    jendela aktif mungkin tidak terjadi -> pemanggil memeriksa hasilnya, lalu boleh mencoba cara="fisik".
    cara="fisik": keyboard sungguhan (cadangan, C7: hanya saat pengguna diam; jendela pengguna dikembalikan).
    C5 berlaku untuk keduanya (Enter/Alt+huruf/Spasi pada tombol data saat aplikasi berjalan).
    """
    if cara not in ("pesan", "fisik"):
        raise AksiDitolak("cara harus 'pesan' atau 'fisik'.")
    jendela.pastikan_sasaran(hwnd, exe_vb6)
    pastikan_bisa_dipakai(hwnd, exe_vb6)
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

    if cara == "pesan":
        try:
            rencana = rencana_pesan(tombol)
        except Exception as galat:
            raise AksiDitolak(f"Sintaks tombol tidak dikenal: {galat}")
        kursor_bayangan.tunjuk_kontrol(hwnd, tombol)
        vb6_di_depan = jendela.jendela_milik_vb6(win32gui.GetForegroundWindow(), exe_vb6)
        depan = jendela_pengguna(exe_vb6)
        info = _kirim_rencana(hwnd, rencana)
        jaga_fokus(depan, exe_vb6)
        hasil = {"cara": "pesan", "tombol": tombol, "jumlah_pesan": len(rencana), "vb6_di_depan": vb6_di_depan}
        if any(p.get("pengubah") for p in rencana):
            hasil.update(info)
        return hasil

    pastikan_pengguna_diam()
    kursor_bayangan.tunjuk_kontrol(hwnd, f"keyboard fisik {tombol}")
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
    return {"cara": "fisik", "tombol": tombol}


def _kembalikan_depan(sebelumnya):
    """Kembalikan jendela pengguna ke depan dari proses yang BUKAN jendela depan: tumpangkan antrean input
    ke thread jendela depan sebentar (cara biasa ditolak Windows). Terbukti spike lanjutan 34 (±0,3 dtk)."""
    import win32process

    with _KUNCI_DEPAN:  # lanjutan 36: dua penjaga bersamaan saling melepas AttachThreadInput -> keduanya gagal
        fg = win32gui.GetForegroundWindow()
        if not sebelumnya or fg == sebelumnya or not win32gui.IsWindow(sebelumnya):
            return True
        if not fg or not win32gui.IsWindow(fg):
            # Tidak ada jendela depan (sesudah usaha yang gagal): Windows mengizinkan SetForegroundWindow langsung.
            user32.SetForegroundWindow(sebelumnya)
            return win32gui.GetForegroundWindow() == sebelumnya
        t_fg = win32process.GetWindowThreadProcessId(fg)[0]
        t_kita = win32api.GetCurrentThreadId()
        user32.AttachThreadInput(t_kita, t_fg, True)
        try:
            user32.SetForegroundWindow(sebelumnya)
        finally:
            user32.AttachThreadInput(t_kita, t_fg, False)
        return win32gui.GetForegroundWindow() == sebelumnya


def _buat_kunci():
    import threading

    return threading.Lock()


_KUNCI_DEPAN = _buat_kunci()


JAGA_FOKUS_DETIK = 3.0
# Lanjutan 36: sesudah F7 (jendela kode dibuka) VB6 sesekali menarik IDE ke depan sendiri walau pengguna diam
# 130+ dtk; dengan selang 0,1 dtk IDE sempat di depan dan ketikan pengguna bisa masuk ke IDE -> diperkecil.
JAGA_FOKUS_SELANG = 0.02


def _catat_fokus(teks):
    """Catatan kerja penjaga fokus (lanjutan 36, untuk diagnosis): %LOCALAPPDATA%\\vb6-mcp\\jaga_fokus.log,
    dipangkas saat > 200 KB. Hanya judul jendela 40 huruf + angka; tidak pernah raise."""
    try:
        from vb6_mcp.core.pipa import FOLDER_DATA_PENGGUNA

        berkas = FOLDER_DATA_PENGGUNA / "jaga_fokus.log"
        if berkas.exists() and berkas.stat().st_size > 200_000:
            berkas.unlink()
        with open(berkas, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%H:%M:%S')}.{int(time.time() * 1000) % 1000:03d} {teks}\n")
    except Exception:
        pass


def _judul(h):
    try:
        return repr(win32gui.GetWindowText(h)[:40]) if h else "0"
    except Exception:
        return "?"


# Jendela pengguna (bukan VB6) terakhir yang dilihat MCP di depan, dan kapan (time.monotonic).
_PENGGUNA = {"hwnd": None, "waktu": 0.0}


def jendela_pengguna(exe_vb6):
    """Jendela pengguna yang harus dijaga untuk aksi MCP berikutnya.

    Temuan lanjutan 36 (12-12-2026): sesudah muat ulang (dialog Save changes -> Cancel), VB6 merebut posisi depan
    SESUDAH penjaga fokus selesai; aksi berikutnya melihat VB6 di depan, mengira pengguna memilihnya, sehingga IDE
    bertahan di depan 12 dtk. Kini: bila VB6 di depan padahal pengguna TIDAK menyentuh mouse/keyboard sejak
    jendelanya terakhir terlihat di depan, berarti direbut VB6 -> jendela pengguna langsung dikembalikan.
    Bila pengguna sempat memberi input (mis. mengklik IDE sendiri), pilihannya dihormati."""
    fg = win32gui.GetForegroundWindow()
    kini = time.monotonic()
    if fg and not jendela.jendela_milik_vb6(fg, exe_vb6):
        _PENGGUNA.update(hwnd=fg, waktu=kini)
        return fg
    h = _PENGGUNA["hwnd"]
    if h and win32gui.IsWindow(h) and win32gui.IsWindowVisible(h) and detik_pengguna_diam() >= kini - _PENGGUNA["waktu"]:
        ok = _kembalikan_depan(h)
        _catat_fokus(f"ingat: VB6 {_judul(fg)} di depan, pengguna diam -> kembalikan {_judul(h)} ok={ok}")
        _PENGGUNA["waktu"] = time.monotonic()
        return h
    return fg


def jaga_fokus(sebelumnya, exe_vb6, detik=JAGA_FOKUS_DETIK):
    """Penjaga fokus (uji lanjutan 35): sesudah aksi pesan, VB6 kadang menarik jendelanya sendiri ke depan
    (mis. IDE kembali design setelah aplikasi ditutup). Selama `detik`, bila jendela depan berpindah ke VB6
    padahal tadinya jendela pengguna, jendela pengguna dikembalikan. Berhenti bila pengguna menyentuh
    mouse/keyboard (pengguna sendiri yang memilih jendela). Berjalan di thread latar; tidak pernah raise."""
    import threading

    if not sebelumnya or jendela.jendela_milik_vb6(sebelumnya, exe_vb6):
        return
    # Lanjutan 36: dulu satu thread per aksi -> sampai 6 penjaga bersamaan, saling ganggu (ok=False). Kini SATU
    # penjaga; setiap aksi hanya memperpanjang batas waktunya dan memperbarui jendela yang dijaga.
    with _KUNCI_JAGA:
        try:
            _JAGA["mulai_input"] = detik_pengguna_diam()
        except Exception:
            return
        _JAGA.update(sebelumnya=sebelumnya, exe=exe_vb6,
                     batas=max(_JAGA["batas"], time.monotonic() + detik))
        if _JAGA["thread"] is not None and _JAGA["thread"].is_alive():
            return
        _JAGA["thread"] = threading.Thread(target=_penjaga, name="jaga_fokus", daemon=True)
        _JAGA["thread"].start()


_JAGA = {"thread": None, "batas": 0.0, "sebelumnya": None, "exe": None, "mulai_input": 0.0}
_KUNCI_JAGA = _buat_kunci()


def _penjaga():
    _catat_fokus(f"jaga mulai, jaga {_judul(_JAGA['sebelumnya'])}, pengguna diam {_JAGA['mulai_input']:.1f}")
    alasan, gagal_beruntun = "batas waktu habis", 0
    while True:
        time.sleep(JAGA_FOKUS_SELANG)
        with _KUNCI_JAGA:
            if time.monotonic() >= _JAGA["batas"]:
                _JAGA["thread"] = None
                break
            sebelumnya, exe_vb6, mulai_input = _JAGA["sebelumnya"], _JAGA["exe"], _JAGA["mulai_input"]
        try:  # galat sesaat tidak boleh mematikan penjaga
            diam = detik_pengguna_diam()
            if diam < mulai_input - 0.05 and diam < 0.5:
                alasan = f"pengguna bergerak (diam {diam:.2f} < awal {mulai_input:.2f})"
                with _KUNCI_JAGA:
                    _JAGA.update(thread=None, batas=0.0)
                break
            fg = win32gui.GetForegroundWindow()
            if fg == sebelumnya:
                _PENGGUNA.update(hwnd=sebelumnya, waktu=time.monotonic())
                gagal_beruntun = 0
            elif not fg or jendela.jendela_milik_vb6(fg, exe_vb6):
                ok = _kembalikan_depan(sebelumnya)
                gagal_beruntun = 0 if ok else gagal_beruntun + 1
                if ok or gagal_beruntun in (1, 10, 50):
                    _catat_fokus(f"jaga: depan {_judul(fg)} -> kembalikan ok={ok} (gagal beruntun {gagal_beruntun})")
        except Exception as g:
            _catat_fokus(f"jaga galat {g!r}")
    _catat_fokus(f"jaga berhenti: {alasan}")


def jalankan_menu(hwnd_ide, exe_vb6, jalur):
    """Cadangan keyboard-pesan: jalankan perintah menu IDE (mis. ["File", "Open Project"]) lewat UI Automation
    langsung pada sub-item (menu tidak dibuka), lalu kembalikan jendela pengguna ke depan.

    Umumnya hanya saat IDE `design`; khusus `Run > End` dan `Run > Break` diizinkan saat `run`/`break`."""
    jalur = [str(j) for j in jalur]
    kunci = tuple(j.lower() for j in jalur)
    if kunci not in DAFTAR_MENU_IDE:
        raise AksiDitolak(f"Menu {' > '.join(jalur)} tidak diizinkan. Yang boleh: "
                          + "; ".join(" > ".join(m) for m in sorted(DAFTAR_MENU_IDE)))
    jendela.pastikan_sasaran(hwnd_ide, exe_vb6)
    if win32gui.GetClassName(hwnd_ide) != jendela.KELAS_IDE_VB6:
        raise AksiDitolak("Sasaran menu harus jendela utama IDE VB6.")
    pastikan_bisa_dipakai(hwnd_ide, exe_vb6)
    status = status_ide_proses(jendela.pid_jendela(hwnd_ide))
    if kunci in MENU_IDE_SAAT_JALAN:
        if status not in ("run", "break"):
            raise AksiDitolak(f"Menu {' > '.join(jalur)} hanya dijalankan saat IDE run/break (kini {status}).")
    elif status != "design":
        raise AksiDitolak("Menu IDE hanya dijalankan saat IDE design.")

    from pywinauto import Application
    from pywinauto.uia_defines import get_elem_interface

    utama = Application(backend="uia").connect(handle=hwnd_ide).window(handle=hwnd_ide)
    antre, bar = [(utama, 0)], None
    while antre and bar is None:
        el, dalam = antre.pop(0)
        for c in el.children():
            if c.element_info.control_type == "MenuBar":
                bar = c
                break
            if dalam < 3 and c.element_info.control_type in ("Pane", "ToolBar", "Window", "Group", "Custom"):
                antre.append((c, dalam + 1))
    if bar is None:
        raise AksiDitolak("Menu IDE tidak terbaca lewat UI Automation.")
    def cari_item():
        item = bar
        for nama in jalur:
            cocok = [c for c in item.children() if c.window_text().replace("&", "").lower() == nama.lower()]
            if not cocok:
                raise AksiDitolak(f"Menu '{nama}' tidak ditemukan.")
            item = cocok[0]
        return item

    import comtypes

    sebelumnya = jendela_pengguna(exe_vb6)
    kursor_bayangan.tunjuk_kontrol(hwnd_ide, " > ".join(jalur), x=60, y=10)
    galat = None
    for _ in range(2):  # COMError pernah muncul sekali-sekali (uji lanjutan 35): coba ulang sekali, item dicari baru
        try:
            get_elem_interface(cari_item().element_info.element, "Invoke").Invoke()
            galat = None
            break
        except comtypes.COMError as g:
            galat = g
            time.sleep(0.5)
    if galat is not None:
        raise AksiDitolak(f"Menu {' > '.join(jalur)} ditolak IDE (COMError {galat.hresult & 0xFFFFFFFF:#010x} {galat.text}). "
                          "Periksa dialog yang terbuka (dialogs).")
    dikembalikan = None
    if not jendela.jendela_milik_vb6(sebelumnya, exe_vb6):
        time.sleep(0.05)
        dikembalikan = _kembalikan_depan(sebelumnya)
        jaga_fokus(sebelumnya, exe_vb6)
    return {"cara": "menu", "menu": " > ".join(jalur), "fokus_dikembalikan": dikembalikan}


# Menu IDE yang boleh dijalankan lewat jalankan_menu (tidak menyimpan, tidak meng-compile, tidak mengubah data)
DAFTAR_MENU_IDE = {
    ("file", "open project"),
    ("view", "code"),
    ("view", "object"),
    ("view", "project explorer"),
    ("run", "start"),
    ("run", "end"),
    ("run", "break"),
}

MENU_IDE_SAAT_JALAN = {("run", "end"), ("run", "break")}