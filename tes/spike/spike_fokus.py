"""SPIKE ke-4 (lanjutan 34): menjalankan perintah IDE VB6 TANPA merebut fokus pengguna. Keputusan "1 ya" (a -> b).

Spike ke-3 membuktikan menu IDE bisa dijalankan lewat UIA Invoke tanpa kursor/keyboard, TETAPI membuka menu
membawa IDE ke depan. Di sini dicoba cara lain; selama setiap percobaan, jendela depan dipantau tiap 5 ms.

DIJALANKAN PENGGUNA di PowerShell Admin (jendela PowerShell itulah "jendela pengguna"):
    C:\\MCPVB6\\.venv\\Scripts\\python.exe -W ignore C:\\MCPVB6\\tes\\spike\\spike_fokus.py
Syarat: IDE ProyekTes terbuka, design, tidak diminimize. Jangan sentuh mouse/keyboard selama ±30 dtk.

 F1 apakah sub-item menu (Start, Code, Open Project) sudah ada SEBELUM menu atas dibuka (hanya membaca)
 F2 F5 dikirim sebagai PESAN (PostMessage WM_KEYDOWN) ke jendela IDE -> run?; lalu form ProyekTes ditutup
    dengan WM_CLOSE (bukan klik) -> design?
 F3 F7 (View Code) sebagai pesan ke Project Explorer -> jendela kode?
 F4 LockSetForegroundWindow(LOCK) lalu Run > Start lewat UIA Invoke -> apakah IDE masih bisa naik ke depan?
 F5 cara cadangan (b): menu lewat UIA, lalu fokus SEGERA dikembalikan ke jendela pengguna; diukur berapa ms
    IDE sempat di depan.
Tidak ada file yang disimpan; ProyekTes tidak memakai database. Hasil: tes\\spike\\hasil_fokus.json.
"""
import ctypes
import faulthandler
import json
import threading
import time
import traceback
from pathlib import Path

import win32api
import win32con
import win32gui
import win32process

HASIL = Path(__file__).with_name("hasil_fokus.json")
MACET = Path(__file__).with_name("macet_fokus.txt")
_berkas_macet = open(MACET, "w", encoding="utf-8")
laporan = {"mulai": time.strftime("%Y-%m-%d %H:%M:%S"), "langkah": []}
user32 = ctypes.windll.user32


def tulis_hasil():
    HASIL.write_text(json.dumps(laporan, ensure_ascii=False, indent=1), encoding="utf-8")


class PemantauFokus(threading.Thread):
    """Mencatat setiap perubahan jendela depan (tiap 5 ms) beserta lamanya."""

    def __init__(self):
        super().__init__(daemon=True)
        self.berhenti = threading.Event()
        self.urutan = []  # [judul, hwnd, mulai_ms]
        self.awal = time.perf_counter()

    def run(self):
        terakhir = None
        while not self.berhenti.is_set():
            fg = win32gui.GetForegroundWindow()
            if fg != terakhir:
                self.urutan.append([win32gui.GetWindowText(fg)[:45], fg, round((time.perf_counter() - self.awal) * 1000)])
                terakhir = fg
            time.sleep(0.005)

    def selesai(self):
        self.berhenti.set()
        self.join(1)
        akhir = round((time.perf_counter() - self.awal) * 1000)
        hasil = []
        for i, (judul, hwnd, mulai) in enumerate(self.urutan):
            sampai = self.urutan[i + 1][2] if i + 1 < len(self.urutan) else akhir
            hasil.append({"jendela": judul, "ms": sampai - mulai})
        return hasil


def langkah(nama):
    def bungkus(fungsi):
        fg_awal = win32gui.GetForegroundWindow()
        kursor_awal = list(win32api.GetCursorPos())
        catatan = {"nama": nama, "fg_awal": win32gui.GetWindowText(fg_awal)[:45]}
        print(f"{nama}: mulai ...", flush=True)
        _berkas_macet.write(f"\n=== {nama}\n")
        _berkas_macet.flush()
        faulthandler.dump_traceback_later(25, exit=True, file=_berkas_macet)
        pemantau = PemantauFokus()
        pemantau.start()
        try:
            catatan["hasil"] = fungsi()
            catatan["ok"] = True
        except Exception as galat:
            catatan["ok"] = False
            catatan["galat"] = f"{type(galat).__name__}: {galat}"
            catatan["jejak"] = traceback.format_exc()[-1200:]
        time.sleep(0.3)  # tangkap perubahan fokus yang terlambat
        catatan["fokus_selama"] = pemantau.selesai()
        faulthandler.cancel_dump_traceback_later()
        catatan["fokus_pernah_pindah"] = any(f["jendela"] != catatan["fg_awal"] for f in catatan["fokus_selama"])
        catatan["kursor_tetap"] = list(win32api.GetCursorPos()) == kursor_awal
        laporan["langkah"].append(catatan)
        tulis_hasil()
        print(f"{nama}: ok={catatan['ok']} fokus_pernah_pindah={catatan['fokus_pernah_pindah']} "
              f"kursor_tetap={catatan['kursor_tetap']}" + (f"  GALAT {catatan['galat']}" if not catatan["ok"] else ""),
              flush=True)
        return catatan
    return bungkus


def tunggu(syarat, batas=5.0):
    akhir = time.monotonic() + batas
    while time.monotonic() < akhir:
        r = syarat()
        if r:
            return r
        time.sleep(0.1)
    return None


def jendela_pid(pid, syarat):
    hasil = []

    def periksa(h, _):
        if win32gui.IsWindowVisible(h) and win32process.GetWindowThreadProcessId(h)[1] == pid and syarat(h):
            hasil.append(h)
        return True
    win32gui.EnumWindows(periksa, None)
    return hasil


def kirim_tombol(hwnd, vk):
    """Tombol sebagai PESAN ke satu jendela (bukan keyboard sungguhan)."""
    scan = win32api.MapVirtualKey(vk, 0)
    win32gui.PostMessage(hwnd, win32con.WM_KEYDOWN, vk, 1 | (scan << 16))
    win32gui.PostMessage(hwnd, win32con.WM_KEYUP, vk, 1 | (scan << 16) | 0xC0000000)


def main():
    from pywinauto import Application
    from pywinauto.uia_defines import get_elem_interface

    print("mulai spike fokus ...", flush=True)
    jendela_pengguna = win32gui.GetForegroundWindow()
    laporan["jendela_pengguna"] = win32gui.GetWindowText(jendela_pengguna)[:45]
    ide = []

    def periksa(h, _):
        if win32gui.GetClassName(h) == "wndclass_desked_gsk" and win32gui.GetWindowText(h).startswith("ProyekTes"):
            ide.append(h)
        return True
    win32gui.EnumWindows(periksa, None)
    if not ide:
        raise SystemExit("IDE ProyekTes tidak ditemukan (harus terbuka & tidak diminimize).")
    ide = ide[0]
    pid = win32process.GetWindowThreadProcessId(ide)[1]
    laporan["ide"] = {"hwnd": ide, "pid": pid, "judul": win32gui.GetWindowText(ide)}
    if "[design]" not in win32gui.GetWindowText(ide):
        raise SystemExit("IDE ProyekTes tidak dalam keadaan design.")
    utama = Application(backend="uia").connect(handle=ide).window(handle=ide)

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
        return [c for c in induk.children() if c.window_text().replace("&", "").lower().startswith(nama.lower())]

    def invoke(item):
        get_elem_interface(item.element_info.element, "Invoke").Invoke()

    def jalankan_menu(jalur):
        kini = anak(menu_bar(), jalur[0])[0]
        for nama in jalur[1:]:
            invoke(kini)
            induk = kini
            kini = tunggu(lambda: (anak(induk, nama) or [None])[0], 2)
            if kini is None:
                raise LookupError(f"'{nama}' tidak muncul")
        invoke(kini)

    def project_explorer():
        w32 = Application(backend="win32").connect(process=pid)
        for h in w32.windows():
            for c in h.descendants():
                if c.class_name() == "SysTreeView32" and c.parent().class_name() == "PROJECT":
                    return c
        raise LookupError("Project Explorer tidak ditemukan")

    def form_berjalan():
        return jendela_pid(pid, lambda h: win32gui.GetWindowText(h) == "MCP Form Tes"
                           and win32gui.GetClassName(h).startswith("Thunder"))

    def hentikan_run():
        """Tutup form ProyekTes yang berjalan dengan WM_CLOSE (satu-satunya form -> program selesai)."""
        for h in form_berjalan():
            win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
        return bool(tunggu(lambda: "[design]" in win32gui.GetWindowText(ide), 5))

    @langkah("F1 sub-item menu sudah ada sebelum menu atas dibuka?")
    def _():
        bar = menu_bar()
        return {atas: [c.window_text() for c in anak(bar, atas)[0].children()][:12] for atas in ("File", "View", "Run")}

    @langkah("F2 F5 sebagai pesan ke jendela IDE, lalu WM_CLOSE ke form")
    def _():
        kirim_tombol(ide, win32con.VK_F5)
        run = bool(tunggu(lambda: "[run]" in win32gui.GetWindowText(ide), 5))
        hasil = {"jadi_run": run}
        if run:
            time.sleep(0.8)
            hasil["form_terlihat"] = bool(form_berjalan())
            hasil["kembali_design_wm_close"] = hentikan_run()
        return hasil

    @langkah("F3 F7 (View Code) sebagai pesan ke Project Explorer")
    def _():
        judul_sebelum = win32gui.GetWindowText(ide)
        kirim_tombol(project_explorer().handle, win32con.VK_F7)
        berubah = tunggu(lambda: win32gui.GetWindowText(ide) != judul_sebelum, 3)
        return {"judul_sebelum": judul_sebelum[-30:], "judul_sesudah": win32gui.GetWindowText(ide)[-30:],
                "berubah": bool(berubah)}

    @langkah("F4 LockSetForegroundWindow lalu Run > Start lewat UIA")
    def _():
        kunci = user32.LockSetForegroundWindow(1)  # LSFW_LOCK
        hasil = {"kunci_berhasil": bool(kunci), "galat_kunci": ctypes.GetLastError() if not kunci else 0}
        try:
            jalankan_menu(["Run", "Start"])
            hasil["jadi_run"] = bool(tunggu(lambda: "[run]" in win32gui.GetWindowText(ide), 5))
            time.sleep(0.8)
            hasil["kembali_design_wm_close"] = hentikan_run()
        finally:
            user32.LockSetForegroundWindow(2)  # LSFW_UNLOCK
        return hasil

    @langkah("F5 menu lewat UIA lalu fokus segera dikembalikan ke jendela pengguna")
    def _():
        jalankan_menu(["View", "Code"])
        mulai = time.perf_counter()
        hasil = {}
        if win32gui.GetForegroundWindow() != jendela_pengguna:
            # Dari proses yang bukan jendela depan, SetForegroundWindow ditolak Windows; tumpangkan antrean
            # input ke thread jendela depan (VB6) sebentar agar diizinkan.
            fg = win32gui.GetForegroundWindow()
            thread_fg = win32process.GetWindowThreadProcessId(fg)[0]
            thread_kita = win32api.GetCurrentThreadId()
            user32.AttachThreadInput(thread_kita, thread_fg, True)
            try:
                hasil["set_foreground"] = bool(user32.SetForegroundWindow(jendela_pengguna))
            finally:
                user32.AttachThreadInput(thread_kita, thread_fg, False)
        hasil["kembali_ke_pengguna"] = bool(tunggu(lambda: win32gui.GetForegroundWindow() == jendela_pengguna, 1))
        hasil["ms_sampai_kembali"] = round((time.perf_counter() - mulai) * 1000)
        return hasil


if __name__ == "__main__":
    try:
        main()
    except SystemExit as galat:
        laporan["berhenti"] = str(galat)
        print(galat)
    except Exception:
        laporan["galat_utama"] = traceback.format_exc()[-2000:]
        print(laporan["galat_utama"])
    laporan["selesai"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tulis_hasil()
    print(f"\nHasil ditulis ke {HASIL}")
