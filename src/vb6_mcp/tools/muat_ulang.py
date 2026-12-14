"""Muat ulang project di IDE VB6 setelah MCP menulis file (rancangan P2-5, spesifikasi §8 C1).

Spike P2-0: IDE tidak memuat ulang file yang diubah dari luar (F5 = properti baru + kode lama).
Cara yang terbukti: buka ulang project (Ctrl+O -> isi path .vbp -> Open), hanya saat IDE `design`.

Pagar:
- IDE `run`/`break`: dihentikan otomatis lewat `Run > End` sebelum muat ulang.
- IDE diminimize, atau sedang ada dialog -> tidak dimuat ulang, dilaporkan.
- Dialog "Save changes ...?" (IDE punya perubahan belum disimpan) -> MCP menekan Cancel, lapor.
  MCP TIDAK PERNAH menjawab Yes/No sendiri: Yes menimpa tulisan MCP dengan versi lama di memori
  IDE, No membuang ketikan programmer.
- Dialog SourceSafe yang sudah dikenal: Login -> Cancel; "Add this project to SourceSafe?" -> No.
- Dialog lain -> dibiarkan, dilaporkan agar AI/pengguna memutuskan.
Semua aksi lewat broker (keys/set_text/dialog_respond yang sudah ada; tanpa operasi broker baru).
Dipanggil dari: tools/berkas.py, server.py.
"""

import os
import re
import time
from pathlib import Path

from vb6_mcp.core import io_vb6, penjaga
from vb6_mcp.tools import aturan, inspeksi, navigasi

POLA_NAMA = re.compile(r'^Name="([^"]*)"', re.MULTILINE)
COBA_KEYS = 4             # C7: keys ditolak saat pengguna aktif; dicoba ulang tiap 1 dtk
TUNGGU_STOP = 3.0
TUNGGU_DIALOG = 4.0
TUNGGU_SELESAI = 6.0      # total terburuk ±14 dtk (C8 ≤15 dtk)
BATAS_MULAI_BUKA_KEMBALI = 6.0  # membuka kembali satu jendela ±5,5 dtk: hanya dimulai sebelum detik ke-6 (uji: 2 jendela = 14,4 dtk, terlalu mepet)


def _relatif_sama(a, b):
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def project_pemuat(berkas):
    """[(jalur .vbp, nama project)] di folder terdaftar yang memuat file ini (atau file itu .vbp-nya)."""
    berkas = Path(berkas)
    akar = penjaga.akar_project(berkas)
    hasil = []
    for vbp in sorted(akar.rglob("*.vbp")):
        if any(bagian.lower() in (".backup_mcp", ".git") for bagian in vbp.relative_to(akar).parts):
            continue
        try:
            teks = io_vb6.dekode(io_vb6.baca_byte(vbp))
        except (io_vb6.BukanFileTeks, OSError):
            continue
        nama = POLA_NAMA.search(teks)
        if not nama:
            continue
        memuat = _relatif_sama(vbp, berkas) or any(_relatif_sama(f, berkas) for f in file_komponen(vbp, teks))
        if memuat:
            hasil.append((vbp, nama.group(1)))
    return hasil


def file_komponen(vbp, teks=None):
    """Jalur file komponen (Form/Module/Class/...) yang disebut .vbp, sesuai urutan di .vbp."""
    return io_vb6.komponen_vbp(vbp, teks)


def nama_project(vbp):
    """Isi Name="..." di .vbp, atau None."""
    cocok = POLA_NAMA.search(io_vb6.dekode(io_vb6.baca_byte(Path(vbp))))
    return cocok.group(1) if cocok else None


def dialog_milik(pid):
    """Dialog milik proses IDE. Dicoba ulang bila gagal sekejap (dialog hancur saat sedang dibaca)."""
    for coba in range(3):
        jawaban = inspeksi.dialogs()
        if jawaban["ok"]:
            return [d for d in jawaban["hasil"] if d.get("pid") == pid]
        time.sleep(0.3)
    raise RuntimeError(jawaban["galat"])


def _tombol(dialog, teks):
    teks = teks.lower()
    return next((t for t in dialog["tombol"] if t["teks"].lower().replace("&", "") == teks), None)


def _tekan(dialog, teks):
    jawaban = inspeksi.dialog_respond(dialog["hwnd"], teks)
    if not jawaban["ok"]:
        raise RuntimeError(f"Gagal menekan '{teks}' di dialog '{dialog['judul']}': {jawaban['galat']}")


def _ringkas(dialog):
    return {"hwnd": dialog["hwnd"], "judul": dialog["judul"], "pesan": dialog["pesan"],
            "tombol": [t["teks"] for t in dialog["tombol"]]}


def _dialog_simpan(dialog):
    pesan = " ".join(dialog.get("pesan", [])).lower()
    return "save changes" in pesan or "simpan perubahan" in pesan


def pakai_aturan(laporan, pid, dialog_kini):
    """P3: dialog yang punya aturan AKTIF (learned_rules) ditekan otomatis & dicatat di laporan. Sisa dikembalikan."""
    if not dialog_kini:
        return dialog_kini
    ditangani, sisa = aturan.tangani_dengan_aturan(
        dialog_kini, _tekan, lambda d: any(x["hwnd"] == d["hwnd"] for x in dialog_milik(pid)))
    if ditangani:
        laporan.setdefault("aturan_dipakai", []).extend(ditangani)
    return sisa


def tangani_sourcesafe(dialog):
    """Dialog SourceSafe yang sudah dikenal (CLAUDE.md jebakan). True bila sudah ditangani."""
    pesan = " ".join(dialog.get("pesan", [])).lower()
    if "add this project to sourcesafe" in pesan and _tombol(dialog, "no"):
        _tekan(dialog, "No")
        return True
    if dialog.get("jenis") == "sourcesafe" and _tombol(dialog, "cancel"):
        _tekan(dialog, "Cancel")
        return True
    return False


def ide_project(nama_project):
    # termasuk_tersembunyi=False sudah menyertakan IDE yang diminimize di hasil['ide'];
    # True memicu pesan >64 KB di named pipe saat beberapa IDE VB6 terbuka bersamaan.
    jawaban = inspeksi.vb6_windows(False)
    if not jawaban["ok"]:
        raise RuntimeError(jawaban["galat"])
    return [i for i in jawaban["hasil"]["ide"] if (i.get("project") or "").lower() == nama_project.lower()]


def _tekan_ctrl_o(ide):
    """Minta IDE membuka dialog Open Project. Urutan cara: Ctrl+O sebagai pesan (keyboard sendiri MCP, fokus
    pengguna tidak diambil) -> menu File > Open Project lewat UI Automation (fokus dikembalikan) -> Ctrl+O
    fisik (C7, dicoba ulang saat pengguna aktif). Selesai begitu dialog apa pun milik IDE muncul."""
    hwnd, pid = ide["hwnd"], ide["pid"]

    def muncul(batas_detik):
        batas = time.monotonic() + batas_detik
        while time.monotonic() < batas:
            time.sleep(0.2)
            if dialog_milik(pid):
                return True
        return False

    jawaban = inspeksi.keys(hwnd, "^o", "pesan")
    if jawaban["ok"] and muncul(2.0):
        return "pesan"
    jawaban = inspeksi.menu_ide(hwnd, ["File", "Open Project"])
    if jawaban["ok"] and muncul(2.0):
        return "menu"
    galat = jawaban.get("galat")
    for _ in range(COBA_KEYS):
        jawaban = inspeksi.keys(hwnd, "^o", "fisik")
        if jawaban["ok"]:
            return "fisik"
        galat = jawaban["galat"]
        if "Pengguna sedang memakai" not in galat:
            break
        time.sleep(1.0)
    raise RuntimeError(f"Ctrl+O ke IDE gagal: {galat}")


def _buka_kembali(laporan, ide, nama_project, jendela_tadi, mulai):
    """Buka lagi jendela desain/kode yang tertutup oleh muat ulang, desain dulu, selama sisa waktu
    panggilan cukup (C8 ≤15 dtk; satu jendela ±6 dtk). Sisanya dilaporkan (vb6_open_designer)."""
    urut = sorted(dict.fromkeys(jendela_tadi), key=lambda kj: kj[1] == "Code")
    dibuka, belum = [], []
    for komponen, jenis in urut:
        if time.monotonic() - mulai > BATAS_MULAI_BUKA_KEMBALI:
            belum.append(f"{komponen} ({jenis})")
            continue
        try:
            dibuka.append(navigasi.buka_jendela(ide, nama_project, komponen, jenis))
        except navigasi.NavigasiGagal as galat:
            belum.append(f"{komponen} ({jenis}): {galat}")
    if dibuka:
        laporan["jendela_dibuka_kembali"] = dibuka
    if belum:
        laporan["jendela_belum_dibuka"] = belum
        laporan["catatan"] = "Jendela yang belum dibuka kembali: buka dengan vb6_open_designer."


def _hentikan_run(ide, nama_project):
    """Hentikan program VB6 yang sedang run/break lewat Run > End lalu tunggu IDE kembali ke `design`."""
    jawaban = inspeksi.menu_ide(ide["hwnd"], ["Run", "End"])
    if not jawaban["ok"]:
        return False, None, jawaban.get("galat", "gagal Run > End")
    batas = time.monotonic() + TUNGGU_STOP
    terakhir = ide
    while time.monotonic() < batas:
        time.sleep(0.2)
        daftar = ide_project(nama_project)
        if not daftar:
            return False, terakhir, "IDE tidak ditemukan setelah Run > End."
        terakhir = daftar[0]
        if terakhir.get("status") == "design":
            return True, terakhir, None
    return False, terakhir, "IDE belum kembali ke design setelah Run > End."


def muat_ulang(jalur_vbp, nama_project):
    """Buka ulang satu project di IDE yang sedang memuatnya. Mengembalikan dict laporan (tidak raise)."""
    mulai = time.monotonic()
    laporan = {"project": nama_project, "vbp": str(jalur_vbp), "dimuat_ulang": False}
    try:
        ide = ide_project(nama_project)
        if not ide:
            laporan["alasan"] = "Project tidak sedang terbuka di IDE VB6; tidak perlu dimuat ulang."
            laporan["perlu_tindakan"] = False
            return laporan
        laporan["perlu_tindakan"] = True
        if len(ide) > 1:
            laporan["alasan"] = (f"Ada {len(ide)} IDE dengan project '{nama_project}'; MCP tidak menebak. "
                                 "Muat ulang manual di IDE yang benar (File > Open Project).")
            return laporan
        ide = ide[0]
        laporan["ide"] = {"hwnd": ide["hwnd"], "pid": ide["pid"], "status": ide["status"]}
        if ide.get("diminimize"):
            laporan["alasan"] = "IDE sedang diminimize; minta pengguna memulihkannya, lalu panggil vb6_reload_project."
            return laporan
        if ide["status"] in ("run", "break"):
            status_awal = ide["status"]
            berhasil, ide_kini, alasan = _hentikan_run(ide, nama_project)
            if not berhasil:
                if ide_kini:
                    laporan["ide"] = {"hwnd": ide_kini["hwnd"], "pid": ide_kini["pid"], "status": ide_kini["status"]}
                laporan["alasan"] = (f"IDE sedang {status_awal} dan gagal dihentikan otomatis ({alasan}). "
                                     "Hentikan program dulu, lalu panggil vb6_reload_project.")
                return laporan
            laporan["dihentikan_otomatis"] = status_awal
            ide = ide_kini
            laporan["ide"] = {"hwnd": ide["hwnd"], "pid": ide["pid"], "status": ide["status"]}
        elif ide["status"] != "design":
            laporan["alasan"] = (f"IDE sedang {ide['status']}. Hentikan program dulu (IDE design), lalu panggil "
                                 "vb6_reload_project. Sampai itu, IDE masih memakai kode LAMA.")
            return laporan
        ada = pakai_aturan(laporan, ide["pid"], dialog_milik(ide["pid"]))
        if ada:
            laporan["alasan"] = "IDE sedang menampilkan dialog; selesaikan dulu (dialogs/dialog_respond)."
            laporan["dialog"] = [_ringkas(d) for d in ada]
            return laporan

        try:  # jendela desain/kode yang terbuka: dibuka kembali sesudah muat ulang (lanjutan 28)
            jendela_tadi = navigasi.jendela_terbuka(ide["hwnd"], nama_project)
        except navigasi.NavigasiGagal:
            jendela_tadi = []
        laporan["cara_buka"] = _tekan_ctrl_o(ide)
        batas = time.monotonic() + TUNGGU_DIALOG
        buka = None
        while time.monotonic() < batas and buka is None:
            time.sleep(0.3)
            for d in dialog_milik(ide["pid"]):
                if d["judul"] == "Open Project":
                    buka = d
                elif _dialog_simpan(d):
                    _tekan(d, "Cancel")
                    laporan["alasan"] = ("IDE punya perubahan BELUM DISIMPAN. MCP menekan Cancel (tidak menjawab "
                                         "Yes/No). Minta programmer menyimpan atau membuang perubahannya, lalu "
                                         "panggil vb6_reload_project.")
                    laporan["dialog_dibatalkan"] = _ringkas(d)
                    return laporan
        if buka is None:
            laporan["alasan"] = "Dialog Open Project tidak muncul setelah Ctrl+O."
            return laporan

        if len(buka["isian"]) != 1:
            _tekan(buka, "Cancel")
            laporan["alasan"] = "Bentuk dialog Open Project tidak dikenal (isian bukan satu); dibatalkan."
            return laporan
        isi = inspeksi.set_text(buka["isian"][0]["hwnd"], str(jalur_vbp))
        if not isi["ok"]:
            _tekan(buka, "Cancel")
            laporan["alasan"] = f"Gagal mengisi path .vbp: {isi['galat']}"
            return laporan
        _tekan(buka, "Open")

        batas = time.monotonic() + TUNGGU_SELESAI
        ditangani = []
        while time.monotonic() < batas:
            time.sleep(0.4)
            dialog_kini = dialog_milik(ide["pid"])
            lain = []
            for d in dialog_kini:
                if _dialog_simpan(d):
                    _tekan(d, "Cancel")
                    sisa = [x for x in dialog_milik(ide["pid"]) if x["judul"] == "Open Project"]
                    for x in sisa:
                        _tekan(x, "Cancel")
                    laporan["alasan"] = ("IDE punya perubahan BELUM DISIMPAN. MCP menekan Cancel (tidak menjawab "
                                         "Yes/No), project lama tetap terbuka. Minta programmer menyimpan atau "
                                         "membuang perubahannya, lalu panggil vb6_reload_project.")
                    laporan["dialog_dibatalkan"] = _ringkas(d)
                    return laporan
                if tangani_sourcesafe(d):
                    ditangani.append(_ringkas(d))
                    break
                if d["judul"] != "Open Project":  # Open Project yang masih menutup: tunggu saja
                    lain.append(d)
            else:
                lain = pakai_aturan(laporan, ide["pid"], lain)
                if lain:
                    laporan["alasan"] = "Muncul dialog yang tidak dikenal saat membuka project; dibiarkan untuk diputuskan."
                    laporan["dialog"] = [_ringkas(d) for d in lain]
                    return laporan
                ide_baru = ide_project(nama_project)
                if not dialog_kini and ide_baru and ide_baru[0]["status"] == "design":
                    laporan["dimuat_ulang"] = True
                    laporan["ide"] = {"hwnd": ide_baru[0]["hwnd"], "pid": ide_baru[0]["pid"], "status": "design"}
                    if ditangani:
                        laporan["dialog_sourcesafe_ditangani"] = ditangani
                    _buka_kembali(laporan, ide_baru[0], nama_project, jendela_tadi, mulai)
                    return laporan
        laporan["alasan"] = "Project belum terbuka kembali dalam batas waktu; periksa IDE (vb6_windows/dialogs)."
        return laporan
    except RuntimeError as galat:
        laporan["alasan"] = str(galat)
        return laporan


def muat_ulang_untuk_file(berkas):
    """Muat ulang setiap project (di folder terdaftar) yang memuat file ini. Daftar laporan."""
    return [muat_ulang(vbp, nama) for vbp, nama in project_pemuat(berkas)]
