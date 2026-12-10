"""SPIKE ke-6 (lanjutan 34): tombol pintas IDE sebagai PESAN, setiap langkah dimulai dari jendela pengguna di depan.
Spike ke-5: Invoke menu (dibuka/langsung) SELALU membawa IDE ke depan; Shift+F7 sebagai pesan berfungsi (tetapi
saat itu IDE sudah di depan). Spike ke-4 F2: F5 sebagai pesan = run tanpa fokus pindah.

DIJALANKAN PENGGUNA di PowerShell Admin:
    C:\\MCPVB6\\.venv\\Scripts\\python.exe -W ignore C:\\MCPVB6\\tes\\spike\\spike_pesan.py
Syarat: IDE ProyekTes terbuka, design. Jangan sentuh mouse/keyboard ±30 dtk. Hasil: tes\\spike\\hasil_pesan.json.

 H1 F7 (Code) sebagai pesan            H2 Shift+F7 (Object) sebagai pesan
 H3 Ctrl+O (Open Project) sebagai pesan -> dialog -> HANYA Cancel
 H4 F5 (Start) sebagai pesan, lalu Ctrl+Break? tidak: form ditutup dengan WM_CLOSE
"""
import ctypes
import time
from pathlib import Path

import win32api
import win32con
import win32gui
import win32process

import spike_fokus as sf

sf.HASIL = Path(__file__).with_name("hasil_pesan.json")
sf._berkas_macet = open(Path(__file__).with_name("macet_pesan.txt"), "w", encoding="utf-8")
langkah, tunggu, laporan = sf.langkah, sf.tunggu, sf.laporan
user32 = ctypes.windll.user32


def main():
    print("mulai spike pesan ...", flush=True)
    pengguna = win32gui.GetForegroundWindow()
    laporan["jendela_pengguna"] = win32gui.GetWindowText(pengguna)[:45]
    ide = []

    def periksa(h, _):
        if win32gui.GetClassName(h) == "wndclass_desked_gsk" and win32gui.GetWindowText(h).startswith("ProyekTes"):
            ide.append(h)
        return True
    win32gui.EnumWindows(periksa, None)
    if not ide or "[design]" not in win32gui.GetWindowText(ide[0]):
        raise SystemExit("IDE ProyekTes tidak ditemukan / tidak design.")
    ide = ide[0]
    pid = win32process.GetWindowThreadProcessId(ide)[1]
    thread_vb6 = win32process.GetWindowThreadProcessId(ide)[0]
    judul = lambda: win32gui.GetWindowText(ide)
    laporan["pemulihan_fokus"] = []

    def pulihkan_fokus():
        """Sebelum setiap langkah: jendela pengguna kembali ke depan (agar setiap langkah diukur dari sana)."""
        fg = win32gui.GetForegroundWindow()
        if fg == pengguna:
            return
        t_fg = win32process.GetWindowThreadProcessId(fg)[0]
        t_kita = win32api.GetCurrentThreadId()
        user32.AttachThreadInput(t_kita, t_fg, True)
        try:
            user32.SetForegroundWindow(pengguna)
        finally:
            user32.AttachThreadInput(t_kita, t_fg, False)
        laporan["pemulihan_fokus"].append(bool(tunggu(lambda: win32gui.GetForegroundWindow() == pengguna, 1)))

    def tombol(vk, pengubah=()):
        """vk sebagai pesan ke IDE; pengubah (VK_SHIFT/VK_CONTROL) dipasang lewat SetKeyboardState di thread VB6."""
        t_kita = win32api.GetCurrentThreadId()
        user32.AttachThreadInput(t_kita, thread_vb6, True)
        try:
            keadaan = (ctypes.c_ubyte * 256)()
            user32.GetKeyboardState(keadaan)
            asli = bytes(keadaan)
            for p in pengubah:
                keadaan[p] = 0x80
            user32.SetKeyboardState(keadaan)
            sf.kirim_tombol(ide, vk)
            time.sleep(0.5)
            user32.SetKeyboardState((ctypes.c_ubyte * 256).from_buffer_copy(asli))
        finally:
            user32.AttachThreadInput(t_kita, thread_vb6, False)

    def dialog_proses():
        hasil = []

        def cek(h, _):
            if win32gui.GetClassName(h) == "#32770" and win32gui.IsWindowVisible(h) \
                    and win32process.GetWindowThreadProcessId(h)[1] == pid:
                hasil.append(h)
            return True
        win32gui.EnumWindows(cek, None)
        return hasil

    def batalkan_semua():
        dibatalkan = []
        for _ in range(3):
            d = tunggu(dialog_proses, 3)
            if not d:
                break
            b = win32gui.FindWindowEx(d[0], 0, "Button", "Cancel")
            if not b:
                dibatalkan.append(f"{win32gui.GetWindowText(d[0])}: tanpa Cancel, dibiarkan")
                break
            win32gui.PostMessage(b, win32con.BM_CLICK, 0, 0)
            dibatalkan.append(f"{win32gui.GetWindowText(d[0])}: Cancel")
            tunggu(lambda: d[0] not in dialog_proses(), 3)
        return dibatalkan

    pulihkan_fokus()

    @langkah("H1 F7 (Code) sebagai pesan")
    def _():
        sebelum = judul()[-22:]
        tombol(win32con.VK_F7)
        ok = tunggu(lambda: judul().endswith("(Code)]"), 3)
        return {"sebelum": sebelum, "sesudah": judul()[-22:], "berhasil": bool(ok)}

    pulihkan_fokus()

    @langkah("H2 Shift+F7 (Object) sebagai pesan")
    def _():
        sebelum = judul()[-22:]
        tombol(win32con.VK_F7, (win32con.VK_SHIFT, win32con.VK_LSHIFT))
        ok = tunggu(lambda: judul().endswith("(Form)]"), 3)
        return {"sebelum": sebelum, "sesudah": judul()[-22:], "berhasil": bool(ok)}

    pulihkan_fokus()

    @langkah("H3 Ctrl+O (Open Project) sebagai pesan -> HANYA Cancel")
    def _():
        tombol(ord("O"), (win32con.VK_CONTROL, win32con.VK_LCONTROL))
        return {"dialog": batalkan_semua(), "tersisa": len(dialog_proses())}

    pulihkan_fokus()

    @langkah("H4 F5 (Start) sebagai pesan, form ditutup WM_CLOSE")
    def _():
        tombol(win32con.VK_F5)
        run = bool(tunggu(lambda: "[run]" in judul(), 5))
        time.sleep(0.8)
        form = []
        win32gui.EnumWindows(lambda h, _: form.append(h) or True if win32gui.IsWindowVisible(h)
                             and win32process.GetWindowThreadProcessId(h)[1] == pid
                             and win32gui.GetWindowText(h) == "MCP Form Tes" else True, None)
        for h in form:
            win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
        design = bool(tunggu(lambda: "[design]" in judul(), 5))
        return {"jadi_run": run, "kembali_design": design}


if __name__ == "__main__":
    import traceback
    try:
        main()
    except SystemExit as galat:
        laporan["berhenti"] = str(galat)
        print(galat)
    except Exception:
        laporan["galat_utama"] = traceback.format_exc()[-2000:]
        print(laporan["galat_utama"])
    laporan["selesai"] = time.strftime("%Y-%m-%d %H:%M:%S")
    sf.tulis_hasil()
    print(f"\nHasil ditulis ke {sf.HASIL}")
