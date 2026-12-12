"""Membuat video panduan pemasangan & pemakaian MCP-VB6 untuk tim RS.

Menghasilkan:
  - docs/PANDUAN_PASANG_MCP_VB6.mp4 (1280x720, 24 fps, H.264)
  - opsional --preview <folder> untuk menyimpan 1 PNG per segmen untuk pemeriksaan visual.

Pemakaian:
  .venv\\Scripts\\python.exe tes\\skrip\\buat_video_pasang.py [--preview <folder>]
"""

import argparse
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LEBAR, TINGGI = 1280, 720
FPS = 24
REPO = Path(__file__).resolve().parents[2]
KELUARAN_DEFAULT = REPO / "docs" / "PANDUAN_PASANG_MCP_VB6.mp4"

# Palet warna
BG = (15, 23, 42)          # slate-900
BG_ATAS = (20, 31, 56)
KARTU = (248, 250, 252)    # slate-50
KARTU_GELAP = (30, 41, 59) # slate-800
GARIS = (203, 213, 225)    # slate-300
GARIS_GELAP = (51, 65, 85)
TEKS = (15, 23, 42)
TEKS_REDUP = (71, 85, 105)
TEKS_TERANG = (241, 245, 249)
BIRU = (14, 165, 233)      # sky-500
BIRU_TUA = (3, 105, 161)
HIJAU = (16, 185, 129)     # emerald-500
HIJAU_MUDA = (209, 250, 229)
HIJAU_TUA = (6, 95, 70)
KUNING = (245, 158, 11)
KUNING_MUDA = (254, 243, 199)
KUNING_TUA = (146, 64, 14)
WIN_BG = (240, 240, 240)
WIN_BIRU = (0, 102, 204)

FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"
FONT_MONO_B = r"C:\Windows\Fonts\consolab.ttf"

_CACHE_FONT = {}


def font(path, ukuran):
    kunci = (path, ukuran)
    if kunci not in _CACHE_FONT:
        _CACHE_FONT[kunci] = ImageFont.truetype(path, ukuran)
    return _CACHE_FONT[kunci]


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def gambar_header(d, langkah_aktif, sub_langkah, progres_total):
    # Latar atas
    d.rectangle([0, 0, LEBAR, 92], fill=BG_ATAS)
    d.line([0, 92, LEBAR, 92], fill=GARIS_GELAP, width=2)

    d.text((40, 18), "MCP-VB6", font=font(FONT_BOLD, 28), fill=BIRU)
    d.text((178, 24), "Panduan Pasang & Pakai (Tim RS)", font=font(FONT_REG, 22), fill=TEKS_TERANG)

    # Step pill 1..5
    nama_step = ["1. Ambil", "2. Pasang", "3. Broker", "4. Proyek", "5. Cek"]
    x0 = 640
    for idx, label in enumerate(nama_step, 1):
        w = 112
        x = x0 + (idx - 1) * 120
        y = 22
        if idx < langkah_aktif:
            isi, fg, tepi = HIJAU_TUA, HIJAU_MUDA, HIJAU
        elif idx == langkah_aktif:
            isi, fg, tepi = BIRU, (255, 255, 255), BIRU
        else:
            isi, fg, tepi = KARTU_GELAP, (148, 163, 184), GARIS_GELAP
        d.rounded_rectangle([x, y, x + w, y + 40], radius=20, fill=isi, outline=tepi, width=2)
        bbox = d.textbbox((0, 0), label, font=font(FONT_BOLD, 16))
        tw = bbox[2] - bbox[0]
        d.text((x + (w - tw) // 2, y + 9), label, font=font(FONT_BOLD, 16), fill=fg)

    # Progress bar halus di bawah
    d.rectangle([0, TINGGI - 8, LEBAR, TINGGI], fill=KARTU_GELAP)
    d.rectangle([0, TINGGI - 8, int(LEBAR * progres_total), TINGGI], fill=BIRU)
    if sub_langkah:
        d.text((40, TINGGI - 38), sub_langkah, font=font(FONT_REG, 17), fill=(148, 163, 184))


def gambar_kursor(d, x, y, klik=0.0):
    x, y = int(x), int(y)
    if klik > 0:
        r = int(10 + 26 * klik)
        d.ellipse([x - r, y - r, x + r, y + r], outline=BIRU, width=3)
    # Panah putih bertutup hitam
    pts = [(x, y), (x, y + 26), (x + 7, y + 20), (x + 13, y + 31), (x + 17, y + 29), (x + 11, y + 18), (x + 20, y + 18)]
    d.polygon(pts, fill=(255, 255, 255), outline=(15, 23, 42))


def kartu_uac(d, x, y, w, judul_app):
    d.rounded_rectangle([x, y, x + w, y + 165], radius=12, fill=(255, 255, 255), outline=KUNING, width=3)
    d.rectangle([x + 3, y + 3, x + w - 3, y + 42], fill=(230, 240, 250))
    d.text((x + 16, y + 11), "User Account Control (Windows)", font=font(FONT_BOLD, 16), fill=TEKS)
    d.text((x + 16, y + 54), f"Izinkan {judul_app} berjalan sebagai Admin?", font=font(FONT_REG, 17), fill=TEKS)
    # Tombol Yes disorot
    d.rounded_rectangle([x + 16, y + 104, x + 156, y + 144], radius=6, fill=WIN_BIRU)
    d.text((x + 62, y + 113), "Yes", font=font(FONT_BOLD, 18), fill=(255, 255, 255))
    d.rounded_rectangle([x + 172, y + 104, x + 292, y + 144], radius=6, fill=(226, 232, 240))
    d.text((x + 218, y + 113), "No", font=font(FONT_REG, 18), fill=TEKS)


# ------------------------------------------------------------------ 6 segmen

def segmen_0_pembuka(t, dur, prog):
    img = Image.new("RGB", (LEBAR, TINGGI), BG)
    d = ImageDraw.Draw(img)
    gambar_header(d, 0, "Pengenalan singkat alur pemasangan & pemakaian", prog)

    d.text((80, 145), "Cara Pasang & Pakai MCP-VB6", font=font(FONT_BOLD, 48), fill=(255, 255, 255))
    d.text((80, 212), "1 Klik Pasang  ·  Daftar Proyek Tanpa PowerShell  ·  Aman untuk Database RS",
           font=font(FONT_REG, 24), fill=BIRU)

    kartu = [
        ("1. Pasang 1-Klik", "Klik 2x pasang.cmd — otomatis\nsiapkan Python 3.12, paket,\nbroker, & AI harness.", BIRU),
        ("2. Pindah Proyek Mudah", "IGD, Laborat, Farmasi? Daftar\nlewat jendela broker tanpa\nperintah PowerShell.", HIJAU),
        ("3. Aman untuk RS", "Database dijaga kotak izin\nAdmin; file VB6 punya backup\n& rollback otomatis.", KUNING),
    ]
    for i, (judul, isi, aksen) in enumerate(kartu):
        muncul = ease((t - i * 0.5) / 0.8)
        dy = int(lerp(30, 0, muncul))
        x = 80 + i * 384
        y = 315 + dy
        d.rounded_rectangle([x, y, x + 352, y + 235], radius=16, fill=KARTU_GELAP, outline=aksen, width=2)
        d.rectangle([x + 24, y + 24, x + 76, y + 30], fill=aksen)
        d.text((x + 24, y + 48), judul, font=font(FONT_BOLD, 24), fill=(255, 255, 255))
        d.text((x + 24, y + 98), isi, font=font(FONT_REG, 18), fill=(203, 213, 225), spacing=6)

    return img


def segmen_1_ambil(t, dur, prog):
    img = Image.new("RGB", (LEBAR, TINGGI), BG)
    d = ImageDraw.Draw(img)
    gambar_header(d, 1, "Langkah 1 dari 5: Siapkan folder C:\\MCPVB6", prog)

    d.text((64, 122), "Langkah 1: Siapkan Folder C:\\MCPVB6", font=font(FONT_BOLD, 34), fill=(255, 255, 255))
    d.text((64, 168), "Ambil repository ke C:\\MCPVB6 (atau salin folder dari flashdisk tim RS)",
           font=font(FONT_REG, 21), fill=(203, 213, 225))

    # Terminal
    d.rounded_rectangle([64, 224, 1216, 490], radius=14, fill=(10, 15, 28), outline=GARIS_GELAP, width=2)
    d.rectangle([64, 224, 1216, 266], fill=KARTU_GELAP)
    d.text((88, 234), "Command Prompt / PowerShell", font=font(FONT_BOLD, 16), fill=(148, 163, 184))

    perintah = "git clone https://github.com/lapekoque/MCPVB6.git C:\\MCPVB6"
    n_ketik = int(lerp(0, len(perintah), min(1.0, t / 3.2)))
    d.text((92, 296), f"C:\\> {perintah[:n_ketik]}", font=font(FONT_MONO_B, 23), fill=(125, 211, 252))
    if t > 3.6:
        d.text((92, 348), "Cloning into 'C:\\MCPVB6'...", font=font(FONT_MONO, 20), fill=(203, 213, 225))
    if t > 5.0:
        d.text((92, 386), "Receiving objects: 100%, done.", font=font(FONT_MONO, 20), fill=HIJAU)
    if t > 5.8:
        d.text((92, 428), "Folder C:\\MCPVB6 siap!", font=font(FONT_BOLD, 22), fill=HIJAU)

    # Catatan offline
    d.rounded_rectangle([64, 520, 1216, 636], radius=14, fill=KARTU_GELAP, outline=KUNING, width=2)
    d.text((92, 538), "Mode Offline (PC tanpa internet):", font=font(FONT_BOLD, 21), fill=KUNING)
    d.text((92, 574), "Salin folder C:\\MCPVB6 bersama folder paket_offline\\ dari flashdisk tim RS.",
           font=font(FONT_REG, 20), fill=TEKS_TERANG)
    return img


def segmen_2_pasang(t, dur, prog):
    img = Image.new("RGB", (LEBAR, TINGGI), BG)
    d = ImageDraw.Draw(img)
    gambar_header(d, 2, "Langkah 2 dari 5: Klik 2x pasang.cmd (otomatis pasang semua kebutuhan)", prog)

    d.text((64, 118), "Langkah 2: Klik 2x pasang.cmd", font=font(FONT_BOLD, 34), fill=(255, 255, 255))
    d.text((64, 164), "Semua kebutuhan (Python 3.12, paket, broker Admin, AI harness) dipasang otomatis.",
           font=font(FONT_REG, 20), fill=(203, 213, 225))

    # Kiri: Windows Explorer
    d.rounded_rectangle([64, 214, 580, 500], radius=12, fill=KARTU, outline=GARIS, width=2)
    d.rectangle([64, 214, 580, 256], fill=(226, 232, 240))
    d.text((84, 224), "Explorer  >  C:\\MCPVB6", font=font(FONT_BOLD, 17), fill=TEKS)

    berkas = [
        ("docs", "Folder", False),
        ("src", "Folder", False),
        ("pasang.cmd", "Windows Batch File  (KLIK 2x)", True),
        ("pasang.ps1", "PowerShell Script", False),
        ("requirements.txt", "Text Document", False),
    ]
    for i, (nama, tipe, sorot) in enumerate(berkas):
        y = 274 + i * 40
        if sorot:
            d.rounded_rectangle([80, y - 4, 564, y + 32], radius=6, fill=(219, 234, 254), outline=BIRU, width=2)
        d.text((96, y + 2), nama, font=font(FONT_BOLD if sorot else FONT_REG, 18), fill=BIRU_TUA if sorot else TEKS)
        d.text((285, y + 3), tipe, font=font(FONT_REG, 15), fill=TEKS_REDUP)

    if 2.4 <= t <= 5.5:
        kartu_uac(d, 96, 488, 452, "pemasang MCP-VB6")

    # Kanan: Konsol pemasangan
    d.rounded_rectangle([612, 214, 1216, 652], radius=12, fill=(10, 15, 28), outline=GARIS_GELAP, width=2)
    d.rectangle([612, 214, 1216, 256], fill=KARTU_GELAP)
    d.text((634, 224), "Administrator: Pemasang Otomatis MCP-VB6", font=font(FONT_BOLD, 17), fill=BIRU)

    langkah_konsol = [
        (4.5, "[OK] Sumber paket: ONLINE / paket_offline\\"),
        (6.0, "[OK] Python 3.12 (64-bit) terpasang"),
        (7.8, "[OK] .venv & paket requirements.txt siap"),
        (9.6, "[OK] Broker -> C:\\Program Files\\vb6-mcp-bundle"),
        (10.8, "[OK] 2 Shortcut Start Menu dibuat"),
        (12.0, "[OK] Terdaftar di Claude Code & Antigravity"),
        (13.0, "PEMASANGAN SELESAI!"),
    ]
    y_k = 282
    for waktu_muncul, teks in langkah_konsol:
        if t >= waktu_muncul:
            warna = (110, 231, 183) if "SELESAI" in teks else HIJAU
            f = font(FONT_BOLD, 20) if "SELESAI" in teks else font(FONT_MONO, 17)
            d.text((638, y_k), teks, font=f, fill=warna)
            y_k += 46

    # Kursor klik ke pasang.cmd (t 0..3)
    if t < 3.0:
        cx = lerp(420, 210, ease(t / 1.5))
        cy = lerp(460, 368, ease(t / 1.5))
        klik = (t - 1.6) / 0.5 if 1.6 <= t <= 2.1 else 0.0
        gambar_kursor(d, cx, cy, klik)

    return img


def segmen_3_broker(t, dur, prog):
    img = Image.new("RGB", (LEBAR, TINGGI), BG)
    d = ImageDraw.Draw(img)
    gambar_header(d, 3, "Langkah 3 dari 5: Nyalakan Broker Admin dari Start Menu", prog)

    d.text((64, 118), "Langkah 3: Nyalakan Broker VB6 (MCP)", font=font(FONT_BOLD, 34), fill=(255, 255, 255))
    d.text((64, 164), "VB6 berjalan sebagai Admin. Broker menjadi jembatan aman antara AI dan VB6.",
           font=font(FONT_REG, 20), fill=(203, 213, 225))

    # Kiri: Start Menu
    d.rounded_rectangle([64, 218, 560, 470], radius=14, fill=(30, 41, 59), outline=GARIS_GELAP, width=2)
    d.text((88, 236), "Start Menu  >  All Apps", font=font(FONT_BOLD, 18), fill=(148, 163, 184))

    d.rounded_rectangle([84, 280, 540, 344], radius=10, fill=BIRU_TUA, outline=BIRU, width=2)
    d.text((104, 294), "Broker VB6 (MCP)", font=font(FONT_BOLD, 21), fill=(255, 255, 255))
    d.text((104, 320), "Jalankan setiap mulai kerja (Run as Admin)", font=font(FONT_REG, 14), fill=(224, 242, 254))

    d.rounded_rectangle([84, 360, 540, 424], radius=10, fill=KARTU_GELAP, outline=GARIS_GELAP, width=1)
    d.text((104, 374), "Atur Folder Project (MCP)", font=font(FONT_BOLD, 19), fill=TEKS_TERANG)
    d.text((104, 399), "Tambah/hapus folder project tanpa PowerShell", font=font(FONT_REG, 14), fill=(148, 163, 184))

    if 2.2 <= t <= 5.2:
        kartu_uac(d, 84, 488, 456, "Broker VB6 (MCP)")

    # Kanan: Jendela Broker menyala
    d.rounded_rectangle([600, 218, 1216, 610], radius=12, fill=(10, 15, 28), outline=HIJAU if t > 5.2 else GARIS_GELAP, width=2)
    d.rectangle([600, 218, 1216, 260], fill=KARTU_GELAP)
    d.text((622, 228), "Administrator: Broker VB6 (MCP)", font=font(FONT_BOLD, 17), fill=TEKS_TERANG)

    if t > 5.2:
        d.text((628, 286), "vb6-broker 1.0.0   MODE: PAKAI   hak akses: admin", font=font(FONT_MONO_B, 17), fill=HIJAU)
        d.text((628, 322), "Manifest cocok, sidik kode terpasang OK.", font=font(FONT_MONO, 17), fill=TEKS_TERANG)
        d.text((628, 358), "Mati sendiri setelah menganggur 120 menit.", font=font(FONT_MONO, 17), fill=(203, 213, 225))
        d.rounded_rectangle([628, 420, 1184, 540], radius=12, fill=HIJAU_TUA, outline=HIJAU, width=2)
        d.text((654, 444), "Siap Melayani!", font=font(FONT_BOLD, 24), fill=(255, 255, 255))
        d.text((654, 482), "Biarkan jendela ini terbuka selama bekerja dengan VB6.", font=font(FONT_REG, 18), fill=HIJAU_MUDA)
    else:
        d.text((628, 290), "Menunggu Broker VB6 (MCP) dinyalakan...", font=font(FONT_REG, 20), fill=(148, 163, 184))

    if t < 2.6:
        cx = lerp(460, 260, ease(t / 1.4))
        cy = lerp(450, 312, ease(t / 1.4))
        klik = (t - 1.5) / 0.5 if 1.5 <= t <= 2.0 else 0.0
        gambar_kursor(d, cx, cy, klik)

    return img


def segmen_4_proyek(t, dur, prog):
    img = Image.new("RGB", (LEBAR, TINGGI), BG)
    d = ImageDraw.Draw(img)
    gambar_header(d, 4, "Langkah 4 dari 5: Pindah proyek (IGD -> Laborat) lewat jendela broker", prog)

    d.text((64, 114), "Langkah 4: Daftar Proyek Tanpa PowerShell", font=font(FONT_BOLD, 34), fill=(255, 255, 255))
    d.text((64, 158), "Misal pindah dari IGD ke Laborat: buka di VB6 -> minta AI -> klik Izinkan di jendela broker.",
           font=font(FONT_REG, 20), fill=(203, 213, 225))

    # Mockup jendela broker Daftar Folder
    wx, wy, ww, wh = 130, 206, 760, 415
    d.rounded_rectangle([wx, wy, wx + ww, wy + wh], radius=10, fill=WIN_BG, outline=BIRU, width=3)
    d.rectangle([wx + 3, wy + 3, wx + ww - 3, wy + 40], fill=(255, 255, 255))
    d.text((wx + 16, wy + 10), "Daftar Folder Project VB6 (MCP-VB6)", font=font(FONT_BOLD, 17), fill=TEKS)

    d.text((wx + 24, wy + 54), "Folder project VB6 yang diminta AI:", font=font(FONT_BOLD, 17), fill=TEKS)
    d.rectangle([wx + 24, wy + 82, wx + ww - 24, wy + 114], fill=(255, 255, 255), outline=(148, 163, 184), width=1)
    d.text((wx + 34, wy + 88), r"D:\RunningSource\Aplikasi Laborat", font=font(FONT_MONO_B, 17), fill=TEKS)

    d.text((wx + 24, wy + 126), "Project VB6 (.vbp) ditemukan:", font=font(FONT_REG, 16), fill=TEKS_REDUP)
    d.text((wx + 260, wy + 126), "PrjLaborat.vbp", font=font(FONT_BOLD, 17), fill=BIRU_TUA)

    d.text((wx + 24, wy + 162), "Folder terdaftar saat ini:", font=font(FONT_REG, 16), fill=TEKS_REDUP)
    d.rectangle([wx + 24, wy + 188, wx + ww - 24, wy + 274], fill=(255, 255, 255), outline=(148, 163, 184), width=1)
    d.text((wx + 34, wy + 198), r"D:\RunningSource\Aplikasi IGD", font=font(FONT_MONO, 16), fill=TEKS)
    if t >= 9.0:
        d.text((wx + 34, wy + 228), r"D:\RunningSource\Aplikasi Laborat   (BARU)", font=font(FONT_MONO_B, 16), fill=HIJAU_TUA)

    # Tombol
    tertekan = 8.4 <= t <= 8.9
    warna_btn = (5, 150, 105) if tertekan else HIJAU
    d.rounded_rectangle([wx + 24, wy + 300, wx + 250, wy + 344], radius=6, fill=warna_btn)
    d.text((wx + 48, wy + 311), "Izinkan & Daftarkan", font=font(FONT_BOLD, 18), fill=(255, 255, 255))

    d.rounded_rectangle([wx + 268, wy + 300, wx + 478, wy + 344], radius=6, fill=(226, 232, 240), outline=(148, 163, 184))
    d.text((wx + 292, wy + 311), "Pilih Folder Lain...", font=font(FONT_REG, 17), fill=TEKS)

    d.rounded_rectangle([wx + ww - 144, wy + 300, wx + ww - 24, wy + 344], radius=6, fill=(226, 232, 240), outline=(100, 116, 139), width=2)
    d.text((wx + ww - 108, wy + 311), "Tolak", font=font(FONT_BOLD, 17), fill=TEKS)

    d.text((wx + 24, wy + 366), "Perubahan langsung berlaku tanpa restart broker atau Reconnect MCP.",
           font=font(FONT_REG, 15), fill=TEKS_REDUP)

    # Badge kanan
    if t >= 9.2:
        d.rounded_rectangle([914, 230, 1230, 440], radius=14, fill=HIJAU_TUA, outline=HIJAU, width=2)
        d.text((936, 256), "Langsung Aktif!", font=font(FONT_BOLD, 25), fill=(255, 255, 255))
        d.text((936, 302), "Tanpa PowerShell.\nTanpa restart broker.\nTanpa Reconnect MCP.", font=font(FONT_REG, 19), fill=HIJAU_MUDA)

    d.rounded_rectangle([914, 466, 1230, 620], radius=14, fill=KARTU_GELAP, outline=GARIS_GELAP, width=2)
    d.text((936, 486), "Atur Mandiri Kapan Saja:", font=font(FONT_BOLD, 19), fill=BIRU)
    d.text((936, 522), "Start Menu ->\nAtur Folder Project (MCP)", font=font(FONT_REG, 19), fill=TEKS_TERANG)

    if 3.0 <= t <= 10.5:
        p = ease((t - 3.0) / 4.5)
        cx = lerp(700, wx + 135, p)
        cy = lerp(280, wy + 322, p)
        klik = (t - 8.2) / 0.6 if 8.2 <= t <= 8.8 else 0.0
        gambar_kursor(d, cx, cy, klik)

    return img


def segmen_5_selesai(t, dur, prog):
    img = Image.new("RGB", (LEBAR, TINGGI), BG)
    d = ImageDraw.Draw(img)
    gambar_header(d, 5, "Langkah 5 dari 5: Cek kesiapan & aturan kerja aman", prog)

    d.text((64, 116), "Langkah 5: Cek & Mulai Bekerja", font=font(FONT_BOLD, 34), fill=(255, 255, 255))
    d.text((64, 162), "Di AI harness (Claude Code / Antigravity), jalankan health_check sekali untuk memastikan siap.",
           font=font(FONT_REG, 20), fill=(203, 213, 225))

    # Kiri: Chat + hasil health_check
    d.rounded_rectangle([64, 218, 660, 622], radius=14, fill=KARTU_GELAP, outline=GARIS_GELAP, width=2)
    d.rounded_rectangle([88, 244, 470, 294], radius=12, fill=BIRU_TUA)
    d.text((108, 257), 'Anda: "jalankan health_check"', font=font(FONT_BOLD, 19), fill=(255, 255, 255))

    if t >= 2.0:
        d.rounded_rectangle([88, 318, 636, 594], radius=12, fill=HIJAU_TUA, outline=HIJAU, width=2)
        d.text((112, 338), "Hasil health_check: SIAP", font=font(FONT_BOLD, 22), fill=(255, 255, 255))
        baris = [
            "broker.mode          : pakai",
            "elevasi_dicek_mcp    : admin",
            "kode_terbaru         : true",
            "folder_project       : Aplikasi IGD,",
            "                       Aplikasi Laborat",
        ]
        for idx, b in enumerate(baris):
            d.text((112, 386 + idx * 36), b, font=font(FONT_MONO_B, 17), fill=HIJAU_MUDA)

    # Kanan: 3 Pengingat Penting
    d.rounded_rectangle([692, 218, 1216, 622], radius=14, fill=KARTU_GELAP, outline=KUNING, width=2)
    d.text((718, 240), "3 Aturan Kerja Aman Bersama AI", font=font(FONT_BOLD, 23), fill=KUNING)
    aturan = [
        ("1. Satu form, satu pihak", "Jangan mengedit form yang sedang\ndikerjakan AI secara bersamaan."),
        ("2. Jangan tekan Save di IDE", "Saat AI selesai mengedit file, tunggu\nAI membuka ulang project di IDE."),
        ("3. Aksi data dijaga Kotak Izin", "Tombol Simpan/Hapus/Posting ditolak\nkecuali Anda izinkan di kotak Admin."),
    ]
    for i, (j, isi) in enumerate(aturan):
        y = 300 + i * 104
        d.text((718, y), j, font=font(FONT_BOLD, 20), fill=(255, 255, 255))
        d.text((718, y + 30), isi, font=font(FONT_REG, 17), fill=(203, 213, 225))

    return img


SEGMEN = [
    ("00_pembuka", 5.0, segmen_0_pembuka),
    ("01_ambil_repo", 9.0, segmen_1_ambil),
    ("02_pasang_1klik", 14.0, segmen_2_pasang),
    ("03_nyalakan_broker", 10.0, segmen_3_broker),
    ("04_daftar_proyek", 16.0, segmen_4_proyek),
    ("05_cek_dan_mulai", 12.0, segmen_5_selesai),
]


def buat_video(keluaran=KELUARAN_DEFAULT, folder_preview=None):
    keluaran = Path(keluaran)
    keluaran.parent.mkdir(parents=True, exist_ok=True)
    if folder_preview:
        preview_dir = Path(folder_preview)
        preview_dir.mkdir(parents=True, exist_ok=True)
    else:
        preview_dir = None

    total_dur = sum(dur for _, dur, _ in SEGMEN)
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{LEBAR}x{TINGGI}",
        "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "23",
        "-preset", "medium",
        "-movflags", "+faststart",
        str(keluaran),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    waktu_berjalan = 0.0
    for nama, dur, fungsi in SEGMEN:
        n_frame = int(round(dur * FPS))
        frame_preview = int(n_frame * 0.72)
        for i in range(n_frame):
            t_lokal = i / FPS
            prog = (waktu_berjalan + t_lokal) / total_dur
            img = fungsi(t_lokal, dur, prog)
            if preview_dir and i == frame_preview:
                img.save(preview_dir / f"{nama}.png")
            proc.stdin.write(img.tobytes())
        waktu_berjalan += dur

    proc.stdin.close()
    _out, err = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg gagal ({proc.returncode}): {err.decode('utf-8', errors='replace')}")
    return keluaran, total_dur


def main(argv=None):
    parser = argparse.ArgumentParser(description="Buat video panduan pemasangan MCP-VB6.")
    parser.add_argument("--out", default=str(KELUARAN_DEFAULT), help="Path file MP4 keluaran")
    parser.add_argument("--preview", default=None, help="Simpan 1 gambar keyframe PNG per segmen ke folder ini")
    args = parser.parse_args(argv)

    hasil, dur = buat_video(args.out, args.preview)
    ukuran_kb = hasil.stat().st_size / 1024
    print(f"Video selesai: {hasil} ({dur:.1f} dtk, {ukuran_kb:.1f} KB)")


if __name__ == "__main__":
    main()
