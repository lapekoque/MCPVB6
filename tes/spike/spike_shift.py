"""SPIKE ke-7 (lanjutan 35): Shift+F7 sebagai pesan kadang tidak berpengaruh (uji nyata B1: 4/6 berhasil).
Membandingkan cara, memakai kode core/interaksi.py dari repo, masing-masing 8 kali (F7 -> kode, lalu Shift+F7 ->
desain), saat jendela pengguna (PowerShell Admin ini) di depan.

 V1 seperti broker sekarang (kursor bayangan + tanpa sinkron)
 V2 tanpa kursor bayangan, tanpa sinkron
 V3 tanpa kursor bayangan, DENGAN sinkron (WM_NULL bolak-balik sebelum status Shift dipulihkan)
 V4 kursor bayangan + sinkron (calon cara baru)

DIJALANKAN PENGGUNA di PowerShell Admin:
    C:\\MCPVB6\\.venv\\Scripts\\python.exe -W ignore C:\\MCPVB6\\tes\\spike\\spike_shift.py
Syarat: IDE ProyekTes terbuka, design. Jangan sentuh mouse/keyboard ±60 dtk. Hasil: tes\\spike\\hasil_shift.json.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")
import win32gui  # noqa: E402

from vb6_mcp.core import interaksi, kursor_bayangan  # noqa: E402

HASIL = Path(__file__).with_name("hasil_shift.json")
ULANG = 8


def main():
    ide = []

    def periksa(h, _):
        if win32gui.GetClassName(h) == "wndclass_desked_gsk" and win32gui.GetWindowText(h).startswith("ProyekTes"):
            ide.append(h)
        return True
    win32gui.EnumWindows(periksa, None)
    if not ide or "[design]" not in win32gui.GetWindowText(ide[0]):
        return {"berhenti": "IDE ProyekTes tidak ditemukan / tidak design"}
    h = ide[0]
    pengguna = win32gui.GetForegroundWindow()
    judul = lambda: win32gui.GetWindowText(h)  # noqa: E731

    def tunggu(akhir, batas=2.0):
        a = time.monotonic()
        while time.monotonic() - a < batas:
            if judul().endswith(akhir):
                return True
            time.sleep(0.05)
        return False

    def kirim(tombol, bayangan):
        if bayangan:
            kursor_bayangan.tunjuk_kontrol(h, tombol)
        interaksi._kirim_rencana(h, interaksi.rencana_pesan(tombol))

    laporan = {"pengguna": win32gui.GetWindowText(pengguna)[:40], "varian": {}}
    for nama, bayangan, sinkron in (("V1 bayangan, tanpa sinkron", True, False),
                                    ("V2 tanpa bayangan, tanpa sinkron", False, False),
                                    ("V3 tanpa bayangan, sinkron", False, True),
                                    ("V4 bayangan, sinkron", True, True)):
        interaksi.SINKRON_PENGUBAH = sinkron
        berhasil, fokus_pindah = 0, 0
        for _ in range(ULANG):
            kirim("{F7}", bayangan)
            tunggu("(Code)]")
            time.sleep(0.3)
            kirim("+{F7}", bayangan)
            berhasil += tunggu("(Form)]")
            fokus_pindah += win32gui.GetForegroundWindow() != pengguna
        laporan["varian"][nama] = {"berhasil": berhasil, "dari": ULANG, "fokus_pindah": fokus_pindah}
        print(f"{nama}: Shift+F7 berhasil {berhasil}/{ULANG}, fokus pindah {fokus_pindah}x", flush=True)
    return laporan


if __name__ == "__main__":
    try:
        laporan = main()
    except Exception as galat:
        import traceback
        laporan = {"galat": traceback.format_exc()[-1500:]}
        print(laporan["galat"])
    HASIL.write_text(json.dumps(laporan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nHasil ditulis ke {HASIL}")
