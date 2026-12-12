# Alur Umpan Balik & Perbaikan Tim (`gap-mcp`)

> Setiap kendala nyata yang ditemui programmer tim RS saat memakai MCP-VB6 dicatat, diperbaiki di branch, dikunci dengan uji regresi, lalu diajukan lewat Pull Request ke repo `MCPVB6` — sehingga MCP makin matang dari waktu ke waktu dan seluruh tim langsung mendapatkannya.

## Ruang Lingkup (Aktif Sekarang vs Fase 2)
- **Aktif sekarang:** perbaikan dan peningkatan pada **MCP-VB6 sendiri** (`gap-mcp`), termasuk pemasang, tool, dialog/kontrol IDE, dan dokumen panduan.
- **Ditunda (Fase 2):** siklus belajar otomatis untuk bug di aplikasi VB6 SIMRS (`bug-aplikasi`, database pusat, VM sandbox, runner otomatis) — lihat [`docs/RANCANGAN_FASE2_SIKLUS_BELAJAR.md`](RANCANGAN_FASE2_SIKLUS_BELAJAR.md).

## Langkah Kerja Saat Menemui Masalah MCP

1. **Catat gejala & ambil log terstruktur (`§14`):**
   - Setiap panggilan tool MCP otomatis dicatat ke `%LOCALAPPDATA%\vb6-mcp\tool_log.jsonl` (durasi, hasil, nama file/form, dan pesan error yang sudah disaring dari pola identitas pasien).
   - Periksa baris yang berstatus `gagal` atau terlalu lambat. **Pastikan tidak ada data pasien** sebelum dibagikan.
2. **Buat branch baru di `C:\MCPVB6` (jangan langsung di `main`):**
   ```powershell
   git -C C:\MCPVB6 checkout -b fix/nama-masalah-singkat
   ```
3. **Perbaiki minimal & kunci dengan uji regresi:**
   - Perbaiki penyebab utamanya saja (hindari refactor yang tidak perlu).
   - Tambahkan minimal **1 kasus uji** di `tes\skrip\` supaya kendala yang sama tidak terulang lagi.
   - Jalankan skrip uji yang relevan (`uji_log_tool.py`, `uji_mcp.py`, `uji_kotak_folder.py`, dll.) dan pastikan semua lulus.
4. **Perbarui catatan project & buka Pull Request:**
   - Tambah entri di `docs/RIWAYAT_PERKEMBANGAN.md` dan perbarui `CLAUDE.md` (STATUS TERAKHIR).
   - Push branch ke GitHub dan buka **Pull Request** ke `main` (template `.github/PULL_REQUEST_TEMPLATE.md` terisi otomatis).
   - *(Disarankan mengaktifkan Branch Protection pada `main` di GitHub Settings agar semua perubahan masuk lewat review PR.)*
5. **Sinkronisasi ke seluruh tim RS:**
   - Setelah PR di-merge, anggota tim lain cukup menjalankan:
     ```powershell
     git -C C:\MCPVB6 pull
     ```
   - Bila ada perubahan kode broker (`src/vb6_mcp/core/` atau `broker/`), `health_check` akan melaporkan `kode_terbaru = false` → tutup broker lalu klik 2x `pasang.cmd`.
