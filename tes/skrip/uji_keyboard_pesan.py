"""Uji lanjutan 35: keyboard sendiri MCP (tombol sebagai pesan) + menu cadangan + kursor bayangan.

A (tanpa VB6/broker):  python uji_keyboard_pesan.py
B (--nyata): broker TERPASANG ULANG (kode_terbaru), IDE ProyekTes design, tidak diminimize. Jendela depan saat
   uji dimulai (mis. terminal) dianggap jendela pengguna: setiap aksi pesan TIDAK boleh memindahkan fokusnya,
   menu cadangan harus mengembalikannya. ProyekTes sempat dijalankan (F5) lalu ditutup (Alt+F4 sebagai pesan).
"""
import inspect
import sys
import time

sys.path.insert(0, r"C:\MCPVB6\src")
import win32api  # noqa: E402
import win32con  # noqa: E402
import win32gui  # noqa: E402

from vb6_mcp import server  # noqa: E402
from vb6_mcp.core import interaksi, kursor_bayangan  # noqa: E402
from vb6_mcp.tools import inspeksi, muat_ulang, navigasi  # noqa: E402

TES_FRM = r"C:\MCPVB6\tes\proyek_vb6\FormTes.frm"
TES_VBP = r"C:\MCPVB6\tes\proyek_vb6\ProyekTes.vbp"
VB6_EXE = r"C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE"
hasil = []
hasil_nama = []


def cek(nama, syarat, info=""):
    hasil.append(bool(syarat))
    hasil_nama.append(nama.split(" ")[0])
    print(("LULUS " if syarat else "GAGAL ") + nama + (f"  [{info}]" if info != "" else ""), flush=True)


def ringkas(rencana):
    return [(p.get("vk"), p.get("huruf"), p.get("pengubah")) for p in rencana]


def bagian_a():
    nama_tool = {t.name for t in server.server._tool_manager.list_tools()}
    cek("A1 tool vb6_ide_menu terdaftar", "vb6_ide_menu" in nama_tool)
    cek("A2 keys punya pilihan physical (bawaan pesan)",
        inspect.signature(server.keys).parameters["physical"].default is False)
    r = interaksi.rencana_pesan
    cek("A3 ^o = O + Ctrl", ringkas(r("^o")) == [(79, None, [win32con.VK_CONTROL])], ringkas(r("^o")))
    cek("A4 +{F7} = F7 + Shift", ringkas(r("+{F7}")) == [(118, None, [win32con.VK_SHIFT])])
    cek("A5 %{F4} = F4 + Alt", ringkas(r("%{F4}")) == [(115, None, [win32con.VK_MENU])])
    cek("A6 teks biasa = WM_CHAR per huruf", ringkas(r("ab C")) == [(None, "a", None), (None, "b", None),
                                                                    (None, " ", None), (None, "C", None)])
    cek("A7 {HOME} tombol extended", r("{HOME}")[0]["ext"] is True and r("{HOME}")[0]["pengubah"] == [])
    cek("A8 ^+{F7}x: dua pengubah lalu huruf tanpa pengubah",
        ringkas(r("^+{F7}x")) == [(118, None, [win32con.VK_CONTROL, win32con.VK_SHIFT]), (None, "x", None)])
    cek("A9 menu cadangan tanpa Save/Make", not any("save" in " ".join(m) or "make" in " ".join(m)
                                                    for m in interaksi.DAFTAR_MENU_IDE))
    try:
        interaksi.jalankan_menu(0, "VB6.EXE", ["File", "Save Project"])
        cek("A10 menu di luar daftar ditolak", False)
    except interaksi.AksiDitolak as g:
        cek("A10 menu di luar daftar ditolak", "tidak diizinkan" in str(g))
    try:
        interaksi.kirim_tombol(0, "VB6.EXE", {}, "{F5}", cara="lain")
        cek("A11 cara salah ditolak", False)
    except interaksi.AksiDitolak:
        cek("A11 cara salah ditolak", True)
    fg, kur = win32gui.GetForegroundWindow(), win32api.GetCursorPos()
    tampil = kursor_bayangan.tunjuk(600, 300, "uji")
    time.sleep(0.4)
    h = kursor_bayangan._hwnd
    terlihat = bool(h and win32gui.IsWindowVisible(h))
    ex = win32gui.GetWindowLong(h, win32con.GWL_EXSTYLE) if h else 0
    cek("A12 kursor bayangan tampil, tembus klik, tidak aktif", tampil and terlihat
        and ex & win32con.WS_EX_TRANSPARENT and ex & 0x08000000 and win32gui.WindowFromPoint((605, 305)) != h)
    cek("A13 fokus & kursor pengguna tetap", win32gui.GetForegroundWindow() == fg and win32api.GetCursorPos() == kur)
    time.sleep(2.2)
    cek("A14 kursor bayangan hilang sendiri", not win32gui.IsWindowVisible(h))
    cek("A15 pemanasan pengubah aktif untuk Shift/Ctrl, tidak untuk Alt", interaksi.PEMANASAN_PENGUBAH
        and set(interaksi.VK_PEMANASAN) == {win32con.VK_SHIFT, win32con.VK_CONTROL})

    # A16: jendela_pengguna (tiruan; tidak menyentuh layar)
    asli = (interaksi.win32gui.GetForegroundWindow, interaksi.win32gui.IsWindow, interaksi.win32gui.IsWindowVisible,
            interaksi.jendela.jendela_milik_vb6, interaksi.detik_pengguna_diam, interaksi._kembalikan_depan)
    keadaan = {"fg": 111, "diam": 100.0, "dipulihkan": []}
    try:
        interaksi.win32gui.GetForegroundWindow = lambda: keadaan["fg"]
        interaksi.win32gui.IsWindow = interaksi.win32gui.IsWindowVisible = lambda h: True
        interaksi.jendela.jendela_milik_vb6 = lambda h, exe: h == 999
        interaksi.detik_pengguna_diam = lambda: keadaan["diam"]
        interaksi._kembalikan_depan = lambda h: keadaan["dipulihkan"].append(h) or True
        a = interaksi.jendela_pengguna("x") == 111                      # pengguna di depan -> diingat
        keadaan["fg"] = 999
        time.sleep(0.05)
        b = interaksi.jendela_pengguna("x") == 111 and keadaan["dipulihkan"] == [111]  # direbut VB6, pengguna diam
        keadaan["diam"] = 0.0
        time.sleep(0.05)
        c = interaksi.jendela_pengguna("x") == 999 and keadaan["dipulihkan"] == [111]  # pengguna memilih VB6 sendiri
    finally:
        (interaksi.win32gui.GetForegroundWindow, interaksi.win32gui.IsWindow, interaksi.win32gui.IsWindowVisible,
         interaksi.jendela.jendela_milik_vb6, interaksi.detik_pengguna_diam, interaksi._kembalikan_depan) = asli
        interaksi._PENGGUNA.update(hwnd=None, waktu=0.0)
    # A17: satu penjaga fokus saja, aksi berikutnya memperpanjang batas waktunya (tiruan, jendela sendiri)
    import threading
    sendiri = win32gui.GetForegroundWindow() or 1
    interaksi.jaga_fokus(sendiri, "tidak-ada.exe", detik=0.6)
    time.sleep(0.3)
    interaksi.jaga_fokus(sendiri, "tidak-ada.exe", detik=0.6)
    jumlah = sum(t.name == "jaga_fokus" for t in threading.enumerate())
    time.sleep(0.45)
    masih = interaksi._JAGA["thread"] is not None  # diperpanjang: belum habis 0,75 dtk sesudah aksi pertama
    time.sleep(0.6)
    habis = interaksi._JAGA["thread"] is None
    cek("A17 satu penjaga fokus; aksi berikutnya memperpanjang batasnya", jumlah == 1 and masih and habis,
        (jumlah, masih, habis))
    cek("A16 jendela pengguna diingat; direbut VB6 saat pengguna diam -> dikembalikan; pilihan pengguna dihormati",
        a and b and c, (a, b, c))

    # A18: menu Run > End & Run > Break diizinkan saat run/break, ditolak saat design; menu lain tetap wajib design
    cek("A18 MENU_IDE_SAAT_JALAN berisi Run > End dan Run > Break",
        interaksi.MENU_IDE_SAAT_JALAN == {("run", "end"), ("run", "break")}, interaksi.MENU_IDE_SAAT_JALAN)
    asli_menu = (interaksi.jendela.pastikan_sasaran, interaksi.win32gui.GetClassName,
                 interaksi.pastikan_bisa_dipakai, interaksi.jendela.pid_jendela, interaksi.status_ide_proses)
    st = {"status": "run"}
    try:
        interaksi.jendela.pastikan_sasaran = lambda h, e: None
        interaksi.win32gui.GetClassName = lambda h: interaksi.jendela.KELAS_IDE_VB6
        interaksi.pastikan_bisa_dipakai = lambda h, e=None: None
        interaksi.jendela.pid_jendela = lambda h: 123
        interaksi.status_ide_proses = lambda pid: st["status"]
        tolak_open_saat_run = False
        try:
            interaksi.jalankan_menu(1, "VB6.EXE", ["File", "Open Project"])
        except interaksi.AksiDitolak as g:
            tolak_open_saat_run = "hanya dijalankan saat IDE design" in str(g)
        st["status"] = "design"
        tolak_end_saat_design = False
        try:
            interaksi.jalankan_menu(1, "VB6.EXE", ["Run", "End"])
        except interaksi.AksiDitolak as g:
            tolak_end_saat_design = "hanya dijalankan saat IDE run/break" in str(g)
        cek("A18b pembatasan status menu design vs run/break",
            tolak_open_saat_run and tolak_end_saat_design, (tolak_open_saat_run, tolak_end_saat_design))
    finally:
        (interaksi.jendela.pastikan_sasaran, interaksi.win32gui.GetClassName,
         interaksi.pastikan_bisa_dipakai, interaksi.jendela.pid_jendela, interaksi.status_ide_proses) = asli_menu

    # A19: pulihkan_ide_jika_diminimize memulihkan IDEOwner & mengembalikan fokus ke jendela pengguna
    asli_pulih = (interaksi.win32gui.IsWindowVisible, interaksi.win32gui.IsWindowEnabled,
                  interaksi.win32gui.GetClassName, interaksi.win32gui.ShowWindow,
                  interaksi.akar, interaksi._cari_pemilik_ide, interaksi.jendela_pengguna,
                  interaksi.jendela.jendela_milik_vb6, interaksi._kembalikan_depan, interaksi.jaga_fokus)
    st_p = {"vis": False, "show": [], "kembali": [], "jaga": []}
    try:
        interaksi.win32gui.IsWindowVisible = lambda h: st_p["vis"]
        interaksi.win32gui.IsWindowEnabled = lambda h: True
        interaksi.win32gui.GetClassName = lambda h: interaksi.jendela.KELAS_IDE_VB6
        interaksi.akar = lambda h: h
        interaksi._cari_pemilik_ide = lambda h: 777
        interaksi.jendela_pengguna = lambda exe: 111
        interaksi.jendela.jendela_milik_vb6 = lambda h, exe: h != 111
        interaksi._kembalikan_depan = lambda h: st_p["kembali"].append(h) or True
        interaksi.jaga_fokus = lambda h, exe, detik=3.0: st_p["jaga"].append(h)

        def show_palsu(h, cmd):
            st_p["show"].append((h, cmd))
            st_p["vis"] = True

        interaksi.win32gui.ShowWindow = show_palsu
        interaksi.pastikan_bisa_dipakai(555, "VB6.EXE")
        cek("A19 IDE diminimize dipulihkan otomatis & fokus dikembalikan",
            st_p["show"] == [(777, win32con.SW_RESTORE)] and st_p["kembali"] == [111] and st_p["jaga"] == [111],
            st_p)
    finally:
        (interaksi.win32gui.IsWindowVisible, interaksi.win32gui.IsWindowEnabled,
         interaksi.win32gui.GetClassName, interaksi.win32gui.ShowWindow,
         interaksi.akar, interaksi._cari_pemilik_ide, interaksi.jendela_pengguna,
         interaksi.jendela.jendela_milik_vb6, interaksi._kembalikan_depan, interaksi.jaga_fokus) = asli_pulih


def bagian_b():
    pengguna = win32gui.GetForegroundWindow()
    print(f"jendela pengguna: {win32gui.GetWindowText(pengguna)[:50]!r}")
    if interaksi.jendela.jendela_milik_vb6(pengguna, VB6_EXE):
        # 12-12: putaran yang dimulai saat IDE di depan menghasilkan kegagalan palsu -> uji B tidak sah
        cek("B0 jendela depan saat mulai BUKAN VB6 (klik jendela terminal dulu)", False)
        return
    import threading
    awal = time.monotonic()
    pantau = {"jalan": True, "maks": 0.0, "kali": 0, "kejadian": []}

    def pemantau():  # lama terpanjang jendela pengguna TIDAK di depan (dicek tiap 5 ms) + catatan tiap kejadian
        mulai = None
        while pantau["jalan"]:
            fg = win32gui.GetForegroundWindow()
            if fg != pengguna:
                if mulai is None:
                    mulai = time.monotonic()
                    pantau["kali"] += 1
                    pantau["kejadian"].append([round(mulai - awal, 2), 0.0, win32gui.GetWindowText(fg)[:45],
                                               hasil_nama[-1] if hasil_nama else "-"])
                pantau["maks"] = max(pantau["maks"], time.monotonic() - mulai)
                pantau["kejadian"][-1][1] = round(time.monotonic() - mulai, 3)
            else:
                mulai = None
            time.sleep(0.005)
    threading.Thread(target=pemantau, daemon=True).start()
    try:
        _bagian_b(pengguna)
    finally:
        pantau["jalan"] = False
    for k in pantau["kejadian"]:
        print(f"   hilang dari depan: t={k[0]} dtk, {k[1]} dtk, ke {k[2]!r}, sesudah {k[3]}", flush=True)
    cek("B19 jendela pengguna hilang dari depan paling lama 0,08 dtk", pantau["maks"] <= 0.08,
        f"terlama {pantau['maks']:.3f} dtk, {pantau['kali']}x")


def _bagian_b(pengguna):
    def tetap():
        """Fokus pengguna tetap? Bila pindah, catat jendela yang di depan dan apakah pengguna baru memberi input."""
        fg = win32gui.GetForegroundWindow()
        if fg == pengguna:
            return True
        kelas = win32gui.GetClassName(fg) if fg and win32gui.IsWindow(fg) else "-"  # fg bisa 0 saat berpindah
        print(f"   fokus di: {win32gui.GetWindowText(fg)[:60]!r} kelas={kelas} "
              f"milik_vb6={interaksi.jendela.jendela_milik_vb6(fg, VB6_EXE)} "
              f"pengguna_diam={interaksi.detik_pengguna_diam():.1f} dtk", flush=True)
        time.sleep(0.5)  # beri penjaga fokus waktu memulihkan
        kembali = win32gui.GetForegroundWindow() == pengguna
        print(f"   0,5 dtk kemudian kembali ke pengguna: {kembali}", flush=True)
        return False

    ide = [i for i in inspeksi.vb6_windows()["hasil"]["ide"] if i.get("project") == "ProyekTes"]
    if not ide or ide[0]["status"] != "design" or ide[0].get("diminimize"):
        cek("B0 IDE ProyekTes design & tidak diminimize", False, ide)
        return
    hwnd = ide[0]["hwnd"]
    judul = lambda: win32gui.GetWindowText(hwnd)  # noqa: E731

    def tunggu(syarat, batas=3.0):
        akhir = time.monotonic() + batas
        while time.monotonic() < akhir:
            if syarat():
                return True
            time.sleep(0.2)
        return False

    if judul().endswith("(Form)]"):  # mulai dari kode agar Shift+F7 terlihat berpengaruh
        inspeksi.keys(hwnd, "{F7}")
        tunggu(lambda: judul().endswith("(Code)]"))
    j = inspeksi.keys(hwnd, "+{F7}")
    cek("B1 Shift+F7 (pesan) -> desain", j["ok"] and j["hasil"]["cara"] == "pesan"
        and tunggu(lambda: judul().endswith("(Form)]")), (judul()[-20:], j.get("hasil")))
    cek("B2 fokus pengguna tetap", tetap())
    j = inspeksi.keys(hwnd, "{F7}")
    cek("B3 F7 (pesan) -> kode", j["ok"] and tunggu(lambda: judul().endswith("(Code)]")), judul()[-20:])
    cek("B4 fokus pengguna tetap", tetap())

    # nama komponen DI IDE (bisa berbeda dengan file bila ada perubahan belum disimpan, mis. "sd")
    nama_ide = [k for k, _ in navigasi.jendela_terbuka(hwnd, "ProyekTes")] or ["FormTes"]
    inspeksi.keys(hwnd, "{F7}")
    tunggu(lambda: judul().endswith("(Code)]"))
    try:
        r = navigasi.buka_jendela(ide[0], "ProyekTes", nama_ide[0], "Form")
    except navigasi.NavigasiGagal as g:
        r = f"GAGAL {g}"
    cek("B5 buka desain lewat Project Explorer + pesan (bukan menu/fisik)", "lewat" not in r and "GAGAL" not in r,
        (nama_ide[0], r))
    cek("B6 fokus pengguna tetap", tetap())

    m = inspeksi.menu_ide(hwnd, ["View", "Code"])
    cek("B7 menu cadangan View > Code", m["ok"] and tunggu(lambda: judul().endswith("(Code)]")), m)
    time.sleep(0.3)
    cek("B8 menu cadangan mengembalikan fokus pengguna", tetap() and m["ok"] and m["hasil"]["fokus_dikembalikan"])
    cek("B9 menu Save ditolak", not inspeksi.menu_ide(hwnd, ["File", "Save Project"])["ok"])

    j = inspeksi.keys(hwnd, "{F5}")
    jalan = j["ok"] and tunggu(lambda: "[run]" in judul(), 5)
    cek("B10 F5 (pesan) -> run", jalan, j)
    time.sleep(1.0)
    cek("B11 fokus pengguna tetap saat aplikasi berjalan", tetap())
    form = [w["hwnd"] for w in inspeksi.vb6_windows()["hasil"]["jendela"] if w.get("teks") == "MCP Form Tes"]
    if form:
        inspeksi.keys(form[0], "%{F4}")
    cek("B12 Alt+F4 (pesan) ke form -> design", bool(form) and tunggu(lambda: "[design]" in judul(), 5), judul()[-30:])
    cek("B13 fokus pengguna tetap", tetap())

    lap = muat_ulang.muat_ulang(TES_VBP, "ProyekTes")
    cek("B14 vb6_reload_project: Open Project lewat pesan", lap.get("cara_buka") == "pesan",
        {k: lap.get(k) for k in ("cara_buka", "dimuat_ulang", "alasan")})
    cek("B15 fokus pengguna tetap sesudah muat ulang", tetap())
    cek("B16 tidak ada dialog tertinggal", not muat_ulang.dialog_milik(ide[0]["pid"]))

    # Lanjutan 36: sesudah F5/Alt+F4/muat ulang + IDE diam 5 dtk, Shift+F7 pesan dulu gagal (0/3) -> pemanasan pengubah
    berhasil = 0
    for _ in range(2):
        inspeksi.keys(hwnd, "{F7}")
        tunggu(lambda: judul().endswith("(Code)]"))
        time.sleep(5)
        inspeksi.keys(hwnd, "+{F7}")
        berhasil += tunggu(lambda: judul().endswith("(Form)]"))
    cek("B17 Shift+F7 sesudah run/muat ulang + IDE diam 5 dtk (2x)", berhasil == 2, f"{berhasil}/2")
    cek("B18 fokus pengguna tetap", tetap())


if __name__ == "__main__":
    bagian_a()
    if "--nyata" in sys.argv:
        bagian_b()
    print(f"\n{sum(hasil)}/{len(hasil)} lulus")
