# Susun daftar tugas P4 (22 Des 2026 sore) dari profil final yang sudah lolos gerbang PDF.
# Sasaran: isian yang masih kosong di 170 entitas (120 riset + 50 populasi tambahan), dengan dokumen resmi.
# Keluaran: tugas/daftar_P4_<n>.json dan tugas/ringkasan_P4.json
# Pakai: python -I buat_tugas_p4.py <K> [jumlah_batch]
import sys, os, json, csv, glob
sys.stdout.reconfigure(encoding='utf-8')
K = sys.argv[1]
NB = int(sys.argv[2]) if len(sys.argv) > 2 else 15
ISI14 = ['deskripsi_singkat', 'segmen', 'calon_pelanggan_awal', 'produk', 'layanan', 'saluran', 'wilayah', 'jenis_pendanaan',
         'pendapatan', 'biaya', 'tenor_dan_plafon', 'rencana_gagal_bayar', 'rencana_data', 'rencana_sdm']
TAMBAH = ['tahun_berdiri', 'alamat_kantor', 'pemegang_saham', 'modal_disetor_aktual', 'kinerja_penyaluran', 'tkb90', 'sertifikasi',
          'keanggotaan_asosiasi', 'mitra_kerja_sama', 'kontak_pengaduan', 'laporan_keuangan', 'riwayat_perusahaan',
          'direksi_komisaris', 'akta_pendirian', 'putusan_pengadilan']
HANYA_GAGAL = {'riwayat_perusahaan', 'putusan_pengadilan'}
SH = os.path.join(K, 'sumber_halaman')

def berkas_ada(kode):
    return len(glob.glob(os.path.join(SH, kode + '__*'))) + len(glob.glob(os.path.join(K, 'dataset_90_30', 'entitas', kode + '_*')))

def ada(fakta, isian):
    return any(k == isian or k.startswith(isian + '_') for k in fakta)

rows = {}
for p in (os.path.join(K, 'dataset_90_30', 'dataset_90_sukses_30_gagal.csv'), os.path.join(K, 'populasi_170', 'tambahan_50.csv')):
    rows.update({r['kode']: r for r in csv.DictReader(open(p, encoding='utf-8-sig'))})
semua = []
for p in (os.path.join(K, 'profil_final', '120', 'isian_profil_120.json'), os.path.join(K, 'profil_final', '50', 'isian_profil_50.json')):
    semua += json.load(open(p, encoding='utf-8'))['entitas']

tugas = []
for e in semua:
    k = e['kode']; r = rows[k]; f = e.get('fakta') or {}
    gagal = r['label'] in ('gagal', 'keluar_tambahan') or k.startswith(('G', 'X'))
    kos = [i for i in ISI14 if not ada(f, i)]
    tam = [i for i in TAMBAH if not ada(f, i) and (i not in HANYA_GAGAL or gagal)]
    status = (r.get('dasar_label') or '').strip()
    if r.get('kep_pencabutan'): status += '; pencabutan ' + r['kep_pencabutan'] + ' ' + (r.get('tanggal_pencabutan') or '') + ' ' + (r.get('jenis_pencabutan') or '')
    jejak = {}
    for isian, lst in (e.get('penelusuran_isian_kosong') or {}).items():
        if isian in kos or isian in tam:
            jejak[isian] = [str(x)[:160] for x in lst][:10]
    tugas.append({'kode': k, 'label': r['label'], 'nama_pt': r['nama_pt'], 'aplikasi': r['aplikasi'], 'situs': r['situs'],
                  'jenis': r.get('jenis', ''), 'izin_usaha': (r.get('kep_izin_usaha', '') + ' ' + r.get('tanggal_izin_usaha', '')).strip(),
                  'tanda_terdaftar': (r.get('tanda_terdaftar', '') + ' ' + r.get('tanggal_terdaftar', '')).strip(),
                  'tercatat_di_direktori': (r.get('pertama_tercatat', '') + ' s.d. ' + r.get('terakhir_tercatat', '')).strip(),
                  'status_ojk': status.strip('; '), 'arsip_situs': r.get('arsip_situs', ''),
                  'berkas_sumber_yang_sudah_ada': berkas_ada(k),
                  'isian_kosong': kos, 'isian_tambahan_belum_ada': tam, 'isian_sudah_ada': sorted(f),
                  'jejak_penelusuran_P3_yang_gagal': jejak,
                  'bobot': len(kos) * 2 + len(tam)})

tugas = [t for t in tugas if t['isian_kosong'] or t['isian_tambahan_belum_ada']]
tugas.sort(key=lambda x: -x['bobot'])
batches = [[] for _ in range(NB)]
for i, x in enumerate(tugas):
    j = i % (2 * NB); j = j if j < NB else 2 * NB - 1 - j
    batches[j].append(x)
ring = []
for n, b in enumerate(batches, 1):
    for x in b: x.pop('bobot', None)
    json.dump({'batch': f'P4_{n}', 'entitas': b}, open(os.path.join(K, 'tugas', f'daftar_P4_{n}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ring.append({'batch': f'P4_{n}', 'kode': [x['kode'] for x in b], 'isian_kosong': sum(len(x['isian_kosong']) for x in b),
                 'tambahan_belum_ada': sum(len(x['isian_tambahan_belum_ada']) for x in b)})
json.dump(ring, open(os.path.join(K, 'tugas', 'ringkasan_P4.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('entitas bertugas', len(tugas), 'isian inti kosong', sum(len(t['isian_kosong']) for t in tugas),
      'isian tambahan kosong', sum(len(t['isian_tambahan_belum_ada']) for t in tugas))
for r in ring: print(r['batch'], len(r['kode']), 'kosong', r['isian_kosong'], 'tambahan', r['tambahan_belum_ada'], ' '.join(r['kode']))
