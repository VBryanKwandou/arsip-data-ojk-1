# Susun folder DATA MENTAH LENGKAP TANPA SENSOR (bukti hukum) dan folder UJI BUTA TERSENSOR (untuk penilai) + manifes SHA-256.
import sys, os, shutil, hashlib, csv, glob, json
sys.stdout.reconfigure(encoding='utf-8')
SP, DST = sys.argv[1], sys.argv[2]           # DST = .../data-ojk
M = os.path.join(DST, 'data-mentah-lengkap-tanpa-sensor'); B = os.path.join(DST, 'uji-buta-tersensor')
for d in (M, B):
    if os.path.isdir(d): shutil.rmtree(d)
def cp(src, dst, pola='*'):
    os.makedirs(dst, exist_ok=True)
    if os.path.isfile(src): shutil.copy2(src, dst); return
    for f in glob.glob(os.path.join(src, '**', pola), recursive=True):
        if os.path.isfile(f):
            t = os.path.join(dst, os.path.relpath(f, src)); os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(f, t)
P = os.path.join(SP, 'profil_120')
cp(os.path.join(SP, 'dataset_90_30'), os.path.join(M, '01_dataset_90_sukses_30_gagal'))
for f in ['isian_profil_120.json', 'isian_profil_120.csv', 'PROFIL_USAHA_120_ENTITAS.xlsx', 'audit_kutipan_ditolak.csv']:
    cp(os.path.join(P, f), os.path.join(M, '02_profil_120_hasil_gabung'))
cp(os.path.join(SP, 'sumber_halaman'), os.path.join(M, '03_sumber_halaman_teks'))
cp(os.path.join(SP, 'dokumen_resmi'), os.path.join(M, '04_dokumen_resmi_pdf'))
for sub in ['langsung', 'pdf_pengumuman']: cp(os.path.join(SP, 'ojk_halaman', sub), os.path.join(M, '05_ojk_go_id', sub))
for f in ['alasan_keluar_76.json', 'alasan_keluar_76.csv', 'cari_4.json', 'tambahan_url.txt']:
    cp(os.path.join(SP, 'ojk_halaman', f), os.path.join(M, '05_ojk_go_id'))
cp(os.path.join(SP, 'pse_komdigi'), os.path.join(M, '06_pse_komdigi'))
cp(os.path.join(SP, 'tangkapan_situs'), os.path.join(M, '07_tangkapan_situs_resmi'))
cp(os.path.join(SP, 'isian_profil'), os.path.join(M, '08_isian_agen_mentah_per_batch'), '*.json')
for f in glob.glob(os.path.join(SP, 'browser', 'log_situs_*.json')) + glob.glob(os.path.join(SP, 'tugas_r3', 'log_*.json')):
    cp(f, os.path.join(M, '09_log_perayapan'))
for f in glob.glob(os.path.join(SP, 'tugas_r3', '*.md')): cp(f, os.path.join(M, '10_instruksi_agen'))
for f in glob.glob(os.path.join(SP, 'alat', '*.py')) + glob.glob(os.path.join(SP, 'browser', '*.py')): cp(f, os.path.join(M, '11_skrip'))
cp(os.path.join(SP, 'profil_120', 'buta', 'KUNCI_LABEL_DAN_BUKTI_JANGAN_DIBERIKAN_KE_PENILAI.xlsx'), os.path.join(M, '12_kunci_uji_buta'))
# versi tersensor (tanpa kunci)
bt = os.path.join(SP, 'profil_120', 'buta')
cp(os.path.join(bt, 'RINGKASAN_UJI_BUTA_120.xlsx'), B); cp(os.path.join(bt, 'per_entitas'), os.path.join(B, 'per_entitas')); cp(os.path.join(bt, '_cek_kebocoran.json'), B)
def manifest(root):
    rows = []
    for f in sorted(glob.glob(os.path.join(root, '**', '*'), recursive=True)):
        if os.path.isfile(f) and not f.endswith('MANIFEST_SHA256.csv'):
            h = hashlib.sha256(open(f, 'rb').read()).hexdigest(); rows.append([os.path.relpath(f, root).replace('\\', '/'), os.path.getsize(f), h])
    with open(os.path.join(root, 'MANIFEST_SHA256.csv'), 'w', newline='', encoding='utf-8') as fo:
        w = csv.writer(fo); w.writerow(['berkas', 'ukuran_byte', 'sha256']); w.writerows(rows)
    return len(rows), sum(r[1] for r in rows)
for r in (M, B):
    n, s = manifest(r); print(os.path.basename(r), n, 'berkas', round(s / 1e6, 1), 'MB')
