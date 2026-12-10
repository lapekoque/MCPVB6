"""Uji broker MODE PAKAI (sisa no 2, lanjutan 28).

A (tanpa Admin):  python uji_mode_pakai.py
   manifest mendeteksi file berubah/hilang/bertambah; folder Windows bukan dari variabel lingkungan.
B (--terpasang): sesudah PENGGUNA menjalankan pasang_broker.ps1 (Admin) dan menyalakan broker dari
   Start Menu. Membuktikan: broker mode pakai + admin + kode sama dengan repo, manifest cocok, dan
   pengguna biasa (AI) TIDAK bisa mengubah kode/config/Python terpasang.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")
from vb6_mcp.core import konfigurasi, manifest  # noqa: E402

hasil = []


def cek(nama, syarat, info=""):
    hasil.append(bool(syarat))
    print(("LULUS " if syarat else "GAGAL ") + nama + (f"  [{info}]" if info else ""))


def bagian_a():
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / "app"
        shutil.copytree(r"C:\MCPVB6\src", app / "src", ignore=shutil.ignore_patterns("__pycache__"))
        n = manifest.buat(app)
        cek("A1 manifest dibuat + cocok", n > 20 and manifest.periksa(app) == [], f"{n} file")
        (app / "src" / "vb6_mcp" / "__pycache__").mkdir(exist_ok=True)
        (app / "src" / "vb6_mcp" / "__pycache__" / "x.pyc").write_bytes(b"x")
        cek("A2 __pycache__ diabaikan", manifest.periksa(app) == [])
        sasaran = app / "src" / "vb6_mcp" / "core" / "jendela.py"
        sasaran.write_bytes(sasaran.read_bytes() + b"\n# sisipan\n")
        (app / "src" / "sitecustomize.py").write_text("print('x')")
        (app / "src" / "vb6_mcp" / "core" / "dialog.py").unlink()
        m = manifest.periksa(app)
        cek("A3 berubah/bertambah/hilang terdeteksi",
            any(x.startswith("berubah: src/vb6_mcp/core/jendela.py") for x in m)
            and any(x.startswith("bertambah: src/sitecustomize.py") for x in m)
            and any(x.startswith("hilang: src/vb6_mcp/core/dialog.py") for x in m), m)
        (app / "manifest.json").unlink()
        cek("A4 tanpa manifest -> masalah", manifest.periksa(app) == ["manifest.json tidak ada"])

    pf = konfigurasi.folder_khusus(0x26)
    cek("A5 Program Files dari Windows", pf.name.lower() == "program files" and pf.exists(), pf)
    lama = os.environ.get("LOCALAPPDATA")
    kode = ("import sys; sys.path.insert(0, r'C:\\MCPVB6\\src'); from vb6_mcp.core import pipa; "
            "print(pipa.FOLDER_DATA_PENGGUNA)")
    env = dict(os.environ, LOCALAPPDATA=r"C:\Windows\Temp\pembelok")
    keluar = subprocess.run([sys.executable, "-c", kode], env=env, capture_output=True, text=True).stdout.strip()
    cek("A6 LOCALAPPDATA dibelokkan -> tetap folder asli", keluar.lower() == (Path(lama) / "vb6-mcp").as_posix().lower()
        .replace("/", "\\"), keluar)
    cek("A7 repo = mode kembangkan", konfigurasi.MODE == "kembangkan")


def bagian_b():
    from vb6_mcp.tools import health, inspeksi
    tujuan = konfigurasi.folder_khusus(0x26) / "vb6-mcp-bundle"
    cek("B1 terpasang", health.broker_terpasang())
    b = health.health_check()["broker"]
    cek("B2 broker menyala mode pakai", b.get("status") == "menyala" and b.get("mode") == "pakai", b.get("mode"))
    cek("B3 broker admin", b.get("elevasi_dicek_mcp") == "admin", b.get("elevasi_dicek_mcp"))
    cek("B4 kode terpasang = repo", b.get("kode_terbaru") is True)
    cek("B5 manifest cocok", manifest.periksa(tujuan / "app") == [])
    for nama, jalur in (("kode", tujuan / "app" / "src" / "vb6_mcp" / "core" / "jendela.py"),
                        ("config", tujuan / "config.json"),
                        ("python", tujuan / "python" / "Lib" / "os.py")):
        try:
            with open(jalur, "ab"):
                pass
            bisa = True
        except PermissionError:
            bisa = False
        cek(f"B6 AI tidak bisa menulis {nama} terpasang", not bisa)
    try:
        (tujuan / "app" / "src" / "sitecustomize.py").write_text("x")
        bisa = True
    except PermissionError:
        bisa = False
    cek("B7 AI tidak bisa menambah file di app", not bisa)
    r = inspeksi.vb6_windows()
    cek("B8 operasi broker jalan (vb6_windows)", r["ok"], len(r["hasil"]["ide"]) if r["ok"] else r["galat"])
    pintas = Path(os.environ["ProgramData"]) / r"Microsoft\Windows\Start Menu\Programs\Broker VB6 (MCP).lnk"
    cek("B9 shortcut Start Menu + RunAs", pintas.is_file() and pintas.read_bytes()[0x15] & 0x20, pintas)


if __name__ == "__main__":
    bagian_a()
    if "--terpasang" in sys.argv:
        bagian_b()
    print(f"\n{sum(hasil)}/{len(hasil)} lulus")
