# Ambil halaman Google Play terarsip (Wayback) untuk id aplikasi yang tertaut di arsip situs tiap entitas.
# Berurutan, jeda 4 detik, coba ulang bila 429/offline. Simpan teks ke sumber_halaman/<KODE>__r3_play_<n>.txt
import sys, os, re, json, glob, time, subprocess, html
SP = sys.argv[1]
SH = os.path.join(SP, 'sumber_halaman')
d = json.load(open(os.path.join(SP, 'profil_120', 'isian_profil_120.json'), encoding='utf-8'))
log = []
import csv
IND = {r['nama_pt']: r for r in csv.DictReader(open(os.path.join(SP, 'paket_induk', 'semua_170.csv'), encoding='utf-8-sig'))}

def curl(url, binary=False):
    for t in range(4):
        r = subprocess.run(['curl', '-s', '-L', '--compressed', '-m', '90', '-A', 'Mozilla/5.0', url], capture_output=True)
        b = r.stdout
        s = b.decode('utf-8', 'ignore')
        if r.returncode == 0 and b and 'Temporarily Offline' not in s[:3000] and '429 Too Many' not in s[:3000]:
            time.sleep(4)
            return s
        time.sleep(45 * (t + 1))
    return ''

def teks(h):
    h = re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', h)
    h = re.sub(r'(?i)<br\s*/?>|</(p|div|li|h\d|tr|section)>', '\n', h)
    h = re.sub(r'<[^>]+>', ' ', h)
    h = html.unescape(h)
    h = re.sub(r'[ \t\r\f\v]+', ' ', h)
    return re.sub(r'\n\s*\n+', '\n', h).strip()

for e in d['entitas']:
    k = e['kode']
    ids = set()
    ba = (IND.get(e['nama_pt'], {}).get('berkas_arsip_situs') or '').strip()
    extra = [os.path.join(SP, 'arsip_situs', os.path.basename(ba).replace('.txt', '.html'))] if ba else []
    extra = [x for x in extra if os.path.isfile(x)]
    for p in glob.glob(os.path.join(SH, k + '__*')) + glob.glob(os.path.join(SP, 'dataset_90_30', 'entitas', k + '_*')) + extra:
        ids |= set(re.findall(r'details\?id=([A-Za-z0-9._]+)', open(p, encoding='utf-8', errors='ignore').read()))
    sudah = ' '.join(open(p, encoding='utf-8', errors='ignore').readline() for p in glob.glob(os.path.join(SH, k + '__r3_play_*')))
    n = len(glob.glob(os.path.join(SH, k + '__r3_play_*')))
    for i in sorted(ids):
        if 'id=' + i in sudah:
            log.append([k, i, 'sudah ada']); continue
        cdx = curl('http://web.archive.org/cdx/search/cdx?url=play.google.com/store/apps/details?id=' + i + '*&filter=statuscode:200&fl=timestamp,original&limit=200')
        rows = [l.split(' ', 1) for l in cdx.strip().splitlines() if l.strip() and l[0].isdigit()]
        rows = [r for r in rows if len(r) == 2 and re.search(r'id=' + re.escape(i) + r'($|&)', r[1])]
        if not rows:
            log.append([k, i, 'tidak ada arsip 200']); continue
        ts, orig = sorted(rows)[-1]
        h = curl('https://web.archive.org/web/' + ts + 'id_/' + orig)
        t = teks(h)
        if len(t) < 300:
            log.append([k, i, 'arsip kosong ' + ts]); continue
        n += 1
        fn = os.path.join(SH, f'{k}__r3_play_{n}.txt')
        open(fn, 'w', encoding='utf-8').write('Sumber: https://web.archive.org/web/' + ts + '/' + orig + '\n\n' + t[:60000])
        log.append([k, i, 'tersimpan ' + os.path.basename(fn), len(t)])
        print(k, i, ts, len(t), flush=True)
json.dump(log, open(os.path.join(SP, 'tugas_r3', 'log_ambil_play.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SELESAI', sum(1 for x in log if str(x[2]).startswith('tersimpan')), 'dari', len(log), flush=True)
