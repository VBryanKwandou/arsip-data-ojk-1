# Tunjuk kandidat baris untuk isian yang masih kosong (inti + tambahan) dari berkas sumber entitas yang sudah ada di disk.
# Hasil: tugas/kandidat/<KODE>.json {isian: [{berkas, baris, cuplikan}]}; dipakai agen P3 untuk verifikasi dan kutipan persis.
# Pakai: python -I kandidat_isian.py <K> <berkas_profil_json> [maks_per_isian]
import sys, os, json, re, glob, collections
sys.stdout.reconfigure(encoding='utf-8')
K, PROF = sys.argv[1], sys.argv[2]
MAKS = int(sys.argv[3]) if len(sys.argv) > 3 else 6
SH = os.path.join(K, 'sumber_halaman'); OUT = os.path.join(K, 'tugas', 'kandidat'); os.makedirs(OUT, exist_ok=True)
POLA = {
 'biaya': r'biaya (layanan|platform|admin\w*|keterlambatan|penagihan|provisi|asuransi|transfer)|manfaat ekonomi|bunga (pinjaman|harian|per)|denda|\bfee\b|imbal hasil|\d+[.,]?\d*\s?% ?(per|/) ?(hari|bulan|tahun)|beban (usaha|operasional|pegawai|umum)',
 'pendapatan': r'pendapatan (usaha|jasa|operasional|bunga|dari)|sumber pendapatan|revenue|komisi|imbal jasa|biaya platform',
 'wilayah': r'seluruh indonesia|(\d+|ratusan|puluhan) (kota|kabupaten|provinsi)|wilayah (operasional|layanan|jangkauan)|jabodetabek|jawa|sumatera|kalimantan|sulawesi|cabang di',
 'rencana_sdm': r'direktur utama|direksi|dewan komisaris|komisaris utama|jumlah (karyawan|pegawai)|\d+ (karyawan|pegawai)|chief (executive|operating|technology|risk)|pendiri|co-?founder',
 'calon_pelanggan_awal': r'syarat (pengajuan|peminjam|pinjaman|mengajukan)|warga negara indonesia|\bWNI\b|usia (minimal|min\.?|\d+)|berusia|memiliki (ktp|e-ktp|penghasilan|usaha)|penghasilan tetap|pelaku (usaha|umkm)',
 'tenor_dan_plafon': r'tenor|jangka waktu (pinjaman|pendanaan)|plafon|limit pinjaman|(hingga|sampai|maksimal|maks\.?) rp ?\d|rp ?\d[\d.]* ?(juta|jt)|\d+ (hari|bulan) (hingga|sampai|-)',
 'rencana_gagal_bayar': r'gagal bayar|wanprestasi|penagihan|desk collection|field collection|asuransi (kredit|pinjaman)|penjaminan|kredit macet|keterlambatan pembayaran|restrukturisasi',
 'rencana_data': r'data pribadi|kerahasiaan data|enkripsi|iso ?/?(iec)? ?27001|keamanan (data|informasi)|perlindungan data|ssl|pusat data',
 'layanan': r'layanan (kami|pinjaman|pendanaan|pelanggan)|fitur|cara kerja|proses (pengajuan|pencairan)|pencairan dana',
 'produk': r'produk (kami|pinjaman|pendanaan)|pinjaman (produktif|multiguna|tunai|karyawan|modal|usaha)|invoice financing|supply chain|paylater|cicilan',
 'segmen': r'(untuk|bagi|membantu) (umkm|pelaku usaha|karyawan|petani|nelayan|pedagang|masyarakat|pelajar|mahasiswa)|unbanked|underbanked|segmen',
 'deskripsi_singkat': r'adalah (platform|perusahaan|penyelenggara)|merupakan (platform|perusahaan|penyelenggara)|tentang kami|about us',
 'tahun_berdiri': r'didirikan (pada|tahun|sejak)?|berdiri (sejak|pada|tahun)|sejak tahun (19|20)\d\d|established|founded in|akta pendirian',
 'alamat_kantor': r'\b(jl\.|jalan) [a-z]|gedung|tower|lantai \d|\bkav\.?|kantor pusat|alamat',
 'pemegang_saham': r'pemegang saham|shareholder|kepemilikan saham|struktur kepemilikan|ultimate (beneficial|shareholder)|pengendali',
 'modal_disetor_aktual': r'modal (disetor|ditempatkan|dasar)|paid.?up capital|share capital|modal saham',
 'laporan_keuangan': r'jumlah aset|total aset|total assets|laba (bersih|tahun berjalan|komprehensif)|rugi (bersih|tahun berjalan)|jumlah ekuitas|total ekuitas|jumlah liabilitas|pendapatan usaha',
 'kinerja_penyaluran': r'(total|akumulasi|jumlah) (pinjaman|pendanaan|penyaluran|dana) (yang )?(disalurkan|tersalurkan)?|telah (menyalurkan|mendanai)|outstanding|jumlah (peminjam|pemberi dana|lender|borrower)',
 'tkb90': r'tkb ?90|tingkat keberhasilan (bayar|90)|twp ?90|tingkat wanprestasi',
 'sertifikasi': r'iso ?/?(iec)? ?\d{4,5}|bersertifikat|tersertifikasi|certified|sertifikasi|pci[- ]dss',
 'keanggotaan_asosiasi': r'\bafpi\b|asosiasi fintech|\baftech\b|anggota (resmi )?asosiasi',
 'mitra_kerja_sama': r'(bekerja ?sama|kerja ?sama|bermitra|partner|mitra) (dengan|resmi|strategis|kami)|didukung oleh|bank mitra|mitra (bank|asuransi|penyalur)',
 'kontak_pengaduan': r'pengaduan|layanan konsumen|customer (service|care)|hubungi kami|call ?center|\bcs@|whatsapp|\b(021|0\d{2,3})[- ]?\d{3,}',
 'riwayat_perusahaan': r'dicabut|pencabutan|membatalkan|dibatalkan|berhenti (beroperasi|beroperasi)|tutup|pailit|pkpu|gagal bayar|kasus|diblokir|sanksi|merger|diakuisisi|berganti nama',
 # isian dokumen resmi: catatan "Umum" laporan keuangan audit memuat akta pendirian + pengesahan AHU; halaman manajemen memuat direksi
 'direksi_komisaris': r'direktur utama|presiden direktur|komisaris utama|dewan (direksi|komisaris)|board of (directors|commissioners)|president (director|commissioner)|susunan (direksi|pengurus)',
 'akta_pendirian': r'akta (pendirian|notaris|no\.?|nomor)|didirikan berdasarkan akta|deed of establishment|notarial deed|\bahu-\d|menteri hukum dan hak asasi|surat keputusan menteri kehakiman',
}
RX = {k: re.compile(v, re.I) for k, v in POLA.items()}
TAMBAH = ['tahun_berdiri', 'alamat_kantor', 'pemegang_saham', 'modal_disetor_aktual', 'laporan_keuangan', 'kinerja_penyaluran', 'tkb90',
          'sertifikasi', 'keanggotaan_asosiasi', 'mitra_kerja_sama', 'kontak_pengaduan', 'direksi_komisaris', 'akta_pendirian']
prof = json.load(open(PROF, encoding='utf-8'))['entitas']
stat = collections.Counter()
for e in prof:
    k = e['kode']; fk = e['fakta']
    target = list(e.get('masih_kosong', [])) + [t for t in TAMBAH if t not in fk]
    if e.get('label') == 'gagal' and 'riwayat_perusahaan' not in fk: target.append('riwayat_perusahaan')
    target = [t for t in dict.fromkeys(target) if t in RX]
    files = sorted(glob.glob(os.path.join(SH, k + '__*.txt')))
    # sumber resmi dulu: RIPLAY/LK/PDF situs, lalu halaman langsung, lalu arsip
    files.sort(key=lambda p: (0 if re.search(r'__(r3_dok|live_pdf|p2_.*(riplay|lk|keuangan))', p) else 1 if '__live_' in p or '__p2_' in p else 2, p))
    out = {}
    for t in target:
        hits = []
        for p in files:
            try: lines = open(p, encoding='utf-8', errors='ignore').read().split('\n')
            except Exception: continue
            for i, l in enumerate(lines[2:], start=3):
                if len(l.strip()) < 20: continue
                if RX[t].search(l):
                    c = l.strip()
                    if len(c) < 60 and i < len(lines): c = (c + ' ' + lines[i].strip()).strip()
                    hits.append({'berkas': os.path.basename(p), 'baris': i, 'cuplikan': c[:320]})
                    if sum(1 for h in hits if h['berkas'] == os.path.basename(p)) >= 2: break
            if len(hits) >= MAKS: break
        if hits: out[t] = hits[:MAKS]; stat['isian_berkandidat'] += 1
        else: stat['isian_tanpa_kandidat'] += 1
    json.dump({'kode': k, 'nama_pt': e['nama_pt'], 'label': e.get('label'), 'target': target, 'kandidat': out}, open(os.path.join(OUT, k + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(stat))
