"""Kotak Konsultasi: jendela tanya-jawab AI <-> programmer, milik broker Admin.

Keputusan pengguna 12-12-2026 ("1 a 2 ya 3 ya 4 a 5 ya", lalu "1 ya 2 ya 3 a"):
- jendela milik BROKER (Admin): proses biasa (AI, harness) tidak bisa mengklik/mengisinya (UIPI), dan operasi
  broker hanya menyasar jendela VB6 -> jawaban pasti dari programmer;
- terpisah dari kotak izin C5 (izin aksi data tetap Yes/No 60 dtk di core/kotak_izin.py);
- jawaban dicatat PER PROJECT: <folder project>\\.mcp_vb6\\KONSULTASI.md (tidak ke GitHub); konsultasi tentang
  MCP sendiri: C:\\MCPVB6\\docs\\KONSULTASI.md;
- tidak kedaluwarsa: tampil sampai dijawab atau "Nanti" (tombol x = Nanti);
- tampil selalu di atas TANPA merebut fokus (SW_SHOWNOACTIVATE) + kedip taskbar, tanpa bunyi;
- pertanyaan/jawaban yang tampak memuat identitas pasien ditolak (tampak_identitas_pasien).
Beberapa pertanyaan sekaligus -> antrean, ditampilkan satu per satu.
Dipanggil dari: broker/server_broker.py (tanya_programmer, status_konsultasi).
"""

import ctypes
import re
import secrets
import threading
import time
from datetime import datetime
from pathlib import Path

JAWAB_TERCEPAT_DETIK = 1.5   # seperti kotak izin: jawaban lebih cepat dari ini dianggap bukan manusia
PILIHAN_MAKS = 6
PANJANG_PERTANYAAN_MAKS = 1000
PANJANG_PILIHAN_MAKS = 200
PANJANG_CATATAN_MAKS = 2000
JUDUL = "Konsultasi AI (MCP-VB6)"

# Bisa dimatikan uji (tanpa layar): antrean & catatan tetap jalan, jendela tidak dibuat.
TAMPILKAN = True

_kunci = threading.Lock()
_semua = {}      # id -> dict
_antrean = []    # id yang menunggu, urut datang


# ------------------------------------------------------------------ pengaman data pasien

_POLA_ANGKA_PANJANG = re.compile(r"\d(?:[\d .\-/]*\d){9,}")   # >= 10 angka (NIK 16, BPJS 13, telepon)
_POLA_LABEL_IDENTITAS = re.compile(
    r"\b(NIK|No\.?\s*RM|NoCM|No\.?\s*CM|No\.?\s*BPJS|No\.?\s*Pendaftaran|NoPendaftaran|No\.?\s*Rekam\s*Medis)"
    r"\b\s*[:=]?\s*\d{4,}", re.IGNORECASE)


def tampak_identitas_pasien(teks):
    """True bila teks tampak memuat identitas pasien (deretan >= 10 angka, atau label NIK/No RM/BPJS/No
    Pendaftaran diikuti angka). Konsultasi berisi keputusan teknis, bukan data pasien (UU PDP)."""
    teks = str(teks or "")
    for cocok in _POLA_ANGKA_PANJANG.finditer(teks):
        if len(re.sub(r"\D", "", cocok.group())) >= 10:
            return True
    return bool(_POLA_LABEL_IDENTITAS.search(teks))


# ------------------------------------------------------------------ tempat catatan

def tujuan_catatan(path):
    """(berkas KONSULTASI.md, label project, file relatif) untuk `path`.
    - di folder project terdaftar -> <akar project>\\.mcp_vb6\\KONSULTASI.md (keputusan "1 ya" 12-12);
    - tepat folder repo MCP (C:\\MCPVB6) -> C:\\MCPVB6\\docs\\KONSULTASI.md (konsultasi tentang MCP sendiri).
    ValueError bila di luar keduanya."""
    import os

    from vb6_mcp.core import penjaga
    from vb6_mcp.core.konfigurasi import FOLDER_MCP

    try:
        jalur = penjaga.periksa_jalur(path)
        akar = penjaga.akar_project(jalur)
        relatif = "" if os.path.normcase(str(jalur)) == os.path.normcase(str(akar)) else str(jalur.relative_to(akar))
        return akar / ".mcp_vb6" / "KONSULTASI.md", akar.name, relatif
    except penjaga.JalurDitolak as galat:
        teks = str(path or "").strip().strip('"')
        if teks and os.path.normcase(os.path.realpath(teks)) == os.path.normcase(os.path.realpath(FOLDER_MCP)):
            return Path(FOLDER_MCP) / "docs" / "KONSULTASI.md", "MCP-VB6", ""
        raise ValueError(f"{galat} Untuk konsultasi tentang MCP sendiri pakai path {FOLDER_MCP}.") from None


# ------------------------------------------------------------------ antrean

def tanya(berkas_catatan, label_project, file_relatif, dari, pertanyaan, pilihan, saran):
    """Masukkan satu pertanyaan ke antrean. Mengembalikan id. ValueError bila isinya tidak diterima."""
    pertanyaan = str(pertanyaan or "").strip()
    pilihan = [str(p).strip() for p in (pilihan or []) if str(p).strip()]
    if not pertanyaan:
        raise ValueError("Pertanyaan kosong.")
    if len(pertanyaan) > PANJANG_PERTANYAAN_MAKS:
        raise ValueError(f"Pertanyaan lebih dari {PANJANG_PERTANYAAN_MAKS} huruf; ringkas dulu.")
    if len(pilihan) > PILIHAN_MAKS or any(len(p) > PANJANG_PILIHAN_MAKS for p in pilihan):
        raise ValueError(f"Pilihan maks {PILIHAN_MAKS}, masing-masing maks {PANJANG_PILIHAN_MAKS} huruf.")
    if saran is not None and not (1 <= int(saran) <= len(pilihan)):
        raise ValueError("Saran harus nomor salah satu pilihan (mulai 1), atau kosong.")
    if tampak_identitas_pasien(" ".join([pertanyaan, *pilihan])):
        raise ValueError("Pertanyaan/pilihan tampak memuat identitas pasien (NIK/No RM/BPJS/angka panjang). "
                         "Konsultasi hanya untuk keputusan teknis; hapus data itu.")
    with _kunci:
        id_k = secrets.token_hex(5)
        _semua[id_k] = {
            "id": id_k, "status": "menunggu", "dibuat": time.monotonic(),
            "waktu": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "berkas_catatan": str(berkas_catatan), "project": str(label_project)[:80],
            "file": str(file_relatif)[:120], "dari": str(dari or "AI")[:60],
            "pertanyaan": pertanyaan, "pilihan": pilihan, "saran": int(saran) if saran is not None else None,
        }
        _antrean.append(id_k)
        selesai = [k for k, p in _semua.items() if p["status"] != "menunggu"]
        for lama in sorted(selesai, key=lambda k: _semua[k]["dibuat"])[:-50]:
            del _semua[lama]
    if TAMPILKAN:
        _beri_tahu_jendela()
    return id_k


def ambil(id_k):
    """Keadaan satu pertanyaan (untuk AI). KeyError bila id tidak dikenal."""
    with _kunci:
        p = _semua.get(str(id_k))
        if p is None:
            raise KeyError("id konsultasi tidak dikenal (broker dinyalakan ulang, atau id salah). "
                           "Jawaban yang sudah masuk tetap ada di KONSULTASI.md project.")
        ringkas = {k: p[k] for k in ("id", "status", "project", "file", "pertanyaan", "pilihan", "saran",
                                     "jawaban", "waktu_jawab_detik", "berkas_catatan") if k in p}
        if p["status"] == "menunggu":
            ringkas["posisi_antrean"] = _antrean.index(p["id"]) + 1 if p["id"] in _antrean else None
        return ringkas


def _jawab(id_k, nomor_pilihan, catatan, nanti=False, uji=False):
    """Mencatat jawaban programmer (dipanggil jendela; juga uji tanpa layar). Mengembalikan pesan galat
    untuk ditampilkan di jendela, atau None bila diterima. uji=True: programmer mencentang "hanya uji"
    (keputusan "1 ya" 12-12) -> jawaban dicatat sebagai UJI, bukan keputusan project."""
    with _kunci:
        p = _semua.get(id_k)
        if p is None or p["status"] != "menunggu":
            return "Pertanyaan ini sudah tidak menunggu."
        detik = time.monotonic() - p.get("tampil_sejak", p["dibuat"])
        catatan = str(catatan or "").strip()[:PANJANG_CATATAN_MAKS]
        if not nanti:
            if detik < JAWAB_TERCEPAT_DETIK:
                return f"Terlalu cepat ({detik:.1f} dtk). Baca pertanyaannya dulu."
            if p["pilihan"] and not nomor_pilihan and not catatan:
                return "Pilih salah satu jawaban, atau tulis catatan."
            if not p["pilihan"] and not catatan:
                return "Tulis jawaban di kotak catatan."
            if nomor_pilihan and not (1 <= int(nomor_pilihan) <= len(p["pilihan"])):
                return "Nomor pilihan salah."
        if tampak_identitas_pasien(catatan):
            return "Catatan tampak memuat identitas pasien (NIK/No RM/BPJS/angka panjang). Hapus dulu."
        p["status"] = "nanti" if nanti else "dijawab"
        p["waktu_jawab_detik"] = round(detik, 1)
        p["jawaban"] = {"pilihan": int(nomor_pilihan) if nomor_pilihan else None,
                        "pilihan_teks": p["pilihan"][int(nomor_pilihan) - 1] if nomor_pilihan else None,
                        "catatan": catatan, "hanya_uji": bool(uji)}
        if id_k in _antrean:
            _antrean.remove(id_k)
        salinan = dict(p)
    _catat(salinan)
    return None


def _catat(p):
    """Tambahkan satu entri ke KONSULTASI.md (dibuat bila belum ada). Gagal mencatat tidak membatalkan jawaban;
    keterangannya disimpan di p['galat_catat']."""
    try:
        berkas = Path(p["berkas_catatan"])
        berkas.parent.mkdir(parents=True, exist_ok=True)
        baru = not berkas.exists()
        j = p["jawaban"]
        if p["status"] == "nanti":
            teks_jawaban = "**Nanti** (ditunda programmer)"
        elif j["pilihan"]:
            teks_jawaban = f"{j['pilihan']}. {j['pilihan_teks']}"
        else:
            teks_jawaban = "(tanpa pilihan, lihat catatan)"
        baris = [f"## {p['waktu']} · {p['file'] or p['project']} · id `{p['id']}`", "",
                 f"- **Dari:** {p['dari']}", f"- **Pertanyaan:** {p['pertanyaan']}"]
        if p["pilihan"]:
            baris.append("- **Pilihan:**")
            for n, teks in enumerate(p["pilihan"], 1):
                baris.append(f"  {n}. {teks}" + ("  *(saran AI)*" if p["saran"] == n else ""))
        baris.append(f"- **Jawaban programmer:** {teks_jawaban}")
        if j.get("hanya_uji"):
            baris.append("- **HANYA UJI** (dicentang programmer): bukan keputusan project, jangan dipakai sebagai dasar kerja.")
        if j["catatan"]:
            baris.append(f"- **Catatan programmer:** {j['catatan']}")
        baris += [f"- **Dijawab:** {datetime.now().strftime('%Y-%m-%d %H:%M')} "
                  f"(±{p['waktu_jawab_detik']} dtk sesudah tampil), lewat Kotak Konsultasi broker", "", ""]
        with open(berkas, "a", encoding="utf-8", newline="\r\n") as f:
            if baru:
                f.write(f"# Konsultasi AI ↔ programmer: {p['project']}\n\n"
                        "> Ditulis otomatis oleh Kotak Konsultasi MCP-VB6 (broker). Jawaban di sini berasal dari "
                        "programmer lewat jendela broker, bukan dari AI. Entri terbaru di bawah. Agen/AI yang "
                        "mengerjakan project ini: baca file ini sebelum bertanya ulang.\n\n")
            f.write("\n".join(baris))
    except Exception as galat:  # noqa: BLE001
        with _kunci:
            if p["id"] in _semua:
                _semua[p["id"]]["galat_catat"] = f"{type(galat).__name__}: {galat}"


# ------------------------------------------------------------------ jendela (thread UI sendiri)

WM_BARU = 0x8000 + 2          # WM_APP + 2
ID_KIRIM, ID_NANTI, ID_CATATAN, ID_UJI, ID_PILIHAN_AWAL = 100, 101, 102, 103, 200
LEBAR = 560

_ui = {"thread": None, "hwnd_utama": None, "hwnd": None, "id": None, "font": None, "font_tebal": None,
       "info": None, "siap": threading.Event()}


def _beri_tahu_jendela():
    with _kunci:
        if _ui["thread"] is None or not _ui["thread"].is_alive():
            _ui["siap"].clear()
            _ui["thread"] = threading.Thread(target=_thread_ui, name="kotak_konsultasi", daemon=True)
            _ui["thread"].start()
    _ui["siap"].wait(3)
    import win32gui
    if _ui["hwnd_utama"]:
        win32gui.PostMessage(_ui["hwnd_utama"], WM_BARU, 0, 0)


def _font(tebal=False):
    import win32gui
    lf = win32gui.LOGFONT()
    lf.lfHeight = -15
    lf.lfWeight = 700 if tebal else 400
    lf.lfFaceName = "Segoe UI"
    return win32gui.CreateFontIndirect(lf)


def _kontrol(kelas, teks, gaya, x, y, l, t, id_kontrol=0, tebal=False):
    import win32con
    import win32gui
    h = win32gui.CreateWindowEx(0, kelas, teks, win32con.WS_CHILD | win32con.WS_VISIBLE | gaya,
                                x, y, l, t, _ui["hwnd"], id_kontrol, 0, None)
    win32gui.SendMessage(h, win32con.WM_SETFONT, _ui["font_tebal"] if tebal else _ui["font"], 1)
    return h


def _tinggi_teks(teks, lebar):
    """Perkiraan tinggi teks berbungkus (piksel) dengan font jendela."""
    import win32con
    import win32gui
    hdc = win32gui.GetDC(0)
    lama = win32gui.SelectObject(hdc, _ui["font"])
    try:
        tinggi, _ = win32gui.DrawText(hdc, teks, -1, (0, 0, lebar, 0),
                                      win32con.DT_CALCRECT | win32con.DT_WORDBREAK)
    finally:
        win32gui.SelectObject(hdc, lama)
        win32gui.ReleaseDC(0, hdc)
    return max(20, tinggi + 4)


def _tampilkan_berikutnya():
    import win32api
    import win32con
    import win32gui

    with _kunci:
        if _ui["hwnd"] or not _antrean:
            return
        p = _semua[_antrean[0]]
        sisa = len(_antrean) - 1
    gaya = win32con.WS_POPUP | win32con.WS_CAPTION | win32con.WS_SYSMENU | win32con.WS_MINIMIZEBOX
    gaya_ex = win32con.WS_EX_TOPMOST | win32con.WS_EX_APPWINDOW | win32con.WS_EX_DLGMODALFRAME
    hwnd = win32gui.CreateWindowEx(gaya_ex, "vb6mcp_konsultasi", JUDUL, gaya, 0, 0, LEBAR, 300,
                                   0, 0, win32api.GetModuleHandle(None), None)
    _ui.update(hwnd=hwnd, id=p["id"])
    isi = LEBAR - 40
    y = 12
    _kontrol("STATIC", f"Project : {p['project']}" + (f"  ·  {p['file']}" if p["file"] else ""), 0,
             16, y, isi, 20)
    y += 20
    _kontrol("STATIC", f"Dari    : {p['dari']}  ·  {p['waktu']}", 0, 16, y, isi, 20)
    y += 30
    t = _tinggi_teks(p["pertanyaan"], isi)
    _kontrol("STATIC", p["pertanyaan"], 0, 16, y, isi, t, tebal=True)
    y += t + 10
    for n, teks in enumerate(p["pilihan"], 1):
        label = f"{n}. {teks}" + ("   ← saran AI" if p["saran"] == n else "")
        t = max(24, _tinggi_teks(label, isi - 30))
        gaya_r = win32con.BS_AUTORADIOBUTTON | win32con.BS_MULTILINE | win32con.WS_TABSTOP
        if n == 1:
            gaya_r |= win32con.WS_GROUP
        _kontrol("BUTTON", label, gaya_r, 24, y, isi - 8, t, ID_PILIHAN_AWAL + n)
        y += t + 2
    y += 8
    _kontrol("STATIC", "Catatan programmer:" if p["pilihan"] else "Jawaban programmer:", 0, 16, y, isi, 20)
    y += 22
    _kontrol("EDIT", "", win32con.WS_BORDER | win32con.ES_MULTILINE | win32con.ES_AUTOVSCROLL
             | win32con.ES_WANTRETURN | win32con.WS_VSCROLL | win32con.WS_TABSTOP | win32con.WS_GROUP,
             16, y, isi, 70, ID_CATATAN)
    y += 76
    _kontrol("BUTTON", "Jawaban ini hanya uji (bukan keputusan project)",
             win32con.BS_AUTOCHECKBOX | win32con.WS_TABSTOP | win32con.WS_GROUP, 16, y, isi, 22, ID_UJI)
    y += 26
    _ui["info"] = _kontrol("STATIC", "", 0, 16, y, isi, 20)
    y += 24
    _kontrol("BUTTON", "Kirim jawaban", win32con.BS_DEFPUSHBUTTON | win32con.WS_TABSTOP | win32con.WS_GROUP,
             LEBAR - 260, y, 130, 30, ID_KIRIM)
    _kontrol("BUTTON", "Nanti", win32con.WS_TABSTOP, LEBAR - 120, y, 90, 30, ID_NANTI)
    y += 40
    _kontrol("STATIC", f"Antrean: {sisa} pertanyaan lain menunggu" if sisa else "Antrean: kosong", 0,
             16, y, isi, 20)
    y += 30
    # ukuran jendela = isi + bingkai; letak kanan bawah area kerja
    monitor = win32api.MonitorFromPoint(win32api.GetCursorPos(), win32con.MONITOR_DEFAULTTOPRIMARY)
    kiri, atas, kanan, bawah = win32api.GetMonitorInfo(monitor)["Work"]
    tinggi = y + win32api.GetSystemMetrics(win32con.SM_CYCAPTION) + 2 * win32api.GetSystemMetrics(
        win32con.SM_CYFIXEDFRAME) + 8
    win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, kanan - LEBAR - 16, bawah - tinggi - 16, LEBAR, tinggi,
                          win32con.SWP_NOACTIVATE | win32con.SWP_SHOWWINDOW)
    with _kunci:
        p["tampil_sejak"] = time.monotonic()
    _kedip(hwnd)


def _kedip(hwnd):
    """Kedip tombol taskbar sampai jendela diaktifkan pengguna (FLASHW_TRAY | FLASHW_TIMERNOFG), tanpa bunyi."""
    class FLASHWINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("hwnd", ctypes.c_void_p), ("dwFlags", ctypes.c_uint),
                    ("uCount", ctypes.c_uint), ("dwTimeout", ctypes.c_uint)]
    info = FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, 0x2 | 0xC, 0, 0)
    ctypes.windll.user32.FlashWindowEx(ctypes.byref(info))


def _tekan(id_tombol):
    import win32con
    import win32gui

    id_k, hwnd = _ui["id"], _ui["hwnd"]
    if not hwnd:
        return
    uji = win32gui.SendMessage(win32gui.GetDlgItem(hwnd, ID_UJI), win32con.BM_GETCHECK, 0, 0) == win32con.BST_CHECKED
    if id_tombol == ID_NANTI:
        galat = _jawab(id_k, None, "", nanti=True, uji=uji)
    else:
        with _kunci:
            jumlah = len(_semua[id_k]["pilihan"]) if id_k in _semua else 0
        nomor = None
        for n in range(1, jumlah + 1):
            h = win32gui.GetDlgItem(hwnd, ID_PILIHAN_AWAL + n)
            if win32gui.SendMessage(h, win32con.BM_GETCHECK, 0, 0) == win32con.BST_CHECKED:
                nomor = n
        catatan = win32gui.GetWindowText(win32gui.GetDlgItem(hwnd, ID_CATATAN))
        galat = _jawab(id_k, nomor, catatan, uji=uji)
    if galat:
        win32gui.SetWindowText(_ui["info"], galat)
        return
    _ui.update(hwnd=None, id=None)
    win32gui.DestroyWindow(hwnd)
    _tampilkan_berikutnya()


def _prosedur(hwnd, pesan, wparam, lparam):
    import win32con
    import win32gui

    if pesan == WM_BARU:
        try:
            _tampilkan_berikutnya()
        except Exception as galat:  # noqa: BLE001 - jangan matikan thread UI; catat di pertanyaan
            with _kunci:
                if _antrean:
                    _semua[_antrean[0]]["galat_tampil"] = f"{type(galat).__name__}: {galat}"
        return 0
    if pesan == win32con.WM_COMMAND and hwnd == _ui["hwnd"]:
        id_tombol = wparam & 0xFFFF
        if id_tombol == win32con.IDOK:   # Enter di luar kotak catatan (IsDialogMessage) = Kirim
            id_tombol = ID_KIRIM
        if id_tombol in (ID_KIRIM, ID_NANTI) and (wparam >> 16) == win32con.BN_CLICKED:
            _tekan(id_tombol)
            return 0
    if pesan == win32con.WM_CLOSE and hwnd == _ui["hwnd"]:
        _tekan(ID_NANTI)   # tombol x = Nanti
        return 0
    if pesan == win32con.WM_CTLCOLORSTATIC and lparam == _ui.get("info"):
        win32gui.SetTextColor(wparam, 0x0000C0)   # pesan galat merah
        win32gui.SetBkMode(wparam, win32con.TRANSPARENT)
        return ctypes.windll.user32.GetSysColorBrush(win32con.COLOR_BTNFACE)
    return win32gui.DefWindowProc(hwnd, pesan, wparam, lparam)


def _thread_ui():
    import win32api
    import win32con
    import win32gui

    try:
        for nama in ("vb6mcp_konsultasi", "vb6mcp_konsultasi_utama"):
            kelas = win32gui.WNDCLASS()
            kelas.lpfnWndProc = _prosedur
            kelas.lpszClassName = nama
            kelas.hInstance = win32api.GetModuleHandle(None)
            kelas.hbrBackground = win32con.COLOR_BTNFACE + 1
            kelas.hCursor = win32gui.LoadCursor(0, win32con.IDC_ARROW)
            try:
                win32gui.RegisterClass(kelas)
            except win32gui.error:
                pass
        _ui["font"], _ui["font_tebal"] = _font(), _font(tebal=True)
        # jendela utama tersembunyi (message-only) penerima WM_BARU; jendela pertanyaan dibuat per pertanyaan
        _ui["hwnd_utama"] = win32gui.CreateWindowEx(0, "vb6mcp_konsultasi_utama", "vb6-mcp konsultasi", 0,
                                                    0, 0, 0, 0, win32con.HWND_MESSAGE, 0,
                                                    win32api.GetModuleHandle(None), None)
    finally:
        _ui["siap"].set()
    if not _ui["hwnd_utama"]:
        return
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if _ui["hwnd"] and user32.IsDialogMessageW(_ui["hwnd"], ctypes.byref(msg)):   # Tab/Enter antar-kontrol
            continue
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))
