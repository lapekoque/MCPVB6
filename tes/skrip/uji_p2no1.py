"""Uji P2-1: io_vb6 byte-aman + tool vb6_read_file / vb6_check_encoding lewat server MCP (stdio).

Tidak butuh VB6 maupun broker. File uji sementara dibuat di tes\\proyek_vb6\\_uji_p2no1\\
(folder terdaftar) lalu dihapus di akhir. File project asli hanya dibaca; hash-nya dicek
sebelum = sesudah.
"""
import asyncio, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")
from vb6_mcp.core import io_vb6  # noqa: E402

from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402

PROYEK = Path(r"C:\MCPVB6\tes\proyek_vb6")
UJI = PROYEK / "_uji_p2no1"
JUNCTION = UJI / "keluar"
gagal = []


def cek(nama, kondisi, info=""):
    print(("LULUS " if kondisi else "GAGAL ") + nama, info if not kondisi else "")
    if not kondisi:
        gagal.append(nama)


def hash_folder():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in PROYEK.iterdir() if p.is_file()}


def uji_modul():
    semua = bytes(range(256))
    teks = io_vb6.dekode(semua)
    cek("1 dekode->enkode 256 byte persis", io_vb6.enkode(teks) == semua)
    cek("2 byte tak terdefinisi jadi U+00xx", all(chr(b) in teks for b in io_vb6.BYTE_TAK_TERDEFINISI))
    try:
        io_vb6.enkode("emoji \U0001F600")
        cek("3 huruf di luar cp1252 ditolak", False)
    except UnicodeEncodeError:
        cek("3 huruf di luar cp1252 ditolak", True)
    baris = io_vb6.pecah_baris("a\r\nb\nc\rd")
    cek("4 pecah_baris menjaga akhir baris", baris == [("a", "\r\n"), ("b", "\n"), ("c", "\r"), ("d", "")], baris)


def siapkan_file_uji():
    UJI.mkdir(exist_ok=True)
    (UJI / "Baik.bas").write_bytes(b'Attribute VB_Name = "Baik"\r\nConst T = "Caf\xe9 \xb0 \xb1 \x92"\r\n')
    (UJI / "Campur.bas").write_bytes(b'Attribute VB_Name = "Campur"\r\nDim a\nDim b\r\n')
    (UJI / "Utf8.bas").write_bytes("Attribute VB_Name = \"Utf8\"\r\nConst T = \"Café\"\r\n".encode("utf-8"))
    (UJI / "Bom.bas").write_bytes(b"\xef\xbb\xbfAttribute VB_Name = \"Bom\"\r\n")
    (UJI / "Aneh.bas").write_bytes(b'Attribute VB_Name = "Aneh"\r\nConst T = "\x81\x8d\x8f\x90\x9d"\r\n')
    (UJI / "Form1.frx").write_bytes(b"\x00\x01\x02biner")
    (UJI / "catatan.txt").write_bytes(b"bukan vb6\r\n")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(JUNCTION), r"C:\MCPVB6\docs"],
                   check=True, capture_output=True)


async def uji_tool():
    param = StdioServerParameters(command=r"C:\MCPVB6\.venv\Scripts\python.exe", args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()
            nama_tool = {t.name for t in (await s.list_tools()).tools}
            cek("5 tool terdaftar", {"vb6_read_file", "vb6_check_encoding"} <= nama_tool)

            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)

            r = await t("vb6_read_file", path=str(PROYEK / "FormTes.frm"))
            h = r.get("hasil", {})
            asli = hashlib.sha256((PROYEK / "FormTes.frm").read_bytes()).hexdigest()
            cek("6 baca FormTes.frm", r["ok"] and h["hash_sha256"] == asli
                and h["isi"].lstrip().startswith("1\tVERSION 5.00"), r)
            cek("7 FormTes.frm encoding baik", h.get("encoding", {}).get("status") == "baik", h.get("encoding"))

            r = await t("vb6_read_file", path=str(PROYEK / "FormTes.frm"), offset=3, limit=2)
            h = r["hasil"]
            cek("8 offset/limit", h["baris_ditampilkan"] == [3, 4] and h["baris_berikutnya"] == 5
                and len(h["isi"].split("\n")) == 2, h)

            r = await t("vb6_read_file", path=str(UJI / "Baik.bas"))
            cek("9 huruf cp1252 terbaca benar", "Café ° ± ’" in r["hasil"]["isi"], r)
            r = await t("vb6_read_file", path=str(UJI / "Aneh.bas"))
            cek("10 byte tak terdefinisi terbaca (U+0081..)", "\x81\x8d\x8f\x90\x9d" in r["hasil"]["isi"], r)

            tolak = {
                "11 .frx ditolak": str(UJI / "Form1.frx"),
                "12 .txt ditolak": str(UJI / "catatan.txt"),
                "13 di luar folder terdaftar": r"C:\MCPVB6\src\vb6_mcp\server.py",
                "14 ..\\ keluar folder": str(PROYEK / ".." / ".." / "CLAUDE.md"),
                "15 junction keluar folder": str(JUNCTION / "RANCANGAN_P2.md"),
                "16 jalur relatif": "tes\\proyek_vb6\\FormTes.frm",
                "17 aliran NTFS": str(PROYEK / "FormTes.frm") + ":aliran",
                "18 file tidak ada": str(PROYEK / "TidakAda.frm"),
                "19 SystemAdministration belum terdaftar": r"D:\RunningSource\Aplikasi System Administration\x.frm",
            }
            for nama, jalur in tolak.items():
                r = await t("vb6_read_file", path=jalur)
                cek(nama, r["ok"] is False and r.get("galat"), r)
                print("      galat:", r.get("galat"))

            async def status(nama_file):
                return (await t("vb6_check_encoding", path=str(UJI / nama_file)))["hasil"]

            cek("20 Baik.bas baik", (await status("Baik.bas"))["status"] == "baik")
            c = await status("Campur.bas")
            cek("21 Campur.bas LF terdeteksi", c["status"] == "perlu_dicek" and c["akhir_baris"]["lf"] == 1
                and c["baris_bukan_crlf_contoh"] == [2], c)
            cek("22 Utf8.bas dugaan UTF-8", (await status("Utf8.bas"))["dugaan_utf8"] is True)
            cek("23 Bom.bas BOM", (await status("Bom.bas"))["bom_utf8"] is True)
            a = await status("Aneh.bas")
            cek("24 Aneh.bas 5 byte tak terdefinisi", len(a["byte_tak_terdefinisi"]) == 5, a)

            r = await t("vb6_check_encoding", path=str(PROYEK))
            h = r["hasil"]
            nama = {f["file"] for f in h["file"]}
            cek("25 cek folder: file project + uji, tanpa .frx/.txt/junction",
                {"FormTes.frm", "ProyekTes.vbp", "ProyekTes.vbw"} <= nama and not any(".frx" in n or ".txt" in n
                                                                                      or "keluar" in n for n in nama), nama)
            asli_proyek = [f for f in h["file"] if not f["file"].startswith("_uji")]
            cek("26 file ProyekTes semuanya baik", all(f["status"] == "baik" for f in asli_proyek), asli_proyek)


def main():
    sebelum = hash_folder()
    uji_modul()
    try:
        siapkan_file_uji()
        asyncio.run(uji_tool())
    finally:
        if JUNCTION.exists():
            os.rmdir(JUNCTION)  # hanya junction-nya, isi docs tidak tersentuh
        shutil.rmtree(UJI, ignore_errors=True)
    cek("27 file project tidak berubah", hash_folder() == sebelum)
    cek("28 folder uji dibersihkan", not UJI.exists())
    print("\nSEMUA LULUS" if not gagal else f"\nGAGAL: {gagal}")


if __name__ == "__main__":
    main()
