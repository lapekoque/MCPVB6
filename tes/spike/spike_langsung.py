"""SPIKE ke-5 (lanjutan 34): perintah menu IDE dijalankan LANGSUNG pada sub-item (tanpa membuka menu atasnya),
dan tombol berpengubah (Shift+F7) sebagai pesan. Lanjutan spike_fokus.py (F1: sub-item sudah ada sebelum menu
dibuka; F2: F5 sebagai pesan = run tanpa merebut fokus).

DIJALANKAN PENGGUNA di PowerShell Admin:
    C:\\MCPVB6\\.venv\\Scripts\\python.exe -W ignore C:\\MCPVB6\\tes\\spike\\spike_langsung.py
Syarat: IDE ProyekTes terbuka, design. Jangan sentuh mouse/keyboard ±30 dtk. Hasil: tes\\spike\\hasil_langsung.json.

 G1 View > Object : Invoke langsung pada sub-item 'Object'   -> judul IDE "(Form)"?
 G2 View > Code   : Invoke langsung pada sub-item 'Code'     -> judul IDE "(Code)"?
 G3 Shift+F7 (Object) sebagai pesan, status Shift dipasang lewat SetKeyboardState pada thread VB6
 G4 File > Open Project : Invoke langsung -> dialog (Save changes / Open Project) -> HANYA Cancel
 G5 Run > Start lalu Run > End : Invoke langsung
"""
import ctypes
import time
from pathlib import Path

import win32api
import win32con
import win32gui
import win32process

import spike_fokus as sf

sf.HASIL = Path(__file__).with_name("hasil_langsung.json")
sf._berkas_macet = open(Path(__file__).with_name("macet_langsung.txt"), "w", encoding="utf-8")
langkah, tunggu, laporan = sf.langkah, sf.tunggu, sf.laporan
user32 = ctypes.windll.user32


def main():
    from pywinauto import Application
    from pywinauto.uia_defines import get_elem_interface

    print("mulai spike langsung ...", flush=True)
    laporan["jendela_pengguna"] = win32gui.GetWindowText(win32gui.GetForegroundWindow())[:45]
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
    utama = Application(backend="uia").connect(handle=ide).window(handle=ide)
    judul = lambda: win32gui.GetWindowText(ide)

    def menu_bar():
        antre = [(utama, 0)]
        while antre:
            el, dalam = antre.pop(0)
            for c in el.children():
                if c.element_info.control_type == "MenuBar":
                    return c
                if dalam < 3 and c.element_info.control_type in ("Pane", "ToolBar", "Window", "Group", "Custom"):
                    antre.append((c, dalam + 1))
        raise LookupError("MenuBar tidak ditemukan")

    def anak(induk, nama):
        return [c for c in induk.children() if c.window_text().replace("&", "").lower() == nama.lower()]

    def langsung(atas, nama):
        """Invoke sub-item TANPA membuka menu atasnya. Mengembalikan cara yang berhasil."""
        item = anak(anak(menu_bar(), atas)[0], nama)[0]
        galat = []
        for pola, panggil in (("Invoke", lambda i: i.Invoke()), ("LegacyIAccessible", lambda i: i.DoDefaultAction())):
            try:
                panggil(get_elem_interface(item.element_info.element, pola))
                return pola
            except Exception as g:
                galat.append(f"{pola}: {type(g).__name__}")
        raise RuntimeError(f"{atas} > {nama} gagal: {galat}")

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
            tombol = win32gui.FindWindowEx(d[0], 0, "Button", "Cancel")
            if not tombol:
                dibatalkan.append(f"{win32gui.GetWindowText(d[0])}: tanpa Cancel, dibiarkan")
                break
            win32gui.PostMessage(tombol, win32con.BM_CLICK, 0, 0)
            dibatalkan.append(f"{win32gui.GetWindowText(d[0])}: Cancel")
            tunggu(lambda: d[0] not in dialog_proses(), 3)
        return dibatalkan

    @langkah("G1 View > Object langsung (tanpa membuka menu View)")
    def _():
        sebelum = judul()[-25:]
        cara = langsung("View", "Object")
        ok = tunggu(lambda: judul().endswith("(Form)]"), 3)
        return {"cara": cara, "sebelum": sebelum, "sesudah": judul()[-25:], "berhasil": bool(ok)}

    @langkah("G2 View > Code langsung")
    def _():
        sebelum = judul()[-25:]
        cara = langsung("View", "Code")
        ok = tunggu(lambda: judul().endswith("(Code)]"), 3)
        return {"cara": cara, "sebelum": sebelum, "sesudah": judul()[-25:], "berhasil": bool(ok)}

    @langkah("G3 Shift+F7 sebagai pesan (status Shift lewat SetKeyboardState di thread VB6)")
    def _():
        sebelum = judul()[-25:]
        thread_vb6 = win32process.GetWindowThreadProcessId(ide)[0]
        thread_kita = win32api.GetCurrentThreadId()
        user32.AttachThreadInput(thread_kita, thread_vb6, True)
        try:
            keadaan = (ctypes.c_ubyte * 256)()
            user32.GetKeyboardState(keadaan)
            asli = bytes(keadaan)
            keadaan[win32con.VK_SHIFT] = 0x80
            keadaan[win32con.VK_LSHIFT] = 0x80
            user32.SetKeyboardState(keadaan)
            sf.kirim_tombol(ide, win32con.VK_F7)
            time.sleep(0.5)
            pulih = (ctypes.c_ubyte * 256).from_buffer_copy(asli)
            user32.SetKeyboardState(pulih)
        finally:
            user32.AttachThreadInput(thread_kita, thread_vb6, False)
        ok = tunggu(lambda: judul().endswith("(Form)]"), 3)
        return {"sebelum": sebelum, "sesudah": judul()[-25:], "berhasil": bool(ok)}

    @langkah("G4 File > Open Project langsung, dialog -> HANYA Cancel")
    def _():
        cara = langsung("File", "Open Project")
        return {"cara": cara, "dialog": batalkan_semua(), "tersisa": len(dialog_proses())}

    @langkah("G5 Run > Start lalu Run > End langsung")
    def _():
        cara = langsung("Run", "Start")
        run = bool(tunggu(lambda: "[run]" in judul(), 5))
        time.sleep(0.8)
        cara2 = langsung("Run", "End") if run else None
        design = bool(tunggu(lambda: "[design]" in judul(), 5))
        return {"cara_start": cara, "jadi_run": run, "cara_end": cara2, "kembali_design": design}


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
