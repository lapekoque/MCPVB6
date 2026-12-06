import asyncio, json, time
import win32api
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def utama():
    param = StdioServerParameters(command=r"C:\MCPVB6\.venv\Scripts\python.exe", args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()
            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)
            async def ide():
                w = await t("vb6_windows")
                return [i for i in w["hasil"]["ide"] if i["project"] == "ProyekTes"], w["hasil"]["jendela"]
            async def tunggu(syarat, batas=6):
                mulai = time.time()
                while time.time() - mulai < batas:
                    hasil = await syarat()
                    if hasil: return hasil
                    await asyncio.sleep(0.3)
                return None

            h = await t("health_check")
            print("0 broker", h["broker"].get("elevasi_dicek_mcp"), "| menyala_sejak", h["broker"].get("menyala_sejak"))
            daftar, _ = await ide()
            print("1 IDE ProyekTes:", daftar)
            hwnd_ide = daftar[0]["hwnd"]; pid = daftar[0]["pid"]

            print("2 F5:", await t("keys", hwnd=hwnd_ide, keys="{F5}"))
            async def form_jalan():
                d, jendela = await ide()
                f = [j for j in jendela if j["pid"] == pid and (j["teks"] or "").startswith("MCP Form Tes")]
                return (d, f[0]) if d and d[0]["status"] == "run" and f else None
            hasil = await tunggu(form_jalan)
            print("  status:", hasil[0][0]["status"] if hasil else None, "| form:", hasil and (hasil[1]["hwnd"], hasil[1]["kelas"]))
            form = hasil[1]["hwnd"]

            print("3 C7 klik fisik langsung sesudah F5 (harus ditolak):", await t("click", hwnd=form, physical=True))

            k = await t("inspect_window", hwnd=form, max_depth=1)
            kontrol = {(c["teks"] or "").replace("&", "") or c["kelas"]: c for c in k["hasil"]["kontrol"]}
            print("4 kontrol:", [(n, c["kelas"], c["hwnd"]) for n, c in kontrol.items()])
            teks = [c for c in k["hasil"]["kontrol"] if "TextBox" in c["kelas"]][0]["hwnd"]
            tes, simpan = kontrol["Tes"]["hwnd"], kontrol["Simpan"]["hwnd"]

            print("5 set_text:", await t("set_text", hwnd=teks, text="halo mcp"))
            print("6 click Tes:", await t("click", hwnd=tes))
            async def judul():
                _, j = await ide()
                f = [x for x in j if x["hwnd"] == form]
                return f and "diklik" in (f[0]["teks"] or "") and f[0]["teks"]
            print("  judul form:", await tunggu(judul, 3))
            print("7 click Simpan (C5):", await t("click", hwnd=simpan))
            print("8 Enter ke Simpan (C5):", await t("keys", hwnd=simpan, keys="{ENTER}"))

            await t("set_text", hwnd=teks, text="fisik")
            await asyncio.sleep(1.8)
            kursor = win32api.GetCursorPos()
            print("9 click fisik Tes:", await t("click", hwnd=tes, physical=True))
            print("  kursor kembali:", kursor == win32api.GetCursorPos(), kursor)
            async def judul2():
                _, j = await ide()
                f = [x for x in j if x["hwnd"] == form]
                return f and "fisik" in (f[0]["teks"] or "") and f[0]["teks"]
            print("  judul form:", await tunggu(judul2, 3))

            await asyncio.sleep(1.8)
            print("10 Ctrl+Break:", await t("keys", hwnd=hwnd_ide, keys="^{BREAK}"))
            async def status(s):
                d, _ = await ide(); return d and d[0]["status"] == s and s
            print("  status:", await tunggu(lambda: status("break"), 4))
            await asyncio.sleep(1.8)
            print("11 F5 lanjut:", (await t("keys", hwnd=hwnd_ide, keys="{F5}"))["ok"])
            print("  status:", await tunggu(lambda: status("run"), 4))
            await asyncio.sleep(1.8)
            print("12 Alt+F4 form:", (await t("keys", hwnd=form, keys="%{F4}"))["ok"])
            print("  status:", await tunggu(lambda: status("design"), 4))
            _, j = await ide()
            print("13 MsgBox bocor?:", [x["teks"] for x in j if x["kelas"] == "#32770"])

asyncio.run(asyncio.wait_for(utama(), 60))
