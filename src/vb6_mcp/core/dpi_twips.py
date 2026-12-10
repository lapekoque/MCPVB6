"""Konversi Twips <-> Pixel sadar DPI dan posisi kontrol dari file .frm (rancangan P2-7, spesifikasi §3).

Rumus (1 inci = 1440 twips):  Pixel = Twips x DPI / 1440.
Rumus ini memberi piksel FISIK baik bila aplikasi VB6 sadar DPI maupun tidak (aplikasi tak sadar DPI
melihat 96 DPI lalu diperbesar Windows), sehingga cocok dengan rect dari inspect_window (broker sadar DPI).

Posisi kontrol di .frm (Left/Top/Width/Height) ditulis dalam satuan ScaleMode INDUKNYA (form,
PictureBox, Frame = twips). Posisi di dalam container dijumlahkan sampai ke area isi (client) form.
Tidak mengakses jendela apa pun; hanya hitungan + baca teks .frm.
Dipanggil dari: tools/koordinat.py.
"""

import re

TWIPS_PER_INCI = 1440
DPI_STANDAR = 96

# ScaleMode -> twips per satuan (x, y). 0 = User (ScaleWidth bebas) tidak bisa dihitung pasti.
TWIPS_PER_SATUAN = {
    1: (1.0, 1.0),                       # vbTwips (bawaan)
    2: (20.0, 20.0),                     # vbPoints
    3: (None, None),                     # vbPixels: dihitung dengan DPI_STANDAR (aplikasi VB6 tak sadar DPI)
    4: (120.0, 240.0),                   # vbCharacters
    5: (1440.0, 1440.0),                 # vbInches
    6: (1440 / 25.4, 1440 / 25.4),       # vbMillimeters
    7: (1440 / 2.54, 1440 / 2.54),       # vbCentimeters
}

POLA_BEGIN = re.compile(r"^\s*Begin\s+(\S+)\s+(\S+)\s*$", re.IGNORECASE)
POLA_END = re.compile(r"^\s*End\s*$", re.IGNORECASE)
POLA_BEGIN_PROPERTY = re.compile(r"^\s*BeginProperty\b", re.IGNORECASE)
POLA_END_PROPERTY = re.compile(r"^\s*EndProperty\b", re.IGNORECASE)
POLA_PROPERTI = re.compile(r"^\s*(\w+)\s*=\s*(.*?)\s*$")
POLA_ANGKA = re.compile(r"^-?\d+(?:\.\d+)?")


class FrmTidakDikenal(Exception):
    """Kontrol tidak ditemukan atau posisinya tidak bisa dihitung."""


def twips_ke_pixel(twips, dpi):
    return twips * dpi / TWIPS_PER_INCI


def pixel_ke_twips(pixel, dpi):
    return pixel * TWIPS_PER_INCI / dpi


def _angka(nilai):
    cocok = POLA_ANGKA.match(nilai or "")
    return float(cocok.group(0)) if cocok else None


def baca_kontrol(teks_frm):
    """Daftar kontrol .frm: [{nama, jenis, indeks, induk (urutan di daftar), properti}]. Urutan 0 = form."""
    daftar, tumpukan, dalam_properti = [], [], 0
    for baris in teks_frm.splitlines():
        if POLA_BEGIN_PROPERTY.match(baris):
            dalam_properti += 1
            continue
        if POLA_END_PROPERTY.match(baris):
            dalam_properti = max(0, dalam_properti - 1)
            continue
        if dalam_properti:
            continue
        cocok = POLA_BEGIN.match(baris)
        if cocok:
            daftar.append({"jenis": cocok.group(1), "nama": cocok.group(2), "indeks": None,
                           "induk": tumpukan[-1] if tumpukan else None, "properti": {}})
            tumpukan.append(len(daftar) - 1)
            continue
        if POLA_END.match(baris):
            if tumpukan:
                tumpukan.pop()
            if not tumpukan and daftar:
                break  # akhir blok form; sesudahnya Attribute + kode
            continue
        cocok = POLA_PROPERTI.match(baris)
        if cocok and tumpukan:
            kontrol = daftar[tumpukan[-1]]
            kontrol["properti"][cocok.group(1).lower()] = cocok.group(2)
            if cocok.group(1).lower() == "index":
                kontrol["indeks"] = int(_angka(cocok.group(2)) or 0)
    return daftar


def _nama_lengkap(k):
    return f"{k['nama']}({k['indeks']})" if k["indeks"] is not None else k["nama"]


def _twips_per_satuan(induk):
    """Twips per satuan koordinat anak-anak kontrol ini (menurut ScaleMode-nya)."""
    mode = _angka(induk["properti"].get("scalemode"))
    mode = 1 if mode is None else int(mode)
    if mode == 3:
        per = TWIPS_PER_INCI / DPI_STANDAR
        return per, per
    if mode not in TWIPS_PER_SATUAN:
        raise FrmTidakDikenal(f"{_nama_lengkap(induk)} memakai ScaleMode={mode} (User); posisi anaknya tidak "
                              "bisa dihitung dari .frm. Pakai rect dari inspect_window.")
    return TWIPS_PER_SATUAN[mode]


def posisi_kontrol(teks_frm, nama):
    """Kotak kontrol dalam twips relatif area isi (client) form: dict left/top/width/height + rantai induk."""
    daftar = baca_kontrol(teks_frm)
    if not daftar:
        raise FrmTidakDikenal("Blok 'Begin VB.Form ...' tidak ditemukan.")
    dicari = nama.strip().lower()
    cocok = [i for i, k in enumerate(daftar) if _nama_lengkap(k).lower() == dicari]
    if not cocok:
        bernomor = [_nama_lengkap(k) for k in daftar if k["nama"].lower() == dicari]
        saran = f" Kontrol array, sebut indeksnya: {bernomor}." if bernomor else ""
        raise FrmTidakDikenal(f"Kontrol '{nama}' tidak ada di .frm.{saran}")
    urutan = cocok[0]
    kontrol = daftar[urutan]
    if urutan == 0:
        p = kontrol["properti"]
        lebar, tinggi = _angka(p.get("clientwidth")), _angka(p.get("clientheight"))
        return {"left": 0.0, "top": 0.0, "width": lebar, "height": tinggi, "rantai": [_nama_lengkap(kontrol)],
                "catatan": "Form: kotak = area isi (ClientWidth/ClientHeight)."}

    p = kontrol["properti"]
    nilai = {k: _angka(p.get(k)) for k in ("left", "top", "width", "height")}
    if nilai["left"] is None or nilai["top"] is None:
        raise FrmTidakDikenal(f"{_nama_lengkap(kontrol)} ({kontrol['jenis']}) tidak punya Left/Top di .frm "
                              "(mis. Timer/Menu atau kontrol tanpa posisi).")
    induk = daftar[kontrol["induk"]]
    sx, sy = _twips_per_satuan(induk)
    kotak = {"left": nilai["left"] * sx, "top": nilai["top"] * sy,
             "width": (nilai["width"] or 0) * sx, "height": (nilai["height"] or 0) * sy}
    rantai = [_nama_lengkap(kontrol)]
    catatan = []
    while kontrol["induk"] != 0:
        induk = daftar[kontrol["induk"]]
        pi = induk["properti"]
        kakek = daftar[induk["induk"]]
        gx, gy = _twips_per_satuan(kakek)
        kotak["left"] += (_angka(pi.get("left")) or 0) * gx
        kotak["top"] += (_angka(pi.get("top")) or 0) * gy
        rantai.append(_nama_lengkap(induk))
        if induk["jenis"].lower() not in ("vb.frame",):
            catatan.append(f"{_nama_lengkap(induk)} ({induk['jenis']}): anak diukur dari area isinya; bingkai "
                           "container (1-2 px) belum dihitung.")
        kontrol = induk
    rantai.append(_nama_lengkap(daftar[0]))
    hasil = {**kotak, "rantai": rantai}
    if catatan:
        hasil["catatan"] = " ".join(catatan)
    return hasil
