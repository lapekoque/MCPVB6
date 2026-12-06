import asyncio, json, time
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def utama():
    param = StdioServerParameters(command=r"C:\MCPVB6\.venv\Scripts\python.exe", args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()
            async def t(nama, **arg):
                return json.loads((await s.call_tool(nama, arg)).content[0].text)
            async def tunggu(syarat, batas=6):
                mulai = time.time()
                while time.time() - mulai < batas:
                    h = await syarat()
                    if h: return h
                    await asyncio.sleep(0.3)
                return None
            def ringkas(d):
                return {k: d[k] for k in ("hwnd", "judul", "jenis", "pesan")} | {
                    "tombol": [(b["teks"], b["aktif"]) for b in d["tombol"]],
                    "isian": [(i["rahasia"], i["teks"]) for i in d["isian"]]}
            async def dialog_ada(saring=lambda d: True):
                r = await t("dialogs")
                return [d for d in r["hasil"] if saring(d)] if r["ok"] else None
            async def proyek():
                w = await t("vb6_windows")
                return [i for i in w["hasil"]["ide"] if i["project"] == "ProyekTes"], w["hasil"]["jendela"]

            h = await t("health_check")
            print("0 broker", h["broker"].get("elevasi_dicek_mcp"), h["broker"].get("menyala_sejak"))
            awal = await dialog_ada()
            print("1 dialog awal:", [ringkas(d) for d in awal])
            for d in awal:
                if d["judul"] == "Source Code Control":
                    print("  No (jangan tambah ke SourceSafe):", await t("dialog_respond", hwnd=d["hwnd"], button="No"))
                if d["jenis"] == "sourcesafe":
                    print("  tombol salah:", await t("dialog_respond", hwnd=d["hwnd"], button="Mungkin"))
                    print("  Cancel:", await t("dialog_respond", hwnd=d["hwnd"], button="Cancel"))
            await asyncio.sleep(1)
            print("  dialog sesudah:", [ringkas(d) for d in await dialog_ada()])

            ide, _ = await proyek()
            hwnd_ide, pid = ide[0]["hwnd"], ide[0]["pid"]
            print("2 F5:", (await t("keys", hwnd=hwnd_ide, keys="{F5}"))["ok"])
            async def form():
                d, j = await proyek()
                f = [x for x in j if x["pid"] == pid and x["kelas"] == "ThunderFormDC"]
                return d and d[0]["status"] == "run" and f and f[0]["hwnd"]
            hform = await tunggu(form)
            k = (await t("inspect_window", hwnd=hform, max_depth=1))["hasil"]["kontrol"]
            tombol = {(c["teks"] or "").replace("&", ""): c["hwnd"] for c in k}
            async def judul():
                _, j = await proyek()
                return [x["teks"] for x in j if x["hwnd"] == hform][0]

            print("3 click Pesan:", (await t("click", hwnd=tombol["Pesan"]))["ok"])
            d = await tunggu(lambda: dialog_ada(lambda d: d["judul"] == "Tes Dialog"))
            print("  dialog:", ringkas(d[0]))
            print("  Yes:", await t("dialog_respond", hwnd=d[0]["hwnd"], button="Yes"))
            await asyncio.sleep(0.5); print("  judul form:", await judul())

            print("4 click Tanya:", (await t("click", hwnd=tombol["Tanya"]))["ok"])
            d = await tunggu(lambda: dialog_ada(lambda d: d["judul"] == "Konfirmasi"))
            print("  dialog:", ringkas(d[0]))
            print("  Yes (C5):", await t("dialog_respond", hwnd=d[0]["hwnd"], button="Yes"))
            print("  No:", await t("dialog_respond", hwnd=d[0]["hwnd"], button="No"))
            await asyncio.sleep(0.5); print("  judul form:", await judul())

            print("5 click Error:", (await t("click", hwnd=tombol["Error"]))["ok"])
            d = await tunggu(lambda: dialog_ada(lambda d: d["jenis"] == "error_runtime"))
            print("  dialog:", ringkas(d[0]) if d else None)
            print("  End:", await t("dialog_respond", hwnd=d[0]["hwnd"], button="End"))
            async def design():
                x, _ = await proyek(); return x and x[0]["status"] == "design"
            print("  status design:", await tunggu(design))
            print("6 dialog tersisa:", [ringkas(x) for x in await dialog_ada()])

asyncio.run(asyncio.wait_for(utama(), 60))
