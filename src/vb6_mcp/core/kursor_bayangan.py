"""Kursor bayangan AI (keputusan pengguna 10-12-2026: "1 ya 2 hanya saat mengetik/mengklik").

Tanda panah + label (mis. "AI: Shift+F7") di titik layar yang sedang dikerjakan MCP, agar pengguna yang
memantau melihat apa yang dikerjakan AI tanpa kursor/fokusnya sendiri diambil.
- Jendela popup TEMBUS KLIK (WS_EX_TRANSPARENT + WS_EX_LAYERED), tidak pernah aktif (WS_EX_NOACTIVATE,
  SW_SHOWNOACTIVATE), selalu di atas (TOPMOST), tidak tampil di taskbar (TOOLWINDOW).
- Hilang sendiri setelah DURASI_MS. Tidak pernah menggerakkan kursor sungguhan.
- Satu thread milik broker dengan antrean pesan sendiri; `tunjuk()` aman dipanggil dari thread mana pun.
- Gagal menampilkan tanda TIDAK menggagalkan aksi (hanya alat bantu pantau).
Dipanggil dari: core/interaksi.py (klik, kirim_tombol, jalankan_menu).
"""

import ctypes
import threading

import win32api
import win32con
import win32gui

DURASI_MS = 2000
LEBAR, TINGGI = 260, 44
WARNA_TEMBUS = win32api.RGB(255, 0, 255)       # warna kunci: tidak digambar (tembus)
WARNA_PANAH = win32api.RGB(230, 80, 0)
WARNA_LABEL = win32api.RGB(255, 255, 255)
WM_TUNJUK = win32con.WM_APP + 1
ID_TIMER = 1
PANJANG_LABEL_MAKS = 32

_kunci = threading.Lock()
_hwnd = None
_siap = threading.Event()
_label = ""
_user32 = ctypes.windll.user32  # SetTimer/KillTimer tidak ada di win32gui


def _gambar(hwnd):
    hdc, ps = win32gui.BeginPaint(hwnd)
    try:
        kuas_tembus = win32gui.CreateSolidBrush(WARNA_TEMBUS)
        win32gui.FillRect(hdc, (0, 0, LEBAR, TINGGI), kuas_tembus)
        win32gui.DeleteObject(kuas_tembus)
        kuas = win32gui.CreateSolidBrush(WARNA_PANAH)
        pena = win32gui.CreatePen(win32con.PS_SOLID, 1, WARNA_PANAH)
        lama_kuas = win32gui.SelectObject(hdc, kuas)
        lama_pena = win32gui.SelectObject(hdc, pena)
        # panah: ujung di (0,0)
        win32gui.Polygon(hdc, [(0, 0), (0, 22), (6, 16), (10, 26), (14, 24), (10, 15), (18, 15)])
        win32gui.RoundRect(hdc, 20, 14, LEBAR - 2, TINGGI - 2, 8, 8)
        win32gui.SelectObject(hdc, lama_kuas)
        win32gui.SelectObject(hdc, lama_pena)
        win32gui.DeleteObject(kuas)
        win32gui.DeleteObject(pena)
        win32gui.SetBkMode(hdc, win32con.TRANSPARENT)
        win32gui.SetTextColor(hdc, WARNA_LABEL)
        win32gui.DrawText(hdc, _label, -1, (26, 14, LEBAR - 6, TINGGI - 2),
                          win32con.DT_LEFT | win32con.DT_VCENTER | win32con.DT_SINGLELINE | win32con.DT_END_ELLIPSIS)
    finally:
        win32gui.EndPaint(hwnd, ps)


def _prosedur(hwnd, pesan, wparam, lparam):
    if pesan == win32con.WM_PAINT:
        _gambar(hwnd)
        return 0
    if pesan == WM_TUNJUK:
        x, y = win32api.LOWORD(wparam), win32api.HIWORD(wparam)
        x = x - 0x10000 if x & 0x8000 else x
        y = y - 0x10000 if y & 0x8000 else y
        win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, x, y, LEBAR, TINGGI,
                              win32con.SWP_NOACTIVATE | win32con.SWP_SHOWWINDOW)
        win32gui.InvalidateRect(hwnd, None, True)
        _user32.SetTimer(hwnd, ID_TIMER, DURASI_MS, None)
        return 0
    if pesan == win32con.WM_TIMER:
        _user32.KillTimer(hwnd, ID_TIMER)
        win32gui.ShowWindow(hwnd, win32con.SW_HIDE)
        return 0
    if pesan == win32con.WM_MOUSEACTIVATE:
        return win32con.MA_NOACTIVATE
    return win32gui.DefWindowProc(hwnd, pesan, wparam, lparam)


def _thread_jendela():
    global _hwnd
    try:
        kelas = win32gui.WNDCLASS()
        kelas.lpfnWndProc = _prosedur
        kelas.lpszClassName = "vb6mcp_kursor_bayangan"
        kelas.hInstance = win32api.GetModuleHandle(None)
        kelas.hCursor = 0
        try:
            win32gui.RegisterClass(kelas)
        except win32gui.error:
            pass  # sudah terdaftar
        gaya_ex = (win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT | win32con.WS_EX_TOPMOST
                   | win32con.WS_EX_TOOLWINDOW | 0x08000000)  # WS_EX_NOACTIVATE
        _hwnd = win32gui.CreateWindowEx(gaya_ex, kelas.lpszClassName, "vb6-mcp AI", win32con.WS_POPUP,
                                        0, 0, LEBAR, TINGGI, 0, 0, kelas.hInstance, None)
        win32gui.SetLayeredWindowAttributes(_hwnd, WARNA_TEMBUS, 235,
                                            win32con.LWA_COLORKEY | win32con.LWA_ALPHA)
    finally:
        _siap.set()
    if _hwnd:
        win32gui.PumpMessages()


def _pastikan_jendela():
    with _kunci:
        if not _siap.is_set():
            threading.Thread(target=_thread_jendela, name="kursor_bayangan", daemon=True).start()
    _siap.wait(2)
    return _hwnd


def tunjuk(x, y, label):
    """Tampilkan tanda AI di titik layar (x, y) dengan label singkat. Tidak pernah raise."""
    global _label
    try:
        hwnd = _pastikan_jendela()
        if not hwnd:
            return False
        _label = ("AI: " + str(label))[:PANJANG_LABEL_MAKS]
        win32gui.PostMessage(hwnd, WM_TUNJUK, win32api.MAKELONG(int(x) & 0xFFFF, int(y) & 0xFFFF), 0)
        return True
    except Exception:
        return False


def tunjuk_kontrol(hwnd_kontrol, label, x=None, y=None):
    """Tanda di titik (x, y) relatif kontrol, atau di tengahnya."""
    try:
        kiri, atas, kanan, bawah = win32gui.GetWindowRect(hwnd_kontrol)
        tx = kiri + ((kanan - kiri) // 2 if x is None else int(x))
        ty = atas + ((bawah - atas) // 2 if y is None else int(y))
        return tunjuk(tx, ty, label)
    except Exception:
        return False
