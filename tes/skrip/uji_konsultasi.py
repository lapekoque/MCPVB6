"""Uji Kotak Konsultasi (12-12-2026).

A (tanpa broker, tanpa layar):  python uji_konsultasi.py
B (--nyata, broker TERPASANG ULANG): satu pertanyaan uji ke C:\\MCPVB6 lewat broker; PROGRAMMER menjawab di jendela
   (pilih 1 + catatan apa saja, atau Nanti). Skrip menunggu sampai 120 dtk.
"""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")

from vb6_mcp import server  # noqa: E402
from vb6_mcp.broker import server_broker  # noqa: E402
from vb6_mcp.core import interaksi, kotak_konsultasi as k  # noqa: E402
from vb6_mcp.tools import konsultasi  # noqa: E402

hasil = []


def cek(nama, syarat, info=""):
    hasil.append(bool(syarat))
    print(("LULUS " if syarat else "GAGAL ") + nama + (f"  [{info}]" if info != "" else ""), flush=True)


def gagal_nilai(fungsi):
    try:
        fungsi()
        return None
    except ValueError as g:
        return str(g)


def bagian_a():
    k.TAMPILKAN = False
    nama_tool = {t.name for t in server.server._tool_manager.list_tools()}
    cek("A1 tool ask_programmer & consult_status terdaftar (>=25 tool)",
        {"ask_programmer", "consult_status"} <= nama_tool and len(nama_tool) >= 25, len(nama_tool))
    t = k.tampak_identitas_pasien
    cek("A2 pengaman identitas: NIK/No RM/BPJS/telepon ditolak, harga & teks biasa lolos",
        t("NIK 3201234567890123") and t("No RM: 123456") and t("no. bpjs 0001234567890") and t("hp 0812-3456-7890")
        and not t("harga 1.500.000 per paket") and not t("tabel Barang kolom KdBarang") and not t("KdPaket 001"))
    sa = r"D:\RunningSource\Aplikasi System Administration\frmKonfigurasiPaket.frm"
    berkas, label, rel = k.tujuan_catatan(sa)
    cek("A3 catatan project terdaftar -> <project>\\.mcp_vb6\\KONSULTASI.md",
        str(berkas).lower().endswith(r"aplikasi system administration\.mcp_vb6\konsultasi.md")
        and rel == "frmKonfigurasiPaket.frm", (berkas, label, rel))
    b2, l2, _ = k.tujuan_catatan(r"C:\MCPVB6")
    cek("A4 konsultasi tentang MCP -> C:\\MCPVB6\\docs\\KONSULTASI.md",
        str(b2).lower() == r"c:\mcpvb6\docs\konsultasi.md" and l2 == "MCP-VB6", b2)
    cek("A5 folder lain ditolak", gagal_nilai(lambda: k.tujuan_catatan(r"C:\Windows\win.ini")) is not None)

    tmp = Path(tempfile.mkdtemp()) / "KONSULTASI.md"
    tanya = lambda *a: k.tanya(tmp, "Uji", "Form.frm", "uji", *a)  # noqa: E731
    cek("A6 isi tidak sah ditolak (kosong, >6 pilihan, saran salah, identitas pasien)",
        all(gagal_nilai(f) for f in (lambda: tanya("", [], None), lambda: tanya("x", list("abcdefg"), None),
                                     lambda: tanya("x", ["a"], 2), lambda: tanya("NIK 3201234567890123?", [], None))))
    id1 = tanya("Daftar obat dari tabel apa?", ["Barang", "Lain"], 1)
    s = k.ambil(id1)
    cek("A7 pertanyaan masuk antrean: menunggu, posisi 1", s["status"] == "menunggu" and s["posisi_antrean"] == 1, s)
    k._semua[id1]["tampil_sejak"] = time.monotonic()
    cek("A8 jawaban < 1,5 dtk ditolak (bukan manusia)", "Terlalu cepat" in (k._jawab(id1, 1, "") or ""))
    k._semua[id1]["tampil_sejak"] = time.monotonic() - 3
    cek("A9 tanpa pilihan & tanpa catatan ditolak", "Pilih" in (k._jawab(id1, None, "") or ""))
    cek("A10 catatan berisi identitas pasien ditolak", "identitas" in (k._jawab(id1, 1, "pasien NIK 3201234567890123") or ""))
    cek("A11 jawaban sah diterima", k._jawab(id1, 1, "pakai V_Barang") is None and k.ambil(id1)["status"] == "dijawab")
    j = k.ambil(id1)["jawaban"]
    cek("A12 jawaban berisi nomor, teks pilihan, catatan", j == {"pilihan": 1, "pilihan_teks": "Barang",
                                                               "catatan": "pakai V_Barang", "hanya_uji": False}, j)
    id2 = tanya("Pertanyaan kedua tanpa pilihan", [], None)
    k._semua[id2]["tampil_sejak"] = time.monotonic() - 3
    cek("A13 Nanti diterima tanpa syarat", k._jawab(id2, None, "", nanti=True) is None
        and k.ambil(id2)["status"] == "nanti" and k._antrean == [])
    isi = tmp.read_text(encoding="utf-8")
    cek("A14 KONSULTASI.md: judul + 2 entri + saran AI + jawaban + Nanti",
        isi.startswith("# Konsultasi AI") and isi.count("## ") == 2 and "*(saran AI)*" in isi
        and "1. Barang" in isi and "pakai V_Barang" in isi and "**Nanti**" in isi)
    cek("A15 jawaban kedua kalinya ditolak", k._jawab(id1, 2, "ganti") is not None)

    id3 = tanya("Pertanyaan uji centang", ["a", "b"], None)
    k._semua[id3]["tampil_sejak"] = time.monotonic() - 3
    ok3 = k._jawab(id3, 2, "", uji=True) is None
    r3 = konsultasi._ringkas(k.ambil(id3))
    isi = tmp.read_text(encoding="utf-8")
    cek("A15b centang 'hanya uji': tercatat UJI di KONSULTASI.md + tool memberi tahu AI bukan keputusan",
        ok3 and r3.get("hanya_uji") and "BUKAN keputusan" in r3["pesan"] and isi.count("**HANYA UJI**") == 1
        and k.ambil(id1)["jawaban"]["hanya_uji"] is False, r3)
    cek("A16 broker: operasi terdaftar di allowlist",
        {"tanya_programmer", "status_konsultasi"} <= set(server_broker.DAFTAR_OPERASI))
    try:
        server_broker.operasi_tanya_programmer({"path": r"C:\Windows", "pertanyaan": "x"}, {})
        cek("A17 broker: galat sampai ke AI sebagai AksiDitolak (bukan 'argumen salah')", False)
    except interaksi.AksiDitolak as g:
        cek("A17 broker: galat sampai ke AI sebagai AksiDitolak (bukan 'argumen salah')", "folder" in str(g), g)
    r = konsultasi.ask_programmer(r"C:\MCPVB6", "No RM 12345678 kenapa?")
    cek("A18 tool menolak identitas pasien sebelum dikirim ke broker", not r["ok"] and "identitas" in r["galat"])


def bagian_b():
    r = konsultasi.ask_programmer(r"C:\MCPVB6", "UJI Kotak Konsultasi: jendela ini tampil tanpa merebut fokus? "
                                  "(jawaban dicatat di docs\\KONSULTASI.md)",
                                  ["Ya, tampil dan fokus saya tidak pindah", "Tidak / ada masalah (tulis di catatan)"],
                                  1, "uji_konsultasi.py", batas_detik=2)
    cek("B1 pertanyaan diterima broker", r.get("ok") and r["hasil"]["status"] in ("menunggu", "dijawab"), r)
    if not r.get("ok"):
        return
    id_k, akhir = r["hasil"]["id"], time.monotonic() + 120
    while time.monotonic() < akhir:
        s = konsultasi.consult_status(id_k, 9)
        if s["ok"] and s["hasil"]["status"] != "menunggu":
            break
    cek("B2 dijawab/ditunda programmer dalam 120 dtk", s["ok"] and s["hasil"]["status"] in ("dijawab", "nanti"), s)
    catatan = Path(r"C:\MCPVB6\docs\KONSULTASI.md")
    cek("B3 tercatat di docs\\KONSULTASI.md", catatan.exists() and id_k in catatan.read_text(encoding="utf-8"))


if __name__ == "__main__":
    bagian_a()
    if "--nyata" in sys.argv:
        bagian_b()
    print(f"\n{sum(hasil)}/{len(hasil)} lulus")
