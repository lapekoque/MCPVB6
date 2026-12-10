"""SPIKE (lanjutan 33): bisakah perintah IDE VB6 dijalankan TANPA input fisik (tanpa menggeser kursor,
tanpa mengirim tombol keyboard sungguhan, tanpa merebut fokus)? Keputusan pengguna "1 ya 2 ya 3 ya 4 a".

DIJALANKAN PENGGUNA sebagai Admin (VB6 = Admin; Windows/UIPI melarang proses biasa menyentuhnya):
    klik kanan C:\\MCPVB6\\tes\\spike\\jalankan_spike.cmd -> Run as administrator
Syarat: IDE ProyekTes (tes\\proyek_vb6) terbuka, mode design, tidak diminimize. Pengguna boleh memakai
mouse/keyboard di jendela lain selama spike (itu justru yang diuji), asal tidak menyentuh VB6.

Yang dicoba (hanya ProyekTes; tidak ada file yang disimpan):
 E1 daftar menu IDE lewat UI Automation (tanpa membuka menu dengan mouse/keyboard)
 E2 File > Open Project lewat UIA -> dialog Open Project muncul -> Cancel lewat BM_CLICK
 E3 pilih FormTes di Project Explorer lewat pesan TreeView (TVM_SELECTITEM), lalu View > Object lewat UIA
 E4 Run > Start lewat UIA -> IDE run -> Run > End lewat UIA -> design
 E5 WM_KEYDOWN (HOME) dikirim sebagai pesan ke Project Explorer (bukan keyboard sungguhan)
Setiap langkah mencatat: jendela depan (foreground) & posisi kursor sebelum/sesudah = bukti "tidak merebut".
Hasil: C:\\MCPVB6\\tes\\spike\\hasil_spike.json (dibaca AI). Isi teks kontrol tidak dicatat selain nama menu.
"""
import json
import sys
import time
import traceback
from pathlib import Path

import win32api
import win32con
import win32gui
import win32process

HASIL = Path(__file__).with_name("hasil_spike.json")
TVM_SELECTITEM, TVGN_CARET = 0x110B, 0x0009
laporan = {"mulai": time.strftime("%Y-%m-%d %H:%M:%S"), "langkah": []}


def keadaan():
    fg = win32gui.GetForegroundWindow()
    return {"foreground": fg, "judul_fg": win32gui.GetWindowText(fg)[:60], "kursor": list(win32api.GetCursorPos())}


def langkah(nama):
    def bungkus(fungsi):
        sebelum = keadaan()
        catatan = {"nama": nama, "sebelum": sebelum}
        mulai = time.monotonic()
        try:
            catatan["hasil"] = fungsi()
            catatan["ok"] = True
        except Exception as galat:
            catatan["ok"] = False
            catatan["galat"] = f"{type(galat).__name__}: {galat}"
            catatan["jejak"] = traceback.format_exc()[-1500:]
        catatan["detik"] = round(time.monotonic() - mulai, 2)
        catatan["sesudah"] = keadaan()
        catatan["fokus_tetap"] = catatan["sesudah"]["foreground"] == sebelum["foreground"]
        catatan["kursor_tetap"] = catatan["sesudah"]["kursor"] == sebelum["kursor"]
        laporan["langkah"].append(catatan)
        print(f"{nama}: ok={catatan['ok']} fokus_tetap={catatan['fokus_tetap']} kursor_tetap={catatan['kursor_tetap']}"
              + (f"  GALAT {catatan['galat']}" if not catatan["ok"] else ""))
        return catatan
    return bungkus


def cari_ide():
    hasil = []

    def periksa(h, _):
        if win32gui.GetClassName(h) == "wndclass_desked_gsk" and win32gui.GetWindowText(h).startswith("ProyekTes"):
            hasil.append(h)
        return True
    win32gui.EnumWindows(periksa, None)
    if not hasil:
        raise SystemExit("IDE ProyekTes tidak ditemukan (harus terbuka & tidak diminimize).")
    return hasil[0]


def jendela_proses(pid, judul):
    hasil = []

    def periksa(h, _):
        if win32process.GetWindowThreadProcessId(h)[1] == pid and win32gui.GetWindowText(h) == judul \
                and win32gui.IsWindowVisible(h):
            hasil.append(h)
        return True
    win32gui.EnumWindows(periksa, None)
    return hasil


def tunggu(syarat, batas=5.0):
    akhir = time.monotonic() + batas
    while time.monotonic() < akhir:
        r = syarat()
        if r:
            return r
        time.sleep(0.2)
    return None


def main():
    from pywinauto import Application

    ide = cari_ide()
    pid = win32process.GetWindowThreadProcessId(ide)[1]
    laporan["ide"] = {"hwnd": ide, "pid": pid, "judul": win32gui.GetWindowText(ide)}
    app = Application(backend="uia").connect(handle=ide)
    utama = app.window(handle=ide)

    def menu_bar():
        bar = [m for m in utama.descendants(control_type="MenuBar")]
        return bar

    def item_menu(jalur):
        """Cari item menu jalur ['File', 'Open Project...'] dengan Expand UIA (bukan klik)."""
        bar = menu_bar()[0]
        kini = bar
        for i, nama in enumerate(jalur):
            anak = [c for c in kini.children() if c.window_text().replace("&", "").lower().startswith(nama.lower())]
            if not anak:
                raise LookupError(f"menu '{nama}' tidak ada; pilihan: {[c.window_text() for c in kini.children()][:30]}")
            kini = anak[0]
            if i < len(jalur) - 1:
                try:
                    kini.expand()
                except Exception:
                    kini.iface_legacy_iaccessible.DoDefaultAction()
                time.sleep(0.4)
                # submenu bisa muncul sebagai jendela popup terpisah: cari Menu milik proses
                popup = [w for w in Application(backend="uia").connect(process=pid).windows()
                         if w.element_info.control_type == "Menu"]
                if popup:
                    kini = popup[-1]
        return kini

    def jalankan(item):
        try:
            item.invoke()
            return "invoke"
        except Exception:
            item.iface_legacy_iaccessible.DoDefaultAction()
            return "DoDefaultAction"

    @langkah("E1 daftar menu IDE (UIA)")
    def _():
        bar = menu_bar()
        return {"jumlah_menubar": len(bar),
                "menu": [c.window_text() for c in bar[0].children()] if bar else []}

    @langkah("E2 File > Open Project lewat UIA, lalu Cancel lewat BM_CLICK")
    def _():
        cara = jalankan(item_menu(["File", "Open Project"]))
        dlg = tunggu(lambda: jendela_proses(pid, "Open Project"))
        if not dlg:
            return {"cara": cara, "dialog_muncul": False}
        batal = win32gui.FindWindowEx(dlg[0], 0, "Button", "Cancel")
        win32gui.PostMessage(batal, win32con.BM_CLICK, 0, 0)
        tertutup = tunggu(lambda: not jendela_proses(pid, "Open Project"))
        return {"cara": cara, "dialog_muncul": True, "tertutup_cancel": bool(tertutup)}

    @langkah("E3 pilih FormTes di Project Explorer (TVM_SELECTITEM) + View > Object (UIA)")
    def _():
        w32 = Application(backend="win32").connect(process=pid)
        pohon = None
        for h in w32.windows():
            for c in h.descendants():
                if c.class_name() == "SysTreeView32" and c.parent().class_name() == "PROJECT":
                    pohon = c
        if pohon is None:
            raise LookupError("Project Explorer tidak ditemukan")
        dipilih = None
        for akar in pohon.roots():
            akar.expand()
            for anak in akar.children():
                anak.expand()
                for cucu in anak.children():
                    if cucu.text().startswith("FormTes"):
                        # TANPA cucu.select(): pywinauto memanggil set_focus() dulu (merebut fokus)
                        pohon.send_message(TVM_SELECTITEM, TVGN_CARET, cucu.elem)
                        dipilih = cucu.text()
        cara = jalankan(item_menu(["View", "Object"]))
        ada = tunggu(lambda: any("FormTes (Form)" in c.window_text() for c in utama.descendants()), 4)
        return {"dipilih": dipilih, "cara": cara, "desainer_terbuka": bool(ada)}

    @langkah("E4 Run > Start lewat UIA, lalu Run > End lewat UIA")
    def _():
        cara = jalankan(item_menu(["Run", "Start"]))
        jalan = tunggu(lambda: "[run]" in win32gui.GetWindowText(ide), 6)
        time.sleep(1.0)
        cara2 = jalankan(item_menu(["Run", "End"]))
        design = tunggu(lambda: "[design]" in win32gui.GetWindowText(ide), 6)
        return {"cara_start": cara, "jadi_run": bool(jalan), "cara_end": cara2, "kembali_design": bool(design)}

    @langkah("E5 WM_KEYDOWN HOME sebagai pesan ke Project Explorer")
    def _():
        w32 = Application(backend="win32").connect(process=pid)
        pohon = [c for h in w32.windows() for c in h.descendants()
                 if c.class_name() == "SysTreeView32" and c.parent().class_name() == "PROJECT"]
        if not pohon:
            raise LookupError("Project Explorer tidak ditemukan")
        pohon = pohon[0]

        def terpilih():
            antre = list(pohon.roots())
            while antre:
                item = antre.pop(0)
                if item.is_selected():
                    return item.text()
                antre.extend(item.children())
            return None
        sebelum = terpilih()
        win32gui.PostMessage(pohon.handle, win32con.WM_KEYDOWN, win32con.VK_HOME, 0x00470001)
        win32gui.PostMessage(pohon.handle, win32con.WM_KEYUP, win32con.VK_HOME, 0xC0470001)
        time.sleep(0.5)
        return {"pilihan_sebelum": sebelum, "pilihan_sesudah": terpilih()}


if __name__ == "__main__":
    try:
        main()
    except SystemExit as galat:
        laporan["berhenti"] = str(galat)
        print(galat)
    except Exception:
        laporan["galat_utama"] = traceback.format_exc()[-2000:]
        print(laporan["galat_utama"])
    HASIL.write_text(json.dumps(laporan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nHasil ditulis ke {HASIL}")
    sys.exit(0)
