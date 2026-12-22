# Bukti offline (txt + PDF) untuk isian yang bersumber dari OJK/Komdigi:
#  A. Direktori OJK 2018-2026: salin PDF, buat txt, cari kutipan baris tiap entitas di edisi terakhir yang memuatnya.
#  B. POJK 77/POJK.01/2016 (syarat modal disetor): salin PDF + txt, cek kutipan.
#  C. PSE Lingkup Privat Komdigi: tangkapan layar -> PDF, baris hasil pencarian -> txt.
#  D. Pengumuman/siaran pers pencabutan izin: salin PDF + txt, lengkapi alasan_keluar_76.json untuk yang belum berkutipan.
# Hasil ringkas: ojk_halaman/bukti_ojk_120.json (dipakai gabung_isian.py)
# Pakai: python -I bukti_ojk.py <K> <folder data-ojk repo>
import sys, os, json, csv, re, glob, shutil, hashlib, time
sys.stdout.reconfigure(encoding='utf-8')
import fitz
K, RD = sys.argv[1], sys.argv[2]
OH = os.path.join(K, 'ojk_halaman'); HARI = time.strftime('%Y-%m-%d')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def rel(p): return os.path.relpath(p, K).replace('\\', '/')
ZW = dict.fromkeys(map(ord, '\u200b\u200c\u200d\u2060\ufeff\xad'), None)
def nz(s): return re.sub(r'\s+', ' ', (s or '').translate(ZW)).strip().lower()
def ada(q, t):
    q = nz(q); parts = [x.strip() for x in re.split(r'\.\.\.|\u2026', q) if len(x.strip()) >= 15]
    return bool(parts) and all(x in t for x in parts)
rows = list(csv.DictReader(open(os.environ.get('DATASET_CSV') or os.path.join(K, 'dataset_90_30', 'dataset_90_sukses_30_gagal.csv'), encoding='utf-8-sig')))
IND = {r['nama_pt']: r for r in csv.DictReader(open(os.path.join(K, 'paket_induk', 'semua_170.csv'), encoding='utf-8-sig'))}
hasil = {r['kode']: {} for r in rows}

# A. Direktori
DP = os.path.join(OH, 'direktori_pdf'); DT = os.path.join(OH, 'direktori_txt')
os.makedirs(DP, exist_ok=True); os.makedirs(DT, exist_ok=True)
URL = {}
lg = os.path.join(RD, 'daftar-induk-lpbbti', '01_direktori_ojk_2018-2025', '_log_unduhan.json')
if os.path.isfile(lg):
    for x in json.load(open(lg, encoding='utf-8')):
        URL[x['berkas']] = (x.get('url_ojk') or x.get('diambil_dari') or '', x.get('arsip_wayback', ''))
srcs = glob.glob(os.path.join(RD, 'daftar-induk-lpbbti', '01_direktori_ojk_2018-2025', '*.pdf')) + \
       glob.glob(os.path.join(RD, 'bukti-entitas-uji', '01_direktori_lpbbti_2026', '*.pdf')) + glob.glob(os.path.join(RD, 'Direktori_LPBBTI_*.pdf'))
for s in srcs:
    b = os.path.basename(s); d = os.path.join(DP, b)
    if not os.path.isfile(d): shutil.copy2(s, d)
    t = os.path.join(DT, os.path.splitext(b)[0] + '.txt')
    if not os.path.isfile(t):
        try:
            doc = fitz.open(d); tx = '\n'.join(p.get_text() for p in doc); doc.close()
        except Exception as ex: tx = ''
        u, w = URL.get(b, ('', ''))
        open(t, 'w', encoding='utf-8').write('Sumber: ' + (u or 'Direktori Penyelenggara LPBBTI, ojk.go.id (URL berkas tidak tercatat di log unduhan)') +
                                             ('\nArsip Wayback: ' + w if w else '') + '\nBerkas PDF: ' + rel(d) + ' sha256 ' + sha(d) + '\n\n' + (tx.strip() or '[PDF berupa gambar, tanpa lapisan teks]'))
print('Direktori PDF', len(os.listdir(DP)), flush=True)
def cari_nama(raw, nama):
    w = re.sub(r'^PT\.?\s+', '', nama.strip(), flags=re.I).split()
    if not w: return None
    m = re.search(r'(?:PT\.?\s+)?' + r'\s+'.join(re.escape(x) for x in w), raw, re.I)
    if not m: return None
    a = raw.rfind('\n', 0, m.start()) + 1
    e = m.end()
    for _ in range(4):
        n2 = raw.find('\n', e + 1)
        if n2 < 0: break
        e = n2
    return raw[a:e].strip()
dt_files = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob(os.path.join(DT, '*.txt'))}
nd = 0
for r in rows:
    ir = IND.get(r['nama_pt'], {}); bt = os.path.splitext(ir.get('berkas_terakhir') or '')[0]
    var = [r['nama_pt']] + [v.strip() for v in (ir.get('varian_nama') or '').split(';') if v.strip()]
    urut = ([bt] if bt in dt_files else []) + sorted(dt_files, reverse=True)
    for stem in urut:
        raw = open(dt_files[stem], encoding='utf-8', errors='ignore').read()
        q = None
        for v in var:
            q = cari_nama(raw, v)
            if q: break
        if q and len(q) >= 15:
            u = raw.split('\n', 1)[0].split(':', 1)[1].strip()
            hasil[r['kode']]['direktori'] = {'kutipan': q[:600], 'berkas_txt': rel(dt_files[stem]), 'berkas_pdf': rel(os.path.join(DP, stem + '.pdf')),
                                             'url': u, 'edisi': stem, 'edisi_terakhir_memuat': stem == bt}
            nd += 1; break
print('kutipan Direktori', nd, 'dari', len(rows), flush=True)

# B. POJK 77/2016
AT = os.path.join(K, 'aturan'); os.makedirs(AT, exist_ok=True)
p77 = os.path.join(RD, 'aturan-ojk-2015-2026', '_ringkasan_dan_FAQ', '01_POJK_77_POJK.01_2016_salinan_resmi.pdf')
d77 = os.path.join(AT, 'POJK_77_POJK.01_2016_salinan_resmi.pdf'); t77 = os.path.join(AT, 'POJK_77_POJK.01_2016_salinan_resmi.txt')
if os.path.isfile(p77):
    shutil.copy2(p77, d77)
    doc = fitz.open(d77); tx = '\n'.join(p.get_text() for p in doc); doc.close()
    open(t77, 'w', encoding='utf-8').write('Sumber: POJK Nomor 77/POJK.01/2016 (salinan resmi JDIH OJK)\nBerkas PDF: ' + rel(d77) + ' sha256 ' + sha(d77) + '\n\n' + tx)
    n77 = nz(tx)
    for lab, q in (('izin_usaha', 'Penyelenggara wajib memiliki modal disetor ... paling sedikit Rp2.500.000.000,00 (dua miliar lima ratus juta rupiah) pada saat mengajukan permohonan perizinan.'),
                   ('terdaftar', 'Penyelenggara berbentuk badan hukum perseroan terbatas wajib memiliki modal disetor paling sedikit Rp1.000.000.000,00 (satu miliar rupiah) pada saat pendaftaran.')):
        parts = [x.strip() for x in nz(q).split('...') if len(x.strip()) >= 15]
        ok = all(x in n77 for x in parts)
        json.dump({'kutipan': q, 'cocok': ok}, open(os.path.join(AT, 'kutipan_pojk77_' + lab + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        print('POJK77', lab, 'cocok' if ok else 'TIDAK COCOK', flush=True)

# C. PSE Komdigi
PS = os.path.join(K, 'pse_komdigi'); PB = os.path.join(PS, 'bukti'); os.makedirs(PB, exist_ok=True)
pj = os.path.join(PS, 'pse_120.json')
PSE = json.load(open(pj, encoding='utf-8')) if os.path.isfile(pj) else {}
npse = 0
for k, v in PSE.items():
    if not v.get('ok'): continue
    tp = os.path.join(PB, k + '_pse.txt'); pp = os.path.join(PB, k + '_pse.pdf'); png = os.path.join(K, v.get('tangkapan', ''))
    lines = ['Sumber: ' + v.get('url', ''), 'Diakses langsung: ' + str(v.get('diakses', '')) + ' (Chrome, tangkapan layar ' + v.get('tangkapan', '') + ')', '',
             'Kata kunci pencarian: ' + v.get('kata_kunci', ''), 'Nama PT di dataset: ' + v.get('nama_pt', ''), '']
    for x in v.get('semua_baris', []):
        lines.append(' | '.join(f'{a}: {b}' for a, b in x.items()))
    if not v.get('semua_baris'): lines.append('(tidak ada baris hasil untuk kata kunci ini)')
    open(tp, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    doc = fitz.open()
    if os.path.isfile(png):
        im = fitz.open(png); r0 = im[0].rect; im.close()
        pg = doc.new_page(width=r0.width, height=r0.height); pg.insert_image(r0, filename=png)
    pg = doc.new_page()
    pg.insert_textbox(fitz.Rect(36, 36, 559, 806), '\n'.join(lines).encode('latin-1', 'replace').decode('latin-1'), fontsize=9, fontname='helv')
    doc.save(pp); doc.close()
    hasil.setdefault(k, {})['pse'] = {'berkas_txt': rel(tp), 'berkas_pdf': rel(pp), 'tangkapan': v.get('tangkapan', '')}
    npse += 1
print('PSE bukti', npse, flush=True)

# D. Pengumuman pencabutan izin dan alasan keluar
PC = os.path.join(OH, 'pengumuman_pencabutan_izin')
src = os.path.join(RD, 'bukti-entitas-uji', '02_pengumuman_pencabutan_izin_ojk')
if os.path.isdir(src) and not os.path.isdir(PC): shutil.copytree(src, PC)
PP = os.path.join(OH, 'pdf_pengumuman')
L2 = {x['berkas']: x['url'] for x in json.load(open(os.path.join(PP, '_log2.json'), encoding='utf-8'))} if os.path.isfile(os.path.join(PP, '_log2.json')) else {}
kanon = {}
for h in glob.glob(os.path.join(PC, 'html_asli', '*.html')):
    m = re.search(r'canonical" href="([^"]+)"', open(h, encoding='utf-8', errors='ignore').read())
    if m: kanon[os.path.splitext(os.path.basename(h))[0]] = m.group(1).replace(':443', '')
AKp = os.path.join(OH, 'alasan_keluar_76.json'); AK = json.load(open(AKp, encoding='utf-8'))
PETA = {'PT Danafix Online Indonesia': ('pdf', 'DANAFIX'), 'PT Tani Fund Madani Indonesia': ('pdf', 'Tani_Fund'), 'PT Investree Radhika Jaya': ('pdf', 'INVESTREE'),
        'PT Ringan Teknologi Indonesia': ('repo', 'ringan__PENG'), 'PT Qreditt Indonesia Satu': ('pdf', 'Qreditt')}
def kalimat(tx):
    t = re.sub(r'[ \t]+', ' ', tx)
    m = re.search(r'(Otoritas Jasa Keuangan[^.]{0,400}?(?:telah mencabut|mencabut|membatalkan)[^.]{0,400}\.)', t, re.S)
    return m.group(1).strip() if m else ''
for a in AK:
    if a.get('url_halaman_ojk') or a['nama_pt'] not in PETA: continue
    jenis, kunci = PETA[a['nama_pt']]
    if jenis == 'pdf':
        f = [p for p in glob.glob(os.path.join(PP, '*.pdf')) if kunci.lower() in os.path.basename(p).lower()]
        if not f: continue
        pdf = f[0]; url = L2.get(os.path.basename(pdf), '')
    else:
        f = [p for p in glob.glob(os.path.join(PC, '*.pdf')) if os.path.basename(p).startswith(kunci)]
        if not f: continue
        pdf = f[0]; url = kanon.get('ringan', '')
    txt = os.path.splitext(pdf)[0] + '.txt'
    tx = open(txt, encoding='utf-8', errors='ignore').read() if os.path.isfile(txt) else ''
    q = kalimat(tx)
    if not q:
        a['catatan_bukti'] = 'PDF pengumuman OJK ada (' + rel(pdf) + ') tetapi berupa gambar tanpa lapisan teks; kutipan perlu transkripsi.'
        a['berkas_pdf_ojk'] = rel(pdf); continue
    alasan = ''
    low = nz(tx)
    if 'mengembalikan izin usaha' in low: alasan = 'perusahaan mengembalikan izin usaha'
    elif 'ekuitas minimum' in low: alasan = 'sanksi: tidak memenuhi ekuitas minimum (dan ketentuan lain)'
    a.update(alasan_resmi_ojk=alasan or 'izin usaha dicabut OJK', halaman_ojk=os.path.basename(txt), url_halaman_ojk=url, kutipan_ojk=q,
             berkas_pdf_ojk=rel(pdf), berkas_txt_ojk=rel(txt))
    print('alasan dilengkapi:', a['nama_pt'], '|', alasan, flush=True)
# txt + pdf untuk entri yang sudah berkutipan
for a in AK:
    if a.get('berkas_txt_ojk') or not a.get('halaman_ojk'): continue
    cands = [a['halaman_ojk']]
    u = (a.get('url_halaman_ojk') or '').split('?')[0].rstrip('/')
    if u: cands.append(re.sub(r'[^A-Za-z0-9]+', '_', u.rsplit('/', 1)[-1]) + '.txt')
    for c in cands:
        for sub in ('teks', 'langsung', 'pdf_pengumuman'):
            dd = os.path.join(OH, sub)
            hit = [f for f in os.listdir(dd) if f.lower() == c.lower() or f.lower().lstrip('_') == c.lower().lstrip('_')] if os.path.isdir(dd) else []
            if hit and not a.get('berkas_txt_ojk'):
                p = os.path.join(dd, hit[0])
                if ada(a.get('kutipan_ojk', ''), nz(open(p, encoding='utf-8', errors='ignore').read())): a['berkas_txt_ojk'] = rel(p)
    pdfp = os.path.splitext(os.path.join(OH, 'pdf_pengumuman', a['halaman_ojk']))[0] + '.pdf'
    if os.path.isfile(pdfp): a['berkas_pdf_ojk'] = rel(pdfp)
json.dump(AK, open(AKp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open(os.path.join(OH, 'alasan_keluar_76.csv'), 'w', newline='', encoding='utf-8-sig') as fo:
    keys = sorted({k for a in AK for k in a}, key=lambda x: (x not in AK[0], x))
    w = csv.DictWriter(fo, fieldnames=keys); w.writeheader(); w.writerows(AK)
print('alasan keluar berkutipan', sum(1 for a in AK if a.get('url_halaman_ojk')), 'dari', len(AK),
      '| dengan txt', sum(1 for a in AK if a.get('berkas_txt_ojk')), '| dengan PDF', sum(1 for a in AK if a.get('berkas_pdf_ojk')), flush=True)
# cetak PDF halaman OJK (HTML) yang belum punya PDF
import html as _h
perlu = [a for a in AK if a.get('berkas_txt_ojk') and not a.get('berkas_pdf_ojk') and (a.get('url_halaman_ojk') or '').startswith('http')]
if perlu:
    from playwright.sync_api import sync_playwright
    BP = os.path.join(OH, 'bukti_pdf'); os.makedirs(BP, exist_ok=True)
    HDR = '<div style="font-size:7px;font-family:Arial;width:100%;padding:0 10mm">{}</div>'
    FTR = '<div style="font-size:7px;font-family:Arial;width:100%;text-align:center"><span class="pageNumber"></span>/<span class="totalPages"></span></div>'
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel='chrome', headless=True); ctx = br.new_context(locale='id-ID')
        ctx.route('**/*', lambda r: r.abort() if r.request.resource_type in ('image', 'media', 'font') else r.continue_())
        done = {}
        for a in perlu:
            u = a['url_halaman_ojk']; stem = os.path.splitext(os.path.basename(a['berkas_txt_ojk']))[0]
            fp = os.path.join(BP, stem + '.pdf')
            if u in done: a['berkas_pdf_ojk'] = done[u]; continue
            ok = False
            for uu in ([u] if 'web.archive.org' in u else [u, 'https://web.archive.org/web/2022/' + u]):
                pg = ctx.new_page()
                try:
                    pg.goto(uu, wait_until='domcontentloaded', timeout=60000); time.sleep(3)
                    body = pg.inner_text('body')
                    if ada(a['kutipan_ojk'], nz(body)):
                        pg.pdf(path=fp, format='A4', display_header_footer=True, header_template=HDR.format(_h.escape(pg.url) + ' | dicetak ' + HARI), footer_template=FTR,
                               margin={'top': '14mm', 'bottom': '12mm', 'left': '10mm', 'right': '10mm'})
                        ok = True; a['cara_pdf_ojk'] = 'cetak halaman ' + ('arsip Wayback' if 'web.archive.org' in pg.url else 'ojk.go.id langsung')
                except Exception: pass
                finally: pg.close()
                if ok: break
            if not ok:
                body = open(os.path.join(K, a['berkas_txt_ojk']), encoding='utf-8', errors='ignore').read()
                pg = ctx.new_page()
                pg.set_content('<meta charset="utf-8"><div style="border:1px solid #999;padding:6px;font:9px Arial"><b>Cetakan teks unduhan halaman OJK</b><br>Berkas: ' + a['berkas_txt_ojk'] +
                               '<br>Sumber: ' + _h.escape(u) + '<br>PDF dibuat: ' + HARI + '</div><pre style="white-space:pre-wrap;font:8.5px Consolas">' + _h.escape(body) + '</pre>')
                pg.pdf(path=fp, format='A4'); pg.close(); a['cara_pdf_ojk'] = 'cetakan teks unduhan (halaman tidak dapat dicetak ulang)'
            a['berkas_pdf_ojk'] = rel(fp); done[u] = rel(fp)
            print('PDF OJK', stem, a['cara_pdf_ojk'], flush=True)
        br.close()
    json.dump(AK, open(AKp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('alasan keluar dengan PDF', sum(1 for a in AK if a.get('berkas_pdf_ojk')), flush=True)
json.dump(hasil, open(os.path.join(OH, 'bukti_ojk_120.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
