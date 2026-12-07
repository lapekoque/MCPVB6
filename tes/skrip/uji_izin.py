import asyncio, json, sys
sys.path.insert(0, r"C:\MCPVB6\src")
from mcp.server.fastmcp import Context, FastMCP
from mcp.shared.memory import create_connected_server_and_client_session as sambung
from mcp.types import ElicitResult
from vb6_mcp import server as srv

panggilan = []
def broker_palsu(izin):
    panggilan.append(izin)
    if not izin:
        return {"ok": False, "butuh_izin": True, "galat": "butuh izin",
                "detail": {"tombol": "simpan", "form": "MCP Form Tes", "status_aplikasi": "run", "db_target_declared": "uji"}}
    return {"ok": True, "hasil": {"cara": "BM_CLICK"}}

tes = FastMCP("tes")
@tes.tool()
async def klik_tes(ctx: Context) -> dict:
    return await srv.dengan_izin_pengguna(ctx, broker_palsu)

async def jalan(nama, callback):
    panggilan.clear()
    async with sambung(tes._mcp_server, elicitation_callback=callback) as sesi:
        h = await sesi.call_tool("klik_tes", {})
        print(f"{nama:22}", json.loads(h.content[0].text), "| panggilan broker:", panggilan)

async def setuju(ctx, params):
    print("  dialog:", params.message)
    return ElicitResult(action="accept", content={"setuju": True})
async def tolak(ctx, params): return ElicitResult(action="decline")
async def tolak_manusia(ctx, params):
    await asyncio.sleep(2)  # manusia butuh waktu membaca dan memilih
    return ElicitResult(action="decline")
async def tidak_centang(ctx, params): return ElicitResult(action="accept", content={"setuju": False})

async def utama():
    await jalan("setuju", setuju)
    await jalan("tolak otomatis harness", tolak)
    await jalan("tolak manusia 2 dtk", tolak_manusia)
    await jalan("accept tanpa centang", tidak_centang)
    await jalan("harness tanpa dialog", None)
    async with sambung(srv.server._mcp_server) as sesi:
        for t in (await sesi.list_tools()).tools:
            print("tool", t.name, sorted(t.inputSchema.get("properties", {})))
asyncio.run(utama())
