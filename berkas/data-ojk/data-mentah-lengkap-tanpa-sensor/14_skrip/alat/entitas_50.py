# Berkas entitas (format sama dengan dataset 120) untuk 50 penyelenggara tambahan: A001-A004 (aktif) dan X001-X046 (keluar).
# Sumber: populasi_170/tambahan_50.csv (hasil baca Direktori OJK) + teks arsip situs Wayback apa adanya.
# Pakai: python -I entitas_50.py <K>
import sys, os, csv, re
sys.stdout.reconfigure(encoding='utf-8')
K = sys.argv[1]; AR = os.path.join(K, 'arsip_situs'); OUT = os.path.join(K, 'dataset_90_30', 'entitas')
IND = {r['nama_pt']: r for r in csv.DictReader(open(os.path.join(K, 'paket_induk', 'semua_170.csv'), encoding='utf-8-sig'))}
def sl(s): return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')
ars = {f[:-4]: f for f in os.listdir(AR) if f.endswith('.txt')}
n = teks = 0
for r in csv.DictReader(open(os.path.join(K, 'populasi_170', 'tambahan_50.csv'), encoding='utf-8-sig')):
    ir = IND.get(r['nama_pt'], {}); cand = []
    for nm in [r['nama_pt']] + [v.strip() for v in (ir.get('varian_nama') or '').split(';') if v.strip()]:
        s = sl(nm); cand += [f for k, f in ars.items() if k == s or (len(s) > 14 and k.startswith(s[:24]))]
    body = ''; url = r['arsip_situs']
    for f in dict.fromkeys(cand):
        t = open(os.path.join(AR, f), encoding='utf-8', errors='ignore').read(); p = t.split('\n\n', 1)
        u = p[0].split('\n')[0].replace('Sumber:', '').strip()
        if len(p) > 1 and len(p[1].strip()) > len(body): body, url = p[1].strip(), u or url
    app = r['aplikasi'] if not re.search(r'\d{3}/N ?B', r['aplikasi'] or '') else ''
    L = [f"Kode: {r['kode']}", f"Label: {r['label']}", f"Dasar label: {r['dasar_label']}", f"Perusahaan: {r['nama_pt']}",
         f"Nama lain di Direktori: {ir.get('varian_nama','')}", f"Aplikasi: {app}", f"Situs: {r['situs']}", f"Jenis usaha: {r['jenis']}",
         f"Tanda terdaftar: {r['tanda_terdaftar']} {r['tanggal_terdaftar']}".rstrip(), f"Izin usaha: {r['kep_izin_usaha']} {r['tanggal_izin_usaha']}".rstrip(),
         f"Tercatat di Direktori OJK: {r['pertama_tercatat']} s.d. {r['terakhir_tercatat']}", f"Arsip situs: {url}", '',
         '--- Teks halaman depan situs (arsip Wayback, apa adanya) ---', body or '[tidak ada teks arsip]']
    open(os.path.join(OUT, f"{r['kode']}_{sl(r['nama_pt'])}.txt"), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    n += 1; teks += len(body) >= 500
print('berkas entitas', n, '| teks arsip >= 500 karakter', teks)
