"""Uji tulis pertama di SystemAdministration (10-12-2026, disetujui pengguna: frmKonfigurasiPaket).

Lewat server MCP sungguhan (stdio) + broker + IDE SystemAdministration (design, tidak diminimize).
Alur: read -> edit (sisip 1 baris komentar sesudah 'Attribute VB_Exposed = False', IDE dibuka ulang)
-> vb6_make ke C:\\MCPVB6\\uji\\<nama_vbp>\\ -> (bila berhasil) vb6_rollback (IDE dibuka ulang)
-> hash file = sebelum uji, .vbp tidak berubah.
Isi kode TIDAK dicetak (bisa memuat string koneksi/sandi); hanya status, angka, nama.
"""
import asyncio, hashlib, json, time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PYTHON = r"C:\MCPVB6\.venv\Scripts\python.exe"
AKAR = Path(r"D:\RunningSource\Aplikasi System Administration")
FORM = AKAR / "frmKonfigurasiPaket.frm"
VBP = next(iter(sorted(AKAR.glob("*.vbp"))), AKAR / "PrjSysAdmin.vbp")
JANGKAR = "Attribute VB_Exposed = False\n"
KOMENTAR = "' uji MCP 10-12-2026 (komentar, aman dihapus)\n"
gagal = []


def cek(nama, kondisi, info=""):
    print(("LULUS " if kondisi else "GAGAL ") + nama, info if not kondisi else "", flush=True)
    if not kondisi:
        gagal.append(nama)


def h(jalur):
    return hashlib.sha256(jalur.read_bytes()).hexdigest()


def ringkas_ide(ide):
    if not isinstance(ide, dict):
        return ide
    return [{k: p.get(k) for k in ("project", "dimuat_ulang", "alasan", "dialog_sourcesafe_ditangani",
                                     "dialog_dibatalkan", "dialog")} for p in ide.get("project", [])] or ide


async def uji():
    param = StdioServerParameters(command=PYTHON, args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()

            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)

            hash_form, hash_vbp = h(FORM), h(VBP)
            print(f"      hash awal form {hash_form[:12]}, vbp {hash_vbp[:12]}")

            r = await t("vb6_read_file", path=str(FORM), limit=1)
            cek("1 vb6_read_file (isi tidak dicetak)", r["ok"], r.get("galat"))

            mulai = time.monotonic()
            r = await t("vb6_edit_file", path=str(FORM), old_string=JANGKAR, new_string=JANGKAR + KOMENTAR)
            hasil = r.get("hasil", {})
            print(f"      edit {time.monotonic() - mulai:.1f} dtk; baris {hasil.get('baris')}; backup {hasil.get('backup')}")
            print("      ide:", json.dumps(ringkas_ide(hasil.get("ide")), ensure_ascii=False)[:700])
            cek("2 edit tertulis (1 baris sisip, backup ada)", r["ok"] and (AKAR / hasil["backup"]).is_file(), r.get("galat"))
            proj = (hasil.get("ide") or {}).get("project", [{}])
            cek("3 IDE SystemAdministration dibuka ulang otomatis", proj and proj[0].get("dimuat_ulang") is True,
                ringkas_ide(hasil.get("ide")))

            mulai = time.monotonic()
            r = await t("vb6_make", path=str(VBP))
            while (r.get("hasil") or {}).get("status") in ("berjalan", "menunggu_dialog"):
                if r["hasil"]["status"] == "menunggu_dialog":
                    print("      dialog compile:", r["hasil"].get("dialog"))
                    r = await t("vb6_make_status", id=r["hasil"]["id"], stop=True)
                    break
                print(f"      compile berjalan ... {r['hasil'].get('durasi_detik')} dtk", flush=True)
                r = await t("vb6_make_status", id=r["hasil"]["id"])
            m = r.get("hasil", {})
            print(f"      compile: {m.get('status')} {time.monotonic() - mulai:.1f} dtk, kode {m.get('kode_keluar')}, "
                  f"exe {m.get('exe')}")
            print(f"      galat: {m.get('galat')[:10] if m.get('galat') else m.get('galat')}; log lain: {m.get('log_lain')}")
            print(f"      file berubah saat compile: {m.get('file_berubah_saat_compile')}; sourcesafe: "
                  f"{m.get('dialog_sourcesafe_ditangani')}; galat tool: {r.get('galat')}")
            if m.get("rollback_otomatis"):
                print("      rollback otomatis:", json.dumps(m["rollback_otomatis"], ensure_ascii=False)[:600])
                print("      ide:", json.dumps(m.get("ide"), ensure_ascii=False)[:500])
            cek("4 compile berhasil", m.get("status") == "berhasil", m.get("status"))

            if m.get("status") == "berhasil":
                r = await t("vb6_rollback", path=str(FORM))
                print("      rollback ide:", json.dumps(ringkas_ide((r.get("hasil") or {}).get("ide")), ensure_ascii=False)[:500])
                cek("5 vb6_rollback jalan", r["ok"], r.get("galat"))
                proj = ((r.get("hasil") or {}).get("ide") or {}).get("project", [{}])
                cek("6 IDE dibuka ulang sesudah rollback", proj and proj[0].get("dimuat_ulang") is True)

            cek("7 file form = sebelum uji (hash sama)", h(FORM) == hash_form)
            cek("8 .vbp tidak berubah", h(VBP) == hash_vbp)
            w = (await t("vb6_windows"))["hasil"]
            ide = next((i for i in w["ide"] if i["project"] == "SystemAdministration"), {})
            d = (await t("dialogs"))["hasil"]
            cek("9 IDE SystemAdministration design, tanpa dialog", ide.get("status") == "design" and d == [], (ide, d))
            cek("10 kunci dilepas", not (AKAR / ".mcp_vb6.lock").exists())


asyncio.run(uji())
print("\nSEMUA LULUS" if not gagal else f"\nGAGAL: {gagal}")
