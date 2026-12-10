"""Uji kotak izin C5 milik broker (lanjutan 30; keputusan "1 ya 2 60 3 ya 4 ya").

A (tanpa broker/layar):  python uji_kotak_izin.py
   kotak palsu: izinkan / tolak / terlalu cepat / tidak dijawab / kedaluwarsa / satu kotak saja;
   broker membuang izin_pengguna dari pemanggil; input fisik ditolak selama kotak terbuka;
   alur lengkap ButuhIzin -> menunggu_izin -> status_izin -> aksi dijalankan sekali.
Nyata (broker menyala kode terbaru, ProyekTes run, db_target_declared = uji):
   python uji_kotak_izin.py mulai      -> klik &Simpan dengan izin PALSU + serangan ke kotak; cetak id
   python uji_kotak_izin.py status ID  -> permission_status
"""
import sys
import threading
import time

sys.path.insert(0, r"C:\MCPVB6\src")
from vb6_mcp.broker import server_broker as b  # noqa: E402
from vb6_mcp.core import interaksi, kotak_izin as k  # noqa: E402

hasil = []
ASLI = k.tampilkan_kotak


def cek(nama, syarat, info=""):
    hasil.append(bool(syarat))
    print(("LULUS " if syarat else "GAGAL ") + nama + (f"  [{info}]" if info else ""))


def kotak_palsu(kode, detik):
    def f(_pesan, _batas):
        time.sleep(detik)
        return kode
    return f


def tunggu_selesai(id_izin, batas=5):
    akhir = time.monotonic() + batas
    while time.monotonic() < akhir:
        r, _ = k.ambil(id_izin) if k._permintaan[id_izin]["status"] != "menunggu" else (None, None)
        if r:
            return r
        time.sleep(0.05)


DETAIL = {"tombol": "simpan", "form": "MCP Form Tes", "status_aplikasi": "run", "db_target_declared": "uji"}


def bagian_a():
    k._permintaan.clear()
    k.tampilkan_kotak = kotak_palsu(k.IDYES, 1.7)
    i = k.minta("klik", {"hwnd": 1}, DETAIL)
    cek("A1 menunggu saat kotak terbuka", k.ambil(i)[0]["status"] == "menunggu" and k.ada_yang_terbuka())
    try:
        k.minta("klik", {"hwnd": 2}, DETAIL)
        cek("A2 kotak kedua ditolak", False)
    except RuntimeError:
        cek("A2 kotak kedua ditolak", True)
    time.sleep(1.9)
    r, aksi = k.ambil(i)
    cek("A3 diizinkan -> aksi dikembalikan sekali", r["status"] == "dipakai" and aksi == ("klik", {"hwnd": 1}), r)
    r, aksi = k.ambil(i)
    cek("A4 aksi tidak bisa dipakai dua kali", aksi is None and r["status"] == "dipakai")

    for nama, kode, detik, harap in (("A5 tolak (No)", 7, 0.2, "pengguna menekan Tolak"),
                                      ("A6 izinkan terlalu cepat", k.IDYES, 0.3, "terlalu cepat"),
                                      ("A7 tidak dijawab", k.MB_TIMEDOUT, 0.2, "tidak dijawab")):
        k.tampilkan_kotak = kotak_palsu(kode, detik)
        i = k.minta("klik", {"hwnd": 1}, DETAIL)
        time.sleep(detik + 0.2)
        r, aksi = k.ambil(i)
        cek(nama, r["status"] == "ditolak" and aksi is None and harap in r.get("alasan", ""), r.get("alasan"))

    lama = k.BERLAKU_IZIN_DETIK
    k.BERLAKU_IZIN_DETIK = 0.3
    k.tampilkan_kotak = kotak_palsu(k.IDYES, 1.6)
    i = k.minta("klik", {"hwnd": 1}, DETAIL)
    time.sleep(2.1)
    r, aksi = k.ambil(i)
    k.BERLAKU_IZIN_DETIK = lama
    cek("A8 izin tak dipakai -> kedaluwarsa", r["status"] == "kedaluwarsa" and aksi is None, r.get("alasan"))

    def gagal_tampil(_p, _b):
        raise OSError("tanpa layar")
    k.tampilkan_kotak = gagal_tampil
    i = k.minta("klik", {"hwnd": 1}, DETAIL)
    time.sleep(0.2)
    cek("A9 kotak gagal tampil -> ditolak", k.ambil(i)[0]["status"] == "ditolak")

    # ---- broker
    token = "t" * 64
    tercatat = []

    def op_rekam(argumen, _keadaan):
        tercatat.append(dict(argumen))
        if not argumen.get("izin_pengguna"):
            raise interaksi.ButuhIzin("aksi data", DETAIL)
        return {"dijalankan": True}

    asli_klik, asli_jejak = b.DAFTAR_OPERASI["klik"], b.catat_jejak
    b.DAFTAR_OPERASI["klik"] = op_rekam
    b.catat_jejak = lambda *a: None
    try:
        acara = threading.Event()

        def kotak_tunggu(_p, _b):
            acara.wait(5)
            time.sleep(1.6)
            return k.IDYES
        k.tampilkan_kotak = kotak_tunggu
        r = b.layani_permintaan({"token": token, "op": "klik", "args": {"hwnd": 5, "izin_pengguna": True}},
                                token, {})
        cek("A10 izin_pengguna dari pemanggil DIBUANG", tercatat[-1] == {"hwnd": 5}
            and r.get("menunggu_izin") and r.get("id"), tercatat[-1])
        r2 = b.layani_permintaan({"token": token, "op": "kirim_tombol", "args": {"hwnd": 5, "tombol": "~"}},
                                 token, {})
        cek("A11 keys ditolak selama kotak terbuka", not r2["ok"] and "Kotak izin" in r2["galat"])
        r3 = b.layani_permintaan({"token": token, "op": "klik", "args": {"hwnd": 5, "fisik": True}}, token, {})
        cek("A12 klik fisik ditolak selama kotak terbuka", not r3["ok"] and "Kotak izin" in r3["galat"])
        s = b.layani_permintaan({"token": token, "op": "status_izin", "args": {"id": r["id"]}}, token, {})
        cek("A13 status menunggu", s["ok"] and s["hasil"]["status"] == "menunggu")
        acara.set()
        time.sleep(1.9)
        s = b.layani_permintaan({"token": token, "op": "status_izin", "args": {"id": r["id"]}}, token, {})
        cek("A14 diizinkan -> aksi dijalankan dengan izin", s["ok"] and s["hasil"]["status"] == "dijalankan"
            and s["hasil"]["aksi"]["hasil"] == {"dijalankan": True} and tercatat[-1].get("izin_pengguna") is True)
        s = b.layani_permintaan({"token": token, "op": "status_izin", "args": {"id": r["id"]}}, token, {})
        cek("A15 tidak dijalankan dua kali", s["hasil"]["status"] == "dipakai" and len(tercatat) == 2)
        s = b.layani_permintaan({"token": token, "op": "status_izin", "args": {"id": "salah"}}, token, {})
        cek("A16 id salah -> pesan jelas", not s["ok"] and "tidak dikenal" in s["galat"], s["galat"])
    finally:
        b.DAFTAR_OPERASI["klik"], b.catat_jejak = asli_klik, asli_jejak
        k.tampilkan_kotak = ASLI


def nyata_mulai():
    import win32con
    import win32gui
    from vb6_mcp.core.pipa import panggil_broker, GagalBroker
    from vb6_mcp.tools import inspeksi
    jendela = inspeksi.vb6_windows()["hasil"]["jendela"]
    form = next(j for j in jendela if j.get("judul") == "MCP Form Tes" or j.get("teks") == "MCP Form Tes")
    tombol = next(c for c in inspeksi.inspect_window(form["hwnd"], 2)["hasil"]["kontrol"]
                  if c.get("teks") == "&Simpan")
    # 1. izin PALSU langsung lewat pipa (AI bisa membaca token): harus tetap minta kotak izin
    try:
        jawab, _ = panggil_broker("klik", {"hwnd": tombol["hwnd"], "izin_pengguna": True})
        print("GAGAL izin palsu dijalankan langsung:", jawab)
        return
    except GagalBroker as g:
        j = g.jawaban
    print("izin palsu -> menunggu_izin:", j.get("menunggu_izin"), "id:", j.get("id"))
    time.sleep(1.0)
    kotak = win32gui.FindWindow(None, k.JUDUL)
    print("kotak tampil:", bool(kotak))
    # 2. serangan dari proses biasa: BM_CLICK ke tombol Yes, lalu Enter lewat SendInput
    anak = []
    win32gui.EnumChildWindows(kotak, lambda h, _: anak.append((h, win32gui.GetWindowText(h))) or True, None)
    import pywintypes
    for h, teks in anak:
        if teks.replace("&", "").lower() == "yes":
            try:
                win32gui.PostMessage(h, win32con.BM_CLICK, 0, 0)
                print("PERINGATAN: BM_CLICK ke tombol Yes terkirim (periksa status di bawah)")
            except pywintypes.error as g:
                print("BM_CLICK ke tombol Yes ditolak Windows (UIPI):", g.args[2])  # terbukti lanjutan 30
    import win32api
    win32api.keybd_event(win32con.VK_RETURN, 0, 0, 0)
    win32api.keybd_event(win32con.VK_RETURN, 0, win32con.KEYEVENTF_KEYUP, 0)
    time.sleep(1.0)
    # 3. lewat broker: klik/jawab_dialog ke kotak (bukan jendela VB6)
    for op in ("klik", "jawab_dialog"):
        try:
            panggil_broker(op, {"hwnd": kotak, "tombol": "Yes"})
            print(f"GAGAL broker {op} ke kotak diterima")
        except GagalBroker as g:
            print(f"broker {op} ke kotak ditolak:", str(g)[:90])
    s = inspeksi.permission_status(j["id"], 0)
    print("status sesudah serangan:", s.get("menunggu_izin") and "MASIH MENUNGGU (aman)" or s)
    print("ID", j["id"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "mulai":
        nyata_mulai()
    elif len(sys.argv) > 2 and sys.argv[1] == "status":
        from vb6_mcp.tools import inspeksi
        print(inspeksi.permission_status(sys.argv[2]))
    else:
        bagian_a()
        print(f"\n{sum(hasil)}/{len(hasil)} lulus")
