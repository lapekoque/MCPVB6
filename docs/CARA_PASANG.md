# Cara Pasang & Pakai MCP-VB6 (untuk tim RS)

> Untuk programmer tim RS yang ingin dibantu AI (Claude Code, Antigravity, dll.) saat mengerjakan project **Visual Basic 6**.
> Repo **private**: minta penanggung jawab repo mengundang akun GitHub Anda sebagai *collaborator*.
> **Video panduan (66 detik):** [`docs/PANDUAN_PASANG_MCP_VB6.mp4`](PANDUAN_PASANG_MCP_VB6.mp4)

## Yang dibutuhkan

| Kebutuhan | Keterangan |
|---|---|
| Windows 10/11 | Akun Anda boleh naik Admin (UAC). |
| VB6 | Di `C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE`, dijalankan sebagai Admin seperti biasa. |
| Git for Windows | Untuk mengambil repo (opsional bila menyalin folder dari flashdisk tim RS). |
| Harness AI | Claude Code, Antigravity, atau harness lain yang mendukung MCP. |
| Python 3.12 & paket | **Tidak perlu dipasang manual** — `pasang.cmd` mengunduh & memasangnya otomatis (atau memakai folder `paket_offline\` bila tanpa internet). |

## Pasang (sekali, 1-klik)

1. **Siapkan folder `C:\MCPVB6`.** Folder ini wajib persis di `C:\MCPVB6`:
   ```
   git clone https://github.com/lapekoque/MCPVB6.git C:\MCPVB6
   ```
   *(Jika komputer tanpa internet: salin folder `C:\MCPVB6` beserta folder `paket_offline\` dari flashdisk tim RS.)*
2. **Klik 2x `pasang.cmd`** di `C:\MCPVB6` → klik **Yes** di jendela UAC.
   Skrip otomatis mengerjakan semuanya:
   - Memeriksa/memasang **Python 3.12 (64-bit)** (dari `paket_offline\` jika ada, atau `winget` / `python.org`).
   - Membuat `.venv` dan memasang semua paket di `requirements.txt`.
   - Memasang broker Admin ke `C:\Program Files\vb6-mcp-bundle\` dan membuat **2 shortcut Start Menu**:
     - **Broker VB6 (MCP)**
     - **Atur Folder Project (MCP)**
   - Mendaftarkan `vb6-mcp` otomatis ke **Claude Code** (`--scope user`) dan **Antigravity** (`~/.gemini/config/mcp_config.json`) bila terpasang.
   - *(Untuk harness lain seperti Cursor/Cline, tambahkan di pengaturan MCP harness itu:)*
     ```json
     { "mcpServers": { "vb6-mcp": { "command": "C:\\MCPVB6\\.venv\\Scripts\\python.exe",
                                    "args": ["C:\\MCPVB6\\jalankan_mcp.py"] } } }
     ```
3. **Nyalakan broker.** Start Menu → **Broker VB6 (MCP)** → **Yes** di UAC.
4. **Daftarkan folder project VB6 Anda (tanpa PowerShell).** Pilih salah satu cara:
   - **Cara A (mandiri):** Start Menu → **Atur Folder Project (MCP)** → **Yes** di UAC → klik **+ Tambah Folder...** → pilih folder project Anda (mis. `D:\RunningSource\Aplikasi IGD`).
   - **Cara B (otomatis saat kerja):** buka project di VB6 (mis. pindah ke *Aplikasi Laborat*), lalu minta AI mengerjakannya. Akan muncul jendela broker **Daftar Folder Project VB6** di pojok kanan bawah (menampilkan path & file `.vbp` yang ditemukan) → klik **Izinkan & Daftarkan**.
   - Perubahan **langsung berlaku** tanpa PowerShell, tanpa restart broker, dan tanpa Reconnect MCP.
5. **Periksa.** Di harness AI minta: *"jalankan health_check"*. Hasil yang benar:
   - `broker.mode = pakai`, `broker.elevasi_dicek_mcp = admin`, `broker.kode_terbaru = true`;
   - `konfigurasi.folder_project_terdaftar` memuat folder project Anda.

## Pakai sehari-hari

1. Start Menu → **Broker VB6 (MCP)** → **Yes** di UAC. Biarkan jendela broker terbuka; broker mati sendiri setelah menganggur 2 jam.
2. Buka project VB6 di IDE seperti biasa, lalu minta AI bekerja, mis. *"tambahkan kolom X di form Y"*.
3. Bila pindah ke project lain (mis. IGD → Laborat), daftar lewat jendela **Daftar Folder Project VB6** atau Start Menu **Atur Folder Project (MCP)**.
4. AI membaca dan mengubah file **lewat tool MCP**, membuka ulang project di IDE, membuka jendela desain agar Anda bisa melihatnya, lalu meng-compile ke `C:\MCPVB6\uji\` (bukan ke folder project Anda).
5. Obrolan dan diskusi tetap lewat percakapan di harness. Bila AI butuh Anda **mengerjakan atau memastikan sesuatu** yang tidak bisa ia lakukan, jendela **Konsultasi AI** muncul di pojok kanan bawah (taskbar berkedip, fokus Anda tidak dipindah). Jawab di sana. Centang **"hanya uji"** bila jawaban Anda bukan keputusan sungguhan.

## Aturan saat bekerja bersama AI

| Aturan | Alasan |
|---|---|
| Satu form dikerjakan satu pihak: jangan mengubah form yang sedang dikerjakan AI. | Perubahan bisa saling menimpa. |
| Jangan menekan **Save** di IDE saat AI sedang mengubah file; tunggu AI memuat ulang project. | IDE menyimpan isi lamanya dan menimpa hasil AI. |
| Jangan memaksa AI menjawab dialog "Save changes?". AI hanya menekan **Cancel**. | Yes/No bisa menyimpan atau membuang pekerjaan Anda. |
| Tombol yang mengubah data (Simpan/Hapus/Posting/…) di aplikasi yang sedang dijalankan **ditolak**, sampai Anda menyatakan aplikasi tersambung ke database **uji**. | Melindungi database produksi. Menyatakannya: sunting `C:\Program Files\vb6-mcp-bundle\config.json` sebagai Admin, isi `"db_target_declared": "uji"`, lalu nyalakan ulang broker. Kembalikan ke `"belum"` sesudahnya. |
| Saat izin diminta, **kotak izin** broker muncul (bawaan Tolak, 60 dtk). Hanya Anda yang bisa menjawabnya. | AI tidak bisa mengizinkan dirinya sendiri. |
| Jangan menempelkan identitas pasien (nama, No RM, NIK, BPJS) ke percakapan AI atau ke Kotak Konsultasi. | UU 27/2022 (PDP). Kotak Konsultasi menolak teks seperti itu. |
| Jangan menghentikan aplikasi yang sedang Anda coba hanya karena AI memintanya tanpa alasan. AI juga tidak menghentikannya sendiri. | Menutup aplikasi bisa menyentuh database. |

## Memperbarui MCP

1. Tutup jendela broker bila sedang terbuka.
2. `git -C C:\MCPVB6 pull`
3. Klik 2x **`pasang.cmd`** (atau jalankan `pasang_broker.ps1` sebagai Administrator). Daftar folder project dan setelan lama dipertahankan.
4. Nyalakan broker dari Start Menu, lalu sambungkan ulang MCP di harness bila perlu (Claude Code: `/mcp` → `vb6-mcp` → *Reconnect*). Pastikan `health_check` menunjukkan `kode_terbaru = true`.

## Paket offline & cara manual (PowerShell, opsional)

- **Membuat folder `paket_offline\`** (untuk PC RS tanpa internet, dijalankan di PC yang terhubung internet):
  ```powershell
  powershell -ExecutionPolicy Bypass -File C:\MCPVB6\buat_paket_offline.ps1
  ```
  Salin `C:\MCPVB6` beserta folder `paket_offline\` ke flashdisk; di PC tujuan cukup klik 2x `pasang.cmd`.
- **Atur folder lewat PowerShell Admin** (alternatif dari Start Menu **Atur Folder Project (MCP)**):
  ```powershell
  powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1 -HanyaFolder -TambahFolderProject "D:\Project Baru"
  powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1 -HanyaFolder -HapusFolderProject "D:\Project Lama"
  ```
  *(Akar drive `D:\`, folder Windows, Program Files, dan folder repo `C:\MCPVB6` ditolak otomatis.)*

## Masalah yang sering muncul

| Gejala | Penyebab & langkah |
|---|---|
| "Broker belum menyala" | Nyalakan dari Start Menu → **Broker VB6 (MCP)** → Yes. |
| `kode_terbaru = false` | Kode MCP berubah sesudah broker dipasang. Tutup broker, lalu klik 2x `pasang.cmd` (atau jalankan `pasang_broker.ps1` sebagai Admin). |
| "Jalur di luar folder project terdaftar" | Folder belum didaftarkan. Klik Start Menu → **Atur Folder Project (MCP)**, atau minta AI mengajukan lewat `request_project_folder`. |
| Jendela broker menulis "BROKER MENOLAK MENYALA: kode di Program Files tidak cocok dengan manifest" | Ada file di Program Files yang berubah. Jalankan ulang `pasang.cmd` / `pasang_broker.ps1` sebagai Admin. |
| Tool MCP tidak muncul di harness | Jalankan ulang `pasang.cmd` (otomatis mendaftarkan Claude Code & Antigravity). Di Claude Code setelah pembaruan: `/mcp` → *Reconnect*. |
| AI ditolak mengendalikan IDE ("diminimize") | Pulihkan jendela VB6 dari taskbar. MCP tidak memulihkannya sendiri. |
| "IDE punya perubahan belum disimpan" | Simpan atau batalkan perubahan Anda di IDE dulu, lalu minta AI melanjutkan. |
| Dialog SourceSafe muncul saat project dibuka | Normal. AI menjawab Cancel/No; Anda juga boleh menutupnya. |

Rincian teknis: [`README.md`](../README.md). Pagar keamanan lengkap: [`docs/SPESIFIKASI_MCP.md`](SPESIFIKASI_MCP.md) §8. Umpan balik & perbaikan bug MCP tim: [`docs/ALUR_UMPAN_BALIK_TIM.md`](ALUR_UMPAN_BALIK_TIM.md) (log terstruktur ada di `%LOCALAPPDATA%\vb6-mcp\tool_log.jsonl`). Riwayat: [`docs/RIWAYAT_PERKEMBANGAN.md`](RIWAYAT_PERKEMBANGAN.md).
