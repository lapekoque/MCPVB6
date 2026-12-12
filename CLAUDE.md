# Project: MCP-VB6 (`vb6-mcp-bundle`, folder `C:\MCPVB6`)

> **Project ini terpisah dari STANDAR_AI_TIM** (keputusan pengguna 06-12-2026: "pisahkan dulu dari standar ai tim"; ditegaskan 07-12-2026: "ga usah kaitkan sama standar ai tim").
> Jangan menerapkan menu fitur standar, `sesi_kerja.ps1`, `buat_dokumen_project.ps1`, salinan `AGENTS.md`/`.clinerules`/`GEMINI.md`, atau format catatan standar di project ini. Fokus: membangun MCP.
> **Pengecualian (12-12-2026, "1 ya"):** `AGENTS.md`, `GEMINI.md`, dan `.clinerules` di project ini hanya berisi penunjuk ke file ini dan riwayat, tanpa aturan standar. Aturan baru tetap ditulis di sini saja.

## STATUS TERAKHIR — baca dulu bila obrolan hilang/reset (diperbarui 12-12-2026)
> **Berlaku untuk AI/model/harness/agen mana pun** (pengguna 12-12-2026: "agar pekerjaan bisa dilanjutkan oleh ai lain model lain harness lain dan agen lain"). Semua keputusan, jebakan, dan hasil uji tercatat di sini dan di `docs/RIWAYAT_PERKEMBANGAN.md` (entri teratas + bagian *Cara melanjutkan*). Ingatan pribadi satu AI bukan sumber. Yang ditemukan harus dicatat di kedua file sebelum pekerjaan dianggap selesai.

**SEKARANG (12-12-2026, lanjutan 36):**
- **Keyboard sendiri MCP SELESAI & TERBUKTI** (broker 13:16, commit `6462b11`): `uji_keyboard_pesan.py --nyata` **36/36 tiga putaran berturut-turut**; kilasan IDE di depan terlama 0,016–0,062 dtk (B19 ≤0,08).
- Isinya:
  - tombol sebagai pesan + **pemanasan pengubah** (pesan Shift/Ctrl diproses VB6 sebelum status dipasang; tanpa ini Shift+F7 gagal terus sesudah F5/Alt+F4/muat ulang);
  - menu cadangan;
  - kursor bayangan;
  - **satu penjaga fokus** (diperpanjang per aksi, ada kunci, jendela depan 0 dipulihkan langsung; dulu sampai 6 penjaga bersamaan saling menggagalkan);
  - **jendela pengguna diingat** (VB6 yang merebut depan saat pengguna diam dikembalikan; pilihan pengguna dihormati);
  - `jaga_fokus` sesudah `jawab_dialog`.
- Diagnosis: `%LOCALAPPDATA%\vb6-mcp\jaga_fokus.log` (dipangkas >200 KB). Rincian perjalanan + angka: riwayat lanjutan 36.
- **MCP BERES (12-12-2026, "mcp sudah beres")** → push GitHub. Push pertama: repo `lapekoque/MCPVB6` belum ada atau belum bisa diakses ("Repository not found"); menunggu pengguna membuat repo **private** atau login.
- **Kotak Konsultasi TERBUKTI di broker (12-12, lanjutan 38):** `uji_konsultasi.py --nyata` 21/21 (broker 13:39, programmer menjawab di jendela, tercatat `docs\KONSULTASI.md`). 5 pertanyaan kotak Obat diajukan lewat `ask_programmer` (id `4c1b82bbf4`, `9895502866`, `04fea8c8aa`, `8080af2f1a`, `bdd26c0159`); semua sudah dijawab, TETAPI programmer menyatakan "semua jawaban untuk tes saja" → **bukan keputusan**, pertanyaan kotak Obat masih terbuka (catatan AI ditambahkan di `D:\RunningSource\Aplikasi System Administration\.mcp_vb6\KONSULTASI.md`).
  - `core/kotak_konsultasi.py`, op broker `tanya_programmer`/`status_konsultasi`, tool `ask_programmer`/`consult_status` (25 tool).
  - Uji `uji_konsultasi.py` A 18/18. Tampilan dicoba di proses biasa: tidak merebut fokus, antrean jalan.
- **Langkah berikutnya:**
  1. ✔ Centang "hanya uji" terbukti di broker (lanjutan 39, broker 13:48).
  1b. **Folder project dari config (lanjutan 40):** pengguna menjalankan di PowerShell Admin `powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1 -TambahFolderProject "D:\RunningSource\Aplikasi System Administration"` (pasang ulang penuh, karena `core\` berubah) → broker + `/mcp` Reconnect → `uji_folder_config.py --terpasang`, `uji_navigasi.py`, `uji_konsultasi.py` harus lulus. SEBELUM itu SystemAdministration TIDAK terdaftar (uji yang memakainya gagal, itu wajar).
  2. Kotak Obat menunggu programmer siap; pertanyaan rancangan diajukan lewat PERCAKAPAN (bukan Kotak Konsultasi, keputusan 12-12); jawaban 12-12 hanya uji.
  3. Push pertama ke `origin` sesudah repo private siap (pengguna: "belum").
  4. Kotak Obat `frmKonfigurasiPaket` (disetujui "2 ya" 12-12): simpan obat, muat saat Cari, harga manual — konsultasi dulu (sumber data & aturan dari programmer, tidak dikarang).
> Pengguna: "simpan status terahir sehingga kalo hilang ga harus ulang berbagai percobaan". Bagian ini WAJIB diperbarui di akhir setiap pekerjaan.

**Sudah jadi & TERBUKTI di VB6 sungguhan (jangan diuji ulang dari nol):**
| P1 | Tool MCP | Bukti (riwayat) |
|---|---|---|
| 1 | `health_check` (Python, paket, token elevasi, AppCompatFlags, UAC, broker + `kode_terbaru`, DPI, RDP) | lanjutan 3 |
| — | broker Admin (pipe ACL + token + allowlist + mati menganggur 2 jam) | lanjutan 2, 3 |
| 2 | `vb6_windows`, `inspect_window` | lanjutan 4 |
| 3 | `click`, `set_text`, `keys` + pagar C5/C7 | lanjutan 6 |
| 4 | `dialogs`, `dialog_respond` (+ C5 di dialog) | lanjutan 7 |
| — | dialog persetujuan C5 di harness: **Claude Code terminal** LULUS tolak + setuju | lanjutan 12 |
| 5 | `capture_window` (PrintWindow, tetap utuh walau tertutup; `samarkan` isian/semua/tidak C6; PNG di `%LOCALAPPDATA%\vb6-mcp\tangkapan\`, 20 terakhir) | lanjutan 13 |
| P2-1 | `vb6_read_file`, `vb6_check_encoding` (byte-aman cp1252, hanya folder terdaftar, tanpa broker) | lanjutan 17 |
| P2-3 | `vb6_edit_file`, `vb6_write_file` (+ kunci/backup/jurnal P2-2) | lanjutan 18, 19 |
| P2-4 | `vb6_rollback` | lanjutan 20 |
| P2-5 | muat ulang IDE (`reload_ide`, `vb6_reload_project`; Save changes → Cancel) | lanjutan 22 |
| P2-6 | `vb6_make`, `vb6_make_status` (broker `/make` → `uji\<project>\`; galat + `baris_file`; gagal → rollback otomatis sesudah titik aman) | lanjutan 23 |
| P2-7 | `twips_to_pixel` (rumus DPI + kotak kontrol dari `.frm`; = rect sungguhan 0 px di 100%) | lanjutan 24 |
| sisa-1 | `vb6_open_designer` (desain/kode lewat Project Explorer), `vb6_procedures` (daftar/isi prosedur, terhitung sudah dibaca); muat ulang membuka kembali jendela desain | lanjutan 28 |
| P3 | `learned_rules` (`tools/aturan.py`, `aturan\learned_rules.json` di git): dialog IDE (design) yang ditutup AI dengan Cancel/No/Close/OK-satu-tombol, dan kelas kontrol yang butuh klik fisik → kandidat → aktif setelah 3x lolos berturut-turut, sekali gagal kembali kandidat; dipakai `vb6_reload_project`/`vb6_open_designer`/`click`; Yes/Save/aksi data ditolak di kode; tool `learned_rules` (list/disable/delete). Uji `uji_p3.py` A 21/21 + `--nyata` 5/5 (ProyekTes, Open Project → Cancel) | lanjutan 31 |
| sisa-3 | **kotak izin C5 broker** (`core/kotak_izin.py`, tool `permission_status`; izin dari pemanggil dibuang); nyata: izinkan/tolak/60 dtk + serangan (BM_CLICK → Access denied UIPI, Enter, broker klik/jawab_dialog ke kotak, keys) semua gagal | lanjutan 30 |
| sisa-2 | broker **mode pakai**: `pasang_broker.ps1` (pengguna, Admin) → `C:\Program Files\vb6-mcp-bundle\` (python + app + `config.json` + `manifest.json`), shortcut Start Menu "Broker VB6 (MCP)" (RunAs, `python -I -B`); manifest tidak cocok → broker menolak menyala; uji `uji_mode_pakai.py --terpasang` 18/18 + compile lewat broker terpasang | lanjutan 29 |

**Sisa sebelum "beres" (urutan disetujui "jalankan saranmu", lanjutan 28):** 1 navigasi ✔ → 2 broker mode pakai ✔ → 3 kotak izin C5 ✔ → 4 P3 `learned_rules` ✔ → 5 README ✔ + versi 1.0.0 (lanjutan 32) → keyboard sendiri MCP ✔ (lanjutan 33–36) → **BERES 12-12-2026** (lanjutan 37) → push GitHub.

**P1 selesai.** **P2:** rancangan `docs/RANCANGAN_P2.md` **disetujui** 07-12-2026 (keputusan di tabel bawah). **Spike P2-0 selesai** (§3a, lanjutan 16): file diubah dari luar → IDE diam, F5 memakai properti baru + **kode lama** (campur); muat ulang = Ctrl+O → path `.vbp` → Open (terbukti); folder SystemAdministration bisa ditulis pengguna biasa. **P2-1 lulus** (lanjutan 17): `vb6_read_file` + `vb6_check_encoding` (tanpa broker; folder terdaftar hanya `tes\proyek_vb6`, di `core/penjaga.py`), uji `uji_p2no1.py` 28/28. **P2-2 lulus** (lanjutan 18): `core/penjaga.py` kunci `.mcp_vb6.lock` + backup `.backup_mcp\` (20/file, 30 hari) + jurnal `jurnal.jsonl`; uji `uji_p2no2.py` 19/19; belum ada tool baru. **P2-3 lulus** (lanjutan 19): `vb6_edit_file` (syarat: sudah dibaca + hash sama, kunci → backup → tulis atomik cp1252/CRLF → jurnal) + `vb6_write_file` (file baru saja); uji `uji_p2no3.py` 27/27. **P2-4 lulus** (lanjutan 20): `vb6_rollback` (mundur satu tulisan MCP per panggilan; ditolak bila file sudah diubah orang lain, C2); uji `uji_p2no4.py` 16/16. **P2-5 lulus di VB6** (lanjutan 22): `vb6_edit_file`/`vb6_rollback` membuka ulang project di IDE otomatis (`reload_ide`, 1,3 dtk; F5 terbukti memakai kode baru) + tool `vb6_reload_project`; IDE punya perubahan belum disimpan → Cancel + lapor (lulus); uji `uji_p2no5.py` 12/12 dan `--kotor` 3/3. **P2-6 lulus di VB6** (lanjutan 23): `vb6_make` (broker `buat_exe`/`status_buat`, hanya `Type=Exe`, keluaran `C:\MCPVB6\uji\<nama .vbp>\`, kunci dipegang selama compile, ≤9 dtk per panggilan lalu `vb6_make_status`); gagal → rollback otomatis tulisan MCP sesudah titik aman (`.backup_mcp\make_aman.json`); uji `uji_p2no6.py` 14/14. **P2-7 lulus di VB6** (lanjutan 24): `twips_to_pixel` (tanpa broker), uji `uji_p2no7.py` 17/17 + `--nyata` 4/4 (hanya terbukti di skala 100%). **P2 SELESAI.** **SystemAdministration TERDAFTAR** (10-12-2026, "1 ya", lanjutan 25): `PrjSysAdmin.vbp` (Name SystemAdministration, Type=Exe, 291 komponen, SourceSafe, bukan git); uji baca `uji_sysadmin_baca.py` 9/9, 298 file sumber encoding baik, tidak ada file berubah. **Uji tulis + compile pertama lulus** (lanjutan 26, `uji_sysadmin_tulis.py` 10/10, form `frmKonfigurasiPaket` dipilih pengguna): edit + IDE dibuka ulang + `vb6_make` berhasil 54,5 dtk + rollback → file = awal. `vb6_make` kini meng-compile **salinan** project (`uji\<vbp>\sumber\`). **Kerja nyata berjalan** (lanjutan 27): kotak Obat di `frmKonfigurasiPaket`: desain (`lblNamaObat`, `txtNamaObat`, `txtKdObat`, `fgObat` 13575×3255, `dgNamaObat`) + kode meniru pelayanan (sumber sementara `V_InfoTarifPelayanan`; `Konfig`/`setselisih`/`hitungtotalnormal` menghitung dua grid), compile berhasil. Belum: simpan obat, muat saat Cari, editor harga manual untuk obat — menunggu konsultasi. Tool harness lama → pakai `tes\skrip\mcp_panggil.py` sampai `/mcp` Reconnect. **P3 selesai** (lanjutan 31). **README + versi 1.0.0** (lanjutan 32). **Spike tanpa input fisik** (lanjutan 33, `tes/spike/spike_tanpa_fisik.py`, dijalankan pengguna di PowerShell Admin): perintah menu IDE lewat UIA `Invoke` + tombol sebagai `WM_KEYDOWN` ke kontrol JALAN, kursor tidak bergeser, TETAPI menu (UIA Invoke) selalu membawa IDE ke depan. **Lanjutan 34: TOMBOL SEBAGAI PESAN** (`WM_KEYDOWN` ke IDE + pengubah via `AttachThreadInput`/`SetKeyboardState`) menjalankan Shift+F7, Ctrl+O, F5 **tanpa fokus/kursor pengguna pindah** (`tes/spike/spike_pesan.py`). Cadangan: menu + kembalikan fokus (±0,3 dtk). **Lanjutan 35: keyboard sendiri MCP DIBANGUN** (`keys` bawaan pesan, `physical=true` cadangan; tool `vb6_ide_menu`; navigasi/muat ulang pesan → menu → fisik; kursor bayangan `core/kursor_bayangan.py`); uji A 14/14. **Lanjutan 36:** uji nyata 22 → 28 → 29/30 (fokus dikembalikan sesudah jalur fisik, menu dicoba ulang saat COMError, penjaga fokus 3 dtk); sisa Shift+F7 lewat broker (lihat SEKARANG di atas). Folder terdaftar (sejak lanjutan 40) = folder uji + `folder_project` di `C:\Program Filesb6-mcp-bundle\config.json` (hanya Admin; `pasang_broker.ps1 -TambahFolderProject`), dibaca saat proses menyala; `projects` di config repo tidak dipakai; `health_check` melaporkan `folder_project_terdaftar` + `asal_folder_project`.

**IDE diminimize (diperbaiki & lulus, lanjutan 14):** VB6 menyembunyikan `wndclass_desked_gsk`, yang tersisa `IDEOwner` di -32000. Kini `health_check` (`ide_diminimize` + peringatan) dan `vb6_windows` (`ide[].diminimize`, tetap tercantum tanpa `include_hidden`) mengenalinya. `capture_window`/`click`/`set_text`/`keys` ke IDE diminimize **ditolak** dengan pesan; MCP tidak memulihkan sendiri (C7), minta pengguna.

**Uji C5 di harness (07-12-2026, lanjutan 10–12):** **LULUS di Claude Code terminal** (lanjutan 12): tolak → `decline`; setuju → `disetujui_pengguna: true`, MsgBox ProyekTes "Tombol Simpan tertekan: pagar C5 bocor!" (teks bawaan untuk uji tolak; di uji setuju ini hasil yang benar). Di **Antigravity** dialog tidak bisa dijawab: Percobaan 1: 2x `decline`. Percobaan 2 (setelah Antigravity dibuka ulang): cek `elicitation` lolos, dialog **berkedip sekejap lalu hilang**, `decline` datang tanpa pengguna memilih; ProyekTes tetap berjalan, tanpa MsgBox (aman). Percobaan 3 (mode izin diganti pengguna, bukan auto): dialog **tidak tampil sama sekali**, tetap `decline`. Jalur **setuju tidak bisa diuji di Antigravity**; jangan ulangi di sana. Aksi data yang butuh izin dikerjakan dari terminal `claude`. **Penyebab (lanjutan 21): bug yang dikenal** di ekstensi Claude Code VS Code (anthropics/claude-code #98978, #103296, #112463): dialog MCP ditolak otomatis tanpa ditampilkan; `claude.exe` sama dengan terminal, hanya tampilannya beda. MCP kini mengukur `waktu_jawab_ms`: bukan-setuju < 1,5 dtk → pesan "Harness menolak ... otomatis". **Celah:** hook `Elicitation` Claude Code bisa menjawab dialog atas nama pengguna → **sudah diganti** kotak izin broker (lanjutan 30, disetujui); dialog harness tidak dipakai lagi untuk C5, jadi masalah Antigravity hilang. **Kerja paralel (keputusan "1 ya" lanjutan 21):** terminal = menulis kode/commit/kendali VB6; Antigravity = menyelidiki/merancang; Antigravity menulis hanya pada giliran yang disepakati saat terminal diam. **Cara uji (bila perlu diulang):** (1) `health_check`; (2) set `db_target_declared` = `"uji"` sementara (ProyekTes tanpa database) — mode pakai: di `C:\Program Files\vb6-mcp-bundle\config.json`, disunting PENGGUNA sebagai Admin (broker mengabaikan `config.json` repo), lalu broker dinyalakan ulang; (3) `vb6_windows` → bila IDE `design`, `keys {F5}`; (4) `uji_kotak_izin.py mulai` (izin palsu + serangan ke kotak) lalu pengguna menekan Yes/No di **kotak izin broker** / membiarkan 60 dtk, cek dengan `uji_kotak_izin.py status ID` atau `permission_status`; setuju → MsgBox "Tombol Simpan tertekan" (tutup dengan `dialog_respond OK`); (5) hentikan ProyekTes: Alt+F4 ke form; (6) **kembalikan `db_target_declared` ke `"belum"`** setelah uji.

**Cara melanjutkan setelah sesi dibuka ulang:**
1. Claude Code membaca `.mcp.json` saat sesi dibuka; pengguna menyetujui server `vb6-mcp` → tool `health_check`, `vb6_windows`, dst. tersedia langsung.
2. Broker dinyalakan PENGGUNA: **Start Menu → "Broker VB6 (MCP)" → Yes** (mode pakai, sejak lanjutan 29). Jalankan `health_check`: `mode = pakai`, `elevasi_dicek_mcp = admin`, `kode_terbaru = true`. Bila `kode_terbaru = false` (kode broker di repo berubah): pengguna menutup broker, menjalankan `powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1` di PowerShell Admin, lalu menyalakan dari Start Menu. `mulai_broker.cmd` (mode kembangkan) hanya bila pengguna sengaja menguji broker dari repo.
3. Uji ulang cepat tanpa harness: `.venv\Scripts\python.exe tes\skrip\uji_mcp.py` (8 tool), `uji_p1no3.py`, `uji_p1no4.py`, `uji_p1no5.py` (capture; ProyekTes harus `run`), `uji_p2no1.py` (baca file + encoding; tanpa VB6/broker), `uji_p2no2.py` (kunci/backup/jurnal; tanpa VB6/broker), `uji_p2no3.py` (edit/tulis pada salinan; tanpa VB6/broker), `uji_p2no4.py` (rollback; tanpa VB6/broker), `uji_p2no5.py` (muat ulang IDE; ProyekTes `design` tanpa perubahan belum disimpan; `--kotor` setelah pengguna mengetik 1 spasi di jendela kode), `uji_p2no6.py` (compile; butuh broker kode terbaru, IDE tidak perlu), `uji_p2no7.py` (twips; tanpa VB6) dan `uji_p2no7.py --nyata` (ProyekTes design, F5 + bandingkan rect), `uji_sysadmin_baca.py` (SystemAdministration, hanya membaca, isi kode tidak dicetak), `uji_navigasi.py` (tanpa VB6; `--nyata`: IDE SystemAdministration design, buka desain/kode + muat ulang), `uji_sysadmin_tulis.py` (sisip komentar di `frmKonfigurasiPaket` → compile → rollback; IDE SystemAdministration design & tidak diminimize) (butuh `tes\proyek_vb6\ProyekTes.vbp` terbuka di VB6). Skrip lain: `uji_broker.py` (broker non-admin, saat broker asli MATI), `uji_p3.py` (learned_rules; A tanpa VB6 21/21, `--nyata` IDE ProyekTes design 5/5; file aturan sementara), `uji_kotak_izin.py` (kotak izin C5: A tanpa layar 16/16; `mulai`/`status` nyata), `uji_mode_pakai.py` (A tanpa Admin; `--terpasang` setelah pasang), `ukur_shift_f7.py [jumlah]` (Shift+F7 lewat broker; IDE ProyekTes design), `uji_konsultasi.py` (Kotak Konsultasi: A tanpa layar/broker 18/18; `--nyata` broker terpasang, programmer menjawab di jendela), `uji_keyboard_pesan.py` (A tanpa VB6 14/14; `--nyata` IDE ProyekTes design: setiap aksi pesan tidak memindahkan fokus jendela depan), `cari_tombol.py <folder project>` (cari tombol penulis DB).

**Jebakan yang sudah terjadi (jangan diulang):**
- Broker lama masih menyala → operasi baru "tidak diizinkan"; cek `kode_terbaru`. Mode pakai: perubahan kode yang dijalankan broker (`src\vb6_mcp\__init__.py`, `core\`, `broker\`; sejak lanjutan 31 sidik hanya mencakup ini) membuat `kode_terbaru=false` → perlu pasang ulang oleh pengguna; perubahan `tools\`/`server.py` saja tidak. Kumpulkan perubahan broker sebelum meminta pasang ulang.
- Mode pakai: broker membaca config dari Program Files, BUKAN `config.json` repo; `VB6_EXE_PATH` diabaikan; Python dijalankan `-I`.
- File VB6 yang diubah dari luar TIDAK dimuat ulang IDE: F5 memakai kode lama dari memori (properti form justru dibaca baru). Setelah menulis file, buka ulang project (Ctrl+O → path → Open) saat IDE `design` — kini otomatis lewat `reload_ide` / `vb6_reload_project` (P2-5).
- Dialog yang hancur saat sedang dibaca (mis. tepat setelah Cancel) dulu membuat `dialogs` broker gagal "error"; kini dilewati (lanjutan 22). Bila muncul lagi di tempat lain: cek broker `kode_terbaru`.
- File ProyekTes yang disimpan dari IDE berubah format (spasi di ujung baris `Begin VB.xxx nama `, `IconForm=` di `.vbp`); acuan uji tetap isi git (`FormTes.frm` hash `8843564AD388`). Cek `git status tes/proyek_vb6` sebelum uji; pulihkan dengan git + `vb6_reload_project`.
- Log `VB6.EXE /make /out`: `Line N` = baris KODE (header `VERSION/Begin...End/Attribute` tidak dihitung); baris file = jumlah baris header + N + 1 (terbukti .frm & .bas, lanjutan 23). `vb6_make` sudah mengonversinya (`baris_file`).
- `VB6.EXE /make` menolak project yang sedang terbuka di IDE ("The file '...vbp' is already open."). Karena itu broker meng-compile SALINAN di `uji\<vbp>\sumber\` (lanjutan 26). Rollback otomatis hanya untuk galat compile sungguhan, bukan gagal lingkungan.
- Compile SystemAdministration ±55 dtk (>9 dtk satu panggilan): `vb6_make` → `berjalan` → `vb6_make_status` berulang. IDE yang diminimize membuat muat ulang ditolak; minta pengguna memulihkan jendelanya.
- Exception di tool yang memegang kunci lintas panggilan (`vb6_make`) pernah meninggalkan `.mcp_vb6.lock`; kini dibungkus. Bila kunci tertinggal: cek isinya (pid mati → basi, aman dihapus).
- Status IDE untuk sebuah dialog dibaca SEBELUM menekan tombolnya: sesudah ditekan (dialog sedang menutup) status bisa tidak terbaca (lanjutan 31).
- Jendela anak IDE yang dimaksimalkan berjudul tanpa `"<Project> - "` (mis. `frmKonfigurasiPaket (Code)`); pencocokan judul harus menerima keduanya (lanjutan 28).
- IDE `run` karena pengguna sedang mencoba aplikasi: jangan dihentikan sendiri (menutup aplikasi bisa menyentuh database); minta pengguna menutup aplikasi/Stop.
- Menghentikan ProyekTes yang `run`: Alt+F4 ke form (`keys {ESC}` ke IDE tidak berpengaruh).
- Server `vb6-mcp` di sesi harness tetap memakai kode lama sampai disambungkan ulang (`/mcp` → vb6-mcp → Reconnect); tool baru belum muncul. Uji kode baru lewat skrip `tes/skrip/` (menyalakan server MCP sendiri).
- Galat `ValueError` dari operasi broker tertelan menjadi "Argumen ... salah"; galat yang pesannya perlu sampai ke AI memakai kelas galat khusus yang ditangkap di `layani_permintaan`.
- Membuka `ProyekTes.vbp` memunculkan dialog SourceSafe (Login → Cancel; "Add this project to SourceSafe?" → No); IDE *disabled* selama dialog terbuka. Tangani dengan `dialogs` + `dialog_respond`.
- Input dari `keys` dihitung "pengguna aktif": aksi fisik berikutnya tunggu ≥1,8 dtk (C7).
- Python/heredoc dari Git Bash bisa gagal menulis file; file berisi `\` ditulis dengan alat tulis file/PowerShell lalu dibaca ulang.
- Spike yang menyentuh VB6 (Admin) harus dijalankan PENGGUNA di **PowerShell Admin** (`.venv\Scripts\python.exe tes\spike\<file>.py`). Alasannya UIPI: proses biasa tidak bisa `PostMessage` atau membaca UIA VB6. `.cmd` lewat Explorer "Run as administrator" tidak memunculkan jendela, jadi jangan dipakai. Hasil spike `hasil_*.json` tidak masuk git, maka angkanya dicatat di riwayat (lanjutan 33–36).
- UIA `Invoke` pada menu IDE SELALU membawa IDE ke depan (`LockSetForegroundWindow` tidak menolong). Karena itu menu hanya cadangan, dan sesudahnya fokus dikembalikan. Tombol sebagai PESAN (`WM_KEYDOWN` + `AttachThreadInput`/`SetKeyboardState`) tidak memindahkan fokus (lanjutan 34).
- VB6 menarik IDE ke depan sendiri saat aplikasi yang dijalankan ditutup. Ini diatasi `jaga_fokus` (lanjutan 36).
- Nama komponen di IDE bisa berbeda dari nama file (ProyekTes: `sd` vs `FormTes.frm`). Pencarian di pohon Project Explorer memakai nama di IDE.
- `pywinauto.keyboard.parse_keys`: pengubah dipetakan lewat tabel `PENGUBAH_UTAMA` (`^o` pernah terbaca Shift). `win32gui` tidak punya `SetTimer` → `ctypes user32.SetTimer`.
- Tombol berpengubah sebagai pesan (Shift+F7) bisa gagal TERUS sesudah IDE menjalankan F5/Alt+F4/muat ulang, kecuali VB6 lebih dulu memproses pesan tombol pengubahnya (`_panaskan_pengubah`). Masalah tidak muncul di spike luar broker, dan keadaan ini bertahan; ujilah lewat broker sesudah uji lengkap (`ukur_shift_f7.py`, B17). Kesimpulan "lama jeda" dan "masalah di broker" sama-sama tidak lengkap. Navigasi tetap aman karena memeriksa hasil lalu beralih ke menu (lanjutan 36).
- Dialog "Save changes ...?" di IDE TIDAK PERNAH dijawab Yes/No oleh AI, hanya Cancel. Yes menyimpan dan No membuang pekerjaan pengguna. Ini juga dipagari di kode (`learned_rules`, `muat_ulang`).
- Menulis spike/kode UIA di VB6 (lanjutan 33–34):
  - `pywinauto` `select()` pada TreeView memanggil `set_focus` dan merebut fokus → pakai `TVM_SELECTITEM` langsung.
  - Antarmuka MSAA diambil lewat `get_elem_interface`; `iface_legacy_iaccessible` tidak ada. TreeView pywinauto tidak punya `get_selection`.
  - Callback `EnumWindows` harus mengembalikan `True`; lambda yang mengembalikan None menghentikan enumerasi.
- Jangan menyunting file berisi huruf non-ASCII (—, →, ✔) dengan `Get-Content`/`Set-Content` PowerShell 5.1: file dibaca sebagai ANSI dan hurufnya rusak (12-12, sempat ter-commit lalu dipulihkan). Pakai alat Edit/Write.
- Sebelum uji nyata apa pun lewat broker: `health_check` → `kode_terbaru = true`. Pernah sekali pengguna belum memasang ulang (manifest masih jam lama), dan hasil uji memakai kode lama.

**Keputusan database (07-12-2026, "tenang databaas nanti programer yg arahkan kamu ga usah tau"):** MCP tidak mendeteksi database aplikasi sendiri dan tidak membuka `req.ocx`. `db_target_declared` tetap `belum` (aksi data ditolak) sampai programmer menyatakannya.

## Keputusan pengguna — sudah final, JANGAN ditanyakan ulang
| Keputusan | Kutipan / tanggal |
|---|---|
| Project terpisah dari STANDAR_AI_TIM | "pisahkan dulu dari standar ai tim" 06-12; "ga usah kaitkan" 07-12 |
| ~~Tidak push/menawarkan GitHub sampai pengguna bilang beres; cadangan hanya ke E:~~ → **sudah diganti**: MCP beres 12-12 (baris "MCP BERES" di bawah) | "jangan naik dulu, kita bereskan masalah di lokal" 06-12; "jagnan ke github klo blm beres" 07-12 |
| Lanjut bangun MCP tanpa minta izin coding lagi; urutan P1: `health_check` (✔) → kerangka `vb6-broker` mode kembangkan → inspeksi/kendali IDE lewat broker → dialog → capture | "ki lanjut bikin mcpnya" 06-12; "sekarang fokus ke mcp" 07-12 |
| Masalah Admin VB6 tidak diuji ulang: VB6 tetap Admin, solusi = broker C9 | "jangna ulang dari awal" 06-12 |
| Broker: dinyalakan pengguna, mati setelah menganggur 2 jam; folder project pertama `D:\RunningSource\Aplikasi System Administration\` | "1 ya 2 ya 3 ya" 06-12 |
| C1–C10 disetujui (spesifikasi §8); C1 = 1 form/fitur, 1 pengerja | "oe" 06-12 |
| Python 3.12 berdampingan dengan 3.14 | "1 ya" 06-12 |
| Catatan aturan project SIMRS ditunda, ditawarkan setelah jelas | "simpan dulu ... nanti klo udah jelas baru tawarkan" 06-12 |
| Sebelum meminta pengguna menghapus folder: periksa ulang isinya dulu | pelajaran 06-12 (folder project pernah hilang) |
| UAC `ConsentPromptBehaviorAdmin` = 5 (naik Admin selalu ditanya) | "1 ya" 07-12 |
| ~~Persetujuan aksi data (C5) lewat dialog MCP di harness~~ → **diganti** kotak izin broker (baris bawah) | "masuk ke harnes" 07-12 |
| C5: izin aksi data HANYA dari kotak izin Windows milik broker Admin (bukan dialog harness); 60 dtk; jawaban < 1,5 dtk ditolak; tool ≤9 dtk lalu `permission_status` | "1 ya 2 60 3 ya 4 ya" 10-12 |
| P3: cakupan dialog IDE + cara klik; aksi berbahaya tidak pernah menjadi aturan (lebih ketat dari C4); aktif setelah 3x lolos; file aturan di repo (git); Add-in VBIDE ditunda | "1 ya 2 ya 3 3 4 ya 5 ya" 10-12 |
| (Bagian "belum beres" **sudah diganti** oleh baris "MCP BERES" 12-12; keputusan rancangannya tetap berlaku.) MCP 1.0.0 belum "beres" (belum push GitHub); berikutnya: MCP bekerja TANPA merebut mouse/keyboard/fokus pengguna (pengguna tetap bisa memakai jendela lain; di jendela VB6 yang dikerjakan MCP pengguna memantau, C1). Jalan A dulu: perintah IDE lewat UI Automation/MSAA + pesan ke kontrol, mulai dengan spike; VM (jalan B) hanya bila A tidak cukup. Kursor bayangan AI (overlay tembus klik). Input fisik tetap boleh sebagai CADANGAN, hanya saat pengguna diam (C7), dengan pemberitahuan | "1 belum 2 c ... buatkan cursor dan keyboard untuk kepentingan mcp sendiri" · "1 ya 2 ya 3 ya 4 a" 10-12 |
| Keyboard sendiri MCP: tombol dikirim broker sebagai PESAN ke jendela VB6 (tanpa fokus); urutan: pesan → menu + kembalikan fokus → fisik (cadangan, saat pengguna diam + pemberitahuan); cara pesan tidak menunggu pengguna diam (C7 hanya untuk fisik); kursor bayangan AI (tembus klik, hilang sendiri) HANYA saat MCP mengetik/mengklik di VB6 | "1 ya 2 hanya saat mengetik/mengklik" 10-12 |
| Urutan sisa sebelum "beres": 1 navigasi → 2 broker mode pakai → 3 kotak izin C5 → 4 P3 `learned_rules` → 5 README + rilis | "jalankan saranmu" 10-12 |
| vb6-mcp didaftarkan ke Claude Code lewat `.mcp.json` project | "1 ya" 07-12 |
| Kata tombol data ditambah dari pencarian kode SIMRS (closing, proses, eksekusi, set harga, perbaiki) | "2. cari" 07-12 |
| Saat aplikasi berjalan, Enter dan Alt+huruf/angka ikut minta izin (C5) | "3 ya" 07-12 |
| Aplikasi SIMRS bisa tersambung ke database uji **atau** produksi; MCP tidak perlu tahu sendiri, programmer yang mengarahkan (`db_target_declared`) | "4. bisa dua duanya" · "tenang databaas nanti programer yg arahkan kamu ga usah tau" 07-12 |
| Rancangan P2 disetujui: (1) file VB6 diedit **hanya lewat tool MCP**, bukan Edit/Write harness; (2) selama P2 hanya `tes\proyek_vb6` yang boleh ditulis, SystemAdministration setelah P2 lulus + pengguna menyatakan; (3) spike boleh mengubah `FormTes.frm` dari luar saat dimuat IDE (pulihkan dengan git); (4) compile gagal → rollback otomatis file yang hash-nya masih tulisan MCP, lalu lapor; (5) backup maks 20 salinan/file dan 30 hari; (6) penulis file = `vb6-mcp` biasa, broker hanya `/make` + muat ulang IDE | "1 ya 2 ya 3 ya 4 a 5 ya 6 ya" 07-12 |
| Folder `D:\RunningSource\Aplikasi System Administration\` didaftarkan setelah P2 lulus (`penjaga.FOLDER_TERDAFTAR`) | "1 ya" 10-12 |
| Saat mengubah desain form: buka jendela desain di IDE (tool `vb6_open_designer`) + screenshot, agar pengguna bisa melihat AI bekerja; buka lagi sesudah IDE dimuat ulang | "kok kamu saat design ga buka form designnnya? buak designnya biar saya bisa liat" 10-12 |
| Kotak Obat frmKonfigurasiPaket: data & cara hitung disamakan dengan pelayanan dulu (tidak mengarang sumber data), dibicarakan sesudahnya | "data obat samakan dengna pelayanan biar kamu ga ngarang ... samakan dulu aja nanti kita ngobrol" 10-12 |
| Status terakhir disimpan di `CLAUDE.md` (bagian atas) + skrip uji di `tes/skrip/`, agar obrolan yang hilang tidak memaksa mengulang percobaan | "simpan starus terahir ..." 07-12 |

| Semua pengalaman (hasil uji/spike, kegagalan, pelajaran, keputusan) dicatat di `CLAUDE.md` + `docs/RIWAYAT_PERKEMBANGAN.md`, bukan hanya di ingatan AI, agar AI/model/harness/agen lain bisa melanjutkan | "pastikan semua pengalaman bukan cuma di ingatan kamu saja tapi sdh tercatat ... agar pekerjaan bisa dilanjutkan oleh ai lain model lain harness lain dan agen lain" 12-12 |
| **MCP BERES** → boleh push ke GitHub (`origin`); keputusan "belum beres" & larangan push di baris atas tidak berlaku lagi | "mcp sudah beres, simpan semua riwayat pastikan semua bisa terbaca oleh agen baik riwayat dan keputusan" 12-12 |
| **Kotak Konsultasi** (jendela tanya-jawab AI ↔ programmer; belum dibangun). (1) Pemilik jendela = **broker Admin**, agar jawaban tidak bisa dipalsukan AI. (2) Kotak izin C5 tetap terpisah. (3) Jawaban dicatat. (4) Tidak kedaluwarsa; tampil sampai dijawab atau "Nanti". (5) Kedip taskbar saat ada pertanyaan baru. Pengguna menambahkan: "pertanyaan ini adalah terkait dengan proyek yg sedang dikerjakan". AI mengusulkan: catatan per project (`<folder project>\.mcp_vb6\KONSULTASI.md`, tidak ke GitHub), repo MCP hanya untuk konsultasi tentang MCP (`docs\KONSULTASI.md`), teks berisi identitas pasien ditolak. **Disetujui "1 ya 2 ya 3 a"**: urutan Kotak Konsultasi dibangun dulu, lalu pertanyaan kotak Obat diajukan lewat kotak itu sebagai uji nyata pertama. | "1 a 2 ya 3 ya 4 a 5 ya" · "1 ya 2 ya 3 a" 12-12 |
| Kotak Obat `frmKonfigurasiPaket`: 5 pertanyaan diajukan lewat Kotak Konsultasi dan dijawab, tetapi **hanya uji, bukan keputusan**; masih terbuka | "semua jawaban untk tes saja" 12-12 |

| **Kotak Konsultasi hanya untuk hal yang perlu DIKERJAKAN/DIPASTIKAN programmer** dan tidak bisa dilakukan AI (mis. cek database/server, aksi Admin, memastikan di layar). Obrolan, diskusi, dan konfirmasi biasa tetap lewat percakapan harness/agen/model. Jendela punya centang **"hanya uji"** (jawaban dicatat UJI, bukan keputusan) | "ngobrol dengan ai nya pake agen saja, ga usah semua obrolan lewat situ, kecuali ada hal yg memang ga bisa kamu lakukan dan perlu programer yg lakukan baru muncul konsul itu" · "1 ya" 12-12 |

| Pemakai MCP = **tim RS saja** (repo tetap private, anggota diundang sebagai collaborator). Panduan pengguna baru `docs/CARA_PASANG.md`. Daftar folder project dipindah dari kode ke `folder_project` di config broker terpasang (Program Files, hanya Admin; AI tidak bisa menambah folder) | "1 ya 2 ya 3 tim RS saja" 12-12 |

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
- ~~Jangan push ke GitHub sebelum beres~~ → **MCP dinyatakan BERES 12-12-2026** ("mcp sudah beres"). Kini setiap commit: `git push cadangan main` **dan** `git push origin main` (`https://github.com/lapekoque/MCPVB6.git`, harus PRIVATE).
- Sebelum push ke `origin`: `git grep` untuk kata sandi/connection string (pindaian 12-12 bersih). `config.json`, hasil spike, dan backup tidak masuk git.

## Pelajaran teknis
- Python/heredoc yang dijalankan dari Git Bash pernah gagal menulis file dengan benar (07-12-2026). Penulisan file dibuktikan dengan membaca ulang; untuk file berisi `\`, pakai alat tulis file atau PowerShell.
- Uji yang menjalankan VB6: pastikan IDE benar-benar terbuka (kelas jendela `wndclass_desked_gsk`), lalu periksa perubahan registry HKCU sesudahnya.
- Hasil compile percobaan ke `uji/`; hash `.vbp` sebelum = sesudah.

## Gaya kode
- Komentar, pesan, dan nama internal berbahasa Indonesia, mudah dibaca pemula. Nama tool MCP dan kunci kontrak JSON mengikuti spesifikasi.
