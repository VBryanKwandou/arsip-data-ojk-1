# Ganti tanggal akses yang tertulis mati (2026-12-07) di skrip pengunduh dengan tanggal saat dijalankan.
import sys, re, os
for p in sys.argv[1:]:
    s = open(p, encoding="utf-8").read()
    s0 = s
    s = s.replace("'diakses': '2026-12-07'", "'diakses': time.strftime('%Y-%m-%d')")
    s = re.sub(r"(Diakses(?: langsung)?:) 2026-12-07", r"\1 ' + time.strftime('%Y-%m-%d') + '", s)
    if s != s0 and not re.search(r"(?m)^import .*\btime\b|^import time", s):
        s = "import time\n" + s
    if s != s0:
        open(p, "w", encoding="utf-8").write(s)
        print("diubah", os.path.basename(p))
