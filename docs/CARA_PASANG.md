# Cara Pasang & Pakai MCP-VB6 (untuk tim RS)

> Untuk programmer tim RS yang ingin dibantu AI (Claude Code, dll.) saat mengerjakan project **Visual Basic 6**.
> Repo **private**: minta penanggung jawab repo mengundang akun GitHub Anda sebagai *collaborator*.
> Waktu pasang pertama ±15 menit. Semua perintah dijalankan di komputer Anda sendiri.

## Yang dibutuhkan

| Kebutuhan | Keterangan |
|---|---|
| Windows 10/11 | Akun Anda boleh naik Admin (UAC). |
| VB6 | Di `C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE`, dijalankan sebagai Admin seperti biasa. |
| Git for Windows | Untuk mengambil repo. |
| Python **3.12** (64-bit) | `winget install Python.Python.3.12`, atau unduh dari python.org. Versi lain boleh terpasang berdampingan. |
| Harness AI | Claude Code (disarankan), atau harness lain yang mendukung MCP. |
| Akses repo | Undangan *collaborator* ke `github.com/lapekoque/MCPVB6` sudah diterima, dan Git sudah login ke GitHub. |

## Pasang (sekali)

1. **Ambil repo ke `C:\MCPVB6`.** Folder ini wajib persis di sini:
   ```
   git clone https://github.com/lapekoque/MCPVB6.git C:\MCPVB6
   ```
2. **Buat lingkungan Python** (PowerShell biasa):
   ```
   py -3.12 -m venv C:\MCPVB6\.venv
   C:\MCPVB6\.venv\Scripts\python.exe -m pip install -r C:\MCPVB6\requirements.txt
   ```
3. **Pasang broker sekaligus daftarkan folder project VB6 Anda.** Buka **PowerShell sebagai Administrator** (klik kanan → *Run as administrator*), lalu jalankan:
   ```
   powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1 -TambahFolderProject "D:\Folder\Project VB6 Anda"
   ```
   - Bila foldernya lebih dari satu, pisahkan dengan koma: `-TambahFolderProject "D:\A","D:\B"`.
   - Hasilnya: folder `C:\Program Files\vb6-mcp-bundle\` dan shortcut Start Menu **Broker VB6 (MCP)**.
   - MCP **hanya** mau membaca, mengubah, dan meng-compile file di folder yang terdaftar. Daftar ini disimpan di Program Files, jadi hanya Anda (Admin) yang bisa mengubahnya, AI tidak bisa.
4. **Daftarkan MCP ke harness AI.**
   - **Claude Code**, agar aktif di semua folder (termasuk folder project VB6 Anda):
     ```
     claude mcp add --scope user vb6-mcp -- C:\MCPVB6\.venv\Scripts\python.exe C:\MCPVB6\jalankan_mcp.py
     ```
     Bila Claude Code dibuka di `C:\MCPVB6`, `.mcp.json` di repo sudah otomatis mendaftarkannya.
   - **Harness lain** (Cline, Cursor, Antigravity, dll.): tambahkan di pengaturan MCP harness itu:
     ```json
     { "mcpServers": { "vb6-mcp": { "command": "C:\\MCPVB6\\.venv\\Scripts\\python.exe",
                                    "args": ["C:\\MCPVB6\\jalankan_mcp.py"] } } }
     ```
5. **Periksa.** Nyalakan broker (lihat *Pakai sehari-hari* no. 1). Lalu di harness minta AI: *"jalankan health_check"*. Hasil yang benar:
   - `broker.mode = pakai`, `broker.elevasi_dicek_mcp = admin`, `broker.kode_terbaru = true`;
   - `konfigurasi.folder_project_terdaftar` memuat folder project Anda;
   - `peringatan` tidak menyebut "Belum ada folder project".

## Pakai sehari-hari

1. Start Menu → **Broker VB6 (MCP)** → **Yes** di UAC. Biarkan jendela broker terbuka; broker mati sendiri setelah menganggur 2 jam.
2. Buka project VB6 di IDE seperti biasa, lalu minta AI bekerja, mis. *"tambahkan kolom X di form Y"*.
3. AI membaca dan mengubah file **lewat tool MCP**, membuka ulang project di IDE, membuka jendela desain agar Anda bisa melihatnya, lalu meng-compile ke `C:\MCPVB6\uji\` (bukan ke folder project Anda).
4. Obrolan dan diskusi tetap lewat percakapan di harness. Bila AI butuh Anda **mengerjakan atau memastikan sesuatu** yang tidak bisa ia lakukan, jendela **Konsultasi AI** muncul di pojok kanan bawah (taskbar berkedip, fokus Anda tidak dipindah). Jawab di sana. Centang **"hanya uji"** bila jawaban Anda bukan keputusan sungguhan.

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

## Mengubah daftar folder project

PowerShell **Administrator**. Tambah `-HanyaFolder` bila hanya daftar folder yang diubah, karena jauh lebih cepat:
```
powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1 -HanyaFolder -TambahFolderProject "D:\Project Baru"
powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1 -HanyaFolder -HapusFolderProject "D:\Project Lama"
```
Sesudahnya: tutup dan nyalakan ulang broker, lalu sambungkan ulang MCP di harness (Claude Code: `/mcp` → vb6-mcp → *Reconnect*). Akar drive (`D:\`), folder Windows, dan Program Files ditolak.

## Memperbarui MCP

1. Tutup broker.
2. `git -C C:\MCPVB6 pull`
3. Bila ada pembaruan paket: `C:\MCPVB6\.venv\Scripts\python.exe -m pip install -r C:\MCPVB6\requirements.txt`
4. PowerShell Administrator: `powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1`. Daftar folder dan setelan lama dipertahankan.
5. Nyalakan broker, lalu sambungkan ulang MCP di harness. Pastikan `health_check` menunjukkan `kode_terbaru = true`.

## Masalah yang sering muncul

| Gejala | Penyebab & langkah |
|---|---|
| "Broker belum menyala" | Nyalakan dari Start Menu → Broker VB6 (MCP) → Yes. |
| `kode_terbaru = false` | Kode MCP berubah sesudah broker dipasang. Jalankan ulang langkah *Memperbarui MCP* no. 4. |
| "Jalur di luar folder project terdaftar" | Folder project belum didaftarkan. Lihat *Mengubah daftar folder project*. |
| Jendela broker menulis "BROKER MENOLAK MENYALA: kode di Program Files tidak cocok dengan manifest" | Ada file di Program Files yang berubah. Pasang ulang `pasang_broker.ps1`. |
| Tool MCP tidak muncul di harness | Claude Code: jalankan `claude mcp list`. Bila `vb6-mcp` tidak ada, ulangi langkah pasang no. 4. Sesudah pembaruan, jalankan `/mcp` → *Reconnect*. |
| AI ditolak mengendalikan IDE ("diminimize") | Pulihkan jendela VB6 dari taskbar. MCP tidak memulihkannya sendiri. |
| "IDE punya perubahan belum disimpan" | Simpan atau batalkan perubahan Anda di IDE dulu, lalu minta AI melanjutkan. |
| Dialog SourceSafe muncul saat project dibuka | Normal. AI menjawab Cancel/No; Anda juga boleh menutupnya. |

Rincian teknis: `README.md`. Pagar keamanan lengkap: `docs/SPESIFIKASI_MCP.md` §8. Riwayat: `docs/RIWAYAT_PERKEMBANGAN.md`.
