"""Server MCP vb6-mcp (bagian pengguna biasa, rancangan C9).

Dijalankan oleh harness AI lewat stdio. Berisi daftar tool MCP; pekerjaan yang butuh Admin
nanti diteruskan ke vb6-broker. Saat ini baru berisi health_check (P1 no. 1).
Dipanggil dari: jalankan_mcp.py.
"""

from mcp.server.fastmcp import FastMCP

from vb6_mcp.tools.health import health_check as jalankan_health_check

server = FastMCP("vb6-mcp")


@server.tool()
def health_check() -> dict:
    """Memeriksa kesiapan lingkungan VB6: Python & paket, VB6.EXE, hak akses (token elevasi)
    MCP dan proses VB6, setelan AppCompatFlags, status broker Admin, DPI, dan sesi RDP.
    Hanya membaca. Baca bagian 'peringatan' untuk langkah yang perlu dilakukan pengguna."""
    return jalankan_health_check()


def main():
    server.run()  # transport stdio
