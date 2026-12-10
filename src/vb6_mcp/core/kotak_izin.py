"""Kotak izin C5 milik broker (rancangan docs/RANCANGAN_C5_KOTAK_IZIN_BROKER.md, disetujui 10-12-2026:
"1 ya 2 60 3 ya 4 ya").

- Izin aksi data HANYA lahir di sini: kotak Windows dari proses broker (Admin). Proses biasa (harness, AI,
  hook) tidak bisa mengekliknya (UIPI), dan operasi broker hanya menyasar jendela VB6.
- Tombol bawaan = No (Tolak). Tidak dijawab 60 dtk -> ditolak. Dijawab < 1,5 dtk -> ditolak (bukan manusia).
- Hanya satu kotak terbuka dalam satu waktu. Kotak berjalan di thread sendiri; broker tetap melayani
  permintaan lain (C8: tool tidak menunggu > ±9 dtk, AI memanggil permission_status).
- Aksi yang diizinkan dijalankan broker saat status ditanyakan (pemeriksaan sasaran/C5 diulang saat itu),
  paling lambat BERLAKU_IZIN_DETIK sesudah pengguna mengizinkan.
Dipanggil dari: broker/server_broker.py.
"""

import ctypes
import secrets
import threading
import time

BATAS_JAWAB_DETIK = 60          # keputusan pengguna no 2
JAWAB_TERCEPAT_DETIK = 1.5      # keputusan pengguna no 3
BERLAKU_IZIN_DETIK = 60         # izin yang tidak segera dipakai kedaluwarsa
JUDUL = "vb6-mcp: izin aksi data"

MB_YESNO, MB_ICONWARNING, MB_DEFBUTTON2 = 0x4, 0x30, 0x100
MB_SYSTEMMODAL, MB_SETFOREGROUND, MB_TOPMOST = 0x1000, 0x10000, 0x40000
IDYES, MB_TIMEDOUT = 6, 32000

_kunci = threading.Lock()
_permintaan = {}  # id -> dict


def _tampilkan_kotak(pesan, batas_detik):
    """MessageBoxTimeoutW (user32, tersedia sejak XP). Mengembalikan kode tombol / MB_TIMEDOUT."""
    user32 = ctypes.WinDLL("user32")
    ctypes.windll.user32.MessageBeep(MB_ICONWARNING)
    fungsi = user32.MessageBoxTimeoutW
    fungsi.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint,
                       ctypes.c_ushort, ctypes.c_uint]
    fungsi.restype = ctypes.c_int
    jenis = MB_YESNO | MB_ICONWARNING | MB_DEFBUTTON2 | MB_SYSTEMMODAL | MB_SETFOREGROUND | MB_TOPMOST
    return fungsi(None, pesan, JUDUL, jenis, 0, int(batas_detik * 1000))


# Bisa diganti uji (tanpa layar) dengan fungsi palsu yang meniru jawaban pengguna.
tampilkan_kotak = _tampilkan_kotak


def susun_pesan(detail):
    return (f"AI mau menekan '{detail['tombol']}' di form '{detail['form']}' "
            f"(aplikasi sedang {detail['status_aplikasi']}).\n\n"
            f"Aksi ini MENGUBAH DATA di database yang dinyatakan '{detail['db_target_declared']}'.\n\n"
            f"Yes = IZINKAN        No = TOLAK (bawaan)\n"
            f"Tidak dijawab dalam {BATAS_JAWAB_DETIK} detik = ditolak.")


def _jalankan_kotak(p):
    mulai = time.monotonic()
    try:
        kode = tampilkan_kotak(susun_pesan(p["detail"]), BATAS_JAWAB_DETIK)
    except Exception as galat:  # kotak gagal tampil -> anggap ditolak (aman)
        kode, p["alasan"] = None, f"kotak izin gagal tampil ({type(galat).__name__})"
    detik = time.monotonic() - mulai
    with _kunci:
        p["waktu_jawab_detik"] = round(detik, 1)
        if kode == IDYES and detik < JAWAB_TERCEPAT_DETIK:
            p["status"], p["alasan"] = "ditolak", (f"dijawab terlalu cepat ({detik:.1f} dtk < "
                                                    f"{JAWAB_TERCEPAT_DETIK} dtk): dianggap bukan manusia")
        elif kode == IDYES:
            p["status"], p["diizinkan_pada"] = "diizinkan", time.monotonic()
        elif kode == MB_TIMEDOUT:
            p["status"], p["alasan"] = "ditolak", f"tidak dijawab dalam {BATAS_JAWAB_DETIK} detik"
        else:
            p["status"] = "ditolak"
            p.setdefault("alasan", "pengguna menekan Tolak (No)")


def ada_yang_terbuka():
    with _kunci:
        return any(p["status"] == "menunggu" for p in _permintaan.values())


def minta(operasi, argumen, detail):
    """Buka kotak izin untuk satu aksi. Mengembalikan id; RuntimeError bila kotak lain masih terbuka."""
    with _kunci:
        if any(p["status"] == "menunggu" for p in _permintaan.values()):
            raise RuntimeError("Kotak izin lain masih terbuka; tunggu jawabannya dulu (permission_status).")
        id_izin = secrets.token_hex(6)
        p = {"id": id_izin, "operasi": operasi, "argumen": dict(argumen), "detail": detail,
             "status": "menunggu", "dibuat": time.monotonic()}
        _permintaan[id_izin] = p
        # sisakan 20 permintaan terakhir
        for lama in sorted(_permintaan, key=lambda k: _permintaan[k]["dibuat"])[:-20]:
            del _permintaan[lama]
    threading.Thread(target=_jalankan_kotak, args=(p,), daemon=True).start()
    return id_izin


def ambil(id_izin):
    """Keadaan satu permintaan. Bila 'diizinkan' dan belum dipakai: ditandai 'dipakai' dan dikembalikan
    bersama aksi yang harus dijalankan (sekali saja). Mengembalikan (ringkas, aksi_atau_None)."""
    with _kunci:
        p = _permintaan.get(str(id_izin))
        if p is None:
            raise KeyError("id izin tidak dikenal (broker dinyalakan ulang, atau id salah).")
        aksi = None
        if p["status"] == "diizinkan":
            if time.monotonic() - p["diizinkan_pada"] > BERLAKU_IZIN_DETIK:
                p["status"], p["alasan"] = "kedaluwarsa", f"izin tidak dipakai dalam {BERLAKU_IZIN_DETIK} detik"
            else:
                p["status"] = "dipakai"
                aksi = (p["operasi"], p["argumen"])
        ringkas = {k: p[k] for k in ("id", "status", "detail", "alasan", "waktu_jawab_detik") if k in p}
        if p["status"] == "menunggu":
            ringkas["sisa_detik"] = max(0, round(BATAS_JAWAB_DETIK - (time.monotonic() - p["dibuat"])))
        return ringkas, aksi
