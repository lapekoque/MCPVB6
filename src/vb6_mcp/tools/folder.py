"""Tool pendaftaran folder project VB6 lewat jendela milik broker Admin.

AI tidak bisa menyetujui folder sendiri: broker menampilkan jendela izin di layar programmer
atau programmer bisa membuka langsung Start Menu -> "Atur Folder Project (MCP)".
Tool tidak menunggu lebih dari ±9 dtk (C8); gunakan project_folder_status(id) bila masih menunggu.
Dipanggil dari: server.py.
"""

import time

from vb6_mcp.core import penjaga
from vb6_mcp.tools.inspeksi import minta_broker

TUNGGU_DETIK = 9.0


def _ringkas(s):
    hasil = {
        "id": s["id"],
        "status": s["status"],
        "folder": s.get("folder"),
        "vbp": s.get("vbp", []),
        "folder_terdaftar": s.get("folder_terdaftar", []),
    }
    if s["status"] == "menunggu":
        hasil["posisi_antrean"] = s.get("posisi_antrean")
        hasil["pesan"] = (
            "Jendela izin daftar folder project tampil di layar programmer (tanpa merebut fokus). "
            "Lanjutkan kerja lain atau panggil project_folder_status(id)."
        )
    elif s["status"] == "diizinkan":
        penjaga.muat_ulang_folder_terdaftar(paksa=True)
        hasil["folder_terdaftar"] = penjaga.folder_terdaftar()
        hasil["pesan"] = "Folder project diizinkan & langsung aktif (tanpa restart broker/Reconnect MCP)."
    elif s["status"] == "ditolak":
        hasil["pesan"] = "Permintaan pendaftaran folder ditolak programmer."
    return hasil


def project_folder_status(id_f, batas_detik=TUNGGU_DETIK):
    """Keadaan permintaan pendaftaran folder; menunggu paling lama `batas_detik` selama masih 'menunggu'."""
    batas = time.monotonic() + batas_detik
    while True:
        r = minta_broker("status_daftar_folder", {"id": str(id_f)})
        if not r["ok"]:
            return r
        s = r["hasil"]
        if s["status"] != "menunggu" or time.monotonic() >= batas:
            return {"ok": True, "hasil": _ringkas(s)}
        time.sleep(0.5)


def request_project_folder(path, reason="", asked_by="AI", batas_detik=TUNGGU_DETIK):
    """Ajukan pendaftaran folder project VB6 baru ke programmer lewat jendela broker Admin."""
    r = minta_broker(
        "minta_daftar_folder",
        {"path": str(path), "alasan": str(reason or ""), "dari": str(asked_by or "AI")},
    )
    if not r["ok"]:
        return r
    hasil = r["hasil"]
    if hasil.get("sudah_terdaftar"):
        penjaga.muat_ulang_folder_terdaftar(paksa=True)
        return {
            "ok": True,
            "hasil": {
                "status": "sudah_terdaftar",
                "folder": hasil["folder"],
                "vbp": hasil.get("vbp", []),
                "folder_terdaftar": penjaga.folder_terdaftar(),
                "pesan": "Folder project ini sudah terdaftar dan siap dipakai.",
            },
        }
    return project_folder_status(hasil["id"], batas_detik)
