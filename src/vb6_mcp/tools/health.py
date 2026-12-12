"""Tool health_check (spesifikasi §6 P1 no. 1, §8 C9, C10).

Memeriksa kesiapan lingkungan sebelum MCP mengendalikan VB6: Python, paket, VB6.EXE,
hak akses (token elevasi), setelan kompatibilitas, broker Admin, DPI, dan sesi RDP.
Hanya membaca; tidak mengubah file, registry, atau jendela apa pun. Target selesai < 2 detik (C8).
Dipanggil dari: server.py (tool MCP) dan jalankan_mcp.py --cek (uji dari terminal).
"""

import os

from vb6_mcp import __version__
from vb6_mcp.core import compat, penjaga
from vb6_mcp.core.konfigurasi import NAMA_PIPE_BROKER, baca_konfigurasi, folder_khusus, sidik_kode
from vb6_mcp.core.pipa import GagalBroker, panggil_broker


def broker_terpasang():
    """True bila mode pakai sudah dipasang (pasang_broker.ps1) di Program Files."""
    return (folder_khusus(0x26) / "vb6-mcp-bundle" / "app" / "manifest.json").is_file()


def _cara_nyalakan():
    if broker_terpasang():
        return ("Start Menu -> Broker VB6 (MCP) -> Yes di UAC (mode pakai). mulai_broker.cmd di repo hanya "
                "untuk menguji broker (mode kembangkan).")
    return "Klik kanan mulai_broker.cmd (C:\\MCPVB6) -> Run as administrator."

# Paket yang dipakai bundle (nama modul untuk import). pyautogui dari spesifikasi §3 TIDAK dipakai:
# klik fisik memakai win32api (core/interaksi.py), jadi tidak diperiksa (lanjutan 32).
PAKET_WAJIB = {
    "mcp": "mcp",
    "pywinauto": "pywinauto",
    "pywin32": "win32api",
    "Pillow": "PIL",
}

# Kelas jendela utama IDE VB6. Proses VB6.EXE tanpa jendela ini (mis. hanya "CompatWindow")
# bukan IDE yang bisa dikendalikan (temuan 06-12-2026).
KELAS_IDE_VB6 = "wndclass_desked_gsk"


def periksa_vb6(jalur_exe):
    """Status VB6.EXE: file ada, setelan registry, dan setiap proses yang sedang berjalan."""
    nama_exe = os.path.basename(jalur_exe)
    daftar_pid = compat.cari_pid(nama_exe)
    kelas_per_pid = compat.kelas_jendela_per_pid(daftar_pid)
    # IDE yang diminimize: jendela utamanya disembunyikan VB6, jadi tidak ada di daftar kelas terlihat
    pid_minimize = compat.pid_ide_diminimize(daftar_pid)

    proses = []
    for pid in daftar_pid:
        kelas = kelas_per_pid.get(pid, [])
        proses.append({
            "pid": pid,
            "elevasi": compat.elevasi_pid(pid),
            "ide": KELAS_IDE_VB6 in kelas or pid in pid_minimize,
            "ide_diminimize": pid in pid_minimize,
            "kelas_jendela": sorted(set(kelas)),
        })

    layers = compat.baca_layers(jalur_exe)
    paksa_admin = any(nilai and "RUNASADMIN" in nilai.upper() for nilai in layers.values())

    return {
        "exe_path": jalur_exe,
        "exe_ada": compat.file_ada(jalur_exe),
        "appcompat_layers": layers,
        "dipaksa_admin": paksa_admin,
        "proses": proses,
        "ide_terbuka": any(p["ide"] for p in proses),
    }


def periksa_broker():
    """Status broker Admin: menyala/mati/sibuk, lalu bila menyala, tanya broker lewat operasi 'ping'."""
    status = {"pipe": NAMA_PIPE_BROKER, "status": compat.status_pipe(NAMA_PIPE_BROKER)}
    if status["status"] != "menyala":
        return status
    try:
        jawaban, pid_broker = panggil_broker("ping")
    except GagalBroker as galat:
        status["status"] = "galat"
        status["galat"] = str(galat)
        return status
    status.update({
        "versi": jawaban.get("versi"),
        "mode": jawaban.get("mode"),
        "elevasi": jawaban.get("elevasi"),
        # Level broker juga dicek dari sisi MCP lewat PID pemilik pipe, tidak hanya percaya jawaban broker
        "elevasi_dicek_mcp": compat.elevasi_pid(pid_broker) if pid_broker else "tidak_terbaca",
        "pid": pid_broker,
        "menyala_sejak": jawaban.get("menyala_sejak"),
        # Broker memuat kode saat menyala; bila kode repo berubah sesudahnya, broker perlu dinyalakan ulang
        "kode_terbaru": jawaban.get("sidik_kode") == sidik_kode(),
    })
    return status


def susun_peringatan(hasil):
    """Daftar peringatan bahasa sederhana dari hasil pemeriksaan, beserta langkah untuk pengguna."""
    peringatan = []
    k = hasil.get("konfigurasi", {})
    if len(k.get("folder_project_terdaftar", [])) <= 1:
        peringatan.append("Belum ada folder project VB6 terdaftar (hanya folder uji). Pengguna menambahkannya di "
                          "PowerShell Admin: powershell -ExecutionPolicy Bypass -File C:\\MCPVB6\\pasang_broker.ps1 "
                          "-TambahFolderProject \"<folder project>\", lalu /mcp Reconnect.")
    for g in k.get("folder_project_ditolak", []):
        peringatan.append(f"Folder project di config broker ditolak: {g}")
    python = hasil["python"]
    if not python["sesuai_spesifikasi"]:
        peringatan.append(
            f"Python {python['versi']} di luar rentang spesifikasi (3.10–3.12). "
            "Jalankan MCP dengan .venv\\Scripts\\python.exe (Python 3.12)."
        )

    kurang = [nama for nama, ada in hasil["paket"].items() if not ada]
    if kurang:
        peringatan.append("Paket belum terpasang: " + ", ".join(kurang) + ".")

    vb6 = hasil["vb6"]
    if not vb6["exe_ada"]:
        peringatan.append(f"VB6.EXE tidak ditemukan di {vb6['exe_path']}. Atur vb6.exe_path di config.json.")

    if hasil["hak_akses"]["uac"].get("naik_admin_tanpa_tanya"):
        peringatan.append(
            "UAC diatur menaikkan hak ke Admin TANPA bertanya (ConsentPromptBehaviorAdmin=0): "
            "program apa pun, termasuk AI, bisa menjadi Admin diam-diam. Saran: setel ke 5 (minta persetujuan)."
        )

    mcp_level = hasil["hak_akses"]["mcp"]
    broker_admin = hasil["broker"].get("elevasi_dicek_mcp") == "admin"
    for proses in vb6["proses"]:
        if proses["ide"] and proses["elevasi"] != mcp_level and not broker_admin:
            peringatan.append(
                f"IDE VB6 (PID {proses['pid']}) berjalan sebagai {proses['elevasi']}, MCP sebagai {mcp_level}: "
                "Windows (UIPI) memblokir kendali langsung. Kendali IDE harus lewat broker Admin (C9)."
            )
        if proses["ide_diminimize"]:
            peringatan.append(
                f"IDE VB6 (PID {proses['pid']}) sedang diminimize: capture_window/keys ke IDE ini ditolak "
                "sampai pengguna memulihkannya dari taskbar (MCP tidak memulihkan sendiri, C7)."
            )

    broker = hasil["broker"]
    if broker["status"] == "galat":
        peringatan.append(f"Broker tidak bisa dipakai: {broker['galat']}")
    elif broker["status"] != "menyala":
        peringatan.append(
            "Broker Admin belum menyala: inspeksi/kendali IDE VB6 belum bisa dipakai. "
            + _cara_nyalakan()
        )
    else:
        if not broker.get("kode_terbaru"):
            if broker.get("mode") == "pakai":
                peringatan.append(
                    "Kode broker TERPASANG berbeda dengan kode di repo: tinjau perubahannya, jalankan "
                    "pasang_broker.ps1 sebagai administrator, lalu nyalakan ulang broker dari Start Menu."
                )
            else:
                peringatan.append(
                    "Broker memakai kode LAMA (kode di repo sudah berubah sejak broker menyala): "
                    "tutup jendela broker, lalu nyalakan lagi mulai_broker.cmd sebagai administrator."
                )
        if broker.get("mode") == "kembangkan":
            peringatan.append("Broker berjalan dalam MODE KEMBANGKAN (kode dari repo, untuk uji pengembang).")
        if broker.get("elevasi_dicek_mcp") != "admin":
            peringatan.append(
                f"Broker berjalan sebagai {broker.get('elevasi_dicek_mcp')}, bukan Admin: "
                "kendali IDE VB6 (Admin) akan diblokir Windows. Jalankan mulai_broker.cmd sebagai administrator."
            )

    if hasil["layar"]["sesi_rdp"]:
        peringatan.append(
            "Sesi Remote Desktop: jangan me-minimize jendela RDP, karena GUI berhenti digambar "
            "dan otomasi gagal (C10)."
        )
    return peringatan


def health_check():
    """Menjalankan semua pemeriksaan dan mengembalikan hasil dalam bentuk dict (siap jadi JSON)."""
    konfigurasi = baca_konfigurasi()
    mode_dpi = compat.aktifkan_dpi_awareness()

    hasil = {
        "versi_mcp": __version__,
        "python": compat.info_python(),
        "paket": compat.cek_paket(PAKET_WAJIB.values()),
        "hak_akses": {"mcp": compat.elevasi_proses_ini(), "uac": compat.baca_uac()},
        "vb6": periksa_vb6(konfigurasi["vb6"]["exe_path"]),
        "broker": periksa_broker(),
        "layar": {**compat.baca_dpi_sistem(), "dpi_awareness": mode_dpi, "sesi_rdp": compat.sesi_rdp()},
        "konfigurasi": {
            "asal_exe_path": konfigurasi["_asal_exe_path"],
            # folder yang benar-benar dibatasi penjaga: folder uji + folder_project di config broker terpasang
            "folder_project_terdaftar": [str(f) for f in penjaga.FOLDER_TERDAFTAR],
            "asal_folder_project": penjaga.ASAL_FOLDER_TERDAFTAR,
        },
    }
    if penjaga.GALAT_FOLDER_TERDAFTAR:
        hasil["konfigurasi"]["folder_project_ditolak"] = penjaga.GALAT_FOLDER_TERDAFTAR
    # Kunci paket ditampilkan dengan nama paket (bukan nama modul) agar mudah dibaca
    hasil["paket"] = {nama: hasil["paket"][modul] for nama, modul in PAKET_WAJIB.items()}
    hasil["peringatan"] = susun_peringatan(hasil)
    hasil["siap_kendali_ide"] = (
        hasil["broker"]["status"] == "menyala"
        and hasil["broker"].get("elevasi_dicek_mcp") == "admin"
        and hasil["vb6"]["ide_terbuka"]
    )
    return hasil
