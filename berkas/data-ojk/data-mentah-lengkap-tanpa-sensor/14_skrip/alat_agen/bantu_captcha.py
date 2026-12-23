# Bantu captcha manual untuk permintaan unduhan manual yang masih "menunggu" (unduhan_manual/permintaan.json).
# Membuka SATU jendela Chrome terlihat dengan profil terpisah (bukan Chrome pribadi pengguna, tanpa login apa pun).
# Pengguna hanya mencentang captcha / "Saya bukan robot" dengan tangannya sendiri. Skrip tidak pernah mengklik,
# mengetik, atau menyuntik apa pun ke halaman captcha; skrip hanya menunggu sampai halaman aslinya tampil.
# Yang disimpan:
#   halaman            -> unduhan_manual/<nama_saran>.pdf (cetak Chrome; kepala = alamat halaman, kaki = waktu simpan)
#   dokumen PDF / putusan -> unduhan_manual/<nama_saran> (k).pdf (berkas asli dari situs)
#   HTML mentah        -> unduhan_manual/asli/html_<nama berkas>.html (arsip, tidak diserap)
# Alamat asal tiap berkas dicatat di unduhan_manual/sumber_berkas.json (dipakai serap_manual.py untuk baris "Sumber:").
# Status langsung: tugas/status_captcha.html (tab pertama jendela). Hasil akhir: tugas/hasil_bantu_captcha.json.
# Pakai: python -I alat_agen/bantu_captcha.py [id ...]
import sys, os, re, json, time, html, base64, socket, threading, subprocess, urllib.request, urllib.parse, pathlib
import websocket
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(K, 'unduhan_manual'); FJ = os.path.join(D, 'permintaan.json'); FSB = os.path.join(D, 'sumber_berkas.json')
ASLI = os.path.join(D, 'asli')
TMPD = os.path.join(K, 'tugas', 'unduh_sementara')
FST = os.path.join(K, 'tugas', 'status_captcha.html')
FREG = os.path.join(K, 'tugas', 'captcha_chrome.json')
FHASIL = os.path.join(K, 'tugas', 'hasil_bantu_captcha.json')
FLOG = os.path.join(K, 'tugas', 'log_bantu_captcha.txt')
# Jalur profil sengaja tidak memuat '04_data_lengkap' / 'profil_browser' supaya jendela ini tidak disembunyikan jaga_layar.py.
PROF = os.path.join(os.environ.get('LOCALAPPDATA', r'C:\Users\Public'), 'captcha_manual_skripsi')
CHROME = next((c for c in (r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                           r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
                           os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe')) if os.path.isfile(c)), None)
MAKS_PDF = 40 * 1024 * 1024
BATAS_CAPTCHA = int(os.environ.get('BANTU_BATAS_CAPTCHA', 20 * 60))  # detik menunggu pengguna mencentang satu captcha

KUNCI = threading.Lock()      # status, sumber_berkas, log
GILIRAN = threading.Lock()    # hanya satu tab captcha di depan pada satu waktu
ST = {}
SUMBER = {}
UMUM = {'tab_status': None, 'mulai': time.strftime('%Y-%m-%d %H:%M:%S'), 'selesai': False, 'captcha': ''}


def catat(s):
    baris = time.strftime('%H:%M:%S ') + s
    print(baris, flush=True)
    with KUNCI:
        with open(FLOG, 'a', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d ') + baris + '\n')


def tulis_atomik(p, data):
    tmp = p + '.part'
    with open(tmp, 'wb') as f:
        f.write(data)
    for _ in range(50):
        try:
            os.replace(tmp, p); return
        except PermissionError:
            time.sleep(0.2)
    os.replace(tmp, p)


def catat_sumber(nama, url, cara):
    with KUNCI:
        SUMBER[nama] = {'url': url, 'cara': cara, 'waktu': time.strftime('%Y-%m-%d %H:%M:%S')}
        tulis_atomik(FSB, json.dumps(SUMBER, ensure_ascii=False, indent=1).encode('utf-8'))


def setel(i, **kw):
    with KUNCI:
        ST[i].update(kw)


# ---------------------------------------------------------------- Chrome & CDP
def hidup(port):
    try:
        urllib.request.urlopen('http://127.0.0.1:%d/json/version' % port, timeout=2).read(); return True
    except Exception:
        return False


def mulai_chrome():
    try:
        reg = json.load(open(FREG, encoding='utf-8'))
        if hidup(reg['port']):
            return reg['port']
    except Exception:
        pass
    if not CHROME:
        sys.exit('chrome.exe tidak ditemukan')
    os.makedirs(TMPD, exist_ok=True)
    pref = os.path.join(PROF, 'Default', 'Preferences')
    if not os.path.exists(pref):
        os.makedirs(os.path.dirname(pref), exist_ok=True)
        json.dump({'plugins': {'always_open_pdf_externally': True},
                   'download': {'prompt_for_download': False, 'default_directory': TMPD, 'directory_upgrade': True},
                   'profile': {'default_content_setting_values': {'automatic_downloads': 1}, 'password_manager_enabled': False},
                   'credentials_enable_service': False, 'translate': {'enabled': False}},
                  open(pref, 'w', encoding='utf-8'))
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    args = [CHROME, '--remote-debugging-port=%d' % port, '--remote-debugging-address=127.0.0.1', '--user-data-dir=' + PROF,
            '--no-first-run', '--no-default-browser-check', '--lang=id-ID', '--window-size=1280,900', '--window-position=60,30',
            '--disable-features=Translate', '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
            '--disable-backgrounding-occluded-windows', pathlib.Path(FST).as_uri()]
    subprocess.Popen(args, creationflags=0x00000008 | 0x00000200, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, close_fds=True)
    for _ in range(80):
        if hidup(port):
            break
        time.sleep(0.5)
    else:
        sys.exit('Chrome tidak merespons di port %d' % port)
    json.dump({'port': port, 'mulai': time.strftime('%Y-%m-%d %H:%M:%S'), 'profil': PROF}, open(FREG, 'w', encoding='utf-8'))
    return port


class Peramban:
    """Koneksi tingkat browser: membuat/mengaktifkan tab dan menerima kejadian unduhan."""
    def __init__(self, port):
        self.port = port
        v = json.load(urllib.request.urlopen('http://127.0.0.1:%d/json/version' % port, timeout=10))
        self.ws = websocket.create_connection(v['webSocketDebuggerUrl'], timeout=None, suppress_origin=True)
        self.n = 0; self.jawab = {}; self.unduh = {}; self.kunci = threading.Lock(); self.hidup = True
        threading.Thread(target=self._baca, daemon=True).start()

    def _baca(self):
        while True:
            try:
                o = json.loads(self.ws.recv())
            except Exception:
                self.hidup = False; return
            if 'id' in o:
                self.jawab[o['id']] = o
            elif o.get('method') == 'Browser.downloadWillBegin':
                p = o['params']
                self.unduh[p['guid']] = {'url': p.get('url', ''), 'frame': p.get('frameId', ''), 'nama': p.get('suggestedFilename', ''),
                                         'status': 'mulai', 't': time.time()}
            elif o.get('method') == 'Browser.downloadProgress':
                p = o['params']
                d = self.unduh.setdefault(p['guid'], {'t': time.time(), 'frame': ''})
                d['status'] = p.get('state', ''); d['bytes'] = p.get('receivedBytes', 0)

    def kirim(self, metode, params=None, batas=30):
        with self.kunci:
            self.n += 1; i = self.n
            self.ws.send(json.dumps({'id': i, 'method': metode, 'params': params or {}}))
        akhir = time.time() + batas
        while time.time() < akhir:
            if i in self.jawab:
                o = self.jawab.pop(i)
                if 'error' in o:
                    raise RuntimeError('%s: %s' % (metode, o['error'].get('message')))
                return o.get('result', {})
            if not self.hidup:
                raise RuntimeError('jendela Chrome tertutup')
            time.sleep(0.05)
        raise TimeoutError(metode)

    def depan(self, target):
        if os.environ.get('BANTU_TANPA_DEPAN'):  # mode tenang: jendela tidak dimunculkan ke depan slide; pengguna membukanya sendiri
            return
        try:
            w = self.kirim('Browser.getWindowForTarget', {'targetId': target})
            if w.get('bounds', {}).get('windowState') == 'minimized':
                self.kirim('Browser.setWindowBounds', {'windowId': w['windowId'], 'bounds': {'windowState': 'normal'}})
        except Exception:
            pass
        try:
            self.kirim('Target.activateTarget', {'targetId': target})
        except Exception:
            pass


class Tab:
    def __init__(self, br):
        self.br = br
        self.id = br.kirim('Target.createTarget', {'url': 'about:blank', 'background': True})['targetId']
        self.ws = websocket.create_connection('ws://127.0.0.1:%d/devtools/page/%s' % (br.port, self.id), timeout=60, suppress_origin=True)
        self.n = 0

    def kirim(self, metode, params=None, batas=60):
        self.n += 1; i = self.n
        self.ws.send(json.dumps({'id': i, 'method': metode, 'params': params or {}}))
        akhir = time.time() + batas
        while True:
            sisa = akhir - time.time()
            if sisa <= 0:
                raise TimeoutError('%s tidak dijawab dalam %d detik' % (metode, batas))
            self.ws.settimeout(sisa)
            try:
                o = json.loads(self.ws.recv())
            except websocket.WebSocketTimeoutException:
                raise TimeoutError('%s tidak dijawab dalam %d detik' % (metode, batas))
            if o.get('id') == i:
                if 'error' in o:
                    raise RuntimeError('%s: %s' % (metode, o['error'].get('message')))
                return o.get('result', {})

    def js(self, expr, batas=40):
        try:
            r = self.kirim('Runtime.evaluate', {'expression': expr, 'returnByValue': True, 'awaitPromise': True}, batas)
        except (RuntimeError, TimeoutError):
            return None
        if 'exceptionDetails' in r:
            return None
        return r.get('result', {}).get('value')

    def buka(self, url, referrer=None, batas=120):
        p = {'url': url}
        if referrer:
            p['referrer'] = referrer
        try:
            return self.kirim('Page.navigate', p, batas)
        except TimeoutError:
            return {'errorText': 'waktu habis'}

    def tutup(self):
        try:
            self.br.kirim('Target.closeTarget', {'targetId': self.id})
        except Exception:
            pass


JS_KEADAAN = r'''(() => { try {
  const b = document.body ? (document.body.innerText || '') : '';
  const t = document.title || '';
  // _cf_chl_opt bisa tertinggal di halaman asli sesudah lolos (Direktori Putusan MA), jadi hanya dihitung bila halamannya pendek
  const cfel = !!document.querySelector('#challenge-form,#challenge-stage,#cf-challenge-running,#challenge-body-text')
             || /^(just a moment|tunggu sebentar|sebentar lagi)/i.test(t);
  const cf = cfel || (typeof window._cf_chl_opt !== 'undefined' && b.length < 1500);
  // Direktori Putusan MA: pencarian belum diproses selama spanduk ini tampil (kotak "Saya bukan robot" belum dicentang + Cari)
  const ma = /mahkamahagung\.go\.id$/i.test(location.hostname), mablok = /Pencarian belum dapat diproses/i.test(b);
  let wid = 0;
  document.querySelectorAll('iframe,.g-recaptcha,.cf-turnstile,.h-captcha').forEach(e => {
    const s = String(e.getAttribute('src') || e.className || '');
    if (e.tagName === 'IFRAME' && !/recaptcha|challenges\.cloudflare|hcaptcha|turnstile/i.test(s)) return;
    if (/size=invisible/i.test(s)) return;
    const r = e.getBoundingClientRect(); if (r.width > 30 && r.height > 30) wid++;
  });
  const teks = t + ' ' + b.slice(0, 3000);
  return JSON.stringify({u: location.href, t: t, n: b.length, rs: document.readyState, cf: cf, cfel: cfel, ma: ma, mablok: mablok, wid: wid,
    kata: /verify you are human|bahwa anda (adalah )?manusia|checking your browser|bukan robot|not a robot|captcha|security check|pemeriksaan keamanan|security verification|verifikasi keamanan/i.test(teks),
    blok: /you have been blocked|error 1020|access denied|akses ditolak|403 forbidden|request rejected/i.test(teks),
    hilang: /(^|\s)404(\s|$)|not found|tidak ditemukan|halaman tidak ada|page not found|error 52[0-9]|connection timed out|web server is down/i.test(teks),
    galat: location.href.indexOf('chrome-error:') === 0, ct: document.contentType || '', awal: b.trim().slice(0, 60),
    hasil: document.querySelectorAll('a[href*="/direktori/putusan/"]').length});
} catch (e) { return JSON.stringify({err: String(e)}); } })()'''


def keadaan(tab):
    v = tab.js(JS_KEADAAN, 20)
    try:
        st = json.loads(v) if v else None
    except Exception:
        st = None
    return st if st and 'err' not in st else None


def captcha(st):
    if not st:
        return False
    if st.get('ma'):  # MA: _cf_chl_opt tertinggal di halaman asli; hasil "tidak ditemukan" juga pendek. Patokannya spanduk MA saja.
        return bool(st.get('mablok') or st.get('cfel'))
    if st['cf']:
        return True
    if st['wid'] and (st['n'] < 4000 or ('mahkamahagung' in st['u'] and '/search' in st['u'] and st['hasil'] == 0)):
        return True
    return bool(st['kata'] and st['n'] < 1500 and not st['blok'])


def tunggu_muat(tab, batas=75):
    akhir = time.time() + batas; prev = -1; stabil = 0; st = None
    while time.time() < akhir:
        st = keadaan(tab)
        if st:
            if captcha(st) or st['galat']:
                return st
            if st['rs'] == 'complete' and st['u'] != 'about:blank':
                stabil = stabil + 1 if st['n'] == prev else 0
                prev = st['n']
                if stabil >= 2 and not re.match(r'(?i)\s*(memuat|loading)', st['awal'] or ''):
                    return st
        time.sleep(1.5)
    return st or keadaan(tab)


def siap(tab, i):
    """Muat halaman; bila captcha tampil, tampilkan tab ke pengguna dan tunggu sampai halaman asli muncul."""
    st = tunggu_muat(tab)
    if not captcha(st):
        return st
    with GILIRAN:
        st = keadaan(tab) or st
        if not captcha(st):
            return tunggu_muat(tab)
        judul = '%s (%s)' % (st.get('t') or '', urllib.parse.urlparse(st['u']).netloc)
        setel(i, tahap='MENUNGGU ANDA: centang captcha', catatan=judul)
        UMUM['captcha'] = judul
        catat('#%d captcha tampil di %s; menunggu pengguna mencentang' % (i, judul))
        tab.br.depan(tab.id)
        akhir = time.time() + BATAS_CAPTCHA; terakhir_depan = time.time()
        while time.time() < akhir:
            time.sleep(2.5)
            st = keadaan(tab)
            if st and not captcha(st) and st['rs'] == 'complete':
                break
            if time.time() - terakhir_depan > 300:  # jendela tertimpa slide: munculkan lagi tab ini (tanpa klik apa pun)
                tab.br.depan(tab.id); terakhir_depan = time.time()
        UMUM['captcha'] = ''
        if UMUM['tab_status']:
            tab.br.depan(UMUM['tab_status'])
    if captcha(st):
        setel(i, tahap='captcha tidak dicentang (waktu habis)')
        return None
    catat('#%d captcha lolos, halaman asli tampil' % i)
    setel(i, tahap='captcha lolos, menyimpan')
    return tunggu_muat(tab)


def cetak_pdf(tab, url):
    wkt = time.strftime('%d-%m-%Y %H:%M')
    try:
        d = tab.kirim('Page.printToPDF', {'printBackground': True, 'displayHeaderFooter': True, 'marginTop': 0.5, 'marginBottom': 0.5,
                                          'headerTemplate': '<div style="font-size:7px;width:100%;text-align:center;padding:0 20px">' + html.escape(url[:300]) + '</div>',
                                          'footerTemplate': '<div style="font-size:7px;width:100%;text-align:center">Disimpan ' + wkt +
                                                            ' WITA dari browser fisik - <span class="pageNumber"></span>/<span class="totalPages"></span></div>'},
                     batas=150)['data']
        return base64.b64decode(d)
    except Exception as e:
        catat('cetak PDF gagal (%s), pakai tangkapan layar' % str(e)[:80])
    try:
        import fitz
        m = tab.kirim('Page.getLayoutMetrics')
        sz = m.get('cssContentSize') or m.get('contentSize') or {}
        w = int(min(max(sz.get('width', 1280), 800), 2000)); h = int(min(max(sz.get('height', 1000), 600), 16000))
        png = base64.b64decode(tab.kirim('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': True,
                                                                     'clip': {'x': 0, 'y': 0, 'width': w, 'height': h, 'scale': 1}}, batas=120)['data'])
        img = fitz.open(stream=png, filetype='png'); b = img.convert_to_pdf(); img.close()
        return b
    except Exception:
        return b''


def nama_berkas(r, k):
    return r['nama_saran'] + ('' if k == 1 else ' (%d)' % k)


def bersih(u):
    # token sekali pakai hasil pemeriksaan captcha tidak ikut dicatat sebagai alamat sumber
    pu = urllib.parse.urlparse(u)
    q = [(a, b) for a, b in urllib.parse.parse_qsl(pu.query, keep_blank_values=True) if a not in ('security_token', '__cf_chl_tk', '__cf_chl_rt_tk')]
    return urllib.parse.urlunparse(pu._replace(query=urllib.parse.urlencode(q)))


def simpan_halaman(tab, r, k, ada_captcha):
    url = bersih(tab.js('location.href') or r['url'])
    pdf = cetak_pdf(tab, url)
    if not pdf:
        return None
    nama = nama_berkas(r, k)
    h = tab.js('document.documentElement ? document.documentElement.outerHTML : ""', 60)
    if h:
        tulis_atomik(os.path.join(ASLI, 'html_' + nama + '.html'), ('<!-- saved from url=(%04d)%s -->\n' % (len(url), url) + h).encode('utf-8'))
    catat_sumber(nama + '.pdf', url, 'Halaman dibuka di browser fisik (Chrome terlihat, profil tanpa login) pada %s WITA%s, lalu dicetak ke PDF oleh alat_agen/bantu_captcha.py'
                 % (time.strftime('%d-%m-%Y %H:%M'), '; captcha dicentang manual oleh pengguna' if ada_captcha else ''))
    tulis_atomik(os.path.join(D, nama + '.pdf'), pdf)
    return nama + '.pdf'


def cari_unduhan(br, frame, t0):
    for g, d in list(br.unduh.items()):
        if d.get('frame') == frame and d.get('t', 0) >= t0 - 1 and not d.get('dipakai'):
            d['guid'] = g
            return d
    return None


def tautan_drive(u):
    m = re.search(r'drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:[^#]*&)?id=)([A-Za-z0-9_-]{20,})', u)
    return ('https://drive.google.com/uc?export=download&id=' + m.group(1)) if m else None


def unduh(tab, i, url, referrer, batas=240):
    """Unduh berkas lewat navigasi tab (cookie lolos-captcha ikut terpakai). Kembalikan (bytes, url_akhir, ada_captcha)."""
    url = tautan_drive(url) or url
    tab.buka('about:blank', batas=20)
    t0 = time.time()
    tab.buka(url, referrer)
    ada_captcha = False; t_html = None
    while time.time() - t0 < batas:
        d = cari_unduhan(tab.br, tab.id, t0)
        if d:
            if d.get('status') == 'completed':
                d['dipakai'] = True
                p = os.path.join(TMPD, d['guid'])
                for _ in range(20):
                    if os.path.exists(p):
                        break
                    time.sleep(0.25)
                try:
                    b = open(p, 'rb').read()
                    os.remove(p)
                except Exception:
                    b = b''
                return b, d.get('url') or url, ada_captcha
            if d.get('status') == 'canceled':
                d['dipakai'] = True
                return b'', url, ada_captcha
            time.sleep(0.5); continue
        st = keadaan(tab)
        if st and st['u'] != 'about:blank':
            if captcha(st):
                ada_captcha = True
                st = siap(tab, i)
                if st is None:
                    return b'', url, ada_captcha
                t0 = min(t0, time.time()); continue
            if st.get('ct') == 'application/pdf':  # penampil PDF Chrome (unduhan otomatis tidak aktif): ambil isi berkasnya
                b64 = tab.js("fetch(location.href).then(r=>r.arrayBuffer()).then(b=>{const u=new Uint8Array(b);let s='';"
                             "for(let i=0;i<u.length;i+=32768){s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));}return btoa(s);})", 180)
                return base64.b64decode(b64 or ''), st['u'], ada_captcha
            if st['rs'] == 'complete':
                if 'drive.usercontent.google.com' in st['u'] or 'drive.google.com' in st['u']:
                    if tab.js("(()=>{const f=document.querySelector('#download-form,form[action*=\"download\"]');if(f){f.submit();return 1}return 0})()"):
                        time.sleep(3); continue
                t_html = t_html or time.time()
                if time.time() - t_html > 20:
                    return b'', st['u'], ada_captcha  # halaman HTML (mis. 404), bukan berkas
        time.sleep(0.7)
    return b'', url, ada_captcha


def simpan_dokumen(r, k, b, url, asal, ada_captcha):
    if not b or b[:5] != b'%PDF-' or len(b) > MAKS_PDF:
        return None
    nama = nama_berkas(r, k)
    catat_sumber(nama + '.pdf', url, 'Dokumen PDF asli diunduh di browser fisik (Chrome terlihat, profil tanpa login) pada %s WITA%s%s'
                 % (time.strftime('%d-%m-%Y %H:%M'), '; captcha dicentang manual oleh pengguna' if ada_captcha else '',
                    ('; ditautkan dari ' + asal) if asal and asal != url else ''))
    tulis_atomik(os.path.join(D, nama + '.pdf'), b)
    return nama + '.pdf'


JS_BUKA_TAB = r'''(async () => {
  const tidur = ms => new Promise(r => setTimeout(r, ms));
  const kumpul = new Map();
  const ambil = () => {
    const tambah = (u, t) => { try { u = new URL(u, location.href).href; } catch (e) { return; }
      if (!kumpul.has(u)) kumpul.set(u, (t || '').replace(/\s+/g, ' ').trim().slice(0, 200)); };
    document.querySelectorAll('a[href],iframe[src],embed[src],object[data],[data-src],[data-href],[data-url],[data-file],[data-pdf]').forEach(e => {
      for (const a of ['href', 'src', 'data', 'data-src', 'data-href', 'data-url', 'data-file', 'data-pdf']) {
        const v = e.getAttribute(a); if (!v) continue;
        if (/\.pdf(\?|#|$)/i.test(v) || /drive\.google\.com\/(file\/d\/|open\?id=|uc\?)/i.test(v))
          tambah(v, (e.innerText || e.title || e.getAttribute('aria-label') || '') + ' ' + ((e.closest('li,tr,div') || {}).innerText || '').slice(0, 120));
      }
    });
    const h = document.documentElement.outerHTML;
    (h.match(/https?:\\?\/\\?\/[^"'\s<>()]+?\.pdf(?:\?[^"'\s<>()]*)?/gi) || []).forEach(u => tambah(u.replace(/\\\//g, '/'), ''));
  };
  ambil();
  const lipat = [...document.querySelectorAll('details:not([open]) > summary,[data-toggle="collapse"],[data-bs-toggle="collapse"],.accordion-button.collapsed,button[aria-expanded="false"]')].slice(0, 40);
  for (const e of lipat) { try { e.click(); } catch (x) {} await tidur(200); }
  await tidur(800); ambil();
  const tab = [...document.querySelectorAll('[role="tab"],[data-toggle="tab"],[data-bs-toggle="tab"],[data-toggle="pill"],[data-bs-toggle="pill"]')]
    .filter(e => { const h = e.getAttribute('href'); return !h || h.startsWith('#') || h.startsWith('javascript'); }).slice(0, 15);
  for (const e of tab) { try { e.click(); } catch (x) {} await tidur(1300); ambil(); }
  const lihat = [...document.querySelectorAll('button')].filter(e => /^(lihat dokumen|lihat laporan|lihat|view|unduh|download)$/i.test((e.innerText || '').trim())).slice(0, 12);
  for (const e of lihat) { try { e.click(); } catch (x) {} await tidur(1300); ambil();
    document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); await tidur(300); }
  return JSON.stringify([...kumpul.entries()].slice(0, 300));
})()'''


def skor(u, teks, r):
    low = (urllib.parse.unquote(u) + ' ' + teks).lower(); cari = r['dicari'].lower(); s = 0
    tahun = set(re.findall(r'20[12]\d', cari))
    if tahun and any(y in low for y in tahun):
        s += 3
    if re.search(r'laporan|keuangan|financial|audit|annual|tahunan|report|lk[ _-]?20|neraca|posisi', low):
        s += 2
    if re.search(r'akta|direksi|komisaris|pengurus|struktur|pemegang|saham|tkb|sertifikat|iso', low) and \
            re.search(r'akta|direksi|komisaris|pengurus|saham|tkb|sertifikat', cari):
        s += 2
    if re.search(r'privasi|privacy|syarat|ketentuan|terms|riplay|brosur|brochure|panduan|faq|formulir|form-', low):
        s -= 3
    if re.search(r'danafix|001380', cari) and re.search(r'danafix|001380', low):
        s += 4
    return s


def proses_umum(tab, r):
    i = r['id']; berkas = []; ada_captcha = False
    u = r['url']; jalur = urllib.parse.urlparse(u).path.lower()
    asal = '%s://%s/' % (urllib.parse.urlparse(u).scheme, urllib.parse.urlparse(u).netloc)
    if jalur.endswith('.pdf') or tautan_drive(u) or 'myhuaweicloud.com' in u:
        setel(i, tahap='mengunduh PDF')
        b, ua, ada_captcha = unduh(tab, i, u, asal)
        n = simpan_dokumen(r, 1, b, ua if ua.startswith('http') else u, '', ada_captcha)
        if n:
            return [n], ''
        if not tautan_drive(u):
            st = keadaan(tab)
            return [], 'berkas PDF tidak tersedia di situs (%s)' % ((st or {}).get('t') or (st or {}).get('awal') or 'bukan PDF')[:80]
    setel(i, tahap='membuka halaman')
    tab.buka(u)
    st = tunggu_muat(tab)
    if captcha(st):
        ada_captcha = True
        st = siap(tab, i)
    if not st:
        return [], 'halaman tidak termuat / captcha tidak dicentang'
    if st['galat']:
        return [], 'situs tidak bisa dibuka (galat koneksi/sertifikat)'
    if st['blok'] and st['n'] < 2500:
        return [], 'akses diblokir situs: ' + (st['t'] or st['awal'])[:80]
    if st['hilang'] and st['n'] < 1500:
        return [], 'halaman tidak ada: ' + (st['t'] or st['awal'])[:80]
    setel(i, tahap='membuka tab/akordeon & mencari dokumen')
    v = tab.js(JS_BUKA_TAB, 120)
    try:
        tautan = json.loads(v) if v else []
    except Exception:
        tautan = []
    time.sleep(1)
    n = simpan_halaman(tab, r, 1, ada_captcha)
    if n:
        berkas.append(n)
    halaman = bersih(tab.js('location.href') or u)
    calon = sorted(((skor(a, t, r), a, t) for a, t in tautan), key=lambda x: -x[0])
    calon = [(a, t) for s, a, t in calon if s >= 2][:8]
    k = 2
    for a, t in calon:
        setel(i, tahap='mengunduh dokumen %d/%d' % (k - 1, len(calon)))
        b, ua, c2 = unduh(tab, i, a, halaman)
        nm = simpan_dokumen(r, k, b, a, halaman, ada_captcha or c2)
        if nm:
            berkas.append(nm); k += 1
            catat('#%d dokumen: %s (%d KB) %s' % (i, nm, len(b) // 1024, a[:100]))
        time.sleep(1)
    return berkas, ('' if berkas else 'tidak ada yang bisa disimpan')


def nama_inti(r):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(r['url']).query).get('q', [''])[0].strip('"').lower()
    q = re.sub(r'^pt\.?\s+', '', q)
    return q


JS_HASIL_MA = r'''JSON.stringify([...document.querySelectorAll('a[href*="/direktori/putusan/"]')].filter(a => /\/direktori\/putusan\/[0-9a-z]+\.html/i.test(a.href))
  .map(a => { let c = a, k = 0; while (c.parentElement && k < 4 && (c.innerText || '').length < 250) { c = c.parentElement; k++; }
              return [a.href, (a.innerText || '').trim().slice(0, 200), (c.innerText || '').replace(/\s+/g, ' ').slice(0, 700)]; }))'''


def proses_ma(tab, r, maks=4):
    i = r['id']; berkas = []
    setel(i, tahap='membuka pencarian Direktori Putusan MA')
    tab.buka(r['url'])
    st = tunggu_muat(tab, 90)
    ada_captcha = captcha(st)
    if ada_captcha:
        st = siap(tab, i)
    if not st:
        return [], 'halaman tidak termuat / captcha tidak dicentang'
    if st['galat'] or (st['blok'] and st['n'] < 2500):
        return [], 'Direktori Putusan MA tidak bisa dibuka: ' + (st['t'] or st['awal'])[:80]
    time.sleep(1.5)
    n = simpan_halaman(tab, r, 1, ada_captcha)
    if n:
        berkas.append(n)
    try:
        hasil = json.loads(tab.js(JS_HASIL_MA) or '[]')
    except Exception:
        hasil = []
    inti = nama_inti(r); kata1 = inti.split()[0] if inti else ''
    lihat = []; unik = set()
    for href, judul, wadah in hasil:
        w = wadah.lower()
        if href in unik or not (inti in w or (len(kata1) >= 5 and kata1 in w)):
            continue
        unik.add(href); lihat.append((href, judul))
    lihat.sort(key=lambda x: 0 if re.search(r'(?i)pkpu|pailit|pid|tun|pajak|pdt', x[1]) else 1)
    catat('#%d pencarian MA "%s": %d tautan putusan, %d memuat nama perusahaan' % (i, inti, len(hasil), len(lihat)))
    k = 2
    for href, judul in lihat[:maks]:
        time.sleep(3)
        setel(i, tahap='putusan %d/%d: %s' % (k // 2, min(maks, len(lihat)), judul[:60]))
        tab.buka(href)
        st = tunggu_muat(tab, 90)
        c1 = captcha(st)
        if c1:
            st = siap(tab, i)
        if not st or st['galat']:
            continue
        nm = simpan_halaman(tab, r, k, ada_captcha or c1)
        if nm:
            berkas.append(nm); k += 1
        unduhan = json.loads(tab.js('JSON.stringify([...document.querySelectorAll(\'a[href*="/download_file/"]\')].map(a=>a.href))') or '[]')
        pdf = [a for a in unduhan if '/pdf/' in a] or unduhan[:1]
        if pdf:
            time.sleep(2)
            setel(i, tahap='mengunduh dokumen putusan: %s' % judul[:60])
            b, ua, c2 = unduh(tab, i, pdf[0], href)
            nm = simpan_dokumen(r, k, b, pdf[0], href, ada_captcha or c1 or c2)
            if nm:
                berkas.append(nm); k += 1
                catat('#%d putusan: %s (%d KB) %s' % (i, nm, len(b) // 1024, judul[:80]))
    return berkas, ('' if berkas else 'tidak ada yang bisa disimpan')


# ---------------------------------------------------------------- status & pekerja
def tulis_status():
    with KUNCI:
        baris = []
        for i in sorted(ST):
            s = ST[i]
            baris.append('<tr><td>#%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                i, html.escape(s['kode']), html.escape(s['tahap']), html.escape(s.get('catatan', '')[:140]),
                html.escape(', '.join(s.get('berkas', []))[:220])))
        selesai = sum(1 for s in ST.values() if s['tahap'].startswith(('tersimpan', 'gagal', 'captcha tidak')))
        tersimpan = sum(1 for s in ST.values() if s['tahap'].startswith('tersimpan'))
        nb = sum(len(s.get('berkas', [])) for s in ST.values())
    if UMUM['selesai']:
        spanduk = '<div class="ok">Selesai. %d dari %d permintaan tersimpan (%d berkas). Jendela ini akan ditutup otomatis.</div>' % (tersimpan, len(ST), nb)
    elif UMUM['captcha']:
        spanduk = ('<div class="perlu">Perlu Anda: centang kotak verifikasi di tab <b>%s</b>. Bila setelah dicentang ada tombol Cari/Lanjut, tekan tombolnya. '
                   'Skrip tidak menyentuh captcha; skrip hanya menyimpan halaman setelah lolos.</div>' % html.escape(UMUM['captcha']))
    else:
        spanduk = '<div class="tenang">Saat ini tidak ada captcha yang perlu dicentang. Skrip sedang membuka dan menyimpan halaman sendiri.</div>'
    isi = ('<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><meta http-equiv="refresh" content="3"><title>Bantu captcha - unduhan manual</title>'
           '<style>body{font:14px/1.45 Segoe UI,Arial,sans-serif;margin:18px;color:#1d232b}h1{font-size:19px;margin:0 0 8px}'
           '.perlu{background:#fff3cd;border:2px solid #b58100;padding:12px 14px;font-size:16px;margin:10px 0}'
           '.tenang{background:#eef4fb;border:1px solid #9bb7d6;padding:10px 14px;margin:10px 0}'
           '.ok{background:#e8f5e9;border:1px solid #6aa56e;padding:10px 14px;margin:10px 0}'
           'table{border-collapse:collapse;width:100%%;font-size:12.5px}td,th{border-bottom:1px solid #dde3ea;padding:4px 6px;text-align:left;vertical-align:top}'
           'th{background:#f3f6f9}</style></head><body><h1>Unduhan manual: halaman yang diblokir captcha</h1>%s'
           '<p>Mulai %s. Diproses %d dari %d permintaan; tersimpan %d; berkas %d. Berkas masuk ke unduhan_manual/ dan diserap otomatis.</p>'
           '<table><tr><th>No</th><th>Entitas</th><th>Tahap</th><th>Catatan</th><th>Berkas</th></tr>%s</table></body></html>'
           % (spanduk, UMUM['mulai'], selesai, len(ST), tersimpan, nb, ''.join(baris)))
    tulis_atomik(FST, isi.encode('utf-8'))


def pekerja(br, antre, nama):
    tab = None
    while True:
        with KUNCI:
            if not antre:
                break
            r = antre.pop(0)
        i = r['id']
        for coba in (1, 2):
            try:
                if tab is None:
                    tab = Tab(br)
                setel(i, tahap='sedang dibuka (%s)' % nama)
                ma = 'mahkamahagung.go.id' in r['url']
                berkas, alasan = (proses_ma if ma else proses_umum)(tab, r)
                break
            except Exception as e:
                catat('#%d galat percobaan %d: %s' % (i, coba, str(e)[:160]))
                berkas, alasan = [], 'galat: ' + str(e)[:100]
                try:
                    tab.ws.close()
                except Exception:
                    pass
                if tab:
                    tab.tutup()
                tab = None
                if not br.hidup:
                    break
        if berkas:
            setel(i, tahap='tersimpan %d berkas' % len(berkas), berkas=berkas, catatan='')
            catat('#%d %s TERSIMPAN %d berkas: %s' % (i, r['kode'], len(berkas), ', '.join(berkas)))
        else:
            setel(i, tahap='gagal', catatan=alasan)
            catat('#%d %s GAGAL: %s' % (i, r['kode'], alasan))
        if not br.hidup:
            break
    if tab:
        tab.tutup()


def main():
    os.makedirs(ASLI, exist_ok=True); os.makedirs(TMPD, exist_ok=True)
    global SUMBER
    try:
        SUMBER.update(json.load(open(FSB, encoding='utf-8')))
    except Exception:
        pass
    daftar = json.load(open(FJ, encoding='utf-8'))
    pilih = {int(a) for a in sys.argv[1:] if a.isdigit()}
    minta = [r for r in daftar if (r['id'] in pilih if pilih else r['status'] == 'menunggu')]
    if not minta:
        print('Tidak ada permintaan menunggu.'); return
    for r in minta:
        ST[r['id']] = {'kode': r['kode'], 'tahap': 'antre', 'catatan': r['dicari'][:120], 'berkas': []}
    tulis_status()
    port = mulai_chrome()
    br = Peramban(port)
    for t in json.load(urllib.request.urlopen('http://127.0.0.1:%d/json/list' % port, timeout=10)):
        if t.get('type') == 'page' and 'status_captcha' not in t.get('url', ''):  # tab sisa putaran sebelumnya
            try:
                br.kirim('Target.closeTarget', {'targetId': t['id']})
            except Exception:
                pass
    br.kirim('Browser.setDownloadBehavior', {'behavior': 'allowAndName', 'downloadPath': TMPD, 'eventsEnabled': True})
    time.sleep(1.5)
    for t in json.load(urllib.request.urlopen('http://127.0.0.1:%d/json/list' % port, timeout=10)):
        if t.get('type') == 'page' and 'status_captcha' in t.get('url', ''):
            UMUM['tab_status'] = t['id']
    catat('Chrome terlihat siap (port %d, profil %s); %d permintaan' % (port, PROF, len(minta)))
    antre_ma = [r for r in minta if 'mahkamahagung.go.id' in r['url']]
    antre_umum = [r for r in minta if 'mahkamahagung.go.id' not in r['url']]
    utas = [threading.Thread(target=pekerja, args=(br, antre_ma, 'MA'), daemon=True)]
    for j in range(2):
        utas.append(threading.Thread(target=pekerja, args=(br, antre_umum, 'umum-%d' % (j + 1)), daemon=True))
    for t in utas:
        t.start(); time.sleep(2)
    while any(t.is_alive() for t in utas):
        tulis_status(); time.sleep(2)
        if not br.hidup:
            catat('Jendela Chrome ditutup; berhenti.'); break
    UMUM['selesai'] = True
    tulis_status()
    hasil = {str(i): s for i, s in sorted(ST.items())}
    json.dump({'mulai': UMUM['mulai'], 'selesai': time.strftime('%Y-%m-%d %H:%M:%S'), 'hasil': hasil},
              open(FHASIL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = sum(1 for s in ST.values() if s['tahap'].startswith('tersimpan'))
    catat('SELESAI: %d dari %d permintaan tersimpan, %d berkas' % (ok, len(ST), sum(len(s['berkas']) for s in ST.values())))
    time.sleep(8)
    if br.hidup:
        try:
            br.kirim('Browser.close')
        except Exception:
            pass
        try:
            os.remove(FREG)
        except Exception:
            pass


if __name__ == '__main__':
    main()
