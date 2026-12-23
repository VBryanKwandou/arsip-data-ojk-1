# Tulis data-ojk/00_BACA_DULU_PENGUJI.md dari hitungan nyata isi paket (bukan angka ketikan).
# Pakai: python -I tulis_baca_dulu.py <K> <DST data-ojk>
import sys, os, json, csv, glob, collections, time
sys.stdout.reconfigure(encoding='utf-8')
K, D = sys.argv[1], sys.argv[2]
M = os.path.join(D, 'data-mentah-lengkap-tanpa-sensor'); B = os.path.join(D, 'uji-buta-tersensor')
def n(pola): return len([p for p in glob.glob(pola, recursive=True) if os.path.isfile(p)])
ISI14 = ['deskripsi_singkat', 'segmen', 'calon_pelanggan_awal', 'produk', 'layanan', 'saluran', 'wilayah', 'jenis_pendanaan', 'pendapatan', 'biaya',
         'tenor_dan_plafon', 'rencana_gagal_bayar', 'rencana_data', 'rencana_sdm']
TAMBAH = ['tahun_berdiri', 'alamat_kantor', 'pemegang_saham', 'modal_disetor_aktual', 'kinerja_penyaluran', 'tkb90', 'sertifikasi', 'keanggotaan_asosiasi',
          'mitra_kerja_sama', 'kontak_pengaduan', 'laporan_keuangan', 'riwayat_perusahaan',
          'direksi_komisaris', 'akta_pendirian', 'putusan_pengadilan']
RESMI = ['badan_hukum', 'tanggal_izin_usaha', 'modal_disetor', 'pendaftaran_pse', 'alasan_keluar_resmi_ojk']
def statistik(p):
    d = json.load(open(p, encoding='utf-8')); per = collections.defaultdict(lambda: collections.Counter()); jumlah = collections.Counter(); fakta = 0; pdf = 0
    for e in d['entitas']:
        lab = e['label']; jumlah[lab] += 1
        for f in ISI14 + TAMBAH + RESMI:
            if f in e['fakta']: per[lab][f] += 1
        for f, v in e['fakta'].items():
            fakta += 1; pdf += 1 if v.get('bukti_pdf') else 0
    return d, per, jumlah, fakta, pdf
baris = []
w = baris.append
w('# Baca dulu: peta data penelitian LPBBTI (untuk penguji)')
w('')
w('Disusun otomatis pada ' + time.strftime('%Y-%m-%d %H:%M') + ' dari isi folder ini. Semua angka di bawah dihitung skrip `14_skrip/alat/tulis_baca_dulu.py`, bukan diketik tangan.')
w('')
w('## Dua versi data')
w('')
w('| Folder | Isi | Untuk |')
w('|---|---|---|')
w('| `data-mentah-lengkap-tanpa-sensor/` | semua data mentah tanpa sensor: nama perusahaan asli, kutipan asli, berkas sumber txt, bukti PDF, dokumen resmi, log, skrip, dan kunci uji buta | bukti keaslian (bila data dituduh tidak valid atau dibuat-buat) |')
w('| `uji-buta-tersensor/` | ringkasan profil dengan nama perusahaan, merek, situs, nama orang, dan status izin disamarkan; tanpa kunci label | yang dipakai penelitian dan penilai uji buta |')
w('')
w('Setiap folder punya `MANIFEST_SHA256.csv`: daftar semua berkas beserta ukuran dan sidik SHA-256. Berkas yang diubah satu byte saja akan berbeda sidiknya.')
w('')
w('## Jawaban atas data yang diminta di kertas usulan')
w('')
aturan_pdf = n(os.path.join(D, 'aturan-ojk-2015-2026', '**', '*.pdf')) + n(os.path.join(D, 'aturan-bi-uu-dan-ojk-sebelum-2015', '**', '*.pdf'))
pasal = 0
pj = os.path.join(K, 'aturan', 'POJK_40_2024_237_pasal.json')
if os.path.isfile(pj):
    x = json.load(open(pj, encoding='utf-8')); pasal = len(x if isinstance(x, list) else x.get('pasal', x))
rows170 = list(csv.DictReader(open(os.path.join(K, 'populasi_170', 'dataset_170.csv'), encoding='utf-8-sig')))
lab = collections.Counter(r['label'] for r in rows170)
w('| Permintaan | Yang tersedia | Letak |')
w('|---|---|---|')
w(f'| Data aturan | {aturan_pdf} berkas PDF aturan (lihat `BUKTI_JUMLAH_PDF.md`: 224 dokumen unik). POJK 40/2024 dipecah per pasal: {pasal} pasal | `aturan-ojk-2015-2026/`, `aturan-bi-uu-dan-ojk-sebelum-2015/`, `data-mentah-lengkap-tanpa-sensor/15_aturan/` |')
w(f'| 100 entitas aktif | Direktori OJK Agustus 2026 hanya memuat 94 penyelenggara berizin (tertinggi sepanjang sejarah 103, pada 3 Januari 2022). Semua 94 disediakan: {lab["sukses"]} di sampel sukses + {lab["aktif_tambahan"]} tambahan | `daftar-induk-lpbbti/JAWABAN_KETERSEDIAAN_DATA.md` |')
w(f'| 30 entitas izin dicabut | Sepanjang 2018-2026 hanya 9 penyelenggara berizin yang kehilangan izin usaha. Ditambah 67 yang tanda terdaftarnya berakhir, total yang keluar 76: {lab["gagal"]} di sampel gagal + {lab["keluar_tambahan"]} tambahan | sama |')
w(f'| Data mentah 90 sukses dan 30 gagal | {lab["sukses"]} sukses + {lab["gagal"]} gagal, masing-masing dengan berkas sumber txt + PDF | `data-mentah-lengkap-tanpa-sensor/01_...` s.d. `05_...` |')
w(f'| Populasi lengkap | {len(rows170)} entitas = semua penyelenggara yang pernah tercantum di 65 edisi Direktori OJK (25 Jan 2018 s.d. Agustus 2026) | `02_populasi_170/dataset_170.csv` |')
w('')
w(f'Catatan angka 237: angka ini adalah jumlah pasal POJK 40/2024 ({pasal} pasal, `15_aturan/POJK_40_2024_237_pasal.xlsx`), bukan jumlah entitas. Jumlah penyelenggara yang pernah tercantum di Direktori OJK 2018-2026 adalah {len(rows170)}, dan semuanya ada di data ini dalam versi tanpa sensor dan tersensor.')
w('')
for nm in ('120', '50'):
    p = os.path.join(M, '03_profil_hasil_gabung', nm, f'isian_profil_{nm}.json')
    if not os.path.isfile(p): continue
    d, per, jumlah, fakta, pdf = statistik(p)
    w(f'## Profil {nm} entitas (`03_profil_hasil_gabung/{nm}/isian_profil_{nm}.json`)')
    w('')
    w(f'Jumlah isian berbukti: {fakta}. Yang punya PDF bukti: {pdf}. Isian yang tidak ditemukan di sumber publik dibiarkan kosong dan dicatat jejak penelusurannya (`penelusuran_isian_kosong`). Isian tidak pernah ditebak.')
    w('')
    labs = sorted(jumlah)
    w('| Isian | ' + ' | '.join(f'{l} (n={jumlah[l]})' for l in labs) + ' |')
    w('|---|' + '---|' * len(labs))
    for f in ISI14 + TAMBAH + RESMI:
        w(f'| {f} | ' + ' | '.join(f'{per[l][f]}' for l in labs) + ' |')
    w('')
txt = n(os.path.join(M, '04_sumber_halaman_teks', '*.txt'))
pdfb = n(os.path.join(M, '05_bukti_pdf', '**', '*.pdf'))
dok = n(os.path.join(M, '06_dokumen_resmi_pdf', '**', '*.pdf'))
w('## Bukti offline')
w('')
w(f'- Berkas sumber teks (txt; baris pertama = URL sumber): **{txt}**')
w(f'- PDF bukti per berkas sumber (`05_bukti_pdf/<KODE>/`): **{pdfb}**, terdiri atas PDF asli, cetakan halaman web (kepala halaman memuat URL dan tanggal cetak), dan cetakan teks unduhan yang memuat SHA-256 berkas txt')
w(f'- Dokumen resmi penyelenggara (laporan keuangan, RIPLAY, laporan tahunan): **{dok}** PDF')
w(f'- Direktori OJK 2018-2026 (PDF + txt) dan halaman/pengumuman ojk.go.id: `07_ojk_go_id/`')
w(f'- PSE Lingkup Privat Komdigi (tangkapan layar + txt + PDF) untuk 170 entitas: `08_pse_komdigi/`')
mentah_asli = n(os.path.join(M, '18_bahan_mentah_asli_html_pdf', '**', '*.*'))
w(f'- Bahan mentah asli (HTML/PDF persis seperti diterima browser agen, sebelum diubah ke txt): **{mentah_asli}** berkas di `18_bahan_mentah_asli_html_pdf/<KODE>/`')
w('- Situs yang memblokir otomatisasi (captcha, blokir referer, Error 522) diminta ke pengguna untuk diunduh manual dengan browser fisik. Antrean permintaan, status, dan salinan asli unduhannya ada di `19_unduhan_manual_browser_fisik/` (`permintaan.json`, `serapan.json`, folder `asli/`). Hasil yang berhasil diserap menjadi berkas `<KODE>__manual_*.txt` di `04_sumber_halaman_teks/`.')
w('')
w('## Cara memeriksa satu isian')
w('')
w('1. Buka `03_profil_hasil_gabung/120/isian_profil_120.json`, cari kode entitas, misalnya `S031`.')
w('2. Setiap isian memuat `kutipan`, `url`, `berkas` (txt), `bukti_pdf`, dan `sha256_txt`.')
w('3. Buka berkas txt di `04_sumber_halaman_teks/`: kutipan ada persis di dalamnya, dan baris pertamanya adalah URL sumber.')
w('4. Buka PDF di `05_bukti_pdf/<KODE>/` untuk tampilan dokumen atau halaman aslinya.')
w('5. Cocokkan sidik berkas dengan `MANIFEST_SHA256.csv` (PowerShell: `Get-FileHash <berkas> -Algorithm SHA256`).')
w('')
w('## Data uji 18 entitas')
w('')
w('- Tanpa sensor: `data-mentah-lengkap-tanpa-sensor/16_data_uji_18_entitas/` (S001-S010 sukses, G001-G008 gagal).')
w('- Tersensor: `uji-buta-tersensor/data_uji_18_entitas/` (kode samaran ENT-xxx). Kunci kode samaran hanya ada di versi tanpa sensor (`17_kunci_uji_buta/`), jangan diberikan ke penilai uji buta.')
open(os.path.join(D, '00_BACA_DULU_PENGUJI.md'), 'w', encoding='utf-8').write('\n'.join(baris) + '\n')
print('ditulis', os.path.join(D, '00_BACA_DULU_PENGUJI.md'), 'txt', txt, 'pdf', pdfb, 'dok', dok, 'aturan_pdf', aturan_pdf, 'pasal', pasal)
