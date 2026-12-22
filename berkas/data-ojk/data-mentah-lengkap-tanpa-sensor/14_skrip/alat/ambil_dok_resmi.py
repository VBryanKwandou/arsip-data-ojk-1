# Ambil dokumen resmi yang dipublikasikan penyelenggara (laporan keuangan, RIPLAY, laporan tahunan/keberlanjutan, TKB)
# dari arsip Wayback domain tiap entitas. PDF asli disimpan sebagai bukti; teks disimpan di sumber_halaman.
import sys, os, re, json, csv, time, subprocess, urllib.parse
import fitz
SP = sys.argv[1]
SH = os.path.join(SP, 'sumber_halaman'); OUT = os.path.join(SP, 'dokumen_resmi')
os.makedirs(OUT, exist_ok=True)
rows = list(csv.DictReader(open(os.environ.get('DATASET_CSV') or os.path.join(SP, 'dataset_90_30', 'dataset_90_sukses_30_gagal.csv'), encoding='utf-8-sig')))
only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
KW = [('lk', r'lapor\w*.{0,12}keuangan|financial.?statement|laporan.?audit|audited|\bLK[_ \-]?20\d\d|neraca|laba.?rugi|keuangan.?tahun|keuangan.?20\d\d'),
      ('riplay', r'riplay|ringkasan.?informasi'),
      ('tahunan', r'laporan.?tahunan|annual.?report|sustainab|keberlanjutan|tata.?kelola|gcg'),
      ('tkb', r'tkb')]
logp = os.path.join(SP, 'tugas_r3', 'log_dok_resmi.json')
log = json.load(open(logp, encoding='utf-8')) if os.path.isfile(logp) else {}

def curl(args, out=None):
    for t in range(4):
        cmd = ['curl', '-s', '-L', '-m', '180', '-A', 'Mozilla/5.0'] + (['-o', out] if out else []) + args
        r = subprocess.run(cmd, capture_output=True)
        s = r.stdout.decode('utf-8', 'ignore') if not out else ''
        bad = (not out and ('Temporarily Offline' in s[:3000] or '429 Too Many' in s[:3000])) or r.returncode not in (0,)
        if out and os.path.isfile(out):
            head = open(out, 'rb').read(2000)
            bad = bad or b'Temporarily Offline' in head or b'429 Too Many' in head
        if not bad:
            time.sleep(4); return s
        time.sleep(40 * (t + 1))
    return None

def dom(s):
    s = (s or '').strip().lower()
    s = re.sub(r'^https?://', '', s); s = s.split('/')[0]; s = re.sub(r'^www\.', '', s)
    if '.' not in s: return ''
    lb = s.split('.')
    n = 3 if len(lb) >= 3 and lb[-2] in ('co', 'or', 'ac', 'web', 'my', 'biz', 'go', 'sch') else 2
    return '.'.join(lb[-n:])

def sudah_sumber():
    s = set()
    for f in os.listdir(SH):
        if '__r3_lk_' in f or '__lk' in f:
            l = open(os.path.join(SH, f), encoding='utf-8', errors='ignore').readline()
            m = re.search(r'/web/\d+/(.+)$', l.strip())
            if m: s.add(m.group(1).split(';')[0])
    return s

for r in rows:
    k = r['kode']
    if only and k not in only: continue
    if k in log and log[k].get('selesai'): continue
    d = dom(r['situs']) or dom(r.get('arsip_situs', '').split('/web/')[-1][15:] if '/web/' in r.get('arsip_situs', '') else '')
    ent = {'domain': d, 'dokumen': [], 'selesai': False}
    if not d:
        ent['catatan'] = 'tidak ada domain'; ent['selesai'] = True; log[k] = ent; continue
    cdx = curl(['http://web.archive.org/cdx/search/cdx?url=' + d + '&matchType=domain&filter=mimetype:application/pdf&filter=statuscode:200&fl=timestamp,original&limit=5000'])
    if cdx is None:
        ent['catatan'] = 'CDX gagal (Wayback menolak)'; log[k] = ent; json.dump(log, open(logp, 'w', encoding='utf-8'), indent=1); continue
    seen = {}
    for l in cdx.splitlines():
        p = l.split(' ', 1)
        if len(p) != 2 or not p[0].isdigit(): continue
        o = p[1].split(';jsessionid')[0]; key = urllib.parse.unquote(o.split('?')[0]).lower()
        if key not in seen or p[0] > seen[key][0]: seen[key] = (p[0], o)
    ent['pdf_terarsip'] = len(seen)
    cand = []
    for key, (ts, o) in seen.items():
        nm = urllib.parse.unquote(key.rsplit('/', 1)[-1])
        for pri, (jenis, rx) in enumerate(KW):
            if re.search(rx, nm, re.I):
                yr = max([int(y) for y in re.findall(r'20[12]\d', nm)] or [0])
                cand.append((pri, -yr, -int(ts[:8]), jenis, ts, o)); break
    cand.sort()
    pilih = []; per = {}
    for c in cand:
        if per.get(c[3], 0) >= (3 if c[3] == 'lk' else 2): continue
        per[c[3]] = per.get(c[3], 0) + 1; pilih.append(c)
        if len(pilih) >= 6: break
    ent['kandidat'] = len(cand)
    have = sudah_sumber()
    od = os.path.join(OUT, k); n = 0
    for (_, _, _, jenis, ts, o) in pilih:
        if o in have:
            ent['dokumen'].append({'url': o, 'status': 'sudah diambil agen'}); continue
        os.makedirs(od, exist_ok=True)
        nm = re.sub(r'[^A-Za-z0-9._-]+', '_', urllib.parse.unquote(o.split('?')[0].rsplit('/', 1)[-1]))[:90]
        if not nm.lower().endswith('.pdf'): nm += '.pdf'
        fp = os.path.join(od, f'{jenis}_{ts[:8]}_{nm}')
        ok = curl(['https://web.archive.org/web/' + ts + 'id_/' + o], out=fp)
        if ok is None or not os.path.isfile(fp) or open(fp, 'rb').read(5) != b'%PDF-':
            if os.path.isfile(fp): os.remove(fp)
            ent['dokumen'].append({'url': o, 'ts': ts, 'status': 'gagal/bukan PDF'}); continue
        if os.path.getsize(fp) > 40e6:
            os.remove(fp); ent['dokumen'].append({'url': o, 'status': 'terlalu besar'}); continue
        try:
            doc = fitz.open(fp); t = '\n'.join(pg.get_text() for pg in doc); hal = len(doc); doc.close()
        except Exception as ex:
            ent['dokumen'].append({'url': o, 'status': 'PDF rusak ' + str(ex)[:60]}); os.remove(fp); continue
        n += 1
        tf = os.path.join(SH, f'{k}__r3_dok_{jenis}_{n}.txt')
        open(tf, 'w', encoding='utf-8').write('Sumber: https://web.archive.org/web/' + ts + '/' + o + '\n\n' + (t.strip() or '[PDF berupa gambar, tanpa lapisan teks]'))
        ent['dokumen'].append({'url': o, 'ts': ts, 'jenis': jenis, 'pdf': os.path.relpath(fp, SP).replace('\\', '/'), 'teks': os.path.basename(tf), 'halaman': hal, 'karakter': len(t), 'ukuran': os.path.getsize(fp)})
        print(k, jenis, hal, 'hlm', len(t), 'kar', nm, flush=True)
    ent['selesai'] = True; log[k] = ent
    json.dump(log, open(logp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SELESAI', sum(len([x for x in v.get('dokumen', []) if 'pdf' in x]) for v in log.values()), 'PDF', flush=True)
