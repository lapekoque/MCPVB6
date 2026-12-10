"""Tool twips_to_pixel (rancangan P2-7, spesifikasi §3). Tanpa broker, tidak menyentuh jendela.

- Konversi angka twips -> pixel (dan pixel -> twips) pada DPI aktif atau DPI yang diberikan.
- Dari .frm (folder terdaftar): kotak kontrol dalam pixel relatif area isi form + titik tengah,
  untuk membandingkan dengan rect inspect_window atau menghitung x/y tool click (sel MSFlexGrid).
Dipanggil dari: server.py.
"""

from vb6_mcp.core import compat, dpi_twips, io_vb6, penjaga


def _galat(pesan):
    return {"ok": False, "galat": str(pesan)}


def dpi_aktif():
    compat.aktifkan_dpi_awareness()  # tanpa ini Windows melaporkan 96 untuk proses tak sadar DPI
    return compat.baca_dpi_sistem()["dpi"]


def twips_to_pixel(twips=None, pixels=None, jalur=None, kontrol=None, dpi=None):
    try:
        dpi = int(dpi) if dpi else dpi_aktif()
        if not 48 <= dpi <= 960:
            return _galat(f"DPI {dpi} tidak masuk akal (48-960).")
    except (TypeError, ValueError):
        return _galat("dpi harus angka.")
    hasil = {"dpi": dpi, "skala_persen": round(dpi * 100 / dpi_twips.DPI_STANDAR),
             "rumus": "pixel = twips x dpi / 1440"}

    if twips:
        hasil["twips_ke_pixel"] = [{"twips": t, "pixel": round(dpi_twips.twips_ke_pixel(float(t), dpi), 2)}
                                   for t in twips]
    if pixels:
        hasil["pixel_ke_twips"] = [{"pixel": p, "twips": round(dpi_twips.pixel_ke_twips(float(p), dpi), 1)}
                                   for p in pixels]

    if jalur or kontrol:
        if not (jalur and kontrol):
            return _galat("Untuk posisi kontrol isi keduanya: path (.frm) dan control (nama, mis. cmdTes atau txt(0)).")
        try:
            berkas = penjaga.periksa_jalur(jalur)
            if berkas.suffix.lower() not in (".frm", ".ctl", ".pag", ".dob"):
                return _galat(f"{berkas.name}: bukan file form (.frm/.ctl/.pag/.dob).")
            teks = io_vb6.dekode(io_vb6.baca_byte(berkas))
            kotak = dpi_twips.posisi_kontrol(teks, kontrol)
        except (penjaga.JalurDitolak, io_vb6.BukanFileTeks, dpi_twips.FrmTidakDikenal, OSError) as galat:
            return _galat(galat)
        px = {k: round(dpi_twips.twips_ke_pixel(kotak[k], dpi)) for k in ("left", "top", "width", "height")
              if kotak.get(k) is not None}
        hasil["kontrol"] = {
            "file": str(berkas),
            "nama": kontrol,
            "rantai_induk": kotak["rantai"],
            "twips": {k: kotak[k] for k in ("left", "top", "width", "height")},
            "pixel_relatif_area_isi_form": px,
            "tengah_pixel_relatif_area_isi_form": {"x": px["left"] + px.get("width", 0) // 2,
                                                   "y": px["top"] + px.get("height", 0) // 2},
            "catatan": ("Relatif ke pojok kiri-atas AREA ISI form (tanpa judul/bingkai). Posisi saat berjalan bisa "
                        "berbeda bila kode memindah/mengubah ukuran kontrol (Form_Load/Resize); pastikan dengan "
                        "inspect_window. x/y tool click relatif ke pojok kiri-atas KONTROL itu sendiri."
                        + (" " + kotak["catatan"] if kotak.get("catatan") else "")),
        }
    if len(hasil) == 3:
        return _galat("Beri twips, pixels, atau path + control.")
    return {"ok": True, "hasil": hasil}
