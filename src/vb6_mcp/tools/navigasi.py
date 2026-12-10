"""Navigasi IDE & kode VB6 (lanjutan 28, sesudah kerja nyata kotak Obat):
- vb6_open_designer: buka jendela desain/kode satu komponen di IDE, agar pengguna bisa melihat
  AI bekerja ("kok kamu saat design ga buka form designnnya?", 10-12-2026).
- vb6_procedures: daftar prosedur satu file, atau isi satu prosedur bernomor baris (hemat baca:
  file besar tidak perlu dibaca utuh). Hash dicatat sama seperti vb6_read_file, jadi vb6_edit_file
  boleh langsung dipakai sesudahnya.

Cara membuka jendela: pilih komponen di pohon Project Explorer (SysTreeView32 di jendela kelas PROJECT):
{HOME}{VK_MULTIPLY} (buka semua cabang), ketik nama komponen (pencarian ketik TreeView); lalu Shift+F7
(View Object) / F7 (View Code) ke jendela utama IDE. Sejak lanjutan 35 semuanya KEYBOARD SENDIRI MCP
(tombol sebagai pesan, fokus pengguna tidak diambil); bila jendela tidak muncul: menu View lewat UI
Automation (fokus dikembalikan), lalu keyboard fisik (C7) sebagai cadangan terakhir.
Dipanggil dari: server.py, tools/muat_ulang.py.
"""

import re
import time

from vb6_mcp.core import io_vb6, penjaga
from vb6_mcp.tools import berkas, inspeksi

POLA_VB_NAME = re.compile(r'^Attribute VB_Name = "([^"]+)"', re.MULTILINE)
# Judul jendela anak IDE: "<Project> - <Komponen> (Form)" / "(Code)" / "(UserControl)" ...
# Jendela yang dimaksimalkan berjudul TANPA "<Project> - " (terbukti lanjutan 28).
POLA_JUDUL = re.compile(r"^(?:(?P<project>.+?) - )?(?P<komponen>\w+) \((?P<jenis>Form|Code|UserControl|"
                        r"PropertyPage|UserDocument)\)$")
JENIS_DESAIN = {".frm": "Form", ".ctl": "UserControl", ".pag": "PropertyPage", ".dob": "UserDocument"}
COBA_KEYS = 6             # C7: keys ditolak saat pengguna (atau keys sebelumnya) masih "aktif"
JEDA_COBA = 0.7
TUNGGU_JENDELA = 3.0

POLA_AWAL = re.compile(r"^\s*(?:(?P<lingkup>Public|Private|Friend)\s+)?(?:Static\s+)?"
                       r"(?P<jenis>Sub|Function|Property\s+(?:Get|Let|Set))\s+(?P<nama>\w+)\s*\(",
                       re.IGNORECASE)
POLA_AKHIR = re.compile(r"^\s*End\s+(Sub|Function|Property)\b", re.IGNORECASE)


class NavigasiGagal(Exception):
    """Jendela tidak bisa dibuka (pesan langsung untuk AI)."""


# ---------------------------------------------------------------- jendela IDE
def _keys_sabar(hwnd, tombol, cara="pesan"):
    galat = None
    for _ in range(COBA_KEYS):
        jawaban = inspeksi.keys(hwnd, tombol, cara)
        if jawaban["ok"]:
            return
        galat = jawaban["galat"]
        if "Pengguna sedang memakai" not in galat:
            break
        time.sleep(JEDA_COBA)
    raise NavigasiGagal(f"keys {tombol!r} gagal: {galat}")


def _kontrol(hwnd_ide, kedalaman):
    jawaban = inspeksi.inspect_window(hwnd_ide, kedalaman)
    if not jawaban["ok"]:
        raise NavigasiGagal(jawaban["galat"])
    return jawaban["hasil"]["kontrol"]


def jendela_terbuka(hwnd_ide, nama_project):
    """[(komponen, jenis)] jendela desain/kode yang sedang terbuka di IDE untuk project ini."""
    hasil = []
    for k in _kontrol(hwnd_ide, 2):
        cocok = POLA_JUDUL.match(k.get("teks") or "")
        if cocok and (cocok["project"] or nama_project).lower() == nama_project.lower():
            hasil.append((cocok["komponen"], cocok["jenis"]))
    return hasil


def _pohon_project(hwnd_ide):
    kontrol = _kontrol(hwnd_ide, 3)
    wadah = [k["hwnd"] for k in kontrol if k["kelas"] == "PROJECT"]
    pohon = [k for k in kontrol if k["kelas"] == "SysTreeView32" and k.get("induk") in wadah]
    return pohon[0]["hwnd"] if pohon else None


def _tunggu_jendela(ide, nama_project, komponen, jenis, batas_detik):
    batas = time.monotonic() + batas_detik
    while time.monotonic() < batas:
        time.sleep(0.3)
        if (komponen.lower(), jenis) in [(k.lower(), j) for k, j in jendela_terbuka(ide["hwnd"], nama_project)]:
            return True
    return False


def _pilih_di_pohon(ide, komponen, cara):
    pohon = _pohon_project(ide["hwnd"])
    if pohon is None:  # Project Explorer ditutup pengguna: buka dengan Ctrl+R (atau menu View)
        _keys_sabar(ide["hwnd"], "^r", cara)
        time.sleep(0.5)
        pohon = _pohon_project(ide["hwnd"])
        if pohon is None and cara == "pesan":
            inspeksi.menu_ide(ide["hwnd"], ["View", "Project Explorer"])
            time.sleep(0.5)
            pohon = _pohon_project(ide["hwnd"])
        if pohon is None:
            raise NavigasiGagal("Jendela Project Explorer tidak ditemukan (Ctrl+R tidak memunculkannya).")
    _keys_sabar(pohon, "{HOME}{VK_MULTIPLY}", cara)
    _keys_sabar(pohon, komponen, cara)
    return pohon


def buka_jendela(ide, nama_project, komponen, jenis):
    """Buka jendela desain (jenis Form/UserControl/...) atau kode (jenis 'Code') di IDE `ide`.

    Urutan cara: tombol-pesan (tanpa fokus) -> menu View lewat UI Automation (fokus dikembalikan)
    -> keyboard fisik (C7). Mengembalikan judul jendela yang terbuka. Raise NavigasiGagal bila tidak bisa.
    """
    judul = f"{nama_project} - {komponen} ({jenis})"
    tombol = "{F7}" if jenis == "Code" else "+{F7}"
    _pilih_di_pohon(ide, komponen, "pesan")
    _keys_sabar(ide["hwnd"], tombol, "pesan")
    if _tunggu_jendela(ide, nama_project, komponen, jenis, 1.5):
        return judul
    menu = inspeksi.menu_ide(ide["hwnd"], ["View", "Code" if jenis == "Code" else "Object"])
    if menu["ok"] and _tunggu_jendela(ide, nama_project, komponen, jenis, 1.5):
        return judul + " (lewat menu)"
    pohon = _pilih_di_pohon(ide, komponen, "fisik")
    _keys_sabar(pohon, tombol, "fisik")
    if _tunggu_jendela(ide, nama_project, komponen, jenis, TUNGGU_JENDELA):
        return judul + " (lewat keyboard fisik)"
    raise NavigasiGagal(f"Jendela '{komponen} ({jenis})' tidak muncul. Mungkin nama komponen tidak ditemukan "
                        "di Project Explorer (nama di IDE bisa berbeda dengan file bila ada perubahan belum disimpan); "
                        "periksa dengan capture_window.")

def _komponen_dari_file(berkas_vb6):
    cocok = POLA_VB_NAME.search(io_vb6.dekode(io_vb6.baca_byte(berkas_vb6)))
    if not cocok:
        raise NavigasiGagal(f"{berkas_vb6.name} tidak punya 'Attribute VB_Name'; bukan komponen VB6.")
    return cocok.group(1)


def vb6_open_designer(jalur, tampilan="desain"):
    """Buka jendela desain (tampilan='desain') atau kode (tampilan='kode') file VB6 di IDE."""
    from vb6_mcp.tools import muat_ulang  # hindari impor melingkar
    try:
        berkas_vb6 = penjaga.periksa_jalur(jalur)
        akhiran = berkas_vb6.suffix.lower()
        if tampilan not in ("desain", "kode"):
            raise NavigasiGagal("view harus 'desain' atau 'kode'.")
        if tampilan == "desain" and akhiran not in JENIS_DESAIN:
            raise NavigasiGagal(f"File {akhiran} tidak punya desain; pakai view='kode'.")
        jenis = JENIS_DESAIN[akhiran] if tampilan == "desain" else "Code"
        komponen = _komponen_dari_file(berkas_vb6)
        project = muat_ulang.project_pemuat(berkas_vb6)
        if not project:
            raise NavigasiGagal("File ini tidak dimuat project (.vbp) mana pun di folder terdaftar.")
        terbuka = []
        for _vbp, nama in project:
            terbuka += [(nama, i) for i in muat_ulang.ide_project(nama)]
        if not terbuka:
            raise NavigasiGagal("Project file ini tidak sedang terbuka di IDE VB6.")
        if len(terbuka) > 1:
            raise NavigasiGagal(f"Ada {len(terbuka)} IDE yang memuat file ini; MCP tidak menebak.")
        nama, ide = terbuka[0]
        if ide.get("diminimize"):
            raise NavigasiGagal("IDE sedang diminimize; minta pengguna memulihkan jendelanya (C7).")
        if ide["status"] != "design":
            raise NavigasiGagal(f"IDE sedang {ide['status']}; jendela hanya dibuka saat design.")
        if muat_ulang.pakai_aturan({}, ide["pid"], muat_ulang.dialog_milik(ide["pid"])):
            raise NavigasiGagal("IDE sedang menampilkan dialog; selesaikan dulu (dialogs/dialog_respond).")
        judul = buka_jendela(ide, nama, komponen, jenis)
    except (penjaga.JalurDitolak, io_vb6.BukanFileTeks, OSError, NavigasiGagal, RuntimeError) as galat:
        return {"ok": False, "galat": str(galat)}
    return {"ok": True, "hasil": {"jendela": judul, "ide_hwnd": ide["hwnd"],
                                  "saran": "capture_window(ide_hwnd) untuk melihat hasilnya."}}


# ---------------------------------------------------------------- prosedur
def daftar_prosedur(baris):
    """[{nama, jenis, lingkup, baris_awal, baris_akhir}] dari daftar teks baris (nomor mulai 1)."""
    hasil, buka = [], None
    for nomor, teks in enumerate(baris, start=1):
        if buka is None:
            cocok = POLA_AWAL.match(teks)
            if cocok:
                buka = {"nama": cocok["nama"], "jenis": " ".join(cocok["jenis"].split()).title(),
                        "lingkup": (cocok["lingkup"] or "Public").title(), "baris_awal": nomor}
        elif POLA_AKHIR.match(teks):
            buka["baris_akhir"] = nomor
            hasil.append(buka)
            buka = None
    return hasil


def vb6_procedures(jalur, nama=None):
    """Tanpa nama: daftar prosedur + nomor baris. Dengan nama: isi prosedur itu (bernomor baris)."""
    try:
        berkas_vb6 = penjaga.periksa_jalur(jalur)
        data = io_vb6.baca_byte(berkas_vb6)
    except (penjaga.JalurDitolak, io_vb6.BukanFileTeks, OSError) as galat:
        return {"ok": False, "galat": str(galat)}
    baris = [teks for teks, _ujung in io_vb6.pecah_baris(io_vb6.dekode(data))]
    semua = daftar_prosedur(baris)
    hash_file = io_vb6.hash_byte(data)
    if not nama:
        return {"ok": True, "hasil": {"file": str(berkas_vb6), "hash_sha256": hash_file,
                                      "jumlah_baris": len(baris), "prosedur": semua}}
    dipilih = [p for p in semua if p["nama"].lower() == nama.lower()]
    if not dipilih:
        return {"ok": False, "galat": f"Prosedur '{nama}' tidak ada. Panggil tanpa name untuk daftarnya."}
    lebar = len(str(max(p["baris_akhir"] for p in dipilih)))
    bagian = []
    for p in dipilih:  # Property Get/Let/Set bisa bernama sama
        bagian.append("\n".join(f"{n:>{lebar}}\t{baris[n - 1]}" for n in range(p["baris_awal"], p["baris_akhir"] + 1)))
    berkas.catat_baca(berkas_vb6, hash_file)  # syarat vb6_edit_file (sama dengan vb6_read_file)
    return {"ok": True, "hasil": {"file": str(berkas_vb6), "hash_sha256": hash_file, "prosedur": dipilih,
                                  "isi": "\n\n".join(bagian)}}
