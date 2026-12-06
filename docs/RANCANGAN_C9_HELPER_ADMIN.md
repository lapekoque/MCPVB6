# Rancangan C9: Helper Admin untuk kendali VB6

> **Status: DISETUJUI 06-12-2026** ("1 ya 2 ya 3 ya"); C9 di `SPESIFIKASI_MCP.md` §8 sudah diperbarui. Belum ada kode (spesifikasi §7).
> Dasar: keputusan pengguna 06-12-2026 "1 b". Bukti: VB6 di komputer ini hanya berfungsi sebagai Admin (galat 740 di path asli; salinan non-admin gagal `VB6TMPL.TLB`), lihat `RIWAYAT_PERKEMBANGAN.md`.

## 1. Masalah
Windows (UIPI) memblokir proses biasa mengendalikan jendela proses Admin. VB6 harus Admin. Harness AI (Claude Code, Cline, dll.) **tidak boleh** Admin, karena AI akan memegang hak Admin atas seluruh komputer.

## 2. Bentuk: dua bagian

```
Harness AI (pengguna biasa)
   │ stdio (MCP)
   ▼
vb6-mcp  (pengguna biasa)            ← dijalankan harness, berisi daftar tool MCP
   │ named pipe lokal + token sesi
   ▼
vb6-broker  (ADMIN)                  ← dinyalakan PENGGUNA, 1 klik "Run as administrator" per sesi
   │ pywinauto / Win32 / VB6.EXE /make
   ▼
VB6 IDE (Admin) + aplikasi yang diuji
```

- **`vb6-mcp`** (biasa): menerima panggilan tool dari harness, memeriksa argumen, meneruskannya ke broker. Pekerjaan yang tidak butuh Admin dikerjakan sendiri: baca file, cek kesehatan, membaca log.
- **`vb6-broker`** (Admin): hanya mengerjakan operasi yang butuh Admin, yaitu inspeksi/kendali jendela VB6, dialog, screenshot jendela VB6, `VB6.EXE /make`.
- Broker **tidak menyala sendiri**. Bila broker mati, tool yang butuh Admin menjawab jelas: *"Broker belum menyala: klik kanan `Mulai Broker VB6` → Run as administrator."*

## 3. Pagar keamanan broker (inti rancangan)
Broker berjalan sebagai Admin, sehingga **siapa pun yang bisa menyuruh broker = memegang Admin**. Karena itu:

1. **Daftar operasi tetap (allowlist).** Tidak ada perintah bebas: tidak ada shell, eksekusi program sembarang, tulis registry, atau jaringan.
2. **Sasaran dibatasi.** Kendali jendela hanya untuk HWND milik proses `VB6.EXE` atau EXE hasil compile di folder uji yang terdaftar. `/make` hanya untuk `.vbp` di folder project yang terdaftar di config, dengan keluaran ke folder uji.
3. **Penulisan file** (bila nanti ada) hanya di folder project terdaftar, mengikuti aturan C1–C3 (backup, hash, cp1252/CRLF). Path diperiksa sesudah dinormalisasi, sehingga `..\` atau symlink keluar folder ditolak.
4. **Pipe terkunci.** ACL pipe hanya untuk SID pengguna yang sedang login, ditambah **token sesi** acak yang dibuat broker saat menyala dan disimpan di file yang hanya bisa dibaca pengguna itu. Bila token salah, panggilan ditolak.
5. **Kode broker tidak boleh bisa diubah tanpa Admin.** Bila broker dijalankan dari folder yang bisa ditulis AI (repo `C:\MCPVB6`), AI dapat mengubah kode yang nanti berjalan sebagai Admin. Karena itu:
   - **Mode pakai:** broker + Python-nya (venv) dipasang ke `C:\Program Files\vb6-mcp-bundle\` lewat langkah *pasang* yang dijalankan pengguna sebagai Admin, setelah versi itu ditinjau. Broker hanya berjalan dari sana.
   - **Mode kembangkan:** broker dari repo, hanya saat pengguna sadar sedang menguji broker. Ditandai jelas di jendela broker.
   - Broker memeriksa hash file kodenya sendiri saat menyala; bila tidak cocok dengan manifest rilis, broker menolak menyala.
6. **Umur terbatas.** Broker mati sendiri setelah menganggur (usul: 2 jam) atau saat pengguna menutup jendelanya. Tidak ada mulai otomatis.
7. **Jejak.** Setiap panggilan dicatat (waktu, operasi, sasaran, hasil) **tanpa isi teks kontrol** (C6).
8. **Interupsi (C8).** Setiap operasi broker pendek (≤15 detik) dan bisa dibatalkan dari `vb6-mcp`.

## 4. Yang sengaja tidak dipilih
| Alternatif | Alasan ditolak |
|---|---|
| Harness/editor dijalankan Admin | AI memegang Admin atas seluruh komputer |
| Scheduled task "highest privileges" yang bisa dipicu tanpa UAC | AI bisa menyalakan proses Admin kapan saja tanpa persetujuan pengguna |
| VB6 tanpa Admin | Terbukti tidak berfungsi di komputer ini |

## 5. Dampak ke prioritas spesifikasi
- P1 `health_check` melaporkan: broker menyala/tidak, level broker, level VB6, mode (pakai/kembangkan), versi.
- Item P1 lain (inspeksi, interaksi, dialog, capture) dijalankan **lewat broker**.
- Langkah *pasang ke Program Files* masuk P3 (rilis). Selama P1–P2 dipakai **mode kembangkan**.

## 6. Keputusan (06-12-2026)
1. Batas menganggur broker: **2 jam** (disetujui).
2. Folder project terdaftar pertama: `D:\RunningSource\Aplikasi System Administration\` (disetujui).
