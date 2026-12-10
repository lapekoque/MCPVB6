"""Tool berkas VB6 (rancangan P2-1 s.d. P2-5): baca, cek encoding, edit, tulis, rollback.

Membaca/menulis file berjalan di vb6-mcp (pengguna biasa; rancangan P2 keputusan no. 6). Hanya
muat ulang project di IDE (P2-5) yang memakai broker, lewat tools/muat_ulang.py.
Dipanggil dari: server.py.
"""

import os
import time

from vb6_mcp.core import io_vb6, penjaga
from vb6_mcp.tools import muat_ulang

BARIS_BAWAAN = 2000
FILE_MAKS_PER_FOLDER = 500
FOLDER_DILEWATI = {".backup_mcp", ".git"}

# Hash file saat terakhir dibaca AI lewat vb6_read_file (kunci = jalur ternormalisasi).
# P2-3 memakainya: file hanya boleh ditulis bila sudah dibaca dan hash-nya belum berubah (C1).
CATATAN_BACA = {}


def _galat(galat):
    return {"ok": False, "galat": str(galat)}


def catat_baca(berkas, hash_file):
    """Catat bahwa AI sudah membaca file ini dengan hash tsb. (syarat vb6_edit_file).
    Dipakai vb6_read_file dan vb6_procedures (tools/navigasi.py)."""
    CATATAN_BACA[os.path.normcase(str(berkas))] = {"hash_sha256": hash_file, "waktu": time.time()}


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
    catat_baca(berkas, hash_file)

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


CATATAN_TANPA_MUAT_ULANG = ("IDE tidak dimuat ulang (reload_ide=false). Bila project terbuka di IDE, IDE masih "
                            "memakai kode LAMA; panggil vb6_reload_project setelah semua edit selesai, sebelum F5. "
                            "Jangan biarkan programmer menekan Save di IDE sebelum dimuat ulang.")


def laporan_ide(berkas, muat):
    """Hasil muat ulang IDE untuk file yang baru ditulis/dikembalikan (P2-5)."""
    if not muat:
        return {"catatan": CATATAN_TANPA_MUAT_ULANG}
    hasil = muat_ulang.muat_ulang_untuk_file(berkas)
    if not hasil:
        return {"catatan": "File ini tidak dimuat project (.vbp) mana pun di folder terdaftar."}
    ringkas = {"project": hasil}
    if any(h.get("perlu_tindakan") and not h.get("dimuat_ulang") for h in hasil):
        ringkas["peringatan"] = ("IDE BELUM dimuat ulang (lihat 'alasan'): IDE masih memakai kode LAMA. "
                                 "Jangan F5/Save di IDE sebelum dimuat ulang (vb6_reload_project).")
    return ringkas


class TulisDitolak(Exception):
    """Syarat tulis tidak terpenuhi (pesan langsung untuk AI)."""


def _kunci_catatan(berkas):
    return os.path.normcase(str(berkas))


def _pastikan_boleh_ditulis(berkas, data):
    """Syarat menulis file yang sudah ada (C1, C3): sudah dibaca, belum berubah, bukan hanya-baca/UTF-8."""
    catatan = CATATAN_BACA.get(_kunci_catatan(berkas))
    if catatan is None:
        raise TulisDitolak(f"{berkas.name} belum dibaca lewat vb6_read_file di sesi ini. Baca dulu.")
    if io_vb6.hash_byte(data) != catatan["hash_sha256"]:
        raise TulisDitolak(f"{berkas.name} berubah sejak terakhir dibaca (mungkin programmer sedang "
                           "mengubahnya, C1). Tidak ditulis. Baca ulang dulu dan pastikan tidak ada yang "
                           "sedang mengerjakan file ini.")
    if not os.access(berkas, os.W_OK):
        raise TulisDitolak(f"{berkas.name} hanya-baca (mungkin belum di-check-out dari SourceSafe). Tidak ditulis.")
    laporan = io_vb6.laporan_encoding(data)
    if laporan["bom_utf8"] or laporan["dugaan_utf8"]:
        raise TulisDitolak(f"{berkas.name} tampak berencoding UTF-8 (bukan cp1252). Tidak ditulis; "
                           "laporkan ke programmer (vb6_check_encoding).")


def _enkode_atau_tolak(teks):
    try:
        return io_vb6.enkode(teks)
    except UnicodeEncodeError:
        huruf = io_vb6.huruf_bukan_cp1252(teks)
        raise TulisDitolak(f"Ada huruf yang tidak bisa disimpan VB6 (cp1252): {huruf!r}. Ganti hurufnya.")


def _tulis_terjaga(berkas, data_baru, tool, hash_sebelum, periksa_ulang):
    """Kunci project -> periksa ulang -> backup -> tulis atomik -> jurnal -> catat hash baru."""
    akar = penjaga.akar_project(berkas)
    with penjaga.kunci(akar, tool):
        periksa_ulang()  # keadaan file bisa berubah selama menunggu kunci
        backup = penjaga.buat_backup(berkas)
        io_vb6.tulis_atomik(berkas, data_baru)
        hash_sesudah = io_vb6.hash_byte(data_baru)
        penjaga.catat_jurnal(berkas, tool, hash_sebelum, hash_sesudah, backup)
    CATATAN_BACA[_kunci_catatan(berkas)] = {"hash_sha256": hash_sesudah, "waktu": time.time()}
    return backup, hash_sesudah


def vb6_edit_file(jalur, teks_lama, teks_baru, ganti_semua=False, muat_ulang_ide=True):
    """Ganti teks persis di file sumber VB6 (seperti Edit), ditulis cp1252 + CRLF dengan backup & jurnal."""
    try:
        berkas = penjaga.periksa_jalur(jalur)
        data = io_vb6.baca_byte(berkas)
        _pastikan_boleh_ditulis(berkas, data)
        if not teks_lama:
            raise TulisDitolak("old_string kosong. Untuk file baru pakai vb6_write_file.")
        if teks_lama == teks_baru:
            raise TulisDitolak("old_string dan new_string sama; tidak ada yang diubah.")

        teks = io_vb6.dekode(data)
        teks_crlf = io_vb6.jadikan_crlf(teks)
        lama = io_vb6.jadikan_crlf(teks_lama)
        baru = io_vb6.jadikan_crlf(teks_baru)
        jumlah = teks_crlf.count(lama)
        if jumlah == 0:
            raise TulisDitolak("old_string tidak ditemukan persis di file (periksa spasi/indentasi; "
                               "jangan ikutkan nomor baris dari vb6_read_file).")
        if jumlah > 1 and not ganti_semua:
            raise TulisDitolak(f"old_string ditemukan {jumlah} kali. Tambah teks sekitarnya agar unik, "
                               "atau pakai replace_all=true.")

        # nomor baris tempat penggantian (maks 10), dihitung pada teks sebelum diganti
        baris_diganti, posisi = [], teks_crlf.find(lama)
        while posisi != -1 and len(baris_diganti) < 10:
            baris_diganti.append(teks_crlf.count("\r\n", 0, posisi) + 1)
            posisi = teks_crlf.find(lama, posisi + len(lama)) if ganti_semua else -1

        hasil = teks_crlf.replace(lama, baru) if ganti_semua else teks_crlf.replace(lama, baru, 1)
        data_baru = _enkode_atau_tolak(hasil)
        hash_sebelum = io_vb6.hash_byte(data)

        def periksa_ulang():
            if io_vb6.hash_byte(berkas.read_bytes()) != hash_sebelum:
                raise TulisDitolak(f"{berkas.name} berubah saat menunggu kunci. Tidak ditulis; baca ulang.")

        backup, hash_sesudah = _tulis_terjaga(berkas, data_baru, "vb6_edit_file", hash_sebelum, periksa_ulang)
    except (penjaga.JalurDitolak, penjaga.Terkunci, io_vb6.BukanFileTeks, TulisDitolak, OSError) as galat:
        return _galat(galat)

    laporan_lama = io_vb6.laporan_encoding(data)
    dinormalisasi = laporan_lama["akhir_baris"]["lf"] + laporan_lama["akhir_baris"]["cr"]
    return {"ok": True, "hasil": {
        "file": str(berkas),
        "jumlah_diganti": jumlah if ganti_semua else 1,
        "baris": baris_diganti,
        "akhir_baris_dijadikan_crlf": dinormalisasi,
        "hash_sebelum": hash_sebelum,
        "hash_sesudah": hash_sesudah,
        "backup": backup,
        "ide": laporan_ide(berkas, muat_ulang_ide),
    }}


def vb6_write_file(jalur, isi):
    """Buat file sumber VB6 BARU (cp1252 + CRLF). File yang sudah ada ditolak: pakai vb6_edit_file."""
    try:
        berkas = penjaga.periksa_jalur(jalur)
        if berkas.exists():
            raise TulisDitolak(f"{berkas.name} sudah ada. Untuk mengubahnya pakai vb6_edit_file "
                               "(setelah vb6_read_file).")
        ekstensi = berkas.suffix.lower()
        if ekstensi in io_vb6.EKSTENSI_BINER or ekstensi not in io_vb6.EKSTENSI_TEKS:
            raise TulisDitolak(f"{berkas.name}: hanya file sumber teks VB6 {sorted(io_vb6.EKSTENSI_TEKS)} "
                               "yang boleh dibuat.")
        if not berkas.parent.is_dir():
            raise TulisDitolak(f"Folder {berkas.parent} tidak ada; MCP tidak membuat folder baru.")
        data_baru = _enkode_atau_tolak(io_vb6.jadikan_crlf(isi))
        if len(data_baru) > io_vb6.UKURAN_MAKS:
            raise TulisDitolak("Isi terlalu besar untuk file sumber VB6.")

        def periksa_ulang():
            if berkas.exists():
                raise TulisDitolak(f"{berkas.name} muncul saat menunggu kunci. Tidak ditulis.")

        backup, hash_sesudah = _tulis_terjaga(berkas, data_baru, "vb6_write_file", None, periksa_ulang)
    except (penjaga.JalurDitolak, penjaga.Terkunci, TulisDitolak, OSError) as galat:
        return _galat(galat)

    return {"ok": True, "hasil": {
        "file": str(berkas),
        "ukuran_byte": len(data_baru),
        "jumlah_baris": len(io_vb6.pecah_baris(io_vb6.dekode(data_baru))),
        "hash_sesudah": hash_sesudah,
        "catatan": "File baru belum masuk project. Bila perlu, tambahkan barisnya di .vbp lewat vb6_edit_file.",
    }}


def kembalikan_file(berkas):
    """Membatalkan tulisan MCP terakhir pada satu file (C2). Dipakai vb6_rollback dan, nanti,
    rollback otomatis setelah compile gagal (P2-6, keputusan no. 4).

    Hanya bila isi file sekarang PERSIS hasil tulisan MCP itu; bila berbeda (ada yang mengubah
    sesudahnya) -> TulisDitolak, file tidak disentuh. Isi sekarang ikut dibackup dulu.
    """
    entri = penjaga.tulisan_untuk_dibatalkan(berkas)
    if entri is None:
        raise TulisDitolak(f"{berkas.name}: tidak ada tulisan MCP tercatat yang bisa dibatalkan.")
    hash_kini = penjaga.hash_file(berkas)
    if hash_kini != entri["hash_sesudah"]:
        raise TulisDitolak(
            f"{berkas.name} sudah berubah sejak ditulis MCP ({entri['waktu']}, {entri['tool']}): "
            f"hash sekarang {str(hash_kini)[:12]}, hash tulisan MCP {entri['hash_sesudah'][:12]}. "
            "Tidak dikembalikan (C2), agar perubahan sesudahnya tidak hilang. Tanyakan ke pengguna.")

    akar = penjaga.akar_project(berkas)
    data_asal = None
    if entri.get("backup"):
        jalur_backup = akar / entri["backup"]
        if not jalur_backup.is_file():
            raise TulisDitolak(f"Backup {entri['backup']} sudah tidak ada (mungkin lewat 30 hari). Tidak dikembalikan.")
        data_asal = jalur_backup.read_bytes()
        if io_vb6.hash_byte(data_asal) != entri["hash_sebelum"]:
            raise TulisDitolak(f"Backup {entri['backup']} tidak cocok dengan hash di jurnal. Tidak dikembalikan.")

    with penjaga.kunci(akar, "vb6_rollback"):
        if penjaga.hash_file(berkas) != hash_kini:
            raise TulisDitolak(f"{berkas.name} berubah saat menunggu kunci. Tidak dikembalikan.")
        backup_kini = penjaga.buat_backup(berkas)
        if data_asal is None:
            berkas.unlink()  # file baru buatan MCP yang belum diubah siapa pun
            hash_hasil = None
        else:
            io_vb6.tulis_atomik(berkas, data_asal)
            hash_hasil = entri["hash_sebelum"]
        penjaga.catat_jurnal(berkas, "vb6_rollback", hash_kini, hash_hasil, backup_kini, membatalkan=entri.get("id"))
    CATATAN_BACA.pop(_kunci_catatan(berkas), None)  # isi berganti: AI wajib membaca ulang sebelum mengedit
    return {
        "file": str(berkas),
        "tindakan": "dihapus (file baru buatan MCP)" if data_asal is None else "dikembalikan dari backup",
        "membatalkan": {"waktu": entri["waktu"], "tool": entri["tool"]},
        "hash_sekarang": hash_hasil,
        "backup_isi_sebelum_rollback": backup_kini,
        "masih_bisa_mundur": penjaga.tulisan_untuk_dibatalkan(berkas) is not None,
    }


def vb6_rollback(jalur, muat_ulang_ide=True):
    """Membatalkan tulisan MCP terakhir pada satu file (tool)."""
    try:
        berkas = penjaga.periksa_jalur(jalur)
        hasil = kembalikan_file(berkas)
    except (penjaga.JalurDitolak, penjaga.Terkunci, TulisDitolak, OSError) as galat:
        return _galat(galat)
    hasil["ide"] = laporan_ide(berkas, muat_ulang_ide)
    return {"ok": True, "hasil": hasil}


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


def vb6_reload_project(jalur):
    """Muat ulang di IDE project yang memuat file ini (atau .vbp ini)."""
    try:
        berkas = penjaga.periksa_jalur(jalur)
        if not berkas.is_file():
            raise TulisDitolak(f"{berkas}: file tidak ada.")
    except (penjaga.JalurDitolak, TulisDitolak) as galat:
        return _galat(galat)
    hasil = muat_ulang.muat_ulang_untuk_file(berkas)
    if not hasil:
        return _galat(f"{berkas.name} tidak dimuat project (.vbp) mana pun di folder terdaftar.")
    return {"ok": all(h["dimuat_ulang"] or not h.get("perlu_tindakan") for h in hasil), "hasil": hasil}
