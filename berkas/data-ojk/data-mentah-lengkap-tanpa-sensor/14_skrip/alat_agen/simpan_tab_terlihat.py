# Simpan halaman yang sedang tampil di Chrome bantu captcha (jendela terlihat, profil captcha_manual_skripsi) setelah
# pengguna sendiri mencentang captcha. Alat ini hanya MEMBACA dan MENCETAK halaman; tidak mengeklik, mengetik, atau
# menyuntikkan apa pun ke widget captcha.
#   - PDF cetakan halaman (kepala = URL, kaki = waktu simpan WITA) dan HTML hasil render
#   - diserahkan ke permintaan <id> lewat alat_agen/serahkan.py, lalu diserap serap_manual.py
# Pakai: python -I alat_agen/simpan_tab_terlihat.py <id_permintaan> [pola_url] [keterangan hasil]
import sys, os, re, json, time, html, base64, urllib.request
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import websocket
from serahkan import serahkan

K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = os.path.join(K, 'tugas', 'unduh_sementara', 'tab_terlihat')


def kirim(ws, metode, params=None, batas=120):
    kirim.n = getattr(kirim, 'n', 0) + 1; i = kirim.n
    ws.send(json.dumps({'id': i, 'method': metode, 'params': params or {}}))
    akhir = time.time() + batas
    while time.time() < akhir:
        m = json.loads(ws.recv())
        if m.get('id') == i:
            if 'error' in m:
                raise RuntimeError(m['error'])
            return m.get('result', {})
    raise TimeoutError(metode)


def main():
    if len(sys.argv) < 2:
        sys.exit('Pakai: python -I alat_agen/simpan_tab_terlihat.py <id_permintaan> [pola_url] [keterangan hasil]')
    idp = sys.argv[1]; pola = sys.argv[2] if len(sys.argv) > 2 else 'mahkamahagung'
    ket = ' '.join(sys.argv[3:])
    port = json.load(open(os.path.join(K, 'tugas', 'captcha_chrome.json'), encoding='utf-8'))['port']
    tabs = [t for t in json.loads(urllib.request.urlopen('http://127.0.0.1:%d/json/list' % port, timeout=10).read())
            if t.get('type') == 'page' and re.search(pola, t.get('url', ''), re.I)]
    if not tabs:
        sys.exit('Tidak ada tab yang cocok dengan "%s"' % pola)
    t = tabs[0]
    ws = websocket.create_connection(t['webSocketDebuggerUrl'], timeout=60, suppress_origin=True)
    ev = lambda js: kirim(ws, 'Runtime.evaluate', {'expression': js, 'returnByValue': True})['result'].get('value')
    url = ev('location.href'); teks = ev('document.body.innerText') or ''
    if re.search(r'Pencarian belum dapat diproses|just a moment|verify you are human', teks, re.I):
        sys.exit('Halaman masih meminta centang captcha; tidak disimpan.')
    url_bersih = re.sub(r'[&?](security_token|__cf_chl_\w+)=[^&]*', '', url)
    wkt = time.strftime('%d-%m-%Y %H:%M')
    pdf = base64.b64decode(kirim(ws, 'Page.printToPDF', {
        'printBackground': True, 'displayHeaderFooter': True, 'marginTop': 0.5, 'marginBottom': 0.5,
        'headerTemplate': '<div style="font-size:7px;width:100%;text-align:center;padding:0 20px">' + html.escape(url_bersih[:300]) + '</div>',
        'footerTemplate': '<div style="font-size:7px;width:100%;text-align:center">Disimpan ' + wkt +
                          ' WITA dari browser fisik (kotak pemeriksaan robot dicentang sendiri oleh pengguna) - <span class="pageNumber"></span>/<span class="totalPages"></span></div>'},
        batas=150)['data'])
    raw = ev("(document.doctype?'<!DOCTYPE '+document.doctype.name+'>\\n':'')+document.documentElement.outerHTML") or ''
    ws.close()
    os.makedirs(TMP, exist_ok=True)
    dasar = os.path.join(TMP, 'p%s_%s' % (idp, time.strftime('%Y%m%d_%H%M%S')))
    open(dasar + '.pdf', 'wb').write(pdf); open(dasar + '.html', 'w', encoding='utf-8').write(raw)
    cara = ('Dibuka di browser fisik (Chrome terlihat di layar pengguna); kotak "Saya bukan robot" dicentang sendiri oleh pengguna, '
            'lalu halaman hasil dicetak ke PDF oleh alat_agen/simpan_tab_terlihat.py (HTML hasil render: tugas/unduh_sementara/tab_terlihat/%s.html)'
            % os.path.basename(dasar))
    if ket:
        cara += '; ' + ket
    serahkan(idp, dasar + '.pdf', url_bersih, cara)
    print(re.sub(r'\s+', ' ', teks)[:400])


if __name__ == '__main__':
    main()
