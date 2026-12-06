# Project: MCP-VB6 (`vb6-mcp-bundle`, folder `C:\MCPVB6`)

> **Project ini terpisah dari STANDAR_AI_TIM** (keputusan pengguna 06-12-2026: "pisahkan dulu dari standar ai tim"; ditegaskan 07-12-2026: "ga usah kaitkan sama standar ai tim").
> Jangan menerapkan menu fitur standar, `sesi_kerja.ps1`, `buat_dokumen_project.ps1`, salinan `AGENTS.md`/`.clinerules`/`GEMINI.md`, atau format catatan standar di project ini. Fokus: membangun MCP.

## Keputusan pengguna — sudah final, JANGAN ditanyakan ulang
| Keputusan | Kutipan / tanggal |
|---|---|
| Project terpisah dari STANDAR_AI_TIM | "pisahkan dulu dari standar ai tim" 06-12; "ga usah kaitkan" 07-12 |
| Tidak push/menawarkan GitHub sampai pengguna bilang beres; cadangan hanya ke E: | "jangan naik dulu, kita bereskan masalah di lokal" 06-12; "jagnan ke github klo blm beres" 07-12 |
| Lanjut bangun MCP tanpa minta izin coding lagi; urutan P1: `health_check` (✔) → kerangka `vb6-broker` mode kembangkan → inspeksi/kendali IDE lewat broker → dialog → capture | "ki lanjut bikin mcpnya" 06-12; "sekarang fokus ke mcp" 07-12 |
| Masalah Admin VB6 tidak diuji ulang: VB6 tetap Admin, solusi = broker C9 | "jangna ulang dari awal" 06-12 |
| Broker: dinyalakan pengguna, mati setelah menganggur 2 jam; folder project pertama `D:\RunningSource\Aplikasi System Administration\` | "1 ya 2 ya 3 ya" 06-12 |
| C1–C10 disetujui (spesifikasi §8); C1 = 1 form/fitur, 1 pengerja | "oe" 06-12 |
| Python 3.12 berdampingan dengan 3.14 | "1 ya" 06-12 |
| Catatan aturan project SIMRS ditunda, ditawarkan setelah jelas | "simpan dulu ... nanti klo udah jelas baru tawarkan" 06-12 |
| Sebelum meminta pengguna menghapus folder: periksa ulang isinya dulu | pelajaran 06-12 (folder project pernah hilang) |
| UAC `ConsentPromptBehaviorAdmin` = 5 (naik Admin selalu ditanya) | "1 ya" 07-12 |
| Persetujuan aksi data (C5) lewat dialog MCP di harness; harness tanpa dialog → ditolak | "masuk ke harnes" 07-12 |
| vb6-mcp didaftarkan ke Claude Code lewat `.mcp.json` project | "1 ya" 07-12 |
| Kata tombol data ditambah dari pencarian kode SIMRS (closing, proses, eksekusi, set harga, perbaiki) | "2. cari" 07-12 |
| Saat aplikasi berjalan, Enter dan Alt+huruf/angka ikut minta izin (C5) | "3 ya" 07-12 |
| Aplikasi SIMRS bisa tersambung ke database uji **atau** produksi (dari `req.ocx`, terenkripsi) | "4. bisa dua duanya" 07-12; cara MCP mengetahuinya belum diputuskan |

Yang perlu ditanyakan hanya hal yang **belum** ada di tabel ini.

## Patokan
- **Spesifikasi:** `docs/SPESIFIKASI_MCP.md`; **§8 menang** atas §1–§7. Aturan inti MCP tidak diubah tanpa persetujuan pengguna.
- **Hak akses (C9):** `docs/RANCANGAN_C9_HELPER_ADMIN.md` (disetujui).
- **Riwayat:** `docs/RIWAYAT_PERKEMBANGAN.md` (entri terbaru di atas).
- Pengerjaan berurutan P1 → P2 → P3; tiap tahap diuji sungguhan. Setiap tool pendek dan atomik, target ≤15 detik (C8).

## Lingkungan
- Python **3.12** di `.venv\` (`.venv\Scripts\python.exe`); Python 3.14 bawaan tidak dipakai.
- VB6: `C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE`, **hanya berfungsi sebagai Admin** (`AppCompatFlags\Layers` = `~ RUNASADMIN WINXPSP2`).
- Harness AI + `vb6-mcp` = pengguna biasa; `vb6-broker` = Admin, dinyalakan pengguna, mati setelah menganggur 2 jam.
- Folder project VB6 terdaftar pertama: `D:\RunningSource\Aplikasi System Administration\`.
- MCP tidak mengakses database. Aksi data di aplikasi uji: C5 (diblokir sampai pengguna setuju), C6 (data uji saja, log tanpa isi teks kontrol).

## Git & cadangan
- Cabang `main`. Setelah commit: `git push cadangan main` (`E:\CADANGAN_GIT\MCPVB6.git`).
- **Jangan push ke GitHub** (`origin`) sebelum pengguna menyatakan beres ("jagnan ke github klo blm beres").

## Pelajaran teknis
- Python/heredoc yang dijalankan dari Git Bash pernah gagal menulis file dengan benar (07-12-2026). Penulisan file dibuktikan dengan membaca ulang; untuk file berisi `\`, pakai alat tulis file atau PowerShell.
- Uji yang menjalankan VB6: pastikan IDE benar-benar terbuka (kelas jendela `wndclass_desked_gsk`), lalu periksa perubahan registry HKCU sesudahnya.
- Hasil compile percobaan ke `uji/`; hash `.vbp` sebelum = sesudah.

## Gaya kode
- Komentar, pesan, dan nama internal berbahasa Indonesia, mudah dibaca pemula. Nama tool MCP dan kunci kontrak JSON mengikuti spesifikasi.
