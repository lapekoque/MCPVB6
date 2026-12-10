"""Panggil satu atau beberapa tool vb6-mcp lewat server MCP sungguhan (stdio), untuk kerja nyata
saat sesi harness belum memuat tool terbaru (/mcp belum disambung ulang).

Pakai:  python mcp_panggil.py <file_permintaan.json>
File permintaan: [{"tool": "vb6_read_file", "args": {...}}, ...]  (dijalankan berurutan, satu sesi;
catatan "sudah dibaca" vb6_edit_file berlaku di sesi yang sama).
Hasil: setiap jawaban tool dicetak; bila args memuat "_simpan": jalur, teks hasil disimpan ke file itu.
"""
import asyncio, json, sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PYTHON = r"C:\MCPVB6\.venv\Scripts\python.exe"


async def jalankan(daftar):
    param = StdioServerParameters(command=PYTHON, args=[r"C:\MCPVB6\jalankan_mcp.py"])
    async with stdio_client(param) as (baca, tulis):
        async with ClientSession(baca, tulis) as s:
            await s.initialize()
            for p in daftar:
                args = dict(p.get("args", {}))
                simpan = args.pop("_simpan", None)
                hasil = await s.call_tool(p["tool"], args)
                teks = hasil.content[0].text if hasil.content and hasattr(hasil.content[0], "text") else str(hasil)
                if simpan:
                    with open(simpan, "w", encoding="utf-8") as f:
                        f.write(teks)
                    print(f"== {p['tool']}: disimpan ke {simpan} ({len(teks)} karakter)")
                else:
                    print(f"== {p['tool']}:\n{teks}")


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        asyncio.run(jalankan(json.load(f)))
