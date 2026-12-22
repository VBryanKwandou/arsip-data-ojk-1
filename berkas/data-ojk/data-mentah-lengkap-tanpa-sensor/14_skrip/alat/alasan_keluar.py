# Cocokkan penyelenggara yang keluar dengan kalimat resmi OJK (halaman web Direktori) yang menyebut namanya.
import sys, os, re, csv, json, glob, unicodedata
sys.stdout.reconfigure(encoding='utf-8')
SP = sys.argv[1]
IND = list(csv.DictReader(open(os.path.join(SP, 'paket_induk', 'semua_170.csv'), encoding='utf-8-sig')))
pages = []
for f in sorted(glob.glob(os.path.join(SP, 'ojk_halaman', 'langsung', '*.txt'))) + sorted(glob.glob(os.path.join(SP, 'ojk_halaman', 'teks', '*.txt'))):
    t = open(f, encoding='utf-8').read()
    url = t.split('\n', 1)[0].replace('Sumber: ', '').strip()
    t2 = unicodedata.normalize('NFKC', t).replace('​', '')
    pages.append((os.path.basename(f), url, t2))
PDFS = []
_pd = [os.path.join(SP, 'ojk_halaman', 'pdf_pengumuman')] + sys.argv[2:]
for d0 in _pd:
    for f in sorted(glob.glob(os.path.join(d0, '*.txt'))):
        if f.endswith('__halaman.txt'): continue
        t = open(f, encoding='utf-8').read()
        url = t.split('\n', 1)[0].replace('Sumber: ', '').strip() if t.startswith('Sumber:') else 'ojk.go.id (PDF di repo: ' + os.path.basename(f)[:-4] + '.pdf)'
        PDFS.append((os.path.basename(f), url, unicodedata.normalize('NFKC', t)))
def nz(s): return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKC', s).lower().replace('​', ''))
def alasan(blok):
    b = blok.lower()
    if 'mengembalikan tanda' in b or 'pengembalian tanda' in b: return 'mengembalikan tanda terdaftar'
    if 'sanksi pencabutan' in b or 'penegakan kepatuhan' in b or 'melanggar ketentuan ekuitas' in b: return 'sanksi pencabutan izin usaha (penegakan kepatuhan)'
    if 'mengembalikan izin' in b or 'pengembalian izin' in b: return 'mengembalikan izin usaha'
    if 'ketidakmampuan' in b or 'tidak mampu' in b: return 'tidak mampu meneruskan kegiatan operasional'
    if 'belum menyampaikan pemenuhan' in b or 'persyaratan perizinan' in b: return 'belum memenuhi persyaratan perizinan'
    if 'pasal 10' in b: return 'tidak memenuhi Pasal 10 POJK 77/POJK.01/2016 (batas waktu permohonan izin)'
    if 'tidak mengajukan' in b or 'satu tahun' in b or '1 tahun' in b: return 'tidak mengajukan permohonan izin dalam batas waktu'
    if 'tolak' in b: return 'permohonan izin ditolak'
    return 'tidak disebut di kalimat yang memuat nama'
out = []
for r in IND:
    if r['status_per_2026-08-28'].startswith('berizin'): continue
    names = [r['nama_pt']] + [v.strip() for v in (r.get('varian_nama') or '').split('|') if v.strip()]
    keys = {nz(re.sub(r'^PT\.?\s*', '', n, flags=re.I)) for n in names if n}
    keys = {k for k in keys if len(k) >= 8}
    hits = []
    for fn, url, t in pages:
        tn_lines = t.split('\n')
        for i, line in enumerate(tn_lines):
            if any(k in nz(line) for k in keys):
                head = ''
                for j in range(i, max(-1, i - 40), -1):
                    if re.search(r'pembatalan|dibatalkan|batalkan|pencabutan|dicabut|mengembalikan|tolak', tn_lines[j], re.I):
                        head = tn_lines[j]; break
                if not head: continue
                ctx = (head + (' ... ' + line if line != head else '')).strip()
                hits.append({'halaman': fn, 'url': url, 'konteks': ctx[:1500], 'alasan': alasan(head + ' ' + line)})
                break
    tgl = re.compile(r'per (\d{1,2} \w+ 20\d\d)')
    best = hits[0] if hits else None
    out.append({'nama_pt': r['nama_pt'], 'status': r['status_per_2026-08-28'], 'terakhir_tercatat': r['terakhir_tercatat'], 'tidak_ada_lagi_per': r['tidak_ada_lagi_per'],
                'alasan_resmi_ojk': best['alasan'] if best else '', 'halaman_ojk': (tgl.search(best['url'].replace('-', ' ')).group(1) if best and tgl.search(best['url'].replace('-', ' ')) else (best['halaman'] if best else '')),
                'url_halaman_ojk': best['url'] if best else '', 'kutipan_ojk': best['konteks'] if best else '', 'jumlah_halaman_menyebut': len(hits)})
json.dump(out, open(os.path.join(SP, 'ojk_halaman', 'alasan_keluar_76.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open(os.path.join(SP, 'ojk_halaman', 'alasan_keluar_76.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
import collections
print(len(out), 'keluar;', sum(1 for x in out if x['url_halaman_ojk']), 'punya kalimat resmi OJK')
print(collections.Counter(x['alasan_resmi_ojk'] or '(tidak ditemukan)' for x in out))
for x in out:
    if not x['url_halaman_ojk']: print('  belum:', x['nama_pt'], x['terakhir_tercatat'], x['tidak_ada_lagi_per'])
