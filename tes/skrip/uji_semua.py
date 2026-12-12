"""Runner regresi tunggal non-Admin (tanpa VB6) untuk memverifikasi MCP-VB6 secara cepat.

Dipakai oleh AI/agen/reviewer/programmer untuk membuktikan sendiri kondisi aktual repo:
  .venv\\Scripts\\python.exe tes\\skrip\\uji_semua.py
  .venv\\Scripts\\python.exe tes\\skrip\\uji_semua.py --terpasang   (cek juga broker terpasang di Program Files)
"""

import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKRIP_DIR = Path(__file__).resolve().parent
PYTHON = REPO / ".venv" / "Scripts" / "python.exe"

SKRIP_NON_ADMIN = (
    "uji_mcp.py",
    "uji_mode_pakai.py",
    "uji_folder_config.py",
    "uji_kotak_folder.py",
    "uji_kotak_izin.py",
    "uji_konsultasi.py",
    "uji_log_tool.py",
    "uji_keyboard_pesan.py",
    "uji_navigasi.py",
    "uji_p2no1.py",
    "uji_p2no2.py",
    "uji_p2no3.py",
    "uji_p2no4.py",
    "uji_p2no7.py",
    "uji_p3.py",
)

SKRIP_TERPASANG = (
    ("uji_mode_pakai.py", ["--terpasang"]),
    ("uji_folder_config.py", ["--terpasang"]),
)


def _ringkas_baris_akhir(stdout):
    baris = [b.strip() for b in stdout.splitlines() if b.strip()]
    return baris[-1] if baris else "(tanpa output)"


def jalankan_satu(nama, argumen=()):
    mulai = time.monotonic()
    py = str(PYTHON) if PYTHON.is_file() else sys.executable
    cmd = [py, str(SKRIP_DIR / nama), *argumen]
    proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True, timeout=60)
    durasi = time.monotonic() - mulai

    baris_gagal = [b for b in proc.stdout.splitlines() if b.strip().startswith("GAGAL ")]
    ok = proc.returncode == 0 and not baris_gagal
    if nama == "uji_mcp.py" and "isError: False" not in proc.stdout:
        ok = False

    label = nama + (" " + " ".join(argumen) if argumen else "")
    ringkas = _ringkas_baris_akhir(proc.stdout)
    return ok, label, durasi, ringkas, proc.stdout, proc.stderr, proc.returncode


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    terpasang = "--terpasang" in argv

    daftar = [(nama, ()) for nama in SKRIP_NON_ADMIN]
    if terpasang:
        daftar.extend(SKRIP_TERPASANG)

    print("=" * 72)
    print(f" Menjalankan {len(daftar)} rangkaian uji MCP-VB6" + (" (+ --terpasang)" if terpasang else ""))
    print("=" * 72)

    gagal = []
    mulai_total = time.monotonic()
    for nama, arg in daftar:
        ok, label, durasi, ringkas, out, err, rc = jalankan_satu(nama, arg)
        status = "LULUS" if ok else "GAGAL"
        print(f"{status:5}  {label:<36}  {durasi:5.2f}s  | {ringkas}", flush=True)
        if not ok:
            gagal.append((label, rc, out, err))

    total_durasi = time.monotonic() - mulai_total
    lulus = len(daftar) - len(gagal)
    print("=" * 72)
    print(f"Ringkasan: {lulus}/{len(daftar)} skrip LULUS dalam {total_durasi:.1f} detik.")

    if gagal:
        print("\nDetail kegagalan:")
        for label, rc, out, err in gagal:
            print(f"\n--- {label} (exit={rc}) ---")
            potong = "\n".join((out or "").splitlines()[-25:])
            if potong:
                print(potong)
            if err:
                print("[stderr]", "\n".join(err.splitlines()[-10:]))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
