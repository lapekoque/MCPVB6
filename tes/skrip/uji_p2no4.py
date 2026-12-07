"""Uji P2-4: vb6_rollback lewat server MCP sungguhan (stdio).

Tidak butuh VB6 maupun broker. Semua pada SALINAN FormTes.frm di tes\\proyek_vb6\\_uji_p2no4\\.
Folder uji, backup uji, dan jurnal dikembalikan seperti semula; file project asli dicek hash.
"""
import asyncio, hashlib, json, shutil, subprocess
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PYTHON = r"C:\MCPVB6\.venv\Scripts\python.exe"
PROYEK = Path(r"C:\MCPVB6\tes\proyek_vb6")
UJI = PROYEK / "_uji_p2no4"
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


def pegang_kunci_di_latar():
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
            cek("1 tool terdaftar", "vb6_rollback" in {t.name for t in (await s.list_tools()).tools})

            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)

            async def rollback(jalur=FORM):
                return await t("vb6_rollback", path=str(jalur))

            async def edit(lama, baru, jalur=FORM):
                return await t("vb6_edit_file", path=str(jalur), old_string=lama, new_string=baru)

            asli = FORM.read_bytes()
            r = await rollback()
            cek("2 tanpa tulisan MCP ditolak", not r["ok"] and "tidak ada tulisan" in r["galat"], r)

            await t("vb6_read_file", path=str(FORM))
            await edit('"&Tes"', '"&Tés"')
            sesudah_a = FORM.read_bytes()
            await edit("Private Sub cmdTes_Click()", "Private Sub cmdTes_Click()\n    ' B")
            r = await rollback()
            cek("3 rollback 1: kembali ke sesudah edit A", r["ok"] and FORM.read_bytes() == sesudah_a
                and r["hasil"]["masih_bisa_mundur"] is True, r)
            r = await rollback()
            cek("4 rollback 2: kembali ke asli (mundur, bukan bolak-balik)", r["ok"] and FORM.read_bytes() == asli
                and r["hasil"]["masih_bisa_mundur"] is False, r)
            r = await rollback()
            cek("5 rollback 3: tidak ada lagi", not r["ok"] and FORM.read_bytes() == asli, r)
            r = await edit('"&Tes"', '"&Tés"')
            cek("6 setelah rollback wajib baca ulang", not r["ok"] and "belum dibaca" in r["galat"], r)

            entri = [json.loads(b) for b in JURNAL.read_text(encoding="utf-8").splitlines()]
            rb = [e for e in entri if e["tool"] == "vb6_rollback" and e["file"] == "_uji_p2no4\\FormUji.frm"]
            cek("7 jurnal mencatat rollback + id yang dibatalkan", len(rb) == 2 and all(e.get("membatalkan") for e in rb)
                and all((PROYEK / e["backup"]).is_file() for e in rb), rb)

            # diubah orang lain setelah MCP menulis -> tidak dikembalikan (C2)
            await t("vb6_read_file", path=str(FORM))
            await edit('"&Tes"', '"&Tés"')
            FORM.write_bytes(FORM.read_bytes() + b"' ketikan programmer\r\n")
            sebelum = FORM.read_bytes()
            r = await rollback()
            cek("8 file diubah sesudah MCP: ditolak, ketikan tetap ada", not r["ok"] and "C2" in r["galat"]
                and FORM.read_bytes() == sebelum, r)
            print("      pesan:", r.get("galat"))

            # backup hilang
            FORM.write_bytes(asli)
            await t("vb6_read_file", path=str(FORM))
            r = await edit('"&Tes"', '"&Tés"')
            (PROYEK / r["hasil"]["backup"]).unlink()
            r = await rollback()
            cek("9 backup hilang: ditolak", not r["ok"] and "sudah tidak ada" in r["galat"], r)

            # kunci dipegang sesi lain
            FORM.write_bytes(asli)
            await t("vb6_read_file", path=str(FORM))
            await edit('"&Tes"', '"&Tés"')
            sebelum = FORM.read_bytes()
            proses = pegang_kunci_di_latar()
            try:
                r = await rollback()
                cek("10 terkunci sesi lain: ditolak", not r["ok"] and "dikunci" in r["galat"]
                    and FORM.read_bytes() == sebelum, r)
            finally:
                proses.wait(timeout=15)
            r = await rollback()
            cek("11 setelah kunci lepas: rollback jalan", r["ok"] and FORM.read_bytes() == asli, r)

            # file baru buatan MCP
            baru = UJI / "ModulBaru.bas"
            await t("vb6_write_file", path=str(baru), content='Attribute VB_Name = "ModulBaru"\n')
            await edit('"ModulBaru"', '"ModulBaru2"', jalur=baru)
            r1 = await rollback(baru)
            isi1 = baru.read_bytes() if baru.exists() else None
            r2 = await rollback(baru)
            cek("12 file baru: rollback 1 kembali ke isi buatan, rollback 2 menghapus",
                r1["ok"] and isi1 == b'Attribute VB_Name = "ModulBaru"\r\n' and r2["ok"] and not baru.exists()
                and "dihapus" in r2["hasil"]["tindakan"], (r1, r2))
            r = await rollback(baru)
            cek("13 file terhapus: tidak ada lagi yang dibatalkan", not r["ok"], r)

            r = await t("vb6_rollback", path=r"C:\MCPVB6\CLAUDE.md")
            cek("14 di luar folder terdaftar ditolak", not r["ok"] and "terdaftar" in r["galat"], r)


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
        shutil.rmtree(FOLDER_BACKUP / "_uji_p2no4", ignore_errors=True)
        if jurnal_lama is not None:
            JURNAL.write_bytes(jurnal_lama)
        elif JURNAL.exists():
            JURNAL.unlink()
        if not ada_backup and FOLDER_BACKUP.exists() and not any(FOLDER_BACKUP.iterdir()):
            FOLDER_BACKUP.rmdir()
    cek("15 file project tidak berubah", hash_folder() == sebelum)
    cek("16 sisa uji dibersihkan", not UJI.exists() and FOLDER_BACKUP.exists() == ada_backup
        and not (PROYEK / ".mcp_vb6.lock").exists())
    print("\nSEMUA LULUS" if not gagal else f"\nGAGAL: {gagal}")


if __name__ == "__main__":
    main()
