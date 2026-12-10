"""Tool vb6_make dan vb6_make_status (rancangan P2-6; spesifikasi §8 C2, C8, C10).

Alur:
1. Kunci project (`.mcp_vb6.lock`) diambil dan DIPEGANG selama compile, agar tidak ada tulisan
   MCP lain di tengah compile. Hash .vbp + semua file komponen dicatat.
2. Broker menjalankan `VB6.EXE /make ... /outdir uji\\<project> /out log` di latar.
3. Ditunggu paling lama TUNGGU_DETIK. Belum selesai -> status "berjalan"; AI memanggil
   vb6_make_status(id) (C8: tiap panggilan pendek, batas keras di broker).
4. Selesai: log dibaca jadi daftar galat (file, baris, pesan); hash sesudah dibandingkan.
   - .vbp berubah karena compile -> isi sebelum dipulihkan (versi berubah dibackup dulu).
   - Berhasil -> "titik aman" dicatat (tumpukan jurnal tiap file saat itu).
   - Gagal compile -> rollback otomatis tulisan MCP SESUDAH titik aman terakhir yang hash-nya
     masih tulisan MCP (keputusan P2 no. 4, C2); lalu project dimuat ulang di IDE.
     Belum ada titik aman -> hanya tulisan sesi MCP ini. Dihentikan/lewat batas -> tanpa rollback.
Dialog SourceSafe yang dikenal ditangani seperti muat ulang IDE; dialog lain dilaporkan.
Dipanggil dari: server.py.
"""

import json
import re
import time
from datetime import datetime
from pathlib import Path

from vb6_mcp.core import io_vb6, penjaga
from vb6_mcp.tools import berkas, inspeksi, muat_ulang

TUNGGU_DETIK = 9.0
JEDA_CEK = 0.5
NAMA_TITIK_AMAN = "make_aman.json"
GALAT_MAKS = 50

# Baris log VB6 /out. Bentuk yang dikenal: "Compile Error in File 'FormTes.frm', Line 12 : Variable not defined"
POLA_GALAT = re.compile(r"(?:error|galat)\b.*?file\s+'([^']+)'.*?line\s+(\d+)\s*:\s*(.*)", re.IGNORECASE)
POLA_BERHASIL = re.compile(r"build of\s+'([^']+)'\s+succeeded", re.IGNORECASE)
POLA_BUILD_GAGAL = re.compile(r"build of\s+'([^']+)'\s+failed", re.IGNORECASE)

# id compile -> data yang perlu disimpan antar panggilan (kunci, hash sebelum)
_BERJALAN = {}


def _galat(pesan):
    return {"ok": False, "galat": str(pesan)}


def _file_project(vbp):
    """.vbp + file komponennya (yang ada di folder terdaftar)."""
    hasil = [Path(vbp)]
    for f in muat_ulang.file_komponen(vbp):
        try:
            hasil.append(penjaga.periksa_jalur(str(f)))
        except penjaga.JalurDitolak:
            pass  # komponen di luar folder terdaftar: tidak pernah ditulis MCP
    return hasil


def _hash_semua(daftar):
    return {str(f): penjaga.hash_file(f) for f in daftar}


def _jalur_titik_aman(akar):
    return Path(akar) / penjaga.FOLDER_BACKUP / NAMA_TITIK_AMAN


def _baca_titik_aman(akar, vbp):
    try:
        semua = json.loads(_jalur_titik_aman(akar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return semua.get(str(Path(vbp).relative_to(akar)).lower())


def _simpan_titik_aman(akar, vbp, daftar_file):
    jalur = _jalur_titik_aman(akar)
    try:
        semua = json.loads(jalur.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        semua = {}
    semua[str(Path(vbp).relative_to(akar)).lower()] = {
        "waktu": datetime.now().isoformat(timespec="seconds"),
        "tumpukan": {str(f.relative_to(akar)).lower(): [e["id"] for e in penjaga.tumpukan_tulisan(f)]
                     for f in daftar_file},
    }
    jalur.parent.mkdir(parents=True, exist_ok=True)
    io_vb6.tulis_atomik(jalur, json.dumps(semua, ensure_ascii=False, indent=1).encode("utf-8"))


def baca_log(teks):
    """Log VB6 /out -> (berhasil_menurut_log, daftar galat {file, baris, pesan}, baris lain)."""
    galat, lain, berhasil = [], [], False
    for baris in (teks or "").splitlines():
        baris = baris.strip()
        if not baris:
            continue
        cocok = POLA_GALAT.search(baris)
        if cocok:
            galat.append({"file": cocok.group(1), "baris": int(cocok.group(2)), "pesan": cocok.group(3).strip()})
        elif POLA_BERHASIL.search(baris):
            berhasil = True
        else:
            lain.append(baris)
    return berhasil, galat[:GALAT_MAKS], lain[:GALAT_MAKS]


POLA_HEADER = re.compile(r"^(VERSION |Object\s*=|Attribute )", re.IGNORECASE)
POLA_BEGIN = re.compile(r"^\s*(Begin|BeginProperty)\b", re.IGNORECASE)
POLA_END = re.compile(r"^\s*(End|EndProperty)\s*$", re.IGNORECASE)


def jumlah_baris_header(teks):
    """Banyak baris header file VB6 (VERSION/Object/Begin...End/Attribute) sebelum baris kode pertama."""
    kedalaman = 0
    for nomor, baris in enumerate(teks.splitlines()):
        if POLA_BEGIN.match(baris):
            kedalaman += 1
        elif kedalaman and POLA_END.match(baris):
            kedalaman -= 1
        elif not kedalaman and not POLA_HEADER.match(baris):
            return nomor
    return len(teks.splitlines())


def _baris_file(galat):
    """Log VB6 memberi nomor baris KODE (header file tidak dihitung). Dibuktikan di VB6 sungguhan
    (P2-6, .frm dan .bas): baris file = jumlah baris header + baris log + 1. Ditambahkan sebagai
    'baris_file' agar cocok dengan vb6_read_file/vb6_edit_file."""
    for g in galat:
        g["baris_vb6"] = g.pop("baris")
        try:
            teks = io_vb6.dekode(io_vb6.baca_byte(penjaga.periksa_jalur(g["file"])))
            g["baris_file"] = jumlah_baris_header(teks) + g["baris_vb6"] + 1
        except (penjaga.JalurDitolak, io_vb6.BukanFileTeks, OSError):
            g["baris_file"] = None
    return galat


def _rollback_otomatis(akar, vbp, daftar_file):
    """Keputusan P2 no. 4: kembalikan tulisan MCP sesudah titik aman yang hash-nya masih tulisan MCP."""
    titik = _baca_titik_aman(akar, vbp)
    tumpukan_aman = (titik or {}).get("tumpukan", {})
    kumpulan = {str(f).lower(): f for f in daftar_file}
    for relatif in tumpukan_aman:  # file yang dulu ada di project (mungkin barisnya sudah dihapus dari .vbp)
        f = Path(akar) / relatif
        kumpulan.setdefault(str(f).lower(), f)

    dikembalikan, ditolak = [], []
    for f in kumpulan.values():
        aman = set(tumpukan_aman.get(str(f.relative_to(akar)).lower(), []))
        while True:
            atas = penjaga.tulisan_untuk_dibatalkan(f)
            if atas is None:
                break
            if titik is not None and atas.get("id") in aman:
                break
            if titik is None and atas.get("sesi") != penjaga.ID_SESI:
                break
            try:
                hasil = berkas.kembalikan_file(f)
            except (berkas.TulisDitolak, penjaga.Terkunci, OSError) as galat:
                ditolak.append({"file": str(f), "alasan": str(galat)})
                break
            dikembalikan.append({"file": hasil["file"], "tindakan": hasil["tindakan"],
                                 "membatalkan": hasil["membatalkan"]})
    return {
        "acuan": (f"titik aman compile berhasil terakhir ({titik['waktu']})" if titik
                  else "belum pernah compile berhasil: hanya tulisan sesi MCP ini"),
        "dikembalikan": dikembalikan,
        "ditolak": ditolak,
    }


def _tangani_dialog(pid):
    """Dialog milik proses compile: SourceSafe dikenal -> ditangani; lainnya dilaporkan."""
    ditangani, lain = [], []
    for d in muat_ulang._dialog_milik(pid):
        if muat_ulang.tangani_sourcesafe(d):
            ditangani.append(muat_ulang._ringkas(d))
        else:
            lain.append(muat_ulang._ringkas(d))
    return ditangani, lain


def _tunggu(id_pekerjaan, pid, hentikan=False):
    """Menunggu compile paling lama TUNGGU_DETIK. Mengembalikan (status broker, dialog ditangani, dialog lain)."""
    batas = time.monotonic() + TUNGGU_DETIK
    ditangani_semua = []
    while True:
        jawaban = inspeksi.minta_broker("status_buat", {"id": id_pekerjaan, "hentikan": hentikan})
        if not jawaban["ok"]:
            raise RuntimeError(jawaban["galat"])
        status = jawaban["hasil"]
        if status["selesai"]:
            return status, ditangani_semua, []
        pid = status.get("pid") or pid  # pid baru ada setelah broker selesai menyalin project
        try:
            ditangani, lain = _tangani_dialog(pid) if pid else ([], [])
        except RuntimeError:
            ditangani, lain = [], []
        ditangani_semua += ditangani
        if lain:
            return status, ditangani_semua, lain
        if time.monotonic() >= batas:
            return status, ditangani_semua, []
        time.sleep(JEDA_CEK)


def _selesaikan(id_pekerjaan, data, status, ditangani):
    """Compile sudah selesai: lepas kunci, periksa hash, catat titik aman atau rollback otomatis."""
    akar, vbp = data["akar"], data["vbp"]
    berhasil_log, galat, lain = baca_log(status.get("log"))
    galat = _baris_file(galat)  # dihitung SEBELUM rollback, saat isi file masih yang dicompile
    exe = status.get("exe") or {}
    berhasil = (status.get("kode_keluar") == 0 and not status.get("dihentikan") and not galat
                and bool(exe.get("ada") and exe.get("baru")))
    hasil = {
        "id": id_pekerjaan,
        "status": "berhasil" if berhasil else ("dihentikan" if status.get("dihentikan") else "gagal"),
        "project": data["nama"],
        "vbp": str(vbp),
        "durasi_detik": status.get("durasi_detik"),
        "kode_keluar": status.get("kode_keluar"),
        "exe": exe,
        "galat": galat,
        "log_lain": lain,
        "log_file": status.get("log_file"),
    }
    if status.get("dihentikan"):
        hasil["dihentikan"] = status["dihentikan"]
    if status.get("galat_salin"):
        hasil["galat_salin"] = status["galat_salin"]
    if status.get("file_disalin"):
        hasil["salinan"] = {"file": status["file_disalin"], "detik_salin": status.get("detik_salin")}
    if not berhasil_log and berhasil:
        hasil["catatan_log"] = "Log tidak memuat 'Build ... succeeded', tetapi EXE baru terbentuk dan kode keluar 0."
    if ditangani:
        hasil["dialog_sourcesafe_ditangani"] = ditangani

    try:
        # Hash sesudah: compile tidak boleh mengubah file sumber (CLAUDE.md: hash .vbp sebelum = sesudah)
        berubah = [f for f, h in _hash_semua(data["file"]).items() if h != data["hash_sebelum"].get(f)]
        hasil["file_berubah_saat_compile"] = berubah
        if str(vbp) in berubah and penjaga.hash_file(vbp) is not None:
            penjaga.buat_backup(vbp)
            io_vb6.tulis_atomik(vbp, data["data_vbp"])
            hasil["vbp_dipulihkan"] = ("File .vbp berubah selama compile; isi sebelum compile dipulihkan "
                                       "(versi yang berubah ada di .backup_mcp).")
        if berhasil:
            _simpan_titik_aman(akar, vbp, data["file"])
    finally:
        penjaga.lepas_kunci(akar, data["token"])
        _BERJALAN.pop(id_pekerjaan, None)

    # Rollback otomatis HANYA untuk gagal compile sungguhan (galat kode / "Build ... failed"), bukan
    # gagal lingkungan (mis. "...vbp is already open", salinan gagal): temuan uji SystemAdministration 10-12.
    gagal_compile = bool(galat) or any(POLA_BUILD_GAGAL.search(b) for b in lain)
    if hasil["status"] == "gagal" and gagal_compile:
        rollback = _rollback_otomatis(akar, vbp, data["file"])
        hasil["rollback_otomatis"] = rollback
        if rollback["dikembalikan"]:
            hasil["ide"] = muat_ulang.muat_ulang(vbp, data["nama"])
            hasil["saran"] = ("Tulisan MCP yang dicompile gagal sudah dikembalikan. 'baris_file' menunjuk isi yang "
                              "DICOMPILE (sebelum rollback). Baca ulang file (vb6_read_file), perbaiki sesuai 'galat', "
                              "lalu edit dan vb6_make lagi.")
        else:
            hasil["saran"] = "Tidak ada tulisan MCP yang bisa dikembalikan; galat berasal dari isi yang sudah ada."
    elif hasil["status"] == "gagal":
        hasil["saran"] = ("Compile tidak berjalan sampai memeriksa kode (gagal lingkungan, lihat 'log_lain'/'galat_salin'); "
                          "file TIDAK di-rollback. Perbaiki penyebabnya lalu vb6_make lagi.")
    elif hasil["status"] == "dihentikan":
        hasil["saran"] = "Compile dihentikan sebelum selesai; file tidak di-rollback. Periksa dialog/IDE lalu ulangi."
    return hasil


def _berjalan_hasil(id_pekerjaan, data, status, ditangani, dialog_lain):
    hasil = {"id": id_pekerjaan, "status": "berjalan", "project": data["nama"],
             "durasi_detik": status.get("durasi_detik"),
             "saran": "Compile belum selesai. Panggil vb6_make_status dengan id ini (kunci project tetap dipegang)."}
    if ditangani:
        hasil["dialog_sourcesafe_ditangani"] = ditangani
    if dialog_lain:
        hasil["status"] = "menunggu_dialog"
        hasil["dialog"] = dialog_lain
        hasil["saran"] = ("Proses compile menampilkan dialog yang tidak dikenal. Jawab dengan dialog_respond lalu "
                          "panggil vb6_make_status, atau hentikan dengan vb6_make_status(stop=true).")
    return hasil


def vb6_make(jalur):
    """Compile satu project (.vbp di folder terdaftar) ke uji\\<project>\\."""
    try:
        vbp = penjaga.periksa_jalur(jalur)
        if vbp.suffix.lower() != ".vbp" or not vbp.is_file():
            return _galat(f"{vbp}: bukan file .vbp yang ada.")
        akar = penjaga.akar_project(vbp)
        nama = muat_ulang.nama_project(vbp) or vbp.stem
        token = penjaga.ambil_kunci(akar, "vb6_make")
    except (penjaga.JalurDitolak, penjaga.Terkunci, io_vb6.BukanFileTeks, OSError) as galat:
        return _galat(galat)

    try:
        daftar_file = _file_project(vbp)
        data = {"akar": akar, "vbp": vbp, "nama": nama, "token": token, "file": daftar_file,
                "hash_sebelum": _hash_semua(daftar_file), "data_vbp": vbp.read_bytes()}
        jawaban = inspeksi.minta_broker("buat_exe", {"vbp": str(vbp)})
        if not jawaban["ok"]:
            raise RuntimeError(jawaban["galat"])
    except (RuntimeError, io_vb6.BukanFileTeks, OSError) as galat:
        penjaga.lepas_kunci(akar, token)
        return _galat(galat)

    mulai = jawaban["hasil"]
    data["pid"] = mulai["pid"]
    _BERJALAN[mulai["id"]] = data
    return _lanjutkan(mulai["id"], data)


def _lanjutkan(id_pekerjaan, data, hentikan=False):
    try:
        status, ditangani, lain = _tunggu(id_pekerjaan, data["pid"], hentikan)
    except RuntimeError as galat:
        return _galat(f"{galat} (compile id {id_pekerjaan}; kunci project tetap dipegang, coba vb6_make_status)")
    if not status["selesai"]:
        return {"ok": True, "hasil": _berjalan_hasil(id_pekerjaan, data, status, ditangani, lain)}
    try:
        hasil = _selesaikan(id_pekerjaan, data, status, ditangani)
    except Exception as galat:  # apa pun yang terjadi, kunci project tidak boleh tertinggal
        penjaga.lepas_kunci(data["akar"], data["token"])
        _BERJALAN.pop(id_pekerjaan, None)
        return _galat(f"Compile selesai tetapi hasilnya gagal diolah ({type(galat).__name__}: {galat}). "
                      f"Kunci project dilepas, tanpa rollback. Log: {status.get('log_file')}")
    return {"ok": hasil["status"] == "berhasil", "hasil": hasil}


def vb6_make_status(id_pekerjaan, hentikan=False):
    """Lanjut menunggu compile yang belum selesai (atau menghentikannya)."""
    data = _BERJALAN.get(str(id_pekerjaan))
    if data is None:
        jawaban = inspeksi.minta_broker("status_buat", {"id": str(id_pekerjaan), "hentikan": bool(hentikan)})
        if jawaban["ok"]:
            jawaban["hasil"]["catatan"] = ("Compile ini tidak dimulai oleh proses vb6-mcp ini (atau sudah dilaporkan); "
                                           "hanya status broker, tanpa rollback/titik aman.")
        return jawaban
    return _lanjutkan(str(id_pekerjaan), data, bool(hentikan))
