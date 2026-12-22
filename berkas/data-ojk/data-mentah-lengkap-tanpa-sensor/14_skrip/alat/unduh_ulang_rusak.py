# Unduh ulang PDF resmi yang terpotong (0 halaman): Wayback id_, lalu URL asli, lalu tangkapan Wayback lain. Diterima hanya bila PDF terbuka utuh.
import sys, os, json, re, subprocess, time, hashlib, urllib.parse
sys.stdout.reconfigure(encoding='utf-8'); import fitz
fitz.TOOLS.mupdf_display_errors(False)
K = sys.argv[1]; SH = os.path.join(K, 'sumber_halaman'); DOK = os.path.join(K, 'dokumen_resmi'); hasil = {}
def hal(p):
    try:
        d = fitz.open(p); n = len(d); ok = n > 0 and bool(d[n - 1].get_contents() or d[n - 1].get_images()); d.close(); return n if ok else 0
    except Exception: return 0
def unduh(u, fp):
    for t in range(2):
        subprocess.run(['curl', '-s', '-L', '--retry', '2', '-m', '420', '-A', 'Mozilla/5.0', '-o', fp, u], capture_output=True)
        if os.path.isfile(fp) and open(fp, 'rb').read(5) == b'%PDF-' and hal(fp): return True
        time.sleep(8)
    return False
asli = {}
for k, v in json.load(open(os.path.join(K, 'tugas_r3', 'log_dok_resmi.json'), encoding='utf-8')).items():
    for x in v.get('dokumen', []):
        if x.get('teks') and x.get('pdf'): asli[x['teks']] = os.path.join(K, x['pdf'])
for b, p in asli.items():
    if not os.path.isfile(p) or hal(p): continue
    u = open(os.path.join(SH, b), encoding='utf-8', errors='ignore').readline().replace('Sumber:', '').strip()
    m = re.match(r'https?://web\.archive\.org/web/(\d+)[a-z_]*/(.+)$', u); ts, o = (m.group(1), m.group(2)) if m else ('', u)
    fp = p + '.baru'; dari = ''
    urut = ([f'https://web.archive.org/web/{ts}id_/{o}'] if ts else []) + [o]
    r = subprocess.run(['curl', '-s', '-m', '60', 'http://web.archive.org/cdx/search/cdx?url=' + urllib.parse.quote(o, safe='') + '&filter=statuscode:200&fl=timestamp,length&limit=20'], capture_output=True)
    ls = sorted((l.split() for l in r.stdout.decode('utf-8', 'ignore').splitlines() if len(l.split()) == 2 and l.split()[1].isdigit()), key=lambda x: -int(x[1]))
    urut += [f'https://web.archive.org/web/{t}id_/{o}' for t, _ in ls[:3] if t != ts]
    for c in urut:
        if unduh(c, fp): dari = c; break
    if dari:
        os.replace(fp, p); d = fitz.open(p); t = '\n'.join(x.get_text() for x in d); n = len(d); d.close()
        hasil[b] = {'ok': True, 'dari': dari, 'halaman': n, 'karakter': len(t.strip()), 'pdf': os.path.relpath(p, K).replace('\\', '/'), 'sha256': hashlib.sha256(open(p, 'rb').read()).hexdigest()}
        open(os.path.join(SH, b), 'w', encoding='utf-8').write('Sumber: ' + u + '\n\n' + (t.strip() or '[PDF berupa gambar, tanpa lapisan teks]'))
    else:
        if os.path.isfile(fp): os.remove(fp)
        hasil[b] = {'ok': False, 'dicoba': urut}
    print(b, hasil[b], flush=True)
    json.dump(hasil, open(os.path.join(K, 'tugas', 'unduh_ulang.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SELESAI', sum(v['ok'] for v in hasil.values()), 'dari', len(hasil))
