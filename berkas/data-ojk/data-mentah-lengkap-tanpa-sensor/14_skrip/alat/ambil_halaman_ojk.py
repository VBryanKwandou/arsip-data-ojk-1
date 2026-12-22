# Ambil halaman web Direktori/pengumuman OJK (arsip Wayback) dan petik kalimat resmi tentang pembatalan tanda terdaftar / pencabutan izin.
import sys, os, re, json, time, subprocess, html, urllib.parse
D = sys.argv[1]  # folder ojk_halaman
os.makedirs(os.path.join(D, 'teks'), exist_ok=True)

def curl(url):
    for t in range(4):
        r = subprocess.run(['curl', '-s', '-L', '--compressed', '-m', '120', '-A', 'Mozilla/5.0', url], capture_output=True)
        s = r.stdout.decode('utf-8', 'ignore')
        if r.returncode == 0 and s and 'Temporarily Offline' not in s[:3000] and '429 Too Many' not in s[:3000]:
            time.sleep(4); return s
        time.sleep(40 * (t + 1))
    return ''

def teks(h):
    h = re.sub(r'(?is)<(script|style|noscript)[^>]*>.*?</\1>', ' ', h)
    h = re.sub(r'(?i)<br\s*/?>|</(p|div|li|h\d|tr|td)>', '\n', h)
    h = html.unescape(re.sub(r'<[^>]+>', ' ', h))
    h = re.sub(r'[ \t\r\f\v\xa0]+', ' ', h)
    return re.sub(r'\n\s*\n+', '\n', h).strip()

# kumpulkan kandidat dari CDX (diulang untuk folder yang tadi kosong)
for nm, pre in [('cdx_dir.txt', 'ojk.go.id/id/kanal/iknb/data-dan-statistik/direktori/fintech/Pages/*'),
                ('cdx_ft.txt', 'ojk.go.id/id/kanal/iknb/financial-technology/Pages/*'),
                ('cdx_info.txt', 'ojk.go.id/id/berita-dan-kegiatan/info-terkini/Pages/*'),
                ('cdx_sp.txt', 'ojk.go.id/id/berita-dan-kegiatan/siaran-pers/Pages/*')]:
    p = os.path.join(D, nm)
    if os.path.isfile(p) and os.path.getsize(p) > 200: continue
    s = curl('http://web.archive.org/cdx/search/cdx?url=' + pre + '&fl=timestamp,original,statuscode&collapse=urlkey&limit=20000')
    open(p, 'w', encoding='utf-8').write(s)
best = {}
for f in os.listdir(D):
    if not f.startswith('cdx_') or not f.endswith('.txt') or f == 'cdx_semua.txt': continue
    for l in open(os.path.join(D, f), encoding='utf-8', errors='ignore'):
        p = l.split()
        if len(p) < 3 or p[2] != '200': continue
        o = p[1]; low = urllib.parse.unquote(o).lower()
        if not re.search(r'fintech|lpbbti|lpmubti|p2p|tanda-terdaftar|danakita|pinjam', low): continue
        if not re.search(r'terdaftar|berizin|direktori|daftar-penyelenggara|batal|cabut|izin', low): continue
        key = re.sub(r'^https?://(www\.)?', '', low.split('?')[0]).replace(':80', '')
        if key not in best or p[0] > best[key][0]: best[key] = (p[0], o)
print('kandidat', len(best), flush=True)
hasil = []
RX = re.compile(r'[^.\n]{0,400}(pembatalan|dibatalkan|membatalkan|batalkan|pencabutan|dicabut|mencabut|mengembalikan|dikembalikan|pengembalian)[^\n]{0,700}', re.I)
for i, (key, (ts, o)) in enumerate(sorted(best.items())):
    fn = os.path.join(D, 'teks', re.sub(r'[^A-Za-z0-9]+', '_', key.split('/pages/')[-1])[:120] + '.txt')
    if os.path.isfile(fn):
        t = open(fn, encoding='utf-8').read()
    else:
        h = curl('https://web.archive.org/web/' + ts + 'id_/' + o)
        t = teks(h)
        if len(t) < 200: hasil.append({'url': o, 'ts': ts, 'status': 'kosong'}); continue
        open(fn, 'w', encoding='utf-8').write('Sumber: https://web.archive.org/web/' + ts + '/' + o + '\n\n' + t)
    kal = sorted(set(m.group(0).strip() for m in RX.finditer(t)))
    hasil.append({'url': o, 'ts': ts, 'berkas_teks': os.path.basename(fn), 'kalimat': kal})
    print(i, len(kal), key[-70:], flush=True)
json.dump(hasil, open(os.path.join(D, 'kalimat_pembatalan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SELESAI', len(hasil), flush=True)
