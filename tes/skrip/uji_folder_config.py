"""Uji daftar folder project dari config broker terpasang (12-12-2026, keputusan "2 ya").

Tanpa Admin, tanpa VB6: config TIRUAN di folder sementara (FILE_CONFIG_TERPASANG dibelokkan di proses uji ini saja).
    python uji_folder_config.py
--terpasang: membaca config sungguhan di Program Files (sesudah pengguna menjalankan pasang_broker.ps1
    -TambahFolderProject ...): folder SystemAdministration harus terdaftar.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")

from vb6_mcp.core import konfigurasi as k  # noqa: E402

hasil = []


def cek(nama, syarat, info=""):
    hasil.append(bool(syarat))
    print(("LULUS " if syarat else "GAGAL ") + nama + (f"  [{info}]" if info != "" else ""), flush=True)


def dengan_config(isi):
    asli = k.FILE_CONFIG_TERPASANG
    folder = Path(tempfile.mkdtemp())
    berkas = folder / "config.json"
    if isi is not None:
        berkas.write_text(isi if isinstance(isi, str) else json.dumps(isi), encoding="utf-8")
    k.FILE_CONFIG_TERPASANG = berkas
    try:
        return k.folder_project_terdaftar()
    finally:
        k.FILE_CONFIG_TERPASANG = asli


def bagian_a():
    uji = k.FOLDER_MCP / "tes" / "proyek_vb6"
    f, asal, g = dengan_config(None)
    cek("A1 broker belum terpasang -> hanya folder uji", list(f) == [uji] and "belum" in asal, (f, asal))
    sementara = Path(tempfile.mkdtemp())
    f, asal, g = dengan_config({"folder_project": [str(sementara)]})
    cek("A2 folder_project dari config dipakai (+ folder uji selalu ada)",
        list(f) == [uji, sementara.resolve()] and not g, (f, g))
    f, asal, g = dengan_config({"folder_project": ["D:\\", "C:\\Windows\\System32", "relatif\\x",
                                                   "\\\\server\\share", r"C:\Program Files\vb6-mcp-bundle"]})
    cek("A3 akar drive, folder sistem, relatif, UNC, Program Files ditolak (dilaporkan)",
        list(f) == [uji] and len(g) == 5, g)
    f, asal, g = dengan_config("{ rusak")
    cek("A4 config rusak -> hanya folder uji + galat", list(f) == [uji] and g, g)
    f, asal, g = dengan_config({"vb6": {}})
    cek("A5 config tanpa folder_project (pemasangan lama) -> hanya folder uji", list(f) == [uji] and not g)
    cek("A6 config yang dibaca = Program Files\\vb6-mcp-bundle\\config.json (bukan config.json repo)",
        str(k.FILE_CONFIG_TERPASANG).lower().endswith(r"program files\vb6-mcp-bundle\config.json"),
        k.FILE_CONFIG_TERPASANG)
    from vb6_mcp.core import penjaga
    cek("A7 penjaga memakai daftar dari konfigurasi", penjaga.FOLDER_TERDAFTAR == k.folder_project_terdaftar()[0])


def bagian_terpasang():
    f, asal, g = k.folder_project_terdaftar()
    sa = Path(r"D:\RunningSource\Aplikasi System Administration").resolve()
    cek("B1 SystemAdministration terdaftar dari config Program Files", sa in f and "Program Files" in asal, (f, asal))
    cek("B2 tidak ada folder ditolak", not g, g)


if __name__ == "__main__":
    bagian_a()
    if "--terpasang" in sys.argv:
        bagian_terpasang()
    print(f"\n{sum(hasil)}/{len(hasil)} lulus")
