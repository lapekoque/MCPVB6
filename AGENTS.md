<!-- Salinan otomatis dari CLAUDE.md project ini. Jangan diubah langsung; ubah CLAUDE.md lalu jalankan C:\STANDAR_AI_TIM\buat_salinan_project.ps1. Induk standar: C:\STANDAR_AI_TIM\STANDAR_AI_TIM.md (repo https://github.com/lapekoque/STANDAR_AI_TIM); bila folder itu tidak ada, baca bagian 0 di bawah sebelum bekerja. -->

# Project: MCP-VB6 (`vb6-mcp-bundle`, folder `C:\MCPVB6`)

> Aturan khusus project ini. Standar umum tim ada di `STANDAR_AI_TIM.md` (terpasang sebagai aturan global AI). File ini **melengkapi** dan menetapkan nilai spesifik, tetapi **tidak melonggarkan** standar tersebut.
>
> Sumber tunggal aturan project. Salinan untuk AI lain dibuat dengan `C:\STANDAR_AI_TIM\buat_salinan_project.ps1 -Project "C:\MCPVB6"` (`AGENTS.md`, `.clinerules`); salinan jangan diubah langsung.

---

## 0. Induk standar (jangan dihapus; sejak Standar 2.10)
- File ini **turunan** dari **Standar AI Tim**, yang berlaku untuk **semua AI** (Claude Code, Cline, Copilot, Cursor, Codex, dll.), bukan hanya satu AI.
- **Lokal:** `C:\STANDAR_AI_TIM\STANDAR_AI_TIM.md` (indeks) + `C:\STANDAR_AI_TIM\topik\` (rincian).
- **Induk:** `https://github.com/lapekoque/STANDAR_AI_TIM` (private; akses dari penanggung jawab standar; cara pasang di `CARA_PASANG.md` repo itu).
- **AI yang tidak menemukan folder lokal itu** (project disalin ke komputer lain, atau AI tanpa aturan global): beri tahu pengguna, minta repo induk di-clone ke `C:\STANDAR_AI_TIM`, dan **jangan mengubah kode atau database** sebelum standar terbaca. Membaca dan menjelaskan kode tetap boleh.
- **Pagar minimum, berlaku walau standar belum terbaca:**
  - identitas pasien tidak dikirim ke luar sistem RS (layanan AI, percakapan dengan AI, internet, screenshot);
  - tidak ada `INSERT`/`UPDATE`/`DELETE`/DDL (termasuk aksi Simpan/Hapus di aplikasi saat uji) tanpa izin eksplisit pengguna beserta skripnya;
  - identitas pegawai (mis. `IdPegawai`) tidak ditulis, diubah, atau dihapus tanpa izin;
  - tidak mengarang fakta, struktur database, atau hasil uji;
  - rahasia (`.env`, password) tidak ditampilkan dan tidak diketik ke percakapan.
- **Melanjutkan pekerjaan (sejak Standar 2.11, semua AI & model):**
  - awal sesi: jalankan `C:\STANDAR_AI_TIM\buat_dokumen_project.ps1 -Project "C:\MCPVB6" -CekSaja`, lalu baca ringkasan + entri terakhir `docs/RIWAYAT_PERKEMBANGAN.md` (dan `docs/PETA_FITUR.md` › Prioritas saat ini + Kartu serah terima P1, bila sudah dibuat);
  - **bukti paham** 3–4 baris ke pengguna (P1 apa, sampai mana, menunggu apa, langkah berikutnya) sebelum bekerja;
  - lanjut dari *langkah berikutnya*; tidak melompat ke P2/P3 tanpa diminta; pertanyaan terbuka diajukan apa adanya;
  - akhir setiap permintaan: perbarui *langkah berikutnya*, entri riwayat, commit, lalu `git push cadangan main`.
- **Satu sesi kerja per project (sejak Standar 2.12):** sesi yang akan mengubah file menjalankan `C:\STANDAR_AI_TIM\sesi_kerja.ps1 -Project "C:\MCPVB6" -Aksi mulai -Agen "<alat / model>" -Pekerjaan "<P1>"`; bila ada sesi kerja lain yang aktif, sesi ini hanya memeriksa dan bertanya ke pengguna. Sebelum menulis catatan bersama/commit: `-Aksi cek`. Pesan commit diakhiri `AI: <alat> / <model>` (Claude Code: baris `Co-Authored-By`). `.sesi-kerja` masuk `.gitignore`.
- **Catatan bersama, satu cara untuk semua AI (sejak Standar 2.13):** mengikuti `C:\STANDAR_AI_TIM\topik\CATATAN_BERSAMA.md`. Setiap entri riwayat menyebut **Oleh: `<alat> / <model>`**.
- **Gaya kerja hanya sah bila tertulis:** cara kerja berlaku dari Standar AI Tim + file ini + `docs/`; memori milik satu AI hanya pengingat.

## 1. Lingkungan Basis Data
- **MCP ini tidak mengakses database.** Tidak ada koneksi DB di kode `vb6-mcp-bundle`.
- Aplikasi VB6 yang dikendalikan MCP bisa terhubung ke database SIMRS. Karena itu aksi data di aplikasi uji diatur spesifikasi §8 **C5** (diblokir sampai pengguna menyetujui; `db_target_declared` harus `uji`) dan **C6** (hanya data uji; log tanpa isi teks kontrol).

## 2. Konteks Teknis
- **Stack:** Python **3.12** (`py -3.12`, lokasi `%LOCALAPPDATA%\Python\pythoncore-3.12-64\`; Python 3.14 bawaan **tidak** dipakai), `mcp`, `pywinauto` (backend `win32`), `pywin32`, `pyautogui`, `Pillow`. Lingkungan terpisah di `.venv\` (tidak masuk git).
- **Sasaran:** Microsoft Visual Basic 6.0 IDE, `C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE`. Di komputer ini VB6 **hanya berfungsi sebagai Admin** (registry `AppCompatFlags\Layers` = `~ RUNASADMIN WINXPSP2`).
- **Hak akses (C9):** harness AI dan `vb6-mcp` = pengguna biasa; `vb6-broker` = Admin, dinyalakan pengguna. Rancangan: `docs/RANCANGAN_C9_HELPER_ADMIN.md`.
- **Folder project VB6 terdaftar pertama:** `D:\RunningSource\Aplikasi System Administration\`.
- **Status project:** baru, dimulai 06-12-2026 (telaah awal dari percakapan ChatGPT "Codex Untuk VB6", lihat riwayat).
- **Lingkungan project:** development.
- **Fitur standar:** belum dipilih (ditawarkan 06-12-2026).
- **Versi kode:** git, cabang `main`. Remote `cadangan` = `E:\CADANGAN_GIT\MCPVB6.git` (repo bare di SSD terpisah, keputusan pengguna 06-12-2026 "4 b"); remote `origin` = `https://github.com/lapekoque/MCPVB6.git`, **push ditunda** (keputusan pengguna: "jangan naik dulu, kita bereskan masalah di lokal").

## 3. Keamanan
- Rahasia (bila nanti ada) di `config.json`/`.env` lokal, keduanya di `.gitignore`.
- **Pengecualian & catatan khusus MCP:**
  - Bukan aplikasi web: aturan CSRF/route/sesi web tidak berlaku. Yang berlaku: allowlist operasi broker, pipe ber-ACL + token, path dinormalisasi, kode broker tidak bisa diubah tanpa Admin (rancangan C9 §3).
  - Kode yang berjalan sebagai Admin (broker) diperlakukan sebagai bagian paling sensitif: setiap perubahan broker disebut terpisah di riwayat.
- Python yang dijalankan dari Git Bash pernah melaporkan file tertulis padahal isinya tidak berubah (06-12-2026). Penulisan file dan uji tulis dibuktikan dengan membaca ulang hasilnya.

## 4. Lingkungan Uji
- Uji `vb6-mcp` dijalankan dengan `.venv\Scripts\python.exe` (Python 3.12).
- Hasil compile percobaan ke folder `uji/` (di `.gitignore`). `.vbp` asli tidak boleh berubah: bandingkan hash sebelum/sesudah.
- Setiap uji yang menjalankan VB6: periksa perubahan registry HKCU sesudahnya (pelajaran 06-12-2026), dan pastikan IDE benar-benar terbuka (kelas jendela `wndclass_desked_gsk`), bukan sekadar judul jendela.

## 5. Data Uji
- Uji runtime aplikasi VB6 hanya dengan data uji (C6). Penanda data uji mengikuti aturan project aplikasi SIMRS yang diuji.

## 6. Sumber Data Master & Objek Database
- Tidak berlaku (MCP tidak memakai database).

## 7. Aturan Kerja AI per Fitur
- **Spesifikasi** `docs/SPESIFIKASI_MCP.md` adalah patokan; **§8 menang** atas §1–§7 bila berbeda. Aturan inti MCP tidak diubah tanpa persetujuan pengguna (§7).
- Pengerjaan berurutan P1 → P2 → P3; tiap tahap diverifikasi.
- Setiap tool pendek dan atomik, target ≤15 detik (C8).
- Aturan calon project aplikasi SIMRS VB6 **bukan** bagian project ini: `docs/CATATAN_TUNDA_ATURAN_PROJECT_SIMRS.md` (ditunda).

## 8. Dokumentasi Project
- `docs/RIWAYAT_PERKEMBANGAN.md` (riwayat), `docs/SPESIFIKASI_MCP.md`, `docs/RANCANGAN_*.md`, `docs/TELAAH_SINKRON.md`.
- Dokumen standar lain dibuat sesuai fitur standar yang dipilih.

## Dampak keputusan di project ini (standar §9)
- kode: `src/vb6_mcp/` (server, `core/`, `tools/`), `data/`, `config.example.json`, `requirements.txt`;
- dokumen: `docs/SPESIFIKASI_MCP.md`, rancangan terkait, `docs/RIWAYAT_PERKEMBANGAN.md`, `README.md` (P3);
- aturan: file ini → salinan `AGENTS.md`/`.clinerules`;
- cadangan: `git push cadangan main` setelah commit.

## Gaya kerja project (sejak Standar 2.11)

| Kebiasaan | Isi singkat | Sumber / sejak |
|---|---|---|
| Cadangan lokal | Setelah commit: `git push cadangan main` (E:). Push ke GitHub menunggu izin pengguna | 06-12-2026, "4 b" |
| Gaya kode | Kode baru ramah pemula: komentar, pesan, dan nama internal berbahasa Indonesia; nama tool MCP dan kunci kontrak JSON mengikuti spesifikasi (Inggris) | 06-12-2026, standar KODE |
