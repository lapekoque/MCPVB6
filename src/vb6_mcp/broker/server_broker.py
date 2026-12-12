"""vb6-broker: bagian Admin (rancangan C9).

Dinyalakan PENGGUNA lewat `mulai_broker.cmd` (klik kanan -> Run as administrator).
Tidak pernah menyala sendiri. Mati sendiri setelah menganggur (bawaan 2 jam) atau Ctrl+C.

Pagar (rancangan C9 §3):
- hanya operasi di DAFTAR_OPERASI (allowlist); tidak ada shell, registry, atau jaringan;
- pipe hanya bisa dibuka akun yang menyalakan broker, koneksi dari jaringan ditolak,
  dan hanya satu broker boleh memegang nama pipe (FIRST_PIPE_INSTANCE);
- setiap permintaan wajib membawa token sesi acak yang dibuat saat broker menyala;
- jejak panggilan dicatat tanpa isi argumen (C6).
"""

import hmac
import os
import secrets
import sys
import time
from datetime import datetime

import pywintypes
import win32api
import win32event
import win32file
import win32pipe
import win32security
import winerror

from vb6_mcp import __version__
from vb6_mcp.core import (buat_exe, compat, dialog, interaksi, jendela, kotak_folder, kotak_izin,
                          kotak_konsultasi, manifest, tangkap)
from vb6_mcp.core.konfigurasi import (FILE_CONFIG, FOLDER_KODE, FOLDER_MCP, MODE, NAMA_PIPE_BROKER,
                                      baca_konfigurasi, sidik_kode)
from vb6_mcp.core.pipa import FILE_JEJAK, FILE_TOKEN, FOLDER_DATA_PENGGUNA, GagalBroker, baca_pesan, kirim_pesan

MENGANGGUR_MAKS_DETIK = 2 * 60 * 60  # keputusan pengguna 06-12-2026: 2 jam
PIPE_REJECT_REMOTE_CLIENTS = 0x00000008
FILE_FLAG_FIRST_PIPE_INSTANCE = 0x00080000


def mode_broker():
    """'pakai' bila broker berjalan dari Program Files (pasang_broker.ps1), selain itu 'kembangkan' (repo)."""
    return MODE


def sid_pengguna_ini():
    """SID akun yang menjalankan broker, dalam bentuk teks (S-1-5-21-...)."""
    token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32security.TOKEN_QUERY)
    sid = win32security.GetTokenInformation(token, win32security.TokenUser)[0]
    return win32security.ConvertSidToStringSid(sid)


def buat_atribut_keamanan(sid):
    """Hak akses pipe: hanya akun `sid` (D:P = tanpa warisan), label integritas Medium
    agar vb6-mcp (pengguna biasa) boleh menulis ke broker yang berjalan sebagai Admin."""
    sddl = f"D:P(A;;GA;;;{sid})S:(ML;;NW;;;ME)"
    deskriptor = win32security.ConvertStringSecurityDescriptorToSecurityDescriptor(
        sddl, win32security.SDDL_REVISION_1
    )
    atribut = pywintypes.SECURITY_ATTRIBUTES()
    atribut.SECURITY_DESCRIPTOR = deskriptor
    return atribut


def catat_jejak(operasi, hasil):
    """Satu baris jejak: waktu, operasi, hasil. Tidak pernah mencatat isi argumen atau teks kontrol."""
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(FILE_JEJAK, "a", encoding="utf-8") as berkas:
        berkas.write(f"{waktu}\t{operasi}\t{hasil}\n")


# ---------------------------------------------------------------- operasi (allowlist)

def operasi_ping(_argumen, keadaan):
    """Menjawab status broker; dipakai health_check."""
    return {
        "versi": __version__,
        "mode": keadaan["mode"],
        "elevasi": compat.elevasi_proses_ini(),
        "pid": os.getpid(),
        "menyala_sejak": keadaan["menyala_sejak"],
        "menganggur_maks_detik": keadaan["menganggur_maks_detik"],
        "sidik_kode": keadaan["sidik_kode"],
    }


def operasi_daftar_jendela(argumen, keadaan):
    """Jendela tingkat atas milik VB6.EXE + status IDE (P1 no. 2)."""
    return jendela.daftar_jendela_vb6(keadaan["exe_vb6"], bool(argumen.get("termasuk_tersembunyi")))


def operasi_inspeksi_jendela(argumen, keadaan):
    """Daftar kontrol di bawah satu HWND milik VB6.EXE (P1 no. 2)."""
    hwnd = int(argumen["hwnd"])
    return jendela.daftar_kontrol(hwnd, keadaan["exe_vb6"], argumen.get("kedalaman_maks", 3))


def operasi_klik(argumen, keadaan):
    """Klik kontrol VB6 (P1 no. 3); pagar C5/C7 di core/interaksi.py."""
    return interaksi.klik(
        int(argumen["hwnd"]), keadaan["exe_vb6"], keadaan["keamanan"],
        argumen.get("x"), argumen.get("y"), bool(argumen.get("fisik")),
        bool(argumen.get("izin_pengguna")),
    )


def operasi_isi_teks(argumen, keadaan):
    """Mengisi TextBox/Edit/ComboBox VB6 (P1 no. 3)."""
    return interaksi.isi_teks(int(argumen["hwnd"]), keadaan["exe_vb6"], argumen["teks"])


def operasi_kirim_tombol(argumen, keadaan):
    """Mengirim tombol keyboard ke jendela VB6 (P1 no. 3): cara "pesan" (keyboard sendiri MCP, bawaan)
    atau "fisik" (cadangan, C7); pagar C5."""
    return interaksi.kirim_tombol(
        int(argumen["hwnd"]), keadaan["exe_vb6"], keadaan["keamanan"], argumen["tombol"],
        bool(argumen.get("izin_pengguna")), str(argumen.get("cara", "pesan")),
    )


def operasi_menu_ide(argumen, keadaan):
    """Cadangan keyboard-pesan: perintah menu IDE (daftar tetap) lewat UI Automation, fokus dikembalikan."""
    return interaksi.jalankan_menu(int(argumen["hwnd"]), keadaan["exe_vb6"], list(argumen["menu"]))


def operasi_daftar_dialog(_argumen, keadaan):
    """Dialog #32770 milik VB6 yang sedang terbuka (P1 no. 4)."""
    return dialog.daftar_dialog(keadaan["exe_vb6"])


def operasi_jawab_dialog(argumen, keadaan):
    """Menekan tombol pada dialog VB6 (P1 no. 4); pagar C5 untuk jawaban setuju."""
    return dialog.jawab_dialog(
        int(argumen["hwnd"]), keadaan["exe_vb6"], keadaan["keamanan"], str(argumen["tombol"]),
        bool(argumen.get("izin_pengguna")),
    )


def operasi_tangkap_jendela(argumen, keadaan):
    """Screenshot jendela VB6 ke file PNG di folder tetap broker (P1 no. 5); samarkan C6."""
    return tangkap.tangkap_jendela(int(argumen["hwnd"]), keadaan["exe_vb6"], str(argumen.get("samarkan", "isian")))


def operasi_buat_exe(argumen, keadaan):
    """Mulai VB6.EXE /make untuk satu .vbp terdaftar, keluaran ke uji\\ (P2-6)."""
    return buat_exe.mulai(str(argumen["vbp"]), keadaan["exe_vb6"])


def operasi_status_buat(argumen, _keadaan):
    """Keadaan/hasil compile (log + EXE); bisa sekaligus menghentikan (P2-6)."""
    return buat_exe.status(str(argumen["id"]), bool(argumen.get("hentikan")))


def operasi_status_izin(argumen, keadaan):
    """Keadaan kotak izin C5. Bila pengguna mengizinkan: aksi yang ditunda DIJALANKAN sekarang (sekali),
    dengan semua pemeriksaan sasaran/C5 diulang. Izin tidak pernah datang dari argumen pemanggil."""
    try:
        ringkas, aksi = kotak_izin.ambil(argumen["id"])
    except KeyError as galat:
        raise interaksi.AksiDitolak(galat.args[0]) from None
    if aksi is None:
        return ringkas
    nama, argumen_aksi = aksi
    jawaban = _jalankan_operasi(nama, {**argumen_aksi, "izin_pengguna": True}, keadaan)
    ringkas["status"] = "dijalankan" if jawaban["ok"] else "gagal_dijalankan"
    ringkas["aksi"] = jawaban
    return ringkas


def operasi_tanya_programmer(argumen, keadaan):
    """Kotak Konsultasi (12-12-2026): masukkan pertanyaan AI ke antrean jendela konsultasi milik broker.
    Jawaban hanya lahir dari programmer di jendela itu; dicatat ke KONSULTASI.md project."""
    try:
        berkas, label, relatif = kotak_konsultasi.tujuan_catatan(argumen["path"])
        pilihan = argumen.get("pilihan") or []
        if not isinstance(pilihan, list):
            raise ValueError("pilihan harus daftar teks.")
        saran = argumen.get("saran")
        id_k = kotak_konsultasi.tanya(berkas, label, relatif, argumen.get("dari"), argumen["pertanyaan"],
                                      pilihan, int(saran) if saran not in (None, "", 0) else None)
    except ValueError as galat:   # ValueError biasa tertelan jadi "argumen salah"; pesan ini perlu sampai ke AI
        raise interaksi.AksiDitolak(str(galat)) from None
    return {"id": id_k, "berkas_catatan": str(berkas)}


def operasi_status_konsultasi(argumen, _keadaan):
    """Keadaan satu pertanyaan konsultasi (menunggu / dijawab / nanti) + jawaban programmer."""
    try:
        return kotak_konsultasi.ambil(argumen["id"])
    except KeyError as galat:
        raise interaksi.AksiDitolak(galat.args[0]) from None


def operasi_minta_daftar_folder(argumen, _keadaan):
    """Ajukan pendaftaran folder project VB6 baru lewat jendela milik broker Admin."""
    try:
        return kotak_folder.minta_daftar(
            argumen["path"],
            argumen.get("alasan", ""),
            argumen.get("dari", "AI"),
        )
    except (ValueError, KeyError, PermissionError, OSError) as galat:
        raise interaksi.AksiDitolak(str(galat)) from None


def operasi_status_daftar_folder(argumen, _keadaan):
    """Keadaan permintaan pendaftaran folder project (menunggu / diizinkan / ditolak)."""
    try:
        return kotak_folder.ambil(argumen["id"])
    except KeyError as galat:
        raise interaksi.AksiDitolak(galat.args[0]) from None


# Hanya operasi di daftar ini yang dijalankan broker. Operasi baru ditambah di sini, satu per satu.
DAFTAR_OPERASI = {
    "ping": operasi_ping,
    "daftar_jendela": operasi_daftar_jendela,
    "inspeksi_jendela": operasi_inspeksi_jendela,
    "klik": operasi_klik,
    "isi_teks": operasi_isi_teks,
    "kirim_tombol": operasi_kirim_tombol,
    "menu_ide": operasi_menu_ide,
    "daftar_dialog": operasi_daftar_dialog,
    "jawab_dialog": operasi_jawab_dialog,
    "tangkap_jendela": operasi_tangkap_jendela,
    "buat_exe": operasi_buat_exe,
    "status_buat": operasi_status_buat,
    "status_izin": operasi_status_izin,
    "tanya_programmer": operasi_tanya_programmer,
    "status_konsultasi": operasi_status_konsultasi,
    "minta_daftar_folder": operasi_minta_daftar_folder,
    "status_daftar_folder": operasi_status_daftar_folder,
}


# Operasi keyboard/fisik/menu: ditolak selama kotak izin terbuka (agar tidak ada tombol nyasar atau fokus
# berpindah dari kotak izin).
def _input_fisik(nama, argumen):
    return nama in ("kirim_tombol", "menu_ide") or (nama == "klik" and argumen.get("fisik"))


def layani_permintaan(permintaan, token_sesi, keadaan):
    """Memeriksa token + allowlist, lalu menjalankan operasi. Selalu mengembalikan dict jawaban."""
    token = str(permintaan.get("token", ""))
    if not hmac.compare_digest(token, token_sesi):
        catat_jejak("-", "DITOLAK token salah")
        return {"ok": False, "galat": "Token sesi salah."}

    nama = permintaan.get("op")
    if nama not in DAFTAR_OPERASI:
        catat_jejak(str(nama)[:40], "DITOLAK bukan operasi yang diizinkan")
        return {"ok": False, "galat": f"Operasi '{nama}' tidak diizinkan broker."}
    argumen = dict(permintaan.get("args") or {})
    # C5: izin dari pemanggil DIABAIKAN. Token sesi bisa dibaca proses pengguna (termasuk AI), jadi izin
    # hanya boleh lahir dari kotak izin broker (lanjutan 30).
    argumen.pop("izin_pengguna", None)
    if _input_fisik(nama, argumen) and kotak_izin.ada_yang_terbuka():
        catat_jejak(nama, "DITOLAK kotak izin terbuka")
        return {"ok": False, "galat": "Kotak izin aksi data sedang terbuka di layar pengguna; input "
                                      "keyboard/mouse fisik ditunda sampai dijawab (permission_status)."}
    return _jalankan_operasi(nama, argumen, keadaan)


def _jalankan_operasi(nama, argumen, keadaan):
    fungsi = DAFTAR_OPERASI[nama]
    try:
        hasil = fungsi(argumen, keadaan)
    except jendela.SasaranDitolak as galat:
        catat_jejak(nama, "DITOLAK sasaran bukan VB6")
        return {"ok": False, "galat": str(galat)}
    except tangkap.TidakBisaDitangkap as galat:
        catat_jejak(nama, "DITOLAK tidak bisa ditangkap")
        return {"ok": False, "galat": str(galat)}
    except (interaksi.AksiDitolak, buat_exe.BuatDitolak) as galat:
        catat_jejak(nama, "DITOLAK pagar")
        return {"ok": False, "galat": str(galat)}
    except interaksi.ButuhIzin as galat:
        try:
            id_izin = kotak_izin.minta(nama, argumen, galat.detail)
        except RuntimeError as sibuk:
            catat_jejak(nama, "DITOLAK kotak izin lain terbuka")
            return {"ok": False, "galat": str(sibuk)}
        catat_jejak(nama, "MENUNGGU kotak izin pengguna (C5)")
        return {"ok": False, "menunggu_izin": True, "id": id_izin, "detail": galat.detail,
                "galat": f"{galat} Kotak izin tampil di layar pengguna."}
    except (KeyError, ValueError, TypeError):
        catat_jejak(nama, "DITOLAK argumen salah")
        return {"ok": False, "galat": f"Argumen operasi '{nama}' tidak lengkap atau salah."}
    except Exception as galat:  # galat operasi dilaporkan, broker tetap hidup
        catat_jejak(nama, f"GAGAL {type(galat).__name__}")
        return {"ok": False, "galat": f"Operasi '{nama}' gagal: {type(galat).__name__}"}
    if argumen.get("izin_pengguna"):
        catat_jejak(nama, "OK dengan izin pengguna dari kotak izin (C5)")
    else:
        catat_jejak(nama, "OK")
    return {"ok": True, "hasil": hasil}


def jalankan(menganggur_maks_detik=MENGANGGUR_MAKS_DETIK):
    """Loop utama broker: tunggu klien, layani satu permintaan, putuskan, ulangi."""
    if MODE == "pakai":
        # C9 §3 no. 5: kode yang akan berjalan sebagai Admin harus persis yang dipasang pengguna
        masalah = manifest.periksa(FOLDER_KODE)
        if masalah:
            print("BROKER MENOLAK MENYALA: kode di Program Files tidak cocok dengan manifest pemasangan.")
            for baris in masalah[:20]:
                print("  -", baris)
            print("Pasang ulang dengan pasang_broker.ps1 (Run as administrator) setelah meninjau kodenya.")
            return 2
    FOLDER_DATA_PENGGUNA.mkdir(parents=True, exist_ok=True)
    compat.aktifkan_dpi_awareness()  # rect kontrol dalam piksel fisik (spesifikasi §3)
    konfigurasi = baca_konfigurasi()
    keadaan = {
        "exe_vb6": konfigurasi["vb6"]["exe_path"],
        "keamanan": konfigurasi["safety_guardrails"],
        "sidik_kode": sidik_kode(),
        "mode": mode_broker(),
        "menyala_sejak": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "menganggur_maks_detik": menganggur_maks_detik,
    }

    try:
        pipe = win32pipe.CreateNamedPipe(
            NAMA_PIPE_BROKER,
            win32pipe.PIPE_ACCESS_DUPLEX | win32file.FILE_FLAG_OVERLAPPED | FILE_FLAG_FIRST_PIPE_INSTANCE,
            win32pipe.PIPE_TYPE_MESSAGE | win32pipe.PIPE_READMODE_MESSAGE | win32pipe.PIPE_WAIT
            | PIPE_REJECT_REMOTE_CLIENTS,
            1,  # hanya satu klien dalam satu waktu
            64 * 1024,
            64 * 1024,
            0,
            buat_atribut_keamanan(sid_pengguna_ini()),
        )
    except pywintypes.error as galat:
        if galat.winerror in (winerror.ERROR_ACCESS_DENIED, winerror.ERROR_PIPE_BUSY):
            print("Broker lain sudah menyala (nama pipe sudah dipakai). Broker ini berhenti.")
            return 1
        raise

    token_sesi = secrets.token_hex(32)
    FILE_TOKEN.write_text(token_sesi, encoding="ascii")

    print("=" * 64)
    print(f" vb6-broker {__version__}   MODE: {keadaan['mode'].upper()}   hak akses: {compat.elevasi_proses_ini()}")
    if keadaan["mode"] == "kembangkan":
        print(f" Kode dijalankan dari repo {FOLDER_MCP} (mode uji pengembang).")
    else:
        print(f" Kode terpasang {FOLDER_KODE} (manifest cocok, sidik {keadaan['sidik_kode']}).")
        print(f" Config broker: {FILE_CONFIG}  (db_target_declared = {keadaan['keamanan']['db_target_declared']})")
    lama = f"{menganggur_maks_detik // 60} menit" if menganggur_maks_detik >= 60 else f"{menganggur_maks_detik} detik"
    print(f" Mati sendiri setelah menganggur {lama}. Tutup jendela / Ctrl+C untuk berhenti.")
    print("=" * 64)
    catat_jejak("mulai", f"mode={keadaan['mode']} elevasi={compat.elevasi_proses_ini()}")

    overlapped = pywintypes.OVERLAPPED()
    overlapped.hEvent = win32event.CreateEvent(None, True, False, None)
    terakhir_aktif = time.monotonic()
    alasan_berhenti = "menganggur"
    try:
        while True:
            # Tunggu klien tersambung, sambil memeriksa batas menganggur tiap 1 detik
            win32event.ResetEvent(overlapped.hEvent)
            kode = win32pipe.ConnectNamedPipe(pipe, overlapped)
            tersambung = kode == winerror.ERROR_PIPE_CONNECTED
            while not tersambung:
                if win32event.WaitForSingleObject(overlapped.hEvent, 1000) == win32event.WAIT_OBJECT_0:
                    tersambung = True
                elif time.monotonic() - terakhir_aktif > menganggur_maks_detik:
                    win32file.CancelIo(pipe)
                    return 0

            try:
                permintaan = baca_pesan(pipe, 5000)
                jawaban = layani_permintaan(permintaan, token_sesi, keadaan)
                kirim_pesan(pipe, jawaban, 5000)
            except (GagalBroker, TimeoutError, ValueError, pywintypes.error) as galat:
                catat_jejak("-", f"GAGAL komunikasi {type(galat).__name__}")
            finally:
                # Pastikan jawaban sudah dibaca klien sebelum sambungan diputus
                try:
                    win32file.FlushFileBuffers(pipe)
                except pywintypes.error:
                    pass
                win32pipe.DisconnectNamedPipe(pipe)
            terakhir_aktif = time.monotonic()
    except KeyboardInterrupt:
        alasan_berhenti = "dihentikan pengguna"
        return 0
    finally:
        catat_jejak("berhenti", alasan_berhenti)
        win32file.CloseHandle(pipe)
        try:
            if FILE_TOKEN.read_text(encoding="ascii").strip() == token_sesi:
                FILE_TOKEN.unlink()
        except FileNotFoundError:
            pass
        print(f"Broker berhenti ({alasan_berhenti}).")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    menganggur = MENGANGGUR_MAKS_DETIK
    if "--menganggur-detik" in argv:
        # Hanya boleh lebih pendek dari 2 jam (untuk uji); tidak bisa diperpanjang.
        nilai = int(argv[argv.index("--menganggur-detik") + 1])
        menganggur = max(5, min(nilai, MENGANGGUR_MAKS_DETIK))
    return jalankan(menganggur)
