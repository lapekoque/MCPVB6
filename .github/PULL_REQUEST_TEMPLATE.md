## Jenis Perubahan
- [ ] Perbaikan bug MCP / pengalaman tim (`gap-mcp`)
- [ ] Penambahan kemampuan / tool MCP
- [ ] Pembaruan pemasang (`pasang.cmd` / `pasang.ps1`) atau dokumentasi

## Masalah yang Dialami Tim
- **Gejala:** <!-- Jelaskan kendala nyata saat memakai MCP (tanpa data pasien) -->
- **Tool terkait:** <!-- mis. vb6_open_designer, click, vb6_make -->
- **Ringkasan log (`tool_log.jsonl`):** <!-- tempel entri relevan tanpa identitas pasien -->

## Penyebab & Ringkasan Perbaikan
- **Penyebab:**
- **Perbaikan minimal:**

## Checklist Sebelum Merge
- [ ] Dibuat di branch baru (bukan push langsung ke `main`)
- [ ] Tidak ada data pasien, `config.json`, token, atau password
- [ ] Menambahkan minimal 1 kasus uji di `tes/skrip/` agar masalah tidak kambuh
- [ ] Uji regresi terkait lulus
- [ ] `CLAUDE.md` (STATUS TERAKHIR) & `docs/RIWAYAT_PERKEMBANGAN.md` diperbarui
