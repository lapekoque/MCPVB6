"""Ukur keandalan Shift+F7 (pesan) LEWAT BROKER (lanjutan 36).

Syarat: broker kode_terbaru, IDE ProyekTes design, tidak diminimize. Jendela depan = jendela pengguna.
Setiap putaran: F7 (ke kode) lalu Shift+F7 (ke desain). Dicatat: berhasil, waktu sampai berubah, fokus pindah.
Pemakaian: python ukur_shift_f7.py [jumlah=12] [jeda_detik=0.5] [pemanasan]
  pemanasan (opsional): tombol yang dikirim lewat broker tepat sebelum Shift+F7, mis. {VK_SHIFT}
Temuan 12-12: jeda 0,5 -> 12/12; jeda 5 -> 0/4 (hanya lewat broker; spike ke-7/8/8b/9 tanpa broker selalu berhasil).
"""
import sys
import time

sys.path.insert(0, r"C:\MCPVB6\src")
import win32gui  # noqa: E402

from vb6_mcp.tools import inspeksi  # noqa: E402


def tunggu(syarat, batas=3.0):
    awal = time.monotonic()
    while time.monotonic() - awal < batas:
        if syarat():
            return round(time.monotonic() - awal, 2)
        time.sleep(0.05)
    return None


def main():
    jumlah = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    jeda = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    pemanasan = sys.argv[3] if len(sys.argv) > 3 else ""
    pengguna = win32gui.GetForegroundWindow()
    ide = [i for i in inspeksi.vb6_windows()["hasil"]["ide"] if i.get("project") == "ProyekTes"]
    if not ide or ide[0]["status"] != "design" or ide[0].get("diminimize"):
        print("IDE ProyekTes tidak design / diminimize:", ide)
        return
    hwnd = ide[0]["hwnd"]
    judul = lambda: win32gui.GetWindowText(hwnd)  # noqa: E731
    ok_shift = ok_f7 = fokus = 0
    for n in range(1, jumlah + 1):
        inspeksi.keys(hwnd, "{F7}")
        t7 = tunggu(lambda: judul().endswith("(Code)]"))
        ok_f7 += t7 is not None
        time.sleep(jeda)
        if pemanasan:
            inspeksi.keys(hwnd, pemanasan)
        j = inspeksi.keys(hwnd, "+{F7}")
        ts = tunggu(lambda: judul().endswith("(Form)]"))
        ok_shift += ts is not None
        pindah = win32gui.GetForegroundWindow() != pengguna
        fokus += pindah
        print(f"{n:2d}: F7 {t7}  Shift+F7 {ts}  fokus_pindah={pindah}  "
              f"hasil={ {k: v for k, v in (j.get('hasil') or {}).items() if k != 'tombol'} if j.get('ok') else j}",
              flush=True)
        time.sleep(jeda)
    print(f"\nShift+F7 {ok_shift}/{jumlah}  F7 {ok_f7}/{jumlah}  fokus pindah {fokus}")


if __name__ == "__main__":
    main()
