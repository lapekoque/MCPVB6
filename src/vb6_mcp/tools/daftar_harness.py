"""Helper mendaftarkan vb6-mcp ke konfigurasi harness AI (Antigravity, dll.).

Dipanggil dari pasang.ps1 agar manipulasi JSON aman (UTF-8 tanpa BOM, backup .bak,
dan tidak menimpa server MCP lain yang sudah terpasang).
Ditempatkan di tools/ (bukan core/ atau broker/) agar tidak mengubah sidik kode broker.
"""

import argparse
import json
import os
import shutil
from pathlib import Path


def jalur_config_antigravity():
    """Lokasi default mcp_config.json Antigravity (~/.gemini/config/mcp_config.json)."""
    return Path.home() / ".gemini" / "config" / "mcp_config.json"


def antigravity_terpasang():
    """True bila folder profil Antigravity/Gemini ada di mesin ini."""
    akar = Path.home() / ".gemini"
    return (akar / "antigravity").is_dir() or (akar / "config").is_dir()


def daftarkan_antigravity(repo, file_config=None):
    """Gabungkan entri `vb6-mcp` ke mcp_config.json Antigravity tanpa merusak server lain.

    Mengembalikan dict ringkas {status, file, backup}.
    """
    repo_path = Path(repo).resolve()
    target = Path(file_config) if file_config is not None else jalur_config_antigravity()
    target.parent.mkdir(parents=True, exist_ok=True)

    data = {}
    backup = None
    if target.is_file():
        teks = target.read_text(encoding="utf-8-sig").strip()
        if teks:
            data = json.loads(teks)
            if not isinstance(data, dict):
                raise ValueError(f"Format {target} bukan objek JSON.")
        backup_path = target.with_name(target.name + ".bak")
        shutil.copy2(target, backup_path)
        backup = str(backup_path)

    servers = data.get("mcpServers")
    if not isinstance(servers, dict):
        servers = {}
        data["mcpServers"] = servers

    servers["vb6-mcp"] = {
        "command": str(repo_path / ".venv" / "Scripts" / "python.exe"),
        "args": [str(repo_path / "jalankan_mcp.py")],
    }

    sementara = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    try:
        with open(sementara, "w", encoding="utf-8", newline="\n") as tulis:
            json.dump(data, tulis, indent=2, ensure_ascii=False)
            tulis.write("\n")
        os.replace(sementara, target)
    except Exception:
        if sementara.exists():
            try:
                sementara.unlink()
            except OSError:
                pass
        raise

    return {"status": "terdaftar", "file": str(target), "backup": backup}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Daftarkan vb6-mcp ke harness AI.")
    parser.add_argument("--antigravity", action="store_true", help="Daftarkan ke Antigravity (~/.gemini/config/mcp_config.json)")
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[3]), help="Folder repo MCP-VB6")
    parser.add_argument("--file-config", default=None, help="Override path mcp_config.json")
    args = parser.parse_args(argv)

    if args.antigravity:
        hasil = daftarkan_antigravity(args.repo, args.file_config)
        print(json.dumps(hasil, ensure_ascii=False))
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
