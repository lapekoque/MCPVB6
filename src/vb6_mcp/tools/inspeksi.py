"""Tool inspeksi jendela VB6 (spesifikasi §6 P1 no. 2). Hanya membaca.

Pekerjaan dikerjakan broker Admin, karena IDE VB6 berjalan sebagai Admin (C9).
Dipanggil dari: server.py.
"""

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
        return {"ok": False, "galat": pesan}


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
    """Klik kontrol VB6 lewat broker (pagar C5/C7 di broker)."""
    return minta_broker("klik", {"hwnd": int(hwnd), "x": x, "y": y, "fisik": bool(fisik)})


def set_text(hwnd, teks):
    """Isi TextBox/Edit/ComboBox VB6 lewat broker."""
    return minta_broker("isi_teks", {"hwnd": int(hwnd), "teks": str(teks)})


def keys(hwnd, tombol):
    """Kirim tombol keyboard ke jendela VB6 lewat broker (pagar C5/C7 di broker)."""
    return minta_broker("kirim_tombol", {"hwnd": int(hwnd), "tombol": str(tombol)})


def inspect_window(hwnd, kedalaman_maks=3):
    """Daftar kontrol di bawah satu jendela VB6 (kelas, id, teks, rect, terlihat, aktif)."""
    return minta_broker("inspeksi_jendela", {"hwnd": int(hwnd), "kedalaman_maks": int(kedalaman_maks)})
