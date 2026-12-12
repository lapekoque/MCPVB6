"""Uji log terstruktur tool MCP (§14), masking identitas pasien, .gitattributes, & dokumen umpan balik.

Tanpa Admin, tanpa mengubah %LOCALAPPDATA%\\vb6-mcp\\tool_log.jsonl sungguhan (memakai FILE_LOG sementara).
Pemakaian:
  .venv\\Scripts\\python.exe tes\\skrip\\uji_log_tool.py
"""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, r"C:\MCPVB6\src")

from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402
from vb6_mcp import server  # noqa: E402
from vb6_mcp.tools import log_tool  # noqa: E402
from vb6_mcp.tools.health import health_check  # noqa: E402

REPO = Path(r"C:\MCPVB6")
hasil = []


def cek(nama, syarat, info=""):
    hasil.append(bool(syarat))
    print(("LULUS " if syarat else "GAGAL ") + nama + (f"  [{info}]" if info != "" else ""), flush=True)


def jalankan():
    # A1: samarkan_teks
    t1 = log_tool.samarkan_teks("Gagal pasien NIK: 3201234567890123 No RM 123456 NoCM: 654321 No BPJS 0001234567890 hp 0812-3456-7890")
    cek("A1a samarkan NIK/No RM/NoCM/BPJS/telepon",
        all(x not in t1 for x in ("3201234567890123", "123456", "654321", "0001234567890", "0812-3456-7890")),
        t1)
    t2 = log_tool.samarkan_teks("Run-time error 91: Object variable not set di frmKonfigurasiPaket.frm")
    cek("A1b teks error VB6 biasa tidak rusak",
        "Run-time error 91" in t2 and "frmKonfigurasiPaket.frm" in t2, t2)

    asli_log = log_tool.FILE_LOG
    asli_maks = log_tool.UKURAN_MAKS_BYTE
    with tempfile.TemporaryDirectory() as tmp:
        tmp_log = Path(tmp) / "tool_log.jsonl"
        log_tool.FILE_LOG = tmp_log
        try:
            # A2: @log_tool.catat pada berbagai keluaran
            @log_tool.catat
            def dummy_ok(path: str, text: str = "rahasia_isi_textbox"):
                return {"ok": True, "hasil": {"status": "ok"}}

            @log_tool.catat
            def dummy_gagal(hwnd: int):
                return {"ok": False, "galat": "Gagal klik NIK 3201234567890123"}

            @log_tool.catat
            def dummy_gambar(hwnd: int):
                return [{"ok": True, "hasil": {"file": "x.png"}}, "img"]

            @log_tool.catat
            def dummy_izin(hwnd: int):
                return {"ok": False, "menunggu_izin": True, "id": "abc", "detail": {"form": "frmObat", "tombol": "Simpan"}}

            @log_tool.catat
            def dummy_error():
                raise RuntimeError("boom No RM: 987654")

            dummy_ok(r"D:\Rahasia\FormPasien.frm", text="RAHASIA_TEKS_KONTROL")
            dummy_gagal(1234)
            dummy_gambar(5678)
            dummy_izin(9999)
            try:
                dummy_error()
            except RuntimeError:
                pass

            baris = [json.loads(b) for b in tmp_log.read_text(encoding="utf-8").splitlines()]
            cek("A2 5 panggilan tercatat ke JSONL", len(baris) == 5, len(baris))
            cek("A2b hasil ok/gagal/ok/menunggu/gagal tepat",
                [b["hasil"] for b in baris] == ["ok", "gagal", "ok", "menunggu", "gagal"],
                [b["hasil"] for b in baris])
            cek("A2c pesan_error tersamarkan",
                "3201234567890123" not in baris[1].get("pesan_error", "")
                and "987654" not in baris[4].get("pesan_error", ""),
                (baris[1].get("pesan_error"), baris[4].get("pesan_error")))

            # A3: argumen sensitif tidak tercatat & path hanya basename
            isi_mentah = tmp_log.read_text(encoding="utf-8")
            cek("A3 argumen text tidak tercatat & path hanya basename",
                "RAHASIA_TEKS_KONTROL" not in isi_mentah
                and r"D:\Rahasia" not in isi_mentah
                and baris[0].get("konteks", {}).get("file") == "FormPasien.frm"
                and baris[3].get("konteks", {}).get("form") == "frmObat",
                baris[0])

            # A4: rotasi log
            log_tool.UKURAN_MAKS_BYTE = 120
            dummy_ok(r"D:\Rahasia\A.frm")
            dummy_ok(r"D:\Rahasia\B.frm")
            arsip = tmp_log.with_name("tool_log.1.jsonl")
            cek("A4 rotasi log membuat tool_log.1.jsonl", arsip.is_file() and tmp_log.is_file(),
                (arsip.exists(), tmp_log.exists()))
        finally:
            log_tool.FILE_LOG = asli_log
            log_tool.UKURAN_MAKS_BYTE = asli_maks

    # A5: FastMCP tetap membaca seluruh 27 tool + schema parameternya
    async def cek_mcp():
        param = StdioServerParameters(command=r"C:\MCPVB6\.venv\Scripts\python.exe", args=[r"C:\MCPVB6\jalankan_mcp.py"])
        async with stdio_client(param) as (baca, tulis):
            async with ClientSession(baca, tulis) as sesi:
                await sesi.initialize()
                alat = await sesi.list_tools()
                return {t.name: t for t in alat.tools}

    alat_map = asyncio.run(asyncio.wait_for(cek_mcp(), 15))
    cek("A5 FastMCP mengekspor 27 tool dengan parameter & deskripsi utuh",
        len(alat_map) == 27
        and "path" in alat_map["vb6_edit_file"].inputSchema.get("properties", {})
        and "old_string" in alat_map["vb6_edit_file"].inputSchema.get("properties", {})
        and bool(alat_map["click"].description),
        len(alat_map))

    # A6: keberadaan file komponen 2, 3, 4
    wajib = [
        REPO / ".gitattributes",
        REPO / ".github" / "PULL_REQUEST_TEMPLATE.md",
        REPO / "docs" / "ALUR_UMPAN_BALIK_TIM.md",
        REPO / "docs" / "RANCANGAN_FASE2_SIKLUS_BELAJAR.md",
    ]
    cek("A6 .gitattributes, template PR, & kedua dokumen ada dan tidak kosong",
        all(p.is_file() and p.stat().st_size > 100 for p in wajib), [p.name for p in wajib])

    # A7: sidik kode broker tidak berubah (bila broker menyala)
    hc = health_check()
    if hc["broker"].get("status") == "menyala":
        cek("A7 broker tetap kode_terbaru=True (core/ & broker/ tidak berubah)",
            hc["broker"].get("kode_terbaru") is True, hc["broker"])
    else:
        cek("A7 broker tidak menyala saat uji; kode_terbaru dilewati aman", True, hc["broker"].get("status"))


if __name__ == "__main__":
    jalankan()
    print(f"\n{sum(hasil)}/{len(hasil)} lulus")
    if sum(hasil) != len(hasil):
        raise SystemExit(1)
