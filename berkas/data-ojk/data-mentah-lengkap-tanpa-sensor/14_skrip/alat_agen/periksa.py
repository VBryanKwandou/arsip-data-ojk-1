# Alat bantu agen.
#   python -I periksa.py berkas <KODE>                 -> daftar berkas sumber milik entitas (nama, URL, ukuran)
#   python -I periksa.py grep <KODE> "<regex>" [maks]  -> baris yang cocok di semua berkas entitas (untuk cari kutipan)
#   python -I periksa.py kutip <berkas> "<kutipan>"    -> OK bila kutipan ada persis di berkas (aturan sama dengan audit)
#   python -I periksa.py json <isian_P2_x.json>        -> audit seluruh berkas keluaran agen
import sys, os, re, glob, json, unicodedata
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = os.path.join(K, "sumber_halaman"); ENT = os.path.join(K, "dataset_90_30", "entitas")

def nz(s):
    s = unicodedata.normalize("NFKC", s or "").replace("​", "")
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().lower()

def jalur(b):
    for d in (SH, ENT):
        if os.path.isfile(os.path.join(d, b)):
            return os.path.join(d, b)
    return None

def ok_kutipan(b, kut):
    p = jalur(b)
    if not p:
        return False, "berkas tidak ada"
    t = nz(open(p, encoding="utf-8", errors="replace").read()); q = nz(kut)
    if len(q) >= 15 and q in t:
        return True, "OK"
    parts = [x.strip() for x in re.split(r"\.\.\.|…", q) if len(x.strip()) >= 15]
    if parts and all(x in t for x in parts):
        return True, "OK (potongan)"
    return False, "kutipan TIDAK ada persis di berkas (min. 15 karakter, salin apa adanya)"

cmd = sys.argv[1]
if cmd == "berkas":
    k = sys.argv[2].upper()
    for p in sorted(glob.glob(os.path.join(SH, k + "__*.txt")) + glob.glob(os.path.join(ENT, k + "_*.txt"))):
        L = open(p, encoding="utf-8", errors="replace").read(400).split("\n")
        print(os.path.basename(p), "|", os.path.getsize(p), "B |", L[0][:150])
elif cmd == "grep":
    k = sys.argv[2].upper(); pat = re.compile(sys.argv[3], re.I); maks = int(sys.argv[4]) if len(sys.argv) > 4 else 60; n = 0
    for p in sorted(glob.glob(os.path.join(SH, k + "__*.txt")) + glob.glob(os.path.join(ENT, k + "_*.txt"))):
        for i, l in enumerate(open(p, encoding="utf-8", errors="replace")):
            if pat.search(l):
                print(os.path.basename(p) + ":" + str(i + 1) + ": " + l.strip()[:300]); n += 1
                if n >= maks:
                    sys.exit(0)
    if n == 0:
        print("tidak ada baris cocok")
elif cmd == "kutip":
    ok, m = ok_kutipan(sys.argv[2], sys.argv[3]); print(m)
elif cmd == "json":
    d = json.load(open(sys.argv[2], encoding="utf-8")); bad = 0; good = 0
    for e in d.get("entitas", []):
        for i, v in (e.get("fakta") or {}).items():
            b = v.get("berkas", "")
            if not b.startswith(e["kode"]):
                print("SALAH", e["kode"], i, "berkas bukan milik entitas:", b); bad += 1; continue
            ok, m = ok_kutipan(b, v.get("kutipan", ""))
            if ok:
                good += 1
            else:
                bad += 1; print("SALAH", e["kode"], i, b, "|", m, "|", v.get("kutipan", "")[:90])
    print("lolos", good, "salah", bad)
