# OCR PDF resmi berupa gambar. Teks = sumber_halaman/<nama>_ocr.txt (baris tabel disusun ulang menurut posisi); PDF asli tetap menjadi bukti.
# Pakai: python -I ocr_pdf.py <K> <i/n> [maks_halaman]
import sys, os, json, re, glob, hashlib, subprocess, shutil, tempfile, time
sys.stdout.reconfigure(encoding='utf-8'); import fitz
fitz.TOOLS.mupdf_display_errors(False)
K = sys.argv[1]; bi, bn = map(int, sys.argv[2].split('/')); MAKS = int(sys.argv[3]) if len(sys.argv) > 3 else 60
SH = os.path.join(K, 'sumber_halaman'); PS = os.path.join(K, 'alat', 'ocr_windows.ps1')
asli = {}
for k, v in json.load(open(os.path.join(K, 'tugas_r3', 'log_dok_resmi.json'), encoding='utf-8')).items():
    for x in v.get('dokumen', []):
        if x.get('teks') and x.get('pdf'): asli[x['teks']] = os.path.join(K, x['pdf'])
for f in glob.glob(os.path.join(K, 'browser', 'log_situs_*.json')):
    for k, v in json.load(open(f, encoding='utf-8')).items():
        for x in v.get('pdf', []):
            if x.get('teks') and x.get('pdf'): asli[x['teks']] = os.path.join(K, x['pdf'])
for p in glob.glob(os.path.join(K, 'mentah', '*', '*.pdf')):
    asli.setdefault(os.path.splitext(os.path.basename(p))[0] + '.txt', p)
def baris(kata):
    ks = sorted(kata, key=lambda w: w[2] + w[4] / 2); L = []
    for w in ks:
        c = w[2] + w[4] / 2
        if L and abs(c - L[-1][0]) < max(7, w[4] * 0.55): L[-1][1].append(w); L[-1][0] = (L[-1][0] * (len(L[-1][1]) - 1) + c) / len(L[-1][1])
        else: L.append([c, [w]])
    out = []
    for _, ws in L:
        ws.sort(key=lambda w: w[1]); s = ''; ujung = None
        for w in ws:
            s += ('' if ujung is None else '   ' if w[1] - ujung > w[4] * 1.6 else ' ') + w[0]; ujung = w[1] + w[3]
        out.append(s)
    return '\n'.join(out)
items = [b for b in sorted(asli) if os.path.isfile(asli[b])]
for b in [x for i, x in enumerate(items) if i % bn == bi]:
    tf = os.path.join(SH, b[:-4] + '_ocr.txt')
    if os.path.isfile(tf) or not os.path.isfile(os.path.join(SH, b)): continue
    try: d = fitz.open(asli[b])
    except Exception: continue
    perlu = [i for i in range(min(len(d), MAKS)) if len(d[i].get_text().strip()) < 60 and (d[i].get_images() or len(d[i].get_drawings()) > 20)]
    if not perlu: d.close(); continue
    tmp = tempfile.mkdtemp(prefix='ocr_'); t0 = time.time()
    for i in perlu:
        r = d[i].rect; z = min(220 / 72, 4200 / max(r.width, r.height)); d[i].get_pixmap(matrix=fitz.Matrix(z, z), colorspace=fitz.csGRAY).save(os.path.join(tmp, f'{i:04d}.png'))
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', PS, '-Folder', tmp], capture_output=True, timeout=1500)
    bag = []; n = 0
    for i in range(min(len(d), MAKS)):
        js = os.path.join(tmp, f'{i:04d}.json')
        if os.path.isfile(js):
            kt = json.load(open(js, encoding='utf-8-sig')).get('kata', []); kt = [kt] if kt and isinstance(kt[0], str) else kt
            t = baris(kt); n += len(t)
        else: t = d[i].get_text().strip()
        bag.append(f'--- Halaman {i + 1} ---\n{t}')
    hal = len(d); d.close(); shutil.rmtree(tmp, ignore_errors=True)
    url = open(os.path.join(SH, b), encoding='utf-8', errors='ignore').readline().strip()
    open(tf, 'w', encoding='utf-8').write(f"{url}\nTeks hasil OCR (Windows OCR en-US, {time.strftime('%Y-%m-%d')}) dari PDF asli: {os.path.relpath(asli[b], K).replace(chr(92), '/')} sha256 {hashlib.sha256(open(asli[b], 'rb').read()).hexdigest()}\n\n" + '\n\n'.join(bag) + '\n')
    print(b, 'hal', hal, 'di-OCR', len(perlu), 'karakter', n, 'detik', round(time.time() - t0), flush=True)
print('SELESAI')
