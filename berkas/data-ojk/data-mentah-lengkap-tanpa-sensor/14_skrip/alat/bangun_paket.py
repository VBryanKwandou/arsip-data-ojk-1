# Susun paket data untuk penguji (22 Des 2026):
#   <DST>/data-mentah-lengkap-tanpa-sensor/  = bukti hukum: semua data mentah tanpa sensor, termasuk kunci uji buta
#   <DST>/uji-buta-tersensor/                = yang dipakai penelitian/penilai: nama disamarkan, tanpa kunci label
# Setiap folder diberi MANIFEST_SHA256.csv. Penyalinan bersifat sinkron (berkas yang sama ukuran dan waktunya tidak disalin ulang;
# berkas lama yang sudah tidak ada di sumber dihapus dari tujuan).
# Pakai: python -I bangun_paket.py <K> <DST>   (DST biasanya <repo>/data-ojk)
import sys, os, shutil, hashlib, csv, glob, json, time, collections
sys.stdout.reconfigure(encoding='utf-8')
K, DST = sys.argv[1], sys.argv[2]
M = os.path.join(DST, 'data-mentah-lengkap-tanpa-sensor'); B = os.path.join(DST, 'uji-buta-tersensor')
UJI18 = ['S%03d' % i for i in range(1, 11)] + ['G%03d' % i for i in range(1, 9)]
TAHAN = {}  # tujuan -> set berkas yang seharusnya ada (untuk membersihkan berkas lama)

def salin(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        s = os.stat(src)
        if os.path.isfile(dst):
            d = os.stat(dst)
            if d.st_size == s.st_size and int(d.st_mtime) == int(s.st_mtime): return
        shutil.copy2(src, dst)
    except OSError as ex:
        print('GAGAL SALIN', src, ex, flush=True)

def folder(src, dst, pola=('*',), kecuali=()):
    if not os.path.isdir(src): print('TIDAK ADA', src); return 0
    n = 0
    for p in pola:
        for f in glob.glob(os.path.join(src, '**', p), recursive=True):
            r = os.path.relpath(f, src)
            if not os.path.isfile(f) or any(x in r.replace('\\', '/') for x in kecuali): continue
            t = os.path.join(dst, r); salin(f, t); TAHAN.setdefault(dst, set()).add(os.path.normcase(os.path.abspath(t))); n += 1
    return n

def berkas(src, dst_dir):
    if os.path.isfile(src):
        t = os.path.join(dst_dir, os.path.basename(src)); salin(src, t); TAHAN.setdefault(dst_dir, set()).add(os.path.normcase(os.path.abspath(t))); return 1
    return 0

def bersihkan():
    # satu himpunan global: folder tujuan bisa bertingkat (mis. 16_.../riset_...), jadi berkas dari kunci lain tidak boleh dianggap lama
    semua = set().union(*TAHAN.values()) if TAHAN else set()
    hapus = 0
    for d in TAHAN:
        for f in glob.glob(os.path.join(d, '**', '*'), recursive=True):
            if os.path.isfile(f) and os.path.normcase(os.path.abspath(f)) not in semua and not f.endswith('MANIFEST_SHA256.csv') and not os.path.basename(f).startswith('00_BACA'):
                os.remove(f); hapus += 1
    return hapus

J = {}
t0 = time.time()
J['01_dataset_90_sukses_30_gagal'] = folder(os.path.join(K, 'dataset_90_30'), os.path.join(M, '01_dataset_90_sukses_30_gagal'))
J['02_populasi_170'] = folder(os.path.join(K, 'populasi_170'), os.path.join(M, '02_populasi_170'), ('*.csv', '*.json', '*.md', '*.xlsx')) + \
    berkas(os.path.join(K, 'paket_induk', 'semua_170.csv'), os.path.join(M, '02_populasi_170'))
PF = os.path.join(K, 'profil_final')
J['03_profil_hasil_gabung'] = folder(PF, os.path.join(M, '03_profil_hasil_gabung'), ('*.json', '*.csv', '*.xlsx'), kecuali=('buta',))
J['04_sumber_halaman_teks'] = folder(os.path.join(K, 'sumber_halaman'), os.path.join(M, '04_sumber_halaman_teks'))
J['05_bukti_pdf'] = folder(os.path.join(K, 'bukti_pdf'), os.path.join(M, '05_bukti_pdf'), ('*.pdf', '*.json'))
J['06_dokumen_resmi_pdf'] = folder(os.path.join(K, 'dokumen_resmi'), os.path.join(M, '06_dokumen_resmi_pdf'))
J['07_ojk_go_id'] = folder(os.path.join(K, 'ojk_halaman'), os.path.join(M, '07_ojk_go_id'))
J['08_pse_komdigi'] = folder(os.path.join(K, 'pse_komdigi'), os.path.join(M, '08_pse_komdigi'))
J['09_tangkapan_situs_resmi'] = folder(os.path.join(K, 'tangkapan_situs'), os.path.join(M, '09_tangkapan_situs_resmi'))
J['10_arsip_situs_wayback'] = folder(os.path.join(K, 'arsip_situs'), os.path.join(M, '10_arsip_situs_wayback'))
J['11_isian_agen_mentah_per_batch'] = folder(os.path.join(K, 'isian_profil'), os.path.join(M, '11_isian_agen_mentah_per_batch'), ('*.json',))
T12 = os.path.join(M, '12_tugas_dan_instruksi_agen')
J['12_tugas_dan_instruksi_agen'] = sum(berkas(f, T12) for f in glob.glob(os.path.join(K, 'tugas', '*.md')) + glob.glob(os.path.join(K, 'tugas', '*.json')) +
                                       glob.glob(os.path.join(K, 'tugas_r3', '*.md')))
T13 = os.path.join(M, '13_log_perayapan_dan_pencarian')
J['13_log_perayapan_dan_pencarian'] = sum(berkas(f, T13) for f in glob.glob(os.path.join(K, 'browser', 'log_*')) + glob.glob(os.path.join(K, 'tugas_r3', 'log_*.json')) +
                                          glob.glob(os.path.join(K, 'log_50', '*.txt')) + glob.glob(os.path.join(K, 'fakta_pulih', '*.txt')) +
                                          glob.glob(os.path.join(K, 'fakta_pulih', '*.json')) + glob.glob(os.path.join(K, 'bukti_pdf', 'log_*.txt')))
T14 = os.path.join(M, '14_skrip')
J['14_skrip'] = sum(berkas(f, os.path.join(T14, os.path.basename(os.path.dirname(f)))) for f in
                    glob.glob(os.path.join(K, 'alat', '*.py')) + glob.glob(os.path.join(K, 'alat', '*.ps1')) +
                    glob.glob(os.path.join(K, 'alat_agen', '*.py')) + glob.glob(os.path.join(K, 'browser', '*.py')))
J['15_aturan'] = folder(os.path.join(K, 'aturan'), os.path.join(M, '15_aturan'))
# 16: data uji 18 entitas (tanpa sensor): isian, daftar sumber, fakta riset uji
T16 = os.path.join(M, '16_data_uji_18_entitas')
os.makedirs(T16, exist_ok=True)
n16 = 0
for nm in ('isian_profil_120.json',):
    p = os.path.join(PF, '120', nm)
    if os.path.isfile(p):
        d = json.load(open(p, encoding='utf-8'))
        sub = [e for e in d['entitas'] if e['kode'] in UJI18]
        tp = os.path.join(T16, 'isian_profil_18_entitas_uji.json')
        json.dump({'disusun': d.get('disusun'), 'keterangan': '18 entitas uji (S001-S010 sukses, G001-G008 gagal), diambil dari ' + nm, 'entitas': sub},
                  open(tp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        TAHAN.setdefault(T16, set()).add(os.path.normcase(os.path.abspath(tp))); n16 += 1
        with open(os.path.join(T16, 'daftar_berkas_sumber_18_entitas_uji.csv'), 'w', newline='', encoding='utf-8-sig') as fo:
            w = csv.writer(fo); w.writerow(['kode', 'berkas_txt', 'baris_sumber'])
            for k in UJI18:
                for f in sorted(glob.glob(os.path.join(K, 'sumber_halaman', k + '__*.txt'))):
                    w.writerow([k, '04_sumber_halaman_teks/' + os.path.basename(f), open(f, encoding='utf-8', errors='ignore').readline().strip()[:300]])
        TAHAN[T16].add(os.path.normcase(os.path.abspath(os.path.join(T16, 'daftar_berkas_sumber_18_entitas_uji.csv')))); n16 += 1
n16 += sum(berkas(f, T16) for f in glob.glob(os.path.join(K, 'isian_profil', 'isian_U*.json')) + glob.glob(os.path.join(K, 'fakta_pulih', '*uji*.json')))
ENTU = os.path.join(os.path.dirname(K), '01_entitas_uji')
n16 += folder(ENTU, os.path.join(T16, 'riset_entitas_uji_1-5des2026'))
J['16_data_uji_18_entitas'] = n16
T17 = os.path.join(M, '17_kunci_uji_buta')
J['17_kunci_uji_buta'] = sum(berkas(f, T17) for f in glob.glob(os.path.join(PF, 'buta*', 'KUNCI_*.xlsx')))
# 18: bahan mentah asli per entitas (HTML/PDF persis seperti diterima tab agen, ambil.py, atau unduhan manual)
J['18_bahan_mentah_asli_html_pdf'] = folder(os.path.join(K, 'mentah'), os.path.join(M, '18_bahan_mentah_asli_html_pdf'))
# 19: antrean dan hasil unduhan manual pengguna (browser fisik) untuk situs yang memblokir otomatisasi
J['19_unduhan_manual_browser_fisik'] = folder(os.path.join(K, 'unduhan_manual'), os.path.join(M, '19_unduhan_manual_browser_fisik'),
                                              ('*.json', '*.html', '*.txt', '*.pdf', '*.htm', '*.mhtml', '*.png', '*.jpg'))
print('mentah', J, round(time.time() - t0), 'detik', flush=True)

# ---- versi tersensor (tanpa kunci) ----
JB = {}
for bd in sorted(glob.glob(os.path.join(PF, 'buta*'))):
    nm = os.path.basename(bd)  # buta_120, buta_50
    tgt = os.path.join(B, nm.replace('buta_', 'profil_'))
    JB[nm] = folder(bd, tgt, ('*.xlsx', '*.txt', '*.json'), kecuali=('KUNCI_',))
    # data uji 18 entitas tersensor: berkas ENT-xxx milik 18 entitas uji
    if nm == 'buta_120':
        kunci = glob.glob(os.path.join(bd, 'KUNCI_*.xlsx'))
        if kunci:
            import openpyxl
            ws = openpyxl.load_workbook(kunci[0], read_only=True)['Kunci_label']
            peta = {r[1]: r[0] for r in ws.iter_rows(min_row=2, values_only=True) if r and r[0]}
            T = os.path.join(B, 'data_uji_18_entitas')
            for k in UJI18:
                s = peta.get(k)
                if s: JB['data_uji_18'] = JB.get('data_uji_18', 0) + berkas(os.path.join(bd, 'per_entitas', s + '.txt'), T)
print('tersensor', JB, flush=True)
print('berkas lama dihapus', bersihkan(), flush=True)

CACHE_P = os.path.join(K, 'tugas', 'cache_sha256_paket.json')
CACHE = json.load(open(CACHE_P, encoding='utf-8')) if os.path.isfile(CACHE_P) else {}
def manifest(root):
    rows = []
    for f in sorted(glob.glob(os.path.join(root, '**', '*'), recursive=True)):
        if os.path.isfile(f) and not f.endswith('MANIFEST_SHA256.csv'):
            st = os.stat(f); kunci = os.path.normcase(os.path.abspath(f)); c = CACHE.get(kunci)
            if c and c[0] == st.st_size and c[1] == int(st.st_mtime):
                hx = c[2]
            else:
                h = hashlib.sha256()
                with open(f, 'rb') as fh:
                    for blk in iter(lambda: fh.read(1 << 20), b''): h.update(blk)
                hx = h.hexdigest(); CACHE[kunci] = [st.st_size, int(st.st_mtime), hx]
            rows.append([os.path.relpath(f, root).replace('\\', '/'), st.st_size, hx])
    json.dump(CACHE, open(CACHE_P, 'w', encoding='utf-8'))
    with open(os.path.join(root, 'MANIFEST_SHA256.csv'), 'w', newline='', encoding='utf-8') as fo:
        w = csv.writer(fo); w.writerow(['berkas', 'ukuran_byte', 'sha256']); w.writerows(rows)
    per = collections.Counter(r[0].split('/')[0] for r in rows); uk = collections.Counter()
    for r in rows: uk[r[0].split('/')[0]] += r[1]
    return len(rows), sum(r[1] for r in rows), per, uk
RING = {}
for r in (M, B):
    n, s, per, uk = manifest(r); RING[os.path.basename(r)] = {'berkas': n, 'MB': round(s / 1e6, 1), 'per_folder': {k: [per[k], round(uk[k] / 1e6, 1)] for k in sorted(per)}}
    print(os.path.basename(r), n, 'berkas', round(s / 1e6, 1), 'MB', flush=True)
json.dump(RING, open(os.path.join(DST, 'ringkasan_paket.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SELESAI', round(time.time() - t0), 'detik')
