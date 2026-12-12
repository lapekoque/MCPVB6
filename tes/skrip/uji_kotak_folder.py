"""Uji jendela daftar folder project, reload dinamis penjaga, daftar harness, & skrip pemasang.

Tanpa Admin, tanpa layar (kotak_folder.TAMPILKAN = False), memakai config sementara.
Pemakaian:
  .venv\\Scripts\\python.exe tes\\skrip\\uji_kotak_folder.py
"""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")

from vb6_mcp import server  # noqa: E402
from vb6_mcp.core import konfigurasi, kotak_folder, penjaga  # noqa: E402
from vb6_mcp.tools import daftar_harness  # noqa: E402

REPO = Path(r"C:\MCPVB6")
hasil = []


def cek(nama, syarat, info=""):
    hasil.append(bool(syarat))
    print(("LULUS " if syarat else "GAGAL ") + nama + (f"  [{info}]" if info != "" else ""), flush=True)


def jalankan():
    nama_tool = {t.name for t in server.server._tool_manager.list_tools()}
    cek("A0 tool request_project_folder & project_folder_status terdaftar (27 tool)",
        {"request_project_folder", "project_folder_status"} <= nama_tool and len(nama_tool) == 27,
        len(nama_tool))
    kotak_folder.TAMPILKAN = False
    asli_config = konfigurasi.FILE_CONFIG_TERPASANG

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        cfg = tmp_path / "program_files_fake" / "config.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text(
            json.dumps({
                "vb6": {"exe_path": r"C:\VB6.EXE"},
                "folder_repo": str(REPO),
                "folder_project": [],
                "safety_guardrails": {"db_target_declared": "uji"},
            }),
            encoding="utf-8",
        )

        proyek_igd = tmp_path / "Aplikasi IGD"
        proyek_igd.mkdir()
        (proyek_igd / "PrjIGD.vbp").write_text('Type=Exe\nName="PrjIGD"\n', encoding="utf-8")
        (proyek_igd / "frmIGD.frm").write_text("VERSION 5.00\r\n", encoding="utf-8")

        proyek_lab = tmp_path / "Aplikasi Laborat"
        proyek_lab.mkdir()
        (proyek_lab / "Sub").mkdir()
        (proyek_lab / "Sub" / "PrjLaborat.vbp").write_text('Type=Exe\nName="PrjLaborat"\n', encoding="utf-8")
        (proyek_lab / "frmLab.frm").write_text("VERSION 5.00\r\n", encoding="utf-8")

        konfigurasi.FILE_CONFIG_TERPASANG = cfg
        penjaga.muat_ulang_folder_terdaftar(paksa=True)
        try:
            # A1: validasi kandidat & scan .vbp
            nyata, vbp = kotak_folder.periksa_folder_kandidat(proyek_igd)
            cek("A1a scan .vbp tingkat atas", nyata == proyek_igd.resolve() and vbp == ["PrjIGD.vbp"], vbp)
            nyata_lab, vbp_lab = kotak_folder.periksa_folder_kandidat(proyek_lab)
            cek("A1b scan .vbp subfolder", vbp_lab == [r"Sub\PrjLaborat.vbp"], vbp_lab)

            ditolak = []
            for buruk in (
                str(tmp_path / "tidak_ada"),
                r"\\server\share",
                "D:\\",
                r"C:\Windows\System32",
                r"C:\Program Files\vb6-mcp-bundle",
                str(REPO),
                str(REPO / "tes"),
            ):
                try:
                    kotak_folder.periksa_folder_kandidat(buruk)
                except ValueError:
                    ditolak.append(buruk)
            cek("A2 tolak folder tidak ada/UNC/akar/sistem/repo MCP", len(ditolak) == 7, ditolak)

            # A3: antrean + batas 1,5 dtk + Tolak
            r1 = kotak_folder.minta_daftar(proyek_igd, "Pindah ke proyek IGD", "Uji")
            id1 = r1.get("id")
            cek("A3 minta_daftar masuk antrean", not r1["sudah_terdaftar"] and bool(id1), r1)

            galat_cepat = kotak_folder._putuskan(id1, True)
            cek("A4 klik izinkan < 1,5 dtk ditolak", bool(galat_cepat), galat_cepat)

            galat_tolak = kotak_folder._putuskan(id1, False)
            st1 = kotak_folder.ambil(id1)
            cek("A5 Tolak tidak mengubah config", galat_tolak is None and st1["status"] == "ditolak"
                and json.loads(cfg.read_text(encoding="utf-8"))["folder_project"] == [], st1)

            # A6: Izinkan -> tulis config, pertahankan db_target_declared, penjaga langsung aktif!
            try:
                penjaga.periksa_jalur(proyek_igd / "frmIGD.frm")
                sempat_lolos = True
            except penjaga.JalurDitolak:
                sempat_lolos = False
            cek("A6 sebelum izin: penjaga menolak file proyek_igd", not sempat_lolos)

            r2 = kotak_folder.minta_daftar(proyek_igd, "Uji izinkan", "Uji")
            id2 = r2["id"]
            with kotak_folder._kunci:
                kotak_folder._semua[id2]["tampil_sejak"] = time.monotonic() - 2.0
            galat_ok = kotak_folder._putuskan(id2, True)
            isi_cfg = json.loads(cfg.read_text(encoding="utf-8"))
            lolos_langsung = penjaga.periksa_jalur(proyek_igd / "frmIGD.frm")
            cek("A7 setelah Izinkan: config terisi, nilai lama terjaga, penjaga langsung aktif tanpa restart",
                galat_ok is None
                and isi_cfg["safety_guardrails"]["db_target_declared"] == "uji"
                and str(proyek_igd.resolve()) in isi_cfg["folder_project"]
                and lolos_langsung == (proyek_igd / "frmIGD.frm").resolve(),
                isi_cfg)

            # A8: minta ulang folder yang sudah tercakup -> sudah_terdaftar
            r3 = kotak_folder.minta_daftar(proyek_igd, "Minta ulang", "Uji")
            cek("A8 folder sudah terdaftar tidak membuka antrean lagi", r3.get("sudah_terdaftar") is True, r3)

            # A9: pindah ke Laborat lalu hapus IGD -> dinamis!
            kotak_folder.tambah_folder(proyek_lab)
            cek("A9a Laborat langsung bisa diakses",
                penjaga.periksa_jalur(proyek_lab / "frmLab.frm") == (proyek_lab / "frmLab.frm").resolve())
            kotak_folder.hapus_folder(proyek_igd)
            try:
                penjaga.periksa_jalur(proyek_igd / "frmIGD.frm")
                masih_bisa = True
            except penjaga.JalurDitolak:
                masih_bisa = False
            cek("A9b setelah hapus_folder IGD langsung ditolak kembali", not masih_bisa)

            try:
                kotak_folder.hapus_folder(REPO / "tes" / "proyek_vb6")
                hapus_uji = True
            except ValueError:
                hapus_uji = False
            cek("A9c folder uji bawaan tidak bisa dihapus", not hapus_uji)
        finally:
            konfigurasi.FILE_CONFIG_TERPASANG = asli_config
            penjaga.muat_ulang_folder_terdaftar(paksa=True)

        # A10: daftar_harness Antigravity (buat baru + gabung + backup .bak + UTF-8 tanpa BOM)
        agy_cfg = tmp_path / "antigravity" / "mcp_config.json"
        agy_cfg.parent.mkdir()
        agy_cfg.write_text(
            json.dumps({"mcpServers": {"lain": {"command": "node", "args": ["x.js"]}}}),
            encoding="utf-8",
        )
        res_agy = daftar_harness.daftarkan_antigravity(REPO, agy_cfg)
        bita = agy_cfg.read_bytes()
        isi_agy = json.loads(bita.decode("utf-8"))
        cek("A10 daftar_harness Antigravity gabung server lama + .bak + UTF-8 tanpa BOM",
            res_agy["status"] == "terdaftar"
            and Path(res_agy["backup"]).is_file()
            and not bita.startswith(b"\xef\xbb\xbf")
            and "lain" in isi_agy["mcpServers"]
            and isi_agy["mcpServers"]["vb6-mcp"]["command"].endswith(r".venv\Scripts\python.exe"),
            isi_agy)

    # A11: cek sintaks PowerShell 5.1 & 100% ASCII untuk semua .ps1
    for nama_ps in ("pasang.ps1", "pasang_broker.ps1", "buat_paket_offline.ps1"):
        jalur_ps = REPO / nama_ps
        non_ascii = sum(1 for b in jalur_ps.read_bytes() if b > 127)
        ps_cek = subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
                f"$e=$null;$t=$null;[void][System.Management.Automation.Language.Parser]::ParseFile('{jalur_ps}',[ref]$t,[ref]$e);exit $e.Count",
            ],
            capture_output=True, text=True,
        )
        cek(f"A11 {nama_ps} valid PS 5.1 & ASCII", ps_cek.returncode == 0 and non_ascii == 0,
            f"err={ps_cek.returncode}, non_ascii={non_ascii}")

    # A12: pasang.ps1 -CekSaja -TanpaJeda
    cek_saja = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(REPO / "pasang.ps1"),
         "-CekSaja", "-TanpaJeda"],
        capture_output=True, text=True,
    )
    cek("A12 pasang.ps1 -CekSaja -TanpaJeda lulus & mendeteksi Python 3.12 + .venv",
        cek_saja.returncode == 0
        and "[OK] Ditemukan:" in cek_saja.stdout
        and "[OK] .venv siap" in cek_saja.stdout,
        (cek_saja.returncode, cek_saja.stdout))


if __name__ == "__main__":
    jalankan()
    print(f"\n{sum(hasil)}/{len(hasil)} lulus")
    if sum(hasil) != len(hasil):
        raise SystemExit(1)
