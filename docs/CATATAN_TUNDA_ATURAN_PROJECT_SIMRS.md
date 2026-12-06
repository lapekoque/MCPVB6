# Catatan Tunda: calon isi aturan project aplikasi SIMRS VB6

> **Status: DITUNDA** (keputusan pengguna 06-12-2026: "simpan dulu catatan yang masuk ke project md, nanti kalau sudah jelas baru tawarkan").
> Catatan ini **bukan aturan yang berlaku**. Isinya calon bahan `CLAUDE.md`/`AGENTS.md` di folder aplikasi SIMRS VB6 (lokasi folder belum diketahui).
> **Kapan ditawarkan:** setelah lokasi aplikasi diketahui dan rencana Feature Registry sudah jelas.
> Sumber: percakapan ChatGPT "Codex Untuk VB6" (`sumber/chatgpt_codex_untuk_vb6.txt`), ditelaah Claude 06-12-2026. Bagian yang masih dugaan ditandai.

## 1. Identitas & lingkungan
- VB6 + SQL Server 2016 + Windows 11.
- ±40 modul aplikasi, ±500 MB source + file pendukung (tanpa EXE hasil compile).

## 2. Fase kerja
- **Tahap hanya baca:** tidak mengubah kode VB6, struktur DB produksi, atau konfigurasi; tidak menghapus/memindahkan file; tidak refactor; tidak commit perubahan kode. Implementasi hanya setelah izin eksplisit pemilik project.
- Uji coba di **1 modul** dulu → evaluasi → baru 39 modul lain.
- Tidak ada penghapusan otomatis berdasarkan analisis AI; semua kandidat ada bukti dan bisa dipulihkan.

## 3. Dokumen hasil telaah (`docs/`)
- `PROJECT_INVENTORY.md`: daftar semua komponen.
- `DEPENDENCY_MAP.md`: hubungan antar-form, module, dan class.
- `ORPHAN_CANDIDATES.md`: kandidat form yatim, bukti, dan tingkat kepastian (terbukti dipakai / terbukti yatim / belum pasti).

## 4. Rancangan fitur: Feature Registry (belum disetujui)
- Fitur yang dikarantina disembunyikan lewat status di DB; **kode dan dependensinya tidak dihapus**.
- Aplikasi **Sysadmin**: pilih aplikasi → menu bertingkat 40 modul → aktif/nonaktifkan, statistik, riwayat perubahan.
- Status menu: Aktif / Nonaktif / Karantina / Evaluasi. **Menu nonaktif tetap terlihat** (abu-abu), tidak bisa dibuka, dan user bisa meminta aktivasi.
- Hitungan pemakaian: dihitung saat **form berhasil dibuka** (bukan saat diklik); total, pengguna unik, 30 hari terakhir, terakhir dipakai, **umur fitur** (fitur baru jangan dikira mati). Disimpan terpusat dan tampil di semua modul; di modul tertentu hanya untuk pegawai SIMRS.
- Metadata fitur: Feature ID, nama menu, nama form VB6, status, statistik.
- Contoh tabel dari ChatGPT (`AppFeatureControl`: IdFeature, FeatureName, FormName, StatusAktif, StatusKarantina, Keterangan, TanggalPerubahan). **Masih contoh, bukan struktur yang disetujui.**

## 5. Aturan keamanan fitur
- Aktivasi ulang memeriksa ketersediaan form/dependensi dan hak akses user.
- Perubahan status tercatat di audit log dan tidak menyentuh data transaksi.
- Tabel registry/log = perubahan struktur DB → paket usulan + izin eksplisit.

## 6. Keputusan terbuka (catatan telaah Claude)
1. Bila DB registry tidak terhubung: kunci semua, buka semua, atau pakai status terakhir yang tersimpan? Saran Claude: pakai status terakhir, agar pelayanan tidak berhenti.
2. Hitungan per pegawai = data pribadi pegawai (UU PDP): perlu tujuan, batas akses, dan masa simpan.
3. Beban DB: 40 modul menulis setiap kali form dibuka. Pertimbangkan dikumpulkan dulu, baru dikirim sekaligus.
4. Kode lama kemungkinan memuat connection string/password: harus disamarkan sebelum dibaca layanan AI.

## 7. Contoh cara memberi tugas
- "Kerjakan Form FrmRegistrasi, perbaiki proses penyimpanannya." → AI menelusuri form, dependensi, dan standar dulu, lalu melapor sebelum mengubah.
