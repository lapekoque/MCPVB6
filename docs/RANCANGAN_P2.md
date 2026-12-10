# Rancangan P2: pengaman file, build, dan konversi koordinat

> Status: **DISETUJUI** 07-12-2026 ("1 ya 2 ya 3 ya 4 a 5 ya 6 ya"): keputusan §5 no. 1–6 mengikuti saran (no. 4 = a). Dasar: `SPESIFIKASI_MCP.md` §4, §6 P2 no. 6–10, §8 C1, C2, C3, C5, C10; `RANCANGAN_C9_HELPER_ADMIN.md` §3 no. 2–3.
> P2 adalah tahap pertama yang **menulis file project VB6**. Karena itu urutannya dimulai dari uji coba (spike) yang hanya membuktikan perilaku, lalu baca, lalu baru tulis.

## 1. Masalah yang dijawab P2

| Masalah | Akibat bila dibiarkan | Jawaban P2 |
|---|---|---|
| Alat edit bawaan harness (Edit/Write) menulis UTF-8 + LF | huruf cp1252 (é, °, ±, ’) rusak, `.frm` gagal dibuka VB6 | AI mengedit file VB6 **lewat tool MCP**, bukan alat edit harness (C3) |
| AI dan programmer mengubah file yang sama | perubahan salah satu hilang | kunci per file + cek hash sebelum tulis (C1, C2) |
| IDE masih memuat versi lama di memori | programmer menekan Save → tulisan MCP tertimpa | muat ulang komponen di IDE setelah MCP menulis (C1, dibuktikan dulu di spike) |
| Perubahan membuat compile gagal | project rusak | backup sebelum tulis + rollback (C2), compile `/make` ke folder uji |
| Dua sesi AI menulis bersamaan | file campur aduk | lockfile `.mcp_vb6.lock` (C10) |

## 2. Pembagian kerja (tetap mengikuti C9)

- **`vb6-mcp` (pengguna biasa)** membaca dan menulis file project. Hak Admin tidak dibutuhkan untuk menulis file, jadi kode yang berjalan sebagai Admin tetap sekecil mungkin.
- **Broker (Admin)** hanya mendapat dua operasi baru: `buat_exe` (`VB6.EXE /make`) dan, bila spike membuktikan perlu, `muat_ulang_komponen` di IDE.
- Bila folder project ternyata **tidak bisa ditulis** pengguna biasa (dicek di spike), barulah penulisan dipindah ke broker. Perpindahan ini butuh persetujuan baru.

## 3. Urutan pengerjaan (setiap langkah diuji sungguhan di ProyekTes)

| No | Langkah | Menulis file project? | Isi |
|---|---|---|---|
| P2-0 | **Spike** (uji coba, tanpa tool baru) | hanya `tes/proyek_vb6`, dipulihkan dengan git | (a) apa yang dilakukan IDE bila `FormTes.frm` yang sedang dimuat diubah dari luar, lalu cara memuat ulang komponen yang terbukti jalan; (b) `VB6.EXE /make /out` lewat broker untuk ProyekTes, keluaran ke `uji/`; (c) cek hak tulis folder `D:\RunningSource\...` **tanpa menulis** (baca ACL saja) |
| P2-1 ✔ | `core/io_vb6.py` + tool **`vb6_read_file`**, **`vb6_check_encoding`** (lulus 07-12, lanjutan 17; cek folder terdaftar sudah di `core/penjaga.py`) | tidak | baca byte-aman (5 byte cp1252 tak terdefinisi tetap utuh), teks dikirim ke AI dengan nomor baris; laporan encoding/CRLF per file tanpa mengubah (C3). `.frx`/`.ctx`/`.res` ditolak sebagai teks |
| P2-2 ✔ | `core/penjaga.py`: daftar project, lockfile, backup, jurnal hash (lulus 07-12, lanjutan 18) | `.backup_mcp/`, `.mcp_vb6.lock` | path dinormalisasi; `..\`/symlink keluar folder terdaftar ditolak; backup bertimestamp sebelum tulis; jurnal mencatat hash sebelum/sesudah setiap tulisan MCP |
| P2-3 ✔ (lanjutan 19) | tool **`vb6_edit_file`** (ganti teks persis, seperti Edit) + **`vb6_write_file`** (file baru) | **ya** | syarat tulis: file sudah dibaca lewat `vb6_read_file` dan hash tidak berubah sejak dibaca (kalau berubah, berarti programmer sedang mengubahnya → ditolak, C1); hasil ditulis cp1252 + CRLF; dibaca ulang dan dibandingkan |
| P2-4 ✔ (lanjutan 20) | tool **`vb6_rollback`** (mundur satu tulisan per panggilan) | ya (mengembalikan) | hanya bila hash file = hash tulisan MCP terakhir (C2); bila berbeda: tidak dikembalikan, dilaporkan |
| P2-5 ✔ (lanjutan 22) | muat ulang komponen di IDE setelah tulis (`reload_ide` + tool `vb6_reload_project`) | tidak | cara dari hasil spike P2-0(a); dipanggil otomatis oleh `vb6_edit_file`/`vb6_write_file` bila komponen sedang dimuat IDE |
| P2-6 ✔ (lanjutan 23) | tool **`vb6_make`** + `vb6_make_status` (broker `buat_exe`/`status_buat`) | keluaran hanya ke `uji/` | `/make /out log`; log dibaca terstruktur (file, baris_vb6 → baris_file, pesan); hash `.vbp` sebelum = sesudah; hanya `Type=Exe`; gagal compile → rollback otomatis sesudah titik aman; yang di-compile **salinan** project (`/make` menolak project yang terbuka di IDE, lanjutan 26) |
| P2-7 ✔ (lanjutan 24) | `core/dpi_twips.py` + tool **`twips_to_pixel`** | tidak | `Pixel = Twips × DPI / 1440`; dipakai menghitung titik klik dari posisi kontrol di `.frm` |

Setiap tool tetap pendek (C8, ≤15 detik). `vb6_make` untuk project besar bisa lebih lama: dijalankan dengan batas waktu yang benar-benar memotong, hasilnya dibaca dengan panggilan terpisah.

## 3a. Hasil spike P2-0 (07-12-2026, ProyekTes, IDE pid 2320)

| Uji | Hasil |
|---|---|
| (a1) `FormTes.frm` diubah dari luar (caption `&Tes` → `&Tes2`) saat project dimuat, desainer tidak terbuka | IDE **tidak memberi tanda apa pun** (tanpa dialog) |
| (a2) F5 | tombol tampil `&Tes2`: **properti form dibaca ulang dari disk** |
| (a3) kode diubah dari luar (`"diklik: "` → `"diklik2: "`), F5, klik Tes | judul `"MCP Form Tes - diklik: "`: **kode tetap versi lama di memori IDE** → keadaan campur (properti baru + kode lama). Muat ulang **wajib** |
| (a5) muat ulang: `keys ^o` → dialog "Open Project" → `set_text` path `.vbp` → `dialog_respond Open` | tanpa dialog Save/SourceSafe; F5 → judul `"diklik2: "`: **kode & properti baru terpakai** |
| (a4) desainer/kode terbuka + IDE punya perubahan belum disimpan | **belum diuji**; diuji saat P2-5 (butuh pengguna mengetik di IDE). Rancangan: bila muncul "Save changes?" → tekan **Cancel**, lapor, minta programmer menyimpan/menutup; MCP tidak pernah menjawab Yes/No sendiri |
| (c) hak tulis `D:\RunningSource\Aplikasi System Administration\` (hanya baca ACL) | folder & file: `Authenticated Users`/`Users` **FullControl** (warisan), 0 file hanya-baca → `vb6-mcp` biasa bisa menulis; keputusan no. 6 tetap |
| (b) `/make` | dipindah ke P2-6 (butuh operasi broker baru) |

**Akibat ke rancangan P2-5:** muat ulang = buka ulang project (`Ctrl+O` → path `.vbp` → Open), hanya saat IDE `design` (bukan `run`/`break`). Tidak butuh operasi broker baru (memakai `keys`/`set_text`/`dialog_respond`). Tata letak jendela IDE (desainer/kode yang terbuka) bisa berubah setelah dibuka ulang.

## 4. Contoh alur kerja AI setelah P2

```
vb6_read_file  FormTes.frm        → teks + nomor baris (hash dicatat)
vb6_edit_file  FormTes.frm        → cek kunci & hash → backup → tulis cp1252/CRLF
                 lama: "Caption = ""Tes"""      → baca ulang → jurnal hash
                 baru: "Caption = ""Uji"""      → muat ulang di IDE
vb6_make       ProyekTes.vbp      → uji\ProyekTes.exe + daftar galat
   gagal?  → vb6_rollback (hanya file yang hash-nya masih tulisan MCP)
```

## 5. Keputusan yang diminta dari pengguna

1. **File VB6 diedit hanya lewat tool MCP** (`vb6_edit_file`/`vb6_write_file`), bukan alat edit harness. Aturan ini ditulis di `CLAUDE.md` project MCP dan di aturan project SIMRS saat ditawarkan nanti. *Saran: ya.*
2. **Folder terdaftar selama P2:** hanya `C:\MCPVB6\tes\proyek_vb6`. `D:\RunningSource\Aplikasi System Administration\` baru boleh ditulis setelah P2 lulus dan pengguna menyatakannya. *Saran: ya.*
3. **Spike P2-0 boleh mengubah `FormTes.frm` dari luar saat dimuat IDE** (dipulihkan dengan git sesudahnya). *Saran: ya.*
4. **Compile gagal setelah MCP menulis:** (a) rollback otomatis file yang hash-nya masih tulisan MCP, lalu lapor; (b) lapor saja, rollback menunggu perintah. *Saran: a* (sesuai §4 spesifikasi + C2).
5. **Batas umur backup `.backup_mcp/`:** maksimal 20 salinan per file **dan** 30 hari. *Saran: ya.*
6. **Penulis file = `vb6-mcp` (pengguna biasa)**, broker hanya untuk `/make` dan muat ulang IDE. *Saran: ya.*
