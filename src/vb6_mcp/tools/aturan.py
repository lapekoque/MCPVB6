"""P3: aturan hasil belajar (`learned_rules`, spesifikasi §8 C4; rancangan docs/RANCANGAN_P3.md, keputusan
pengguna 10-12-2026 "1 ya 2 ya 3 3 4 ya 5 ya").

Dua jenis aturan:
- dialog_ide: dialog IDE (saat IDE design) yang ditutup AI dengan dialog_respond -> tombol yang sama
  ditekan otomatis oleh muat ulang / vb6_open_designer setelah aturan aktif.
- cara_klik: kelas kontrol yang tidak menanggapi click biasa (AI lalu memakai physical=true pada HWND yang
  sama) -> click biasa ke kelas itu otomatis memakai klik fisik setelah aturan aktif (C5/C7 tetap di broker).

Pagar (di KODE, bukan di file aturan, jadi file yang diubah tidak bisa melonggarkannya):
- aturan baru = kandidat (enabled false); aktif sendiri setelah AMBANG_AKTIF kali lolos berturut-turut;
  sekali gagal -> kembali kandidat (lolos = 0);
- hanya aksi non-perusak: Cancel/No/Close/Batal/Tidak, atau OK pada dialog satu tombol. Yes/OK/Save/Retry
  pada dialog pilihan, dialog "Save changes", dialog yang menyebut kata aksi data: TIDAK PERNAH menjadi aturan,
  dan diperiksa ulang saat aturan akan dipakai;
- dialog hanya dipelajari saat IDE design (bukan dialog aplikasi berjalan) -> tanpa data pasien (C6);
  pesan disimpan 80 huruf pertama saja.
File: aturan\\learned_rules.json di repo (masuk git, perubahan terlihat di git diff). AI tidak punya aksi
"enable" (tool learned_rules hanya list/disable/delete).
Dipanggil dari: server.py, tools/muat_ulang.py, tools/navigasi.py.
"""

import json
import os
import re
import secrets
import tempfile
import time
from datetime import date

from vb6_mcp.core.konfigurasi import FOLDER_MCP, baca_konfigurasi

FILE_ATURAN = FOLDER_MCP / "aturan" / "learned_rules.json"
AMBANG_AKTIF = 3                 # keputusan pengguna no 3
PESAN_MAKS = 80
TOMBOL_AMAN = {"cancel", "no", "close", "batal", "tidak", "tutup"}
JEDA_KLIK_FISIK_DETIK = 60       # click biasa lalu physical=true pada HWND sama dalam 60 dtk = click biasa gagal

_klik_biasa_terakhir = {}        # hwnd -> (kelas, waktu)


# ---------------------------------------------------------------- file
def muat():
    try:
        return json.loads(FILE_ATURAN.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def simpan(aturan):
    FILE_ATURAN.parent.mkdir(parents=True, exist_ok=True)
    teks = json.dumps(aturan, ensure_ascii=False, indent=1)
    fd, sementara = tempfile.mkstemp(dir=FILE_ATURAN.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as berkas:
        berkas.write(teks + "\n")
    os.replace(sementara, FILE_ATURAN)


# ---------------------------------------------------------------- pagar
def _bersih(teks):
    return (teks or "").replace("&", "").strip().lower()


def alasan_tidak_aman(dialog, tombol):
    """None bila (dialog, tombol) boleh menjadi aturan; selain itu alasan penolakannya."""
    t = _bersih(tombol)
    semua = [_bersih(x["teks"] if isinstance(x, dict) else x) for x in dialog.get("tombol", [])]
    pesan = " ".join(dialog.get("pesan") or []).lower()
    if "save changes" in pesan or "simpan perubahan" in pesan:
        return "dialog 'Save changes' tidak pernah dijawab aturan"
    kata = baca_konfigurasi()["safety_guardrails"]["data_action_words"]
    if any(re.search(rf"\b{re.escape(k.lower())}\b", pesan) for k in kata):
        return "pesan dialog menyebut aksi data (C5)"
    if t in TOMBOL_AMAN or (t == "ok" and len(semua) == 1):
        return None
    return f"tombol '{tombol}' bukan aksi non-perusak (hanya Cancel/No/Close, atau OK pada dialog satu tombol)"


def kunci_dialog(dialog):
    return {"judul": dialog.get("judul", ""), "jenis": dialog.get("jenis", ""),
            "tombol": sorted(_bersih(x["teks"] if isinstance(x, dict) else x) for x in dialog.get("tombol", [])),
            "pesan_awal": " ".join(dialog.get("pesan") or [])[:PESAN_MAKS]}


def _hari_ini():
    return date.today().isoformat()


def _perbarui(aturan, kunci, aksi, jenis, berhasil):
    """Tambah lolos / reset satu aturan (dibuat sebagai kandidat bila belum ada). Mengembalikan aturan itu."""
    cocok = next((a for a in aturan if a["jenis"] == jenis and a["cocok"] == kunci and a["aksi"] == aksi), None)
    if cocok is None:
        if not berhasil:
            return None
        cocok = {"id": f"{jenis[0]}-{secrets.token_hex(3)}", "jenis": jenis, "enabled": False, "lolos": 0,
                 "gagal": 0, "cocok": kunci, "aksi": aksi, "dicatat": _hari_ini()}
        aturan.append(cocok)
    if berhasil:
        cocok["lolos"] += 1
        cocok["terakhir_lolos"] = _hari_ini()
        if cocok["lolos"] >= AMBANG_AKTIF and not cocok["enabled"]:
            cocok["enabled"], cocok["aktif_sejak"] = True, _hari_ini()
    else:
        cocok["gagal"] += 1
        cocok["lolos"], cocok["enabled"] = 0, False
    return cocok


# ---------------------------------------------------------------- dialog IDE
def catat_dialog(dialog, tombol, berhasil):
    """Catat satu kejadian: dialog IDE (design) ditutup dengan `tombol`; berhasil = dialog benar-benar tertutup."""
    if alasan_tidak_aman(dialog, tombol):
        return None
    aturan = muat()
    hasil = _perbarui(aturan, kunci_dialog(dialog), {"tekan": _bersih(tombol)}, "dialog_ide", berhasil)
    simpan(aturan)
    return hasil


def aturan_dialog(dialog):
    """Aturan AKTIF yang cocok dengan dialog ini, atau None. Pagar diperiksa ulang (file bisa diubah)."""
    kunci = kunci_dialog(dialog)
    for a in muat():
        if a.get("enabled") and a["jenis"] == "dialog_ide" and a["cocok"] == kunci:
            if alasan_tidak_aman(dialog, a["aksi"]["tekan"]) is None:
                return a
    return None


def tangani_dengan_aturan(dialog_ide, tekan, masih_ada):
    """Tekan dialog yang punya aturan aktif. `tekan(dialog, tombol)` menekan; `masih_ada(dialog)` -> bool.
    Mengembalikan (yang_ditangani, sisa)."""
    ditangani, sisa = [], []
    for d in dialog_ide:
        a = aturan_dialog(d)
        if a is None:
            sisa.append(d)
            continue
        tombol = next(t["teks"] for t in d["tombol"] if _bersih(t["teks"]) == a["aksi"]["tekan"])
        tekan(d, tombol)
        time.sleep(0.5)
        berhasil = not masih_ada(d)
        catat_dialog(d, tombol, berhasil)
        ditangani.append({"aturan": a["id"], "judul": d["judul"], "tombol": tombol, "berhasil": berhasil})
        if not berhasil:
            sisa.append(d)
    return ditangani, sisa


# ---------------------------------------------------------------- cara klik
def catat_klik_biasa(hwnd, kelas):
    _klik_biasa_terakhir[int(hwnd)] = (kelas, time.monotonic())


def catat_klik_fisik(hwnd, kelas, berhasil):
    """physical=true setelah click biasa pada HWND sama (≤60 dtk) = click biasa tidak berpengaruh."""
    lama = _klik_biasa_terakhir.pop(int(hwnd), None)
    if not lama or lama[0] != kelas or time.monotonic() - lama[1] > JEDA_KLIK_FISIK_DETIK:
        return None
    aturan = muat()
    hasil = _perbarui(aturan, {"kelas": kelas}, {"klik": "fisik"}, "cara_klik", berhasil)
    simpan(aturan)
    return hasil


def aturan_klik(kelas):
    return next((a for a in muat() if a.get("enabled") and a["jenis"] == "cara_klik"
                 and a["cocok"] == {"kelas": kelas}), None)


# ---------------------------------------------------------------- sambungan ke tool
def _status_ide_pid(pid):
    from vb6_mcp.tools import inspeksi
    # termasuk_tersembunyi=False sudah menyertakan IDE yang diminimize; hindari >64 KB di pipe.
    r = inspeksi.vb6_windows(False)
    return next((i["status"] for i in r["hasil"]["ide"] if i["pid"] == pid), None) if r["ok"] else None


def _dialog(hwnd):
    from vb6_mcp.tools import inspeksi
    r = inspeksi.dialogs()
    return next((d for d in r["hasil"] if d["hwnd"] == int(hwnd)), None) if r["ok"] else None


def jawab_dialog_dan_belajar(hwnd, tombol):
    """dialog_respond + catat aturan calon bila dialog milik IDE design dan tertutup sesudahnya."""
    from vb6_mcp.tools import inspeksi
    dialog = _dialog(hwnd)
    # status IDE dibaca SEBELUM menekan (saat dialog menutup, status bisa belum terbaca; terbukti lanjutan 31)
    saat_design = bool(dialog) and _status_ide_pid(dialog.get("pid")) == "design"
    jawaban = inspeksi.tunggu_izin(inspeksi.dialog_respond(hwnd, tombol))
    if not (jawaban.get("ok") and saat_design):
        return jawaban
    batas = time.monotonic() + 2.0
    while time.monotonic() < batas and _dialog(hwnd):
        time.sleep(0.3)
    try:
        hasil = catat_dialog(dialog, tombol, _dialog(hwnd) is None)
    except OSError:
        hasil = None  # gagal menulis file aturan tidak boleh menggagalkan tool
    if hasil:
        jawaban["aturan"] = {"id": hasil["id"], "enabled": hasil["enabled"], "lolos": hasil["lolos"]}
    return jawaban


def klik_dan_belajar(hwnd, x=None, y=None, fisik=False):
    """click + aturan cara_klik: aturan aktif -> fisik otomatis; physical sesudah click biasa -> dicatat."""
    import win32gui

    from vb6_mcp.tools import inspeksi
    try:
        kelas = win32gui.GetClassName(int(hwnd))
    except Exception:
        kelas = None
    dipakai = None
    if not fisik and kelas:
        dipakai = aturan_klik(kelas)
        fisik = dipakai is not None
    jawaban = inspeksi.tunggu_izin(inspeksi.click(hwnd, x, y, fisik))
    if dipakai:
        jawaban["aturan_dipakai"] = dipakai["id"]
    elif kelas and jawaban.get("ok"):
        try:
            if fisik:
                hasil = catat_klik_fisik(hwnd, kelas, True)
                if hasil:
                    jawaban["aturan"] = {"id": hasil["id"], "enabled": hasil["enabled"], "lolos": hasil["lolos"]}
            else:
                catat_klik_biasa(hwnd, kelas)
        except OSError:
            pass
    return jawaban


# ---------------------------------------------------------------- tool
def learned_rules(aksi="list", id_aturan=None):
    aturan = muat()
    if aksi == "list":
        return {"ok": True, "hasil": {"file": str(FILE_ATURAN), "ambang_aktif": AMBANG_AKTIF, "aturan": aturan}}
    if aksi not in ("disable", "delete"):
        return {"ok": False, "galat": "action harus list, disable, atau delete (AI tidak bisa menyalakan aturan)."}
    cocok = next((a for a in aturan if a["id"] == id_aturan), None)
    if cocok is None:
        return {"ok": False, "galat": f"Aturan '{id_aturan}' tidak ada."}
    if aksi == "disable":
        cocok["enabled"], cocok["lolos"] = False, 0
    else:
        aturan.remove(cocok)
    simpan(aturan)
    return {"ok": True, "hasil": {"aksi": aksi, "id": id_aturan}}
