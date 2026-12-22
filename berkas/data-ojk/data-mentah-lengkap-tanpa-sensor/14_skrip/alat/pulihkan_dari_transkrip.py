# Memulihkan berkas scratchpad sesi lama dari transkrip Claude Code, langsung ke disk.
# Diputar ulang menurut waktu: Write, Edit, heredoc Bash (cat > berkas <<'EOF'), sed -i 's/a/b/',
# cp di dalam scratchpad, dan tambalan Python (python - <<'EOF' ... s.replace(...) ... open(p,'w').write(s)).
# Pakai: python -I pulihkan_dari_transkrip.py <folder_proyek_claude> <id_sesi> <folder_keluaran> <python.exe>
import json, sys, os, glob, csv, re, subprocess, shutil, tempfile

proj, sesi, keluar, PYX = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
AKAR = r"c:\users\arche\appdata\local\temp\claude\038b86d2da2ad2fd\e04648be-d60e-4b3c-88f7-b4d82df24a62\scratchpad"
AKAR_VARIAN = ["C:/Users/arche/AppData/Local/Temp/claude/038b86d2da2ad2fd/e04648be-d60e-4b3c-88f7-b4d82df24a62/scratchpad",
               "/c/Users/arche/AppData/Local/Temp/claude/038b86d2da2ad2fd/e04648be-d60e-4b3c-88f7-b4d82df24a62/scratchpad",
               r"C:\Users\arche\AppData\Local\Temp\claude\038b86d2da2ad2fd\e04648be-d60e-4b3c-88f7-b4d82df24a62\scratchpad",
               r"C:\\Users\\arche\\AppData\\Local\\Temp\\claude\\038b86d2da2ad2fd\\e04648be-d60e-4b3c-88f7-b4d82df24a62\\scratchpad"]

def norm(p):
    p = p.strip().strip('"').strip("'")
    p = p.replace("/", "\\")
    m = re.match(r"^\\([a-zA-Z])\\(.*)$", p)
    if m:
        p = m.group(1) + ":\\" + m.group(2)
    return os.path.normpath(p).lower() if p else p

RE_SP = re.compile(r'(?m)(?:^|;)\s*(?:export\s+)?SP=("([^"]*)"|\'([^\']*)\'|(\S+))')
RE_CD = re.compile(r'(?:^|[;&\n(])\s*cd\s+("([^"]+)"|\'([^\']+)\'|([^\s;&]+))')
RE_HD = re.compile(r"cat\s*>\s*(\"[^\"]+\"|'[^']+'|[^\s<]+)\s*<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\2[ \t]*(?=\n|$)", re.S)
RE_HD2 = re.compile(r"cat\s*<<-?\s*['\"]?(\w+)['\"]?\s*>\s*(\"[^\"]+\"|'[^']+'|[^\s]+)[^\n]*\n(.*?)\n\1[ \t]*(?=\n|$)", re.S)
RE_SED = re.compile(r"sed\s+-i\s+(?:-E\s+)?'([^']*)'\s+(\"[^\"]+\"|[^\s;&|]+)")
RE_PYHD = re.compile(r"(?:python[\w.]*|\$PY\"?|\$\{PY\}\"?)\s+(?:-[A-Za-z]+\s+)*-\s*<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\1[ \t]*(?=\n|$)", re.S)
RE_CP = re.compile(r"(?:^|[;&\n])\s*cp\s+(?:-\w+\s+)*(\"[^\"]+\"|[^\s;&]+)\s+(\"[^\"]+\"|[^\s;&]+)")

def resolve(p, sp, cwd):
    p = p.strip().strip('"').strip("'")
    if sp:
        p = p.replace("${SP}", sp).replace("$SP", sp)
    if not re.match(r"^([a-zA-Z]:|/[a-zA-Z]/|\\)", p) and cwd:
        p = cwd.rstrip("/\\") + "/" + p
    return norm(p)

def sed_ops(skrip):
    ops = []
    for bag in re.split(r";\s*(?=s/)", skrip):
        bag = bag.strip()
        if not bag.startswith("s/"):
            return None
        bagian = re.split(r"(?<!\\)/", bag[2:])
        if len(bagian) < 3:
            return None
        pola, ganti, flag = bagian[0], bagian[1], bagian[2]
        ops.append((pola.replace("\\/", "/"), ganti.replace("\\/", "/").replace("&", "\\g<0>"), "g" in flag))
    return ops

berkas_jsonl = [os.path.join(proj, sesi + ".jsonl")] + sorted(glob.glob(os.path.join(proj, sesi, "subagents", "*.jsonl")))
aksi, lihat = [], set()
for fj in berkas_jsonl:
    ts_akhir = ""
    with open(fj, encoding="utf-8", errors="replace") as f:
        for no, baris in enumerate(f):
            m = re.search(r'"timestamp":"([^"]+)"', baris)
            if m:
                ts_akhir = m.group(1)
            if '"tool_use"' not in baris or "scratchpad" not in baris:
                continue
            try:
                d = json.loads(baris)
            except Exception:
                continue
            ts = d.get("timestamp") or ts_akhir
            isi = (d.get("message") or {}).get("content")
            if not isinstance(isi, list):
                continue
            for k, b in enumerate(isi):
                if not isinstance(b, dict) or b.get("type") != "tool_use":
                    continue
                bid = b.get("id") or f"{fj}:{no}:{k}"
                if bid in lihat:
                    continue
                lihat.add(bid)
                nama, inp = b.get("name"), b.get("input") or {}
                tag = (ts, os.path.basename(fj), no, k)
                if nama in ("Write", "Edit"):
                    fp = norm(inp.get("file_path", ""))
                    if fp.startswith(AKAR):
                        aksi.append(tag + (nama, fp, inp))
                elif nama == "Bash":
                    cmd = inp.get("command", "")
                    m = RE_SP.search(cmd)
                    sp = (m.group(2) or m.group(3) or m.group(4)) if m else None
                    m = RE_CD.search(cmd)
                    cwd = (m.group(2) or m.group(3) or m.group(4)) if m else None
                    if cwd and sp:
                        cwd = cwd.replace("${SP}", sp).replace("$SP", sp)
                    sub = []
                    for h in RE_HD.finditer(cmd):
                        sub.append((h.start(), "Heredoc", resolve(h.group(1), sp, cwd), {"content": h.group(3) + "\n"}))
                    for h in RE_HD2.finditer(cmd):
                        sub.append((h.start(), "Heredoc", resolve(h.group(2), sp, cwd), {"content": h.group(3) + "\n"}))
                    for s in RE_SED.finditer(cmd):
                        sub.append((s.start(), "Sed", resolve(s.group(2), sp, cwd), {"skrip": s.group(1)}))
                    for c in RE_CP.finditer(cmd):
                        a1, a2 = resolve(c.group(1), sp, cwd), resolve(c.group(2), sp, cwd)
                        if a1.startswith(AKAR) and a2.startswith(AKAR) and "*" not in a1:
                            sub.append((c.start(), "Cp", a2, {"dari": a1}))
                    for h in RE_PYHD.finditer(cmd):
                        kode = h.group(2)
                        if ".replace(" in kode and "write(" in kode and not re.search(r"subprocess|urlopen|requests|sync_playwright|curl", kode):
                            sub.append((h.start(), "PyPatch", AKAR + "\\__patch__", {"kode": kode, "sp": sp, "cwd": cwd}))
                    for pos, jenis, fp, data in sorted(sub, key=lambda x: x[0]):
                        if fp.startswith(AKAR):
                            aksi.append(tag + (jenis, fp, data))

aksi.sort(key=lambda a: (a[0], a[1], a[2], a[3]))
if os.path.isdir(keluar):
    shutil.rmtree(keluar)
os.makedirs(keluar)
KEL = os.path.abspath(keluar)
# benih: berkas yang dulu masuk scratchpad lewat salinan dari luar (argumen ke-5 = folder benih, susunan relatif sama)
if len(sys.argv) > 5 and os.path.isdir(sys.argv[5]):
    for f2 in glob.glob(os.path.join(sys.argv[5], "**", "*"), recursive=True):
        if os.path.isfile(f2):
            t2 = os.path.join(KEL, os.path.relpath(f2, sys.argv[5]))
            os.makedirs(os.path.dirname(t2), exist_ok=True)
            shutil.copyfile(f2, t2)
log, asal = [], {}

def jalur(rel):
    return os.path.join(KEL, rel)

for ts, sumber, no, k, nama, fp, inp in aksi:
    rel = fp[len(AKAR):].lstrip("\\")
    p = jalur(rel)
    if nama in ("Write", "Heredoc"):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8", newline="").write(inp.get("content", ""))
        asal[rel] = (ts, sumber, nama)
        log.append((ts, sumber, nama, rel, "ok"))
        continue
    if nama == "Cp":
        src = jalur(inp["dari"][len(AKAR):].lstrip("\\"))
        if os.path.isfile(src):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            shutil.copyfile(src, p)
            asal[rel] = (ts, sumber, "Cp")
            log.append((ts, sumber, nama, rel, "ok"))
        else:
            log.append((ts, sumber, nama, rel, "gagal: sumber cp tidak ada"))
        continue
    if nama == "PyPatch":
        kode = inp["kode"]
        for v in AKAR_VARIAN:
            kode = kode.replace(v, KEL.replace("\\", "/"))
        if inp.get("sp"):
            kode = kode.replace(inp["sp"], KEL.replace("\\", "/"))
        cwd = inp.get("cwd") or ""
        cwd_n = norm(cwd) if cwd else ""
        run_cwd = jalur(cwd_n[len(AKAR):].lstrip("\\")) if cwd_n.startswith(AKAR) else KEL
        if not os.path.isdir(run_cwd):
            run_cwd = KEL
        sebelum = {}
        for f2 in glob.glob(os.path.join(KEL, "**", "*.*"), recursive=True):
            try:
                sebelum[f2] = os.path.getmtime(f2), os.path.getsize(f2)
            except OSError:
                pass
        tmp = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8")
        tmp.write(kode)
        tmp.close()
        try:
            r = subprocess.run([PYX, "-I", tmp.name], cwd=run_cwd, capture_output=True, timeout=60)
            st = "ok" if r.returncode == 0 else "galat: " + r.stderr.decode("utf-8", "replace").strip().splitlines()[-1][:120] if r.stderr else "galat"
        except Exception as e:
            st = "galat: " + str(e)[:100]
        os.unlink(tmp.name)
        diubah = []
        for f2 in glob.glob(os.path.join(KEL, "**", "*.*"), recursive=True):
            try:
                s2 = os.path.getmtime(f2), os.path.getsize(f2)
            except OSError:
                continue
            if sebelum.get(f2) != s2:
                diubah.append(os.path.relpath(f2, KEL))
        log.append((ts, sumber, nama, ";".join(diubah) or "(tidak ada berkas berubah)", st))
        continue
    if not os.path.isfile(p):
        log.append((ts, sumber, nama, rel, "gagal: berkas dasar tidak ada di transkrip"))
        continue
    lama = open(p, encoding="utf-8", newline="").read()
    if nama == "Edit":
        o, n = inp.get("old_string", ""), inp.get("new_string", "")
        if o not in lama:
            log.append((ts, sumber, nama, rel, "gagal: old_string tidak ditemukan"))
            continue
        baru = lama.replace(o, n) if inp.get("replace_all") else lama.replace(o, n, 1)
    else:
        ops = sed_ops(inp["skrip"])
        if not ops:
            log.append((ts, sumber, nama, rel, "gagal: sed tidak dikenali: " + inp["skrip"][:80]))
            continue
        baru = lama
        try:
            for pola, ganti, g in ops:
                baru = re.sub(pola, ganti, baru, count=0 if g else 1, flags=re.M)
        except re.error as e:
            log.append((ts, sumber, nama, rel, "gagal: regex " + str(e)))
            continue
    open(p, "w", encoding="utf-8", newline="").write(baru)
    log.append((ts, sumber, nama, rel, "ok" if baru != lama else "ok: tanpa perubahan"))

with open(os.path.join(KEL, "_log_pemulihan.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["waktu", "transkrip", "alat", "berkas", "status"])
    w.writerows(log)
from collections import Counter
print("aksi", len(aksi), Counter(a[4] for a in aksi))
print("status", Counter((l[2], l[4][:5]) for l in log))
for l in log:
    if l[2] == "PyPatch":
        print(" PATCH", l[0][:16], l[4][:60], l[3][:150])
