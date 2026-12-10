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
import faulthandler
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
MACET = Path(__file__).with_name("macet_spike.txt")
BATAS_LANGKAH = 25  # detik; lewat -> letak macet ditulis ke macet_spike.txt dan skrip berhenti
_berkas_macet = open(MACET, "w", encoding="utf-8")


def tulis_hasil():
    HASIL.write_text(json.dumps(laporan, ensure_ascii=False, indent=1), encoding="utf-8")
TVM_SELECTITEM, TVGN_CARET = 0x110B, 0x0009
laporan = {"mulai": time.strftime("%Y-%m-%d %H:%M:%S"), "langkah": []}


def keadaan():
    fg = win32gui.GetForegroundWindow()
    return {"foreground": fg, "judul_fg": win32gui.GetWindowText(fg)[:60], "kursor": list(win32api.GetCursorPos())}


def langkah(nama):
    def bungkus(fungsi):
        sebelum = keadaan()
        catatan = {"nama": nama, "sebelum": sebelum}
        print(f"{nama}: mulai ...", flush=True)
        _berkas_macet.write(f"\n=== {nama}\n")
        _berkas_macet.flush()
        faulthandler.dump_traceback_later(BATAS_LANGKAH, exit=True, file=_berkas_macet)
        mulai = time.monotonic()
        try:
            catatan["hasil"] = fungsi()
            catatan["ok"] = True
        except Exception as galat:
            catatan["ok"] = False
            catatan["galat"] = f"{type(galat).__name__}: {galat}"
            catatan["jejak"] = traceback.format_exc()[-1500:]
        faulthandler.cancel_dump_traceback_later()
        catatan["detik"] = round(time.monotonic() - mulai, 2)
        catatan["sesudah"] = keadaan()
        catatan["fokus_tetap"] = catatan["sesudah"]["foreground"] == sebelum["foreground"]
        catatan["kursor_tetap"] = catatan["sesudah"]["kursor"] == sebelum["kursor"]
        laporan["langkah"].append(catatan)
        tulis_hasil()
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

    print("mulai spike ...", flush=True)
    ide = cari_ide()
    pid = win32process.GetWindowThreadProcessId(ide)[1]
    laporan["ide"] = {"hwnd": ide, "pid": pid, "judul": win32gui.GetWindowText(ide)}
    app = Application(backend="uia").connect(handle=ide)
    utama = app.window(handle=ide)

    def menu_bar():
        """Cari MenuBar secara melebar & dangkal (maks kedalaman 4), tidak menelusuri seluruh IDE."""
        antre = [(utama, 0)]
        while antre:
            el, dalam = antre.pop(0)
            for c in el.children():
                if c.element_info.control_type == "MenuBar":
                    return [c]
                if dalam < 3 and c.element_info.control_type in ("Pane", "ToolBar", "Window", "Group", "Custom"):
                    antre.append((c, dalam + 1))
        return []

    def keadaan_ringkas():
        k = keadaan()
        return {"fg": k["judul_fg"][:40], "kursor": k["kursor"]}

    def dialog_proses():
        """Dialog standar (#32770) milik IDE ProyekTes yang terlihat."""
        hasil = []

        def periksa(h, _):
            if win32gui.GetClassName(h) == "#32770" and win32gui.IsWindowVisible(h) \
                    and win32process.GetWindowThreadProcessId(h)[1] == pid:
                hasil.append(h)
            return True
        win32gui.EnumWindows(periksa, None)
        return hasil

    def batalkan(dlg):
        judul = win32gui.GetWindowText(dlg)
        batal = win32gui.FindWindowEx(dlg, 0, "Button", "Cancel")
        if not batal:
            return f"{judul}: tombol Cancel tidak ada (dibiarkan)"
        win32gui.PostMessage(batal, win32con.BM_CLICK, 0, 0)
        return f"{judul}: Cancel"

    def bersihkan():
        for d in dialog_proses():
            laporan.setdefault("dibersihkan", []).append(batalkan(d))
            time.sleep(0.5)
    from pywinauto.uia_defines import get_elem_interface
    jejak_menu = []
    laporan["jejak_menu"] = jejak_menu

    def pola(item):
        """Pola UIA yang didukung sebuah item (untuk laporan)."""
        ada = []
        for nama in ("Invoke", "ExpandCollapse", "LegacyIAccessible"):
            try:
                get_elem_interface(item.element_info.element, nama)
                ada.append(nama)
            except Exception:
                pass
        return ada

    def aksi(item, urutan):
        """Coba pola satu per satu (tanpa input fisik); kembalikan nama cara yang berhasil."""
        galat = []
        for cara in urutan:
            try:
                if cara == "expand":
                    get_elem_interface(item.element_info.element, "ExpandCollapse").Expand()
                elif cara == "invoke":
                    get_elem_interface(item.element_info.element, "Invoke").Invoke()
                elif cara == "legacy":
                    get_elem_interface(item.element_info.element, "LegacyIAccessible").DoDefaultAction()
                jejak_menu.append({"item": item.window_text(), "cara": cara, "ok": True, **keadaan_ringkas()})
                return cara
            except Exception as g:
                galat.append(f"{cara}: {type(g).__name__}")
        jejak_menu.append({"item": item.window_text(), "pola": pola(item), "gagal": galat})
        raise RuntimeError(f"semua cara gagal untuk '{item.window_text()}': {galat}")

    def cari_anak(induk, nama):
        return [c for c in induk.children()
                if c.window_text().replace("&", "").lower().startswith(nama.lower())]

    def submenu(item, nama_berikut):
        """Setelah item dibuka: cari item berikutnya di anak item itu sendiri atau di popup milik proses."""
        akhir = time.monotonic() + 2.0
        while time.monotonic() < akhir:
            ketemu = cari_anak(item, nama_berikut)
            if ketemu:
                return ketemu[0], "anak_item"
            for w in Application(backend="uia").connect(process=pid).windows():
                for m in [w] + [d for d in w.children() if d.element_info.control_type == "Menu"]:
                    if m.element_info.control_type == "Menu":
                        ketemu = cari_anak(m, nama_berikut)
                        if ketemu:
                            return ketemu[0], f"popup {m.element_info.class_name}"
            time.sleep(0.2)
        raise LookupError(f"'{nama_berikut}' tidak ditemukan setelah '{item.window_text()}' dibuka")

    def tutup_menu(item):
        try:
            get_elem_interface(item.element_info.element, "ExpandCollapse").Collapse()
        except Exception:
            pass

    def jalankan_menu(jalur):
        """Buka menu jalur ['File', 'Open Project'] lalu jalankan item terakhir, semuanya lewat pola UIA."""
        atas = cari_anak(menu_bar()[0], jalur[0])
        if not atas:
            raise LookupError(f"menu '{jalur[0]}' tidak ada")
        kini = atas[0]
        try:
            for nama in jalur[1:]:
                aksi(kini, ["expand", "invoke", "legacy"])
                kini, letak = submenu(kini, nama)
                jejak_menu.append({"ditemukan": kini.window_text(), "letak": letak, **keadaan_ringkas()})
            return aksi(kini, ["invoke", "legacy"])
        except Exception:
            tutup_menu(atas[0])
            raise
    @langkah("E1 daftar menu IDE (UIA)")
    def _():
        bar = menu_bar()
        anak = bar[0].children() if bar else []
        return {"jumlah_menubar": len(bar), "menu": [c.window_text() for c in anak],
                "pola_menu_atas": {c.window_text(): pola(c) for c in anak[:7]}}

    @langkah("E2 File > Open Project lewat UIA, lalu Cancel lewat BM_CLICK")
    def _():
        cara = jalankan_menu(["File", "Open Project"])
        # IDE punya perubahan belum disimpan -> "Save changes" (judul "Microsoft Visual Basic") muncul dulu.
        # HANYA Cancel yang ditekan (aturan: Save changes tidak pernah dijawab Yes/No).
        ditutup = []
        for _ulang in range(3):
            dlg = tunggu(lambda: dialog_proses(), 4)
            if not dlg:
                break
            ditutup.append(batalkan(dlg[0]))
            if not tunggu(lambda: dlg[0] not in dialog_proses(), 4):
                ditutup.append("dialog TIDAK tertutup")
                break
        return {"cara": cara, "dialog_dibatalkan": ditutup}

    bersihkan()

    @langkah("E3 pilih FormTes di Project Explorer (TVM_SELECTITEM) + View > Code (UIA)")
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
                    if "(FormTes.frm)" in cucu.text():
                        # TANPA cucu.select(): pywinauto memanggil set_focus() dulu (merebut fokus)
                        pohon.send_message(TVM_SELECTITEM, TVGN_CARET, cucu.elem)
                        dipilih = cucu.text()
        cara = jalankan_menu(["View", "Code"])
        nama_form = (dipilih or "").split(" (")[0]
        ada = tunggu(lambda: f"{nama_form} (Code)" in win32gui.GetWindowText(ide), 4)
        return {"dipilih": dipilih, "cara": cara, "desainer_terbuka": bool(ada)}

    bersihkan()

    @langkah("E4 Run > Start lewat UIA, lalu Run > End lewat UIA")
    def _():
        cara = jalankan_menu(["Run", "Start"])
        jalan = tunggu(lambda: "[run]" in win32gui.GetWindowText(ide), 6)
        time.sleep(1.0)
        cara2 = jalankan_menu(["Run", "End"])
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
    laporan["selesai"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tulis_hasil()
    print(f"\nHasil ditulis ke {HASIL}")
    sys.exit(0)
