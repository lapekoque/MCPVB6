"""Server MCP vb6-mcp (bagian pengguna biasa, rancangan C9).

Dijalankan oleh harness AI lewat stdio. Berisi daftar tool MCP; pekerjaan yang butuh Admin
nanti diteruskan ke vb6-broker. Saat ini baru berisi health_check (P1 no. 1).
Dipanggil dari: jalankan_mcp.py.
"""

from mcp.server.fastmcp import FastMCP

from vb6_mcp.tools import inspeksi
from vb6_mcp.tools.health import health_check as jalankan_health_check

server = FastMCP("vb6-mcp")


@server.tool()
def health_check() -> dict:
    """Memeriksa kesiapan lingkungan VB6: Python & paket, VB6.EXE, hak akses (token elevasi)
    MCP dan proses VB6, setelan AppCompatFlags, status broker Admin, DPI, dan sesi RDP.
    Hanya membaca. Baca bagian 'peringatan' untuk langkah yang perlu dilakukan pengguna."""
    return jalankan_health_check()


@server.tool()
def vb6_windows(include_hidden: bool = False) -> dict:
    """Daftar jendela milik VB6.EXE beserta HWND, kelas, judul, dan posisi. Bagian 'ide' berisi
    status IDE (design/run/break/tanpa_project) dan nama project. Butuh broker Admin menyala."""
    return inspeksi.vb6_windows(include_hidden)


@server.tool()
def inspect_window(hwnd: int, max_depth: int = 3) -> dict:
    """Daftar kontrol di bawah satu jendela VB6 (HWND dari vb6_windows): kelas, id, teks (dipotong
    200 huruf), rect layar dalam piksel, terlihat, aktif, induk, kedalaman. Maks 500 kontrol."""
    return inspeksi.inspect_window(hwnd, max_depth)


@server.tool()
def click(hwnd: int, x: int | None = None, y: int | None = None, physical: bool = False) -> dict:
    """Klik kontrol VB6. Tanpa x/y: tombol -> BM_CLICK, kontrol lain -> klik di tengah lewat pesan HWND
    (tidak menggeser kursor pengguna). x/y = titik relatif pojok kiri-atas kontrol dalam piksel
    (mis. sel MSFlexGrid). physical=True memakai kursor sungguhan, hanya saat pengguna diam (C7).
    Tombol aksi data (Simpan/Hapus/Ubah/Posting/Save/Delete/Update) ditolak saat aplikasi berjalan (C5)."""
    return inspeksi.click(hwnd, x, y, physical)


@server.tool()
def set_text(hwnd: int, text: str) -> dict:
    """Ganti isi TextBox/Edit/ComboBox VB6 lewat WM_SETTEXT, lalu dibaca ulang ('terverifikasi')."""
    return inspeksi.set_text(hwnd, text)


@server.tool()
def keys(hwnd: int, keys: str) -> dict:
    """Kirim tombol keyboard ke jendela VB6 (sintaks pywinauto): {F5} jalankan, {F8} langkah,
    ^{BREAK} Ctrl+Break, {TAB}, {ENTER}, {ESC}, %{F4} Alt+F4, atau teks biasa. Jendela sasaran
    diaktifkan dulu; hanya saat pengguna diam (C7); jendela pengguna dikembalikan sesudahnya."""
    return inspeksi.keys(hwnd, keys)


def main():
    server.run()  # transport stdio
