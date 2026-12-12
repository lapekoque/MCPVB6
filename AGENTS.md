# Petunjuk untuk AI/agen mana pun (MCP-VB6)

Aturan project ini hanya ditulis di satu tempat. Sebelum bekerja atau menilai repo ini, baca berurutan:

1. `CLAUDE.md`, terutama bagian **STATUS TERAKHIR**, **Jebakan**, dan **Keputusan pengguna**. Isinya berlaku untuk semua AI, model, dan harness, bukan hanya Claude.
2. `docs/BUKTI_UJI_DAN_CAKUPAN.md`: matriks fitur & pengamanan yang **sudah terbukti**, keputusan yang sengaja tidak dibuat/ditunda, serta batasan terbuka.
3. `docs/RIWAYAT_PERKEMBANGAN.md`: bagian *Cara melanjutkan*, lalu entri teratas.

Untuk memverifikasi sendiri kondisi aktual repo sebelum memberi penilaian, jalankan:

```powershell
.venv\Scripts\python.exe tes\skrip\uji_semua.py
```

Isi file ini tidak boleh berbeda dari `CLAUDE.md`. Bila ada aturan baru, tulis di `CLAUDE.md`, bukan di sini.
