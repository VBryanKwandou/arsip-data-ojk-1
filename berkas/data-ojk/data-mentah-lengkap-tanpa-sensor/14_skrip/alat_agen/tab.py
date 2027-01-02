# Tab browser milik satu agen (AGEN_ID), untuk penelusuran semi manual langkah demi langkah.
# Satu Chrome bersama berjalan di desktop tersembunyi "AgenDesktop2": jendelanya tidak tampil di layar pengguna,
# tidak mengambil fokus, dan tidak memaksa siapa pun pindah desktop.
# Setiap AGEN_ID mendapat konteks browser sendiri (cookie, cache, riwayat terpisah, seperti jendela penyamaran
# tersendiri) berisi SATU tab miliknya. Alat ini hanya pernah mengendalikan tab milik AGEN_ID pemanggil, jadi agen
# lain tidak bisa membuka, mengetik, atau menimpa tab itu. Tab tetap hidup di antara panggilan.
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
#   status                           tampilkan tab milikmu dan jumlah tab agen yang hidup
#   tutup                            tutup tab dan konteks milik agen ini (agen lain tidak terpengaruh)
# Batas sumber daya (laptop sedang dipakai presentasi): paling banyak AGEN_MAKS_TAB (default 5) tab agen hidup
# bersamaan. Tab yang menganggur lebih dari 5 menit dilepas otomatis; tab agen yang sedang menjalankan perintah tidak
# pernah dilepas. Bila tabmu dilepas, perintah berikutnya membuka tab baru milikmu di URL terakhirmu.
import sys, os, re, time, json, glob, socket, hashlib, html, base64, subprocess, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desktop2
import websocket  # websocket-client

K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = os.path.join(K, 'sumber_halaman'); MENTAH = os.path.join(K, 'mentah')
AID = desktop2.id_agen()
if not AID or len(sys.argv) < 2:
    sys.exit('Pakai: AGEN_ID=P4_n python -I alat_agen/tab.py buka|teks|tautan|klik|ketik|kembali|gulir|simpan|status|tutup ...')
if AID.startswith('_'):
    sys.exit('AGEN_ID tidak boleh diawali garis bawah')
DREG = os.path.join(K, 'tugas', 'profil_browser')
FREG = os.path.join(DREG, AID + '.json')
FBR = os.path.join(DREG, '_bersama.json')
DPROF_BR = os.path.join(DREG, '_bersama')
MAKS = max(1, int(os.environ.get('AGEN_MAKS_TAB', '5') or 5))
DIAM = 300
HARI = time.strftime('%Y-%m-%d')
BLOK = (r'captcha|cf-browser-verification|just a moment|access denied|akses ditolak|request rejected|'
        r'attention required|verify you are human|checking your browser|sistem proteksi|bukan robot|not a robot|'
        r'pencarian belum dapat diproses|performance & security by cloudflare')
CHROME = next((c for c in (r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                            r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
                            os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe')) if os.path.isfile(c)), None)


# ---------- kunci berkas dan registri ----------
def kunci(nama, batas, pesan):
    import msvcrt
    f = open(os.path.join(DREG, nama + '.kunci'), 'a+b')
    akhir = time.time() + batas
    while True:
        try:
            f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); return f
        except OSError:
            if time.time() > akhir:
                f.close(); sys.exit(pesan)
            time.sleep(0.4)


def sedang_dipakai(aid):
    import msvcrt
    try:
        f = open(os.path.join(DREG, aid + '.kunci'), 'a+b')
    except OSError:
        return False
    try:
        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1); return False
    except OSError:
        return True
    finally:
        f.close()


def baca(fp):
    try: return json.load(open(fp, encoding='utf-8'))
    except Exception: return {}


def tulis(fp, d):
    tmp = fp + '.tmp'
    json.dump(d, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
    os.replace(tmp, fp)


# ---------- Chrome bersama ----------
def http_json(port, jalur):
    with urllib.request.urlopen('http://127.0.0.1:%d%s' % (port, jalur), timeout=10) as r:
        return json.loads(r.read().decode('utf-8'))


def hidup(port):
    try: http_json(port, '/json/version'); return True
    except Exception: return False


def pid_hidup(pid):
    # True bila proses Chrome bersama masih berjalan (jangan memulai Chrome kedua dengan profil yang sama).
    if not pid:
        return False
    import ctypes
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
    if not h:
        return False
    try:
        code = ctypes.c_ulong()
        return bool(ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259
    finally:
        ctypes.windll.kernel32.CloseHandle(h)


def chrome_bersama():
    k = kunci('_bersama', 900, 'Chrome bersama sedang dimulai agen lain terlalu lama. Coba lagi.')
    try:
        reg = baca(FBR)
        if reg.get('port'):
            for _ in range(8):
                if hidup(reg['port']):
                    return reg['port']
                if not pid_hidup(reg.get('pid')):
                    break
                time.sleep(2)
            else:
                sys.exit('Chrome bersama (port %d) sedang sibuk dan belum menjawab. Coba lagi sebentar lagi.' % reg['port'])
        if not CHROME:
            sys.exit('chrome.exe tidak ditemukan')
        s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
        os.makedirs(DPROF_BR, exist_ok=True)
        args = [CHROME, '--remote-debugging-port=%d' % port, '--remote-debugging-address=127.0.0.1',
                '--user-data-dir=' + DPROF_BR, '--no-first-run', '--no-default-browser-check', '--lang=id-ID',
                '--window-size=1300,1000'] + desktop2.ARGS_HEMAT + ['about:blank']
        pid, cara = desktop2.mulai_lepas_di_desktop2(args, cwd=K), 'desktop 2 (berjendela, tersembunyi dari layar pengguna)'
        if not pid:  # desktop 2 tidak tersedia: tetap tanpa jendela sama sekali
            pr = subprocess.Popen(args[:1] + ['--headless=new'] + args[1:], creationflags=0x08000000 | 0x00000008 | 0x00000200,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
            pid, cara = pr.pid, 'headless (tanpa jendela)'
        for _ in range(80):
            if hidup(port):
                break
            time.sleep(0.5)
        else:
            sys.exit('Chrome bersama tidak merespons di port %d' % port)
        tulis(FBR, {'port': port, 'pid': pid, 'mulai': time.strftime('%Y-%m-%d %H:%M:%S'), 'cara': cara})
        print('[Chrome bersama dimulai: %s, port %d]' % (cara, port))
        return port
    finally:
        k.close()


class CDP:
    def __init__(self, url):
        self.ws = websocket.create_connection(url, timeout=60, suppress_origin=True)
        self.n = 0; self.ev = []

    def kirim(self, metode, params=None, sesi=None, batas=60):
        self.n += 1; i = self.n
        m = {'id': i, 'method': metode, 'params': params or {}}
        if sesi: m['sessionId'] = sesi
        self.ws.send(json.dumps(m))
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
            if 'method' in o:
                self.ev.append(o)

    def tunggu_muat(self, sesi, batas):
        akhir = time.time() + batas
        while time.time() < akhir:
            for i, e in enumerate(self.ev):
                if e.get('sessionId') == sesi and e.get('method') in ('Page.domContentEventFired', 'Page.loadEventFired'):
                    self.ev = self.ev[i + 1:]
                    time.sleep(2.0)
                    return True
            self.ws.settimeout(max(0.3, min(2.0, akhir - time.time())))
            try:
                o = json.loads(self.ws.recv())
                if 'method' in o: self.ev.append(o)
            except websocket.WebSocketTimeoutException:
                pass
        return False

    def tutup(self):
        try: self.ws.close()
        except Exception: pass


def lepas_konteks(c, ctx):
    try: c.kirim('Target.disposeBrowserContext', {'browserContextId': ctx}, batas=20)
    except Exception: pass


def coba_kunci(nama):
    import msvcrt
    f = open(os.path.join(DREG, nama + '.kunci'), 'a+b')
    try:
        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); return f
    except OSError:
        f.close(); return None


def rapikan_sekali(c, butuh_slot):
    # Dijalankan sambil memegang kunci _jatah. Lepas tab agen lain yang menganggur > 5 menit dan konteks yatim;
    # bila butuh slot, lepas tab menganggur paling lama. True bila slot tersedia (atau tidak dibutuhkan).
    ada = set(c.kirim('Target.getBrowserContexts').get('browserContextIds', []))
    milik, lain = {}, []
    for fp in glob.glob(os.path.join(DREG, '*.json')):
        aid = os.path.basename(fp)[:-5]
        if aid.startswith('_'):
            continue
        r = baca(fp)
        if r.get('ctx') in ada:
            milik[r['ctx']] = aid
            if aid != AID:
                lain.append((r.get('terakhir', 0), aid, r))
    for ctx in ada - set(milik):  # konteks yatim (sisa proses yang terhenti)
        lepas_konteks(c, ctx)
    lain.sort()
    for t, aid, r in lain:
        if time.time() - t > DIAM and not sedang_dipakai(aid):
            lepas_konteks(c, r['ctx']); milik.pop(r['ctx'], None)
    if not butuh_slot:
        return True
    hidup_n = len(milik)
    for t, aid, r in lain:
        if hidup_n < MAKS:
            break
        if r['ctx'] in milik and not sedang_dipakai(aid):
            lepas_konteks(c, r['ctx']); milik.pop(r['ctx'], None); hidup_n -= 1
    return hidup_n < MAKS


def ambil_slot(c):
    # Kembalikan kunci _jatah yang masih dipegang; dilepas pemanggil setelah tab dibuat (tidak ada balapan slot).
    akhir = time.time() + 1500; pesan = False
    while True:
        k = coba_kunci('_jatah')
        if k:
            try:
                if rapikan_sekali(c, True):
                    return k
            except Exception:
                k.close(); raise
            k.close()
        if time.time() > akhir:
            sys.exit('Antrean tab agen penuh lebih dari 25 menit. Coba lagi nanti.')
        if not pesan:
            print('[menunggu giliran tab: %d tab agen lain sedang bekerja; perintah ini menunggu sampai 25 menit, jalankan dengan timeout 600000 ms]' % MAKS, flush=True); pesan = True
        time.sleep(1.0)


def tab_saya(c):
    reg = baca(FREG)
    ti = c.kirim('Target.getTargets').get('targetInfos', [])
    hal = {t['targetId']: t for t in ti if t.get('type') == 'page'}
    ctx, tid = reg.get('ctx'), reg.get('target')
    if tid in hal and hal[tid].get('browserContextId') == ctx:
        return reg, False
    k = ambil_slot(c)
    try:
        ada = c.kirim('Target.getBrowserContexts').get('browserContextIds', [])
        if ctx not in ada:
            ctx = c.kirim('Target.createBrowserContext', {'disposeOnDetach': False})['browserContextId']
        ti = c.kirim('Target.getTargets').get('targetInfos', [])
        lama = [t for t in ti if t.get('type') == 'page' and t.get('browserContextId') == ctx]
        if lama:
            tid = lama[0]['targetId']
        else:
            tid = c.kirim('Target.createTarget', {'url': 'about:blank', 'browserContextId': ctx})['targetId']
        reg.update({'ctx': ctx, 'target': tid, 'dibuat': time.strftime('%Y-%m-%d %H:%M:%S'), 'terakhir': time.time()})
        tulis(FREG, reg)
    finally:
        k.close()
    return reg, True


def sambung(c, tid):
    s = c.kirim('Target.attachToTarget', {'targetId': tid, 'flatten': True})['sessionId']
    c.kirim('Page.enable', sesi=s)
    return s


def js(c, s, expr, batas=30):
    r = c.kirim('Runtime.evaluate', {'expression': expr, 'returnByValue': True, 'awaitPromise': True, 'userGesture': True},
                sesi=s, batas=batas)
    if r.get('exceptionDetails'):
        d = r['exceptionDetails']
        raise RuntimeError('JS: ' + str((d.get('exception') or {}).get('description') or d.get('text'))[:300])
    return (r.get('result') or {}).get('value')


def teks_halaman(c, s):
    return js(c, s, 'document.body ? document.body.innerText : ""') or ''


def ringkas(c, s, n=1500):
    try: t = teks_halaman(c, s)
    except Exception: t = ''
    print('JUDUL:', (js(c, s, 'document.title') or '')[:150])
    print('URL  :', js(c, s, 'location.href'))
    if len(t) < 4000 and re.search(BLOK, t, re.I):
        print('TERBLOKIR: halaman proteksi/captcha. Jangan dilewati; catat di penelusuran dan pakai sumber lain (arsip Wayback).')
    print('-' * 60)
    print(re.sub(r'\n\s*\n+', '\n', t)[:n])


def label_aman(s):
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')[:50] or 'halaman'


def ambil_pdf_asli(c, s, fin):
    try:
        ck = c.kirim('Network.getCookies', {'urls': [fin]}, sesi=s).get('cookies', [])
        ua = js(c, s, 'navigator.userAgent') or 'Mozilla/5.0'
        h = {'User-Agent': ua, 'Accept': 'application/pdf,*/*'}
        if ck: h['Cookie'] = '; '.join('%s=%s' % (x['name'], x['value']) for x in ck)
        with urllib.request.urlopen(urllib.request.Request(fin, headers=h), timeout=90) as r:
            raw = r.read()
        if raw[:5] == b'%PDF-':
            return raw
    except Exception:
        pass
    b64 = js(c, s, "fetch(location.href).then(r=>r.arrayBuffer()).then(b=>{const u=new Uint8Array(b);let s='';"
                   "for(let i=0;i<u.length;i+=32768){s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));}return btoa(s);})", 120)
    raw = base64.b64decode(b64 or '')
    return raw if raw[:5] == b'%PDF-' else b''


def cetak_pdf(c, s, fin, fp):
    try:
        d = c.kirim('Page.printToPDF', {'printBackground': True, 'displayHeaderFooter': True,
                                        'headerTemplate': '<div style="font-size:7px;width:100%;text-align:center">' + html.escape(fin[:150]) + '</div>',
                                        'footerTemplate': '<div style="font-size:7px;width:100%;text-align:center">diakses ' + HARI +
                                                          ' - <span class="pageNumber"></span>/<span class="totalPages"></span></div>'},
                    sesi=s, batas=120)['data']
        open(fp, 'wb').write(base64.b64decode(d)); return fp
    except Exception:
        pass
    try:  # cadangan: tangkapan layar satu halaman penuh, dibungkus PDF
        import fitz
        m = c.kirim('Page.getLayoutMetrics', sesi=s)
        sz = m.get('cssContentSize') or m.get('contentSize') or {}
        w = int(min(max(sz.get('width', 1300), 800), 2000)); hgt = int(min(max(sz.get('height', 1000), 600), 16000))
        png = base64.b64decode(c.kirim('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': True,
                                                                   'clip': {'x': 0, 'y': 0, 'width': w, 'height': hgt, 'scale': 1}},
                                       sesi=s, batas=120)['data'])
        img = fitz.open(stream=png, filetype='png'); pdfb = img.convert_to_pdf(); img.close()
        open(fp, 'wb').write(pdfb); return fp
    except Exception:
        return ''


def simpan(c, s, kode, label):
    if not re.fullmatch(r'[SGAX]\d{3}', kode):
        sys.exit('KODE harus seperti S012, G007, A001, atau X012')
    fin = js(c, s, 'location.href') or ''
    os.makedirs(os.path.join(MENTAH, kode), exist_ok=True)
    nama = '%s__p2_%s' % (kode, label_aman(label or urllib.parse.urlparse(fin).path or 'beranda'))
    n = 1; dasar = nama
    while os.path.exists(os.path.join(SH, nama + '.txt')):
        n += 1; nama = '%s_%d' % (dasar, n)
    cetak = ''
    ctype = (js(c, s, 'document.contentType') or '').lower()
    if re.search(r'\.pdf($|\?)', fin, re.I) or 'pdf' in ctype:
        raw = ambil_pdf_asli(c, s, fin)
        if not raw:
            sys.exit('Gagal mengambil PDF asli dari %s' % fin)
        import fitz
        d = fitz.open(stream=raw, filetype='pdf'); teks = '\n'.join(p.get_text() for p in d); d.close()
        jenis, ext = 'pdf', '.pdf'
    else:
        teks = teks_halaman(c, s)
        if len(teks) < 4000 and re.search(BLOK, teks, re.I):
            sys.exit('TERBLOKIR: halaman proteksi/captcha tidak disimpan. Catat di penelusuran.')
        raw = (js(c, s, "(document.doctype?'<!DOCTYPE '+document.doctype.name+'>\\n':'')+document.documentElement.outerHTML", 60) or '').encode('utf-8')
        jenis, ext = 'html (tab Chrome agen %s)' % AID, '.html'
        cetak = cetak_pdf(c, s, fin, os.path.join(MENTAH, kode, nama + '__cetak_tab.pdf'))
    # Putaran 18c: PDF pindaian (tanpa lapisan teks) tetap disimpan sebagai bahan mentah untuk OCR luring; teksnya diberi penanda.
    if jenis == 'pdf' and (not teks or len(teks.strip()) < 100):
        try:
            import fitz
            _d = fitz.open(stream=raw, filetype='pdf'); _hal = _d.page_count; _d.close()
        except Exception:
            _hal = 0
        if _hal > 0:
            teks = ('[PDF berupa gambar tanpa lapisan teks (%d halaman); perlu OCR luring. Isi belum bisa dikutip dari berkas ini '
                    'sebelum OCR dijalankan oleh pemberi tugas.]' % _hal)
    if not teks or len(teks.strip()) < 100:
        sys.exit('KOSONG/terlalu pendek: %s (%d karakter)' % (fin, len(teks or '')))
    if jenis == 'pdf' and b'%%EOF' not in raw[-2048:]:
        print('PERINGATAN: PDF tidak diakhiri %%EOF (kemungkinan terpotong); catat di penelusuran.')
    open(os.path.join(MENTAH, kode, nama + ext), 'wb').write(raw)
    sha = hashlib.sha256(raw).hexdigest()
    tambahan = ('; cetak halaman: mentah/%s/%s' % (kode, os.path.basename(cetak))) if cetak else ''
    open(os.path.join(SH, nama + '.txt'), 'w', encoding='utf-8').write(
        'Sumber: %s\nDiakses langsung: %s (%s); bahan mentah: mentah/%s/%s%s sha256 %s%s\n\n%s\n'
        % (fin, HARI, jenis, kode, nama, ext, sha, tambahan, teks.strip()))
    print('TERSIMPAN', nama + '.txt', '|', jenis, '|', len(teks), 'karakter |', fin)
    if cetak: print('CETAK   ', os.path.relpath(cetak, K))
    print(re.sub(r'\s+', ' ', teks)[:600])


KLIK_JS = r'''(function(t, css){
  let el = null;
  if (css) { el = document.querySelector(css); }
  else {
    const q = t.toLowerCase();
    const lab = e => ((e.innerText||e.value||e.title||e.getAttribute('aria-label')||'')+'').trim().replace(/\s+/g,' ').toLowerCase();
    const cands = Array.from(document.querySelectorAll('a,button,[role=button],[role=link],[role=tab],input[type=submit],input[type=button],summary,[onclick]'));
    el = cands.find(e => lab(e) === q) || cands.find(e => lab(e).includes(q));
    if (!el) el = Array.from(document.querySelectorAll('body *')).find(e => e.children.length === 0 && lab(e).includes(q)) || null;
  }
  if (!el) return 'TIDAK_KETEMU';
  if (el.tagName === 'A' && el.getAttribute('target')) el.removeAttribute('target');
  try { el.scrollIntoView({block: 'center'}); } catch (e) {}
  el.click();
  return 'OK ' + el.tagName + ' ' + ((el.innerText||el.value||'')+'').trim().slice(0, 60);
})'''

KETIK_JS = r'''(function(css, v){
  const el = document.querySelector(css);
  if (!el) return 'TIDAK_KETEMU';
  el.focus();
  const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  const set = Object.getOwnPropertyDescriptor(proto, 'value');
  if (set && set.set) set.set.call(el, v); else el.value = v;
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
  return 'OK';
})'''


def main():
    cmd, a = sys.argv[1].lower(), sys.argv[2:]
    os.makedirs(DREG, exist_ok=True)
    kunci_saya = kunci(AID, 150, 'Tab agen %s sedang dipakai perintah lain lebih dari 2 menit. Coba lagi.' % AID)
    port = chrome_bersama()
    c = CDP(http_json(port, '/json/version')['webSocketDebuggerUrl'])
    try:
        if cmd == 'tutup':
            reg = baca(FREG)
            if reg.get('ctx'):
                lepas_konteks(c, reg['ctx'])
            try: os.remove(FREG)
            except OSError: pass
            print('Tab milik %s ditutup (agen lain tidak terpengaruh).' % AID)
            return
        reg, baru = tab_saya(c)
        s = sambung(c, reg['target'])
        if baru and cmd != 'buka' and reg.get('url_terakhir', 'about:blank') != 'about:blank':
            c.ev = []
            c.kirim('Page.navigate', {'url': reg['url_terakhir']}, sesi=s, batas=60)
            c.tunggu_muat(s, 45)
            print('[tab baru milik %s dibuka di URL terakhirmu: %s]' % (AID, reg['url_terakhir']))
        if cmd == 'buka':
            if not a:
                sys.exit('Pakai: buka <url>')
            c.ev = []
            try:
                r = c.kirim('Page.navigate', {'url': a[0]}, sesi=s, batas=60)
                if r.get('errorText'):
                    print('Catatan buka:', r['errorText'])
            except Exception as e:
                print('Catatan buka:', str(e)[:200])
            c.tunggu_muat(s, 45)
            ringkas(c, s)
        elif cmd == 'teks':
            m = int(a[0]) if a else 0; n = int(a[1]) if len(a) > 1 else 4000
            t = teks_halaman(c, s)
            print('URL:', js(c, s, 'location.href'), '| total', len(t), 'karakter'); print(t[m:m + n])
        elif cmd == 'tautan':
            pola = a[0] if a else ''
            L = json.loads(js(c, s, "JSON.stringify(Array.from(document.querySelectorAll('a[href]')).map(e=>[(e.innerText||e.title||'').trim().replace(/\\s+/g,' ').slice(0,90), e.href]))") or '[]')
            k = 0
            for t, h in L:
                if pola and not re.search(pola, t + ' ' + h, re.I): continue
                print('%s -> %s' % (t or '(tanpa teks)', h)); k += 1
                if k >= 80: break
            print('(%d tautan ditampilkan)' % k)
        elif cmd == 'klik':
            if not a:
                sys.exit('Pakai: klik <teks> | klik css=SELECTOR')
            t = a[0]
            if re.search(r'robot|captcha|verifikasi manusia|verify', t, re.I):
                sys.exit('Ditolak: captcha/pemeriksaan robot tidak boleh dilewati.')
            sebelum = {x['targetId'] for x in c.kirim('Target.getTargets')['targetInfos']
                       if x.get('type') == 'page' and x.get('browserContextId') == reg['ctx']}
            c.ev = []
            css = t[4:] if t.startswith('css=') else ''
            hasil = js(c, s, KLIK_JS + '(%s, %s)' % (json.dumps('' if css else t), json.dumps(css)))
            print('[klik: %s]' % hasil)
            if hasil == 'TIDAK_KETEMU':
                sys.exit('Elemen tidak ditemukan. Pakai "tautan" untuk melihat pilihan, atau klik css=SELECTOR.')
            time.sleep(1.5)
            sesudah = [x for x in c.kirim('Target.getTargets')['targetInfos']
                       if x.get('type') == 'page' and x.get('browserContextId') == reg['ctx'] and x['targetId'] not in sebelum]
            if sesudah:  # klik membuka tab baru di konteksmu: tab baru menggantikan tab lama (tetap satu tab)
                try: c.kirim('Target.closeTarget', {'targetId': reg['target']})
                except Exception: pass
                reg['target'] = sesudah[0]['targetId']; tulis(FREG, reg)
                s = sambung(c, reg['target'])
            c.tunggu_muat(s, 12)
            ringkas(c, s)
        elif cmd == 'ketik':
            if len(a) < 2 or not a[0].startswith('css='):
                sys.exit('Pakai: ketik css=SELECTOR "teks" [enter]')
            if re.search(r'captcha|robot', a[0], re.I):
                sys.exit('Ditolak: captcha/pemeriksaan robot tidak boleh dilewati.')
            hasil = js(c, s, KETIK_JS + '(%s, %s)' % (json.dumps(a[0][4:]), json.dumps(a[1])))
            if hasil != 'OK':
                sys.exit('Kolom %s tidak ditemukan.' % a[0])
            if len(a) > 2 and a[2].lower() == 'enter':
                c.ev = []
                for tipe in ('keyDown', 'keyUp'):
                    p = {'type': tipe, 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13, 'nativeVirtualKeyCode': 13}
                    if tipe == 'keyDown': p['text'] = '\r'
                    c.kirim('Input.dispatchKeyEvent', p, sesi=s)
                c.tunggu_muat(s, 20)
            ringkas(c, s)
        elif cmd == 'kembali':
            c.ev = []
            js(c, s, 'history.back(), 1')
            c.tunggu_muat(s, 25); ringkas(c, s)
        elif cmd == 'gulir':
            js(c, s, 'window.scrollBy(0, 1600), 1'); time.sleep(1.5); ringkas(c, s, 800)
        elif cmd == 'simpan':
            if not a:
                sys.exit('Pakai: simpan <KODE> [label]')
            simpan(c, s, a[0].upper(), a[1] if len(a) > 1 else '')
        elif cmd == 'status':
            n = 0
            ada = set(c.kirim('Target.getBrowserContexts').get('browserContextIds', []))
            for fp in glob.glob(os.path.join(DREG, '*.json')):
                if not os.path.basename(fp).startswith('_') and baca(fp).get('ctx') in ada: n += 1
            print('Tab milik %s: %s | %d tab agen hidup (batas %d) | Chrome bersama port %d (%s)'
                  % (AID, js(c, s, 'location.href'), n, MAKS, port, baca(FBR).get('cara', '?')))
        else:
            sys.exit('Perintah tidak dikenal: ' + cmd)
        try:
            reg = baca(FREG)
            reg['terakhir'] = time.time()
            reg['url_terakhir'] = js(c, s, 'location.href', 10) or reg.get('url_terakhir', '')
            tulis(FREG, reg)
        except Exception:
            pass
        k = coba_kunci('_jatah')
        if k:
            try: rapikan_sekali(c, False)
            except Exception: pass
            finally: k.close()
    finally:
        c.tutup()
        kunci_saya.close()


main()
