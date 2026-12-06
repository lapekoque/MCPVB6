"""Titik masuk vb6-broker. Jangan dijalankan oleh AI/harness: broker dinyalakan PENGGUNA
lewat mulai_broker.cmd (klik kanan -> Run as administrator)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from vb6_mcp.broker.server_broker import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
