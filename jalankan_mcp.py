"""Titik masuk vb6-mcp.

Pemakaian:
  .venv\\Scripts\\python.exe jalankan_mcp.py          -> server MCP (stdio), dipanggil harness AI
  .venv\\Scripts\\python.exe jalankan_mcp.py --cek    -> jalankan health_check sekali, cetak JSON
"""

import json
import sys
from pathlib import Path

# Folder src/ dimasukkan ke jalur import agar paket vb6_mcp terbaca tanpa dipasang
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))


def main():
    if "--cek" in sys.argv:
        from vb6_mcp.tools.health import health_check

        print(json.dumps(health_check(), indent=2, ensure_ascii=False))
        return

    from vb6_mcp.server import main as jalankan_server

    jalankan_server()


if __name__ == "__main__":
    main()
