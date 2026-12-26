# Bukti offline txt + PDF untuk setiap berkas sumber yang dikutip isian profil.
# - Sumber berupa PDF: pakai PDF asli (dari log unduhan) atau unduh ulang dari URL/Wayback.
# - Sumber berupa halaman web: cetak halaman ke PDF dengan Chrome (URL langsung, atau arsip Wayback mode id_),
#   kepala halaman memuat URL sumber dan tanggal cetak.
# - Selalu dibuat juga cetakan teks unduhan (txt -> PDF) yang memuat kutipan persis, dengan SHA-256 berkas txt.
# Hasil: bukti_pdf/<KODE>/<nama>.pdf, <nama>__teks.pdf, dan indeks bukti_pdf/indeks_<i>of<n>.json
# Pakai: python -I bukti_pdf.py <K> [i/n] [semua]
import sys, os, json, glob, re, hashlib, time, html, subprocess
sys.stdout.reconfigure(encoding='utf-8')
import fitz
K = sys.argv[1]
BAG = sys.argv[2] if len(sys.argv) > 2 else '0/1'
SEMUA = len(sys.argv) > 3 and sys.argv[3] == 'semua'
bi, bn = map(int, BAG.split('/'))
SH = os.path.join(K, 'sumber_halaman'); ENTD = os.path.join(K, 'dataset_90_30', 'entitas'); OUT = os.path.join(K, 'bukti_pdf')
os.makedirs(OUT, exist_ok=True)
HARI = time.strftime('%Y-%m-%d')

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

items = {}
def tambah(kode, b, url):
    b = os.path.basename(b or '')
    if not b or not kode or not b.startswith(kode): return
    for p in (os.path.join(SH, b), os.path.join(ENTD, b)):
        if os.path.isfile(p):
            it = items.setdefault(b, {'kode': kode, 'txt': p, 'urls': []})
            if url and url.strip() not in it['urls']: it['urls'].append(url.strip())
            return

for f in glob.glob(os.path.join(K, 'isian_profil', 'isian_*.json')):
    try: d = json.load(open(f, encoding='utf-8'))
    except Exception: continue
    for e in d.get('entitas', []):
        for i, v in (e.get('fakta') or {}).items():
            if isinstance(v, dict): tambah(e.get('kode'), v.get('berkas'), v.get('url'))
pg = os.path.join(K, 'profil_120', 'isian_profil_120.json')
if os.path.isfile(pg):
    for e in json.load(open(pg, encoding='utf-8'))['entitas']:
        for i, v in e['fakta'].items():
            if isinstance(v, dict): tambah(e['kode'], v.get('berkas'), v.get('url'))
if SEMUA:
    for p in glob.glob(os.path.join(SH, '*.txt')):
        b = os.path.basename(p); items.setdefault(b, {'kode': b[:4], 'txt': p, 'urls': []})

# PDF asli yang sudah diunduh (log perayapan dan unduhan)
asli = {}
lg = os.path.join(K, 'tugas_r3', 'log_dok_resmi.json')
if os.path.isfile(lg):
    for k, v in json.load(open(lg, encoding='utf-8')).items():
        for x in v.get('dokumen', []):
            if x.get('teks') and x.get('pdf'): asli[x['teks']] = os.path.join(K, x['pdf'])
for f in glob.glob(os.path.join(K, 'browser', 'log_situs_*.json')):
    try: L = json.load(open(f, encoding='utf-8'))
    except Exception: continue
    for k, v in L.items():
        for x in v.get('pdf', []):
            if x.get('teks') and x.get('pdf'): asli[x['teks']] = os.path.join(K, x['pdf'])
for p in glob.glob(os.path.join(K, 'mentah', '*', '*.pdf')):
    asli.setdefault(os.path.splitext(os.path.basename(p))[0] + '.txt', p)
# teks OCR: PDF asli tercatat di kepala berkas ("dari PDF asli: <path>")
for p in glob.glob(os.path.join(K, 'sumber_halaman', '*_ocr.txt')):
    if os.path.basename(p) in asli: continue
    try: h_ = open(p, encoding='utf-8', errors='ignore').read(1500)
    except Exception: continue
    m_ = re.search(r'dari PDF asli: (\S+?\.pdf)', h_, re.I)
    if m_ and os.path.isfile(os.path.join(K, m_.group(1))): asli[os.path.basename(p)] = os.path.join(K, m_.group(1))

def kepala(p):
    t = open(p, encoding='utf-8', errors='ignore').read(1500).split('\n')
    url = t[0].split(':', 1)[1].strip() if t and t[0].startswith('Sumber:') else ''
    akses = ''
    for l in t[1:4]:
        if l.startswith('Diakses'): akses = l.split(':', 1)[1].strip()
    return url, akses

def nz(s):
    return re.sub(r'\s+', ' ', s or '').strip().lower()

def mirip(pdf, txt):
    try:
        d = fitz.open(pdf); a = nz(' '.join(p.get_text() for p in d)); d.close()
    except Exception: return 0.0
    w = set(re.findall(r'[a-z]{4,}', nz(open(txt, encoding='utf-8', errors='ignore').read())))
    if not w: return 0.0
    return round(len(w & set(re.findall(r'[a-z]{4,}', a))) / len(w), 2)

def unduh_pdf(url, fp):
    u = url
    m = re.match(r'https?://web\.archive\.org/web/(\d+)[a-z_]*/(.+)$', url)
    if m: u = 'https://web.archive.org/web/' + m.group(1) + 'id_/' + m.group(2)
    r = subprocess.run(['curl', '-s', '-L', '-m', '120', '-A', 'Mozilla/5.0', '-o', fp, u], capture_output=True)
    if os.path.isfile(fp) and open(fp, 'rb').read(5) == b'%PDF-': return True
    if os.path.isfile(fp): os.remove(fp)
    return False

lp = os.path.join(OUT, f'indeks_{bi}of{bn}.json')
idx = json.load(open(lp, encoding='utf-8')) if os.path.isfile(lp) else {}
# catatan yang sudah selesai di indeks lain (pembagian berbeda) tidak dikerjakan ulang
LAIN = {}
for f_ in glob.glob(os.path.join(OUT, 'indeks_*.json')):
    if os.path.abspath(f_) == os.path.abspath(lp): continue
    try:
        for k_, v_ in json.load(open(f_, encoding='utf-8')).items():
            if v_.get('selesai'): LAIN[k_] = v_
    except Exception: pass
todo = [b for i, b in enumerate(sorted(items)) if i % bn == bi]
print('sumber', len(items), 'bagian', len(todo), flush=True)

HDR = '<div style="font-size:7px;font-family:Arial;width:100%;padding:0 10mm;color:#333">{}</div>'
FTR = '<div style="font-size:7px;font-family:Arial;width:100%;text-align:center;color:#333"><span class="pageNumber"></span>/<span class="totalPages"></span></div>'
MARG = {'top': '14mm', 'bottom': '12mm', 'left': '10mm', 'right': '10mm'}

from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    SES = {}
    def buka():
        try: SES['br'].close()
        except Exception: pass
        SES['br'] = pw.chromium.launch(channel='chrome', headless=True)
        c = SES['br'].new_context(locale='id-ID', viewport={'width': 1280, 'height': 1000}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36')
        c.route('**/*', lambda r: r.abort() if r.request.resource_type in ('image', 'media', 'font') else r.continue_())
        c.set_default_timeout(40000)
        SES['ctx'] = c
    def halaman():
        try: return SES['ctx'].new_page()
        except Exception:
            buka(); return SES['ctx'].new_page()
    def tutup(pg):
        try: pg.close()
        except Exception: pass
    buka()
    for n, b in enumerate(todo):
        it = items[b]; k = it['kode']; txt = it['txt']
        rec = idx.get(b, {})
        if rec.get('selesai') and rec.get('sha256_txt') == sha(txt): continue
        if LAIN.get(b, {}).get('sha256_txt') == sha(txt): continue
        od = os.path.join(OUT, k); os.makedirs(od, exist_ok=True)
        stem = os.path.splitext(b)[0]
        url, akses = kepala(txt)
        if not url and it['urls']: url = it['urls'][0]
        rec = {'kode': k, 'berkas_txt': os.path.relpath(txt, K).replace('\\', '/'), 'sha256_txt': sha(txt), 'url': url, 'diakses': akses}
        # 1) PDF asli
        pa = asli.get(b)
        if pa and os.path.isfile(pa):
            rec.update(pdf_asli=os.path.relpath(pa, K).replace('\\', '/'), sha256_pdf_asli=sha(pa))
        elif re.search(r'\.pdf($|\?)', url, re.I) or '[PDF' in open(txt, encoding='utf-8', errors='ignore').read(3000):
            fp = os.path.join(od, stem + '__asli.pdf')
            if url and unduh_pdf(url, fp):
                rec.update(pdf_asli=os.path.relpath(fp, K).replace('\\', '/'), sha256_pdf_asli=sha(fp), catatan_pdf='diunduh ulang ' + HARI)
        # 2) cetak halaman web
        if 'pdf_asli' not in rec and url.startswith('http'):
            u = url
            m = re.match(r'https?://web\.archive\.org/web/(\d+)[a-z_]*/(.+)$', url)
            if m: u = 'https://web.archive.org/web/' + m.group(1) + 'id_/' + m.group(2)
            fp = os.path.join(od, stem + '.pdf')
            page = halaman()
            try:
                page.goto(u, wait_until='domcontentloaded', timeout=45000); time.sleep(2.5)
                page.pdf(path=fp, format='A4', print_background=True, display_header_footer=True,
                         header_template=HDR.format(html.escape(url) + ' | dicetak ' + HARI + (' (arsip Wayback)' if m else ' (halaman langsung)')),
                         footer_template=FTR, margin=MARG)
                rec.update(cetak_halaman=os.path.relpath(fp, K).replace('\\', '/'), sha256_cetak=sha(fp),
                           cara_cetak='arsip_wayback_id' if m else 'halaman_langsung', kemiripan_teks=mirip(fp, txt))
            except Exception as ex:
                rec['cetak_gagal'] = str(ex).split('\n')[0][:160]
            finally:
                tutup(page)
            if m: time.sleep(1.5)
            # percobaan kedua bila hasil cetak tidak memuat teks yang diunduh (halaman dirender JavaScript)
            if rec.get('kemiripan_teks', 0) < 0.3:
                fp2 = os.path.join(od, stem + '__cetak2.pdf')
                page = halaman()
                try:
                    page.goto(url, wait_until='domcontentloaded', timeout=60000)
                    try: page.wait_for_load_state('networkidle', timeout=25000)
                    except Exception: pass
                    time.sleep(5)
                    page.pdf(path=fp2, format='A4', print_background=True, display_header_footer=True,
                             header_template=HDR.format(html.escape(url) + ' | dicetak ' + HARI + (' (arsip Wayback)' if m else ' (halaman langsung)')),
                             footer_template=FTR, margin=MARG)
                    k2 = mirip(fp2, txt)
                    if k2 > rec.get('kemiripan_teks', -1):
                        if os.path.isfile(fp): os.remove(fp)
                        os.replace(fp2, fp)
                        rec.update(cetak_halaman=os.path.relpath(fp, K).replace('\\', '/'), sha256_cetak=sha(fp),
                                   cara_cetak=('arsip_wayback_penuh' if m else 'halaman_langsung_tunggu'), kemiripan_teks=k2)
                        rec.pop('cetak_gagal', None)
                except Exception as ex:
                    rec.setdefault('cetak_gagal', str(ex).split('\n')[0][:160])
                finally:
                    tutup(page)
                    if os.path.isfile(fp2): os.remove(fp2)
                if m: time.sleep(1.5)
        # 3) cetakan teks unduhan (selalu)
        fp = os.path.join(od, stem + '__teks.pdf')
        body = open(txt, encoding='utf-8', errors='ignore').read()
        doc = ('<html><head><meta charset="utf-8"><style>body{font-family:Arial;font-size:9.5px} pre{white-space:pre-wrap;word-wrap:break-word;font-family:Consolas,monospace;font-size:8.5px}'
               '.k{border:1px solid #999;padding:6px;margin-bottom:8px;font-size:9px}</style></head><body><div class="k"><b>Cetakan teks unduhan (bukan tangkapan tampilan halaman)</b><br>'
               'Berkas: ' + html.escape(rec['berkas_txt']) + '<br>SHA-256 berkas txt: ' + rec['sha256_txt'] + '<br>Sumber: ' + html.escape(url or '-') +
               '<br>Diakses: ' + html.escape(akses or '-') + ' | PDF dibuat: ' + HARI + '</div><pre>' + html.escape(body) + '</pre></body></html>')
        page = halaman()
        try:
            page.set_content(doc, wait_until='load')
            page.pdf(path=fp, format='A4', display_header_footer=True, header_template=HDR.format(html.escape(rec['berkas_txt'])), footer_template=FTR, margin=MARG)
            rec.update(cetak_teks=os.path.relpath(fp, K).replace('\\', '/'), sha256_cetak_teks=sha(fp))
        except Exception as ex:
            rec['cetak_teks_gagal'] = str(ex)[:160]
        finally:
            tutup(page)
        rec['selesai'] = bool(rec.get('pdf_asli') or rec.get('cetak_halaman') or rec.get('cetak_teks'))
        idx[b] = rec
        if n % 10 == 0:
            json.dump(idx, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(n, b, 'asli' if rec.get('pdf_asli') else ('cetak ' + str(rec.get('kemiripan_teks')) if rec.get('cetak_halaman') else 'teks'), flush=True)
    json.dump(idx, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    try: SES['br'].close()
    except Exception: pass
print('SELESAI', BAG, len(idx), 'asli', sum(1 for v in idx.values() if v.get('pdf_asli')), 'cetak', sum(1 for v in idx.values() if v.get('cetak_halaman')),
      'teks', sum(1 for v in idx.values() if v.get('cetak_teks')), flush=True)
