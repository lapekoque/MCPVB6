import json, subprocess, sys, time
sys.path.insert(0, r"C:\MCPVB6\src")
PY = r"C:\MCPVB6\.venv\Scripts\python.exe"
from vb6_mcp.core import pipa
from vb6_mcp.tools.health import health_check

broker = subprocess.Popen([PY, r"C:\MCPVB6\jalankan_broker.py", "--menganggur-detik", "8"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(1.5)
h = health_check()
print("1 broker:", json.dumps(h["broker"], ensure_ascii=False))
print("  peringatan broker:", [p for p in h["peringatan"] if "roker" in p])

try: pipa.panggil_broker("jalankan_shell"); print("2 GAGAL: op asing diterima")
except pipa.GagalBroker as g: print("2 op asing ditolak:", g)

asli = pipa.FILE_TOKEN.read_text()
pipa.FILE_TOKEN.write_text("0" * 64)
try: pipa.panggil_broker("ping"); print("3 GAGAL: token salah diterima")
except pipa.GagalBroker as g: print("3 token salah ditolak:", g)
pipa.FILE_TOKEN.write_text(asli)

kedua = subprocess.run([PY, r"C:\MCPVB6\jalankan_broker.py"], capture_output=True, text=True, timeout=10)
print("4 broker kedua:", kedua.returncode, kedua.stdout.strip().splitlines()[-1])

mulai = time.time()
broker.wait(timeout=20)
print("5 broker mati sendiri setelah", round(time.time() - mulai, 1), "dtk menganggur, kode", broker.returncode)
print("  token dihapus:", not pipa.FILE_TOKEN.exists())
print("  status pipe:", health_check()["broker"]["status"])
print("--- keluaran broker ---"); print(broker.stdout.read())
print("--- jejak (5 baris terakhir) ---"); print("".join(open(pipa.FILE_JEJAK, encoding="utf-8").readlines()[-6:]))
