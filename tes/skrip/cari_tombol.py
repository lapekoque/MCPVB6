import re, sys, pathlib, collections
folder = pathlib.Path(sys.argv[1])
SUDAH = {"simpan", "hapus", "ubah", "posting", "save", "delete", "update"}
TULIS = re.compile(r"\b(insert\s+into|update\s+\w|delete\s+from|delete\s+\w|\.execute|exec\s|sp_|\.addnew|\.update\b|\.delete\b|\bsimpan\w*\s*\(|\bhapus\w*\s*\()", re.I)
hasil = collections.defaultdict(lambda: [0, 0, set()])  # caption -> [jumlah, menulis, contoh]
for f in sorted(folder.glob("*.frm")):
    teks = f.read_bytes().decode("cp1252", "replace").replace("\r", "")
    tombol = {}
    for m in re.finditer(r"Begin VB\.CommandButton (\w+)\s*\n(.*?)\n\s*End\n", teks, re.S):
        c = re.search(r'Caption\s*=\s*"([^"]*)"', m.group(2))
        if c: tombol.setdefault(m.group(1), c.group(1).replace("&", "").strip().lower())
    for nama, cap in tombol.items():
        badan = re.search(rf"Sub {nama}_Click\([^)]*\)\n(.*?)\nEnd Sub", teks, re.S | re.I)
        tulis = bool(badan and TULIS.search(badan.group(1)))
        if not tulis and badan:
            # satu tingkat: prosedur di form yang dipanggil dari handler
            for p in re.findall(r"(?:Call\s+)?\b(\w+)\b", badan.group(1)):
                sub = re.search(rf"(?:Sub|Function) {p}\b[^\n]*\n(.*?)\nEnd (?:Sub|Function)", teks, re.S | re.I)
                if sub and TULIS.search(sub.group(1)): tulis = True; break
        h = hasil[cap]; h[0] += 1; h[1] += tulis
        if tulis and len(h[2]) < 3: h[2].add(f.name)
print("tulisan | jumlah tombol | menulis ke DB | contoh form")
for cap, (n, t, c) in sorted(hasil.items(), key=lambda x: -x[1][1]):
    if t and not any(re.search(rf"\b{w}\b", cap) for w in SUDAH):
        print(f"{cap!r:40} {n:4} {t:4}  {', '.join(sorted(c))}")
print("--- yang sudah di daftar C5:")
for cap, (n, t, c) in sorted(hasil.items(), key=lambda x: -x[1][0]):
    if any(re.search(rf"\b{w}\b", cap) for w in SUDAH): print(f"{cap!r:40} {n:4} {t:4}")
