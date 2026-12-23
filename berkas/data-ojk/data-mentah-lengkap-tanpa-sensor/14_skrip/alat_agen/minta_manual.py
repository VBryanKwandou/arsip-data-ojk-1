# Agen meminta bantuan unduh manual (browser fisik pengguna) untuk halaman yang tidak bisa diambil alat:
# captcha / "bukan robot", akses ditolak, butuh JavaScript berat, atau unduhan PDF yang gagal.
# Pengguna membuka daftar unduhan_manual/DAFTAR_PERMINTAAN.html, klik "Buka", lalu menyimpan halaman (Ctrl+P ->
# Simpan sebagai PDF) atau PDF aslinya. serap_manual.py menyerap berkas itu ke sumber_halaman (txt) dan mentah,
# lalu permintaan ditandai selesai. Agen mengutip HANYA dari berkas hasil serapan, bukan dari ingatan.
# Pakai (Git Bash):
#   AGEN_ID=P4_n python -I alat_agen/minta_manual.py tambah <KODE> <URL> "<alasan>" "<yang dicari>"
#   AGEN_ID=P4_n python -I alat_agen/minta_manual.py daftar        (permintaan milikmu dan statusnya)
#   python -I alat_agen/minta_manual.py halaman                     (tulis ulang halaman daftar)
import sys, os, re, json, time, html, msvcrt
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(K, 'unduhan_manual')
FJ = os.path.join(D, 'permintaan.json')
AID = re.sub(r'[^A-Za-z0-9_-]', '', os.environ.get('AGEN_ID', ''))[:40]


def kunci():
    os.makedirs(D, exist_ok=True)
    f = open(os.path.join(D, 'permintaan.kunci'), 'a+b')
    for _ in range(300):
        try:
            f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); return f
        except OSError:
            time.sleep(0.2)
    sys.exit('Antrean permintaan sedang dipakai. Coba lagi.')


def baca():
    try: return json.load(open(FJ, encoding='utf-8'))
    except Exception: return []


def tulis(daftar):
    tmp = FJ + '.tmp'
    json.dump(daftar, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, FJ)


def nama_pt():
    m = {}
    for sub, nm in (('120', 'isian_profil_120.json'), ('50', 'isian_profil_50.json')):
        try:
            for e in json.load(open(os.path.join(K, 'profil_final', sub, nm), encoding='utf-8'))['entitas']:
                m[e['kode']] = e.get('nama_pt', '')
        except Exception:
            pass
    return m


def halaman(daftar):
    pt = nama_pt()
    nunggu = [r for r in daftar if r['status'] == 'menunggu']
    baris = []
    for r in sorted(daftar, key=lambda r: (r['status'] != 'menunggu', r['id'])):
        hasil = '<br>'.join(html.escape(b) for b in r.get('berkas', []))
        baris.append(
            '<tr class="%s"><td>%d</td><td><b>%s</b><br><span class="k">%s</span></td><td>%s<br><span class="k">alasan: %s</span></td>'
            '<td><a class="tombol" href="%s" target="_blank" rel="noopener noreferrer">Buka</a><br><span class="k url">%s</span></td>'
            '<td><code>%s</code><br><button onclick="salin(this,\'%s\')">Salin nama</button></td><td>%s%s</td></tr>'
            % (r['status'], r['id'], html.escape(r['kode']), html.escape(pt.get(r['kode'], '')), html.escape(r['dicari']),
               html.escape(r['alasan']), html.escape(r['url'], quote=True), html.escape(r['url']), html.escape(r['nama_saran']),
               html.escape(r['nama_saran'], quote=True), html.escape(r['status']), ('<br><span class="k">' + hasil + '</span>') if hasil else ''))
    isi = ('<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><meta name="robots" content="noindex">'
           '<title>Permintaan unduh manual (%d menunggu)</title><style>body{font:15px/1.5 system-ui,Segoe UI,sans-serif;margin:20px;color:#1c2230}'
           'table{border-collapse:collapse;width:100%%}td,th{border-bottom:1px solid #e3e6ea;padding:8px;vertical-align:top;text-align:left}'
           '.k{color:#5d6675;font-size:12.5px}.url{word-break:break-all}tr.selesai{opacity:.55}code{font-size:12.5px}'
           'a.tombol{display:inline-block;padding:6px 16px;background:#1d5bb8;color:#fff;border-radius:4px;text-decoration:none;font-weight:600}'
           'button{font:inherit;font-size:13px;padding:4px 10px;margin-top:4px;cursor:pointer}ol{max-width:980px}</style></head><body>'
           '<h1 style="font-size:20px">Permintaan unduh manual dari agen: %d menunggu, %d selesai</h1>'
           '<ol><li>Klik <b>Buka</b>. Bila situs meminta centang "Saya bukan robot", centang sendiri; itu pemeriksaan untuk manusia.</li>'
           '<li>Cari dokumen yang tertulis di kolom "yang dicari". Simpan dengan <b>Ctrl+P lalu Simpan sebagai PDF</b>, atau unduh PDF aslinya. '
           'Bila sempat, klik <b>Salin nama</b> lalu tempel (Ctrl+V) sebagai nama berkas. Tanpa ganti nama juga bisa: alamat halaman di kaki cetakan dipakai untuk mencocokkan.</li>'
           '<li>Biarkan berkas di folder Unduhan (Downloads) atau taruh di folder <code>%s</code>. Skrip <code>serap_manual.py</code> mengubahnya menjadi txt + PDF bukti ber-SHA-256, '
           'lalu ikut terbit di GitHub dan github.io.</li></ol>'
           '<table><thead><tr><th>No</th><th>Entitas</th><th>Yang dicari</th><th>Halaman</th><th>Nama berkas saran</th><th>Status</th></tr></thead><tbody>%s</tbody></table>'
           '<script>function salin(b,t){navigator.clipboard.writeText(t).then(function(){b.textContent="Tersalin"})}</script></body></html>'
           % (len(nunggu), len(nunggu), len(daftar) - len(nunggu), html.escape(D), ''.join(baris)))
    open(os.path.join(D, 'DAFTAR_PERMINTAAN.html'), 'w', encoding='utf-8').write(isi)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__ or 'Pakai: minta_manual.py tambah|daftar|halaman')
    cmd = sys.argv[1].lower()
    k = kunci()
    try:
        daftar = baca()
        if cmd == 'tambah':
            if not AID:
                sys.exit('Awali dengan AGEN_ID=P4_n')
            if len(sys.argv) < 6:
                sys.exit('Pakai: minta_manual.py tambah <KODE> <URL> "<alasan>" "<yang dicari>"')
            kode, url, alasan, dicari = sys.argv[2].upper(), sys.argv[3].strip(), sys.argv[4].strip(), sys.argv[5].strip()
            if not re.fullmatch(r'[SGAX]\d{3}', kode):
                sys.exit('KODE harus seperti S012, G007, A001, atau X012')
            if not re.match(r'https?://\S+$', url):
                sys.exit('URL harus diawali http:// atau https://')
            import socket, urllib.parse
            try:
                socket.gethostbyname(urllib.parse.urlparse(url).hostname or '')
            except Exception:
                sys.exit('DITOLAK: domain %s tidak aktif (DNS gagal), jadi browser pengguna juga tidak bisa membukanya. '
                         'Pakai arsip Wayback: python -I alat_agen/arsip.py daftar <domain>' % urllib.parse.urlparse(url).hostname)
            ada = next((r for r in daftar if r['kode'] == kode and r['url'] == url), None)
            if ada:
                print('SUDAH ADA permintaan #%d (%s) untuk %s %s' % (ada['id'], ada['status'], kode, url)); return
            if sum(1 for r in daftar if r['kode'] == kode and r['status'] == 'menunggu') >= 6:
                sys.exit('Sudah 6 permintaan menunggu untuk %s. Tunggu dulu sebagian selesai.' % kode)
            no = max([r['id'] for r in daftar] + [0]) + 1
            label = re.sub(r'[^a-z0-9]+', '_', dicari.lower()).strip('_')[:40] or 'dokumen'
            r = {'id': no, 'waktu': time.strftime('%Y-%m-%d %H:%M:%S'), 'agen': AID, 'kode': kode, 'url': url,
                 'alasan': alasan[:300], 'dicari': dicari[:300], 'nama_saran': '%s__manual_%s_%d' % (kode, label, no),
                 'status': 'menunggu', 'berkas': []}
            daftar.append(r); tulis(daftar); halaman(daftar)
            print('DICATAT permintaan #%d untuk %s: %s' % (no, kode, url))
            print('Jangan mengutip apa pun dari halaman ini sebelum statusnya "selesai" dan berkasnya ada di sumber_halaman.')
        elif cmd == 'daftar':
            milik = [r for r in daftar if not AID or r['agen'] == AID]
            for r in milik:
                print('#%d %s %s | %s | %s%s' % (r['id'], r['status'], r['kode'], r['url'], r['dicari'],
                                                 (' | berkas: ' + ', '.join(r['berkas'])) if r.get('berkas') else ''))
            print('(%d permintaan%s)' % (len(milik), (' milik ' + AID) if AID else ''))
        elif cmd == 'halaman':
            halaman(daftar); print('ditulis', os.path.join(D, 'DAFTAR_PERMINTAAN.html'))
        else:
            sys.exit('Perintah tidak dikenal: ' + cmd)
    finally:
        k.close()


main()
