# Project: MCP-VB6 (`vb6-mcp-bundle`, folder `C:\MCPVB6`)

> **Project ini terpisah dari STANDAR_AI_TIM** (keputusan pengguna 06-12-2026: "pisahkan dulu dari standar ai tim"; ditegaskan 07-12-2026: "ga usah kaitkan sama standar ai tim").
> Jangan menerapkan menu fitur standar, `sesi_kerja.ps1`, `buat_dokumen_project.ps1`, salinan `AGENTS.md`/`.clinerules`/`GEMINI.md`, atau format catatan standar di project ini. Fokus: membangun MCP.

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
