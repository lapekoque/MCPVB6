"""SPIKE ke-8 (lanjutan 36): Shift+F7 sebagai pesan GAGAL bila IDE sudah diam beberapa detik.
Temuan 12-12: lewat broker, jeda 0,5 dtk sesudah F7 -> 12/12; jeda 5 dtk -> 0/4. spike_shift (ke-7) memakai jeda
0,3 dtk, jadi keadaan ini belum pernah diuji. Spike ini memakai jeda 5 dtk sebelum setiap Shift+F7, 4 kali per cara:

 V1 kode repo sekarang (kursor bayangan + sinkron)       -> diharapkan gagal (memastikan bukan soal broker)
 V2 kode repo tanpa kursor bayangan                      -> apakah kursor bayangan berpengaruh
 V3 seperti keyboard asli: WM_KEYDOWN VK_SHIFT dulu, F7, lalu WM_KEYUP VK_SHIFT (status Shift tetap dipasang)
 V4 pemanasan: pasang status Shift, tunggu VB6 memproses (WM_NULL) + 0,3 dtk, baru kirim F7

DIJALANKAN PENGGUNA di PowerShell Admin:
    C:\\MCPVB6\\.venv\\Scripts\\python.exe -W ignore C:\\MCPVB6\\tes\\spike\\spike_jeda.py
Syarat: IDE ProyekTes terbuka, design. Jangan sentuh mouse/keyboard ±2 menit. Hasil: tes\\spike\\hasil_jeda.json.
"""
import ctypes
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")
import win32api  # noqa: E402
import win32con  # noqa: E402
import win32gui  # noqa: E402
import win32process  # noqa: E402

from vb6_mcp.core import interaksi, kursor_bayangan  # noqa: E402

HASIL = Path(__file__).with_name("hasil_jeda.json")
ULANG = 4
JEDA = 5.0
user32 = ctypes.windll.user32


def shift_manual(h, tekan_shift, pemanasan):
    """Shift+F7 dengan tangan sendiri (V3/V4)."""
    t_vb6 = win32process.GetWindowThreadProcessId(h)[0]
    t_kita = win32api.GetCurrentThreadId()
    user32.AttachThreadInput(t_kita, t_vb6, True)
    asli = (ctypes.c_ubyte * 256)()
    user32.GetKeyboardState(asli)
    simpan = bytes(asli)
    try:
        baru = (ctypes.c_ubyte * 256).from_buffer_copy(simpan)
        baru[win32con.VK_SHIFT] = baru[win32con.VK_LSHIFT] = 0x80
        user32.SetKeyboardState(baru)
        if pemanasan:
            interaksi._tunggu_diproses(h)
            time.sleep(0.3)
        scan_shift = user32.MapVirtualKeyW(win32con.VK_SHIFT, 0)
        if tekan_shift:
            win32gui.PostMessage(h, win32con.WM_KEYDOWN, win32con.VK_SHIFT, 1 | (scan_shift << 16))
        scan = user32.MapVirtualKeyW(win32con.VK_F7, 0)
        win32gui.PostMessage(h, win32con.WM_KEYDOWN, win32con.VK_F7, 1 | (scan << 16))
        win32gui.PostMessage(h, win32con.WM_KEYUP, win32con.VK_F7, 1 | (scan << 16) | 0xC0000000)
        if tekan_shift:
            win32gui.PostMessage(h, win32con.WM_KEYUP, win32con.VK_SHIFT, 1 | (scan_shift << 16) | 0xC0000000)
        interaksi._tunggu_diproses(h)
        time.sleep(0.3)
    finally:
        user32.SetKeyboardState((ctypes.c_ubyte * 256).from_buffer_copy(simpan))
        user32.AttachThreadInput(t_kita, t_vb6, False)


def admin(pid):
    """True bila proses berjalan sebagai Admin (token elevasi)."""
    import win32security
    try:
        hp = win32api.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        tok = win32security.OpenProcessToken(hp, win32security.TOKEN_QUERY)
        return bool(win32security.GetTokenInformation(tok, win32security.TokenElevation))
    except Exception:
        return True


def cari_jendela_biasa():
    """Jendela konsol yang tampak milik proses NON-Admin (mis. terminal Claude), seperti keadaan saat broker."""
    hasil = []

    def periksa(h, _):
        if win32gui.IsWindowVisible(h) and win32gui.GetClassName(h) == "ConsoleWindowClass":
            pid = win32process.GetWindowThreadProcessId(h)[1]
            if not admin(pid):
                hasil.append(h)
        return True
    win32gui.EnumWindows(periksa, None)
    return hasil[0] if hasil else None


def main():
    if "--depan-biasa" in sys.argv:
        global HASIL
        HASIL = HASIL.with_name("hasil_jeda_biasa.json")
        biasa = cari_jendela_biasa()
        if not biasa:
            return {"berhenti": "jendela konsol non-Admin tidak ditemukan"}
        win32gui.SetForegroundWindow(biasa)
        time.sleep(0.5)
        if win32gui.GetForegroundWindow() != biasa:
            return {"berhenti": "gagal memindahkan jendela depan ke konsol non-Admin"}
    ide = []

    def periksa(h, _):
        if win32gui.GetClassName(h) == "wndclass_desked_gsk" and win32gui.GetWindowText(h).startswith("ProyekTes"):
            ide.append(h)
        return True
    win32gui.EnumWindows(periksa, None)
    if not ide or "[design]" not in win32gui.GetWindowText(ide[0]):
        return {"berhenti": "IDE ProyekTes tidak ditemukan / tidak design"}
    h = ide[0]
    pengguna = win32gui.GetForegroundWindow()
    judul = lambda: win32gui.GetWindowText(h)  # noqa: E731

    def tunggu(akhir, batas=2.0):
        a = time.monotonic()
        while time.monotonic() - a < batas:
            if judul().endswith(akhir):
                return True
            time.sleep(0.05)
        return False

    def repo(bayangan):
        def kirim():
            if bayangan:
                kursor_bayangan.tunjuk_kontrol(h, "+{F7}")
            interaksi._kirim_rencana(h, interaksi.rencana_pesan("+{F7}"))
        return kirim

    laporan = {"pengguna": win32gui.GetWindowText(pengguna)[:40], "pengguna_admin":
               admin(win32process.GetWindowThreadProcessId(pengguna)[1]), "jeda_detik": JEDA, "varian": {}}
    for nama, kirim in (("V1 kode repo (bayangan + sinkron)", repo(True)),
                        ("V2 kode repo tanpa bayangan", repo(False)),
                        ("V3 WM_KEYDOWN Shift dulu", lambda: shift_manual(h, True, False)),
                        ("V4 pemanasan status Shift", lambda: shift_manual(h, False, True))):
        berhasil, fokus_pindah = 0, 0
        for _ in range(ULANG):
            interaksi._kirim_rencana(h, interaksi.rencana_pesan("{F7}"))
            tunggu("(Code)]")
            time.sleep(JEDA)
            kirim()
            berhasil += tunggu("(Form)]")
            fokus_pindah += win32gui.GetForegroundWindow() != pengguna
        laporan["varian"][nama] = {"berhasil": berhasil, "dari": ULANG, "fokus_pindah": fokus_pindah}
        print(f"{nama}: Shift+F7 berhasil {berhasil}/{ULANG}, fokus pindah {fokus_pindah}x", flush=True)
    return laporan


if __name__ == "__main__":
    try:
        laporan = main()
    except Exception as galat:
        import traceback
        laporan = {"galat": traceback.format_exc()[-1500:]}
        print(laporan["galat"])
    HASIL.write_text(json.dumps(laporan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nHasil ditulis ke {HASIL}")
