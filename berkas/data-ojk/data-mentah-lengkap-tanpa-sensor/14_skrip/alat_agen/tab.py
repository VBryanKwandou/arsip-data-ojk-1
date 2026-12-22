# Tab browser milik satu agen (AGEN_ID), untuk penelusuran semi manual langkah demi langkah.
# Chrome asli berjalan di desktop tersembunyi "AgenDesktop2". Jendelanya tidak tampil di layar pengguna,
# tidak mengambil fokus, dan tidak memaksa siapa pun pindah desktop.
# Setiap AGEN_ID punya Chrome, profil (tugas/profil_browser/<AGEN_ID>), port, dan tab sendiri. Agen lain tidak
# memakainya, jadi tidak ada yang menimpa. Tab tetap hidup di antara panggilan (cookie, halaman, riwayat).
# Captcha dan pemeriksaan "bukan robot" TIDAK BOLEH dilewati. Bila muncul, catat di penelusuran dan pakai sumber lain.
#
# Pakai (Git Bash):  AGEN_ID=P4_3 python -I alat_agen/tab.py <perintah> [argumen...]
#   buka <url>                       buka URL di tab ini; cetak judul, URL akhir, cuplikan teks
#   teks [mulai] [panjang]           cetak teks halaman sekarang (default 0 4000)
#   tautan [pola]                    daftar tautan "teks -> href" (disaring regex pola), maks 80
#   klik <teks tautan/tombol | css=SELECTOR>   klik, lalu cetak halaman hasilnya
#   ketik <css=SELECTOR> <teks> [enter]        isi kolom (misalnya kotak cari situs), opsional tekan Enter
#   kembali | gulir                  kembali ke halaman sebelumnya | gulir ke bawah
#   simpan <KODE> [label]            simpan halaman sekarang:
#                                    - sumber_halaman/<KODE>__p2_<label>.txt (baris 1 "Sumber: <url>")
#                                    - mentah/<KODE>/<nama>.html, atau .pdf bila halaman berupa PDF asli
#                                    - mentah/<KODE>/<nama>__cetak_tab.pdf (cetakan halaman seperti terlihat)
#   tutup                            tutup Chrome milik agen ini
# Batas sumber daya (laptop sedang dipakai presentasi): paling banyak 2 Chrome tab agen hidup bersamaan
# (AGEN_MAKS_TAB). Tab yang menganggur lebih dari 5 menit ditutup otomatis. Tab agen yang sedang menjalankan
# perintah tidak pernah ditutup. Bila tab-mu ditutup, perintah berikutnya membuka Chrome baru dengan profil yang sama.
import sys, os, re, time, json, glob, socket, hashlib, html, subprocess, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desktop2

K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = os.path.join(K, 'sumber_halaman'); MENTAH = os.path.join(K, 'mentah')
AID = desktop2.id_agen()
if not AID or len(sys.argv) < 2:
    sys.exit('Pakai: AGEN_ID=P4_n python -I alat_agen/tab.py buka|teks|tautan|klik|ketik|kembali|gulir|simpan|tutup ...')
DPROF = os.path.join(K, 'tugas', 'profil_browser', AID)
FREG = DPROF + '.json'
HARI = time.strftime('%Y-%m-%d')
BLOK = (r'captcha|cf-browser-verification|just a moment|access denied|akses ditolak|request rejected|'
        r'attention required|verify you are human|checking your browser|sistem proteksi|bukan robot|not a robot|'
        r'pencarian belum dapat diproses|performance & security by cloudflare')
CHROME = next((c for c in (r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                            r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
                            os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe')) if os.path.isfile(c)), None)


def kunci_agen():
    import msvcrt
    f = open(DPROF + '.kunci', 'a+b')
    for _ in range(240):
        try:
            f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); return f
        except OSError:
            time.sleep(0.5)
    sys.exit('Tab agen %s sedang dipakai perintah lain lebih dari 2 menit. Coba lagi.' % AID)


def hidup(port):
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/json/version' % port, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def baca_reg():
    try: return json.load(open(FREG, encoding='utf-8'))
    except Exception: return {}


def sedang_dipakai(aid):
    import msvcrt
    try:
        f = open(os.path.join(os.path.dirname(DPROF), aid + '.kunci'), 'a+b')
    except OSError:
        return False
    try:
        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1); return False
    except OSError:
        return True
    finally:
        f.close()


def matikan(reg):
    pid = int(reg.get('pid') or 0)
    if pid:
        r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/FO', 'CSV', '/NH'], capture_output=True, text=True)
        if 'chrome.exe' in r.stdout.lower():
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)], capture_output=True)


def rapikan_tab():
    # Tutup tab agen lain yang menganggur > 5 menit; jaga jumlah Chrome tab hidup <= AGEN_MAKS_TAB.
    maks = int(os.environ.get('AGEN_MAKS_TAB', '2') or 2)
    for _ in range(600):
        lain = []
        for fp in glob.glob(os.path.join(os.path.dirname(DPROF), '*.json')):
            aid = os.path.basename(fp)[:-5]
            if aid == AID:
                continue
            try: r = json.load(open(fp, encoding='utf-8'))
            except Exception: continue
            if not r.get('port') or not hidup(r['port']):
                try: os.remove(fp)
                except OSError: pass
                continue
            lain.append((r.get('terakhir', 0), aid, r, fp))
        lain.sort()
        kelebihan = len(lain) - (maks - 1)
        for t, aid, r, fp in lain:
            if (time.time() - t > 300 or kelebihan > 0) and not sedang_dipakai(aid):
                matikan(r)
                try: os.remove(fp)
                except OSError: pass
                kelebihan -= 1
        if kelebihan <= 0:
            return
        time.sleep(1.0)  # semua tab lain sedang dipakai: tunggu giliran


def tandai_terakhir():
    reg = baca_reg()
    if reg:
        reg['terakhir'] = time.time()
        json.dump(reg, open(FREG, 'w', encoding='utf-8'))


def mulai_chrome():
    reg = baca_reg()
    if reg.get('port') and hidup(reg['port']):
        return reg['port']
    rapikan_tab()
    if not CHROME:
        sys.exit('chrome.exe tidak ditemukan')
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    os.makedirs(DPROF, exist_ok=True)
    args = [CHROME, '--remote-debugging-port=%d' % port, '--remote-debugging-address=127.0.0.1', '--user-data-dir=' + DPROF,
            '--no-first-run', '--no-default-browser-check', '--disable-features=Translate', '--lang=id-ID',
            '--window-size=1300,1000'] + desktop2.ARGS_HEMAT + ['about:blank']
    pid, cara = desktop2.mulai_lepas_di_desktop2(args, cwd=K), 'desktop 2 (berjendela, tersembunyi dari layar pengguna)'
    if not pid:  # desktop 2 tidak tersedia: tetap tanpa jendela sama sekali
        pr = subprocess.Popen(args[:1] + ['--headless=new'] + args[1:], creationflags=0x08000000 | 0x00000008 | 0x00000200,
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
        pid, cara = pr.pid, 'headless (tanpa jendela)'
    for _ in range(60):
        if hidup(port):
            break
        time.sleep(0.5)
    else:
        sys.exit('Chrome agen %s tidak merespons di port %d' % (AID, port))
    json.dump({'port': port, 'pid': pid, 'mulai': time.strftime('%Y-%m-%d %H:%M:%S'), 'cara': cara, 'terakhir': time.time()},
              open(FREG, 'w', encoding='utf-8'))
    print('[Chrome milik %s dimulai: %s, port %d]' % (AID, cara, port))
    return port


def ringkas(pg, n=1500):
    try: t = pg.inner_text('body', timeout=10000)
    except Exception: t = ''
    print('JUDUL:', pg.title()[:150])
    print('URL  :', pg.url)
    if len(t) < 4000 and re.search(BLOK, t, re.I):
        print('TERBLOKIR: halaman proteksi/captcha. Jangan dilewati; catat di penelusuran dan pakai sumber lain (arsip Wayback).')
    print('-' * 60)
    print(re.sub(r'\n\s*\n+', '\n', t)[:n])


def tunggu(pg):
    try: pg.wait_for_load_state('domcontentloaded', timeout=30000)
    except Exception: pass
    time.sleep(2.5)


def label_aman(s):
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')[:50] or 'halaman'


def simpan(ctx, pg, kode, label):
    if not re.fullmatch(r'[SGAX]\d{3}', kode):
        sys.exit('KODE harus seperti S012, G007, A001, atau X012')
    fin = pg.url
    os.makedirs(os.path.join(MENTAH, kode), exist_ok=True)
    nama = '%s__p2_%s' % (kode, label_aman(label or urllib.parse.urlparse(fin).path or 'beranda'))
    n = 1; dasar = nama
    while os.path.exists(os.path.join(SH, nama + '.txt')):
        n += 1; nama = '%s_%d' % (dasar, n)
    raw, jenis, cetak = b'', '', ''
    if re.search(r'\.pdf($|\?)', fin, re.I) or 'pdf' in (pg.evaluate('document.contentType') or '').lower():
        r = ctx.request.get(fin, timeout=90000)
        raw = r.body()
        if raw[:5] != b'%PDF-':
            sys.exit('Gagal mengambil PDF asli dari %s' % fin)
        import fitz
        d = fitz.open(stream=raw, filetype='pdf'); teks = '\n'.join(p.get_text() for p in d); d.close()
        jenis, ext = 'pdf', '.pdf'
    else:
        teks = pg.inner_text('body', timeout=15000)
        if len(teks) < 4000 and re.search(BLOK, teks, re.I):
            sys.exit('TERBLOKIR: halaman proteksi/captcha tidak disimpan. Catat di penelusuran.')
        raw = pg.content().encode('utf-8'); jenis, ext = 'html (tab Chrome agen %s)' % AID, '.html'
        fp = os.path.join(MENTAH, kode, nama + '__cetak_tab.pdf')
        try:
            import base64
            cdp = ctx.new_cdp_session(pg)
            data = cdp.send('Page.printToPDF', {'printBackground': True, 'displayHeaderFooter': True,
                                                'headerTemplate': '<div style="font-size:7px;width:100%;text-align:center">' + html.escape(fin[:150]) + '</div>',
                                                'footerTemplate': '<div style="font-size:7px;width:100%;text-align:center">diakses ' + HARI + ' - <span class="pageNumber"></span>/<span class="totalPages"></span></div>'})['data']
            open(fp, 'wb').write(base64.b64decode(data)); cetak = fp
        except Exception:
            try:  # cadangan: tangkapan layar satu halaman penuh, dibungkus PDF
                import fitz
                png = pg.screenshot(full_page=True)
                img = fitz.open(stream=png, filetype='png'); pdfb = img.convert_to_pdf(); img.close()
                open(fp, 'wb').write(pdfb); cetak = fp
            except Exception:
                cetak = ''
    if not teks or len(teks.strip()) < 100:
        sys.exit('KOSONG/terlalu pendek: %s (%d karakter)' % (fin, len(teks or '')))
    open(os.path.join(MENTAH, kode, nama + ext), 'wb').write(raw)
    sha = hashlib.sha256(raw).hexdigest()
    tambahan = ('; cetak halaman: mentah/%s/%s' % (kode, os.path.basename(cetak))) if cetak else ''
    open(os.path.join(SH, nama + '.txt'), 'w', encoding='utf-8').write(
        'Sumber: %s\nDiakses langsung: %s (%s); bahan mentah: mentah/%s/%s%s sha256 %s%s\n\n%s\n'
        % (fin, HARI, jenis, kode, nama, ext, sha, tambahan, teks.strip()))
    print('TERSIMPAN', nama + '.txt', '|', jenis, '|', len(teks), 'karakter |', fin)
    if cetak: print('CETAK   ', os.path.relpath(cetak, K))
    print(re.sub(r'\s+', ' ', teks)[:600])


def main():
    cmd, a = sys.argv[1].lower(), sys.argv[2:]
    os.makedirs(os.path.dirname(DPROF), exist_ok=True)
    kunci = kunci_agen()
    if cmd == 'tutup':
        reg = baca_reg()
        if reg.get('port') and hidup(reg['port']):
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                br = p.chromium.connect_over_cdp('http://127.0.0.1:%d' % reg['port'])
                try: br.new_browser_cdp_session().send('Browser.close')
                except Exception: pass
        try: os.remove(FREG)
        except OSError: pass
        print('Chrome milik %s ditutup.' % AID); return
    port = mulai_chrome()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.connect_over_cdp('http://127.0.0.1:%d' % port)
        ctx = br.contexts[0] if br.contexts else br.new_context()
        hal = [x for x in ctx.pages if not x.url.startswith(('devtools://', 'chrome-extension://'))]
        pg = hal[-1] if hal else ctx.new_page()
        for x in hal[:-1]:  # satu agen, satu tab
            try: x.close()
            except Exception: pass
        if cmd == 'buka':
            try:
                pg.goto(a[0], timeout=60000, wait_until='domcontentloaded')
            except Exception as e:
                print('Catatan buka:', str(e).splitlines()[0][:200])
            tunggu(pg); ringkas(pg)
        elif cmd == 'teks':
            m = int(a[0]) if a else 0; n = int(a[1]) if len(a) > 1 else 4000
            t = pg.inner_text('body', timeout=15000)
            print('URL:', pg.url, '| total', len(t), 'karakter'); print(t[m:m + n])
        elif cmd == 'tautan':
            pola = a[0] if a else ''
            L = pg.eval_on_selector_all('a[href]', "els=>els.map(e=>[(e.innerText||e.title||'').trim().replace(/\\s+/g,' ').slice(0,90), e.href])")
            k = 0
            for t, h in L:
                if pola and not re.search(pola, t + ' ' + h, re.I): continue
                print('%s -> %s' % (t or '(tanpa teks)', h)); k += 1
                if k >= 80: break
            print('(%d tautan ditampilkan)' % k)
        elif cmd == 'klik':
            t = a[0]
            if re.search(r'robot|captcha|verifikasi manusia|verify', t, re.I):
                sys.exit('Ditolak: captcha/pemeriksaan robot tidak boleh dilewati.')
            n0 = len(ctx.pages)
            if t.startswith('css='):
                pg.click(t[4:], timeout=15000)
            else:
                loc = pg.get_by_role('link', name=re.compile(re.escape(t), re.I))
                if loc.count() == 0: loc = pg.get_by_role('button', name=re.compile(re.escape(t), re.I))
                if loc.count() == 0: loc = pg.get_by_text(t)
                loc.first.click(timeout=15000)
            time.sleep(1.5)
            if len(ctx.pages) > n0:
                baru = ctx.pages[-1]
                try: pg.close()
                except Exception: pass
                pg = baru
            tunggu(pg); ringkas(pg)
        elif cmd == 'ketik':
            if not a[0].startswith('css='):
                sys.exit('Pakai: ketik css=SELECTOR "teks" [enter]')
            if re.search(r'captcha|robot', a[0], re.I):
                sys.exit('Ditolak: captcha/pemeriksaan robot tidak boleh dilewati.')
            pg.fill(a[0][4:], a[1], timeout=15000)
            if len(a) > 2 and a[2].lower() == 'enter':
                pg.press(a[0][4:], 'Enter'); tunggu(pg)
            ringkas(pg)
        elif cmd == 'kembali':
            pg.go_back(timeout=30000); tunggu(pg); ringkas(pg)
        elif cmd == 'gulir':
            pg.mouse.wheel(0, 1600); time.sleep(1.5); ringkas(pg, 800)
        elif cmd == 'simpan':
            simpan(ctx, pg, a[0].upper(), a[1] if len(a) > 1 else '')
        else:
            sys.exit('Perintah tidak dikenal: ' + cmd)
    tandai_terakhir()
    kunci.close()


main()
