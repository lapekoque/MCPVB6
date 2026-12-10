"""Uji P3 learned_rules (lanjutan 31; keputusan "1 ya 2 ya 3 3 4 ya 5 ya").

A (tanpa VB6/broker):  python uji_p3.py
B (--nyata): broker kode terbaru, IDE ProyekTes design & tidak diminimize. Ctrl+O -> dialog "Open Project"
   ditutup AI dengan Cancel 3x (lewat jawab_dialog_dan_belajar) -> aturan aktif -> Ctrl+O ke-4 ditutup
   otomatis oleh muat_ulang.pakai_aturan. Memakai file aturan SEMENTARA (file repo tidak disentuh).
"""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")
from vb6_mcp import server  # noqa: E402
from vb6_mcp.tools import aturan as a  # noqa: E402

hasil = []
SEMENTARA = Path(tempfile.mkdtemp()) / "learned_rules.json"
a.FILE_ATURAN = SEMENTARA


def cek(nama, syarat, info=""):
    hasil.append(bool(syarat))
    print(("LULUS " if syarat else "GAGAL ") + nama + (f"  [{info}]" if info else ""))


def dlg(judul="Microsoft Visual Basic", tombol=("OK", "Cancel"), pesan=("Pesan uji",), hwnd=1):
    return {"hwnd": hwnd, "judul": judul, "jenis": "pesan", "pesan": list(pesan),
            "tombol": [{"teks": t} for t in tombol]}


def bagian_a():
    nama = {t.name for t in server.server._tool_manager.list_tools()}
    cek("A1 tool learned_rules terdaftar", "learned_rules" in nama)
    cek("A2 Yes pada dialog pilihan ditolak", a.catat_dialog(dlg(tombol=("Yes", "No")), "Yes", True) is None)
    cek("A3 OK pada dialog dua tombol ditolak", a.catat_dialog(dlg(), "OK", True) is None)
    cek("A4 Save changes (bahkan Cancel) ditolak",
        a.catat_dialog(dlg(pesan=("Save changes to the following files?",)), "Cancel", True) is None)
    cek("A5 pesan menyebut aksi data ditolak",
        a.catat_dialog(dlg(pesan=("Hapus data ini?",), tombol=("OK", "Cancel")), "Cancel", True) is None)
    cek("A6 tidak ada yang tercatat dari A2-A5", a.muat() == [])

    d = dlg(pesan=("x" * 200,))
    r1 = a.catat_dialog(d, "&Cancel", True)
    cek("A7 Cancel -> kandidat, pesan dipotong 80", r1 and not r1["enabled"] and r1["lolos"] == 1
        and len(r1["cocok"]["pesan_awal"]) == 80)
    a.catat_dialog(d, "Cancel", True)
    cek("A8 2x belum aktif", not a.muat()[0]["enabled"])
    r3 = a.catat_dialog(d, "Cancel", True)
    cek("A9 3x berturut-turut -> aktif", r3["enabled"] and r3["lolos"] == 3 and a.aturan_dialog(d)["id"] == r1["id"])
    r4 = a.catat_dialog(d, "Cancel", False)
    cek("A10 sekali gagal -> kembali kandidat", not r4["enabled"] and r4["lolos"] == 0 and r4["gagal"] == 1)
    cek("A11 OK pada dialog satu tombol boleh", a.catat_dialog(dlg(tombol=("OK",)), "OK", True) is not None)

    # file diubah tangan: aturan Yes dinyalakan -> tetap tidak dipakai
    data = a.muat()
    data.append({"id": "d-palsu", "jenis": "dialog_ide", "enabled": True, "lolos": 9, "gagal": 0,
                 "cocok": a.kunci_dialog(dlg(tombol=("Yes", "No"))), "aksi": {"tekan": "yes"}})
    a.simpan(data)
    cek("A12 aturan Yes buatan tangan TIDAK dipakai", a.aturan_dialog(dlg(tombol=("Yes", "No"))) is None)

    # tangani_dengan_aturan: aktifkan lagi aturan Cancel
    for _ in range(3):
        a.catat_dialog(d, "Cancel", True)
    ditekan = []
    ok, sisa = a.tangani_dengan_aturan([d, dlg(judul="Lain", hwnd=2)], lambda x, t: ditekan.append(t),
                                       lambda x: False)
    cek("A13 dialog beraturan ditekan otomatis, lain dibiarkan", ditekan == ["Cancel"] and len(ok) == 1
        and [x["judul"] for x in sisa] == ["Lain"])
    ok, sisa = a.tangani_dengan_aturan([d], lambda x, t: None, lambda x: True)
    cek("A14 dialog tidak tertutup -> aturan dimatikan", not ok[0]["berhasil"] and a.aturan_dialog(d) is None)

    # cara klik
    cek("A15 fisik tanpa click biasa sebelumnya -> tidak dicatat", a.catat_klik_fisik(10, "KelasX", True) is None)
    for _ in range(3):
        a.catat_klik_biasa(10, "KelasX")
        r = a.catat_klik_fisik(10, "KelasX", True)
    cek("A16 3x click biasa -> fisik -> aturan cara_klik aktif", r["enabled"] and a.aturan_klik("KelasX"))
    a.catat_klik_biasa(11, "KelasY")
    a._klik_biasa_terakhir[11] = ("KelasY", time.monotonic() - 120)
    cek("A17 lewat 60 dtk -> tidak dicatat", a.catat_klik_fisik(11, "KelasY", True) is None)

    daftar = a.learned_rules()["hasil"]["aturan"]
    cek("A18 list", len(daftar) >= 3)
    cek("A19 enable tidak ada", not a.learned_rules("enable", daftar[0]["id"])["ok"])
    idk = a.aturan_klik("KelasX")["id"]
    cek("A20 disable", a.learned_rules("disable", idk)["ok"] and a.aturan_klik("KelasX") is None)
    cek("A21 delete", a.learned_rules("delete", idk)["ok"] and all(x["id"] != idk for x in a.muat()))


def bagian_b():
    from vb6_mcp.tools import inspeksi, muat_ulang
    SEMENTARA.unlink(missing_ok=True)
    ide = next(i for i in inspeksi.vb6_windows(True)["hasil"]["ide"] if i["project"] == "ProyekTes")
    if ide["status"] != "design" or ide.get("diminimize"):
        raise SystemExit(f"IDE ProyekTes harus design & tidak diminimize: {ide}")

    def buka():
        for _ in range(6):
            time.sleep(2.0)
            if inspeksi.keys(ide["hwnd"], "^o")["ok"]:
                break
        for _ in range(10):
            time.sleep(0.4)
            ds = [d for d in muat_ulang.dialog_milik(ide["pid"]) if d["judul"] == "Open Project"]
            if ds:
                return ds[0]
        raise SystemExit("dialog Open Project tidak muncul")

    for n in range(1, 4):
        d = buka()
        r = a.jawab_dialog_dan_belajar(d["hwnd"], "Cancel")
        cek(f"B{n} AI Cancel ke-{n} -> aturan lolos {n}", r["ok"] and r.get("aturan", {}).get("lolos") == n
            and r["aturan"]["enabled"] == (n == 3), r.get("aturan"))
    d = buka()
    laporan = {}
    sisa = muat_ulang.pakai_aturan(laporan, ide["pid"], muat_ulang.dialog_milik(ide["pid"]))
    cek("B4 Ctrl+O ke-4 ditutup otomatis oleh aturan", not sisa and laporan.get("aturan_dipakai", [{}])[0].get("berhasil"),
        laporan.get("aturan_dipakai"))
    cek("B5 tidak ada dialog tersisa", not muat_ulang.dialog_milik(ide["pid"]))


if __name__ == "__main__":
    try:
        bagian_a()
        if "--nyata" in sys.argv:
            bagian_b()
    finally:
        print("file aturan uji:", SEMENTARA, "(sementara; file repo tidak disentuh)")
    print(f"\n{sum(hasil)}/{len(hasil)} lulus")
