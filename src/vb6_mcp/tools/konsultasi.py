"""Tool Kotak Konsultasi (12-12-2026): AI bertanya ke programmer lewat jendela milik broker Admin.

Tool tidak menunggu lebih dari ±9 dtk (C8). Bila belum dijawab, AI melanjutkan pekerjaan lain lalu memanggil
consult_status(id). Jawaban dicatat broker ke KONSULTASI.md project (bukan oleh AI).
Dipanggil dari: server.py.
"""

import time

from vb6_mcp.core.kotak_konsultasi import tampak_identitas_pasien
from vb6_mcp.tools.inspeksi import minta_broker

TUNGGU_DETIK = 9.0


def _ringkas(s):
    hasil = {"id": s["id"], "status": s["status"], "berkas_catatan": s.get("berkas_catatan")}
    if s["status"] == "menunggu":
        hasil["posisi_antrean"] = s.get("posisi_antrean")
        hasil["pesan"] = ("Pertanyaan tampil di Kotak Konsultasi di layar programmer (tidak kedaluwarsa). "
                          "Lanjutkan pekerjaan lain yang tidak bergantung pada jawabannya, lalu panggil "
                          "consult_status(id). Jangan mengajukan pertanyaan yang sama lagi.")
    elif s["status"] == "dijawab":
        hasil["jawaban"] = s.get("jawaban")
        hasil["pesan"] = "Jawaban dari programmer (lewat jendela broker); sudah dicatat di berkas_catatan."
    if (s.get("jawaban") or {}).get("hanya_uji"):
        hasil["hanya_uji"] = True
        hasil["pesan"] = ("Programmer mencentang 'hanya uji': jawaban ini BUKAN keputusan project. Jangan dipakai "
                          "sebagai dasar kerja; pertanyaannya masih terbuka.")
    elif s["status"] == "nanti":
        hasil["pesan"] = ("Programmer menunda pertanyaan ini (Nanti). Jangan menebak jawabannya; tanyakan lagi "
                          "nanti atau lewat percakapan.")
        if s.get("jawaban", {}).get("catatan"):
            hasil["catatan_programmer"] = s["jawaban"]["catatan"]
    return hasil


def consult_status(id_k, batas_detik=TUNGGU_DETIK):
    """Keadaan pertanyaan; menunggu paling lama `batas_detik` selama masih 'menunggu'."""
    batas = time.monotonic() + batas_detik
    while True:
        r = minta_broker("status_konsultasi", {"id": str(id_k)})
        if not r["ok"]:
            return r
        s = r["hasil"]
        if s["status"] != "menunggu" or time.monotonic() >= batas:
            return {"ok": True, "hasil": _ringkas(s)}
        time.sleep(0.5)


def ask_programmer(path, pertanyaan, pilihan=None, saran=None, dari="AI", batas_detik=TUNGGU_DETIK):
    """Ajukan pertanyaan ke programmer lewat Kotak Konsultasi broker."""
    pilihan = [str(p) for p in (pilihan or [])]
    if tampak_identitas_pasien(" ".join([str(pertanyaan), *pilihan])):  # ditolak sebelum keluar dari proses ini
        return {"ok": False, "galat": "Pertanyaan/pilihan tampak memuat identitas pasien (NIK/No RM/BPJS/angka "
                                      "panjang). Konsultasi hanya untuk keputusan teknis; hapus data itu."}
    r = minta_broker("tanya_programmer", {"path": str(path), "pertanyaan": str(pertanyaan), "pilihan": pilihan,
                                          "saran": saran, "dari": str(dari)})
    if not r["ok"]:
        return r
    return consult_status(r["hasil"]["id"], batas_detik)
