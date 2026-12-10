"""Titik masuk vb6-broker. Jangan dijalankan oleh AI/harness: broker dinyalakan PENGGUNA.
- Mode kembangkan: mulai_broker.cmd di repo (klik kanan -> Run as administrator).
- Mode pakai: Start Menu -> "Broker VB6 (MCP)" (dibuat pasang_broker.ps1; python -I -B dari Program Files).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from vb6_mcp.broker.server_broker import main  # noqa: E402
from vb6_mcp.core.konfigurasi import MODE  # noqa: E402

if __name__ == "__main__":
    try:
        kode = main()
    finally:
        if MODE == "pakai":  # shortcut Start Menu: jendela tidak langsung tertutup (pengganti 'pause' di .cmd)
            try:
                input("\nTekan Enter untuk menutup jendela ini...")
            except (EOFError, KeyboardInterrupt):
                pass
    sys.exit(kode)
