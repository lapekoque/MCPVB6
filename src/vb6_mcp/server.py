"""Server MCP vb6-mcp (bagian pengguna biasa, rancangan C9).

Dijalankan oleh harness AI lewat stdio. Berisi daftar tool MCP; pekerjaan yang butuh Admin
diteruskan ke vb6-broker.
Dipanggil dari: jalankan_mcp.py.
"""

import io
from pathlib import Path

from mcp.server.fastmcp import FastMCP, Image
from PIL import Image as PILImage

from vb6_mcp.core.pipa import FOLDER_DATA_PENGGUNA
from vb6_mcp.tools import aturan, berkas, folder, inspeksi, kompilasi, konsultasi, koordinat, log_tool, navigasi
from vb6_mcp.tools.health import health_check as jalankan_health_check

server = FastMCP("vb6-mcp")

FOLDER_TANGKAPAN = FOLDER_DATA_PENGGUNA / "tangkapan"  # sama dengan core/tangkap.py (milik broker)
GAMBAR_SISI_MAKS = 1600  # gambar untuk AI diperkecil bila lebih besar (file asli tidak diubah)
# C5 (lanjutan 30): izin aksi data TIDAK lagi lewat dialog harness (bisa ditolak otomatis / dipalsukan hook),
# tetapi lewat kotak izin broker Admin (core/kotak_izin.py); lihat inspeksi.tunggu_izin & permission_status.


@server.tool()
@log_tool.catat
def health_check() -> dict:
    """Memeriksa kesiapan lingkungan VB6: Python & paket, VB6.EXE, hak akses (token elevasi)
    MCP dan proses VB6, setelan AppCompatFlags & UAC, status broker Admin, DPI, dan sesi RDP.
    Hanya membaca. Baca bagian 'peringatan' untuk langkah yang perlu dilakukan pengguna."""
    return jalankan_health_check()


@server.tool()
@log_tool.catat
def vb6_windows(include_hidden: bool = False) -> dict:
    """Daftar jendela milik VB6.EXE beserta HWND, kelas, judul, dan posisi. Bagian 'ide' berisi
    status IDE (design/run/break/tanpa_project) dan nama project. Butuh broker Admin menyala."""
    return inspeksi.vb6_windows(include_hidden)


@server.tool()
@log_tool.catat
def inspect_window(hwnd: int, max_depth: int = 3) -> dict:
    """Daftar kontrol di bawah satu jendela VB6 (HWND dari vb6_windows): kelas, id, teks (dipotong
    200 huruf), rect layar dalam piksel, terlihat, aktif, induk, kedalaman. Maks 500 kontrol."""
    return inspeksi.inspect_window(hwnd, max_depth)


@server.tool()
@log_tool.catat
def click(hwnd: int, x: int | None = None, y: int | None = None, physical: bool = False) -> dict:
    """Klik kontrol VB6. Tanpa x/y: tombol -> BM_CLICK, kontrol lain -> klik di tengah lewat pesan HWND
    (tidak menggeser kursor pengguna). x/y = titik relatif pojok kiri-atas kontrol dalam piksel
    (mis. sel MSFlexGrid). physical=True memakai kursor sungguhan, hanya saat pengguna diam (C7).
    Tombol aksi data (Simpan/Hapus/Ubah/Posting/Save/Delete/Update) saat aplikasi berjalan: ditolak
    bila database belum dinyatakan uji; bila sudah, broker menampilkan KOTAK IZIN di layar pengguna (C5)
    dan aksi baru dijalankan setelah pengguna mengizinkan (lihat permission_status)."""
    return aturan.klik_dan_belajar(hwnd, x, y, physical)


@server.tool()
@log_tool.catat
def set_text(hwnd: int, text: str) -> dict:
    """Ganti isi TextBox/Edit/ComboBox VB6 lewat WM_SETTEXT, lalu dibaca ulang ('terverifikasi')."""
    return inspeksi.set_text(hwnd, text)


@server.tool()
@log_tool.catat
def keys(hwnd: int, keys: str, physical: bool = False) -> dict:
    """Kirim tombol keyboard ke jendela VB6 (sintaks pywinauto): {F5} jalankan, +{F7} desain, ^o Open
    Project, {TAB}, {ENTER}, {ESC}, %{F4} Alt+F4, atau teks biasa.
    Bawaan = KEYBOARD SENDIRI MCP: tombol dikirim sebagai pesan ke HWND sasaran; fokus, jendela depan, dan
    kursor pengguna TIDAK disentuh (pengguna tetap bisa bekerja di jendela lain). Perintah IDE: kirim ke HWND
    jendela utama IDE. Pesan tidak menjamin hasil: periksa hasilnya (vb6_windows/capture_window); bila tidak
    terjadi, coba vb6_ide_menu atau physical=True (keyboard sungguhan, hanya saat pengguna diam, C7).
    Enter/Spasi/Alt+huruf ke tombol aksi data saat aplikasi berjalan mengikuti pagar C5."""
    return inspeksi.tunggu_izin(inspeksi.keys(hwnd, keys, "fisik" if physical else "pesan"))


@server.tool()
@log_tool.catat
def vb6_ide_menu(hwnd: int, menu: list[str]) -> dict:
    """Cadangan bila keys (pesan) tidak berhasil: jalankan perintah menu IDE lewat UI Automation, lalu jendela
    pengguna dikembalikan ke depan (IDE sempat di depan ±0,3 dtk). hwnd = jendela utama IDE (design).
    Hanya: File>Open Project, View>Code, View>Object, View>Project Explorer, Run>Start, Run>End, Run>Break."""
    return inspeksi.menu_ide(hwnd, menu)


@server.tool()
@log_tool.catat
def capture_window(hwnd: int, samarkan: str = "isian"):
    """Screenshot satu jendela/form VB6 (HWND dari vb6_windows/dialogs), tetap utuh walau tertutup
    jendela lain. samarkan (C6): 'isian' (bawaan: TextBox/ComboBox/List/Grid dipikselasi),
    'semua' (seluruh gambar), 'tidak' (hanya untuk data uji). Mengembalikan info + gambar PNG."""
    jawaban = inspeksi.capture_window(hwnd, samarkan)
    if not jawaban["ok"]:
        return jawaban
    info = jawaban["hasil"]
    jalur = Path(info["file"]).resolve()
    # File hanya diterima dari folder tangkapan broker (bukan jalur sembarang)
    if FOLDER_TANGKAPAN.resolve() not in jalur.parents or jalur.suffix.lower() != ".png":
        return {"ok": False, "galat": "Jalur tangkapan dari broker tidak dikenal; gambar tidak dibaca."}
    with PILImage.open(jalur) as gambar:
        gambar.thumbnail((GAMBAR_SISI_MAKS, GAMBAR_SISI_MAKS))  # hemat token; file asli tetap utuh
        penampung = io.BytesIO()
        gambar.save(penampung, "PNG", optimize=True)
    return [{"ok": True, "hasil": info}, Image(data=penampung.getvalue(), format="png")]


@server.tool()
@log_tool.catat
def dialogs() -> dict:
    """Dialog VB6 yang sedang terbuka (MsgBox, error runtime/compile, login SourceSafe, dll.):
    hwnd, judul, jenis (pesan/error_runtime/error_compile/sourcesafe), pesan, tombol, isian
    (isian password tidak pernah dibaca), dan jendela pemiliknya."""
    return inspeksi.dialogs()


@server.tool()
@log_tool.catat
def dialog_respond(hwnd: int, button: str) -> dict:
    """Tekan tombol pada dialog VB6 berdasarkan tulisannya (mis. 'OK', 'Yes', 'No', 'Cancel',
    'End', 'Debug', 'Continue'). Jawaban setuju (Yes/OK/Retry) pada dialog pilihan yang pesannya
    menyebut aksi data, saat aplikasi berjalan, mengikuti pagar C5 (ditolak / kotak izin pengguna)."""
    return aturan.jawab_dialog_dan_belajar(hwnd, button)


@server.tool()
@log_tool.catat
def permission_status(id: str) -> dict:
    """Lanjut menunggu (paling lama ±9 dtk) jawaban KOTAK IZIN aksi data (C5) yang tampil di layar pengguna,
    setelah click/keys/dialog_respond menjawab menunggu_izin + id. Diizinkan -> aksinya dijalankan broker
    sekarang dan hasilnya dikembalikan; ditolak/tidak dijawab 60 dtk -> aksi tidak dilakukan. Jangan
    mengulang aksi selama masih menunggu; AI tidak bisa menjawab kotak itu."""
    return inspeksi.permission_status(id)


@server.tool()
@log_tool.catat
def ask_programmer(path: str, question: str, options: list[str] | None = None, suggestion: int | None = None,
                   asked_by: str = "AI") -> dict:
    """Tanya programmer lewat KOTAK KONSULTASI (jendela milik broker Admin di layar programmer; AI tidak bisa
    menjawabnya sendiri). BUKAN untuk obrolan biasa: tanya-jawab, diskusi, dan konfirmasi biasa lewat percakapan
    harness/agen. Pakai HANYA bila ada hal yang tidak bisa dikerjakan AI dan perlu programmer yang melakukan atau
    memastikannya (mis. memeriksa database/server yang tidak boleh disentuh AI, menjalankan sesuatu sebagai Admin,
    memastikan di layar/aplikasi) (keputusan pengguna 12-12-2026). Jawaban berisi hanya_uji=true = bukan
    keputusan, jangan dipakai. path = file/folder project terdaftar yang dibahas (jawaban dicatat ke
    <project>\\.mcp_vb6\\KONSULTASI.md), atau C:\\MCPVB6 untuk pertanyaan tentang MCP sendiri.
    options = pilihan bernomor (maks 6, boleh kosong = jawaban bebas); suggestion = nomor pilihan yang disarankan
    AI; asked_by = nama AI/harness/model (mis. "Claude Code / Claude Opus 5.5"). Satu pertanyaan per panggilan.
    DILARANG memuat identitas pasien (ditolak). Menunggu ±9 dtk; bila belum dijawab, lanjutkan kerja lain lalu
    consult_status(id). Status 'nanti' = programmer menunda: jangan menebak jawabannya.
    Sebelum bertanya, baca KONSULTASI.md project: mungkin sudah pernah dijawab."""
    return konsultasi.ask_programmer(path, question, options, suggestion, asked_by)


@server.tool()
@log_tool.catat
def consult_status(id: str) -> dict:
    """Keadaan pertanyaan Kotak Konsultasi (menunggu / dijawab / nanti) + jawaban programmer; menunggu ±9 dtk
    selama masih 'menunggu'. Pertanyaan tidak kedaluwarsa."""
    return konsultasi.consult_status(id)


@server.tool()
@log_tool.catat
def request_project_folder(path: str, reason: str = "", asked_by: str = "AI") -> dict:
    """Ajukan pendaftaran folder project VB6 baru (mis. saat pindah dari IGD ke Laborat) lewat jendela
    milik broker Admin di layar programmer. AI tidak bisa menyetujuinya sendiri. Bila disetujui, folder
    langsung tersimpan dan aktif di sesi ini tanpa PowerShell, restart broker, atau Reconnect MCP.
    Menunggu ±9 dtk; bila status masih 'menunggu', lanjutkan dengan project_folder_status(id)."""
    return folder.request_project_folder(path, reason, asked_by)


@server.tool()
@log_tool.catat
def project_folder_status(id: str) -> dict:
    """Lanjut menunggu (±9 dtk) persetujuan pendaftaran folder project dari request_project_folder."""
    return folder.project_folder_status(id)


@server.tool()
@log_tool.catat
def vb6_read_file(path: str, offset: int = 1, limit: int = 2000) -> dict:
    """Baca file sumber VB6 (.frm/.bas/.cls/.vbp/.ctl/...) byte-aman cp1252, dengan nomor baris
    (nomor<TAB>isi). Pakai tool ini, BUKAN Read harness, untuk file VB6. offset = baris awal (mulai 1),
    limit = jumlah baris (maks 2000); lanjutkan dari 'baris_berikutnya'. Hash file dicatat sebagai
    syarat sebelum file boleh diubah lewat MCP. Hanya folder project terdaftar; .frx/.ctx/.res ditolak."""
    return berkas.vb6_read_file(path, offset, limit)


@server.tool()
@log_tool.catat
def vb6_check_encoding(path: str) -> dict:
    """Laporan encoding cp1252 + akhir baris CRLF untuk satu file sumber VB6 atau semua file di satu
    folder (rekursif): BOM/dugaan UTF-8, baris bukan CRLF, byte cp1252 tak terdefinisi. Tidak mengubah
    apa pun (C3)."""
    return berkas.vb6_check_encoding(path)


@server.tool()
@log_tool.catat
def vb6_edit_file(path: str, old_string: str, new_string: str, replace_all: bool = False,
                  reload_ide: bool = True) -> dict:
    """Ubah file sumber VB6 dengan mengganti teks persis (seperti Edit). WAJIB dipakai untuk file VB6,
    BUKAN Edit/Write harness (yang merusak cp1252/CRLF). Syarat: file sudah dibaca lewat vb6_read_file
    dan belum berubah sejak itu. old_string harus unik kecuali replace_all=true; tanpa nomor baris.
    Hasil ditulis cp1252 + CRLF, dengan kunci project, backup .backup_mcp, dan jurnal hash.
    reload_ide=true (bawaan): project yang memuat file ini dibuka ulang di IDE (bila terbuka & design)
    agar IDE tidak memakai kode lama. Untuk banyak edit beruntun: reload_ide=false lalu
    vb6_reload_project sekali di akhir. Baca bagian 'ide' di hasil."""
    return berkas.vb6_edit_file(path, old_string, new_string, replace_all, reload_ide)


@server.tool()
@log_tool.catat
def vb6_write_file(path: str, content: str) -> dict:
    """Buat file sumber VB6 BARU (.bas/.cls/.frm/...) dalam cp1252 + CRLF di folder project terdaftar.
    File yang sudah ada ditolak (pakai vb6_edit_file). Tidak menambahkannya ke .vbp."""
    return berkas.vb6_write_file(path, content)


@server.tool()
@log_tool.catat
def vb6_rollback(path: str, reload_ide: bool = True) -> dict:
    """Batalkan tulisan MCP terakhir (vb6_edit_file/vb6_write_file) pada satu file VB6: isi dikembalikan
    dari backup, atau file baru buatan MCP dihapus. Hanya bila isi file sekarang PERSIS hasil tulisan MCP
    itu; bila sudah diubah orang lain -> ditolak dan dilaporkan (C2). Panggil berulang untuk mundur lagi."""
    return berkas.vb6_rollback(path, reload_ide)


@server.tool()
@log_tool.catat
def vb6_reload_project(path: str) -> dict:
    """Buka ulang di IDE VB6 project (.vbp di folder terdaftar) yang memuat file ini, agar IDE memakai
    isi file terbaru (IDE tidak memuat ulang sendiri). Hanya saat IDE design. Bila IDE punya perubahan
    belum disimpan, MCP menekan Cancel dan melapor (tidak pernah menjawab Yes/No). Butuh broker."""
    return berkas.vb6_reload_project(path)


@server.tool()
@log_tool.catat
def vb6_make(path: str) -> dict:
    """Compile project VB6 (.vbp di folder terdaftar, Type=Exe) dengan VB6.EXE /make lewat broker. Yang di-compile
    SALINAN project (boleh sedang terbuka di IDE); EXE dan log ke C:\\MCPVB6\\uji\\<project>\\ (bukan folder
    project). Hasil: status berhasil/gagal/berjalan, daftar galat (file, baris_file, pesan).
    Bila GAGAL compile (galat kode), tulisan MCP sesudah compile berhasil terakhir yang belum diubah
    orang lain DIKEMBALIKAN OTOMATIS (lihat 'rollback_otomatis') dan project dimuat ulang di IDE. Status
    'berjalan' -> panggil vb6_make_status(id). Kunci project dipegang selama compile."""
    return kompilasi.vb6_make(path)


@server.tool()
@log_tool.catat
def vb6_make_status(id: str, stop: bool = False) -> dict:
    """Lanjut menunggu compile dari vb6_make yang masih 'berjalan'/'menunggu_dialog' (paling lama ±9 dtk per
    panggilan); stop=true menghentikan proses compile (tanpa rollback). Hasil akhir sama dengan vb6_make."""
    return kompilasi.vb6_make_status(id, stop)


@server.tool()
@log_tool.catat
def twips_to_pixel(twips: list[float] | None = None, pixels: list[float] | None = None, path: str | None = None,
                   control: str | None = None, dpi: int | None = None) -> dict:
    """Konversi Twips <-> Pixel sadar DPI (pixel = twips x DPI / 1440; DPI bawaan = DPI layar aktif).
    path (.frm di folder terdaftar) + control (mis. 'cmdTes' atau 'txtIsi(0)'): kotak kontrol dalam pixel
    relatif area isi form + titik tengah, dari Left/Top/Width/Height di .frm (container & ScaleMode dihitung).
    Untuk membandingkan dengan rect inspect_window atau menghitung x/y click (mis. sel MSFlexGrid)."""
    return koordinat.twips_to_pixel(twips, pixels, path, control, dpi)


@server.tool()
@log_tool.catat
def vb6_open_designer(path: str, view: str = "desain") -> dict:
    """Buka jendela DESAIN (view='desain', untuk .frm/.ctl/.pag/.dob) atau KODE (view='kode') file VB6 di IDE
    yang memuat project-nya, lewat Project Explorer (keyboard; IDE harus design, tidak diminimize, tanpa
    dialog). Pakai setiap kali mengubah desain form agar pengguna bisa melihat hasilnya; lalu capture_window.
    vb6_reload_project/vb6_edit_file sudah membuka kembali jendela yang tadi terbuka bila waktunya cukup."""
    return navigasi.vb6_open_designer(path, view)


@server.tool()
@log_tool.catat
def vb6_procedures(path: str, name: str | None = None) -> dict:
    """Prosedur (Sub/Function/Property) di file sumber VB6. Tanpa name: daftar nama + baris_awal/baris_akhir
    (hemat: tanpa isi). Dengan name: isi prosedur itu bernomor baris (format sama vb6_read_file); terhitung
    'sudah dibaca', jadi vb6_edit_file boleh langsung dipakai pada file itu."""
    return navigasi.vb6_procedures(path, name)


@server.tool()
@log_tool.catat
def learned_rules(action: str = "list", id: str | None = None) -> dict:
    """Aturan hasil belajar MCP (P3, C4) di aturan\\learned_rules.json: dialog IDE yang ditutup dengan tombol
    non-perusak, dan kelas kontrol yang butuh klik fisik. Aturan baru = kandidat; aktif sendiri setelah lolos 3x
    berturut-turut; sekali gagal kembali kandidat. action: list | disable | delete (tidak ada enable).
    Yes/Save, dialog Save changes, dan aksi data tidak pernah menjadi aturan."""
    return aturan.learned_rules(action, id)


def main():
    server.run()  # transport stdio
