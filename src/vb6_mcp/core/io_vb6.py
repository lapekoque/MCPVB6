"""Baca/tulis file sumber VB6 secara byte-aman (spesifikasi §8 C3, rancangan P2-1).

- VB6 menyimpan file teks dalam cp1252 + CRLF. cp1252 punya 5 byte tak terdefinisi
  (0x81, 0x8D, 0x8F, 0x90, 0x9D); dekode Python biasa galat atau merusaknya. Di sini kelima
  byte itu dipetakan ke huruf kendali U+0081, U+008D, U+008F, U+0090, U+009D dan kembali
  ke byte asalnya saat ditulis, sehingga dekode lalu enkode menghasilkan byte yang sama persis.
- `.frx`/`.ctx`/`.res` dan file biner lain tidak pernah diperlakukan sebagai teks.
- Modul ini tidak mengubah file apa pun di P2-1 (hanya membaca dan melapor).
Dipanggil dari: tools/berkas.py.
"""

import codecs
import hashlib
import os
import re
from pathlib import Path

BYTE_TAK_TERDEFINISI = (0x81, 0x8D, 0x8F, 0x90, 0x9D)
NAMA_PENANGAN = "vb6_cp1252_aman"

# File sumber teks VB6. Hanya ekstensi ini yang boleh dibaca/ditulis sebagai teks.
EKSTENSI_TEKS = {".vbp", ".vbg", ".vbw", ".frm", ".bas", ".cls", ".ctl", ".pag", ".dob"}
# Pasangan biner (data form/kontrol/resource) dan hasil compile: tidak pernah sebagai teks.
EKSTENSI_BINER = {".frx", ".ctx", ".pgx", ".dox", ".dsx", ".res", ".dsr", ".dca",
                  ".exe", ".dll", ".ocx", ".oca", ".tlb", ".scc"}

UKURAN_MAKS = 5 * 1024 * 1024  # file sumber VB6 yang lebih besar dari ini dianggap tidak wajar
POLA_AKHIR_BARIS = re.compile(r"\r\n|\r|\n")


def _penangan(galat):
    """Penangan galat codec: 5 byte tak terdefinisi <-> huruf kendali U+00xx yang sama nilainya."""
    if isinstance(galat, UnicodeDecodeError):
        potongan = galat.object[galat.start:galat.end]
        if all(b in BYTE_TAK_TERDEFINISI for b in potongan):
            return "".join(chr(b) for b in potongan), galat.end
    elif isinstance(galat, UnicodeEncodeError):
        potongan = galat.object[galat.start:galat.end]
        if all(ord(h) in BYTE_TAK_TERDEFINISI for h in potongan):
            return bytes(ord(h) for h in potongan), galat.end
    raise galat


codecs.register_error(NAMA_PENANGAN, _penangan)


class BukanFileTeks(Exception):
    """File bukan sumber teks VB6 (biner, ekstensi tak dikenal, terlalu besar)."""


def dekode(data: bytes) -> str:
    """Byte cp1252 -> teks; selalu berhasil dan bisa dikembalikan persis lewat `enkode`."""
    return data.decode("cp1252", errors=NAMA_PENANGAN)


def enkode(teks: str) -> bytes:
    """Teks -> byte cp1252. Huruf di luar cp1252 (mis. emoji, huruf Cina) memicu UnicodeEncodeError."""
    return teks.encode("cp1252", errors=NAMA_PENANGAN)


def hash_byte(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pastikan_teks_vb6(jalur: Path):
    """Menolak file yang bukan sumber teks VB6."""
    ekstensi = jalur.suffix.lower()
    if ekstensi in EKSTENSI_BINER:
        raise BukanFileTeks(f"{jalur.name}: file biner VB6 ({ekstensi}), tidak pernah dibaca sebagai teks (C3).")
    if ekstensi not in EKSTENSI_TEKS:
        raise BukanFileTeks(f"{jalur.name}: bukan file sumber VB6. Yang diterima: {sorted(EKSTENSI_TEKS)}.")
    if not jalur.is_file():
        raise BukanFileTeks(f"{jalur}: file tidak ada.")
    if jalur.stat().st_size > UKURAN_MAKS:
        raise BukanFileTeks(f"{jalur.name}: lebih dari {UKURAN_MAKS // 1024 // 1024} MB, tidak wajar untuk file sumber VB6.")


def baca_byte(jalur: Path) -> bytes:
    pastikan_teks_vb6(jalur)
    data = jalur.read_bytes()
    if b"\x00" in data:
        raise BukanFileTeks(f"{jalur.name}: berisi byte NUL, kemungkinan biner/UTF-16; tidak dibaca sebagai teks.")
    return data


def tulis_atomik(jalur: Path, data: bytes):
    """Tulis lewat file sementara di folder yang sama lalu os.replace, agar file tidak pernah
    setengah tertulis. Dibaca ulang dan dibandingkan; beda -> OSError."""
    sementara = jalur.with_name(f".~mcp_{jalur.name}.tmp")
    try:
        with open(sementara, "wb") as tulis:
            tulis.write(data)
            tulis.flush()
            os.fsync(tulis.fileno())
        os.replace(sementara, jalur)
    finally:
        if sementara.exists():
            sementara.unlink()
    if jalur.read_bytes() != data:
        raise OSError(f"{jalur.name}: isi yang dibaca ulang tidak sama dengan yang ditulis.")


def pecah_baris(teks: str):
    """Daftar (isi_baris, akhir_baris) tanpa membuang apa pun; akhir_baris '' untuk baris terakhir tanpa enter."""
    hasil, awal = [], 0
    for cocok in POLA_AKHIR_BARIS.finditer(teks):
        hasil.append((teks[awal:cocok.start()], cocok.group()))
        awal = cocok.end()
    if awal < len(teks):
        hasil.append((teks[awal:], ""))
    return hasil


def jadikan_crlf(teks: str) -> str:
    """Semua akhir baris (CRLF/LF/CR) menjadi CRLF, seperti yang dipakai VB6."""
    return POLA_AKHIR_BARIS.sub("\r\n", teks)


def huruf_bukan_cp1252(teks: str):
    """Huruf pertama (maks 5) yang tidak bisa ditulis dalam cp1252, untuk pesan galat."""
    hasil = []
    for huruf in teks:
        try:
            enkode(huruf)
        except UnicodeEncodeError:
            if huruf not in hasil:
                hasil.append(huruf)
                if len(hasil) >= 5:
                    break
    return hasil


def _dugaan_utf8(data: bytes):
    """True bila byte non-ASCII-nya sah sebagai UTF-8 (tanda file pernah disimpan alat lain)."""
    if all(b < 0x80 for b in data):
        return False
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def laporan_encoding(data: bytes) -> dict:
    """Laporan encoding & akhir baris satu file, tanpa mengubah apa pun (C3)."""
    teks = dekode(data)
    baris = pecah_baris(teks)
    akhir = {"crlf": 0, "lf": 0, "cr": 0}
    contoh_bukan_crlf = []
    for nomor, (_isi, ujung) in enumerate(baris, start=1):
        if ujung == "\r\n":
            akhir["crlf"] += 1
        elif ujung in ("\n", "\r"):
            akhir["lf" if ujung == "\n" else "cr"] += 1
            if len(contoh_bukan_crlf) < 10:
                contoh_bukan_crlf.append(nomor)

    tak_terdefinisi = []
    for nomor, (isi, _ujung) in enumerate(baris, start=1):
        for kolom, huruf in enumerate(isi, start=1):
            if ord(huruf) in BYTE_TAK_TERDEFINISI and len(tak_terdefinisi) < 20:
                tak_terdefinisi.append({"baris": nomor, "kolom": kolom, "byte": f"0x{ord(huruf):02X}"})

    bom_utf8 = data.startswith(codecs.BOM_UTF8)
    utf8 = _dugaan_utf8(data)
    masalah = []
    if bom_utf8:
        masalah.append("Diawali BOM UTF-8: VB6 akan membaca 3 byte aneh di awal file.")
    elif utf8:
        masalah.append("Huruf non-ASCII tampak seperti UTF-8: kemungkinan pernah disimpan alat lain; "
                       "di VB6 huruf itu tampil rusak (mis. Ã©).")
    if akhir["lf"] or akhir["cr"]:
        masalah.append(f"Ada {akhir['lf'] + akhir['cr']} akhir baris bukan CRLF (VB6 bisa salah membaca form).")
    if tak_terdefinisi:
        masalah.append("Ada byte cp1252 tak terdefinisi; tetap dijaga utuh, tapi periksa apakah memang disengaja.")

    return {
        "ukuran_byte": len(data),
        "hash_sha256": hash_byte(data),
        "jumlah_baris": len(baris),
        "akhir_baris": akhir,
        "baris_bukan_crlf_contoh": contoh_bukan_crlf,
        "berakhir_dengan_enter": bool(baris) and baris[-1][1] != "",
        "byte_non_ascii": sum(1 for b in data if b >= 0x80),
        "byte_tak_terdefinisi": tak_terdefinisi,
        "bom_utf8": bom_utf8,
        "dugaan_utf8": utf8,
        "status": "baik" if not masalah else "perlu_dicek",
        "masalah": masalah,
    }


# ---------------------------------------------------------------- isi .vbp

# Baris .vbp yang menunjuk file komponen. Module/Class: "Nama; file.bas"; lainnya: "file".
POLA_KOMPONEN_VBP = re.compile(
    r"^(Form|Module|Class|UserControl|PropertyPage|UserDocument|Designer|RelatedDoc)=(.*)$",
    re.MULTILINE | re.IGNORECASE)


def komponen_vbp(vbp, teks=None):
    """Jalur nyata file komponen yang disebut .vbp, sesuai urutan di .vbp."""
    vbp = Path(vbp)
    if teks is None:
        teks = dekode(baca_byte(vbp))
    hasil = []
    for cocok in POLA_KOMPONEN_VBP.finditer(teks):
        nilai = cocok.group(2).strip().strip('"')
        nama_file = nilai.split(";", 1)[1].strip() if ";" in nilai else nilai
        if nama_file:
            hasil.append(Path(os.path.realpath(vbp.parent / nama_file)))
    return hasil