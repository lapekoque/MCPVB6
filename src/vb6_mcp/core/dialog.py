"""Penanganan dialog VB6 (spesifikasi §6 P1 no. 4). Dijalankan di broker (Admin).

Dialog = jendela kelas #32770 milik VB6.EXE: MsgBox aplikasi, error runtime/compile IDE,
login SourceSafe, dll. MCP membaca pesan + tombolnya, lalu menekan tombol yang diminta.
- Isian password (ES_PASSWORD) tidak pernah dibaca.
- C5: jawaban setuju (Yes/Ya/OK) pada dialog yang pesannya menyebut aksi data, saat aplikasi
  berjalan, mengikuti pagar aksi data (ditolak / butuh izin pengguna).
Dipanggil dari: broker/server_broker.py.
"""

import re

import pywintypes
import win32con
import win32gui

from vb6_mcp.core import interaksi, jendela

KELAS_DIALOG = "#32770"
ES_PASSWORD = 0x0020

# Tombol yang berarti "setuju/lanjutkan" (pemicu C5 bila pesannya tentang aksi data)
TOMBOL_SETUJU = {"ok", "yes", "ya", "retry", "ulangi", "lanjut"}


def normalisasi(teks):
    """'&Yes' -> 'yes'."""
    return interaksi.teks_tanpa_akselerator(teks)


def jenis_dialog(judul, pesan):
    """Perkiraan jenis dialog dari judul + pesan (untuk dibaca AI, bukan untuk pagar)."""
    gabung = " ".join(pesan)
    if re.search(r"Run-time error", gabung, re.IGNORECASE):
        return "error_runtime"
    if re.search(r"Compile error", gabung, re.IGNORECASE):
        return "error_compile"
    if "SourceSafe" in (judul or "") or judul == "Source Code Control" or "SourceSafe" in gabung:
        return "sourcesafe"
    return "pesan"


def isi_dialog(hwnd):
    """Membaca satu dialog: judul, pesan (teks Static), tombol, isian, dan pemiliknya."""
    pesan, tombol, isian = [], [], []
    anak = win32gui.GetWindow(hwnd, win32con.GW_CHILD)
    while anak:
        kelas = win32gui.GetClassName(anak)
        terlihat = bool(win32gui.IsWindowVisible(anak))
        if kelas == "Button" and terlihat:
            tombol.append({
                "teks": normalisasi(jendela.baca_teks(anak)),
                "hwnd": anak,
                "aktif": bool(win32gui.IsWindowEnabled(anak)),
            })
        elif kelas == "Static" and terlihat:
            teks = jendela.baca_teks(anak)
            if teks:
                pesan.append(teks)
        elif kelas == "Edit" and terlihat:
            gaya = win32gui.GetWindowLong(anak, win32con.GWL_STYLE)
            rahasia = bool(gaya & ES_PASSWORD)
            isian.append({
                "hwnd": anak,
                "rahasia": rahasia,
                "teks": None if rahasia else jendela.baca_teks(anak),
            })
        anak = win32gui.GetWindow(anak, win32con.GW_HWNDNEXT)

    judul = win32gui.GetWindowText(hwnd)
    pemilik = win32gui.GetWindow(hwnd, win32con.GW_OWNER)
    return {
        "hwnd": hwnd,
        "judul": judul,
        "jenis": jenis_dialog(judul, pesan),
        "pesan": pesan,
        "tombol": tombol,
        "isian": isian,
        "pemilik": {"hwnd": pemilik, "judul": win32gui.GetWindowText(pemilik)} if pemilik else None,
        "pid": jendela.pid_jendela(hwnd),
    }


def daftar_dialog(exe_vb6):
    """Semua dialog #32770 yang terlihat dan milik VB6.EXE."""
    hasil = []

    def periksa(hwnd, _):
        try:
            if (win32gui.IsWindowVisible(hwnd) and win32gui.GetClassName(hwnd) == KELAS_DIALOG
                    and jendela.jendela_milik_vb6(hwnd, exe_vb6)):
                hasil.append(isi_dialog(hwnd))
        except pywintypes.error:
            pass  # dialog hancur saat sedang dibaca (mis. tepat setelah Cancel): dilewati (P2-5)
        return True

    win32gui.EnumWindows(periksa, None)
    return hasil


def jawab_dialog(hwnd, exe_vb6, keamanan, nama_tombol, izin_pengguna=False):
    """Menekan tombol `nama_tombol` (mis. 'OK', 'Yes', 'End', 'Debug') pada dialog `hwnd`."""
    jendela.pastikan_sasaran(hwnd, exe_vb6)
    if win32gui.GetClassName(hwnd) != KELAS_DIALOG:
        raise interaksi.AksiDitolak(f"HWND {hwnd} bukan dialog (#32770).")

    data = isi_dialog(hwnd)
    dicari = normalisasi(nama_tombol)
    cocok = [t for t in data["tombol"] if t["teks"] == dicari]
    if not cocok:
        pilihan = ", ".join(t["teks"] for t in data["tombol"])
        raise interaksi.AksiDitolak(f"Tombol '{nama_tombol}' tidak ada di dialog. Pilihan: {pilihan}.")
    sasaran = cocok[0]
    if not sasaran["aktif"]:
        raise interaksi.AksiDitolak(f"Tombol '{sasaran['teks']}' sedang tidak aktif.")

    if dicari in TOMBOL_SETUJU and len(data["tombol"]) >= 2:
        # C5: "Yes" pada "Hapus data ini?" sama dengan menekan tombol Hapus.
        # Dialog dengan satu tombol saja (pemberitahuan) tidak memutuskan apa pun.
        pesan = " ".join(data["pesan"])
        interaksi.pastikan_bukan_aksi_data(
            hwnd, keamanan, izin_pengguna,
            teks=pesan, nama_aksi=f"{sasaran['teks']} pada dialog \"{pesan[:80]}\"",
        )

    depan = interaksi.jendela_pengguna(exe_vb6)
    win32gui.PostMessage(sasaran["hwnd"], win32con.BM_CLICK, 0, 0)
    # Lanjutan 36: sesudah dialog ditutup VB6 mengaktifkan IDE dan bisa merebut posisi depan -> dijaga
    interaksi.jaga_fokus(depan, exe_vb6)
    return {"cara": "BM_CLICK", "tombol": sasaran["teks"], "dialog": data["judul"]}
