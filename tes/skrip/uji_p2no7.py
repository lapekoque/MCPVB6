"""Uji P2-7: twips_to_pixel lewat server MCP sungguhan (stdio).

Bagian A (tanpa VB6/broker): rumus, posisi kontrol FormTes.frm, .frm buatan berisi Frame, PictureBox
ScaleMode=3, kontrol array, ScaleMode User; pagar jalur & DPI. File buatan di _uji_p2no7\\, dihapus sesudahnya.
Bagian B (--nyata; broker + ProyekTes design di IDE; pengguna tidak memakai mouse/keyboard, C7):
F5 -> inspect_window form "MCP Form Tes" -> kotak setiap kontrol hasil hitungan .frm harus sama dengan
rect sungguhan (toleransi 1 px) -> Alt+F4.
"""
import asyncio, json, shutil, sys, time
from pathlib import Path

import win32gui
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

sys.path.insert(0, r"C:\MCPVB6\src")
from vb6_mcp.core import compat  # noqa: E402

PYTHON = r"C:\MCPVB6\.venv\Scripts\python.exe"
PROYEK = Path(r"C:\MCPVB6\tes\proyek_vb6")
FORM = PROYEK / "FormTes.frm"
UJI = PROYEK / "_uji_p2no7"
FRM_BUATAN = UJI / "FormBuatan.frm"
gagal = []

ISI_BUATAN = """VERSION 5.00
Begin VB.Form FormBuatan
   ClientHeight    =   3000
   ClientWidth     =   6000
   Begin VB.PictureBox picPiksel
      Height          =   1500
      Left            =   3000
      ScaleMode       =   3  'Pixel
      Top             =   300
      Width           =   2400
      Begin VB.CommandButton cmdDalamPic
         Height          =   20
         Left            =   10
         Top             =   5
         Width           =   40
      End
   End
   Begin VB.Frame fraGrup
      Caption         =   "Grup"
      Height          =   1800
      Left            =   240
      Top             =   600
      Width           =   2400
      Begin VB.TextBox txtNilai
         Height          =   300
         Index           =   1
         Left            =   120
         Top             =   360
         Width           =   1200
      End
      Begin VB.TextBox txtNilai
         BeginProperty Font
            Name            =   "Tahoma"
            Size            =   8.25
         EndProperty
         Height          =   300
         Index           =   0
         Left            =   120
         Top             =   0
         Width           =   1200
      End
   End
   Begin VB.PictureBox picUser
      ScaleMode       =   0  'User
      Left            =   0
      Top             =   0
      Begin VB.Label lblUser
         Left            =   1
         Top             =   1
      End
   End
   Begin VB.Timer tmrJam
      Interval        =   1000
   End
End
Attribute VB_Name = "FormBuatan"
Private Sub Form_Load()
   Left = 5 ' baris kode, bukan properti
End Sub
"""


def cek(nama, kondisi, info=""):
    print(("LULUS " if kondisi else "GAGAL ") + nama, info if not kondisi else "", flush=True)
    if not kondisi:
        gagal.append(nama)


async def uji(nyata):
    param = StdioServerParameters(command=PYTHON, args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()

            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)

            async def kotak(kontrol, jalur=FRM_BUATAN, dpi=96):
                r = await t("twips_to_pixel", path=str(jalur), control=kontrol, dpi=dpi)
                return r, (r.get("hasil", {}).get("kontrol") or {})

            if not nyata:
                cek("A1 tool terdaftar", "twips_to_pixel" in {x.name for x in (await s.list_tools()).tools})
                r = await t("twips_to_pixel", twips=[1440, 15, 3735], dpi=96)
                cek("A2 96 DPI: 1440->96, 15->1, 3735->249",
                    [x["pixel"] for x in r["hasil"]["twips_ke_pixel"]] == [96, 1, 249], r)
                r = await t("twips_to_pixel", twips=[1440], pixels=[150], dpi=144)
                cek("A3 150%: 1440 twips->144 px, 150 px->1500 twips",
                    r["hasil"]["twips_ke_pixel"][0]["pixel"] == 144 and r["hasil"]["pixel_ke_twips"][0]["twips"] == 1500
                    and r["hasil"]["skala_persen"] == 150, r)
                r = await t("twips_to_pixel", twips=[1440])
                print("      DPI layar aktif:", r["hasil"]["dpi"], f"({r['hasil']['skala_persen']}%)")
                cek("A4 tanpa dpi: memakai DPI layar aktif", r["ok"] and r["hasil"]["dpi"] >= 96, r)

                r, k = await kotak("cmdTes", FORM)
                cek("A5 FormTes cmdTes @96: 32,80 113x33, tengah 88,96",
                    k.get("pixel_relatif_area_isi_form") == {"left": 32, "top": 80, "width": 113, "height": 33}
                    and k.get("tengah_pixel_relatif_area_isi_form") == {"x": 88, "y": 96}, r)
                r, k = await kotak("FormTes", FORM)
                cek("A6 form sendiri = area isi 320x216",
                    k.get("pixel_relatif_area_isi_form") == {"left": 0, "top": 0, "width": 320, "height": 216}, r)

                r, k = await kotak("txtNilai(1)")
                cek("A7 anak Frame: posisi frame + posisi anak (360,960 twips)",
                    k.get("twips") == {"left": 360, "top": 960, "width": 1200, "height": 300}
                    and k.get("rantai_induk") == ["txtNilai(1)", "fraGrup", "FormBuatan"], r)
                r, k = await kotak("txtNilai(0)")
                cek("A8 kontrol array indeks 0 + blok Font dilewati", k.get("twips", {}).get("top") == 600, r)
                r, k = await kotak("cmdDalamPic")
                cek("A9 anak PictureBox ScaleMode=3: 10 px -> 150 twips (+3000)",
                    k.get("twips") == {"left": 3150, "top": 375, "width": 600, "height": 300}
                    and "bingkai" in k.get("catatan", ""), r)
                r, _ = await kotak("txtNilai")
                cek("A10 kontrol array tanpa indeks: ditolak + saran indeks", not r["ok"] and "txtNilai(0)" in r["galat"], r)
                r, _ = await kotak("lblUser")
                cek("A11 induk ScaleMode User: ditolak jujur", not r["ok"] and "User" in r["galat"], r)
                r, _ = await kotak("tmrJam")
                cek("A12 Timer tanpa posisi: ditolak", not r["ok"] and "Left/Top" in r["galat"], r)
                r, _ = await kotak("tidakAda")
                cek("A13 kontrol tidak ada: ditolak", not r["ok"] and "tidak ada" in r["galat"], r)
                r = await t("twips_to_pixel", path=r"C:\MCPVB6\CLAUDE.md", control="x")
                cek("A14 di luar folder terdaftar ditolak", not r["ok"] and "terdaftar" in r["galat"], r)
                r = await t("twips_to_pixel", twips=[1], dpi=5)
                cek("A15 DPI tak masuk akal ditolak", not r["ok"], r)
                r = await t("twips_to_pixel")
                cek("A16 tanpa masukan ditolak", not r["ok"], r)
                return

            # ---------------- Bagian B: VB6 sungguhan
            w = (await t("vb6_windows"))["hasil"]
            ide = next(i for i in w["ide"] if i["project"] == "ProyekTes")
            cek("B0 IDE ProyekTes design", ide["status"] == "design", ide)
            dpi = (await t("twips_to_pixel", twips=[1]))["hasil"]["dpi"]
            print("      DPI layar:", dpi)
            for _ in range(5):
                time.sleep(2.5)  # C7: tunggu pengguna diam
                r = await t("keys", hwnd=ide["hwnd"], keys="{F5}")
                if r["ok"]:
                    break
                print("      F5 ditolak:", r.get("galat"))
            form = None
            for _ in range(20):
                time.sleep(0.5)
                w = (await t("vb6_windows"))["hasil"]
                form = next((j for j in w["jendela"] if j["teks"].startswith("MCP Form Tes") and j["terlihat"]), None)
                if form:
                    break
            cek("B1 ProyekTes berjalan", form is not None)
            if not form:
                return
            try:
                kontrol = (await t("inspect_window", hwnd=form["hwnd"]))["hasil"]["kontrol"]
                compat.aktifkan_dpi_awareness()
                asal_x, asal_y = win32gui.ClientToScreen(form["hwnd"], (0, 0))
                nama_teks = {"cmdTes": "&Tes", "cmdSimpan": "&Simpan", "cmdPesan": "&Pesan",
                             "cmdTanya": "T&anya", "cmdError": "&Error"}
                selisih_maks = 0
                for nama, teks in nama_teks.items():
                    k = next(x for x in kontrol if x["teks"] == teks)
                    _, hitung = await kotak(nama, FORM, dpi)
                    p = hitung["pixel_relatif_area_isi_form"]
                    nyata = {"left": k["rect"]["kiri"] - asal_x, "top": k["rect"]["atas"] - asal_y,
                             "width": k["rect"]["lebar"], "height": k["rect"]["tinggi"]}
                    selisih = max(abs(p[x] - nyata[x]) for x in p)
                    selisih_maks = max(selisih_maks, selisih)
                    print(f"      {nama}: hitung {p} | nyata {nyata}")
                cek("B2 kotak 5 tombol hasil hitungan .frm = rect sungguhan (toleransi 1 px)", selisih_maks <= 1,
                    selisih_maks)
            finally:
                time.sleep(2.5)  # C7
                await t("keys", hwnd=form["hwnd"], keys="%{F4}")
                for _ in range(20):
                    time.sleep(0.5)
                    w = (await t("vb6_windows"))["hasil"]
                    if next(i for i in w["ide"] if i["project"] == "ProyekTes")["status"] == "design":
                        break
                cek("B3 IDE kembali design", next(i for i in w["ide"] if i["project"] == "ProyekTes")["status"] == "design")


def main():
    nyata = "--nyata" in sys.argv
    if not nyata:
        UJI.mkdir(exist_ok=True)
        FRM_BUATAN.write_bytes(ISI_BUATAN.replace("\n", "\r\n").encode("cp1252"))
    try:
        asyncio.run(uji(nyata))
    finally:
        shutil.rmtree(UJI, ignore_errors=True)
    if not nyata:
        cek("A17 sisa uji dibersihkan", not UJI.exists())
    print("\nSEMUA LULUS" if not gagal else f"\nGAGAL: {gagal}")


if __name__ == "__main__":
    main()
