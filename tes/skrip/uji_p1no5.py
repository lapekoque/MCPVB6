"""Uji P1 no. 5 capture_window lewat server MCP sungguhan (stdio) + broker Admin.

Syarat: broker menyala (kode terbaru), ProyekTes.vbp terbuka di VB6 dan sedang [run]
(form "MCP Form Tes" tampil). TextBox diisi teks UJI lalu dikosongkan lagi di akhir.
"""
import asyncio, base64, io, json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image

TEKS_UJI = "DATA UJI 12345"


async def utama():
    param = StdioServerParameters(command=r"C:\MCPVB6\.venv\Scripts\python.exe", args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()

            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)

            async def tangkap(hwnd, samarkan):
                """capture_window: (info, gambar Pillow) atau (jawaban galat, None)."""
                isi = (await s.call_tool("capture_window", {"hwnd": hwnd, "samarkan": samarkan})).content
                info = json.loads(isi[0].text)
                gambar = None
                if len(isi) > 1 and isi[1].type == "image":
                    gambar = Image.open(io.BytesIO(base64.b64decode(isi[1].data))).convert("RGB")
                return info, gambar

            h = await t("health_check")
            print("0 broker", h["broker"].get("elevasi_dicek_mcp"), "kode_terbaru", h["broker"].get("kode_terbaru"))

            w = (await t("vb6_windows", include_hidden=True))["hasil"]
            form = next(j for j in w["jendela"] if j["teks"] == "MCP Form Tes" and j["terlihat"])
            ide_tes = next(i for i in w["ide"] if i["project"] == "ProyekTes")
            ide_min = [j for j in w["jendela"] if j["kelas"] == "wndclass_desked_gsk" and not j["terlihat"]]
            kontrol = (await t("inspect_window", hwnd=form["hwnd"]))["hasil"]["kontrol"]
            kotak = next(k for k in kontrol if k["kelas"] == "ThunderTextBox")
            print("1 form", form["hwnd"], "textbox", kotak["hwnd"], "IDE minimize:", [j["hwnd"] for j in ide_min])

            print("2 isi teks uji:", (await t("set_text", hwnd=kotak["hwnd"], text=TEKS_UJI))["ok"])
            await asyncio.sleep(0.5)  # beri waktu form menggambar ulang

            # Area TextBox dalam koordinat gambar form
            r, f = kotak["rect"], form["rect"]
            area = (r["kiri"] - f["kiri"] + 2, r["atas"] - f["atas"] + 2,
                    r["kiri"] - f["kiri"] + r["lebar"] - 2, r["atas"] - f["atas"] + r["tinggi"] - 2)
            luar = (0, 0, f["lebar"], 30)  # bilah judul: tidak boleh ikut disamarkan pada 'isian'

            hasil = {}
            for pilihan in ("tidak", "isian", "semua"):
                info, gambar = await tangkap(form["hwnd"], pilihan)
                hasil[pilihan] = gambar
                ringkas = {k: info["hasil"].get(k) for k in ("lebar", "tinggi", "area_disamarkan", "durasi_detik", "file")} \
                    if info["ok"] else info
                print(f"3 samarkan={pilihan}:", "gambar" if gambar else "TANPA gambar", ringkas)

            beda = lambda a, b, k: a.crop(k).tobytes() != b.crop(k).tobytes()
            print("4 'isian' mengubah area TextBox:", beda(hasil["tidak"], hasil["isian"], area))
            print("  'isian' tidak mengubah bilah judul:", not beda(hasil["tidak"], hasil["isian"], luar))
            print("  'semua' mengubah bilah judul:", beda(hasil["tidak"], hasil["semua"], luar))

            info, gambar = await tangkap(ide_tes["hwnd"], "isian")
            print("5 IDE ProyekTes:", "gambar" if gambar else "TANPA gambar",
                  info["hasil"]["lebar"] if info["ok"] else info)

            for j in ide_min:
                info, gambar = await tangkap(j["hwnd"], "isian")
                print("6 IDE minimize", j["hwnd"], "ditolak:", not info["ok"], "|", info.get("galat"))

            info, _ = await tangkap(65552, "isian")  # 65552 = jendela desktop, bukan VB6
            print("7 bukan VB6 ditolak:", not info["ok"], "|", info.get("galat"))
            info, _ = await tangkap(form["hwnd"], "kabur")
            print("8 pilihan salah ditolak:", not info["ok"], "|", info.get("galat"))

            print("9 kosongkan teks uji:", (await t("set_text", hwnd=kotak["hwnd"], text=""))["ok"])


asyncio.run(utama())
