"""Lapisan akses Windows untuk vb6-mcp (spesifikasi §3: pustaka luar dipusatkan di core/).

Semua panggilan Win32 yang dipakai health_check ada di sini, memakai ctypes + winreg
bawaan Python, sehingga health_check tetap bisa melapor walau paket luar belum terpasang.
Dipanggil dari: tools/health.py.
"""

import ctypes
import importlib.util
import os
import sys
import winreg
from ctypes import wintypes

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)

# Konstanta Win32 yang dipakai
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TOKEN_QUERY = 0x0008
TOKEN_ELEVATION_CLASS = 20  # TokenElevation
TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
SM_REMOTESESSION = 0x1000
ERROR_FILE_NOT_FOUND = 2
ERROR_SEM_TIMEOUT = 121

# Jalur registry tempat Windows menyimpan setelan kompatibilitas (mis. RUNASADMIN)
JALUR_LAYERS = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers"


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.GetCurrentProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.WaitNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
advapi32.GetTokenInformation.argtypes = [
    wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)
]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]

KELAS_IDE_VB6 = "wndclass_desked_gsk"
KELAS_PEMILIK_IDE = "IDEOwner"
POSISI_MINIMIZE = -32000  # Windows menaruh jendela yang diminimize di (-32000, -32000)

WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def aktifkan_dpi_awareness():
    """Membuat proses ini sadar DPI (spesifikasi §3), agar ukuran & koordinat sesuai skala layar.

    Mengembalikan nama mode yang berhasil dipasang. Aman dipanggil berulang.
    """
    try:
        # -4 = DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 (Windows 10 1703+)
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return "per_monitor_v2"
    except AttributeError:
        pass
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
        return "per_monitor"
    except (AttributeError, OSError):
        pass
    if user32.SetProcessDPIAware():
        return "system"
    return "tidak_berubah"


def baca_dpi_sistem():
    """DPI sistem dan skala persennya (96 DPI = 100%)."""
    dpi = user32.GetDpiForSystem()
    return {"dpi": dpi, "skala_persen": round(dpi * 100 / 96)}


def sesi_rdp():
    """True bila sesi Windows ini sesi Remote Desktop."""
    return bool(user32.GetSystemMetrics(SM_REMOTESESSION))


def status_elevasi(handle_proses):
    """Membaca token elevasi sebuah proses.

    Hasil: "admin", "biasa", atau "tidak_terbaca" (bila token tidak bisa dibuka).
    Pelajaran 06-12-2026: hak akses dicek lewat token, bukan dari path proses.
    """
    token = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(handle_proses, TOKEN_QUERY, ctypes.byref(token)):
        return "tidak_terbaca"
    try:
        nilai = wintypes.DWORD()
        panjang = wintypes.DWORD()
        berhasil = advapi32.GetTokenInformation(
            token, TOKEN_ELEVATION_CLASS, ctypes.byref(nilai), ctypes.sizeof(nilai), ctypes.byref(panjang)
        )
        if not berhasil:
            return "tidak_terbaca"
        return "admin" if nilai.value else "biasa"
    finally:
        kernel32.CloseHandle(token)


def elevasi_proses_ini():
    """Level hak akses proses MCP ini sendiri."""
    return status_elevasi(kernel32.GetCurrentProcess())


def elevasi_pid(pid):
    """Level hak akses proses lain berdasarkan PID."""
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return "tidak_terbaca"
    try:
        return status_elevasi(handle)
    finally:
        kernel32.CloseHandle(handle)


kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
STILL_ACTIVE = 259
ERROR_ACCESS_DENIED = 5


def proses_hidup(pid):
    """True bila proses PID masih berjalan. Proses yang tidak boleh dibuka (akses ditolak) dianggap hidup."""
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not handle:
        return ctypes.get_last_error() == ERROR_ACCESS_DENIED
    try:
        kode = wintypes.DWORD()
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(kode)):
            return True
        return kode.value == STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def cari_pid(nama_exe):
    """Daftar PID proses yang nama EXE-nya sama (huruf besar-kecil diabaikan)."""
    hasil = []
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snapshot == INVALID_HANDLE_VALUE:
        return hasil
    try:
        entri = PROCESSENTRY32W()
        entri.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ada = kernel32.Process32FirstW(snapshot, ctypes.byref(entri))
        while ada:
            if entri.szExeFile.lower() == nama_exe.lower():
                hasil.append(entri.th32ProcessID)
            ada = kernel32.Process32NextW(snapshot, ctypes.byref(entri))
    finally:
        kernel32.CloseHandle(snapshot)
    return hasil


def kelas_jendela_per_pid(daftar_pid):
    """Untuk setiap PID: daftar nama kelas jendela tingkat atas yang terlihat.

    Hanya membaca nama kelas (tidak membaca isi teks jendela, aturan C6).
    Membaca daftar jendela tidak diblokir UIPI, jadi jendela proses Admin tetap terbaca.
    """
    kelas = {pid: [] for pid in daftar_pid}
    if not kelas:
        return kelas

    def periksa(hwnd, _lparam):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in kelas and user32.IsWindowVisible(hwnd):
            buffer = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, buffer, 256)
            kelas[pid.value].append(buffer.value)
        return True

    user32.EnumWindows(WNDENUMPROC(periksa), 0)
    return kelas


def jendela_diminimize(hwnd):
    """True bila jendela iconic atau berada di posisi minimize (-32000)."""
    if user32.IsIconic(hwnd):
        return True
    kotak = wintypes.RECT()
    return bool(user32.GetWindowRect(hwnd, ctypes.byref(kotak))) and kotak.left <= POSISI_MINIMIZE


def pid_ide_diminimize(daftar_pid):
    """PID VB6 yang IDE-nya sedang diminimize (temuan 07-12-2026).

    Saat IDE diminimize, VB6 MENYEMBUNYIKAN jendela wndclass_desked_gsk dan menyisakan
    IDEOwner yang terlihat di (-32000, -32000). Ciri: keduanya ada di proses yang sama.
    Hanya membaca kelas & posisi jendela (tidak membaca teks, C6).
    """
    daftar_pid = set(daftar_pid)
    ide_tersembunyi, pemilik_minimize = set(), set()

    def periksa(hwnd, _lparam):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in daftar_pid:
            buffer = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, buffer, 256)
            terlihat = user32.IsWindowVisible(hwnd)
            if buffer.value == KELAS_IDE_VB6 and not terlihat:
                ide_tersembunyi.add(pid.value)
            elif buffer.value == KELAS_PEMILIK_IDE and terlihat and jendela_diminimize(hwnd):
                pemilik_minimize.add(pid.value)
        return True

    if daftar_pid:
        user32.EnumWindows(WNDENUMPROC(periksa), 0)
    return ide_tersembunyi & pemilik_minimize


def baca_layers(jalur_exe):
    """Nilai AppCompatFlags\\Layers untuk sebuah EXE di HKLM (64 & 32-bit) dan HKCU.

    None = tidak ada nilai. Hanya membaca, tidak pernah menulis registry.
    """
    tempat = {
        "hklm_64": (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY),
        "hklm_32": (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
        "hkcu": (winreg.HKEY_CURRENT_USER, 0),
    }
    hasil = {}
    for nama, (akar, tampilan) in tempat.items():
        try:
            with winreg.OpenKey(akar, JALUR_LAYERS, 0, winreg.KEY_READ | tampilan) as kunci:
                hasil[nama] = winreg.QueryValueEx(kunci, jalur_exe)[0]
        except FileNotFoundError:
            hasil[nama] = None
    return hasil


def baca_uac():
    """Setelan UAC Windows (hanya membaca).

    ConsentPromptBehaviorAdmin = 0 berarti akun admin dinaikkan ke Admin TANPA ditanya,
    sehingga program apa pun (termasuk AI) bisa menjadi Admin diam-diam (temuan 07-12-2026).
    """
    hasil = {}
    jalur = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, jalur, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as kunci:
            for nama in ("EnableLUA", "ConsentPromptBehaviorAdmin", "PromptOnSecureDesktop"):
                try:
                    hasil[nama] = winreg.QueryValueEx(kunci, nama)[0]
                except FileNotFoundError:
                    hasil[nama] = None
    except FileNotFoundError:
        pass
    hasil["naik_admin_tanpa_tanya"] = hasil.get("EnableLUA") == 0 or hasil.get("ConsentPromptBehaviorAdmin") == 0
    return hasil


def status_pipe(nama_pipe):
    """Memeriksa apakah named pipe ada, tanpa tersambung ke pipe itu.

    Hasil: "menyala" (siap), "sibuk" (ada tetapi sedang melayani), atau "mati".
    """
    if kernel32.WaitNamedPipeW(nama_pipe, 1):
        return "menyala"
    galat = ctypes.get_last_error()
    if galat == ERROR_SEM_TIMEOUT:
        return "sibuk"
    return "mati"


def info_python():
    """Versi dan lokasi Python yang menjalankan MCP."""
    versi = sys.version_info
    return {
        "versi": f"{versi.major}.{versi.minor}.{versi.micro}",
        "exe": sys.executable,
        "64bit": sys.maxsize > 2**32,
        "sesuai_spesifikasi": (3, 10) <= (versi.major, versi.minor) <= (3, 12),
    }


def cek_paket(daftar_modul):
    """True/False per nama modul: apakah bisa di-import (tanpa benar-benar meng-import)."""
    return {nama: importlib.util.find_spec(nama) is not None for nama in daftar_modul}


def file_ada(jalur):
    return os.path.isfile(jalur)
