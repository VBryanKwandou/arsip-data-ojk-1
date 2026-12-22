# Susun daftar tugas P3 (gelombang agen 22 Des 2026) dari profil gabungan terbaru.
# - 120 entitas riset: isian inti dan tambahan yang masih kosong (dari profil_sementara, gabungan tanpa gerbang PDF).
# - 50 entitas populasi tambahan (A001-A004, X001-X046): semua isian dimulai dari nol.
# Keluaran: tugas/daftar_P3_<n>.json dan tugas/ringkasan_P3.json
# Pakai: python -I buat_tugas_p3.py <K>
import sys, os, json, csv, glob
sys.stdout.reconfigure(encoding='utf-8')
K = sys.argv[1]
ISI14 = ['deskripsi_singkat', 'segmen', 'calon_pelanggan_awal', 'produk', 'layanan', 'saluran', 'wilayah', 'jenis_pendanaan',
         'pendapatan', 'biaya', 'tenor_dan_plafon', 'rencana_gagal_bayar', 'rencana_data', 'rencana_sdm']
TAMBAH = ['tahun_berdiri', 'alamat_kantor', 'pemegang_saham', 'modal_disetor_aktual', 'kinerja_penyaluran', 'tkb90', 'sertifikasi',
          'keanggotaan_asosiasi', 'mitra_kerja_sama', 'kontak_pengaduan', 'laporan_keuangan', 'riwayat_perusahaan']
SH = os.path.join(K, 'sumber_halaman')

def berkas_ada(kode):
    return len(glob.glob(os.path.join(SH, kode + '__*'))) + len(glob.glob(os.path.join(K, 'dataset_90_30', 'entitas', kode + '_*')))

prof = json.load(open(os.path.join(K, 'profil_sementara', 'isian_profil_120.json'), encoding='utf-8'))
rows120 = {r['kode']: r for r in csv.DictReader(open(os.path.join(K, 'dataset_90_30', 'dataset_90_sukses_30_gagal.csv'), encoding='utf-8-sig'))}
rows50 = {r['kode']: r for r in csv.DictReader(open(os.path.join(K, 'populasi_170', 'tambahan_50.csv'), encoding='utf-8-sig'))}

def entri(kode, r, fakta):
    gagal = r['label'] in ('gagal', 'keluar_tambahan') or r['kode'].startswith(('G', 'X'))
    kos = [i for i in ISI14 if i not in fakta]
    tam = [i for i in TAMBAH if i not in fakta and (i != 'riwayat_perusahaan' or gagal)]
    status = (r.get('dasar_label') or '').strip()
    if r.get('kep_pencabutan'): status += '; pencabutan ' + r['kep_pencabutan'] + ' ' + (r.get('tanggal_pencabutan') or '') + ' ' + (r.get('jenis_pencabutan') or '')
    return {'kode': kode, 'label': r['label'], 'nama_pt': r['nama_pt'], 'aplikasi': r['aplikasi'], 'situs': r['situs'],
            'jenis': r.get('jenis', ''), 'izin_usaha': (r.get('kep_izin_usaha', '') + ' ' + r.get('tanggal_izin_usaha', '')).strip(),
            'tanda_terdaftar': (r.get('tanda_terdaftar', '') + ' ' + r.get('tanggal_terdaftar', '')).strip(),
            'tercatat_di_direktori': (r.get('pertama_tercatat', '') + ' s.d. ' + r.get('terakhir_tercatat', '')).strip(),
            'status_ojk': status.strip('; '), 'arsip_situs': r.get('arsip_situs', ''),
            'berkas_sumber_yang_sudah_ada': berkas_ada(kode),
            'isian_kosong': kos, 'isian_tambahan_belum_ada': tam, 'isian_sudah_ada': sorted(fakta)}

e120 = []
for e in prof['entitas']:
    r = rows120[e['kode']]
    x = entri(e['kode'], r, e['fakta'])
    x['bobot'] = len(x['isian_kosong']) * 2 + len(x['isian_tambahan_belum_ada'])
    e120.append(x)
e50 = [entri(k, r, {}) for k, r in sorted(rows50.items())]

# 120 entitas: 10 batch x 12, gagal dan sukses diselang agar beban rata (urut bobot menurun, dibagi round-robin)
e120.sort(key=lambda x: -x['bobot'])
batches = [[] for _ in range(10)]
for i, x in enumerate(e120):
    j = i % 20; j = j if j < 10 else 19 - j  # ular: 0..9,9..0
    batches[j].append(x)
# 50 entitas tambahan: 5 batch x 10 (A dan X diselang)
b50 = [[] for _ in range(5)]
for i, x in enumerate(e50): b50[i % 5].append(x)
batches += b50
ring = []
for n, b in enumerate(batches, 1):
    for x in b: x.pop('bobot', None)
    json.dump({'batch': f'P3_{n}', 'entitas': b}, open(os.path.join(K, 'tugas', f'daftar_P3_{n}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ring.append({'batch': f'P3_{n}', 'kode': [x['kode'] for x in b], 'isian_kosong': sum(len(x['isian_kosong']) for x in b),
                 'tambahan_belum_ada': sum(len(x['isian_tambahan_belum_ada']) for x in b)})
json.dump(ring, open(os.path.join(K, 'tugas', 'ringkasan_P3.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in ring: print(r['batch'], len(r['kode']), 'kosong', r['isian_kosong'], 'tambahan', r['tambahan_belum_ada'], ' '.join(r['kode']))
