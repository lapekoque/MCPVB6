"""Uji P2-2: penjaga.py (kunci .mcp_vb6.lock, backup .backup_mcp/, jurnal hash).

Tidak butuh VB6 maupun broker. File uji dibuat di tes\\proyek_vb6\\_uji_p2no2\\; backup uji di
tes\\proyek_vb6\\.backup_mcp\\_uji_p2no2\\. Semua dibersihkan di akhir (jurnal dikembalikan
seperti semula). File project asli tidak disentuh; hash-nya dicek sebelum = sesudah.
"""
import hashlib, json, os, shutil, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")
from vb6_mcp.core import penjaga  # noqa: E402
from vb6_mcp.tools import berkas  # noqa: E402

PYTHON = r"C:\MCPVB6\.venv\Scripts\python.exe"
PROYEK = Path(r"C:\MCPVB6\tes\proyek_vb6")
UJI = PROYEK / "_uji_p2no2"
FOLDER_BACKUP = PROYEK / penjaga.FOLDER_BACKUP
JURNAL = FOLDER_BACKUP / penjaga.NAMA_JURNAL
KUNCI = PROYEK / penjaga.NAMA_KUNCI
gagal = []


def cek(nama, kondisi, info=""):
    print(("LULUS " if kondisi else "GAGAL ") + nama, info if not kondisi else "")
    if not kondisi:
        gagal.append(nama)


def hash_folder():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in PROYEK.iterdir() if p.is_file()}


def coba_kunci_dari_proses_lain():
    """Menjalankan proses Python lain yang mencoba mengambil kunci; mengembalikan teks hasilnya."""
    kode = ("import sys; sys.path.insert(0, r'C:\\MCPVB6\\src'); from vb6_mcp.core import penjaga\n"
            "try:\n"
            "    with penjaga.kunci(r'C:\\MCPVB6\\tes\\proyek_vb6', 'uji_lain'): print('DAPAT')\n"
            "except penjaga.Terkunci as g: print('TERKUNCI', g)\n")
    return subprocess.run([PYTHON, "-c", kode], capture_output=True, text=True, timeout=20).stdout.strip()


def uji_backup():
    file = UJI / "Modul1.bas"
    isi = b'Attribute VB_Name = "Modul1"\r\nConst T = "Caf\xe9 \x81"\r\n'
    file.write_bytes(isi)

    cek("1 file baru: backup None", penjaga.buat_backup(UJI / "Baru.bas") is None)
    relatif = penjaga.buat_backup(file)
    salinan = PROYEK / relatif
    cek("2 backup byte-persis di .backup_mcp", salinan.read_bytes() == isi
        and relatif.startswith(".backup_mcp\\_uji_p2no2\\Modul1.bas\\"), relatif)

    # 24 backup lagi -> tersisa 20
    for _ in range(24):
        penjaga.buat_backup(file)
    jumlah = len(penjaga.daftar_backup(file))
    cek("3 maks 20 backup per file", jumlah == 20, jumlah)

    # backup palsu berumur 31 hari -> dihapus pada pembersihan berikutnya
    folder = salinan.parent
    tua = folder / f"{(datetime.now() - timedelta(days=31)).strftime(penjaga.FORMAT_WAKTU)}_000000000000.bas"
    tua.write_bytes(isi)
    terbaru = penjaga.buat_backup(file)
    cek("4 backup >30 hari dihapus", not tua.exists())
    cek("5 backup terbaru tetap ada", (PROYEK / terbaru).exists()
        and penjaga.daftar_backup(file)[0]["backup"] == terbaru)

    # jurnal
    sebelum = penjaga.hash_file(file)
    file.write_bytes(isi + b"' baris baru\r\n")
    sesudah = penjaga.hash_file(file)
    penjaga.catat_jurnal(file, "uji", sebelum, sesudah, terbaru)
    with open(JURNAL, "a", encoding="utf-8") as tulis:
        tulis.write("{rusak\n")
    entri = penjaga.tulisan_terakhir(file)
    cek("6 jurnal: entri terakhir terbaca, baris rusak dilewati",
        entri and entri["hash_sesudah"] == sesudah and entri["hash_sebelum"] == sebelum
        and entri["backup"] == terbaru and entri["file"] == "_uji_p2no2\\Modul1.bas", entri)
    cek("7 jurnal: file lain tidak tertukar", penjaga.tulisan_terakhir(UJI / "Lain.bas") is None)
    cek("8 hash_file file tidak ada = None", penjaga.hash_file(UJI / "TidakAda.bas") is None)

    # vb6_check_encoding folder tidak ikut memeriksa isi .backup_mcp
    hasil = berkas.vb6_check_encoding(str(PROYEK))["hasil"]
    cek("9 cek folder melewati .backup_mcp", not any(".backup_mcp" in f["file"] for f in hasil["file"]),
        [f["file"] for f in hasil["file"]])


def uji_kunci():
    with penjaga.kunci(PROYEK, "uji"):
        isi = json.loads(KUNCI.read_text(encoding="utf-8"))
        cek("10 kunci dibuat berisi pid & tool", isi["pid"] == os.getpid() and isi["tool"] == "uji", isi)
        mulai = time.monotonic()
        hasil = coba_kunci_dari_proses_lain()
        lama = time.monotonic() - mulai
        cek("11 proses lain ditolak saat terkunci", hasil.startswith("TERKUNCI"), hasil)
        print("      pesan:", hasil, f"({lama:.1f} dtk)")
    cek("12 kunci dilepas setelah selesai", not KUNCI.exists())
    cek("13 proses lain dapat kunci setelah dilepas", coba_kunci_dari_proses_lain() == "DAPAT")

    # kunci basi: proses pemilik sudah mati
    mati = subprocess.run([PYTHON, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
    KUNCI.write_text(json.dumps({"pid": int(mati.stdout), "tool": "mati", "token": "x"}), encoding="utf-8")
    cek("14 kunci milik proses mati diambil alih", coba_kunci_dari_proses_lain() == "DAPAT")
    cek("15 kunci basi tidak tertinggal", not KUNCI.exists())

    # kunci basi: umur > 10 menit walau pid hidup (pid proses ini)
    KUNCI.write_text(json.dumps({"pid": os.getpid(), "tool": "tua", "token": "y"}), encoding="utf-8")
    lampau = time.time() - penjaga.KUNCI_BASI_DETIK - 5
    os.utime(KUNCI, (lampau, lampau))
    cek("16 kunci berumur >10 menit diambil alih", coba_kunci_dari_proses_lain() == "DAPAT")

    # kunci yang bukan milik kita tidak dihapus saat keluar
    with penjaga.kunci(PROYEK, "uji"):
        KUNCI.write_text(json.dumps({"pid": os.getpid(), "tool": "penyela", "token": "z"}), encoding="utf-8")
    cek("17 kunci milik pihak lain tidak dihapus", KUNCI.exists())
    KUNCI.unlink()


def main():
    sebelum = hash_folder()
    ada_backup = FOLDER_BACKUP.exists()
    jurnal_lama = JURNAL.read_bytes() if JURNAL.exists() else None
    UJI.mkdir(exist_ok=True)
    try:
        uji_backup()
        uji_kunci()
    finally:
        shutil.rmtree(UJI, ignore_errors=True)
        shutil.rmtree(FOLDER_BACKUP / "_uji_p2no2", ignore_errors=True)
        if jurnal_lama is not None:
            JURNAL.write_bytes(jurnal_lama)
        elif JURNAL.exists():
            JURNAL.unlink()
        if not ada_backup and FOLDER_BACKUP.exists() and not any(FOLDER_BACKUP.iterdir()):
            FOLDER_BACKUP.rmdir()
        if KUNCI.exists():
            KUNCI.unlink()
    cek("18 file project tidak berubah", hash_folder() == sebelum)
    cek("19 sisa uji dibersihkan", not UJI.exists() and FOLDER_BACKUP.exists() == ada_backup and not KUNCI.exists())
    print("\nSEMUA LULUS" if not gagal else f"\nGAGAL: {gagal}")


if __name__ == "__main__":
    main()
