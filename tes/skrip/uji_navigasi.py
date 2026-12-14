"""Uji lanjutan 28: vb6_procedures + vb6_open_designer + buka kembali jendela sesudah muat ulang.

A (tanpa VB6/broker):  python uji_navigasi.py
B (--nyata): IDE SystemAdministration design, tidak diminimize, broker kode terbaru.
   Membuka desain & kode frmKonfigurasiPaket, lalu vb6_reload_project -> jendela dibuka kembali.
Isi kode TIDAK dicetak (bisa memuat connection string); hanya nama prosedur dan nomor baris.
"""
import sys
import time

sys.path.insert(0, r"C:\MCPVB6\src")
from vb6_mcp import server  # noqa: E402  (memastikan tool terdaftar & impor tidak melingkar)
from vb6_mcp.tools import berkas, navigasi  # noqa: E402

FRM = r"D:\RunningSource\Aplikasi System Administration\frmKonfigurasiPaket.frm"
TES = r"C:\MCPVB6\tes\proyek_vb6\FormTes.frm"
hasil = []


def cek(nama, syarat, info=""):
    hasil.append(bool(syarat))
    print(("LULUS " if syarat else "GAGAL ") + nama + (f"  [{info}]" if info else ""))


def bagian_a():
    nama_tool = {t.name for t in server.server._tool_manager.list_tools()}
    cek("A1 tool terdaftar", {"vb6_open_designer", "vb6_procedures"} <= nama_tool)

    contoh = ["Attribute VB_Name = \"X\"", "Private Declare Function GetTickCount Lib \"kernel32\" () As Long",
              "'Private Sub Lama()", "'End Sub", "Private Sub A()", "  x = 1", "End Sub",
              "Public Function B(ByVal n As Long) As Long", "End Function",
              "Property Get C() As Long", "End Property", "Friend Property Let C(v As Long)", "End Property",
              "Private Static Sub D()", "End Sub", "Sub E ()", "End Sub"]
    d = navigasi.daftar_prosedur(contoh)
    cek("A2 pengurai: Declare & komentar dilewati, 6 prosedur",
        [p["nama"] for p in d] == ["A", "B", "C", "C", "D", "E"], [p["nama"] for p in d])
    cek("A3 jenis/lingkup/baris", d[0] == {"nama": "A", "jenis": "Sub", "lingkup": "Private", "baris_awal": 5,
                                            "baris_akhir": 7} and d[2]["jenis"] == "Property Get"
        and d[3]["lingkup"] == "Friend" and d[5]["lingkup"] == "Public", d[2])

    daf = navigasi.vb6_procedures(FRM)
    p = daf["hasil"]["prosedur"] if daf["ok"] else []
    nama = [x["nama"] for x in p]
    cek("A4 daftar frmKonfigurasiPaket", daf["ok"] and {"Konfig", "setselisih", "SubSetObat", "dgNamaObat_DblClick",
                                                       "Form_Load"} <= set(nama), f"{len(p)} prosedur")
    cek("A5 tanpa isi di daftar", daf["ok"] and "isi" not in daf["hasil"])
    berkas.CATATAN_BACA.clear()
    satu = navigasi.vb6_procedures(FRM, "konfig")  # huruf kecil pun cocok
    ok = satu["ok"]
    cek("A6 baca satu prosedur", ok and satu["hasil"]["isi"].split("\n")[0].split("\t")[1].startswith("Private Sub Konfig(")
        and satu["hasil"]["isi"].rstrip().endswith("End Sub"), satu["hasil"]["prosedur"] if ok else satu)
    cek("A7 terhitung sudah dibaca", len(berkas.CATATAN_BACA) == 1)
    cek("A8 nama tidak ada -> ditolak", not navigasi.vb6_procedures(FRM, "TidakAda")["ok"])
    cek("A9 di luar folder terdaftar -> ditolak", not navigasi.vb6_procedures(r"C:\Windows\win.ini")["ok"])
    cek("A10 view salah -> ditolak", not navigasi.vb6_open_designer(FRM, "lain")["ok"])
    r = navigasi.vb6_open_designer(r"C:\MCPVB6\tes\proyek_vb6\ProyekTes.vbp", "desain")
    cek("A11 file tanpa desain -> ditolak dgn alasan", not r["ok"] and "tidak punya desain" in r["galat"], r["galat"])
    cek("A12 ProyekTes daftar prosedur", navigasi.vb6_procedures(TES)["ok"])

    # A13: Pastikan ide_project & _status_ide_pid tidak memanggil vb6_windows(True) agar tidak >64 KB di pipe.
    from vb6_mcp.tools import aturan, inspeksi, muat_ulang
    dipanggil = []
    asli = inspeksi.vb6_windows

    def palsu(termasuk_tersembunyi=False):
        dipanggil.append(termasuk_tersembunyi)
        return {"ok": True, "hasil": {"ide": [{"pid": 1, "project": "X", "status": "design"}]}}

    inspeksi.vb6_windows = palsu
    try:
        muat_ulang.ide_project("X")
        aturan._status_ide_pid(1)
    finally:
        inspeksi.vb6_windows = asli
    cek("A13 vb6_windows tanpa include_hidden saat multi-IDE", dipanggil == [False, False], dipanggil)

    # A14: auto-Stop IDE saat run/break sebelum muat_ulang
    asli_ide = muat_ulang.ide_project
    asli_menu = inspeksi.menu_ide
    panggilan_menu = []
    hasil_menu = {"ok": True, "hasil": {"cara": "menu"}}

    def menu_palsu(hwnd, jalur):
        panggilan_menu.append((hwnd, jalur))
        return dict(hasil_menu)

    muat_ulang.ide_project = lambda nama: [{"hwnd": 10, "pid": 20, "status": "design"}]
    inspeksi.menu_ide = menu_palsu
    try:
        ok_stop, ide_kini, galat_stop = muat_ulang._hentikan_run({"hwnd": 10, "pid": 20, "status": "run"}, "X")
        hasil_menu = {"ok": False, "galat": "simulasi gagal"}
        muat_ulang.ide_project = lambda nama: [{"hwnd": 10, "pid": 20, "status": "run"}]
        lap_gagal = muat_ulang.muat_ulang("X.vbp", "X")
    finally:
        muat_ulang.ide_project = asli_ide
        inspeksi.menu_ide = asli_menu
    cek("A14 auto-Stop IDE run/break via Run > End",
        ok_stop and galat_stop is None and ide_kini.get("status") == "design"
        and panggilan_menu == [(10, ["Run", "End"]), (10, ["Run", "End"])]
        and lap_gagal.get("dimuat_ulang") is False
        and "gagal dihentikan otomatis" in lap_gagal.get("alasan", ""),
        (ok_stop, galat_stop, panggilan_menu, lap_gagal))

    # A15: muat_ulang tidak lagi menolak dini saat IDE diminimize (otomatis dipulihkan broker)
    muat_ulang.ide_project = lambda nama: [{"hwnd": 10, "pid": 20, "status": "run", "diminimize": True}]
    inspeksi.menu_ide = lambda hwnd, jalur: {"ok": False, "galat": "simulasi gagal"}
    try:
        lap_min = muat_ulang.muat_ulang("X.vbp", "X")
    finally:
        muat_ulang.ide_project = asli_ide
        inspeksi.menu_ide = asli_menu
    cek("A15 IDE diminimize langsung dipulihkan & tidak ditolak dini",
        lap_min.get("dipulihkan_otomatis") is True
        and "diminimize" not in lap_min.get("alasan", "").lower()
        and "gagal dihentikan otomatis" in lap_min.get("alasan", ""),
        lap_min)


def bagian_b():
    from vb6_mcp.tools import berkas as b
    for view, jenis in (("kode", "Code"), ("desain", "Form")):
        time.sleep(2.0)
        t = time.monotonic()
        r = navigasi.vb6_open_designer(FRM, view)
        cek(f"B {view} dibuka", r["ok"] and r["hasil"]["jendela"].endswith(f"(Form)" if jenis == "Form" else "(Code)"),
            f"{time.monotonic() - t:.1f} dtk {r.get('galat', r.get('hasil', {}).get('jendela'))}")
    time.sleep(2.0)
    t = time.monotonic()
    r = b.vb6_reload_project(FRM)
    durasi = time.monotonic() - t
    proj = r["hasil"][0] if r["ok"] and r["hasil"] else {}
    cek("B muat ulang + jendela dibuka kembali", proj.get("dimuat_ulang") and proj.get("jendela_dibuka_kembali"),
        f"{durasi:.1f} dtk dibuka={proj.get('jendela_dibuka_kembali')} belum={proj.get('jendela_belum_dibuka')}")
    cek("B muat ulang <= 15 dtk (C8)", durasi <= 15.0, f"{durasi:.1f}")
    time.sleep(2.0)
    r = navigasi.vb6_open_designer(FRM, "desain")  # akhiri dengan desain di depan untuk pengguna
    cek("B desain di depan", r["ok"], r.get("galat", ""))


if __name__ == "__main__":
    bagian_a()
    if "--nyata" in sys.argv:
        bagian_b()
    print(f"\n{sum(hasil)}/{len(hasil)} lulus")
