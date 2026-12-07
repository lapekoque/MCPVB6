"""Uji P2-5: muat ulang project di IDE setelah MCP menulis (VB6 sungguhan + broker).

Syarat: broker menyala; ProyekTes.vbp terbuka di VB6 dalam keadaan design, TANPA perubahan
belum disimpan; pengguna tidak memakai mouse/keyboard selama uji (C7).
Alur: baca FormTes.frm -> edit kode (reload otomatis) -> F5 -> klik Tes -> judul form harus memakai
kode BARU -> Alt+F4 -> rollback (reload otomatis) -> file = isi git (hash sama).

Mode --kotor (uji keadaan "belum disimpan", butuh pengguna mengetik 1 huruf di jendela kode IDE
ProyekTes lebih dulu): vb6_reload_project harus menekan Cancel pada "Save changes" dan melapor;
file tidak diubah.
"""
import asyncio, hashlib, json, subprocess, sys, time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PYTHON = r"C:\MCPVB6\.venv\Scripts\python.exe"
PROYEK = Path(r"C:\MCPVB6\tes\proyek_vb6")
FORM = PROYEK / "FormTes.frm"
LAMA = '"MCP Form Tes - diklik: "'
BARU = '"MCP Form Tes - diklik P2-5: "'
gagal = []


def cek(nama, kondisi, info=""):
    print(("LULUS " if kondisi else "GAGAL ") + nama, info if not kondisi else "", flush=True)
    if not kondisi:
        gagal.append(nama)


def hash_git():
    isi = subprocess.run(["git", "-C", r"C:\MCPVB6", "show", "HEAD:tes/proyek_vb6/FormTes.frm"],
                         capture_output=True).stdout
    return hashlib.sha256(isi).hexdigest()


async def uji(kotor):
    param = StdioServerParameters(command=PYTHON, args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()

            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)

            async def ide_tes():
                w = (await t("vb6_windows"))["hasil"]
                return next(i for i in w["ide"] if i["project"] == "ProyekTes"), w

            ide, _ = await ide_tes()
            print("0 IDE ProyekTes:", ide, flush=True)

            if kotor:
                awal = hashlib.sha256(FORM.read_bytes()).hexdigest()
                mulai = time.monotonic()
                r = await t("vb6_reload_project", path=str(FORM))
                print("   hasil:", json.dumps(r, ensure_ascii=False)[:900], flush=True)
                h = r["hasil"][0] if r.get("hasil") else {}
                cek("K1 IDE kotor: tidak dimuat ulang, Cancel ditekan, dilaporkan",
                    r["ok"] is False and h.get("dimuat_ulang") is False and "BELUM DISIMPAN" in h.get("alasan", ""), r)
                d = await t("dialogs"); cek("K2 tidak ada dialog tertinggal", d.get("hasil") == [], d)
                cek("K3 file tidak berubah", hashlib.sha256(FORM.read_bytes()).hexdigest() == awal)
                print(f"   durasi {time.monotonic() - mulai:.1f} dtk")
                return

            cek("1 FormTes.frm = isi git sebelum uji", hashlib.sha256(FORM.read_bytes()).hexdigest() == hash_git())
            await t("vb6_read_file", path=str(FORM))
            mulai = time.monotonic()
            r = await t("vb6_edit_file", path=str(FORM), old_string=LAMA, new_string=BARU)
            durasi = time.monotonic() - mulai
            proj = r.get("hasil", {}).get("ide", {}).get("project", [{}])
            cek("2 edit + IDE dimuat ulang otomatis", r["ok"] and proj[0].get("dimuat_ulang") is True, r)
            print(f"   durasi edit+muat ulang {durasi:.1f} dtk; ide:", json.dumps(r.get("hasil", {}).get("ide"),
                                                                          ensure_ascii=False)[:500], flush=True)
            cek("3 durasi <= 15 dtk (C8)", durasi <= 15, durasi)
            ide, _ = await ide_tes()
            cek("4 IDE tetap design tanpa dialog", ide["status"] == "design" and (await t("dialogs"))["hasil"] == [], ide)

            time.sleep(2.5)  # C7
            r = await t("keys", hwnd=ide["hwnd"], keys="{F5}")
            cek("5 F5", r["ok"], r)
            form = None
            for _ in range(20):
                time.sleep(0.5)
                w = (await t("vb6_windows"))["hasil"]
                form = next((j for j in w["jendela"] if j["teks"].startswith("MCP Form Tes") and j["terlihat"]), None)
                if form:
                    break
            cek("6 form tampil", form is not None)
            if form:
                kontrol = (await t("inspect_window", hwnd=form["hwnd"]))["hasil"]["kontrol"]
                tombol = next(k for k in kontrol if k["teks"] == "&Tes")
                r = await t("click", hwnd=tombol["hwnd"])
                time.sleep(0.5)
                w = (await t("vb6_windows"))["hasil"]
                judul = next(j["teks"] for j in w["jendela"] if j["hwnd"] == form["hwnd"])
                cek("7 F5 memakai kode BARU (judul 'diklik P2-5')", "diklik P2-5" in judul, judul)
                time.sleep(2.5)  # C7
                r = await t("keys", hwnd=form["hwnd"], keys="%{F4}")
                cek("8 form ditutup (Alt+F4)", r["ok"], r)
                for _ in range(20):
                    time.sleep(0.5)
                    ide, _ = await ide_tes()
                    if ide["status"] == "design":
                        break
                cek("9 IDE kembali design", ide["status"] == "design", ide)

            time.sleep(2.5)  # C7
            r = await t("vb6_rollback", path=str(FORM))
            proj = r.get("hasil", {}).get("ide", {}).get("project", [{}])
            cek("10 rollback + IDE dimuat ulang", r["ok"] and proj[0].get("dimuat_ulang") is True, r)
            cek("11 FormTes.frm kembali = isi git", hashlib.sha256(FORM.read_bytes()).hexdigest() == hash_git())
            ide, _ = await ide_tes()
            cek("12 IDE design tanpa dialog", ide["status"] == "design" and (await t("dialogs"))["hasil"] == [], ide)


def main():
    kotor = "--kotor" in sys.argv
    try:
        asyncio.run(uji(kotor))
    finally:
        if not kotor and hashlib.sha256(FORM.read_bytes()).hexdigest() != hash_git():
            subprocess.run(["git", "-C", r"C:\MCPVB6", "checkout", "--", "tes/proyek_vb6/FormTes.frm"])
            print("PERINGATAN: FormTes.frm dipulihkan dengan git; IDE perlu dimuat ulang (vb6_reload_project).")
    print("\nSEMUA LULUS" if not gagal else f"\nGAGAL: {gagal}")


if __name__ == "__main__":
    main()
