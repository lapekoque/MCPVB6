"""Jalur komunikasi vb6-mcp (pengguna biasa) <-> vb6-broker (Admin), rancangan C9 §3.

- Named pipe lokal `\\\\.\\pipe\\vb6-mcp-broker`, mode pesan (1 permintaan = 1 pesan JSON).
- Setiap permintaan membawa token sesi yang dibuat broker saat menyala.
- Bagian klien (dipakai vb6-mcp) ada di file ini; bagian server di broker/server_broker.py.
"""

import ctypes
import json
from ctypes import wintypes
from pathlib import Path

import pywintypes
import win32event
import win32file
import win32pipe
import winerror

from vb6_mcp.core.konfigurasi import NAMA_PIPE_BROKER, folder_khusus

# Folder kerja broker di profil pengguna: token sesi + jejak panggilan
FOLDER_DATA_PENGGUNA = folder_khusus(0x1C) / "vb6-mcp"  # Local AppData dari Windows, bukan env (C9)
FILE_TOKEN = FOLDER_DATA_PENGGUNA / "broker.token"
FILE_JEJAK = FOLDER_DATA_PENGGUNA / "broker.log"

UKURAN_PESAN_MAKS = 64 * 1024
BATAS_TUNGGU_MILIDETIK = 10_000  # C8: satu panggilan broker tidak boleh lebih dari ±15 detik

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.GetNamedPipeServerProcessId.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.ULONG)]


class GagalBroker(Exception):
    """Broker tidak bisa dihubungi atau menolak permintaan. Pesannya bahasa sederhana.

    `jawaban` berisi jawaban broker apa adanya (mis. menunggu_izin + id + detail), bila ada.
    """

    def __init__(self, pesan, jawaban=None):
        super().__init__(pesan)
        self.jawaban = jawaban or {}


def tunggu_overlapped(handle, overlapped, batas_milidetik):
    """Menunggu operasi overlapped selesai; bila lewat batas waktu, operasi dibatalkan."""
    hasil = win32event.WaitForSingleObject(overlapped.hEvent, batas_milidetik)
    if hasil != win32event.WAIT_OBJECT_0:
        win32file.CancelIo(handle)
        raise TimeoutError("broker tidak menjawab dalam batas waktu")
    return win32file.GetOverlappedResult(handle, overlapped, False)


def baca_pesan(handle, batas_milidetik=BATAS_TUNGGU_MILIDETIK):
    """Membaca satu pesan utuh dari pipe (handle dibuka overlapped)."""
    overlapped = pywintypes.OVERLAPPED()
    overlapped.hEvent = win32event.CreateEvent(None, True, False, None)
    penampung = win32file.AllocateReadBuffer(UKURAN_PESAN_MAKS)
    try:
        win32file.ReadFile(handle, penampung, overlapped)
        panjang = tunggu_overlapped(handle, overlapped, batas_milidetik)
    except pywintypes.error as galat:
        if galat.winerror == winerror.ERROR_MORE_DATA:
            raise GagalBroker("pesan terlalu besar") from galat
        raise
    return json.loads(bytes(penampung[:panjang]).decode("utf-8"))


def kirim_pesan(handle, data, batas_milidetik=BATAS_TUNGGU_MILIDETIK):
    """Mengirim satu pesan JSON ke pipe (handle dibuka overlapped)."""
    isi = json.dumps(data, ensure_ascii=False).encode("utf-8")
    if len(isi) > UKURAN_PESAN_MAKS:
        raise GagalBroker("pesan terlalu besar")
    overlapped = pywintypes.OVERLAPPED()
    overlapped.hEvent = win32event.CreateEvent(None, True, False, None)
    win32file.WriteFile(handle, isi, overlapped)
    tunggu_overlapped(handle, overlapped, batas_milidetik)


def pid_server_pipe(handle):
    """PID proses yang memiliki pipe (untuk memeriksa level hak akses broker)."""
    pid = wintypes.ULONG()
    if kernel32.GetNamedPipeServerProcessId(int(handle), ctypes.byref(pid)):
        return pid.value
    return None


def panggil_broker(operasi, argumen=None):
    """Mengirim satu operasi ke broker dan mengembalikan (hasil, pid_broker).

    Melempar GagalBroker dengan pesan sederhana bila broker mati, sibuk, atau menolak.
    """
    if not FILE_TOKEN.is_file():
        raise GagalBroker("Broker belum menyala (file token tidak ada).")
    token = FILE_TOKEN.read_text(encoding="ascii").strip()

    try:
        win32pipe.WaitNamedPipe(NAMA_PIPE_BROKER, 2000)
        handle = win32file.CreateFile(
            NAMA_PIPE_BROKER,
            win32file.GENERIC_READ | win32file.GENERIC_WRITE,
            0,
            None,
            win32file.OPEN_EXISTING,
            win32file.FILE_FLAG_OVERLAPPED,
            None,
        )
    except pywintypes.error as galat:
        if galat.winerror == winerror.ERROR_FILE_NOT_FOUND:
            raise GagalBroker("Broker belum menyala.") from galat
        if galat.winerror in (winerror.ERROR_SEM_TIMEOUT, winerror.ERROR_PIPE_BUSY):
            raise GagalBroker("Broker sedang sibuk melayani panggilan lain.") from galat
        if galat.winerror == winerror.ERROR_ACCESS_DENIED:
            raise GagalBroker("Akses ke broker ditolak (akun berbeda?).") from galat
        raise GagalBroker(f"Gagal menghubungi broker: {galat.strerror}") from galat

    try:
        win32pipe.SetNamedPipeHandleState(handle, win32pipe.PIPE_READMODE_MESSAGE, None, None)
        pid_broker = pid_server_pipe(handle)
        kirim_pesan(handle, {"token": token, "op": operasi, "args": argumen or {}})
        jawaban = baca_pesan(handle)
    except TimeoutError as galat:
        raise GagalBroker("Broker tidak menjawab dalam 10 detik.") from galat
    finally:
        win32file.CloseHandle(handle)

    if not jawaban.get("ok"):
        raise GagalBroker(jawaban.get("galat", "Broker menolak permintaan."), jawaban)
    return jawaban.get("hasil"), pid_broker
