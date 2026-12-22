# Panen fakta putaran R3-R5 (6-7 Des 2026) dari skrip data yang dipulihkan dari transkrip.
# Skrip data dijalankan dengan fungsi tiruan: tidak ada berkas sumber yang dibaca; yang dicatat hanya isi, kutipan,
# nama berkas sumber lama, url lama (kalau tertulis), dan pola (untuk skrip yang memetik kutipan dengan regex).
# Pakai: python -I panen_fakta.py <folder_pulih_sp> <folder_pulih_hasil_alat> <keluaran.json>
import os, sys, json, re, glob, ast, traceback
sys.stdout.reconfigure(encoding="utf-8")
P, HA, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FAKTA, META, GALAT = [], [], []
KODE = re.compile(r"^[SG]\d{3}$")

def kode_dari(nama):
    m = re.search(r"([sg]\d{3})", os.path.basename(nama), re.I)
    return m.group(1).upper() if m else ""

def tambah(batch, src, kode, field, isi, kut="", berkas="", url="", pola=None):
    kode = (kode or kode_dari(berkas)).upper()
    if not KODE.match(kode) or not field:
        return
    FAKTA.append({"batch": batch, "skrip": os.path.relpath(src, P).replace("\\", "/"), "kode": kode, "isian": field,
                  "isi": isi or "", "kutipan": kut or "", "berkas_lama": berkas or "", "url_lama": url or "",
                  "pola": pola or []})

def meta(batch, src, kode, kosong=None, pen=None, cat=""):
    META.append({"batch": batch, "skrip": os.path.relpath(src, P).replace("\\", "/"), "kode": (kode or "").upper(),
                 "masih_kosong": kosong or [], "penelusuran": pen or {}, "catatan": cat or ""})

STUB_NAMES = ["F", "w", "E", "save", "save_ent", "ent", "fact", "kutip", "src", "check", "lines", "url", "url_of",
              "pen", "seg", "load"]

def siapkan(src_text):
    # hilangkan impor modul pembantu lokal dan definisi yang akan diganti fungsi tiruan
    t = re.sub(r"(?m)^\s*from\s+(lib|r4lib|r5lib|h)\s+import\s+.*$", "", src_text)
    t = re.sub(r"(?m)^\s*import\s+(lib|r4lib|r5lib|h)\s*$", "", t)
    t = re.sub(r"(?m)^\s*sys\.path\.insert\(.*$", "", t)
    t = re.sub(r"(?m)^(\s*)sys\.stdout\.reconfigure\(.*$", r"\1pass", t)
    for n in STUB_NAMES:
        t = re.sub(r"(?m)^(\s*)def\s+%s\s*\(" % n, r"\1def _asli_%s(" % n, t)
        t = re.sub(r"(?m)^(\s*)class\s+%s\b" % n, r"\1class _Asli_%s" % n, t)
    return t

def jalankan(path, ns, saring_ast=False):
    t = siapkan(open(path, encoding="utf-8").read())
    if saring_ast:
        tree = ast.parse(t)
        keep = []
        for node in tree.body:
            seg_ = ast.get_source_segment(t, node) or ""
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)):
                continue
            if re.search(r"\bopen\(|json\.load|os\.makedirs|json\.dump|glob\.", seg_):
                continue
            keep.append(node)
        ns.setdefault("__name__", "panen"); ns.setdefault("__file__", path)
        ns.setdefault("os", os); ns.setdefault("re", re); ns.setdefault("json", json); ns.setdefault("sys", sys)
        for node in keep:
            try:
                exec(compile(ast.Module(body=[node], type_ignores=[]), path, "exec"), ns)
            except Exception:
                pass
        return ns
    code = compile(t, path, "exec")
    ns.setdefault("__name__", "panen"); ns.setdefault("__file__", path)
    ns.setdefault("os", os); ns.setdefault("re", re); ns.setdefault("json", json); ns.setdefault("sys", sys)
    exec(code, ns)
    return ns

def coba(batch, path, fn):
    try:
        fn()
    except Exception as e:
        GALAT.append({"batch": batch, "skrip": os.path.relpath(path, P), "galat": repr(e)[:300]})

# 1. r4w/e_<kode>.py -> F=[(isian,isi,berkas,kutipan)], K, P, C
for p in sorted(glob.glob(os.path.join(P, "r4w", "e_*.py"))):
    def f1(p=p):
        ns = jalankan(p, {})
        k = kode_dari(p)
        for x in ns.get("F", []):
            tambah("R4_6", p, k, x[0], x[1], x[3], x[2])
        meta("R4_6", p, k, ns.get("K"), ns.get("P"), ns.get("C", ""))
    coba("R4_6", p, f1)

# 2. r4w/e1..e10.py -> build() memakai kelas E(kode,nama,...).F(isian,isi,berkas,kutipan)
class EStub:
    def __init__(s, kode, nama, catatan="", kosong=None, pen=None):
        s.kode, s.catatan, s.kosong, s.pen, s.fak = kode, catatan, kosong, pen, []
    def F(s, field, isi, berkas, kut):
        s.fak.append((field, isi, berkas, kut))
for p in sorted(glob.glob(os.path.join(P, "r4w", "e[0-9]*.py"))):
    def f2(p=p):
        ns = jalankan(p, {"E": EStub, "F": None})
        r = ns["build"]()
        for e in (r if isinstance(r, list) else [r]):
            for x in e.fak:
                tambah("R4_8", p, e.kode, x[0], x[1], x[3], x[2])
            meta("R4_8", p, e.kode, e.kosong, e.pen, e.catatan)
    coba("R4_8", p, f2)

# 3. r4work/facts_NN.py -> a(K,isian,isi,berkas,kutipan); META
for p in sorted(glob.glob(os.path.join(P, "r4work", "facts_*.py"))):
    def f3(p=p):
        ns = jalankan(p, {})
        for x in ns.get("F", ns.get("FACTS", [])):
            tambah("R4_5", p, x[0], x[1], x[2], x[4], x[3])
        for k, v in (ns.get("META") or {}).items():
            meta("R4_5", p, k, v.get("kosong") or v.get("masih_kosong"), v.get("penelusuran") or v.get("pen"), v.get("catatan", ""))
    coba("R4_5", p, f3)

# 4. r4work/e_<kode>.py dan sumber_halaman/e_s054.py -> build() dengan F(isi,kutipan,berkas)
def F_ikb(isi, kut, b, *x):
    return {"isi": isi, "kutipan": kut, "berkas": b}
for p in sorted(glob.glob(os.path.join(P, "r4work", "e_*.py")) + glob.glob(os.path.join(P, "sumber_halaman", "e_*.py"))):
    def f4(p=p):
        ns = jalankan(p, {"F": F_ikb})
        r = ns["build"]() if "build" in ns else None
        k = kode_dari(p)
        if isinstance(r, dict):
            fk = r.get("fakta", r)
            for fld, v in fk.items():
                if isinstance(v, dict) and "isi" in v:
                    tambah("R4_1", p, r.get("kode", k), fld, v["isi"], v.get("kutipan"), v.get("berkas"))
            meta("R4_1", p, r.get("kode", k), r.get("masih_kosong"), r.get("penelusuran"), r.get("catatan", ""))
    coba("R4_1", p, f4)

# 5. w/e*.py -> F(isi,berkas,*pola) + E(kode,nama,fakta,kosong,pen,cat)
def F_w(isi, f, *specs):
    pola = [s if isinstance(s, str) else s[0] for s in specs]
    return {"isi": isi, "kutipan": "", "berkas": f, "pola": pola}
for p in sorted(glob.glob(os.path.join(P, "w", "e*.py"))):
    def f5(p=p):
        tangkap = []
        def E_w(kode, nama, fakta, kosong, pen, cat):
            tangkap.append((kode, fakta, kosong, pen, cat))
        ns = jalankan(p, {"F": F_w, "E": E_w, "url": lambda f: "", "lines": lambda f: [""], "OUT": []})
        for kode, fakta, kosong, pen, cat in tangkap:
            for fld, v in fakta.items():
                if isinstance(v, dict):
                    tambah("R4_7", p, kode, fld, v["isi"], "", v["berkas"], pola=v.get("pola"))
            meta("R4_7", p, kode, kosong, pen, cat)
    coba("R4_7", p, f5)

# 6. w_n3/e_<kode>.py -> D={"F":[(isian,isi,berkas,kutipan)], ...}
for p in sorted(glob.glob(os.path.join(P, "w_n3", "e_*.py"))):
    def f6(p=p):
        ns = jalankan(p, {})
        D = ns.get("D", {})
        k = kode_dari(p)
        for x in D.get("F", []):
            tambah("R4_3", p, k, x[0], x[1], x[3], x[2])
        meta("R4_3", p, k, D.get("K"), D.get("P"), D.get("C", ""))
    coba("R4_3", p, f6)

# 7. specs3/<kode>.py -> SPEC=[(isian,berkas,kutipan,isi)]
for p in sorted(glob.glob(os.path.join(P, "specs3", "*.py"))):
    def f7(p=p):
        ns = jalankan(p, {})
        k = kode_dari(p)
        for x in ns.get("SPEC", []):
            tambah("R4_4", p, k, x[0], x[3], x[2], x[1])
        meta("R4_4", p, k, ns.get("K") or ns.get("KOSONG"), ns.get("P") or ns.get("PEN"), ns.get("C") or ns.get("CAT", ""))
    coba("R4_4", p, f7)

# 8. spec_py/*.py -> w({'kode','fakta':{isian:F(isi,kutipan,berkas)}})
for p in sorted(glob.glob(os.path.join(P, "spec_py", "*.py"))):
    if os.path.basename(p) in ("h.py", "s2.py"):
        continue
    def f8(p=p):
        tangkap = []
        ns = jalankan(p, {"w": tangkap.append, "F": F_ikb, "pen": lambda keys, files: {k: files for k in keys}})
        for e in tangkap:
            for fld, v in (e.get("fakta") or {}).items():
                if isinstance(v, dict):
                    tambah("R4_2", p, e.get("kode"), fld, v.get("isi"), v.get("kutipan"), v.get("berkas"))
            meta("R4_2", p, e.get("kode"), e.get("masih_kosong"), e.get("penelusuran"), e.get("catatan", ""))
    coba("R4_2", p, f8)

# 9. tugas_r3/alat_r5/e*.py -> save_ent(kode,nama,{isian:(isi,kutipan,berkas[,url])},kosong,pen,cat)
for p in sorted(glob.glob(os.path.join(P, "tugas_r3", "alat_r5", "e*.py"))):
    if os.path.basename(p) == "ex.py":
        continue
    def f9(p=p):
        def save_ent(kode, nama, fakta, kosong=None, pen=None, cat=""):
            for fld, v in fakta.items():
                if v:
                    tambah("R5_1", p, kode, fld, v[0], v[1], v[2], v[3] if len(v) > 3 else "")
            meta("R5_1", p, kode, kosong, pen, cat)
        jalankan(p, {"save_ent": save_ent, "check": lambda *a: None, "lines": lambda b: [""], "url": lambda *a: ""})
    coba("R5_1", p, f9)

# 10. build_r4_9.py / build_r4_10.py -> ent(kode,{isian:(berkas,isi,kutipan)},kosong,pen,catatan)
for p, b in ((os.path.join(P, "build_r4_9.py"), "R4_9"), (os.path.join(P, "build_r4_10.py"), "R4_10")):
    def f10(p=p, b=b):
        def ent(kode, facts, kosong=None, pen=None, catatan=""):
            for fld, v in facts.items():
                tambah(b, p, kode, fld, v[1], v[2], v[0])
            meta(b, p, kode, kosong, pen, catatan)
        ns = jalankan(p, {"ent": ent, "fact": lambda *a: None, "ents": [],
                          "F": lambda isi, berkas, kut: {"isi": isi, "kutipan": kut, "berkas": berkas}}, saring_ast=True)
        for e in ns.get("ents", []):
            for fld, v in (e.get("fakta") or {}).items():
                if isinstance(v, dict):
                    tambah(b, p, e.get("kode"), fld, v.get("isi"), v.get("kutipan"), v.get("berkas"))
            meta(b, p, e.get("kode"), e.get("masih_kosong"), e.get("penelusuran"), e.get("catatan", ""))
    coba(b, p, f10)

# 11. R3_2 entri_r3_2.py dan R3_3 data_isian.py -> ENTITAS=[{kode,fakta:{isian:{isi,kutipan,berkas,url}}}]
for p, b in ((os.path.join(P, "tugas_r3", "alat_2", "entri_r3_2.py"), "R3_2"), (os.path.join(P, "tugas_r3", "alat_3", "data_isian.py"), "R3_3")):
    def f11(p=p, b=b):
        ns = jalankan(p, {})
        for e in ns.get("ENTITAS", []):
            for fld, v in (e.get("fakta") or {}).items():
                tambah(b, p, e.get("kode"), fld, v.get("isi"), v.get("kutipan"), v.get("berkas"), v.get("url", ""))
            meta(b, p, e.get("kode"), e.get("masih_kosong"), e.get("penelusuran"), e.get("catatan", ""))
    coba(b, p, f11)

# 12. R3_5 bangun.py -> kutip(berkas,pola) ; fakta[(kode,isian)]={isi,kutipan,berkas,url}
p = os.path.join(P, "tugas_r3", "alat_5", "bangun.py")
def f12(p=p):
    ns = jalankan(p, {"kutip": lambda name, pola: (pola, ""), "src": lambda name: ("", "")}, saring_ast=True)
    for (kode, fld), v in ns.get("fakta", {}).items():
        tambah("R3_5", p, kode, fld, v.get("isi"), "", v.get("berkas"), pola=[v.get("kutipan", "")])
coba("R3_5", p, f12)

# 13. JSON utuh: isian_r3_1.json dan hasil Read yang tercetak (R3_1, R3_3, R3_8)
def dari_json(d, src, b0=None):
    b = d.get("batch") or b0
    for e in d.get("entitas", []):
        for fld, v in (e.get("fakta") or {}).items():
            if isinstance(v, dict):
                tambah(b, src, e.get("kode"), fld, v.get("isi"), v.get("kutipan"), v.get("berkas"), v.get("url", ""))
        meta(b, src, e.get("kode"), e.get("masih_kosong"), e.get("penelusuran"), e.get("catatan", ""))
for p in glob.glob(os.path.join(P, "isian_profil", "*.json")):
    coba("json", p, lambda p=p: dari_json(json.load(open(p, encoding="utf-8")), p))
for p in glob.glob(os.path.join(HA, "*.txt")):
    t = open(p, encoding="utf-8").read()
    if '"batch"' not in t:
        continue
    t2 = "\n".join(re.sub(r"^\s*\d+\t", "", l) for l in t.split("\n"))
    i = t2.find("{")
    try:
        d = json.loads(t2[i:])
    except Exception:
        try:
            d = json.JSONDecoder().raw_decode(t2[i:])[0]
        except Exception as e:
            GALAT.append({"batch": "cetak", "skrip": p, "galat": repr(e)[:200]}); continue
    dari_json(d, p)

# buang duplikat persis (isian dari dua sumber yang sama)
lihat, unik = set(), []
for f in FAKTA:
    if "<" in (f["batch"] or ""):
        continue
    key = (f["kode"], f["isian"], f["isi"][:200], f["berkas_lama"])
    if key in lihat:
        continue
    lihat.add(key); unik.append(f)
json.dump({"fakta": unik, "meta": META, "galat": GALAT}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print("fakta", len(unik), "entitas", len({f["kode"] for f in unik}), "galat", len(GALAT))
print(Counter(f["batch"] for f in unik))
for g in GALAT[:25]:
    print("GALAT", g)
