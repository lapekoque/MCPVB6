# SPESIFIKASI LENGKAP MCP: `vb6-mcp-bundle`

Dokumen spesifikasi teknis dan operasional khusus untuk membangun, mengonfigurasi, memelihara, dan menjalankan server **Model Context Protocol (MCP)** **`vb6-mcp-bundle`** di berbagai AI coding harness dan model LLM.

> **Catatan acuan:** **§8 menang atas §1–§7** (mis. pengaturan hak akses di §3 sudah digantikan oleh arsitektur broker Admin C9 di `docs/RANCANGAN_C9_HELPER_ADMIN.md`). Untuk status implementasi aktual, daftar bukti uji nyata, dan keputusan cakupan terbaru, baca [`docs/BUKTI_UJI_DAN_CAKUPAN.md`](BUKTI_UJI_DAN_CAKUPAN.md).

---

## 1. Peran & Cakupan MCP

- **Fungsi Utama:** Menyediakan antarmuka tool MCP lokal di Windows untuk berinteraksi secara *live* dengan **Microsoft Visual Basic 6.0 (VB6)** IDE dan aplikasi runtime (`ThunderRT6*`).
- **Hubungan dengan Harness:** Harness (Antigravity, Cline, Claude Code, Cursor, Windsurf, Roo Code, GitHub Copilot, dll.) bertindak sebagai ruang chat, ruang interupsi *live*, dan pemanggil tool MCP; `vb6-mcp-bundle` bertindak sebagai eksekutor inspeksi jendela, kontrol UI, pembaca dialog, tangkapan layar, penjaga file VB6, build CLI, serta pencatat masalah & *auto-fix*.
- **Cakupan Eksklusif:** Spesifikasi ini mengatur seluruh aspek MCP (`src/`, `core/`, `tools/`, `data/`, `config`, `version.json`, `README.md`) dan tidak mencampur aturan gaya penulisan kode aplikasi proyek pengguna.

---

## 2. Mode Eksekusi Paralel & Anti-Bentrok Kursor

- **Tanpa Giliran Kaku:** Pengguna memegang mouse dan workspace sendiri; pengguna bebas menggerakkan mouse dan bekerja kapan saja tanpa menunggu giliran dari MCP.
- **Interupsi *Live* di Harness:** Saat MCP atau model sedang bekerja, pengguna dapat langsung menyela lewat chat harness (atau tombol stop/interrupt). Proses **wajib** berhenti pada titik interupsi, membaca arahan terbaru, dan melanjutkan dari kondisi terakhir tanpa mengulang dari awal.
- **1 atau 2 Monitor:**
  - Setiap tool **wajib** menargetkan `HWND` atau window spesifik agar tidak salah sasaran saat banyak jendela terbuka pada 1 monitor.
  - Utamakan pesan/aksi berbasis `HWND` untuk kontrol standar agar tidak merebut fokus atau menarik kursor fisik pengguna.
  - Gunakan klik koordinat fisik (`pyautogui`) hanya bila benar-benar diperlukan (misalnya sel `MSFlexGrid` atau kontrol OCX yang tidak merespons pesan `HWND`), dengan `FAILSAFE` aktif.

---

## 3. Kompatibilitas OS, UAC/UIPI, DPI & Dependensi

- **Sistem Operasi:** Target utama **Windows 10 / Windows 11 (64-bit)**; **Windows Server** juga didukung selama sesi desktop GUI aktif (`RDP`/konsol lokal). Jika harness berada di luar Windows (macOS/Linux), server MCP tetap harus berjalan pada host Windows yang memiliki `VB6.EXE`.
- **Hak Akses (UAC / UIPI):** `VB6.EXE` dan proses harness/MCP **harus** berjalan pada level hak akses yang sama (disarankan sama-sama *Run as Administrator* saat menguji IDE) agar pesan Win32 tidak diblokir Windows UIPI.
- **VB6 IDE Mode:** Disarankan mengaktifkan **SDI Development Environment** (`Tools -> Options -> Advanced -> SDI Development Environment`).
- **DPI Scaling & Konversi `Twips ↔ Pixel`:**
  - Aktifkan *DPI Awareness* pada proses MCP agar koordinat fisik dan `rect` window/kontrol sesuai skala layar Windows aktif (`100%`, `125%`, `150%`, dll.).
  - Rumus konversi sadar DPI untuk `Twips` (`1 inch = 1440 Twips`):
    `Pixel = Twips * (DPI_aktif / 1440)`
  - Hitung titik klik relatif terhadap `rect` kontrol (`left + offset_x`, `top + offset_y`), bukan koordinat layar absolut statis.
- **Stack & Kontrol Versi:**
  - Python `3.10`–`3.12`, `mcp`, `pywinauto` (`win32` backend), `pywin32`, `pyautogui`, `Pillow`.
  - Gunakan *Semantic Versioning* (`MAJOR.MINOR.PATCH`) pada `version.json` dan rentang versi aman pada `requirements.txt`.
  - Pusatkan akses pustaka eksternal ke lapisan `core/` (`compat.py`, `io_vb6.py`, `dpi_twips.py`) agar pembaruan satu dependensi tidak memicu efek domino di seluruh tool.

---

## 4. Integritas File VB6, Backup, Rollback & Safety Guardrails

- **Encoding & Line Ending:** Setiap baca/tulis file `.vbp`, `.frm`, `.bas`, `.cls` **wajib** menggunakan `Windows-1252` (`cp1252`) dan `CRLF` (`\r\n`).
- **Auto-Backup & Rollback:**
  - Buat salinan backup ber-timestamp di `.backup_mcp/` pada direktori proyek aktif sebelum file sumber VB6 diubah atau dinormalisasi.
  - Kembalikan otomatis dari `.backup_mcp/` jika perubahan/normalisasi memicu error saat buka form atau compile (`VB6.EXE /make`).
- **Pagar Pengaman Aksi Berdampak:**
  - Beri jeda/konfirmasi sebelum memicu tombol atau alur yang berpotensi mengubah data penting/produksi (seperti simpan atau hapus data database).
- **Isolasi Konfigurasi & Lockfile Lintas Sesi:**
  - Pisahkan konfigurasi global (`VB6_EXE_PATH`, `MCP_LOG_DIR`, `MCP_RULES_DIR`) dari direktori kerja proyek aktif.
  - Gunakan lockfile (`.mcp_vb6.lock`) saat menulis file proyek atau menjalankan build agar tidak terjadi tabrakan antar-sesi.

---

## 5. Pencatat Masalah Lapangan & Auto-Fix Terukur

1. **Issue Pattern Store (`issue_patterns.json`):** Catat kegagalan tool, error runtime, atau kendala kontrol beserta konteks (`tool`, `control_class`, `ide_state`, `dpi_scale_percent`, `has_modal_dialog_32770`, `hwnd`).
2. **Learned Fix Rules (`learned_rules.json`):** Simpan jalur *fallback* teruji lintas sesi (misalnya `hwnd_click` -> `relative_rect_pixel_click_with_dpi` -> `send_key_navigation`, atau normalisasi `cp1252` + `CRLF`).
3. **Batas Percobaan & Pelaporan:** Batasi *auto-fix* maksimal **2–3 kali** per aksi; jika tetap gagal, hentikan dan laporkan detail error serta screenshot (`capture_window`) ke harness.

---

## 6. Prioritas Pengerjaan & Kontrak Skema MCP

### Prioritas 1 — Fondasi Inti & Auto-Fix Dasar
1. `health_check` & `compat` (cek Python, dependensi, `VB6.EXE`, UAC/Admin, DPI).
2. Inspeksi jendela & kontrol stabil via `HWND` (`Design`/`Run`/`Break`, daftar kontrol, `class`, teks, `rect`).
3. Interaksi UI & keyboard terarah (`set_text`, `click`, `keys`, `F5`, `F8`, `Ctrl+Break`, `Tab`, `Enter`, `Esc`) dengan *fallback* koordinat relatif `rect` + DPI (khususnya `MSFlexGrid`).
4. Penanganan dialog & error runtime (`#32770`: baca pesan, pilih tombol `OK`/`Yes`/`No`/`End`/`Debug`).
5. `capture_window` (screenshot window/form berdasarkan `HWND`).

### Prioritas 2 — Pengaman, Akurasi & Auto-Fix File/Koordinat
6. Penjaga encoding `cp1252` + `CRLF` dan normalisasi otomatis.
7. Auto-backup ke `.backup_mcp/` + *rollback* cepat.
8. Normalisasi DPI & konverter `Twips ↔ Pixel`.
9. Kompilasi CLI (`VB6.EXE /make`) & pembaca log build terstruktur.
10. Safety guardrails untuk aksi berdampak.

### Prioritas 3 — Pertumbuhan Adaptif, Observabilitas & Rilis GitHub
11. Pencatat pola masalah lapangan (`issue_patterns.json`).
12. Aturan *auto-fix* lintas sesi (`learned_rules.json`) dengan batas retry & *rollback*.
13. Logging diagnostik pemanggilan tool, durasi, dan hasil *auto-fix*.
14. `version.json` & `requirements.txt` terkendali.
15. Konfigurasi multi-harness (Antigravity, Cline, Claude Code, Cursor, Windsurf, Roo Code, GitHub Copilot), `README.md`, `.gitignore`, dan lisensi.

### Kontrak Skema JSON
- **`version.json`:** `bundle_name`, `bundle_version`, `release_stage`, `supported_os`, `vb6_ide_mode_recommended`, `dependencies`, `compatibility_policy`.
- **`config.example.json`:** `vb6` (`exe_path`, `encoding`, `line_ending`, `require_same_privilege_level`), `interaction` (`prefer_hwnd_messages`, `allow_physical_cursor_for_grid`, `pyautogui_failsafe`, `max_autofix_attempts_per_action`, `dpi_awareness_enabled`), `safety_guardrails` (`auto_backup_before_file_write`, `backup_dir_name`, `lockfile_name`, `confirm_before_destructive_or_data_write_actions`), `storage`.
- **`issue_patterns.json`:** `schema_version`, `patterns` (`pattern_id`, `category`, `trigger`, `context`, `occurrences`, `linked_rule_id`).
- **`learned_rules.json`:** `schema_version`, `rules` (`rule_id`, `enabled`, `matches_pattern_id`, `action_strategy`, `rollback_policy`, `stats`).

---

## 7. Protokol Kerja Model / Agen di Harness

- Jangan menulis kode implementasi penuh sebelum ada instruksi eksplisit untuk mulai coding.
- Saat mulai coding, kerjakan bertahap dari **Prioritas 1** dengan struktur modular (`src/`, `core/`, `tools/`, `data/`) dan verifikasi setelah tiap tahap.
- Patuhi interupsi pengguna di harness dan jangan ubah aturan inti MCP tanpa persetujuan pengguna.
---

## 8. Aturan Sinkronisasi (disetujui pengguna 06-12-2026)

> Tambahan atas §1–§7, hasil telaah `docs/TELAAH_SINKRON.md`. Bila berbeda dengan bagian sebelumnya, **bagian ini yang berlaku**. Salinan asli §1–§7: `sumber/SPESIFIKASI_MCP_asli_06-12-2026.md`.

### P1: fondasi interaksi
- **C7 Klik fisik:**
  - sebelum klik koordinat (`pyautogui`), MCP memastikan pengguna sedang tidak memakai mouse/keyboard (mis. `GetLastInputInfo`, diam ±1–2 detik) dan jendela sasaran benar;
  - bila pengguna aktif: tunda atau batalkan;
  - posisi kursor dikembalikan sesudahnya.
  - *(10-12-2026, "1 ya 2 hanya saat mengetik/mengklik")* **Keyboard sendiri MCP**: tombol dikirim broker sebagai PESAN ke jendela VB6 (`WM_KEYDOWN`/`WM_CHAR`, Shift/Ctrl/Alt lewat `AttachThreadInput`+`SetKeyboardState`); fokus, jendela depan, dan kursor pengguna tidak disentuh, jadi C7 (menunggu pengguna diam) **tidak** berlaku untuk cara ini. Urutan: pesan → menu IDE lewat UI Automation + fokus dikembalikan (`vb6_ide_menu`, daftar menu tetap tanpa Save/Make) → fisik (C7). **Kursor bayangan AI** (tanda tembus klik, hilang 2 dtk) tampil saat MCP mengetik/mengklik di VB6.
  - *(12-12-2026, lanjutan 36)* Ada tiga pelengkap:
    - **Pemanasan pengubah:** pesan Shift/Ctrl dikirim dan diproses VB6 sebelum status pengubah dipasang. Alt tidak ikut.
    - **Penjaga fokus:** berjalan 3 dtk sesudah setiap tombol, klik, menu, atau jawab dialog. Bila VB6 menarik dirinya ke depan, jendela pengguna dikembalikan (diperiksa tiap 0,02 dtk).
    - **Jendela pengguna diingat:** bila VB6 merebut posisi depan saat pengguna tidak menyentuh apa pun, aksi MCP berikutnya mengembalikan jendela pengguna. Bila pengguna sendiri mengklik VB6, pilihannya dihormati.
  - *(14-12-2026, lanjutan 53 — "koreksi karena sudah solving")* Karena penjaga fokus sudah aktif, IDE VB6 yang sedang diminimize kini dipulihkan otomatis oleh broker (`SW_RESTORE` pada `IDEOwner`) saat diperlukan oleh interaksi, `capture_window`, `vb6_reload_project`, atau `vb6_open_designer`, lalu fokus langsung dikembalikan ke jendela pengguna.
- **C8 Interupsi:** setiap tool pendek dan atomik (target ≤15 detik) serta menghormati pembatalan MCP. Rangkaian panjang dipecah menjadi banyak panggilan, sehingga interupsi jatuh di antara panggilan dan kondisi terakhir bisa dibaca ulang dari status IDE.
- **C9 Hak akses** *(diperbarui 06-12-2026, rancangan `docs/RANCANGAN_C9_HELPER_ADMIN.md` disetujui)*:
  - Di komputer pengembangan, VB6 **terbukti hanya berfungsi sebagai Admin**. Harness AI tetap pengguna biasa.
  - Dua bagian:
    - `vb6-mcp` (biasa, dijalankan harness);
    - `vb6-broker` (Admin, **dinyalakan pengguna** 1 klik per sesi, tidak pernah menyala sendiri, mati sendiri setelah menganggur **2 jam**).
  - Keduanya terhubung lewat named pipe ber-ACL pengguna + token sesi.
  - Broker hanya menjalankan **operasi allowlist**: kendali/inspeksi jendela milik `VB6.EXE` atau EXE uji, dialog, capture, `/make`. Tidak ada shell, registry, atau jaringan.
  - Folder project terdaftar pertama: `D:\RunningSource\Aplikasi System Administration\`.
  - Kode broker mode pakai dijalankan dari `C:\Program Files\vb6-mcp-bundle\` dengan cek hash. Mode kembangkan dari repo hanya saat pengguna sengaja menguji broker.
  - `health_check` melaporkan broker menyala/tidak, level broker & VB6 (cek **token elevasi**, bukan path proses), mode, versi, dan nilai `AppCompatFlags\Layers` VB6.

### P2: pengaman
- **C1 Satu form/fitur, satu pengerja:**
  - Saat MCP mengerjakan sebuah form/fitur, pengguna tidak mengerjakan form/fitur itu. Pengguna boleh mengawasi dan menyela kapan saja (§2).
  - Setelah MCP menulis file komponen yang sedang dimuat IDE, MCP **memuat ulang komponen itu di IDE**. Tujuannya agar hasil terlihat dan IDE tidak menyimpan versi lama dari memorinya.
  - Perilaku IDE terhadap file yang diubah dari luar **dibuktikan saat uji P2**.
- **C2 Rollback otomatis** hanya bila hash file masih sama dengan hasil tulisan MCP. Bila berbeda: tidak dikembalikan, dilaporkan, lalu ditanyakan.
- **C3 Encoding:**
  - baca/tulis byte-aman (5 byte cp1252 tak terdefinisi tetap utuh);
  - normalisasi `cp1252` + `CRLF` hanya pada file yang ditulis MCP; file lain cukup dilaporkan;
  - `.frx`/`.ctx`/`.res` tidak pernah diperlakukan sebagai teks.
- **C5 Aksi data:**
  - tombol/aksi yang bertanda Simpan/Hapus/Ubah/Posting/Save/Delete/Update (daftar dapat diatur) diblokir sampai **pengguna** menyetujui; konfirmasi oleh model tidak berlaku;
  - *(diperbarui 10-12-2026, `docs/RANCANGAN_C5_KOTAK_IZIN_BROKER.md` disetujui)* persetujuan **hanya** lewat kotak izin Windows milik broker Admin (bukan dialog harness): bawaan Tolak, ditolak otomatis setelah 60 dtk, jawaban < 1,5 dtk ditolak, satu kotak dalam satu waktu; izin yang dikirim pemanggil dibuang broker; tool menunggu ≤9 dtk lalu `permission_status`;
  - config memuat `db_target_declared`; selama belum dinyatakan `uji`, aksi data ditolak.
  - *(12-12-2026)* **Kotak Konsultasi** (`ask_programmer`/`consult_status`) TERPISAH dari C5. Isinya tanya-jawab keputusan teknis, bukan izin aksi data. Jendela milik broker, tanpa batas waktu, jawaban < 1,5 dtk ditolak. Jawaban dicatat broker ke `<project>\.mcp_vb6\KONSULTASI.md`. Teks yang tampak berisi identitas pasien ditolak. Centang "hanya uji" (jawaban = uji, bukan keputusan). Dipakai HANYA untuk hal yang perlu dikerjakan/dipastikan programmer; obrolan biasa lewat percakapan harness/agen.
- **C6 Privasi:**
  - uji runtime aplikasi hanya memakai data uji;
  - log dan `issue_patterns` tidak menyimpan isi teks kontrol (cukup class, nama, panjang);
  - `capture_window` punya opsi samarkan/blur.

### P3: pertumbuhan adaptif
- **C4 `learned_rules`:**
  - aturan baru tercatat sebagai kandidat (`enabled: false`);
  - fallback non-perusak (cara klik, navigasi keyboard) boleh aktif otomatis setelah lolos berulang;
  - aturan yang menulis file atau memicu aksi data wajib disetujui pengguna.
  - *(10-12-2026, `docs/RANCANGAN_P3.md` disetujui)* lebih ketat: aksi berbahaya (Yes/Save, Save changes, aksi data, tulis file) **tidak pernah** menjadi aturan; aktif otomatis setelah 3x lolos berturut-turut; file `aturan\learned_rules.json` di repo (git).
- **Add-in VBIDE** (VB6 Extensibility): kandidat jalur edit form/kode dari dalam IDE, setelah spike terbukti. **Ditunda** (keputusan 10-12-2026).

### Lain-lain (C10)
- `.backup_mcp/` dan `.mcp_vb6.lock` masuk `.gitignore` proyek; backup diberi batas umur/jumlah.
- Lockfile juga dihormati tool build.
- `health_check`/README mencatat: sesi RDP yang di-minimize membuat GUI tidak tergambar sehingga otomasi gagal.

### Di luar cakupan bundle ini
- Peta kode/indeks/Graphify dan Feature Registry/Sysadmin: bukan bagian `vb6-mcp-bundle` (lihat `docs/CATATAN_TUNDA_ATURAN_PROJECT_SIMRS.md`).
