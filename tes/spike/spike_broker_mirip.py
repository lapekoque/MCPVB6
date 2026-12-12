"""SPIKE ke-9 (lanjutan 36): meniru keadaan thread broker.
Temuan: Shift+F7 pesan gagal hanya LEWAT BROKER dan setelah IDE diam ±5 dtk (spike ke-8/8b tanpa broker: 4/4).
Dugaan: thread utama broker pernah memakai UI Automation (menu cadangan -> COM STA + jendela tersembunyi) dan di
sela permintaan tidak memompa pesan; sesudah 5 dtk Windows menganggapnya "macet" (hung), lalu AttachThreadInput /
SetKeyboardState ke VB6 tidak berlaku. Jeda 5 dtk sebelum setiap Shift+F7, 4 kali per cara:

 W1 kirim_tombol lengkap (kursor bayangan + jaga_fokus), thread ini BELUM memakai UIA   -> diharapkan 4/4
 -- lalu thread ini memakai UIA (seperti menu_ide di broker) --
 W2 kirim dari thread yang sudah memakai UIA                                              -> diharapkan GAGAL
 W3 sama, tetapi antrean pesan thread ini dipompa dulu (PeekMessage) sebelum mengirim      -> calon perbaikan a
 W4 sama, tetapi pengiriman dijalankan di THREAD BARU (tanpa jendela, tidak pernah macet)  -> calon perbaikan b

DIJALANKAN PENGGUNA di PowerShell Admin:
    C:\\MCPVB6\\.venv\\Scripts\\python.exe -W ignore C:\\MCPVB6\\tes\\spike\\spike_broker_mirip.py
Syarat: IDE ProyekTes design. Terminal Claude (non-Admin) dibawa ke depan oleh spike. Jangan sentuh mouse/keyboard
±2 menit. Hasil: tes\\spike\\hasil_broker_mirip.json.
"""
import ctypes
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")
sys.path.insert(0, str(Path(__file__).parent))
import win32gui  # noqa: E402

from spike_jeda import cari_jendela_biasa  # noqa: E402
from vb6_mcp.core import interaksi  # noqa: E402

HASIL = Path(__file__).with_name("hasil_broker_mirip.json")
ULANG = 4
JEDA = 5.0
EXE = r"C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE"


def pompa_pesan():
    import ctypes.wintypes as w
    pesan = w.MSG()
    while ctypes.windll.user32.PeekMessageW(ctypes.byref(pesan), None, 0, 0, 1):  # PM_REMOVE
        ctypes.windll.user32.TranslateMessage(ctypes.byref(pesan))
        ctypes.windll.user32.DispatchMessageW(ctypes.byref(pesan))


def di_thread_baru(fungsi):
    hasil = {}

    def jalan():
        try:
            hasil["nilai"] = fungsi()
        except Exception as g:
            hasil["galat"] = repr(g)
    t = threading.Thread(target=jalan)
    t.start()
    t.join(10)
    if "galat" in hasil:
        raise RuntimeError(hasil["galat"])
    return hasil.get("nilai")


def main():
    biasa = cari_jendela_biasa()
    if not biasa:
        return {"berhenti": "jendela konsol non-Admin tidak ditemukan"}
    ide = []

    def periksa(h, _):
        if win32gui.GetClassName(h) == "wndclass_desked_gsk" and win32gui.GetWindowText(h).startswith("ProyekTes"):
            ide.append(h)
        return True
    win32gui.EnumWindows(periksa, None)
    if not ide or "[design]" not in win32gui.GetWindowText(ide[0]):
        return {"berhenti": "IDE ProyekTes tidak ditemukan / tidak design"}
    h = ide[0]
    win32gui.SetForegroundWindow(biasa)
    time.sleep(0.5)
    pengguna = win32gui.GetForegroundWindow()
    judul = lambda: win32gui.GetWindowText(h)  # noqa: E731

    def tunggu(akhir, batas=2.0):
        a = time.monotonic()
        while time.monotonic() - a < batas:
            if judul().endswith(akhir):
                return True
            time.sleep(0.05)
        return False

    kirim = lambda t: interaksi.kirim_tombol(h, EXE, {}, t)  # noqa: E731
    laporan = {"pengguna": win32gui.GetWindowText(pengguna)[:40], "jeda_detik": JEDA, "varian": {}}

    def ukur(nama, kirim_shift):
        berhasil, fokus_pindah = 0, 0
        for _ in range(ULANG):
            kirim("{F7}")
            tunggu("(Code)]")
            time.sleep(JEDA)
            kirim_shift()
            berhasil += tunggu("(Form)]")
            fokus_pindah += win32gui.GetForegroundWindow() != pengguna
        laporan["varian"][nama] = {"berhasil": berhasil, "dari": ULANG, "fokus_pindah": fokus_pindah}
        print(f"{nama}: Shift+F7 berhasil {berhasil}/{ULANG}, fokus pindah {fokus_pindah}x", flush=True)

    ukur("W1 kirim_tombol, thread belum UIA", lambda: kirim("+{F7}"))

    # thread ini memakai UIA, seperti menu_ide di broker (tanpa menjalankan perintah menu apa pun)
    from pywinauto import Application
    Application(backend="uia").connect(handle=h).window(handle=h).wrapper_object().children()
    laporan["uia_dipakai"] = True

    ukur("W2 thread sudah UIA", lambda: kirim("+{F7}"))
    ukur("W3 thread UIA + pompa pesan dulu", lambda: (pompa_pesan(), kirim("+{F7}")))
    ukur("W4 thread UIA, kirim di thread baru", lambda: di_thread_baru(lambda: kirim("+{F7}")))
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
