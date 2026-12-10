"""Tool inspeksi jendela VB6 (spesifikasi §6 P1 no. 2). Hanya membaca.

Pekerjaan dikerjakan broker Admin, karena IDE VB6 berjalan sebagai Admin (C9).
Dipanggil dari: server.py.
"""

import time

from vb6_mcp.core.pipa import GagalBroker, panggil_broker

SARAN_BROKER = "Nyalakan broker: klik kanan C:\\MCPVB6\\mulai_broker.cmd -> Run as administrator."


def minta_broker(operasi, argumen=None):
    """Memanggil broker; galat diubah jadi jawaban yang mudah dibaca, bukan exception."""
    try:
        hasil, _pid = panggil_broker(operasi, argumen)
        return {"ok": True, "hasil": hasil}
    except GagalBroker as galat:
        pesan = str(galat)
        if "belum menyala" in pesan:
            pesan += " " + SARAN_BROKER
        jawaban = {"ok": False, "galat": pesan}
        if galat.jawaban.get("menunggu_izin"):  # C5: kotak izin broker sedang tampil
            jawaban.update(menunggu_izin=True, id=galat.jawaban.get("id"), detail=galat.jawaban.get("detail", {}))
        return jawaban


def vb6_windows(termasuk_tersembunyi=False):
    """Daftar jendela VB6 + status IDE (design/run/break) dan nama project."""
    jawaban = minta_broker("daftar_jendela", {"termasuk_tersembunyi": termasuk_tersembunyi})
    if jawaban["ok"]:
        jendela = jawaban["hasil"]
        ide = [j for j in jendela if "ide" in j]
        jawaban["hasil"] = {
            "ide": [{"hwnd": j["hwnd"], "pid": j["pid"], **j["ide"]} for j in ide],
            "jendela": jendela,
        }
    return jawaban


def click(hwnd, x=None, y=None, fisik=False):
    """Klik kontrol VB6 lewat broker (pagar C5/C7 di broker; izin C5 hanya dari kotak izin broker)."""
    return minta_broker("klik", {"hwnd": int(hwnd), "x": x, "y": y, "fisik": bool(fisik)})


def set_text(hwnd, teks):
    """Isi TextBox/Edit/ComboBox VB6 lewat broker."""
    return minta_broker("isi_teks", {"hwnd": int(hwnd), "teks": str(teks)})


def keys(hwnd, tombol, cara="pesan"):
    """Kirim tombol keyboard ke jendela VB6 lewat broker. cara "pesan" (keyboard sendiri MCP, tanpa fokus)
    atau "fisik" (cadangan, C7). Pagar C5 di broker."""
    return minta_broker("kirim_tombol", {"hwnd": int(hwnd), "tombol": str(tombol), "cara": str(cara)})


def menu_ide(hwnd_ide, menu):
    """Perintah menu IDE (mis. ["File", "Open Project"]) lewat UI Automation; fokus pengguna dikembalikan."""
    return minta_broker("menu_ide", {"hwnd": int(hwnd_ide), "menu": [str(m) for m in menu]})


def dialogs():
    """Dialog VB6 yang sedang terbuka: judul, jenis, pesan, tombol, isian (password tidak dibaca)."""
    return minta_broker("daftar_dialog")


def dialog_respond(hwnd, tombol):
    """Menekan tombol pada dialog VB6 lewat broker (pagar C5 untuk jawaban setuju)."""
    return minta_broker("jawab_dialog", {"hwnd": int(hwnd), "tombol": str(tombol)})


TUNGGU_IZIN_DETIK = 9.0   # C8 (keputusan no 4): tool tidak menunggu kotak izin lebih lama dari ini


def tunggu_izin(jawaban, batas_detik=TUNGGU_IZIN_DETIK):
    """Bila broker sedang menampilkan kotak izin C5 (`menunggu_izin`), tunggu jawaban pengguna paling lama
    `batas_detik`. Hasil: jawaban aksi (bila diizinkan & dijalankan), penolakan, atau masih menunggu + id."""
    if not jawaban.get("menunggu_izin"):
        return jawaban
    return permission_status(jawaban["id"], batas_detik)


def permission_status(id_izin, batas_detik=TUNGGU_IZIN_DETIK):
    """Tanya broker keadaan kotak izin `id_izin`, menunggu paling lama `batas_detik` selama masih terbuka."""
    batas = time.monotonic() + batas_detik
    while True:
        r = minta_broker("status_izin", {"id": str(id_izin)})
        if not r["ok"]:
            return r
        s = r["hasil"]
        if s["status"] != "menunggu" or time.monotonic() >= batas:
            break
        time.sleep(0.5)
    if s["status"] == "menunggu":
        return {"ok": False, "menunggu_izin": True, "id": s["id"], "sisa_detik": s.get("sisa_detik"),
                "galat": "Kotak izin masih terbuka di layar pengguna. Panggil permission_status(id) lagi; "
                         "jangan mengulang aksinya."}
    if s["status"] in ("dijalankan", "gagal_dijalankan"):
        aksi = dict(s["aksi"])
        aksi.update(disetujui_pengguna=True, waktu_jawab_detik=s.get("waktu_jawab_detik"))
        return aksi
    return {"ok": False, "disetujui_pengguna": False, "status_izin": s["status"],
            "waktu_jawab_detik": s.get("waktu_jawab_detik"),
            "galat": f"Aksi data TIDAK dilakukan: {s.get('alasan', s['status'])}."}


def capture_window(hwnd, samarkan="isian"):
    """Screenshot jendela VB6 lewat broker; hasilnya file PNG + info (ukuran, area disamarkan)."""
    return minta_broker("tangkap_jendela", {"hwnd": int(hwnd), "samarkan": str(samarkan)})


def inspect_window(hwnd, kedalaman_maks=3):
    """Daftar kontrol di bawah satu jendela VB6 (kelas, id, teks, rect, terlihat, aktif)."""
    return minta_broker("inspeksi_jendela", {"hwnd": int(hwnd), "kedalaman_maks": int(kedalaman_maks)})
