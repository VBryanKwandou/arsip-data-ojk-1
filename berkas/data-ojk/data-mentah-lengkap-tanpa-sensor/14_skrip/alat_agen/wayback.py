# Ambil salinan arsip Internet Archive (Wayback Machine) untuk sumber yang situs aslinya sudah mati (404, 522,
# sertifikat kedaluwarsa), lalu serahkan ke saluran unduhan manual agar diserap alat_agen/serap_manual.py.
#   - PDF: diunduh mentah dari https://web.archive.org/web/<ts>id_/<url> (byte-identik dengan yang diarsipkan).
#   - Halaman HTML: dibuka di tab Chrome agen pada desktop tersembunyi (alat_agen/tab.py) lalu dicetak ke PDF,
#     lengkap dengan bilah Wayback yang menunjukkan tanggal tangkapan. HTML hasil render tetap di mentah/<KODE>/.
# Captcha tidak pernah dilewati; bila arsip menampilkan pemeriksaan robot, alat berhenti dan melaporkannya.
#
# Pakai: python -I alat_agen/wayback.py <id_permintaan> <timestamp 14 digit> <url_asli> [keterangan]
import sys, os, re, json, time, shutil, subprocess, urllib.request
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serahkan import serahkan

K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(K, 'alat_agen', 'tab.py')
SH = os.path.join(K, 'sumber_halaman'); MENTAH = os.path.join(K, 'mentah')
TMP = os.path.join(K, 'tugas', 'unduh_sementara', 'wayback')
FJ = os.path.join(K, 'unduhan_manual', 'permintaan.json')


def ambil(u):
    err = None
    for i in range(4):
        try:
            req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) arsip-skripsi'})
            with urllib.request.urlopen(req, timeout=180) as f:
                return f.read(), f.headers
        except Exception as e:
            err = e; time.sleep(6 * (i + 1))
    raise err


def tab(env, *arg):
    o = subprocess.run([sys.executable, '-I', TAB] + list(arg), env=env, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=420)
    return (o.stdout or '') + (o.stderr or '')


def main():
    if len(sys.argv) < 4 or not re.fullmatch(r'\d{8,14}', sys.argv[2]):
        sys.exit('Pakai: python -I alat_agen/wayback.py <id_permintaan> <timestamp> <url_asli> [keterangan]')
    idp, ts, asli = sys.argv[1], sys.argv[2], sys.argv[3]
    ket = ' '.join(sys.argv[4:])
    r = next((x for x in json.load(open(FJ, encoding='utf-8')) if x['id'] == int(idp)), None)
    if not r:
        sys.exit('Permintaan #%s tidak ada' % idp)
    os.makedirs(TMP, exist_ok=True)
    lihat = 'https://web.archive.org/web/%s/%s' % (ts, asli)
    t = ts.ljust(14, '0')
    cara = ('Situs asli tidak lagi menyediakan dokumen ini; diambil dari salinan arsip Internet Archive Wayback Machine '
            '(tangkapan %s-%s-%s %s:%s UTC dari %s)' % (t[:4], t[4:6], t[6:8], t[8:10], t[10:12], asli))
    if ket:
        cara += '; ' + ket
    b, h = ambil('https://web.archive.org/web/%sid_/%s' % (ts, asli))
    if 'truncated' in (h.get('warning') or '').lower():  # Wayback memotong tangkapan lama di 1 MB: berkas rusak, jangan diserahkan
        sys.exit('TERPOTONG: tangkapan %s hanya %s dari %s byte; cari tangkapan lain di CDX (https://web.archive.org/cdx/search/cdx?url=%s)'
                 % (ts, h.get('Content-Length'), h.get('x-archive-orig-x-crawler-content-length'), asli))
    if b[:5] == b'%PDF-':
        p = os.path.join(TMP, 'wb_%s_%s.pdf' % (idp, ts))
        open(p, 'wb').write(b)
        serahkan(idp, p, lihat, cara + '; PDF diunduh utuh dari arsip (%d KB)' % (len(b) // 1024))
        return
    env = dict(os.environ, AGEN_ID='K7_WB%s' % idp)
    o = tab(env, 'buka', lihat)
    if re.search(r'(?i)captcha|bukan robot|not a robot', o[:800]):
        sys.exit('TERBLOKIR: arsip menampilkan pemeriksaan robot, tidak dilewati.\n' + o[:400])
    time.sleep(4)
    o = tab(env, 'simpan', r['kode'], 'wayback_%s' % ts)
    m_txt = re.search(r'TERSIMPAN (\S+\.txt)', o); m_pdf = re.search(r'CETAK\s+(\S.*?\.pdf)', o)
    tab(env, 'tutup')
    if not (m_txt and m_pdf):
        sys.exit('Gagal menyimpan halaman arsip:\n' + o[:800])
    cetak = os.path.join(K, m_pdf.group(1).strip())
    serahkan(idp, cetak, lihat, cara + '; cetakan halaman arsip dari tab Chrome agen (HTML hasil render: %s)'
             % os.path.relpath(cetak, K).replace('\\', '/').replace('__cetak_tab.pdf', '.html'))
    # teks tab.py dipindah ke mentah/ agar sumber_halaman tidak berisi dua salinan dokumen yang sama
    txt = os.path.join(SH, m_txt.group(1))
    if os.path.exists(txt):
        shutil.move(txt, os.path.join(MENTAH, r['kode'], m_txt.group(1)[:-4] + '__teks_tab.txt'))


if __name__ == '__main__':
    main()
