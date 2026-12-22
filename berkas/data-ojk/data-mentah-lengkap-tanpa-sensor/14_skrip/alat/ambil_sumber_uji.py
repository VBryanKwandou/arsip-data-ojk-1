# Unduh ulang sumber fakta 18 entitas uji (riset 1-5 Des 2026) agar setiap kutipan punya berkas txt + bahan mentah offline,
# lalu tulis isian_profil/isian_U1_uji.json berisi fakta yang kutipannya ditemukan persis di berkas yang baru diunduh.
# Pakai: python -I ambil_sumber_uji.py <K>
import sys, os, json, re, subprocess, unicodedata, glob, hashlib, time
sys.stdout.reconfigure(encoding='utf-8')
K = sys.argv[1]; PY = sys.executable
SH = os.path.join(K, 'sumber_halaman')
prof = json.load(open(os.path.join(K, 'profil_120', 'isian_profil_120.json'), encoding='utf-8'))['entitas']
nama = {e['kode']: e['nama_pt'] for e in prof}

def nz(s):
    s = unicodedata.normalize('NFKC', s or '').replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
    return re.sub(r'\s+', ' ', s).strip().lower()

def cocok(q, t):
    q = nz(q)
    if len(q) >= 15 and q in t: return True
    parts = [p.strip() for p in re.split(r'\.\.\.|…', q) if len(p.strip()) >= 15]
    return bool(parts) and all(p in t for p in parts)

fakta = []
for e in prof:
    for i, v in e['fakta'].items():
        if (v.get('asal') or '').startswith('riset entitas uji'):
            fakta.append({'kode': e['kode'], 'isian': i, 'isi': v.get('isi', ''), 'kutipan': v.get('kutipan', ''), 'url': (v.get('url') or '').strip()})
lp = os.path.join(K, 'fakta_pulih', 'uji_sumber_log.json')
log = json.load(open(lp, encoding='utf-8')) if os.path.isfile(lp) else {}
pasang = []
for f in fakta:
    if f['url'].startswith('http') and (f['kode'], f['url']) not in pasang: pasang.append((f['kode'], f['url']))
print('fakta', len(fakta), 'url', len(pasang), flush=True)
for kode, url in pasang:
    key = kode + ' ' + url
    if key in log and log[key].get('berkas'): continue
    label = 'uji_' + hashlib.sha1(url.encode()).hexdigest()[:8]
    try:
        r = subprocess.run([PY, '-I', os.path.join(K, 'alat_agen', 'ambil.py'), kode, url, label], capture_output=True, timeout=200)
        out = (r.stdout + r.stderr).decode('utf-8', 'ignore')
    except subprocess.TimeoutExpired:
        out = 'GAGAL batas waktu'
    m = re.search(r'TERSIMPAN (\S+\.txt)', out)
    log[key] = {'berkas': m.group(1) if m else '', 'pesan': out.strip().split('\n')[0][:200]}
    print(kode, 'OK ' + m.group(1) if m else 'GAGAL ' + log[key]['pesan'][:120], flush=True)
    json.dump(log, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    time.sleep(1)

cache = {}
def teks(b):
    p = os.path.join(SH, b)
    if p not in cache: cache[p] = nz(open(p, encoding='utf-8', errors='ignore').read())
    return cache[p]
def sumber(b):
    l = open(os.path.join(SH, b), encoding='utf-8', errors='ignore').readline()
    return l.split(':', 1)[1].strip() if l.startswith('Sumber:') else ''
def jenis(u):
    u = u.lower()
    if 'web.archive.org' in u: return 'arsip_wayback'
    if 'ojk.go.id' in u: return 'dokumen_resmi_ojk'
    if 'play.google' in u or 'apps.apple' in u: return 'toko_aplikasi'
    if any(x in u for x in ('kontan', 'detik', 'republika', 'cnbc', 'cnn', 'bisnis.com', 'katadata', 'jawapos', 'kompas', 'tempo', 'infobank', 'swa.co', 'investor.id', 'selular', 'youngster', 'timesindonesia', 'bareksa')): return 'media'
    if 'afpi.or.id' in u: return 'direktori_pihak_ketiga'
    return 'situs_resmi'
hasil = {}; st = {'cocok_url_sama': 0, 'cocok_berkas_lain': 0, 'tidak_cocok': 0, 'tanpa_url': 0}
belum = []
for f in fakta:
    k = f['kode']; cand = []
    b0 = log.get(k + ' ' + f['url'], {}).get('berkas') if f['url'] else ''
    if b0 and os.path.isfile(os.path.join(SH, b0)): cand.append(b0)
    lain = sorted(os.path.basename(p) for p in glob.glob(os.path.join(SH, k + '__*.txt')) if os.path.basename(p) != b0)
    pilih = ''
    for b in cand + lain:
        if f['kutipan'] and cocok(f['kutipan'], teks(b)): pilih = b; break
    if not f['url']: st['tanpa_url'] += 1
    if not pilih:
        st['tidak_cocok'] += 1; belum.append(f); continue
    st['cocok_url_sama' if pilih == b0 else 'cocok_berkas_lain'] += 1
    u = sumber(pilih) or f['url']
    e = hasil.setdefault(k, {'kode': k, 'nama_pt': nama.get(k, ''), 'fakta': {}, 'catatan': 'fakta riset entitas uji 1-5 Des 2026; sumber diunduh ulang ' + time.strftime('%Y-%m-%d')})
    e['fakta'][f['isian']] = {'isi': f['isi'], 'kutipan': f['kutipan'], 'berkas': pilih, 'url': u, 'jenis_sumber': jenis(u), 'asal': 'riset entitas uji 1-5 Des 2026'}
json.dump({'batch': 'U1_uji', 'entitas': list(hasil.values())}, open(os.path.join(K, 'isian_profil', 'isian_U1_uji.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(belum, open(os.path.join(K, 'fakta_pulih', 'uji_belum_cocok.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('HASIL', st, 'entitas', len(hasil), flush=True)
