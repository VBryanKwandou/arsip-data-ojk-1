# Susun ringkasan profil untuk uji buta: nama disamarkan, status izin tidak tampak, kunci label di berkas terpisah.
import sys, os, json, csv, re, random, openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
d = json.load(open(src, encoding='utf-8'))
ISI = [('deskripsi_singkat', 'Deskripsi singkat'), ('segmen', 'Segmen pelanggan'), ('calon_pelanggan_awal', 'Calon pelanggan awal'),
       ('produk', 'Produk'), ('layanan', 'Layanan'), ('saluran', 'Saluran'), ('wilayah', 'Wilayah'), ('jenis_pendanaan', 'Jenis pendanaan'),
       ('pendapatan', 'Sumber pendapatan'), ('biaya', 'Struktur biaya'), ('tenor_dan_plafon', 'Tenor dan plafon'),
       ('rencana_gagal_bayar', 'Penanganan gagal bayar'), ('rencana_data', 'Perlindungan data'), ('rencana_sdm', 'SDM'),
       ('modal_disetor_aktual', 'Modal disetor (laporan keuangan)')]
BOCOR = re.compile(r'(dicabut|pencabutan|mencabut|izin usaha|berizin|tanda terdaftar|terdaftar (dan|di|&)|diawasi oleh otoritas|diawasi ojk|diawasi oleh ojk|\bOJK\b|otoritas jasa keuangan|KEP-|S-\d+/NB|tidak beroperasi|berhenti beroperasi|ditutup|menutup layanan|pailit|PKPU|dikembalikan|pengembalian izin|direktori)', re.I)

ORANG = re.compile(r'\b(?:[A-Z][a-z]+(?:\s+|\.\s*)){1,4}[A-Z][a-z]+\b')
AMAN = {'Indonesia','Jawa','Barat','Timur','Tengah','Sumatera','Utara','Selatan','Kalimantan','Sulawesi','Bali','Jakarta','Surabaya','Bandung','Medan','Makassar','Nusa','Tenggara','Papua','Maluku','Banten','Yogyakarta','Riau','Aceh','Lampung','Jambi','Bengkulu','Gorontalo','Kepulauan','Daerah','Istimewa','Khusus','Ibukota','Pusat','Kota','Kabupaten','Direktur','Utama','Komisaris','Presiden','Chief','Executive','Officer','Operating','Financial','Technology','Risk','Head','Manager','Purchase','Order','Kantor','Supply','Chain','Credit','Line','Invoice','Financing','Syariah','Dewan','Pengawas','Google','Play','Store','App','Android','Customer','Service','Usaha','Mikro','Kecil','Menengah','Pinjaman','Pendanaan','Pembiayaan','Tim','Kami','Data','Pribadi','Kebijakan','Privasi','Syarat','Ketentuan'}
def tutup_nama(t):
    t = ORANG.sub(lambda m: m.group(0) if any(w.strip('.') in AMAN for w in m.group(0).split()) else '[nama]', t)
    return SATU.sub(lambda m: m.group(0) if m.group(0) in AMAN else '[nama]', t)

def samarkan(teks, e, wil=False):
    t = teks or ''
    nama = [e['nama_pt'], re.sub(r'^PT\.?\s+', '', e['nama_pt'], flags=re.I)]
    if e.get('aplikasi'): nama += [e['aplikasi']] + re.split(r'\s*[/,]\s*', e['aplikasi'])
    dom = re.sub(r'^https?://(www\.)?', '', (e.get('situs') or '').lower()).split('/')[0]
    if dom: nama += [dom, dom.split('.')[0]]
    for v in (e.get('fakta') or {}).values():
        for u in re.findall(r'/web/\d+[a-z_]*/(?:https?://)?(?:www\.)?([a-z0-9.-]+)', (v.get('url') or '').lower()):
            lab = [x for x in u.split('.') if x not in ('www', 'co', 'id', 'com', 'net', 'or', 'io', 'app', 'play', 'google', 'p2p', 'web', 'archive', 'org', 'blog', 'm')]
            nama += [x for x in lab if len(x) >= 4]
    for n in sorted({x.strip() for x in nama if x and len(x.strip()) >= 3}, key=len, reverse=True):
        t = re.sub(re.escape(n), '[platform]', t, flags=re.I)
        c = re.sub(r'[^A-Za-z0-9]', '', n)
        if len(c) >= 4:
            t = re.sub(r'[^A-Za-z0-9]{0,2}'.join(re.escape(ch) for ch in c), '[platform]', t, flags=re.I)
    t = re.sub(r'(https?://)?(www\.)?[a-z0-9-]+\.(co\.id|id|com|net|or\.id|io|app)(/\S*)?', '[situs]', t, flags=re.I)
    t = re.sub(r'com\.[a-z0-9_.]+', '[id aplikasi]', t, flags=re.I)
    if not wil: t = tutup_nama(t)
    kal = re.split(r'(?<=[.!?])\s+', t)
    kal = [('[kalimat tentang status regulator disamarkan]' if BOCOR.search(k) else k) for k in kal]
    return ' '.join(kal).strip()

ent = d['entitas']
rng = random.Random(2361021)
urut = list(range(len(ent))); rng.shuffle(urut)
samaran = {ent[i]['kode']: f'ENT-{n+1:03d}' for n, i in enumerate(urut)}
wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Ringkasan_buta'
ws.append(['kode_samaran'] + [l for _, l in ISI] + ['jumlah_isian_terisi'])
kunci = openpyxl.Workbook(); wk = kunci.active; wk.title = 'Kunci_label'
wk.append(['kode_samaran', 'kode_dataset', 'label', 'nama_pt', 'aplikasi', 'situs'])
wb2 = kunci.create_sheet('Bukti_per_isian'); wb2.append(['kode_samaran', 'kode_dataset', 'isian', 'kutipan_asli', 'url', 'berkas', 'asal'])
bocor_sisa = []
for e in sorted(ent, key=lambda x: samaran[x['kode']]):
    s = samaran[e['kode']]; row = [s]; n = 0
    for f, _ in ISI:
        v = e['fakta'].get(f, {}).get('isi', '')
        if f == 'jenis_pendanaan' and v.startswith(('Konvensional', 'Syariah')): v = v.split(' (')[0]
        if f == 'saluran' and 'didaftarkan ke OJK' in v: v = 'Platform daring (aplikasi dan/atau situs).'
        sv = samarkan(v, e, f == 'wilayah') if v else ''
        if sv: n += 1 if f != 'modal_disetor_aktual' else 0
        if sv and BOCOR.search(sv.replace('[kalimat tentang status regulator disamarkan]', '')): bocor_sisa.append((s, f, sv[:120]))
        row.append(sv or '(tidak ada data publik)')
        if v: wb2.append([s, e['kode'], f, e['fakta'][f].get('kutipan', ''), e['fakta'][f].get('url', ''), e['fakta'][f].get('berkas', ''), e['fakta'][f].get('asal', '')])
    row.append(n); ws.append(row)
    wk.append([s, e['kode'], e['label'], e['nama_pt'], e.get('aplikasi', ''), e.get('situs', '')])
for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F4E78'); c.alignment = Alignment(wrap_text=True, vertical='top')
for i in range(2, len(ISI) + 2): ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = 40
for r in ws.iter_rows(min_row=2):
    for c in r: c.alignment = Alignment(wrap_text=True, vertical='top')
ws.freeze_panes = 'B2'
wb.save(os.path.join(outdir, 'RINGKASAN_UJI_BUTA_120.xlsx'))
for c in wk[1]: c.font = Font(bold=True)
kunci.save(os.path.join(outdir, 'KUNCI_LABEL_DAN_BUKTI_JANGAN_DIBERIKAN_KE_PENILAI.xlsx'))
# satu berkas teks per entitas (untuk dibagikan per entitas)
td = os.path.join(outdir, 'per_entitas'); os.makedirs(td, exist_ok=True)
for r in ws.iter_rows(min_row=2, values_only=True):
    with open(os.path.join(td, r[0] + '.txt'), 'w', encoding='utf-8') as f:
        f.write(f'Ringkasan ide usaha {r[0]}\n\n')
        for (fld, lab), v in zip(ISI, r[1:]): f.write(f'{lab}: {v}\n\n')
# Pindai kata yang mungkin merek tersisa: huruf besar di tengah kata (PinjamYuk), atau KAPITAL ≥4 huruf, atau kata .id/.com
import collections
kand = collections.Counter(); dimana = collections.defaultdict(set)
for r in ws.iter_rows(min_row=2, values_only=True):
    for v in r[1:-1]:
        for w in re.findall(r'\b(?:[A-Z]?[a-z]+[A-Z][A-Za-z]+|[A-Z]{4,}[a-z]*|[A-Z][a-z]{3,})\b', str(v)):
            if w in AMAN or w.lower() in UMUM: continue
            kand[w] += 1; dimana[w].add(r[0])
kandidat = [{'kata': w, 'jumlah': c, 'entitas': sorted(dimana[w])[:10], 'jumlah_entitas': len(dimana[w])} for w, c in kand.most_common()]
json.dump({'bocor_tersisa': bocor_sisa, 'jumlah': len(ent), 'merek_global_disamarkan': len(MEREK_GLOBAL), 'kandidat_merek_untuk_diperiksa': [k for k in kandidat if k['jumlah_entitas'] <= 3][:400]}, open(os.path.join(outdir, '_cek_kebocoran.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ringkasan', len(ent), 'kebocoran tersisa', len(bocor_sisa))
