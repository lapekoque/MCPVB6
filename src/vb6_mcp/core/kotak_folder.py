"""Kotak Daftar Folder Project VB6: jendela milik broker Admin untuk mengelola folder project.

Membuat programmer bisa:
1. Menyetujui atau menolak permintaan AI saat pindah ke project baru (mis. IGD -> Laborat),
   tampil tanpa merebut fokus + kedip taskbar, lengkap dengan daftar .vbp yang ditemukan;
2. Mengelola daftar folder secara mandiri lewat Start Menu -> "Atur Folder Project (MCP)".

Perubahan langsung disimpan ke C:\\Program Files\\vb6-mcp-bundle\\config.json dan dimuat ulang
otomatis oleh broker dan vb6-mcp tanpa restart atau PowerShell.
Dipanggil dari: broker/server_broker.py, jalankan_broker.py (--atur-folder).
"""

import ctypes
import os
import secrets
import threading
import time
from datetime import datetime
from pathlib import Path

from vb6_mcp.core import konfigurasi, penjaga

JAWAB_TERCEPAT_DETIK = 1.5
PANJANG_ALASAN_MAKS = 400
JUDUL_PERMINTAAN = "Daftar Folder Project VB6 (MCP-VB6)"
JUDUL_MANDIRI = "Atur Folder Project VB6 (MCP-VB6)"

# Bisa dimatikan uji (tanpa layar): antrean & simpan config tetap jalan, jendela tidak dibuat.
TAMPILKAN = True

_kunci = threading.Lock()
_semua = {}      # id -> dict
_antrean = []    # id yang menunggu, urut datang


def _normalisasi(jalur):
    return os.path.normcase(os.path.realpath(str(jalur)))


def periksa_folder_kandidat(path):
    """Validasi folder kandidat: harus ada, lolos pagar konfigurasi, bukan repo MCP.
    Mengembalikan (Path_nyata, daftar_vbp_relatif_maks_5)."""
    teks = str(path or "").strip().strip('"')
    if not teks:
        raise ValueError("Jalur folder kosong.")
    try:
        nyata = konfigurasi.periksa_folder_project(teks, tolak_repo=True)
    except konfigurasi.FolderProjectDitolak as galat:
        raise ValueError(str(galat)) from None
    if not nyata.is_dir():
        raise ValueError(f"Folder tidak ditemukan: {nyata}")

    vbp = []
    abaikan = {".backup_mcp", ".git", "__pycache__"}
    try:
        for berkas in sorted(nyata.glob("*.vbp")):
            if berkas.is_file():
                vbp.append(berkas.name)
        if len(vbp) < 5:
            for sub in sorted(nyata.iterdir()):
                if not sub.is_dir() or sub.name.lower() in abaikan:
                    continue
                for berkas in sorted(sub.glob("*.vbp")):
                    if berkas.is_file():
                        vbp.append(f"{sub.name}\\{berkas.name}")
                        if len(vbp) >= 5:
                            break
                if len(vbp) >= 5:
                    break
    except OSError:
        pass
    return nyata, vbp[:5]


def _daftar_config_saat_ini():
    """Daftar folder_project (tanpa folder uji bawaan) langsung dari config broker terpasang."""
    daftar, _asal, _galat = konfigurasi.folder_project_terdaftar()
    return [str(p) for p in daftar[1:]]


def _sudah_tercakup(nyata):
    """True bila `nyata` sama dengan atau berada di dalam folder project yang sudah terdaftar."""
    target = _normalisasi(nyata)
    penjaga.muat_ulang_folder_terdaftar(paksa=True)
    for f in penjaga.FOLDER_TERDAFTAR:
        akar = _normalisasi(f)
        if target == akar or target.startswith(akar.rstrip(os.sep) + os.sep):
            return True
    return False


def tambah_folder(path):
    """Tambahkan satu folder valid ke config broker terpasang dan muat ulang penjaga."""
    nyata, vbp = periksa_folder_kandidat(path)
    lama = _daftar_config_saat_ini()
    terdaftar = konfigurasi.simpan_folder_project([*lama, str(nyata)])
    penjaga.muat_ulang_folder_terdaftar(paksa=True)
    return nyata, vbp, [str(p) for p in terdaftar]


def hapus_folder(path):
    """Hapus satu folder dari daftar `folder_project` di config broker terpasang."""
    teks = str(path or "").strip().strip('"')
    if not teks:
        raise ValueError("Jalur folder kosong.")
    target = _normalisasi(teks)
    uji = _normalisasi(konfigurasi.FOLDER_MCP / "tes" / "proyek_vb6")
    if target == uji:
        raise ValueError("Folder uji bawaan tidak bisa dihapus.")
    lama = _daftar_config_saat_ini()
    baru = [f for f in lama if _normalisasi(f) != target]
    if len(baru) == len(lama):
        raise ValueError(f"Folder tidak ada di daftar terdaftar: {teks}")
    terdaftar = konfigurasi.simpan_folder_project(baru)
    penjaga.muat_ulang_folder_terdaftar(paksa=True)
    return [str(p) for p in terdaftar]


# ------------------------------------------------------------------ antrean permintaan AI

def minta_daftar(path, alasan="", dari="AI"):
    """Validasi folder lalu masukkan permintaan ke antrean (atau langsung beritahu sudah terdaftar)."""
    nyata, daftar_vbp = periksa_folder_kandidat(path)
    alasan = str(alasan or "").strip()[:PANJANG_ALASAN_MAKS]
    dari = str(dari or "AI").strip()[:60] or "AI"
    if _sudah_tercakup(nyata):
        return {
            "sudah_terdaftar": True,
            "folder": str(nyata),
            "vbp": daftar_vbp,
            "folder_terdaftar": penjaga.folder_terdaftar(),
        }
    with _kunci:
        id_f = secrets.token_hex(5)
        _semua[id_f] = {
            "id": id_f,
            "status": "menunggu",
            "dibuat": time.monotonic(),
            "waktu": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "folder": str(nyata),
            "vbp": daftar_vbp,
            "alasan": alasan,
            "dari": dari,
        }
        _antrean.append(id_f)
        selesai = [k for k, p in _semua.items() if p["status"] != "menunggu"]
        for lama in sorted(selesai, key=lambda k: _semua[k]["dibuat"])[:-50]:
            del _semua[lama]
    if TAMPILKAN:
        _beri_tahu_jendela()
    return {
        "id": id_f,
        "sudah_terdaftar": False,
        "folder": str(nyata),
        "vbp": daftar_vbp,
    }


def ambil(id_f):
    """Keadaan satu permintaan pendaftaran folder (untuk AI). KeyError bila id tidak dikenal."""
    with _kunci:
        p = _semua.get(str(id_f))
        if p is None:
            raise KeyError("id pendaftaran folder tidak dikenal (broker dinyalakan ulang, atau id salah).")
        ringkas = {
            k: p[k]
            for k in ("id", "status", "folder", "vbp", "alasan", "waktu_jawab_detik", "galat_simpan")
            if k in p
        }
        if p["status"] == "menunggu":
            ringkas["posisi_antrean"] = _antrean.index(p["id"]) + 1 if p["id"] in _antrean else None
    ringkas["folder_terdaftar"] = penjaga.folder_terdaftar()
    return ringkas


def _putuskan(id_f, izinkan, folder_akhir=None):
    """Catat keputusan pengguna di jendela broker. Mengembalikan pesan galat untuk jendela, atau None."""
    with _kunci:
        p = _semua.get(id_f)
        if p is None or p["status"] != "menunggu":
            return "Permintaan ini sudah tidak menunggu."
        detik = time.monotonic() - p.get("tampil_sejak", p["dibuat"])
        kandidat = str(folder_akhir or p["folder"])

    if not izinkan:
        with _kunci:
            p = _semua.get(id_f)
            if p is None or p["status"] != "menunggu":
                return "Permintaan ini sudah tidak menunggu."
            p["status"] = "ditolak"
            p["waktu_jawab_detik"] = round(detik, 1)
            if id_f in _antrean:
                _antrean.remove(id_f)
        return None

    if detik < JAWAB_TERCEPAT_DETIK:
        return f"Terlalu cepat ({detik:.1f} dtk). Periksa nama folder dan project-nya dulu."

    try:
        nyata, daftar_vbp, _terdaftar = tambah_folder(kandidat)
    except (ValueError, PermissionError, OSError) as galat:
        return str(galat)

    with _kunci:
        p = _semua.get(id_f)
        if p is None:
            return None
        p["folder"] = str(nyata)
        p["vbp"] = daftar_vbp
        p["status"] = "diizinkan"
        p["waktu_jawab_detik"] = round(detik, 1)
        if id_f in _antrean:
            _antrean.remove(id_f)
    return None


# ------------------------------------------------------------------ Win32 UI bersama

WM_BARU = 0x8000 + 3
ID_IZINKAN, ID_TOLAK, ID_PILIH, ID_HAPUS = 100, 101, 102, 103
ID_TAMBAH_MANDIRI, ID_HAPUS_MANDIRI, ID_TUTUP = 110, 111, 112
ID_EDIT_FOLDER, ID_LIST_TERDAFTAR, ID_INFO_VBP = 200, 201, 202
LEBAR = 580

_ui = {
    "thread": None,
    "hwnd_utama": None,
    "hwnd": None,
    "id": None,
    "folder_sekarang": "",
    "font": None,
    "font_tebal": None,
    "info": None,
    "siap": threading.Event(),
}


def _pilih_folder_dialog(hwnd_induk, judul="Pilih folder project VB6"):
    """Dialog pemilih folder bawaan Windows (SHBrowseForFolderW). Mengembalikan Path str atau None."""
    from ctypes import wintypes

    shell32 = ctypes.windll.shell32
    ole32 = ctypes.windll.ole32

    class BROWSEINFOW(ctypes.Structure):
        _fields_ = [
            ("hwndOwner", wintypes.HWND),
            ("pidlRoot", ctypes.c_void_p),
            ("pszDisplayName", wintypes.LPWSTR),
            ("lpszTitle", wintypes.LPCWSTR),
            ("ulFlags", ctypes.c_uint),
            ("lpfn", ctypes.c_void_p),
            ("lParam", wintypes.LPARAM),
            ("iImage", ctypes.c_int),
        ]

    shell32.SHBrowseForFolderW.argtypes = [ctypes.POINTER(BROWSEINFOW)]
    shell32.SHBrowseForFolderW.restype = ctypes.c_void_p
    shell32.SHGetPathFromIDListW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR]
    shell32.SHGetPathFromIDListW.restype = wintypes.BOOL
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]

    tampilan = ctypes.create_unicode_buffer(260)
    bi = BROWSEINFOW()
    bi.hwndOwner = hwnd_induk or 0
    bi.pszDisplayName = ctypes.cast(tampilan, wintypes.LPWSTR)
    bi.lpszTitle = judul
    bi.ulFlags = 0x00000001 | 0x00000040 | 0x00000010  # RETURNONLYFSDIRS | NEWDIALOGSTYLE | EDITBOX

    pidl = shell32.SHBrowseForFolderW(ctypes.byref(bi))
    if not pidl:
        return None
    try:
        buf = ctypes.create_unicode_buffer(4096)
        if shell32.SHGetPathFromIDListW(pidl, buf):
            return buf.value
        return None
    finally:
        ole32.CoTaskMemFree(pidl)


def _kedip(hwnd):
    """Kedip tombol taskbar sampai jendela diaktifkan pengguna, tanpa bunyi."""
    class FLASHWINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", ctypes.c_uint),
            ("hwnd", ctypes.c_void_p),
            ("dwFlags", ctypes.c_uint),
            ("uCount", ctypes.c_uint),
            ("dwTimeout", ctypes.c_uint),
        ]

    info = FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, 0x2 | 0xC, 0, 0)
    ctypes.windll.user32.FlashWindowEx(ctypes.byref(info))


def _font(tebal=False):
    import win32gui

    lf = win32gui.LOGFONT()
    lf.lfHeight = -15
    lf.lfWeight = 700 if tebal else 400
    lf.lfFaceName = "Segoe UI"
    return win32gui.CreateFontIndirect(lf)


def _kontrol(induk, kelas, teks, gaya, x, y, l, t, id_kontrol=0, tebal=False):
    import win32con
    import win32gui

    h = win32gui.CreateWindowEx(
        0, kelas, teks, win32con.WS_CHILD | win32con.WS_VISIBLE | gaya,
        x, y, l, t, induk, id_kontrol, 0, None,
    )
    win32gui.SendMessage(h, win32con.WM_SETFONT, _ui["font_tebal"] if tebal else _ui["font"], 1)
    return h


def _tinggi_teks(teks, lebar):
    import win32con
    import win32gui

    hdc = win32gui.GetDC(0)
    lama = win32gui.SelectObject(hdc, _ui["font"])
    try:
        tinggi, _ = win32gui.DrawText(
            hdc, teks, -1, (0, 0, lebar, 0), win32con.DT_CALCRECT | win32con.DT_WORDBREAK
        )
    finally:
        win32gui.SelectObject(hdc, lama)
        win32gui.ReleaseDC(0, hdc)
    return max(20, tinggi + 4)


def _isi_listbox_terdaftar(hwnd_list):
    import win32gui

    LB_RESETCONTENT, LB_ADDSTRING = 0x0184, 0x0180
    win32gui.SendMessage(hwnd_list, LB_RESETCONTENT, 0, 0)
    daftar = _daftar_config_saat_ini()
    if not daftar:
        win32gui.SendMessage(hwnd_list, LB_ADDSTRING, 0, "(belum ada folder project; hanya folder uji)")
        return []
    for item in daftar:
        win32gui.SendMessage(hwnd_list, LB_ADDSTRING, 0, item)
    return daftar


def _ambil_terpilih_listbox(hwnd_list):
    import win32gui

    LB_GETCURSEL, LB_GETTEXTLEN, LB_GETTEXT, LB_ERR = 0x0188, 0x018A, 0x0189, -1
    idx = win32gui.SendMessage(hwnd_list, LB_GETCURSEL, 0, 0)
    if idx == LB_ERR or idx < 0:
        return None
    panjang = win32gui.SendMessage(hwnd_list, LB_GETTEXTLEN, idx, 0)
    if panjang <= 0:
        return None
    buf = ctypes.create_unicode_buffer(panjang + 2)
    ctypes.windll.user32.SendMessageW(hwnd_list, LB_GETTEXT, idx, buf)
    teks = buf.value
    if teks.startswith("(belum ada"):
        return None
    return teks


def _teks_vbp(daftar_vbp):
    if not daftar_vbp:
        return "(tidak ditemukan .vbp di tingkat atas — pastikan folder benar)"
    return ", ".join(daftar_vbp)


# ------------------------------------------------------------------ jendela permintaan AI

def _beri_tahu_jendela():
    with _kunci:
        if _ui["thread"] is None or not _ui["thread"].is_alive():
            _ui["siap"].clear()
            _ui["thread"] = threading.Thread(target=_thread_ui, name="kotak_folder", daemon=True)
            _ui["thread"].start()
    _ui["siap"].wait(3)
    import win32gui

    if _ui["hwnd_utama"]:
        win32gui.PostMessage(_ui["hwnd_utama"], WM_BARU, 0, 0)


def _tampilkan_berikutnya():
    import win32api
    import win32con
    import win32gui

    with _kunci:
        if _ui["hwnd"] or not _antrean:
            return
        p = _semua[_antrean[0]]
        sisa = len(_antrean) - 1

    gaya = win32con.WS_POPUP | win32con.WS_CAPTION | win32con.WS_SYSMENU | win32con.WS_MINIMIZEBOX
    gaya_ex = win32con.WS_EX_TOPMOST | win32con.WS_EX_APPWINDOW | win32con.WS_EX_DLGMODALFRAME
    hwnd = win32gui.CreateWindowEx(
        gaya_ex, "vb6mcp_folder_minta", JUDUL_PERMINTAAN, gaya, 0, 0, LEBAR, 420,
        0, 0, win32api.GetModuleHandle(None), None,
    )
    _ui.update(hwnd=hwnd, id=p["id"], folder_sekarang=p["folder"])
    isi = LEBAR - 40
    y = 12
    _kontrol(hwnd, "STATIC", f"Dari: {p['dari']}  ·  {p['waktu']}", 0, 16, y, isi, 20)
    y += 22
    if p["alasan"]:
        t_alasan = _tinggi_teks(f"Alasan: {p['alasan']}", isi)
        _kontrol(hwnd, "STATIC", f"Alasan: {p['alasan']}", 0, 16, y, isi, t_alasan)
        y += t_alasan + 6

    _kontrol(hwnd, "STATIC", "Folder project VB6 yang diminta AI:", 0, 16, y, isi, 20, tebal=True)
    y += 22
    _kontrol(
        hwnd, "EDIT", p["folder"],
        win32con.WS_BORDER | win32con.ES_READONLY | win32con.ES_AUTOHSCROLL | win32con.WS_TABSTOP,
        16, y, isi, 26, ID_EDIT_FOLDER,
    )
    y += 32
    _kontrol(hwnd, "STATIC", "Project VB6 (.vbp) ditemukan:", 0, 16, y, isi, 20)
    y += 20
    _kontrol(hwnd, "STATIC", _teks_vbp(p["vbp"]), 0, 24, y, isi - 8, 36, ID_INFO_VBP)
    y += 40

    _kontrol(hwnd, "STATIC", "Folder project terdaftar saat ini (langsung aktif tanpa restart):", 0, 16, y, isi, 20)
    y += 22
    h_list = _kontrol(
        hwnd, "LISTBOX", "",
        win32con.WS_BORDER | win32con.WS_VSCROLL | win32con.WS_TABSTOP | 0x0001,  # LBS_NOTIFY
        16, y, isi - 126, 86, ID_LIST_TERDAFTAR,
    )
    _isi_listbox_terdaftar(h_list)
    _kontrol(hwnd, "BUTTON", "Hapus Terpilih", win32con.WS_TABSTOP, 16 + isi - 118, y, 118, 28, ID_HAPUS)
    y += 94

    _ui["info"] = _kontrol(hwnd, "STATIC", "", 0, 16, y, isi, 22)
    y += 26
    _kontrol(
        hwnd, "BUTTON", "Izinkan && Daftarkan",
        win32con.WS_TABSTOP | win32con.WS_GROUP, 16, y, 175, 32, ID_IZINKAN,
    )
    _kontrol(hwnd, "BUTTON", "Pilih Folder Lain...", win32con.WS_TABSTOP, 200, y, 165, 32, ID_PILIH)
    _kontrol(
        hwnd, "BUTTON", "Tolak",
        win32con.BS_DEFPUSHBUTTON | win32con.WS_TABSTOP, LEBAR - 126, y, 102, 32, ID_TOLAK,
    )
    y += 40
    _kontrol(
        hwnd, "STATIC",
        f"Antrean: {sisa} permintaan lain menunggu" if sisa else "Perubahan langsung berlaku tanpa restart broker.",
        0, 16, y, isi, 20,
    )
    y += 30

    monitor = win32api.MonitorFromPoint(win32api.GetCursorPos(), win32con.MONITOR_DEFAULTTOPRIMARY)
    _kiri, _atas, kanan, bawah = win32api.GetMonitorInfo(monitor)["Work"]
    tinggi = y + win32api.GetSystemMetrics(win32con.SM_CYCAPTION) + 2 * win32api.GetSystemMetrics(
        win32con.SM_CYFIXEDFRAME
    ) + 8
    win32gui.SetWindowPos(
        hwnd, win32con.HWND_TOPMOST, kanan - LEBAR - 16, bawah - tinggi - 16, LEBAR, tinggi,
        win32con.SWP_NOACTIVATE | win32con.SWP_SHOWWINDOW,
    )
    with _kunci:
        p["tampil_sejak"] = time.monotonic()
    _kedip(hwnd)


def _tekan_permintaan(id_tombol):
    import win32gui

    hwnd, id_f = _ui["hwnd"], _ui["id"]
    if not hwnd:
        return
    if id_tombol == ID_PILIH:
        dipilih = _pilih_folder_dialog(hwnd, "Pilih folder project VB6 yang diizinkan")
        if not dipilih:
            return
        try:
            nyata, daftar_vbp = periksa_folder_kandidat(dipilih)
        except ValueError as galat:
            win32gui.SetWindowText(_ui["info"], str(galat))
            return
        _ui["folder_sekarang"] = str(nyata)
        win32gui.SetWindowText(win32gui.GetDlgItem(hwnd, ID_EDIT_FOLDER), str(nyata))
        win32gui.SetWindowText(win32gui.GetDlgItem(hwnd, ID_INFO_VBP), _teks_vbp(daftar_vbp))
        win32gui.SetWindowText(_ui["info"], "")
        return

    if id_tombol == ID_HAPUS:
        h_list = win32gui.GetDlgItem(hwnd, ID_LIST_TERDAFTAR)
        target = _ambil_terpilih_listbox(h_list)
        if not target:
            win32gui.SetWindowText(_ui["info"], "Pilih salah satu folder di daftar terlebih dahulu.")
            return
        try:
            hapus_folder(target)
            _isi_listbox_terdaftar(h_list)
            win32gui.SetWindowText(_ui["info"], "")
        except Exception as galat:  # noqa: BLE001
            win32gui.SetWindowText(_ui["info"], str(galat))
        return

    if id_tombol == ID_TOLAK:
        galat = _putuskan(id_f, False)
    else:
        galat = _putuskan(id_f, True, _ui["folder_sekarang"])

    if galat:
        win32gui.SetWindowText(_ui["info"], galat)
        return
    _ui.update(hwnd=None, id=None, folder_sekarang="")
    win32gui.DestroyWindow(hwnd)
    _tampilkan_berikutnya()


def _prosedur_permintaan(hwnd, pesan, wparam, lparam):
    import win32con
    import win32gui

    try:
        if pesan == WM_BARU:
            try:
                _tampilkan_berikutnya()
            except Exception as galat:  # noqa: BLE001
                with _kunci:
                    if _antrean:
                        _semua[_antrean[0]]["galat_tampil"] = f"{type(galat).__name__}: {galat}"
            return 0
        if pesan == win32con.WM_COMMAND and hwnd == _ui["hwnd"]:
            id_tombol = wparam & 0xFFFF
            if id_tombol == win32con.IDOK:
                id_tombol = ID_TOLAK
            if id_tombol in (ID_IZINKAN, ID_TOLAK, ID_PILIH, ID_HAPUS) and (wparam >> 16) == win32con.BN_CLICKED:
                _tekan_permintaan(id_tombol)
                return 0
        if pesan == win32con.WM_CLOSE and hwnd == _ui["hwnd"]:
            _tekan_permintaan(ID_TOLAK)
            return 0
        if pesan == win32con.WM_CTLCOLORSTATIC and lparam == _ui.get("info"):
            win32gui.SetTextColor(wparam, 0x0000C0)
            win32gui.SetBkMode(wparam, win32con.TRANSPARENT)
            return ctypes.windll.user32.GetSysColorBrush(win32con.COLOR_BTNFACE)
    except Exception:  # noqa: BLE001 - jaga agar thread UI tidak pernah mati
        pass
    return win32gui.DefWindowProc(hwnd, pesan, wparam, lparam)


def _daftarkan_kelas_ui():
    import win32api
    import win32con
    import win32gui

    for nama, fungsi in (
        ("vb6mcp_folder_minta", _prosedur_permintaan),
        ("vb6mcp_folder_utama", _prosedur_permintaan),
        ("vb6mcp_folder_mandiri", _prosedur_mandiri),
    ):
        kelas = win32gui.WNDCLASS()
        kelas.lpfnWndProc = fungsi
        kelas.lpszClassName = nama
        kelas.hInstance = win32api.GetModuleHandle(None)
        kelas.hbrBackground = win32con.COLOR_BTNFACE + 1
        kelas.hCursor = win32gui.LoadCursor(0, win32con.IDC_ARROW)
        try:
            win32gui.RegisterClass(kelas)
        except win32gui.error:
            pass


def _thread_ui():
    import win32api
    import win32con
    import win32gui

    try:
        ctypes.windll.ole32.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED untuk SHBrowseForFolderW
    except Exception:  # noqa: BLE001
        pass
    try:
        _daftarkan_kelas_ui()
        if _ui["font"] is None:
            _ui["font"], _ui["font_tebal"] = _font(), _font(tebal=True)
        _ui["hwnd_utama"] = win32gui.CreateWindowEx(
            0, "vb6mcp_folder_utama", "vb6-mcp folder utama", 0, 0, 0, 0, 0,
            win32con.HWND_MESSAGE, 0, win32api.GetModuleHandle(None), None,
        )
    finally:
        _ui["siap"].set()
    if not _ui["hwnd_utama"]:
        return
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if _ui["hwnd"] and user32.IsDialogMessageW(_ui["hwnd"], ctypes.byref(msg)):
            continue
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))


# ------------------------------------------------------------------ mode mandiri (Start Menu)

_mandiri = {"hwnd": None, "list": None, "info": None, "warna": 0x006000}


def _set_info_mandiri(teks, galat=False):
    import win32gui

    _mandiri["warna"] = 0x0000C0 if galat else 0x006000
    if _mandiri["info"]:
        win32gui.SetWindowText(_mandiri["info"], teks)
        win32gui.InvalidateRect(_mandiri["info"], None, True)


def _prosedur_mandiri(hwnd, pesan, wparam, lparam):
    import win32con
    import win32gui

    try:
        if pesan == win32con.WM_COMMAND and hwnd == _mandiri["hwnd"]:
            id_tombol = wparam & 0xFFFF
            if id_tombol == win32con.IDOK:
                id_tombol = ID_TUTUP
            if (wparam >> 16) == win32con.BN_CLICKED:
                if id_tombol == ID_TAMBAH_MANDIRI:
                    dipilih = _pilih_folder_dialog(hwnd, "Pilih folder project VB6 yang ingin didaftarkan")
                    if dipilih:
                        try:
                            nyata, daftar_vbp, _ = tambah_folder(dipilih)
                            _isi_listbox_terdaftar(_mandiri["list"])
                            info_vbp = ", ".join(daftar_vbp) if daftar_vbp else "tidak ada .vbp di tingkat atas"
                            _set_info_mandiri(f"Terdaftar: {nyata.name} ({info_vbp}). Langsung aktif.")
                        except Exception as galat:  # noqa: BLE001
                            _set_info_mandiri(str(galat), galat=True)
                    return 0
                if id_tombol == ID_HAPUS_MANDIRI:
                    target = _ambil_terpilih_listbox(_mandiri["list"])
                    if not target:
                        _set_info_mandiri("Pilih folder di daftar dulu sebelum menghapus.", galat=True)
                        return 0
                    try:
                        hapus_folder(target)
                        _isi_listbox_terdaftar(_mandiri["list"])
                        _set_info_mandiri(f"Dihapus dari daftar: {target}")
                    except Exception as galat:  # noqa: BLE001
                        _set_info_mandiri(str(galat), galat=True)
                    return 0
                if id_tombol == ID_TUTUP:
                    win32gui.DestroyWindow(hwnd)
                    return 0
        if pesan == win32con.WM_CLOSE and hwnd == _mandiri["hwnd"]:
            win32gui.DestroyWindow(hwnd)
            return 0
        if pesan == win32con.WM_DESTROY and hwnd == _mandiri["hwnd"]:
            win32gui.PostQuitMessage(0)
            return 0
        if pesan == win32con.WM_CTLCOLORSTATIC and lparam == _mandiri.get("info"):
            win32gui.SetTextColor(wparam, _mandiri["warna"])
            win32gui.SetBkMode(wparam, win32con.TRANSPARENT)
            return ctypes.windll.user32.GetSysColorBrush(win32con.COLOR_BTNFACE)
    except Exception as galat:  # noqa: BLE001
        _set_info_mandiri(f"Galat: {galat}", galat=True)
    return win32gui.DefWindowProc(hwnd, pesan, wparam, lparam)


def buka_pengelola_mandiri():
    """Buka jendela pengelola folder project (dari Start Menu -> Atur Folder Project (MCP))."""
    import win32api
    import win32con
    import win32gui
    from ctypes import wintypes

    try:
        ctypes.windll.ole32.CoInitializeEx(None, 2)
    except Exception:  # noqa: BLE001
        pass
    _daftarkan_kelas_ui()
    if _ui["font"] is None:
        _ui["font"], _ui["font_tebal"] = _font(), _font(tebal=True)

    lebar, tinggi = 580, 390
    monitor = win32api.MonitorFromPoint(win32api.GetCursorPos(), win32con.MONITOR_DEFAULTTOPRIMARY)
    kiri, atas, kanan, bawah = win32api.GetMonitorInfo(monitor)["Work"]
    x = kiri + (kanan - kiri - lebar) // 2
    y_pos = atas + (bawah - atas - tinggi) // 2

    gaya = win32con.WS_OVERLAPPED | win32con.WS_CAPTION | win32con.WS_SYSMENU | win32con.WS_MINIMIZEBOX
    hwnd = win32gui.CreateWindowEx(
        win32con.WS_EX_APPWINDOW, "vb6mcp_folder_mandiri", JUDUL_MANDIRI, gaya,
        x, y_pos, lebar, tinggi, 0, 0, win32api.GetModuleHandle(None), None,
    )
    _mandiri["hwnd"] = hwnd
    isi = lebar - 40
    y = 14
    _kontrol(hwnd, "STATIC", "Daftar folder project VB6 yang boleh dibaca, diubah, dan di-compile AI:", 0,
             16, y, isi, 22, tebal=True)
    y += 24
    _kontrol(hwnd, "STATIC",
             "Perubahan langsung tersimpan ke Program Files dan aktif tanpa restart broker/harness.",
             0, 16, y, isi, 20)
    y += 28
    h_list = _kontrol(
        hwnd, "LISTBOX", "",
        win32con.WS_BORDER | win32con.WS_VSCROLL | win32con.WS_TABSTOP | 0x0001,
        16, y, isi, 165, ID_LIST_TERDAFTAR,
    )
    _mandiri["list"] = h_list
    _isi_listbox_terdaftar(h_list)
    y += 174
    _mandiri["info"] = _kontrol(hwnd, "STATIC", f"Config: {konfigurasi.FILE_CONFIG_TERPASANG}", 0, 16, y, isi, 36)
    y += 42
    _kontrol(hwnd, "BUTTON", "+ Tambah Folder...", win32con.BS_DEFPUSHBUTTON | win32con.WS_TABSTOP,
             16, y, 165, 32, ID_TAMBAH_MANDIRI)
    _kontrol(hwnd, "BUTTON", "Hapus Terpilih", win32con.WS_TABSTOP, 192, y, 145, 32, ID_HAPUS_MANDIRI)
    _kontrol(hwnd, "BUTTON", "Tutup", win32con.WS_TABSTOP, lebar - 126, y, 102, 32, ID_TUTUP)

    win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
    win32gui.UpdateWindow(hwnd)

    user32 = ctypes.windll.user32
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if user32.IsDialogMessageW(hwnd, ctypes.byref(msg)):
            continue
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))
    return 0
