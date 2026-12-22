# Hitung SHA-256 semua berkas paket di repo sebelum bangun_paket.py dijalankan ulang,
# dengan kunci cache yang sama persis (path absolut normcase, ukuran, mtime).
# Pakai: python -I hangatkan_cache_sha.py <K> <DST data-ojk>
import sys, os, glob, json, hashlib
sys.stdout.reconfigure(encoding='utf-8')
K, DST = sys.argv[1], sys.argv[2]
CACHE_P = os.path.join(K, 'tugas', 'cache_sha256_paket.json')
CACHE = json.load(open(CACHE_P, encoding='utf-8')) if os.path.isfile(CACHE_P) else {}
n = 0; b = 0
for root in (os.path.join(DST, 'data-mentah-lengkap-tanpa-sensor'), os.path.join(DST, 'uji-buta-tersensor')):
    for f in glob.glob(os.path.join(root, '**', '*'), recursive=True):
        if not os.path.isfile(f) or f.endswith('MANIFEST_SHA256.csv'): continue
        st = os.stat(f); kunci = os.path.normcase(os.path.abspath(f)); c = CACHE.get(kunci)
        if c and c[0] == st.st_size and c[1] == int(st.st_mtime): continue
        h = hashlib.sha256()
        with open(f, 'rb') as fh:
            for blk in iter(lambda: fh.read(1 << 20), b''): h.update(blk)
        CACHE[kunci] = [st.st_size, int(st.st_mtime), h.hexdigest()]; n += 1; b += st.st_size
        if n % 1000 == 0:
            json.dump(CACHE, open(CACHE_P, 'w', encoding='utf-8')); print(n, 'berkas', round(b / 1e6), 'MB', flush=True)
json.dump(CACHE, open(CACHE_P, 'w', encoding='utf-8'))
print('SELESAI', n, 'berkas', round(b / 1e6), 'MB')
