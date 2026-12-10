# Rancangan P3: pertumbuhan adaptif (`learned_rules`, spesifikasi §8 C4)

> **Status: DISETUJUI 10-12-2026 ("1 ya 2 ya 3 3 4 ya 5 ya"), dikerjakan & lulus (lanjutan 31).** Ukuran "lolos" yang dipakai kode: dialog **tertutup ≤2 dtk** sesudah tombol ditekan (dialog_ide); `click` berhasil (cara_klik, physical sesudah click biasa pada HWND sama ≤60 dtk). Pencatatan dialog dari `dialog_respond` mana pun saat IDE design (tidak hanya saat tool lain berjalan). Disusun 10-12-2026 (lanjutan 31), sisa no 4 dari urutan yang disetujui ("jalankan saranmu").

## 1. Tujuan
MCP belajar dari kejadian berulang agar AI tidak mengulang percobaan yang sama. Contoh nyata dari project ini (sekarang ditulis tangan di kode/`CLAUDE.md` › Jebakan): dialog SourceSafe saat membuka project (Login → Cancel, "Add to SourceSafe?" → No), judul jendela dimaksimalkan tanpa nama project, kontrol yang tidak menanggapi klik lewat pesan sehingga perlu klik fisik.

## 2. Yang dicatat sebagai kandidat aturan
| Jenis | Pemicu pencatatan | Isi aturan |
|---|---|---|
| **a. dialog IDE** | saat tool MCP (muat ulang, buka desainer, compile) bertemu dialog yang tidak dikenal kode, lalu AI menutupnya dengan `dialog_respond` dan langkah berikutnya berhasil | dialog `judul` + `jenis` + daftar tombol + potongan pesan → tekan tombol X |
| **b. cara klik** | `click` biasa tidak berpengaruh pada sebuah kelas kontrol, lalu `click physical=true` berhasil | kelas kontrol (mis. `ThunderRT6CommandButton` di form X) → pakai klik fisik |

Contoh isi `aturan\learned_rules.json`:
```json
{"id": "d-3f2a", "jenis": "dialog_ide", "enabled": false, "lolos": 2, "gagal": 0,
 "cocok": {"judul": "Source Code Control", "jenis": "sourcesafe", "tombol": ["OK","Cancel"],
           "pesan_awal": "Unable to connect to..."},
 "aksi": {"tekan": "Cancel"}, "dicatat": "2026-12-10", "terakhir_lolos": "2026-12-10"}
```

## 3. Pagar
1. **Hanya kandidat** (`enabled: false`) saat dicatat.
2. **Aktif otomatis** hanya untuk aksi non-perusak setelah lolos **N kali berturut-turut** (usul 3); sekali gagal → kembali kandidat.
   Non-perusak = menekan **Cancel / No / Close / OK pada dialog satu tombol**, atau memilih klik fisik untuk kontrol yang bukan tombol aksi data (C5 tetap diperiksa broker setiap klik).
3. **Tidak pernah menjadi aturan** (lebih ketat dari C4 yang membolehkan dengan izin): menjawab Yes/OK/Save/Retry pada dialog pilihan, dialog "Save changes", dialog yang menyebut kata aksi data, apa pun yang menulis file. Ini ditolak di kode, bukan di file aturan, jadi mengubah file aturan tidak bisa melonggarkannya.
4. **Dialog hanya saat IDE `design`** (dialog IDE, bukan dialog aplikasi yang berjalan), sehingga potongan pesan tidak memuat data pasien (C6). Pesan dipotong 80 huruf.
5. Pengguna bisa **mematikan/menghapus** aturan kapan saja (tool `learned_rules` + git).

## 4. Tempat & tool
- File `aturan\learned_rules.json` di repo, **masuk git**: setiap aturan baru/aktif terlihat di `git diff` dan riwayat.
- Tool `learned_rules(action="list" | "disable" | "delete", id)`: AI dan pengguna melihat/mematikan aturan. Tidak ada aksi "enable" untuk AI; aktif hanya lewat pagar no. 2.
- Dipakai oleh: `muat_ulang` (dialog), `vb6_open_designer` (dialog), `click` (cara klik).

## 5. Di luar P3 ini
- **Add-in VBIDE** (edit dari dalam IDE): ditunda; jalur sekarang (tulis file + muat ulang + buka desainer) sudah terbukti di kerja nyata. Spike bila nanti ada kebutuhan yang tidak bisa dipenuhi.

## 6. Keputusan yang diminta
| No | Keputusan | Saran |
|---|---|---|
| 1 | Cakupan awal: a (dialog IDE) + b (cara klik) | ya |
| 2 | Aksi berbahaya tidak pernah menjadi aturan (pagar no. 3, lebih ketat dari C4) | ya |
| 3 | Aktif otomatis setelah lolos berturut-turut: 2 / **3** / 5 kali | 3 |
| 4 | File aturan di repo `aturan\learned_rules.json`, masuk git | ya |
| 5 | Add-in VBIDE ditunda | ya |
