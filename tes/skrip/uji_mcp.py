import asyncio, json, time
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def utama():
    param = StdioServerParameters(command=r"C:\MCPVB6\.venv\Scripts\python.exe", args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as sesi:
            await sesi.initialize()
            alat = await sesi.list_tools()
            print("tools:", [t.name for t in alat.tools])
            mulai = time.time()
            hasil = await sesi.call_tool("health_check", {})
            data = json.loads(hasil.content[0].text)
            print("isError:", hasil.isError, "durasi_dtk:", round(time.time() - mulai, 2))
            print("kunci:", list(data))
            print("peringatan:", len(data["peringatan"]))

asyncio.run(asyncio.wait_for(utama(), 15))
