"""Uji baca SystemAdministration setelah didaftarkan (10-12-2026). HANYA MEMBACA.

Tidak mencetak isi kode (bisa memuat string koneksi/sandi): hanya angka, status, nama file/kontrol.
Tidak memakai broker, tidak menyentuh IDE SystemAdministration, tidak menulis ke folder project.
Bukti: sidik (ukuran + waktu ubah + hash) SEMUA file folder sebelum = sesudah; tidak ada
.backup_mcp / .mcp_vb6.lock yang muncul.
"""
import hashlib, os, sys
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")
from vb6_mcp.core import penjaga  # noqa: E402
from vb6_mcp.tools import berkas, koordinat, muat_ulang  # noqa: E402

AKAR = Path(r"D:\RunningSource\Aplikasi System Administration")
VBP = next(iter(sorted(AKAR.glob("*.vbp"))), AKAR / "PrjSysAdmin.vbp")
gagal = []


def cek(nama, kondisi, info=""):
    print(("LULUS " if kondisi else "GAGAL ") + nama, info if not kondisi else "", flush=True)
    if not kondisi:
        gagal.append(nama)


def sidik_folder():
    hasil = {}
    for akar, _, nama_file in os.walk(AKAR):
        for nama in nama_file:
            jalur = os.path.join(akar, nama)
            info = os.stat(jalur)
            with open(jalur, "rb") as f:
                hasil[jalur] = (info.st_size, info.st_mtime_ns, hashlib.sha256(f.read()).hexdigest())
    return hasil


def main():
    sebelum = sidik_folder()
    backup_sebelum = (AKAR / ".backup_mcp").exists()   # sejak 10-12 sudah ada (hasil kerja tulis sah)
    print(f"      {len(sebelum)} file di folder")
    cek("1 folder terdaftar", str(AKAR) in penjaga.folder_terdaftar())
    cek("2 jalur di luar tetap ditolak", not berkas.vb6_check_encoding(r"D:\RunningSource")["ok"])

    r = berkas.vb6_check_encoding(str(AKAR))
    h = r.get("hasil", {})
    print(f"      check_encoding: {h.get('jumlah_file')} file sumber, terpotong={h.get('terpotong')}, "
          f"bermasalah={h.get('file_bermasalah')}")
    for f in h.get("file", []):
        if f["status"] != "baik":
            print(f"        - {f['file']}: {f['status']} {f.get('masalah')}")
    cek("3 vb6_check_encoding seluruh folder jalan", r["ok"] and h["jumlah_file"] > 250 and not h["terpotong"], r.get("galat"))

    r = berkas.vb6_read_file(str(VBP))
    h = r.get("hasil", {})
    print(f"      read_file .vbp: ok={r['ok']} baris={h.get('total_baris', h.get('jumlah_baris'))} "
          f"encoding={h.get('encoding', {}).get('status') if isinstance(h.get('encoding'), dict) else h.get('encoding')}")
    cek("4 vb6_read_file .vbp jalan (isi tidak dicetak)", r["ok"], r.get("galat"))

    nama = muat_ulang.nama_project(VBP)
    komponen = muat_ulang.file_komponen(VBP)
    ada = [k for k in komponen if k.is_file()]
    print(f"      project Name=\"{nama}\", komponen di .vbp: {len(komponen)}, ada di disk: {len(ada)}")
    cek("5 .vbp terbaca: nama project + daftar komponen", nama and len(komponen) > 0)
    hilang = [str(k) for k in komponen if not k.is_file()]
    if hilang:
        print("      komponen di .vbp yang tidak ada di disk:", hilang[:10])

    form = next((k for k in ada if k.suffix.lower() == ".frm"), None)
    pemuat = muat_ulang.project_pemuat(form) if form else []
    cek("6 project_pemuat menemukan .vbp dari sebuah form", any(p[0] == VBP for p in pemuat), (form, pemuat))

    from vb6_mcp.core import dpi_twips, io_vb6
    kontrol = dpi_twips.baca_kontrol(io_vb6.dekode(io_vb6.baca_byte(form)))
    contoh = next((k for k in kontrol[1:] if "left" in k["properti"]), None)
    nama_kontrol = f"{contoh['nama']}({contoh['indeks']})" if contoh and contoh["indeks"] is not None else (contoh or {}).get("nama")
    r = koordinat.twips_to_pixel(jalur=str(form), kontrol=nama_kontrol) if contoh else {"ok": False}
    print(f"      twips_to_pixel {form.name}:{nama_kontrol} -> {r.get('hasil', {}).get('kontrol', {}).get('pixel_relatif_area_isi_form')}")
    cek("7 twips_to_pixel pada form nyata", r["ok"], r.get("galat"))

    sesudah = sidik_folder()
    berubah = [j for j in set(sebelum) | set(sesudah) if sebelum.get(j) != sesudah.get(j)]
    cek("8 tidak ada file yang berubah/bertambah di folder project", not berubah, berubah[:10])
    cek("9 uji baca tidak membuat .backup_mcp baru dan tidak meninggalkan .mcp_vb6.lock",
        (AKAR / ".backup_mcp").exists() == backup_sebelum and not (AKAR / ".mcp_vb6.lock").exists())
    print("\nSEMUA LULUS" if not gagal else f"\nGAGAL: {gagal}")


if __name__ == "__main__":
    main()
