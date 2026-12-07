"""Tool berkas VB6 (rancangan P2-1): membaca file sumber dan melapor encoding. Tidak menulis.

Berjalan di vb6-mcp (pengguna biasa); tidak butuh broker (rancangan P2 keputusan no. 6).
Dipanggil dari: server.py.
"""

import os
import time

from vb6_mcp.core import io_vb6, penjaga

BARIS_BAWAAN = 2000
FILE_MAKS_PER_FOLDER = 500
FOLDER_DILEWATI = {".backup_mcp", ".git"}

# Hash file saat terakhir dibaca AI lewat vb6_read_file (kunci = jalur ternormalisasi).
# P2-3 memakainya: file hanya boleh ditulis bila sudah dibaca dan hash-nya belum berubah (C1).
CATATAN_BACA = {}


def _galat(galat):
    return {"ok": False, "galat": str(galat)}


def vb6_read_file(jalur, mulai=1, batas=BARIS_BAWAAN):
    """Isi file sumber VB6 dengan nomor baris (byte-aman cp1252). Hash seluruh file dicatat."""
    try:
        berkas = penjaga.periksa_jalur(jalur)
        data = io_vb6.baca_byte(berkas)
    except (penjaga.JalurDitolak, io_vb6.BukanFileTeks, OSError) as galat:
        return _galat(galat)

    mulai = max(1, int(mulai))
    batas = max(1, min(int(batas), BARIS_BAWAAN))
    baris = io_vb6.pecah_baris(io_vb6.dekode(data))
    dipilih = baris[mulai - 1:mulai - 1 + batas]
    lebar = len(str(mulai + len(dipilih)))
    isi = "\n".join(f"{nomor:>{lebar}}\t{teks}" for nomor, (teks, _ujung) in enumerate(dipilih, start=mulai))

    hash_file = io_vb6.hash_byte(data)
    CATATAN_BACA[os.path.normcase(str(berkas))] = {"hash_sha256": hash_file, "waktu": time.time()}

    laporan = io_vb6.laporan_encoding(data)
    berikutnya = mulai + len(dipilih)
    return {"ok": True, "hasil": {
        "file": str(berkas),
        "hash_sha256": hash_file,
        "jumlah_baris": len(baris),
        "baris_ditampilkan": [mulai, berikutnya - 1] if dipilih else [],
        "baris_berikutnya": berikutnya if berikutnya <= len(baris) else None,
        "encoding": {"status": laporan["status"], "masalah": laporan["masalah"]},
        "isi": isi,
    }}


def _file_teks_di_folder(folder):
    """File sumber VB6 di folder (rekursif), tanpa folder backup/git, maks FILE_MAKS_PER_FOLDER."""
    hasil = []
    for akar, subfolder, nama_file in os.walk(folder):
        subfolder[:] = sorted(s for s in subfolder if s.lower() not in FOLDER_DILEWATI)
        for nama in sorted(nama_file):
            if os.path.splitext(nama)[1].lower() in io_vb6.EKSTENSI_TEKS:
                hasil.append(os.path.join(akar, nama))
                if len(hasil) >= FILE_MAKS_PER_FOLDER:
                    return hasil, True
    return hasil, False


def vb6_check_encoding(jalur):
    """Laporan encoding/CRLF untuk satu file atau semua file sumber VB6 di satu folder. Tidak mengubah (C3)."""
    try:
        sasaran = penjaga.periksa_jalur(jalur)
    except penjaga.JalurDitolak as galat:
        return _galat(galat)

    if sasaran.is_file():
        try:
            data = io_vb6.baca_byte(sasaran)
        except (io_vb6.BukanFileTeks, OSError) as galat:
            return _galat(galat)
        return {"ok": True, "hasil": {"file": str(sasaran), **io_vb6.laporan_encoding(data)}}

    if not sasaran.is_dir():
        return _galat(f"{sasaran}: tidak ada.")

    daftar, terpotong = _file_teks_di_folder(sasaran)
    per_file, jumlah_masalah = [], 0
    for nama in daftar:
        relatif = os.path.relpath(nama, sasaran)
        try:
            laporan = io_vb6.laporan_encoding(io_vb6.baca_byte(penjaga.periksa_jalur(nama)))
        except (penjaga.JalurDitolak, io_vb6.BukanFileTeks, OSError) as galat:
            per_file.append({"file": relatif, "status": "tidak_dibaca", "masalah": [str(galat)]})
            jumlah_masalah += 1
            continue
        if laporan["status"] != "baik":
            jumlah_masalah += 1
        per_file.append({"file": relatif, "status": laporan["status"], "masalah": laporan["masalah"],
                         "akhir_baris": laporan["akhir_baris"], "byte_non_ascii": laporan["byte_non_ascii"]})
    return {"ok": True, "hasil": {
        "folder": str(sasaran),
        "jumlah_file": len(daftar),
        "terpotong": terpotong,
        "file_bermasalah": jumlah_masalah,
        "file": per_file,
    }}
