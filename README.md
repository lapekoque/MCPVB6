# vb6-mcp-bundle (MCP-VB6)

Server **MCP** (Model Context Protocol) agar asisten AI (Claude Code, dll.) bisa membantu coding **Visual Basic 6** seperti programmer: membaca dan mengubah file project dengan aman, membuka ulang project di IDE, membuka jendela desain, compile, mengendalikan IDE/aplikasi yang diuji, dan membuat bukti (screenshot) — dengan pagar keamanan untuk data dan hak Admin.

> **Untuk AI / Agen / Reviewer Mana Pun:** sebelum bekerja atau menilai repo ini, baca berurutan:
> 1. [`CLAUDE.md`](CLAUDE.md) (**STATUS TERAKHIR**, **Jebakan**, dan **Keputusan pengguna** — berlaku untuk semua AI/model/harness, bukan hanya Claude),
> 2. [`docs/BUKTI_UJI_DAN_CAKUPAN.md`](docs/BUKTI_UJI_DAN_CAKUPAN.md) (matriks fitur & keamanan yang sudah terbukti, keputusan yang sengaja tidak dibuat/ditunda, dan batasan terbuka),
> 3. [`docs/RIWAYAT_PERKEMBANGAN.md`](docs/RIWAYAT_PERKEMBANGAN.md) (*Cara melanjutkan* + entri teratas),
> 4. [`docs/STANDAR_KERJA_VB6.md`](docs/STANDAR_KERJA_VB6.md) (standar kerja audit & perapihan form/kode VB6 — wajib tawarkan temuan dulu sebelum eksekusi, bertumbuh sesuai pemakaian).
>
> Untuk verifikasi cepat kondisi aktual repo (15 rangkaian uji non-Admin):
> `.venv\Scripts\python.exe tes\skrip\uji_semua.py`

**Pengguna baru (tim RS): baca [`docs/CARA_PASANG.md`](docs/CARA_PASANG.md)** dan lihat video panduan [`docs/PANDUAN_PASANG_MCP_VB6.mp4`](docs/PANDUAN_PASANG_MCP_VB6.mp4) — pemasangan 1-klik (`pasang.cmd`), pakai sehari-hari, aturan kerja bersama AI, masalah umum.

Versi: lihat `src/vb6_mcp/__init__.py`. Spesifikasi: `docs/SPESIFIKASI_MCP.md` (§8 berlaku). Standar kerja audit & perapihan VB6: [`docs/STANDAR_KERJA_VB6.md`](docs/STANDAR_KERJA_VB6.md). Bukti uji & cakupan terverifikasi: [`docs/BUKTI_UJI_DAN_CAKUPAN.md`](docs/BUKTI_UJI_DAN_CAKUPAN.md). Umpan balik & perbaikan MCP tim (`gap-mcp`): [`docs/ALUR_UMPAN_BALIK_TIM.md`](docs/ALUR_UMPAN_BALIK_TIM.md). Rancangan Fase 2 (status: **DITUNDA**): [`docs/RANCANGAN_FASE2_SIKLUS_BELAJAR.md`](docs/RANCANGAN_FASE2_SIKLUS_BELAJAR.md). Riwayat: `docs/RIWAYAT_PERKEMBANGAN.md`.

## Arsitektur singkat

```
Harness AI ──stdio──► vb6-mcp (pengguna biasa)          baca/tulis file VB6, backup, jurnal, aturan
                          │ named pipe (ACL pengguna + token sesi, allowlist operasi)
                          ▼
                       vb6-broker (Admin, dinyalakan PENGGUNA)  kendali jendela VB6, dialog, screenshot,
                          │                                     VB6.EXE /make, KOTAK IZIN aksi data
                          ▼
                       VB6 IDE (Admin) + aplikasi yang diuji
```

- VB6 di komputer pengembangan hanya berfungsi sebagai Admin, sedangkan harness AI berjalan sebagai pengguna biasa. Broker menjembatani tanpa memberi Admin kepada AI (`docs/RANCANGAN_C9_HELPER_ADMIN.md`).
- **Mode pakai:** broker berjalan dari `C:\Program Files\vb6-mcp-bundle\` (Python + kode + config, hanya bisa diubah Admin), memeriksa `manifest.json` saat menyala dan menolak menyala bila ada file berubah/bertambah. **Mode kembangkan** (`mulai_broker.cmd`) hanya untuk menguji perubahan broker.

## Pasang

Kebutuhan: Windows, VB6 (`C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE`).

**Cara termudah (1-klik, otomatis):** klik 2x **`pasang.cmd`** di `C:\MCPVB6` → klik **Yes** di UAC. Pemasang otomatis memasang Python 3.12 (64-bit) bila belum ada (dari `paket_offline\` atau unduh online), membuat `.venv`, memasang `requirements.txt`, memasang broker ke `C:\Program Files\vb6-mcp-bundle\`, membuat shortcut Start Menu **Broker VB6 (MCP)** dan **Atur Folder Project (MCP)**, serta mendaftarkan `vb6-mcp` ke Claude Code dan Antigravity.

**Cara manual (PowerShell):**
1. Buat venv dan pasang paket (`py -3.12 -m venv C:\MCPVB6\.venv`, lalu `pip install -r requirements.txt`).
2. Pasang broker mode pakai — **dijalankan pengguna** di PowerShell *Run as administrator*, setelah memastikan `git status` bersih: `powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1`.
3. Daftar folder project VB6 yang boleh dibaca/ditulis/di-compile: diatur dari Start Menu **Atur Folder Project (MCP)**, lewat jendela izin broker (`request_project_folder`), atau lewat `pasang_broker.ps1 -TambahFolderProject "<folder>"` / `-HapusFolderProject` (+ `-HanyaFolder`). Dibaca dari `C:\Program Files\vb6-mcp-bundle\config.json` (hanya Admin) dan dimuat ulang dinamis tanpa restart broker/Reconnect MCP. Folder uji `tes\proyek_vb6` selalu terdaftar.

## Pakai sehari-hari

1. Start Menu → **Broker VB6 (MCP)** → Yes di UAC. Biarkan jendelanya terbuka (mati sendiri setelah menganggur 2 jam).
2. Di harness, jalankan tool `health_check`: harus `mode = pakai`, `elevasi_dicek_mcp = admin`, `kode_terbaru = true`. Bila `kode_terbaru = false`: tutup broker, jalankan lagi `pasang.cmd` atau `pasang_broker.ps1` (Admin), nyalakan dari Start Menu.
3. Buka project VB6 di IDE seperti biasa. Saat AI mengerjakan sebuah form, programmer tidak mengerjakan form yang sama (C1), dan **tidak menekan Save di IDE** sebelum AI memuat ulang project.

## Tool (27)

| Kelompok | Tool |
|---|---|
| Lingkungan | `health_check` |
| Folder project | `request_project_folder`, `project_folder_status`: minta izin daftar folder project lewat jendela broker Admin (tanpa PowerShell) |
| Inspeksi IDE | `vb6_windows`, `inspect_window`, `dialogs`, `capture_window` (C6: bawaan menyamarkan isian) |
| Kendali | `click`, `set_text`, `keys` (keyboard sendiri MCP), `vb6_ide_menu` (cadangan), `dialog_respond`, `permission_status` |
| File VB6 | `vb6_read_file`, `vb6_procedures`, `vb6_check_encoding`, `vb6_edit_file`, `vb6_write_file`, `vb6_rollback` |
| IDE & compile | `vb6_reload_project`, `vb6_open_designer`, `vb6_make`, `vb6_make_status` |
| Konsultasi | `ask_programmer`, `consult_status`: **Kotak Konsultasi**, jendela milik broker di layar programmer |
| Lain | `twips_to_pixel`, `learned_rules` |

Uraian lengkap setiap tool ada di docstring `src/vb6_mcp/server.py` (itulah yang dibaca AI).

## Pagar keamanan (ringkas)

| Pagar | Isi |
|---|---|
| File VB6 (C1–C3) | Diedit **hanya** lewat tool MCP; harus sudah dibaca dan belum berubah; kunci project, backup `.backup_mcp\` (20/file, 30 hari), jurnal hash; cp1252 + CRLF byte-aman; `.frx/.ctx/.res` tidak disentuh |
| Rollback | `vb6_rollback` manual; compile gagal karena galat kode → tulisan MCP sesudah compile berhasil terakhir dikembalikan otomatis (hanya bila file belum diubah orang lain) |
| Compile | Hanya `Type=Exe` di folder terdaftar; yang di-compile **salinan** project; keluaran ke `C:\MCPVB6\uji\` |
| Aksi data (C5) | Tombol Simpan/Hapus/Ubah/Posting/… saat aplikasi berjalan: ditolak bila `db_target_declared` ≠ `uji`; bila `uji`, **kotak izin milik broker** tampil di layar pengguna (bawaan Tolak, 60 dtk, jawaban < 1,5 dtk ditolak). AI tidak bisa menjawabnya (UIPI), izin yang dikirim pemanggil dibuang broker |
| Keyboard & kursor | **Keyboard sendiri MCP**: tombol dikirim sebagai pesan ke jendela VB6, sehingga fokus, jendela, dan kursor pengguna tidak disentuh (pengguna tetap bekerja di jendela lain). Cadangan: menu IDE lewat UI Automation lalu fokus dikembalikan (±0,3 dtk); terakhir input fisik, hanya saat pengguna diam (C7). **Kursor bayangan AI** (tanda oranye tembus klik) menunjukkan titik yang sedang diketik/diklik MCP |
| Konsultasi | AI bertanya ke programmer lewat **Kotak Konsultasi** milik broker (pertanyaan, pilihan bernomor + saran AI, catatan bebas). Jendela tampil di atas tanpa merebut fokus, kedip taskbar, tidak kedaluwarsa, ada antrean, "Nanti" = ditunda. AI tidak bisa menjawabnya (UIPI). Jawaban dicatat broker ke `<folder project>\.mcp_vb6\KONSULTASI.md` (tidak masuk git), atau `docs\KONSULTASI.md` untuk konsultasi tentang MCP. Teks yang tampak berisi identitas pasien ditolak. Centang "hanya uji" = jawaban dicatat sebagai uji, bukan keputusan. Kotak ini **hanya** untuk hal yang perlu dikerjakan/dipastikan programmer; obrolan biasa tetap lewat percakapan harness |
| Waktu (C8) | Setiap tool ≤ ±15 dtk; pekerjaan lama (compile, kotak izin) dilanjutkan dengan `*_status` |
| Privasi (C6) | Jejak broker tanpa isi teks kontrol; log terstruktur tool di `%LOCALAPPDATA%\vb6-mcp\tool_log.jsonl` otomatis menyamarkan pola identitas pasien (§14); screenshot bisa disamarkan; MCP tidak membuka database aplikasi |
| Belajar (P3) | `aturan\learned_rules.json`: hanya aksi non-perusak (Cancel/No/Close, OK pada dialog satu tombol, klik fisik), aktif setelah 3x lolos; Yes/Save/aksi data tidak pernah menjadi aturan |

`db_target_declared` milik broker ada di `C:\Program Files\vb6-mcp-bundle\config.json` (disunting pengguna sebagai Admin, lalu broker dinyalakan ulang). Bawaan `belum`: semua aksi data ditolak.

## Uji

**Verifikasi cepat (1 perintah, 15 rangkaian uji non-Admin tanpa VB6):**
```powershell
.venv\Scripts\python.exe tes\skrip\uji_semua.py
```
Tambahkan `--terpasang` untuk sekaligus menguji broker & config terpasang di Program Files (`uji_mode_pakai.py --terpasang` & `uji_folder_config.py --terpasang`).

Ringkasan uji yang sudah dijalankan dan lulus (rincian lengkap + berkas sumber ada di [`docs/BUKTI_UJI_DAN_CAKUPAN.md`](docs/BUKTI_UJI_DAN_CAKUPAN.md)):

| Kelompok Uji | Skrip & Hasil Terakhir |
|---|---|
| MCP dasar & broker C9 | `uji_mcp.py` (27 tool + `health_check`), `uji_broker.py` (ACL & token), `uji_mode_pakai.py` (**7/7** A, **18/18** `--terpasang`) |
| Kotak izin C5 & anti-bypass | `uji_kotak_izin.py` (**16/16** A + uji serangan nyata lintas UIPI) |
| Folder project Admin & log §14 | `uji_folder_config.py` (**7/7** A, **9/9** `--terpasang`), `uji_kotak_folder.py` (**18/18**), `uji_log_tool.py` (**10/10**) |
| Kendali VB6, keyboard pesan & capture | `uji_p1no3.py`, `uji_p1no4.py`, `uji_p1no5.py`, `uji_keyboard_pesan.py` (**17/17** A + **36/36** 3 putaran `--nyata`) |
| File VB6, compile & navigasi | `uji_p2no1.py` (**28/28**), `uji_p2no2.py` (**19/19**), `uji_p2no3.py` (**27/27**), `uji_p2no4.py` (**16/16**), `uji_p2no5.py` (**12/12** + `--kotor` **3/3**), `uji_p2no6.py` (**14/14**), `uji_p2no7.py` (**17/17** + `--nyata` **4/4**), `uji_navigasi.py` (**12/12**) |
| Project nyata SIMRS (`PrjSysAdmin.vbp`) | `uji_sysadmin_baca.py` (**298 file** lulus), `uji_sysadmin_tulis.py` (**10/10**, compile 54,5 dtk + rollback) |
| Belajar mikro P3 & Kotak Konsultasi | `uji_p3.py` (**21/21** A, **5/5** `--nyata`), `uji_konsultasi.py` (**19/19** A, **21/21** `--nyata`) |

Daftar dan syarat tiap skrip di `tes\skrip\` (menyalakan server MCP sendiri, tanpa harness): lihat `CLAUDE.md` › *Cara melanjutkan* no. 3.

## Batasan yang diketahui

- Konversi twips/pixel baru terbukti di skala layar 100%.
- Sesi RDP yang di-minimize membuat GUI tidak tergambar; otomasi gagal (`health_check` melaporkan sesi RDP).
- IDE yang diminimize tidak dikendalikan; pengguna diminta memulihkannya.
- Satu IDE per project; bila project sama terbuka di dua IDE, MCP tidak menebak.
- Add-in VBIDE (edit dari dalam IDE) belum dibuat (ditunda).
- Tombol sebagai pesan tidak menjamin setiap kontrol menanggapinya (kontrol yang membaca keyboard sungguhan); untuk itu tersedia `vb6_ide_menu` dan `keys physical=true`.
- Folder `%LOCALAPPDATA%\vb6-mcp` (token, jejak, screenshot) milik pengguna; `pasang_broker.ps1` di repo harus ditinjau (`git status` bersih) sebelum dijalankan.
