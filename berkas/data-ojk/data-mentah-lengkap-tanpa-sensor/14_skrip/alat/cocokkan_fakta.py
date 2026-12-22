# Cocokkan ulang fakta pulihan (R3-R5) ke berkas sumber yang ada sekarang (rayapan ulang + arsip 6 Des).
# Fakta diterima hanya bila kutipannya ada persis (setelah normalisasi spasi/tanda kutip) di satu berkas milik entitas itu.
# Keluaran: isian_profil/isian_P1_pulih.json (format batch standar) + fakta_pulih/belum_cocok.json + ringkasan.
# Pakai: python -I cocokkan_fakta.py <folder_kerja>
import os, sys, json, re, glob, unicodedata, collections
sys.stdout.reconfigure(encoding="utf-8")
K = sys.argv[1]
SH = os.path.join(K, "sumber_halaman"); ENT = os.path.join(K, "dataset_90_30", "entitas")
d = json.load(open(os.path.join(K, "fakta_pulih", "fakta_pulih_R3_R5.json"), encoding="utf-8"))

def nz(s):
    s = unicodedata.normalize("NFKC", s or "").replace("​", "")
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().lower()

_c = {}
def berkas_entitas(kode):
    fs = sorted(glob.glob(os.path.join(SH, kode + "__*.txt"))) + sorted(glob.glob(os.path.join(ENT, kode + "_*.txt")))
    return fs

def baca(p):
    if p not in _c:
        t = open(p, encoding="utf-8", errors="replace").read()
        L = t.split("\n")
        url = ""
        if L and L[0].startswith("Sumber:"):
            url = L[0].replace("Sumber:", "", 1).strip()
        else:
            for l in L[:15]:
                if l.startswith("Arsip situs:") or l.startswith("URL:"):
                    url = l.split(":", 1)[1].strip(); break
        _c[p] = (t, nz(t), L, url)
    return _c[p]

def cocok_kutipan(kut, nt):
    q = nz(kut)
    if len(q) >= 15 and q in nt:
        return True
    parts = [x.strip() for x in re.split(r"\.\.\.|…", q) if len(x.strip()) >= 15]
    return bool(parts) and all(x in nt for x in parts)

def cocok_pola(pola, L):
    after, parts = 0, []
    for pat in pola:
        if not pat:
            return None
        hit = None
        for i in range(after + 1, len(L)):
            l = L[i].strip()
            try:
                if re.search(pat, l):
                    hit = (i, l[:300].rsplit(" ", 1)[0] if len(l) > 300 else l); break
            except re.error:
                if pat in l:
                    hit = (i, l); break
        if not hit:
            return None
        after = hit[0]; parts.append(hit[1])
    k = " ... ".join(parts)
    return k if len(k) >= 15 else None

hasil = collections.defaultdict(dict)   # kode -> isian -> fakta
alt = collections.defaultdict(list)
belum = []
stat = collections.Counter()
for f in d["fakta"]:
    kode, isian = f["kode"], f["isian"]
    fs = berkas_entitas(kode)
    lama = os.path.basename(f["berkas_lama"] or "")
    urut = sorted(fs, key=lambda p: (os.path.basename(p).lower() != lama.lower(), p))
    dapat = None
    for p in urut:
        t, nt, L, url = baca(p)
        if f["kutipan"]:
            if cocok_kutipan(f["kutipan"], nt):
                dapat = (p, f["kutipan"], url); break
        elif f["pola"]:
            k = cocok_pola(f["pola"], L)
            if k:
                dapat = (p, k, url); break
    if not dapat:
        stat["belum"] += 1
        belum.append(f); continue
    p, kut, url = dapat
    rel = os.path.basename(p)
    stat["cocok_berkas_sama" if rel.lower() == lama.lower() else "cocok_berkas_lain"] += 1
    rec = {"isi": f["isi"], "kutipan": kut, "berkas": rel, "url": url or f.get("url_lama", ""),
           "asal": "pulihan %s (%s), kutipan dicocokkan ulang %s" % (f["batch"], f["skrip"], "ke berkas yang sama" if rel.lower() == lama.lower() else "ke berkas baru")}
    if isian in hasil[kode]:
        alt[kode].append({"isian": isian, **rec})
        # simpan sebagai isian tambahan bernomor agar informasi tidak hilang
        n = 2
        while f"{isian}_{n}" in hasil[kode]:
            n += 1
        hasil[kode][f"{isian}_{n}"] = rec
    else:
        hasil[kode][isian] = rec

meta = collections.defaultdict(lambda: {"masih_kosong": [], "penelusuran": {}, "catatan": []})
for m in d["meta"]:
    k = m["kode"]
    if not k:
        continue
    meta[k]["masih_kosong"] = sorted(set(meta[k]["masih_kosong"]) | set(m.get("masih_kosong") or []))
    for i, v in (m.get("penelusuran") or {}).items():
        if isinstance(v, list):
            meta[k]["penelusuran"].setdefault(i, []).extend(v)
    if m.get("catatan"):
        meta[k]["catatan"].append(m["batch"] + ": " + m["catatan"])
ent = []
for kode in sorted(hasil):
    ent.append({"kode": kode, "fakta": hasil[kode], "masih_kosong": meta[kode]["masih_kosong"],
                "penelusuran": meta[kode]["penelusuran"], "catatan": " | ".join(meta[kode]["catatan"])[:3000]})
json.dump({"batch": "P1_pulih", "keterangan": "Fakta putaran R3-R5 (6-7 Des 2026) yang dipulihkan dari transkrip lalu dicocokkan ulang ke berkas sumber hasil rayapan ulang.", "entitas": ent},
          open(os.path.join(K, "isian_profil", "isian_P1_pulih.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
per = collections.defaultdict(list)
for f in belum:
    per[f["kode"]].append({k: f[k] for k in ("isian", "isi", "kutipan", "berkas_lama", "url_lama", "pola", "batch")})
json.dump(per, open(os.path.join(K, "fakta_pulih", "belum_cocok.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(dict(stat), "entitas dengan fakta cocok", len(hasil), "entitas dengan fakta belum cocok", len(per))
jenis = collections.Counter(re.sub(r"^[SG]\d{3}_+", "", f["berkas_lama"]).split("_")[0] + ("_" + re.sub(r"^[SG]\d{3}_+", "", f["berkas_lama"]).split("_")[1] if re.sub(r"^[SG]\d{3}_+", "", f["berkas_lama"]).startswith("r3_") else "") for f in belum)
print("belum cocok menurut jenis berkas lama:", jenis.most_common(12))
