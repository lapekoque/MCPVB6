"""Buka jendela desain (View Object) sebuah form di IDE VB6 lewat tool MCP (broker), agar pengguna
bisa melihat desain setelah IDE dimuat ulang (muat ulang menutup jendela desainer).

Pakai:  python buka_desainer.py <NamaProject> <NamaForm>
Cara: keys ke pohon Project Explorer: {HOME}, {VK_MULTIPLY} (buka semua cabang), ketik nama form
(pencarian ketik TreeView), Shift+F7. Lalu screenshot IDE (capture_window) sebagai bukti.
Hanya keyboard ke IDE design (C7: jeda >= 1,8 dtk antar aksi fisik; dicoba ulang bila pengguna aktif).
"""
import sys, time

sys.path.insert(0, r"C:\MCPVB6\src")
from vb6_mcp.tools import inspeksi  # noqa: E402


def keys(hwnd, tombol):
    for _ in range(5):
        time.sleep(2.0)  # C7
        r = inspeksi.keys(hwnd, tombol)
        if r["ok"]:
            return
        print("   ditolak:", r["galat"])
    raise SystemExit(f"keys {tombol} gagal")


def main(nama_project, nama_form):
    ide = next(i for i in inspeksi.vb6_windows(True)["hasil"]["ide"] if i["project"] == nama_project)
    if ide["status"] != "design" or ide.get("diminimize"):
        raise SystemExit(f"IDE {nama_project} harus design dan tidak diminimize: {ide}")
    kontrol = inspeksi.inspect_window(ide["hwnd"], 3)["hasil"]["kontrol"]
    proj = next(k for k in kontrol if k["kelas"] == "PROJECT")
    pohon = next(k for k in kontrol if k["kelas"] == "SysTreeView32" and k.get("induk") == proj["hwnd"])
    keys(pohon["hwnd"], "{HOME}{VK_MULTIPLY}")
    keys(pohon["hwnd"], nama_form)
    keys(pohon["hwnd"], "+{F7}")
    time.sleep(1.5)
    judul = [j["teks"] for j in inspeksi.vb6_windows(True)["hasil"]["jendela"]]
    kontrol = inspeksi.inspect_window(ide["hwnd"], 2)["hasil"]["kontrol"]
    desainer = [k["teks"] for k in kontrol if f"{nama_form} (Form)".lower() in k["teks"].lower()]
    print("jendela desainer:", desainer or "TIDAK DITEMUKAN")
    print("dialog:", inspeksi.dialogs()["hasil"])
    cap = inspeksi.capture_window(ide["hwnd"], "tidak")
    print("screenshot:", cap.get("hasil", {}).get("file") if cap["ok"] else cap["galat"])
    _ = judul


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
