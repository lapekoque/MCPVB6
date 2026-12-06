# Telaah & Usulan Sinkronisasi: `vb6-mcp-bundle`

> **Status: DISETUJUI 06-12-2026** (jawaban pengguna "oe" ditafsirkan oke; C1 direvisi pengguna), sudah dimasukkan ke `SPESIFIKASI_MCP.md` §8. Riwayat usulan awal: Dokumen induk tetap `SPESIFIKASI_MCP.md` dan **tidak diubah** (spesifikasi §7: aturan inti MCP tidak diubah tanpa persetujuan). Usulan yang disetujui baru dimasukkan ke spesifikasi.
> Ditelaah: Claude Code / Claude Opus 5.5, 06-12-2026.

## A. Filosofi, tujuan, arah (pemahaman Claude)

- **Filosofi:** AI bekerja **berdampingan** dengan programmer di IDE VB6 yang sedang terbuka, seperti dua orang di satu meja. Programmer tetap memegang mouse dan bisa menyela kapan saja; AI menyasar jendela lewat `HWND` agar tidak merebut kursor. AI mengerjakan apa yang dikerjakan programmer: membuka, menjalankan (F5), men-debug (F8, Ctrl+Break), membaca pesan galat, mengambil screenshot, dan compile.
- **Tujuan:** satu server MCP lokal Windows yang bisa dipakai **harness apa saja** (Claude Code, Cline, Cursor, dll.). Harness = ruang bicara; MCP = tangan dan mata di VB6.
- **Arah:**
  - P1: mata & tangan di IDE/runtime;
  - P2: pengaman file + akurasi + build;
  - P3: belajar dari masalah lapangan + rilis GitHub.
- **Ciri khas:** tumbuh dari lapangan. Kegagalan dicatat (`issue_patterns`), jalan keluar yang teruji disimpan (`learned_rules`), dan percobaan dibatasi 2–3 kali.

## B. Sinkron dengan telaah sebelumnya (percakapan ChatGPT + usulan Claude)

| Hal | Sebelumnya | Spesifikasi | Sinkron |
|---|---|---|---|
| Bahasa server | Node/Python | Python 3.10–3.12, pywinauto | **Ikut spesifikasi** |
| Kendali IDE | Claude: Add-in VBIDE sebagai jalur utama | GUI via `HWND` (P1) | **Ikut spesifikasi untuk P1.** Add-in VBIDE jadi kandidat lapis tambahan untuk *mengubah desain form/kode di dalam IDE* (lihat C1) |
| Encoding ANSI + CRLF, `VB6.EXE /make` | Usulan Claude | Ada (P2) | Sama |
| Peta kode / indeks / form yatim / Graphify | Dari ChatGPT | Di luar cakupan (§1 cakupan eksklusif) | **Bukan bagian bundle ini.** Kandidat modul/proyek terpisah nanti |
| Feature Registry, Sysadmin, hitungan pemakaian | Dari ChatGPT | Di luar cakupan | Tetap di `CATATAN_TUNDA_ATURAN_PROJECT_SIMRS.md` |
| Aturan gaya kode aplikasi | Aturan project | §1: tidak dicampur | Sama |

## C. Titik bentrok & usulan penyelesaian

### C1. Edit file vs IDE yang sedang terbuka
- **Keputusan pengguna 06-12-2026:** saat AI bekerja otomatis, pengguna tidak mengerjakan form/fitur yang sama; bila pun iya, pengguna mengawasi dan bisa menyela. Jadi 1 form/fitur dikerjakan 1 pengerja. Sisa teknis yang tetap dijaga: IDE dimuat ulang setelah MCP menulis file.
- **Masalah:** mode paralel berarti IDE terbuka. Bila MCP menulis `.frm`/`.bas` langsung ke disk, IDE VB6 **tidak memuat ulang** file itu. Saat programmer menekan Save, versi lama di memori IDE menimpa hasil MCP, atau sebaliknya pekerjaan programmer hilang. *(Perilaku ini menurut pengetahuan Claude; wajib dibuktikan di uji P2.)*
- **Usulan:** tulis file **hanya bila komponen itu tidak terbuka/tidak berubah di IDE**. Bila terbuka: berhenti dan minta pengguna menutup atau menyimpannya, atau lewat jalur Add-in VBIDE (P3, setelah spike).

### C2. Rollback otomatis vs programmer yang ikut mengedit
- **Masalah:** §4 "kembalikan otomatis" bisa menimpa suntingan programmer yang dibuat setelah backup.
- **Usulan:** rollback otomatis hanya bila **hash file masih sama dengan hasil tulisan MCP**. Bila berbeda: jangan kembalikan, laporkan, lalu tanya.

### C3. Normalisasi otomatis cp1252 + CRLF
- **Masalah:**
  - Menormalisasi seluruh file = perubahan tersembunyi pada file programmer.
  - cp1252 punya 5 byte tak terdefinisi (0x81, 0x8D, 0x8F, 0x90, 0x9D). Dekode Python biasa akan galat atau merusaknya.
  - `.frx` biner.
- **Usulan:**
  - Baca/tulis **byte-aman** (byte asli dipertahankan apa adanya);
  - normalisasi hanya pada file yang memang ditulis MCP; file lain cukup **dilaporkan**;
  - `.frx`/`.ctx`/`.res` tidak pernah diperlakukan sebagai teks.

### C4. `learned_rules.json` belajar sendiri lintas sesi
- **Masalah:** aturan yang terbentuk otomatis = perilaku berubah tanpa persetujuan (bertentangan dengan §7 spesifikasi sendiri).
- **Usulan:**
  - aturan baru tercatat sebagai **kandidat** (`enabled: false`);
  - fallback **non-perusak** (cara klik, navigasi keyboard) boleh aktif setelah lolos N kali;
  - aturan yang menulis file atau memicu aksi data **wajib disetujui pengguna**.

### C5. Pagar aksi berdampak: "jeda/konfirmasi" terlalu lemah
- **Masalah:**
  - Aplikasi SIMRS yang di-F5 bisa terhubung ke **DB produksi**.
  - Konfirmasi yang diberikan model kepada dirinya sendiri bukan konfirmasi.
- **Usulan:**
  - Tombol bertanda **Simpan/Hapus/Ubah/Posting/Save/Delete/Update** (daftar bisa diatur) diblokir sampai **pengguna** menyetujui di harness.
  - `config` punya `db_target_declared: "uji"`; bila belum dinyatakan, aksi data ditolak.

### C6. Screenshot & teks kontrol = bisa berisi data pasien
- **Masalah:** `capture_window` dan pembacaan teks kontrol di form SIMRS memperlihatkan nama/No. RM. Semuanya terkirim ke layanan AI. Log `issue_patterns` juga bisa ikut menyimpannya.
- **Usulan:** bagian baru `privacy` di config:
  - uji runtime hanya dengan **data uji**;
  - log **tidak menyimpan isi teks** kontrol (cukup class, nama, panjang);
  - ada opsi penyamaran/blur.

### C7. Klik fisik `pyautogui` vs "pengguna bebas memegang mouse"
- **Masalah:** klik fisik saat pengguna sedang menggerakkan mouse = salah klik.
- **Usulan:** sebelum klik fisik, periksa **pengguna sedang diam** (mis. `GetLastInputInfo`, tidak ada input ±1–2 detik) dan jendela sasaran benar. Bila pengguna aktif: tunda atau batal. Posisi kursor dikembalikan sesudahnya.

### C8. Interupsi "berhenti pada titik interupsi"
- **Masalah:** server MCP hanya tahu interupsi bila panggilan tool dibatalkan. Tool panjang tidak bisa disela di tengah.
- **Usulan:** setiap tool **pendek dan atomik** (target ≤15 detik) dan menghormati pembatalan MCP. Rangkaian panjang dipecah menjadi banyak panggilan, sehingga interupsi jatuh di antara panggilan dan kondisi terakhir bisa dibaca ulang (`get_ide_state`).

### C9. Run as Administrator untuk keduanya
- **Masalah:** harness berjalan sebagai admin = AI memegang hak admin atas mesin.
- **Usulan:**
  - aturannya "hak akses **sama**", diutamakan sama-sama **pengguna biasa**;
  - admin hanya bila VB6 memang butuh (mis. mendaftarkan OCX);
  - `health_check` melaporkan levelnya.

### C10. Lain-lain kecil
- `.backup_mcp/` dan lockfile masuk `.gitignore` proyek; backup diberi batas umur/jumlah.
- Windows Server via RDP: jendela RDP yang di-minimize membuat GUI tidak tergambar, sehingga otomasi gagal. Catat di `health_check`/README.
- Lockfile juga dicek oleh tool build, bukan hanya penulis file.

## D. Usulan penempatan ke prioritas (bila disetujui)

| Usulan | Masuk |
|---|---|
| C7, C8, C9 | P1 (fondasi interaksi) |
| C1, C2, C3, C5, C6 | P2 (pengaman) |
| C4 | P3 (pertumbuhan adaptif) |
| Add-in VBIDE | P3 kandidat, setelah spike terbukti |
| C10 | sesuai tempatnya |
