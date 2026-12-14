# Standar Kerja Audit & Perapihan Form/Kode VB6 (MCP-VB6)

> **Prinsip utama (keputusan pengguna 14-12-2026):**
> 1. **Wajib tawarkan dulu, dilarang langsung eksekusi:** saat mengaudit atau merapikan form/kode VB6, AI **wajib** melaporkan temuan terkelompok lengkap dengan pilihan tindakan bertingkat terlebih dahulu, dan **baru boleh menyunting file setelah pengguna menyetujui** butir yang dipilih.
> 2. **Pahami cara kerja & arah form dulu, lalu ceritakan resume sebelum pembuktian teknis:** sebelum menawarkan saran edit atau menyunting kode/fitur, AI **wajib** mempelajari bagaimana form bekerja secara menyeluruh, lalu menyampaikannya ke programmer dalam dua tahap: **(a) Resume Gambaran Besar** yang ringkas dan mudah dicerna (tanpa labirin detail teknis) agar tujuan, alur, dan arahnya langsung tertangkap, baru diikuti **(b) Pembuktian Teknis** berdasarkan isi nyata kode (baris, prosedur, kontrol/kolom, view/SP) bila dibutuhkan atau diminta.
> 3. **Wajib konfirmasi ambiguitas aturan bisnis/kolom sebelum mengimplementasikan:** bila menemukan 2 kolom atau aturan yang ambigu (misalnya 2 kolom harga berbeda seperti `HargaBarang` vs `HargaSatuan`, batas validasi, atau aturan diskon), AI **wajib** bertanya dan berdiskusi dulu untuk konfirmasi programmer, tidak mengasumsikan sendiri lalu langsung menulis logika hitung.
> 4. **Keterangan tujuan ringkas & mudah dipahami:** saat menjelaskan tujuan perintah/tindakan (termasuk sebelum permintaan izin) atau menyampaikan laporan/diskusi, berikan keterangan yang singkat dan mudah dipahami — jangan panjang atau penuh detail kecuali pengguna meminta.
> 5. **Hidup & bertumbuh sesuai pemakaian:** setiap pola masalah, jebakan VB6, atau perbaikan umum yang ditemukan saat mengerjakan project nyata diusulkan oleh AI untuk ditambahkan ke standar ini (ditambahkan ke dokumen hanya setelah disetujui pengguna).
> 6. **Terpisah dari `STANDAR_AI_TIM`:** dokumen ini khusus standar kerja pemakaian `MCP-VB6` oleh AI/agen mana pun pada project VB6 yang terdaftar.

---

## Alur Kerja Wajib (6 Langkah)

1. **Akses lewat `vb6-mcp` langsung:** gunakan `vb6_read_file`, `vb6_procedures`, `vb6_check_encoding`, `vb6_open_designer`, dan `capture_window` pada folder project VB6 yang terdaftar. Hindari membaca/mengubah file VB6 dengan tool file biasa atau terminal agar encoding `cp1252 + CRLF`, kunci `.mcp_vb6.lock`, backup `.backup_mcp`, dan izin akses tetap terjaga.
2. **Pahami cara kerja & arah form, lalu ceritakan resume dulu sebelum bukti teknis:** sebelum menyarankan perbaikan atau menghapus apa pun, telusuri alur lengkap form dari event UI sampai database, lalu sampaikan ke programmer dimulai dari **Resume Gambaran Besar** (ringkas, tanpa jargon/nomor baris), baru diikuti **Bukti Teknis 5 Pilar** seperlunya untuk didiskusikan dan dikonfirmasi arahnya.
3. **Audit menggunakan 5 kelompok checklist** di bawah ini secara menyeluruh (header desain + seluruh kode prosedur).
4. **Laporkan & tawarkan dulu (tanpa menyunting file):** sajikan temuan per kelompok beserta opsi eksekusi bertingkat (misalnya: *Paket A — rapikan aman*, *Paket B — hapus kontrol yatim*, *Paket C — perbaikan bug ringan*). Bila ada ambiguitas aturan bisnis atau pemetaan kolom (misalnya 2 kolom harga), tanyakan dan diskusikan lebih dulu sebelum mengasumsikan perhitungannya. Tunggu jawaban pengguna.
5. **Eksekusi butir yang disetujui:** terapkan perubahan lewat `vb6_edit_file` (atau multi-langkah `reload_ide=false` lalu `vb6_reload_project` sekali di akhir).
6. **Verifikasi wajib setelah eksekusi:**
   - `vb6_check_encoding` → status harus `baik` (`CRLF`, `masalah: []`).
   - `vb6_reload_project` → bila IDE sedang `run`/`break`, dihentikan otomatis via `Run > End` sebelum reload; bila IDE memunculkan dialog *"Save changes to the following files?"*, MCP/AI **tidak pernah** menjawab Yes/No (otomatis Cancel & lapor ke pengguna).
   - Jika desain form berubah: buka Designer (`vb6_open_designer`) + ambil tangkapan layar (`capture_window`) dan periksa visualnya secara langsung.
   - `vb6_make` + `vb6_make_status` → status harus `berhasil` dengan `galat: []`. **Jangan menjalankan `vb6_make` di setiap edit kecil** (pada project besar compile memakan waktu ±1 menit); cukup jalankan `vb6_check_encoding` + `vb6_reload_project` pada iterasi kecil, lalu compile sekali di akhir milestone atau saat diminta pengguna.

---

## Kerangka Pemahaman & Pembuktian ke Programmer (Wajib di Langkah 2)

Agar diskusi dengan programmer tidak terjebak di labirin detail teknis, penyampaian di Langkah 2 wajib mengikuti **urutan 2 lapis**:

### Lapis A — Resume Gambaran Besar (Wajib di Awal, Bebas Detail Teknis)
Ceritakan dulu dalam bahasa bisnis yang singkat dan mengalir (tanpa nomor baris, nama variabel, atau daftar kolom/SP):
- **Inti fungsi form:** masalah apa yang diselesaikan form ini bagi pengguna/RS.
- **Alur kerja end-to-end:** urutan langkah pengguna dari buka form → pilih mode/isi data → hitung → simpan/hapus.
- **Kondisi & arah saat ini:** bagian mana yang sudah utuh berjalan, bagian mana yang baru separuh jalan, dan arah kelanjutannya.

### Lapis B — Pembuktian Teknis 5 Pilar (Setelah Resume Jelas / Saat Diminta)
Bila perlu membuktikan atau memperdalam detailnya, tunjukkan rujukan nyata dari `.frm`/`.bas`/`.cls` (nama prosedur, nomor baris, kontrol/kolom grid, view/SP DB):

1. **Tujuan form & mode operasi:** jelaskan fungsi bisnis form, mode yang tersedia (mis. *Buat Baru / Cari / Edit / Hapus*), serta bagaimana UI berpindah antar-mode (event klik `OptionButton`, double-click grid, inisialisasi di `Form_Load`).
2. **Struktur data UI & peta kolom grid:** petakan kontrol input utama, kontrol popup/overlay runtime, dan arti setiap indeks kolom `MSFlexGrid` yang diisi/dibaca.
3. **Logika bisnis & perhitungan inti:** runut rantai event (input → hitung normal/selisih → koreksi/pembulatan → validasi pra-simpan) beserta kondisi pembatalan/peringatannya.
4. **Interaksi database (baca & tulis):** sebutkan view/query sumber pencarian dan lookup, serta urutan `Stored Procedure` / perintah `DELETE`/`INSERT`/`UPDATE` saat simpan, ubah, dan hapus.
5. **Arah pengembangan & titik yang belum selaras:** tunjukkan bagian fitur yang tampak masih setengah jalan atau sumber data sementara, validasi terkomentari (termasuk query DB yang masih berjalan), serta edge-case kode — lalu ajak programmer mendiskusikan dan memvalidasi apakah pembacaan arah tersebut sesuai kebutuhan aplikasi.

---

## 5 Kelompok Pengecekan Form & Kode VB6

### Kelompok 1 — Tampilan & Form Designer (Layout, Z-Order, `.frx`)
Periksa di file `.frm` dan tangkapan layar Form Designer:
- **Proporsi & ruang kosong:** pastikan `ClientHeight`/`ScaleHeight` dan kontainer (`Frame`) tidak menyisakan ruang kosong berlebih maupun memotong kontrol di bawah/kanan.
- **Perataan & konsistensi visual:** periksa kesamaan lebar/tinggi dan kelurusan grid kontrol berpasangan (`TextBox` nama + kode, `DataCombo` + kode, `MSFlexGrid`, tombol aksi), `BackStyle = 0  'Transparent` untuk `Label` di atas latar putih/berwarna, jarak seragam antar-`OptionButton`, serta keseragaman `Font` dan `HeadFont` (`Tahoma`).
- **Offset border `VB.Frame`:** perhatikan bahwa garis bingkai `VB.Frame` berada sekitar ±90 twips di bawah properti `Top`-nya; sejajarkan `Top` frame agar bingkai atas segaris dengan kontrol sebelahnya dan tidak saling tumpang-tindih.
- **Z-order kontrol popup & overlay runtime di Designer:** di VB6, kontrol yang dideklarasikan lebih awal di `.frm` tampil di depan di Form Designer. Jika popup lookup (`DataGrid`) atau kontrol edit sel sementara (`DataCombo`, `TextBox`, `CheckBox`) menutupi input/grid atau melayang di ruang kosong:
  - Tawarkan memindahkan blok deklarasinya ke **belakang** `MSFlexGrid` terkait dengan `Visible = 0 'False`.
  - Pastikan ditambahkan `<kontrol>.ZOrder 0` tepat sebelum `<kontrol>.Visible = True` di kode runtime agar perilaku saat dijalankan tetap tampil di paling depan.
- **Invarian `.frx` & koordinat hardcoded:** jaga referensi biner `.frx` (`Icon`, `Picture`, `ImageList`, dll.) 100% utuh dan periksa apakah koordinat kontrol (`Left`/`Top`/`Width`/`Height`) diacu oleh kode runtime (misalnya perhitungan posisi dropdown terhadap `MSFlexGrid`) sebelum menggeser posisi kontrol.

### Kelompok 2 — Kontrol & Event Yatim
- **Kontrol dengan 0 referensi:** cek kontrol pada header `.frm` yang tidak pernah dibaca, diisi, atau diatur propertinya di seluruh kode form (maupun form/modul lain bila `Public`).
- **Kontrol popup yang jalur pemunculannya mati:** cek `DataGrid`/`Frame`/kontrol bantu yang baris `.Visible = True`-nya sudah dikomentari sehingga kontrol beserta seluruh event-nya (`_Click`, `_DblClick`, `_KeyPress`) tidak pernah bisa dipakai user.
- **Event pada kontrol nonaktif permanen:** cek event input (mis. `_KeyPress`, `_Change`) milik kontrol yang berstatus `Enabled = False` tanpa ada kode yang mengaktifkannya kembali.
- **Aturan:** **jangan pernah menghapus kontrol form** tanpa konfirmasi eksplisit pengguna (wajib ditawarkan sebagai opsi terpisah).

### Kelompok 3 — Variabel Yatim & Celah Deklarasi (Tanpa `Option Explicit`)
- **Variabel modul tak terpakai / tertimpa / write-only:** variabel tingkat modul (`Dim`/`Private`) yang tidak pernah dipakai, selalu tertimpa oleh deklarasi `Dim` lokal bernama sama di setiap prosedur, atau hanya diisi tanpa pernah dibaca.
- **Variabel lokal tak terpakai:** `Dim` di dalam prosedur yang tidak pernah direferensikan.
- **Celah flag / guard tanpa `Option Explicit`:** variabel guard anti-rekursi atau flag status (mis. `isFormatting...`) yang dipakai dalam prosedur tetapi tidak pernah dideklarasikan di tingkat modul (selalu bernilai kosong/awal tiap event terpanggil), atau flag modul yang diset `True/False` tetapi tidak pernah dicek di event terkait.
- **Variabel tak terdeklarasi yang berpotensi global:** nama variabel yang dipakai di prosedur tanpa `Dim` lokal maupun deklarasi modul (bisa mengarah ke variabel `Public` di modul `.bas`, jadi jangan dihapus/dideklarasikan lokal sebelum dicek atau ditawarkan).

### Kelompok 4 — Blok Kode Mati & Komentar Lama
- **Prosedur lama dikomentari penuh:** salinan versi lama `Sub`/`Function` yang dibiarkan menjadi komentar puluhan baris.
- **Komentar sementara / uji / potongan kode:** tanda komentar uji maupun sisa baris terkomentari (`'End If`, `'Call ...`, blok uji coba).
- **Sorotan khusus (wajib konfirmasi programmer):** query database (mis. `select count(*) ...`) yang masih dieksekusi aktif, tetapi blok validasi `If rs(...)` di bawahnya sedang dikomentari — berisiko membebani DB atau menyimpan niat aturan bisnis yang sengaja dinonaktifkan sementara.

### Kelompok 5 — Kerapihan Kode & Bug Ringan (Tanpa Mengubah Logika Bisnis)
- **Bug parsing / validasi input yang jelas keliru:** misalnya pemeriksaan `KeyAscii` yang salah menggabungkan string (`Asc("0") & Chr(13)`), atau konversi `CCur`/`Val`/`CLng` tanpa cek kosong/`IsNumeric`.
- **Urutan cek batas grid/row:** memastikan pemeriksaan baris header (`row <= 0`) dicek sebelum mengakses indeks array/matrix `TextMatrix`.
- **Indentasi & kerapihan blok:** merapikan indentasi `If`/`With`/`For` yang tidak rata agar struktur kode mudah dibaca.
- **Ikuti gaya coding VB6 eksisting:** sesuaikan dengan pola codebase setempat (hindari `Array(...)`, `Variant`, atau `Object` bila codebase memakai blok `With` langsung atau `Private Sub` berparameter tipe kontrol eksplisit seperti `ByVal grd As MSFlexGrid`).
- **Aturan penamaan kontrol lama:** dilarang mengganti nama kontrol eksisting (termasuk salah ketik bawaan pada nama kontrol) hanya demi kosmetik, karena bisa memutus ikatan event atau referensi di luar form; tawarkan hanya bila pengguna memang memintanya.

---

## Cara Memperbarui Standar Ini (Bertumbuh Sesuai Pemakaian)

Saat menemukan pola masalah baru di project VB6 (contoh: pola koneksi/recordset yang bocor, error handler kosong, bug DPI/twips, atau jebakan kontrol OCX tertentu):
1. Catat temuan sebagai usulan butir baru ketika melapor ke pengguna.
2. Jika disetujui pengguna, tambahkan ke kelompok checklist yang sesuai beserta nomor versi dan tanggal di tabel riwayat di bawah, lalu perbarui `CLAUDE.md` dan `docs/RIWAYAT_PERKEMBANGAN.md`.

---

## Riwayat Versi Standar Kerja

| Versi | Tanggal | Ringkasan Penambahan |
|---|---|---|
| v1.0 | 14-12-2026 | Versi awal: prinsip wajib tawarkan dulu, alur 5 langkah, dan 5 kelompok checklist (tampilan/Z-order/`.frx`, kontrol/event yatim, variabel yatim & celah tanpa `Option Explicit`, blok kode mati + query validasi terkomentari, kerapihan kode & bug ringan) dari praktik nyata di project *SystemAdministration*. |
| v1.1 | 14-12-2026 | Menambahkan langkah wajib memahami cara kerja & arah form (kerangka 5 pilar: tujuan/mode, struktur UI/grid, logika inti, interaksi DB, serta arah/ketidakselarasan), lalu menceritakan & membuktikannya ke programmer lewat diskusi sebelum menawarkan atau mengeksekusi perubahan. |
| v1.2 | 14-12-2026 | Memecah penyampaian Langkah 2 menjadi **Lapis A (Resume Gambaran Besar dulu, bebas labirin detail teknis)** baru diikuti **Lapis B (Pembuktian Teknis 5 Pilar)**. |
| v1.3 | 14-12-2026 | Menambahkan aturan gaya coding di Kelompok 5: ikuti gaya VB6 eksisting (hindari `Array(...)`/`Variant`/`Object` bila codebase memakai blok `With` atau parameter tipe kontrol eksplisit seperti `MSFlexGrid`). |
| v1.4 | 14-12-2026 | Menambahkan kewajiban konfirmasi/diskusi sebelum mengasumsikan ambiguitas aturan bisnis/kolom (seperti 2 kolom harga), efisiensi verifikasi (tidak compile `vb6_make` di setiap edit kecil; cukup akhir milestone/saat diminta), dan catatan auto-Stop `Run > End` pada `vb6_reload_project`. |
| v1.5 | 14-12-2026 | Menambahkan aturan komunikasi di Prinsip utama: keterangan tujuan perintah/tindakan dan laporan harus ringkas dan mudah dipahami, tanpa detail panjang kecuali diminta. |
