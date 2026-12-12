"""Penjaga folder project VB6 (rancangan P2-1 + P2-2; spesifikasi §8 C1, C2, C10).

- Jalur: hanya di dalam folder project terdaftar, sesudah dinormalisasi
  (`..\\`, symlink/junction keluar folder ditolak).
- Kunci: `.mcp_vb6.lock` di akar folder project selama satu operasi tulis (C10), agar dua
  sesi AI tidak menulis bersamaan. Kunci basi (proses mati / lebih dari 10 menit) diambil alih.
- Backup: salinan byte-persis di `.backup_mcp/` sebelum MCP menulis; maks 20 salinan per file
  dan 30 hari (keputusan P2 no. 5).
- Jurnal: `.backup_mcp/jurnal.jsonl` mencatat hash sebelum/sesudah setiap tulisan MCP; dipakai
  rollback (P2-4: hanya bila hash file masih tulisan MCP, C2).
Dipanggil dari: tools/berkas.py.
"""

import contextlib
import hashlib
import json
import os
import shutil
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from vb6_mcp.core import compat, konfigurasi
from vb6_mcp.core.konfigurasi import folder_project_terdaftar

NAMA_KUNCI = ".mcp_vb6.lock"
FOLDER_BACKUP = ".backup_mcp"
NAMA_JURNAL = "jurnal.jsonl"
KUNCI_BASI_DETIK = 10 * 60   # operasi tulis <=15 dtk (C8); kunci lebih tua dari ini pasti tertinggal
TUNGGU_KUNCI_DETIK = 3
BACKUP_MAKS_PER_FILE = 20
BACKUP_MAKS_HARI = 30

# Keputusan pengguna 07-12-2026 (rancangan P2 no. 2): selama P2 hanya ProyekTes yang terdaftar.
# SystemAdministration ditambahkan 10-12-2026 setelah P2 lulus, atas pernyataan pengguna ("1 ya").
# Folder ditambah PENGGUNA (Admin): jendela broker / Start Menu Atur Folder Project (MCP) / pasang_broker.ps1;
# AI tidak bisa menyetujuinya sendiri. Dibaca dari config broker terpasang (Program Files) dan dimuat ulang otomatis
# bila config berubah, sehingga pindah proyek (mis. IGD -> Laborat) langsung aktif tanpa restart.
FOLDER_TERDAFTAR, ASAL_FOLDER_TERDAFTAR, GALAT_FOLDER_TERDAFTAR = folder_project_terdaftar()
_SIDIK_CONFIG_TERAKHIR = None


def _sidik_config():
    """Sidik file config terpasang: (path, ada, mtime_ns, size) untuk mendeteksi perubahan dari broker."""
    jalur = konfigurasi.FILE_CONFIG_TERPASANG
    try:
        st = jalur.stat()
        return (str(jalur), True, st.st_mtime_ns, st.st_size)
    except OSError:
        return (str(jalur), False, 0, 0)


_SIDIK_CONFIG_TERAKHIR = _sidik_config()


def muat_ulang_folder_terdaftar(paksa=False):
    """Perbarui FOLDER_TERDAFTAR bila file config broker berubah (atau `paksa=True`)."""
    global FOLDER_TERDAFTAR, ASAL_FOLDER_TERDAFTAR, GALAT_FOLDER_TERDAFTAR, _SIDIK_CONFIG_TERAKHIR
    sidik = _sidik_config()
    if not paksa and sidik == _SIDIK_CONFIG_TERAKHIR:
        return FOLDER_TERDAFTAR
    FOLDER_TERDAFTAR, ASAL_FOLDER_TERDAFTAR, GALAT_FOLDER_TERDAFTAR = konfigurasi.folder_project_terdaftar()
    _SIDIK_CONFIG_TERAKHIR = sidik
    return FOLDER_TERDAFTAR


class JalurDitolak(Exception):
    """Jalur di luar folder terdaftar, tidak ada, atau bentuknya tidak diterima."""


def _nyata(jalur):
    """Jalur absolut yang sudah dinormalisasi (symlink/junction diikuti), huruf kecil untuk dibandingkan."""
    return os.path.normcase(os.path.realpath(jalur))


def folder_terdaftar():
    """Daftar folder project terdaftar (string) untuk dilaporkan ke AI."""
    muat_ulang_folder_terdaftar()
    return [str(folder) for folder in FOLDER_TERDAFTAR]


def periksa_jalur(jalur):
    """Mengembalikan Path yang sudah dinormalisasi bila berada di dalam folder terdaftar.

    Ditolak: jalur relatif, jalur perangkat/UNC (\\\\?\\, \\\\server\\), aliran data NTFS (file:aliran),
    dan jalur yang sesudah dinormalisasi keluar dari folder terdaftar.
    """
    muat_ulang_folder_terdaftar()
    teks = str(jalur).strip().strip('"')
    if not teks:
        raise JalurDitolak("Jalur kosong.")
    if teks.startswith(("\\\\", "//")):
        raise JalurDitolak("Jalur jaringan/perangkat (\\\\...) tidak diterima.")
    if ":" in teks[2:]:
        raise JalurDitolak("Tanda ':' hanya boleh setelah huruf drive (aliran data NTFS ditolak).")
    if not Path(teks).is_absolute():
        raise JalurDitolak("Pakai jalur lengkap, mis. C:\\MCPVB6\\tes\\proyek_vb6\\FormTes.frm.")

    nyata = _nyata(teks)
    for folder in FOLDER_TERDAFTAR:
        akar = _nyata(folder)
        if nyata == akar or nyata.startswith(akar.rstrip(os.sep) + os.sep):
            return Path(os.path.realpath(teks))
    raise JalurDitolak(
        f"Jalur di luar folder project terdaftar. Terdaftar: {folder_terdaftar()}. "
        "AI bisa mengajukan pendaftaran folder lewat request_project_folder (muncul jendela izin broker), "
        "atau pengguna membukanya lewat Start Menu -> Atur Folder Project (MCP)."
    )


def akar_project(jalur):
    """Folder terdaftar (Path) yang memuat jalur ini; jalur harus sudah lolos periksa_jalur."""
    muat_ulang_folder_terdaftar()
    nyata = _nyata(jalur)
    for folder in FOLDER_TERDAFTAR:
        akar = _nyata(folder)
        if nyata == akar or nyata.startswith(akar.rstrip(os.sep) + os.sep):
            return Path(os.path.realpath(folder))
    raise JalurDitolak("Jalur di luar folder project terdaftar.")


def hash_file(jalur):
    """SHA-256 isi file, atau None bila file tidak ada."""
    try:
        return hashlib.sha256(Path(jalur).read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


# ---------------------------------------------------------------- kunci (C10)

class Terkunci(Exception):
    """Folder project sedang dikunci sesi/proses lain."""


ID_SESI = uuid.uuid4().hex[:12]  # pembeda proses vb6-mcp ini di kunci & jurnal


def _baca_kunci(jalur_kunci):
    try:
        return json.loads(Path(jalur_kunci).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _kunci_basi(isi, jalur_kunci):
    """Kunci dianggap basi bila prosesnya sudah mati atau umurnya lewat KUNCI_BASI_DETIK."""
    try:
        umur = time.time() - os.path.getmtime(jalur_kunci)
    except OSError:
        return True
    if umur > KUNCI_BASI_DETIK:
        return True
    if isi is None:  # sedang ditulis pemiliknya, atau rusak; rusak akan basi setelah batas umur
        return False
    return not compat.proses_hidup(isi.get("pid", 0))


@contextlib.contextmanager
def kunci(akar, tool):
    """Memegang `.mcp_vb6.lock` di akar project selama blok `with`. Gagal -> Terkunci."""
    token = ambil_kunci(akar, tool)
    try:
        yield
    finally:
        lepas_kunci(akar, token)


def lepas_kunci(akar, token):
    """Hapus kunci hanya bila masih milik pemegang token ini."""
    jalur_kunci = Path(akar) / NAMA_KUNCI
    if (_baca_kunci(jalur_kunci) or {}).get("token") == token:
        with contextlib.suppress(OSError):
            os.remove(jalur_kunci)


def ambil_kunci(akar, tool):
    """Ambil `.mcp_vb6.lock` dan kembalikan tokennya; dilepas dengan lepas_kunci.
    Dipakai langsung oleh vb6_make, yang memegang kunci lintas beberapa panggilan tool."""
    jalur_kunci = Path(akar) / NAMA_KUNCI
    token = uuid.uuid4().hex
    isi = {"pid": os.getpid(), "sesi": ID_SESI, "tool": tool, "token": token,
           "waktu": datetime.now().isoformat(timespec="seconds")}
    batas = time.monotonic() + TUNGGU_KUNCI_DETIK
    while True:
        try:
            berkas = os.open(jalur_kunci, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(berkas, "w", encoding="utf-8") as tulis:
                json.dump(isi, tulis)
            break
        except FileExistsError:
            lama = _baca_kunci(jalur_kunci)
            if _kunci_basi(lama, jalur_kunci):
                with contextlib.suppress(OSError):
                    os.remove(jalur_kunci)
                continue
            if time.monotonic() >= batas:
                pemilik = lama or {}
                raise Terkunci(
                    f"Project sedang dikunci proses lain (pid {pemilik.get('pid')}, tool {pemilik.get('tool')}, "
                    f"sejak {pemilik.get('waktu')}). Coba lagi sebentar; bila tetap terkunci, "
                    f"periksa sesi AI lain yang sedang menulis ke {akar}."
                )
            time.sleep(0.2)
    return token


# ---------------------------------------------------------------- backup (C2, keputusan no. 5)

FORMAT_WAKTU = "%Y%m%d-%H%M%S-%f"


def _folder_backup_file(akar, relatif):
    return Path(akar) / FOLDER_BACKUP / relatif


def buat_backup(jalur):
    """Salinan byte-persis file sebelum ditulis MCP. Mengembalikan jalur backup (relatif ke akar)
    atau None bila file belum ada (file baru)."""
    jalur = Path(jalur)
    if not jalur.is_file():
        return None
    akar = akar_project(jalur)
    relatif = jalur.relative_to(akar)
    folder = _folder_backup_file(akar, relatif)
    folder.mkdir(parents=True, exist_ok=True)
    data = jalur.read_bytes()
    sidik = hashlib.sha256(data).hexdigest()[:12]
    waktu = datetime.now()
    # Jam Windows bisa beresolusi kasar (~15 ms): nama yang sudah ada dimajukan 1 mikrodetik,
    # agar backup tidak saling menimpa dan urutan waktunya tetap benar.
    while (tujuan := folder / f"{waktu.strftime(FORMAT_WAKTU)}_{sidik}{jalur.suffix}").exists():
        waktu += timedelta(microseconds=1)
    shutil.copy2(jalur, tujuan)
    if tujuan.read_bytes() != data:
        raise OSError(f"Backup {tujuan} tidak sama dengan aslinya; penulisan dibatalkan.")
    bersihkan_backup(akar, relatif, simpan=tujuan)
    return str(tujuan.relative_to(akar))


def _waktu_backup(berkas):
    try:
        return datetime.strptime(berkas.name.split("_", 1)[0], FORMAT_WAKTU)
    except ValueError:
        return datetime.fromtimestamp(berkas.stat().st_mtime)


def bersihkan_backup(akar, relatif, simpan=None):
    """Hapus backup satu file yang lebih tua dari 30 hari dan yang melebihi 20 terbaru.
    `simpan` (backup yang baru dibuat) tidak pernah dihapus. Mengembalikan jumlah yang dihapus."""
    folder = _folder_backup_file(akar, relatif)
    if not folder.is_dir():
        return 0
    daftar = sorted((b for b in folder.iterdir() if b.is_file()), key=_waktu_backup, reverse=True)
    batas_umur = datetime.now() - timedelta(days=BACKUP_MAKS_HARI)
    dihapus = 0
    for urutan, berkas in enumerate(daftar):
        if simpan is not None and berkas == Path(simpan):
            continue
        if urutan >= BACKUP_MAKS_PER_FILE or _waktu_backup(berkas) < batas_umur:
            berkas.unlink()
            dihapus += 1
    return dihapus


def daftar_backup(jalur):
    """Backup satu file, terbaru dulu: [{backup, waktu, ukuran}]."""
    jalur = Path(jalur)
    akar = akar_project(jalur)
    folder = _folder_backup_file(akar, jalur.relative_to(akar))
    if not folder.is_dir():
        return []
    daftar = sorted((b for b in folder.iterdir() if b.is_file()), key=_waktu_backup, reverse=True)
    return [{"backup": str(b.relative_to(akar)), "waktu": _waktu_backup(b).isoformat(timespec="seconds"),
             "ukuran_byte": b.stat().st_size} for b in daftar]


# ---------------------------------------------------------------- jurnal hash (C2)

def _jalur_jurnal(akar):
    return Path(akar) / FOLDER_BACKUP / NAMA_JURNAL


def catat_jurnal(jalur, tool, hash_sebelum, hash_sesudah, backup, membatalkan=None):
    """Tambah satu baris jurnal untuk satu tulisan MCP. `membatalkan` = id entri yang dibatalkan rollback."""
    jalur = Path(jalur)
    akar = akar_project(jalur)
    entri = {
        "id": uuid.uuid4().hex[:16],
        "waktu": datetime.now().isoformat(timespec="seconds"),
        "file": str(jalur.relative_to(akar)),
        "tool": tool,
        "hash_sebelum": hash_sebelum,
        "hash_sesudah": hash_sesudah,
        "backup": backup,
        "pid": os.getpid(),
        "sesi": ID_SESI,
    }
    if membatalkan:
        entri["membatalkan"] = membatalkan
    jurnal = _jalur_jurnal(akar)
    jurnal.parent.mkdir(parents=True, exist_ok=True)
    with open(jurnal, "a", encoding="utf-8", newline="\n") as tulis:
        tulis.write(json.dumps(entri, ensure_ascii=False) + "\n")
    return entri


def _entri_file(jalur):
    """Semua entri jurnal untuk file ini, urut waktu. Baris jurnal yang rusak dilewati."""
    jalur = Path(jalur)
    akar = akar_project(jalur)
    relatif = str(jalur.relative_to(akar)).lower()
    jurnal = _jalur_jurnal(akar)
    if not jurnal.is_file():
        return []
    hasil = []
    with open(jurnal, encoding="utf-8") as baca:
        for baris in baca:
            try:
                entri = json.loads(baris)
            except ValueError:
                continue
            if str(entri.get("file", "")).lower() == relatif:
                hasil.append(entri)
    return hasil


def tulisan_terakhir(jalur):
    """Entri jurnal terakhir untuk file ini, atau None."""
    semua = _entri_file(jalur)
    return semua[-1] if semua else None


def tumpukan_tulisan(jalur):
    """Tulisan MCP pada file ini yang belum dibatalkan, urut waktu (terakhir = yang dibatalkan berikutnya).

    Jurnal dibaca seperti tumpukan: tulisan biasa ditumpuk, entri rollback mengambil tulisan yang
    dibatalkannya. Jadi rollback berturut-turut mundur satu tulisan demi satu, bukan bolak-balik.
    """
    tumpukan = []
    for entri in _entri_file(jalur):
        if entri.get("tool") == "vb6_rollback":
            tumpukan = [e for e in tumpukan if e.get("id") != entri.get("membatalkan")]
        else:
            tumpukan.append(entri)
    return tumpukan


def tulisan_untuk_dibatalkan(jalur):
    """Tulisan MCP yang akan dibatalkan rollback berikutnya, atau None."""
    tumpukan = tumpukan_tulisan(jalur)
    return tumpukan[-1] if tumpukan else None
