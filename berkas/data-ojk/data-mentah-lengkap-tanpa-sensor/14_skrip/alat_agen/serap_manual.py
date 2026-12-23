# Serap unduhan manual pengguna (browser fisik) untuk permintaan di unduhan_manual/permintaan.json.
# Berkas dicari di unduhan_manual/ (dan subfolder) serta di folder Unduhan pengguna. Dari folder Unduhan HANYA berkas yang
# cocok dengan permintaan yang diambil (nama berkas saran, alamat halaman di dalam berkas, atau nama berkas PDF di URL);
# berkas pribadi lain tidak disentuh dan tidak dicatat.
# Hasil per berkas: salinan asli di unduhan_manual/asli/ dan mentah/<KODE>/, teks di sumber_halaman/<nama>.txt
# (baris 1 "Sumber: <url>", baris 2 cara akses + SHA-256). PDF bukti dibuat pipeline (bukti_pdf.py) seperti sumber lain.
# Halaman captcha / akses ditolak yang tersimpan tidak diserap.
# Pakai: python -I alat_agen/serap_manual.py [--uji]   (--uji: hanya tampilkan yang akan diserap)
import sys, os, re, json, time, html, shutil, hashlib, urllib.parse, msvcrt, email, glob
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(K, 'unduhan_manual'); FJ = os.path.join(D, 'permintaan.json'); FL = os.path.join(D, 'serapan.json')
FOG = os.path.join(D, 'ocr_gagal.json')  # PDF yang OCR-nya tidak menghasilkan teks (tidak diulang tiap putaran)
FSB = os.path.join(D, 'sumber_berkas.json')  # ditulis alat_agen/bantu_captcha.py: nama berkas -> {url asal, cara akses}
SH = os.path.join(K, 'sumber_halaman'); MENTAH = os.path.join(K, 'mentah')
UNDUHAN = os.path.join(os.environ.get('USERPROFILE', r'C:\Users\arche'), 'Downloads')
UJI = '--uji' in sys.argv
EXT = {'.pdf', '.html', '.htm', '.mhtml', '.mht'}
BLOK = (r'captcha|cf-browser-verification|just a moment|access denied|akses ditolak|request rejected|'
        r'attention required|verify you are human|checking your browser|sistem proteksi|bukan robot|not a robot|'
        r'performance & security by cloudflare')
PRIBADI = r'(?i)nayrbryan|arche@|[\\/]Users[\\/]arche\b'  # email/akun/jalur lokal pengguna tidak boleh ikut diterbitkan


def norm(u):
    u = urllib.parse.unquote(u.strip().rstrip('.,;)').lower())
    u = re.sub(r'^https?://(www\.)?', '', u)
    return u.rstrip('/')


def teks_html(h):
    h = re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', h)
    h = re.sub(r'(?i)<br\s*/?>|</(p|div|li|h\d|tr|td|th|section|article|span)>', '\n', h)
    h = html.unescape(re.sub(r'<[^>]+>', ' ', h))
    h = re.sub(r'[ \t\r\f\v\xa0]+', ' ', h)
    return re.sub(r'\n\s*\n+', '\n', h).strip()


def isi_berkas(p):
    """Kembalikan (teks, url_tertanam, jenis)."""
    ext = os.path.splitext(p)[1].lower()
    raw = open(p, 'rb').read()
    if ext == '.pdf':
        import fitz
        d = fitz.open(stream=raw, filetype='pdf')
        halaman = [pg.get_text() for pg in d]
        d.close()
        teks = '\n'.join(halaman)
        url = ''
        for t in (halaman[:1] + halaman[-1:]):  # kaki/kepala cetakan Chrome/Edge memuat alamat halaman
            m = re.search(r'https?://[^\s<>"]+', t)
            if m:
                url = m.group(0); break
        return teks, url, 'pdf'
    if ext in ('.mhtml', '.mht'):
        msg = email.message_from_bytes(raw)
        url = msg.get('Snapshot-Content-Location', '')
        h = ''
        for part in msg.walk():
            if part.get_content_type() == 'text/html':
                h = part.get_payload(decode=True).decode(part.get_content_charset() or 'utf-8', 'replace'); break
        return teks_html(h), url, 'mhtml'
    h = raw.decode('utf-8', 'replace')
    m = re.search(r'<!-- saved from url=\(\d+\)(\S+?) -->', h) or re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', h, re.I) \
        or re.search(r'<meta[^>]+property=["\']og:url["\'][^>]+content=["\']([^"\']+)', h, re.I)
    return teks_html(h), (m.group(1) if m else ''), 'html'


def cocokkan(p, minta, url_tertanam):
    nama = os.path.basename(p)
    dasar = os.path.splitext(nama)[0]
    for r in minta:  # 1. nama berkas saran (boleh ada akhiran " (1)")
        if dasar == r['nama_saran'] or dasar.startswith(r['nama_saran'] + ' ('):
            return r
    if url_tertanam:  # 2. alamat halaman di dalam berkas (bisa terpotong "…" di kaki cetakan)
        u = norm(url_tertanam.replace('…', '').replace('...', ''))
        for r in minta:
            ru = norm(r['url'])
            if u and (u == ru or (len(u) >= 15 and (ru.startswith(u) or u.startswith(ru)))):
                return r
    for r in minta:  # 3. nama berkas PDF di URL
        b = urllib.parse.unquote(os.path.basename(urllib.parse.urlparse(r['url']).path)).lower()
        if b and b.endswith('.pdf') and re.sub(r' \(\d+\)(?=\.pdf$)', '', nama.lower()) == b:
            return r
    return None


def baris_ocr(kata):  # sama dengan alat/ocr_pdf.py: susun kata OCR menjadi baris menurut posisi
    ks = sorted(kata, key=lambda w: w[2] + w[4] / 2); L = []
    for w in ks:
        c = w[2] + w[4] / 2
        if L and abs(c - L[-1][0]) < max(7, w[4] * 0.55):
            L[-1][1].append(w); L[-1][0] = (L[-1][0] * (len(L[-1][1]) - 1) + c) / len(L[-1][1])
        else:
            L.append([c, [w]])
    out = []
    for _, ws in L:
        ws.sort(key=lambda w: w[1]); t = ''; ujung = None
        for w in ws:
            t += ('' if ujung is None else '   ' if w[1] - ujung > w[4] * 1.6 else ' ') + w[0]; ujung = w[1] + w[3]
        out.append(t)
    return '\n'.join(out)


def ocr_pdf(p, maks=60):
    """PDF hasil pindai: OCR bawaan Windows (luring, alat/ocr_windows.ps1). Kembalikan (teks, jumlah karakter OCR)."""
    import fitz, tempfile, subprocess
    d = fitz.open(p); tmp = tempfile.mkdtemp(prefix='ocr_serap_'); n = min(len(d), maks)
    for i in range(n):
        r = d[i].rect; z = min(220 / 72, 4200 / max(r.width, r.height))
        d[i].get_pixmap(matrix=fitz.Matrix(z, z), colorspace=fitz.csGRAY).save(os.path.join(tmp, '%04d.png' % i))
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(K, 'alat', 'ocr_windows.ps1'), '-Folder', tmp],
                   capture_output=True, timeout=1500)
    bag = []; jml = 0
    for i in range(n):
        js = os.path.join(tmp, '%04d.json' % i); t = ''
        if os.path.isfile(js):
            kt = json.load(open(js, encoding='utf-8-sig')).get('kata', [])
            kt = [kt] if kt and isinstance(kt[0], str) else kt
            t = baris_ocr(kt); jml += len(t.strip())
        bag.append('--- Halaman %d ---\n%s' % (i + 1, t))
    d.close(); shutil.rmtree(tmp, ignore_errors=True)
    return '\n\n'.join(bag), jml


def main():
    os.makedirs(os.path.join(D, 'asli'), exist_ok=True)
    k = open(os.path.join(D, 'permintaan.kunci'), 'a+b')
    for _ in range(300):
        try:
            k.seek(0); msvcrt.locking(k.fileno(), msvcrt.LK_NBLCK, 1); break
        except OSError:
            time.sleep(0.2)
    else:
        sys.exit('Antrean permintaan sedang dipakai.')
    try:
        daftar = json.load(open(FJ, encoding='utf-8')) if os.path.exists(FJ) else []
        ledger = json.load(open(FL, encoding='utf-8')) if os.path.exists(FL) else {}
        sumber_b = {}  # sumber_berkas.json (bantu_captcha.py) dan sumber_berkas_*.json (klik_dokumen.py)
        for fsb in sorted(glob.glob(os.path.join(D, 'sumber_berkas*.json'))):
            try:
                sumber_b.update(json.load(open(fsb, encoding='utf-8')))
            except Exception:
                pass
        if not daftar:
            print('Belum ada permintaan.'); return
        mulai = min(time.mktime(time.strptime(r['waktu'], '%Y-%m-%d %H:%M:%S')) for r in daftar) - 3600
        calon = []
        for akar, batas_waktu in ((D, 0), (UNDUHAN, mulai)):
            if not os.path.isdir(akar):
                continue
            for r0, ds, fs in os.walk(akar):
                if akar == UNDUHAN and r0 != UNDUHAN:
                    ds[:] = []  # folder Unduhan: tingkat teratas saja
                if os.path.basename(r0) == 'asli':
                    continue
                for n in fs:
                    p = os.path.join(r0, n)
                    if n != 'DAFTAR_PERMINTAAN.html' and os.path.splitext(n)[1].lower() in EXT and os.path.getmtime(p) >= batas_waktu:
                        calon.append(p)
        gagal_ocr = json.load(open(FOG, encoding='utf-8')) if os.path.exists(FOG) else {}
        diserap = 0
        for p in calon:
            sha = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            if sha in ledger:
                continue
            try:
                teks, url_t, jenis = isi_berkas(p)
            except Exception as e:
                if not p.startswith(UNDUHAN):
                    print('LEWATI (tidak terbaca):', os.path.basename(p), str(e)[:80])
                continue
            semua = [r for r in daftar]  # berkas boleh melengkapi permintaan yang sudah selesai (dokumen kedua)
            r = cocokkan(p, [x for x in semua if x['status'] == 'menunggu'], url_t) or cocokkan(p, semua, url_t)
            if not r:
                if not p.startswith(UNDUHAN):
                    print('LEWATI (tidak cocok dengan permintaan mana pun):', os.path.relpath(p, K))
                continue
            ocr = False
            if len(teks.strip()) < 100 and jenis == 'pdf' and sha not in gagal_ocr:
                try:
                    t_ocr, jml = ocr_pdf(p)
                except Exception as e:
                    t_ocr, jml = '', 0
                if jml >= 100:
                    teks, ocr = t_ocr, True
                else:
                    gagal_ocr[sha] = time.strftime('%Y-%m-%d %H:%M:%S')
                    json.dump(gagal_ocr, open(FOG, 'w', encoding='utf-8'), indent=1)
            if len(teks.strip()) < 100:
                print('LEWATI #%d %s: teks hanya %d karakter (OCR juga tidak menemukan teks, atau halaman kosong)' % (r['id'], os.path.basename(p), len(teks.strip())))
                continue
            # cetakan halaman yang isinya belum termuat hanya berisi kepala (URL) dan kaki ("Disimpan ..."): bukan dokumen
            inti = re.sub(r'(?m)^\s*(https?://\S+|Disimpan [^\n]*|Memuat\.*|Loading\.*)\s*$', '', teks)
            if len(re.sub(r'\s+', '', inti)) < 80:
                print('LEWATI #%d %s: cetakan hanya berisi kepala/kaki halaman, isi halaman tidak termuat' % (r['id'], os.path.basename(p)))
                continue
            # kaki cetakan buatan alat ("Disimpan ... dari browser fisik ...") bukan isi halaman, jadi tidak ikut diperiksa
            if len(teks) < 4000 and re.search(BLOK, re.sub(r'Disimpan [^\n]*dari browser fisik[^\n]*', '', teks), re.I):
                print('LEWATI #%d %s: yang tersimpan halaman captcha/akses ditolak, bukan dokumennya' % (r['id'], os.path.basename(p)))
                continue
            # Berkas ini akan ikut diterbitkan sebagai bukti; halaman yang memuat akun/email pengguna (tersimpan saat login) tidak diserap.
            with open(p, 'rb') as fb:
                mentah_b = fb.read()
            if re.search(PRIBADI, teks) or re.search(PRIBADI.encode(), mentah_b):
                print('LEWATI #%d %s: berkas memuat email/akun pengguna (tersimpan saat login); unduh ulang dari jendela Incognito' % (r['id'], os.path.basename(p)))
                continue
            ext = os.path.splitext(p)[1].lower()
            nama = r['nama_saran']; n = 1
            while os.path.exists(os.path.join(SH, nama + '.txt')):
                n += 1; nama = '%s_%d' % (r['nama_saran'], n)
            url = url_t if (url_t and r['url'] and norm(url_t).startswith(norm(r['url'])[:20]) and '…' not in url_t) else r['url']
            sb = sumber_b.get(os.path.basename(p)) if not p.startswith(UNDUHAN) else None
            if sb and sb.get('url'):
                url = sb['url']
            cara = sb['cara'] if sb and sb.get('cara') else 'Diunduh manual oleh pengguna dengan browser fisik'
            if ocr:
                cara += '; teks di bawah hasil OCR Windows (luring) dari PDF hasil pindai'
                jenis = 'pdf, OCR'
            print('%s #%d %s <- %s (%s, %d karakter) | %s' % ('AKAN' if UJI else 'SERAP', r['id'], nama, os.path.basename(p) if not p.startswith(UNDUHAN) else 'Unduhan/' + os.path.basename(p), jenis, len(teks), url))
            if UJI:
                continue
            os.makedirs(os.path.join(MENTAH, r['kode']), exist_ok=True)
            shutil.copy2(p, os.path.join(D, 'asli', nama + ext))
            shutil.copy2(p, os.path.join(MENTAH, r['kode'], nama + ext))
            open(os.path.join(SH, nama + '.txt'), 'w', encoding='utf-8').write(
                'Sumber: %s\n%s (permintaan #%d dari %s): %s (%s); bahan mentah: mentah/%s/%s%s sha256 %s\n\n%s\n'
                % (url, cara, r['id'], r['agen'], time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(p))), jenis, r['kode'], nama, ext, sha, teks.strip()))
            ledger[sha] = {'permintaan': r['id'], 'berkas': nama + '.txt', 'asal': os.path.basename(p), 'waktu': time.strftime('%Y-%m-%d %H:%M:%S')}
            r['status'] = 'selesai'; r.setdefault('berkas', []).append(nama + '.txt')
            diserap += 1
        if not UJI:
            json.dump(ledger, open(FL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            json.dump(daftar, open(FJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        sisa = sum(1 for r in daftar if r['status'] == 'menunggu')
        print('diserap %d berkas | permintaan menunggu %d dari %d' % (diserap, sisa, len(daftar)))
    finally:
        k.close()
    if not UJI:
        import subprocess
        subprocess.run([sys.executable, '-I', os.path.join(K, 'alat_agen', 'minta_manual.py'), 'halaman'], capture_output=True)


main()
