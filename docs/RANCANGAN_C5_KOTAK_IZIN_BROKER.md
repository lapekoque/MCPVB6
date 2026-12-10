# Rancangan: kotak izin C5 dari broker (tidak bergantung harness)

> **Status: DISETUJUI 10-12-2026 ("1 ya 2 60 3 ya 4 ya"), dikerjakan & lulus (lanjutan 30).** Disusun 07-12-2026 (lanjutan 21). Keputusan: (1) hanya kotak broker; (2) 60 dtk; (3) jawaban < 1,5 dtk ditolak; (4) **berubah dari draf**: tool TIDAK memblokir — menunggu ≤9 dtk lalu `permission_status(id)` (C8 tetap). Tambahan saat dikerjakan: broker membuang `izin_pengguna` dari pemanggil (token sesi bisa dibaca proses pengguna, jadi izin palsu lewat pipa dulu mungkin); `keys`/klik fisik ditolak selama kotak terbuka; izin yang tidak dipakai 60 dtk kedaluwarsa.

## 1. Masalah

Persetujuan C5 saat ini memakai dialog MCP (*elicitation*) yang ditampilkan harness.

| Temuan | Bukti |
|---|---|
| Ekstensi Claude Code untuk VS Code/Antigravity mengaku mendukung dialog, tetapi menolaknya otomatis tanpa menampilkannya | uji lanjutan 10–11; laporan publik anthropics/claude-code #98978, #103296, #112463 |
| Claude Code terminal menampilkan dialog dengan benar | uji lanjutan 12 |
| Banyak harness lain belum mendukung dialog MCP sama sekali | dokumentasi MCP; sila2-mcp #4 |
| **Celah:** Claude Code punya *hook* `Elicitation` yang bisa menjawab dialog atas nama pengguna. Hook dipasang lewat `.claude/settings*.json`, file yang bisa diubah AI di harness | dokumentasi hooks Claude Code |

Akibatnya: (a) aksi data hanya bisa disetujui di sebagian harness; (b) persetujuan lewat harness secara teori bisa dipalsukan lewat hook tanpa pengguna tahu.

## 2. Usulan

Broker (Admin) menampilkan **kotak izin Windows sendiri** di layar pengguna. Dialog harness tidak dipakai lagi untuk C5.

```
 AI ─► vb6-mcp (biasa) ─► broker (Admin) ─► kotak izin di layar pengguna
                                              ┌──────────────────────────────────┐
                                              │ vb6-mcp: izin aksi data          │
                                              │ AI mau menekan "Simpan" di form  │
                                              │ "MCP Form Tes" (aplikasi berjalan)│
                                              │ Database dinyatakan: uji         │
                                              │                                  │
                                              │ [ Tolak ]   [ Izinkan ]          │
                                              │ otomatis ditolak dalam 60 dtk    │
                                              └──────────────────────────────────┘
```

- **Tidak bisa ditekan AI:** kotak dimiliki proses Admin. Windows (UIPI) memblokir proses biasa (harness, PowerShell AI, hook) mengirim klik/tombol ke jendela proses Admin. Tool MCP `click`/`keys` juga hanya menyasar jendela VB6.
- **Tombol bawaan = Tolak**; Enter tidak langsung mengizinkan.
- **Batas waktu** (usulan 60 detik): tidak dijawab → ditolak.
- **Tampil di depan** (*topmost*) dan berbunyi, karena letaknya di luar jendela percakapan.
- Jawaban dan waktu jawab dicatat di jurnal broker (tanpa isi teks kontrol, C6).
- Model tidak pernah memegang izin: izin lahir di broker, langsung dipakai di broker.

## 3. Pilihan yang perlu diputuskan

| No | Keputusan | Pilihan | Saran |
|---|---|---|---|
| 1 | Sumber persetujuan | a. kotak broker saja · b. kotak broker, dialog harness tidak dipakai lagi · c. keduanya harus setuju | **a** (sama dengan b; satu sumber yang tidak bisa dipalsukan) |
| 2 | Batas waktu | 30 / 60 / 120 detik | **60** |
| 3 | Tolak jawaban terlalu cepat (< 1,5 dtk) di kotak broker | ya / tidak | **ya** (tanda dijawab bukan manusia) |
| 4 | Tool MCP tetap menunggu (memblokir) selama kotak terbuka, melebihi target 15 dtk C8 | ya (kecuali tertulis untuk C5) / tidak | **ya** |

## 4. Dampak

- `server.py`: `dengan_izin_pengguna` tidak lagi memakai `ctx.elicit`; broker yang bertanya.
- `broker/server_broker.py` + modul baru kotak izin (Win32 `MessageBox`/jendela sendiri dari proses broker).
- Spesifikasi §8 C5 dan tabel keputusan di `CLAUDE.md` diperbarui.
- Uji: tolak, izinkan, batas waktu, upaya klik dari proses biasa (harus gagal), di Antigravity **dan** terminal.

## 5. Sementara (sudah dikerjakan, lanjutan 21)

MCP mengukur waktu jawab dialog harness. Jawaban selain setuju yang datang < 1,5 detik dilaporkan sebagai "harness menolak otomatis", bukan "pengguna menolak". Perilaku aman tidak berubah: aksi tetap ditolak.
