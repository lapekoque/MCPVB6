"""Uji P2-3: vb6_edit_file + vb6_write_file lewat server MCP sungguhan (stdio).

Tidak butuh VB6 maupun broker. Semua penulisan dilakukan pada SALINAN FormTes.frm di
tes\\proyek_vb6\\_uji_p2no3\\ (bukan file yang dimuat IDE). Folder uji, backup uji, dan baris
jurnal uji dibersihkan di akhir; file project asli dicek hash sebelum = sesudah.
"""
import asyncio, hashlib, json, os, shutil, stat, subprocess, sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PYTHON = r"C:\MCPVB6\.venv\Scripts\python.exe"
PROYEK = Path(r"C:\MCPVB6\tes\proyek_vb6")
UJI = PROYEK / "_uji_p2no3"
FOLDER_BACKUP = PROYEK / ".backup_mcp"
JURNAL = FOLDER_BACKUP / "jurnal.jsonl"
FORM = UJI / "FormUji.frm"
gagal = []


def cek(nama, kondisi, info=""):
    print(("LULUS " if kondisi else "GAGAL ") + nama, info if not kondisi else "")
    if not kondisi:
        gagal.append(nama)


def hash_folder():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in PROYEK.iterdir() if p.is_file()}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pegang_kunci_di_latar():
    """Proses lain memegang kunci project 8 detik (meniru sesi AI lain yang sedang menulis)."""
    kode = ("import sys, time; sys.path.insert(0, r'C:\\MCPVB6\\src'); from vb6_mcp.core import penjaga\n"
            "with penjaga.kunci(r'C:\\MCPVB6\\tes\\proyek_vb6', 'sesi_lain'):\n"
            "    print('PEGANG', flush=True); time.sleep(8)\n")
    proses = subprocess.Popen([PYTHON, "-c", kode], stdout=subprocess.PIPE, text=True)
    proses.stdout.readline()
    return proses


async def uji():
    param = StdioServerParameters(command=PYTHON, args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()
            nama_tool = {t.name for t in (await s.list_tools()).tools}
            cek("1 tool terdaftar", {"vb6_edit_file", "vb6_write_file"} <= nama_tool)

            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)

            async def edit(lama, baru, **lain):
                return await t("vb6_edit_file", path=str(FORM), old_string=lama, new_string=baru, **lain)

            asli = FORM.read_bytes()
            r = await edit('Caption         =   "&Tes"', 'Caption         =   "&Tés"')
            cek("2 edit tanpa baca ditolak", not r["ok"] and "belum dibaca" in r["galat"], r)

            await t("vb6_read_file", path=str(FORM))
            r = await edit('Caption         =   "&Tes"', 'Caption         =   "&Tés"')
            h = r.get("hasil", {})
            sekarang = FORM.read_bytes()
            harapan = asli.replace(b'Caption         =   "&Tes"', b'Caption         =   "&T\xe9s"', 1)
            cek("3 edit berhasil, byte persis (é = 0xE9, sisa file sama)", r["ok"] and sekarang == harapan, r)
            cek("4 hash & backup sesuai", h.get("hash_sebelum") == sha(asli) and h.get("hash_sesudah") == sha(sekarang)
                and (PROYEK / h.get("backup", "")).read_bytes() == asli, h)
            jurnal = [json.loads(b) for b in JURNAL.read_text(encoding="utf-8").splitlines()]
            terakhir = jurnal[-1]
            cek("5 jurnal mencatat tulisan", terakhir["file"] == "_uji_p2no3\\FormUji.frm"
                and terakhir["hash_sesudah"] == sha(sekarang) and terakhir["tool"] == "vb6_edit_file", terakhir)
            cek("6 tidak ada kunci/temp tertinggal", not (PROYEK / ".mcp_vb6.lock").exists()
                and not list(UJI.glob(".~mcp_*")))
            print("      baris diganti:", h.get("baris"), "| catatan_ide ada:", bool(h.get("catatan_ide")))

            r = await edit('"&Tés"', '"&Tes"')
            cek("7 edit kedua tanpa baca ulang (hash diperbarui)", r["ok"] and FORM.read_bytes() == asli, r)

            r = await edit("Private Sub cmdTes_Click()", "Private Sub cmdTes_Click()\n    ' baris dari MCP")
            cek("8 teks baru ber-LF ditulis CRLF", r["ok"] and b"cmdTes_Click()\r\n    ' baris dari MCP\r\n"
                in FORM.read_bytes() and b"\n" not in FORM.read_bytes().replace(b"\r\n", b""), r)

            r = await edit("TIDAK ADA DI FILE", "x")
            cek("9 old_string tidak ada ditolak", not r["ok"] and "tidak ditemukan" in r["galat"], r)
            r = await edit("End Sub", "End Sub ")
            cek("10 old_string ganda ditolak", not r["ok"] and "kali" in r["galat"], r)
            sebelum = FORM.read_bytes()
            r = await edit("' baris dari MCP", "' huruf \U0001F600")
            cek("11 huruf di luar cp1252 ditolak, file utuh", not r["ok"] and "cp1252" in r["galat"]
                and FORM.read_bytes() == sebelum, r)

            # file diubah dari luar setelah dibaca -> ditolak (C1)
            FORM.write_bytes(FORM.read_bytes() + b"' diubah programmer\r\n")
            r = await edit("' baris dari MCP", "' diubah MCP")
            cek("12 file berubah sejak dibaca ditolak", not r["ok"] and "berubah sejak" in r["galat"], r)

            # kunci dipegang proses lain -> ditolak
            await t("vb6_read_file", path=str(FORM))
            proses = pegang_kunci_di_latar()
            try:
                sebelum = FORM.read_bytes()
                r = await edit("' baris dari MCP", "' diubah MCP")
                cek("13 project terkunci sesi lain ditolak", not r["ok"] and "dikunci" in r["galat"]
                    and FORM.read_bytes() == sebelum, r)
            finally:
                proses.wait(timeout=15)

            # hanya-baca
            os.chmod(FORM, stat.S_IREAD)
            try:
                r = await edit("' baris dari MCP", "' diubah MCP")
                cek("14 file hanya-baca ditolak", not r["ok"] and "hanya-baca" in r["galat"], r)
            finally:
                os.chmod(FORM, stat.S_IREAD | stat.S_IWRITE)

            r = await edit("' baris dari MCP", "' diubah MCP", replace_all=True)
            cek("15 replace_all berjalan", r["ok"] and r["hasil"]["jumlah_diganti"] == 1, r)

            # file LF dari luar -> ditulis CRLF seluruhnya dan dilaporkan
            campur = UJI / "Campur.bas"
            campur.write_bytes(b'Attribute VB_Name = "Campur"\r\nDim a\nDim b\r\n')
            await t("vb6_read_file", path=str(campur))
            r = await edit_file(t, campur, "Dim b", "Dim c")
            cek("16 file campur dinormalisasi CRLF + dilaporkan", r["ok"] and r["hasil"]["akhir_baris_dijadikan_crlf"] == 1
                and campur.read_bytes() == b'Attribute VB_Name = "Campur"\r\nDim a\r\nDim c\r\n', r)

            utf8 = UJI / "Utf8.bas"
            utf8.write_bytes('Attribute VB_Name = "Utf8"\r\nConst T = "Café"\r\n'.encode("utf-8"))
            await t("vb6_read_file", path=str(utf8))
            r = await edit_file(t, utf8, "Const T", "Const U")
            cek("17 file UTF-8 ditolak", not r["ok"] and "UTF-8" in r["galat"], r)

            # vb6_write_file
            baru = UJI / "ModulBaru.bas"
            r = await t("vb6_write_file", path=str(baru), content='Attribute VB_Name = "ModulBaru"\nConst S = "°C ±"\n')
            cek("18 write_file membuat file baru cp1252 + CRLF", r["ok"] and baru.read_bytes()
                == b'Attribute VB_Name = "ModulBaru"\r\nConst S = "\xb0C \xb1"\r\n', r)
            r = await t("vb6_write_file", path=str(baru), content="x")
            cek("19 write_file ke file yang ada ditolak", not r["ok"] and "sudah ada" in r["galat"], r)
            r = await edit_file(t, baru, "Const S", "Const T")
            cek("20 file buatan MCP langsung bisa diedit", r["ok"], r)
            for nomor, jalur in (("21 .frx", UJI / "Baru.frx"), ("22 .txt", UJI / "Baru.txt"),
                                 ("23 luar folder", Path(r"C:\MCPVB6\docs\Baru.bas")),
                                 ("24 folder tidak ada", UJI / "sub" / "Baru.bas")):
                r = await t("vb6_write_file", path=str(jalur), content="x")
                cek(f"{nomor} ditolak", not r["ok"] and not jalur.exists(), r)
            r = await t("vb6_edit_file", path=str(PROYEK.parent / "skrip" / "uji_mcp.py"), old_string="a", new_string="b")
            cek("25 edit di luar folder terdaftar ditolak", not r["ok"], r)


async def edit_file(t, jalur, lama, baru):
    return await t("vb6_edit_file", path=str(jalur), old_string=lama, new_string=baru)


def main():
    sebelum = hash_folder()
    ada_backup = FOLDER_BACKUP.exists()
    jurnal_lama = JURNAL.read_bytes() if JURNAL.exists() else None
    UJI.mkdir(exist_ok=True)
    shutil.copy2(PROYEK / "FormTes.frm", FORM)
    try:
        asyncio.run(uji())
    finally:
        shutil.rmtree(UJI, ignore_errors=True)
        shutil.rmtree(FOLDER_BACKUP / "_uji_p2no3", ignore_errors=True)
        if jurnal_lama is not None:
            JURNAL.write_bytes(jurnal_lama)
        elif JURNAL.exists():
            JURNAL.unlink()
        if not ada_backup and FOLDER_BACKUP.exists() and not any(FOLDER_BACKUP.iterdir()):
            FOLDER_BACKUP.rmdir()
    cek("26 file project tidak berubah", hash_folder() == sebelum)
    cek("27 sisa uji dibersihkan", not UJI.exists() and FOLDER_BACKUP.exists() == ada_backup
        and not (PROYEK / ".mcp_vb6.lock").exists())
    print("\nSEMUA LULUS" if not gagal else f"\nGAGAL: {gagal}")


if __name__ == "__main__":
    main()
