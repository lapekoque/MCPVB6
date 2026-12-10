"""Uji P2-6: vb6_make lewat server MCP sungguhan (stdio) + broker + VB6.EXE /make sungguhan.

Syarat: broker menyala dengan kode terbaru (operasi buat_exe/status_buat).
Semua pada SALINAN project di tes\\proyek_vb6\\_uji_p2no6\\ (ProyekUji.vbp, tidak terbuka di IDE).
EXE ke C:\\MCPVB6\\uji\\ProyekUji\\. Sesudah uji: salinan, backup, jurnal, titik aman, dan folder uji
dikembalikan seperti semula; file project asli dicek hash.
"""
import asyncio, hashlib, json, shutil, subprocess
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PYTHON = r"C:\MCPVB6\.venv\Scripts\python.exe"
PROYEK = Path(r"C:\MCPVB6\tes\proyek_vb6")
UJI = PROYEK / "_uji_p2no6"
FOLDER_BACKUP = PROYEK / ".backup_mcp"
JURNAL = FOLDER_BACKUP / "jurnal.jsonl"
TITIK_AMAN = FOLDER_BACKUP / "make_aman.json"
KELUARAN = Path(r"C:\MCPVB6\uji\ProyekUji")
FORM = UJI / "FormUji.frm"
VBP = UJI / "ProyekUji.vbp"
SALAH = ("Private Sub cmdTes_Click()", "Private Sub cmdTes_Click()\n    nilai_tak_ada = 1")
gagal = []


def cek(nama, kondisi, info=""):
    print(("LULUS " if kondisi else "GAGAL ") + nama, info if not kondisi else "", flush=True)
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


def siapkan_salinan():
    UJI.mkdir(exist_ok=True)
    shutil.copy2(PROYEK / "FormTes.frm", FORM)
    teks = (PROYEK / "ProyekTes.vbp").read_bytes()
    teks = teks.replace(b"Form=FormTes.frm", b"Form=FormUji.frm").replace(b'Name="ProyekTes"', b'Name="ProyekUji"')
    teks = teks.replace(b'ExeName32="ProyekTes.exe"', b'ExeName32="ProyekUji.exe"')
    VBP.write_bytes(teks)
    (UJI / "ProyekDll.vbp").write_bytes(teks.replace(b"Type=Exe", b"Type=OleDll").replace(b'"ProyekUji"', b'"ProyekDll"'))


async def uji():
    param = StdioServerParameters(command=PYTHON, args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()
            nama_tool = {t.name for t in (await s.list_tools()).tools}
            cek("1 tool terdaftar", {"vb6_make", "vb6_make_status"} <= nama_tool)

            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)

            async def make(jalur=VBP):
                r = await t("vb6_make", path=str(jalur))
                for _ in range(20):
                    status = (r.get("hasil") or {}).get("status")
                    if status == "menunggu_dialog":
                        print("      dialog:", r["hasil"].get("dialog"))
                        r = await t("vb6_make_status", id=r["hasil"]["id"], stop=True)
                        break
                    if status != "berjalan":
                        break
                    r = await t("vb6_make_status", id=r["hasil"]["id"])
                return r

            async def edit(lama, baru):
                return await t("vb6_edit_file", path=str(FORM), old_string=lama, new_string=baru, reload_ide=False)

            asli = FORM.read_bytes()
            hash_vbp = hashlib.sha256(VBP.read_bytes()).hexdigest()

            r = await make(UJI / "ProyekDll.vbp")
            cek("2 Type=OleDll ditolak", not r["ok"] and "Type=" in r["galat"]
                and not (PROYEK / ".mcp_vb6.lock").exists(), r)
            r = await t("vb6_make", path=r"C:\MCPVB6\CLAUDE.md")
            cek("3 di luar folder terdaftar ditolak", not r["ok"] and "terdaftar" in r["galat"], r)

            r = await make()
            h = r.get("hasil", {})
            print("      compile 1:", h.get("status"), h.get("durasi_detik"), "dtk", h.get("exe"), h.get("log_lain"))
            cek("4 compile berhasil: EXE baru di uji\\, tanpa galat, file tidak berubah",
                r["ok"] and h["status"] == "berhasil" and h["exe"]["ada"] and h["exe"]["baru"]
                and Path(h["exe"]["jalur"]).parent == KELUARAN and h["galat"] == []
                and h["file_berubah_saat_compile"] == [] and h.get("salinan", {}).get("file") == 2, r)
            cek("5 titik aman dicatat", TITIK_AMAN.is_file() and "_uji_p2no6\\proyekuji.vbp"
                in json.loads(TITIK_AMAN.read_text(encoding="utf-8")))

            await t("vb6_read_file", path=str(FORM))
            await edit(*SALAH)
            r = await make()
            h = r.get("hasil", {})
            print("      compile 2:", h.get("status"), h.get("galat"), h.get("log_lain"), h.get("kode_keluar"))
            rb = h.get("rollback_otomatis", {})
            cek("6 compile gagal: galat terbaca (file, baris, pesan)", not r["ok"] and h["status"] == "gagal"
                and h["galat"] and "FormUji" in h["galat"][0]["file"] and h["galat"][0]["baris_vb6"] > 0, r)
            baris_salah = asli.decode("cp1252").split("\r\n").index(SALAH[0]) + 2
            cek("6b baris_file = baris salah di file (bukan nomor baris kode VB6)",
                h["galat"] and h["galat"][0]["baris_file"] == baris_salah, (baris_salah, h.get("galat")))
            cek("7 rollback otomatis: file kembali ke isi yang terakhir berhasil", len(rb.get("dikembalikan", [])) == 1
                and FORM.read_bytes() == asli and not (PROYEK / ".mcp_vb6.lock").exists(), rb)

            await t("vb6_read_file", path=str(FORM))
            await edit("' Bukti klik", "' Bukti klik (komentar sah)")
            await edit(*SALAH)
            r = await make()
            rb = r.get("hasil", {}).get("rollback_otomatis", {})
            cek("8 dua tulisan sesudah titik aman: keduanya dikembalikan", len(rb.get("dikembalikan", [])) == 2
                and FORM.read_bytes() == asli, rb)

            await t("vb6_read_file", path=str(FORM))
            await edit(*SALAH)
            FORM.write_bytes(FORM.read_bytes() + b"' ketikan programmer\r\n")
            sebelum = FORM.read_bytes()
            r = await make()
            rb = r.get("hasil", {}).get("rollback_otomatis", {})
            cek("9 file diubah programmer sesudah MCP: tidak dikembalikan (C2)", not rb.get("dikembalikan")
                and rb.get("ditolak") and "C2" in rb["ditolak"][0]["alasan"] and FORM.read_bytes() == sebelum, rb)
            FORM.write_bytes(asli)

            proses = pegang_kunci_di_latar()
            try:
                r = await make()
                cek("10 terkunci sesi lain: compile ditolak", not r["ok"] and "dikunci" in r["galat"], r)
            finally:
                proses.wait(timeout=15)

            cek("11 .vbp tidak berubah oleh compile", hashlib.sha256(VBP.read_bytes()).hexdigest() == hash_vbp)


def main():
    sebelum = hash_folder()
    ada_backup = FOLDER_BACKUP.exists()
    jurnal_lama = JURNAL.read_bytes() if JURNAL.exists() else None
    titik_lama = TITIK_AMAN.read_bytes() if TITIK_AMAN.exists() else None
    ada_keluaran = KELUARAN.exists()
    siapkan_salinan()
    try:
        asyncio.run(uji())
    finally:
        shutil.rmtree(UJI, ignore_errors=True)
        shutil.rmtree(FOLDER_BACKUP / "_uji_p2no6", ignore_errors=True)
        for jalur, lama in ((JURNAL, jurnal_lama), (TITIK_AMAN, titik_lama)):
            if lama is not None:
                jalur.write_bytes(lama)
            elif jalur.exists():
                jalur.unlink()
        if not ada_backup and FOLDER_BACKUP.exists() and not any(FOLDER_BACKUP.iterdir()):
            FOLDER_BACKUP.rmdir()
        if not ada_keluaran:
            shutil.rmtree(KELUARAN, ignore_errors=True)
    cek("12 file project tidak berubah", hash_folder() == sebelum)
    cek("13 sisa uji dibersihkan", not UJI.exists() and FOLDER_BACKUP.exists() == ada_backup
        and not (PROYEK / ".mcp_vb6.lock").exists() and KELUARAN.exists() == ada_keluaran)
    print("\nSEMUA LULUS" if not gagal else f"\nGAGAL: {gagal}")


if __name__ == "__main__":
    main()
