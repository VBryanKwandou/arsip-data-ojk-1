# Putusan MA tanpa kotak pencarian bercaptcha: halaman daftar/putusan Direktori Putusan MA dibuka langsung.
# Tautannya ditemukan lewat mesin pencari (kotak pencarian MA meminta centang "Saya bukan robot" untuk SETIAP pencarian;
# skrip ini tidak menyentuh captcha dan tidak memakai ulang token captcha).
# Putusan hanya disimpan bila nama perusahaan benar-benar tertulis di halaman putusan atau di PDF putusannya.
# Berkas: unduhan_manual/<nama_saran> (k).pdf; asal tiap berkas: unduhan_manual/sumber_berkas_ma.json.
# Pakai: python -I alat_agen/ma_langsung.py <berkas_calon.json>   (isi: {"<id permintaan>": ["url", ...]})
import sys, os, re, json, time, glob, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bantu_captcha as bc
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
bc.FSB = os.path.join(bc.D, 'sumber_berkas_ma.json')
try:
    bc.SUMBER.update(json.load(open(bc.FSB, encoding='utf-8')))
except Exception:
    pass
MAKS_PUTUSAN = 8


def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[^0-9a-z]+', ' ', (s or '').lower())).strip()


def teks_pdf(b):
    import fitz
    try:
        d = fitz.open(stream=b, filetype='pdf'); t = '\n'.join(p.get_text() for p in d); d.close(); return t
    except Exception:
        return ''


JS_ENTRI = r'''JSON.stringify([...document.querySelectorAll('a[href*="/direktori/putusan/"]')]
  .map(a => { let c = a, k = 0; while (c.parentElement && k < 5 && (c.innerText || '').length < 200) { c = c.parentElement; k++; }
              return [a.href, (c.innerText || '').replace(/\s+/g, ' ').slice(0, 900)]; }))'''


def berikut_k(r):
    ada = glob.glob(os.path.join(bc.D, glob.escape(r['nama_saran']) + '*.pdf'))
    k = 1
    for p in ada:
        m = re.search(r' \((\d+)\)\.pdf$', p)
        k = max(k, int(m.group(1)) if m else 1)
    return k + 1 if ada else 1


def main():
    calon = json.load(open(sys.argv[1], encoding='utf-8'))
    daftar = {r['id']: r for r in json.load(open(bc.FJ, encoding='utf-8'))}
    bc.BATAS_CAPTCHA = 3  # bila halaman putusan/unduhan ternyata bercaptcha: lewati, jangan menunggu atau memunculkan jendela
    bc.Peramban.depan = lambda self, target: None
    port = bc.mulai_chrome()
    br = bc.Peramban(port)
    br.kirim('Browser.setDownloadBehavior', {'behavior': 'allowAndName', 'downloadPath': bc.TMPD, 'eventsEnabled': True})
    tab = bc.Tab(br)
    ringkas = {}
    for sid, urls in calon.items():
        r = daftar[int(sid)]; i = r['id']
        bc.ST[i] = {'kode': r['kode'], 'tahap': '', 'catatan': '', 'berkas': []}
        inti = norm(bc.nama_inti(r))
        detail, sudah = [], set()
        for u in urls:
            if '/direktori/putusan/' in u:
                if u not in sudah:
                    sudah.add(u); detail.append((u, 'tautan langsung'))
                continue
            tab.buka(u); st = bc.tunggu_muat(tab, 60)
            if not st or bc.captcha(st):
                bc.catat('#%d daftar dilewati (tidak termuat/captcha): %s' % (i, u)); continue
            try:
                entri = json.loads(tab.js(JS_ENTRI) or '[]')
            except Exception:
                entri = []
            cocok = [(h, t) for h, t in entri if inti in norm(t)]
            bc.catat('#%d daftar %s: %d entri, %d memuat "%s"' % (i, u.split('/direktori/index/')[-1][:70], len(entri), len(cocok), inti))
            for h, t in cocok:
                if h not in sudah:
                    sudah.add(h); detail.append((h, u))
            time.sleep(1.5)
        k = berikut_k(r); disimpan = []
        for h, asal in detail[:MAKS_PUTUSAN * 2]:
            if len([x for x in disimpan if x[1] == 'halaman']) >= MAKS_PUTUSAN:
                break
            tab.buka(h); st = bc.tunggu_muat(tab, 60)
            if not st or bc.captcha(st):
                bc.catat('#%d putusan dilewati (tidak termuat/captcha): %s' % (i, h)); continue
            teks_hal = tab.js("document.body ? document.body.innerText : ''") or ''
            judul = re.sub(r'\s+', ' ', (tab.js('document.title') or ''))[:120]
            unduhan = json.loads(tab.js('JSON.stringify([...document.querySelectorAll(\'a[href*="/download_file/"]\')].map(a=>a.href))') or '[]')
            pdf_url = ([a for a in unduhan if '/pdf/' in a] or unduhan[:1] or [None])[0]
            b = b''
            if pdf_url:
                cetak = bc.cetak_pdf(tab, h)  # cetak halaman putusan sebelum tab dipakai mengunduh
                b, _, _ = bc.unduh(tab, i, pdf_url, h)
            else:
                cetak = bc.cetak_pdf(tab, h)
            di_hal = inti in norm(teks_hal)
            di_pdf = bool(b) and b[:5] == b'%PDF-' and inti in norm(teks_pdf(b))
            if not (di_hal or di_pdf):
                bc.catat('#%d TIDAK DISIMPAN (nama "%s" tidak tertulis di halaman/PDF): %s %s' % (i, inti, judul, h)); continue
            cara = ('Halaman putusan dibuka langsung di Direktori Putusan MA (browser fisik, profil tanpa login) pada %s WITA; '
                    'tautan ditemukan lewat mesin pencari%s karena kotak pencarian MA meminta captcha untuk setiap pencarian; '
                    'nama perusahaan tertulis di %s' % (time.strftime('%d-%m-%Y %H:%M'), '' if asal == 'tautan langsung' else ' dan halaman daftar ' + asal,
                                                        'halaman putusan' if di_hal else 'PDF putusan'))
            if cetak:
                nm = bc.nama_berkas(r, k)
                bc.catat_sumber(nm + '.pdf', h, cara)
                bc.tulis_atomik(os.path.join(bc.D, nm + '.pdf'), cetak)
                disimpan.append((nm + '.pdf', 'halaman')); k += 1
            if b and b[:5] == b'%PDF-' and len(b) <= bc.MAKS_PDF:
                nm = bc.nama_berkas(r, k)
                bc.catat_sumber(nm + '.pdf', pdf_url, 'Dokumen PDF putusan diunduh dari halaman putusan ' + h + ' (Direktori Putusan MA) pada ' +
                                time.strftime('%d-%m-%Y %H:%M') + ' WITA')
                bc.tulis_atomik(os.path.join(bc.D, nm + '.pdf'), b)
                disimpan.append((nm + '.pdf', 'dokumen')); k += 1
            bc.catat('#%d DISIMPAN %s | %s (PDF %s KB)' % (i, judul, h, len(b) // 1024 if b else 0))
            time.sleep(2)
        ringkas[sid] = [x[0] for x in disimpan]
        bc.catat('#%d %s selesai: %d berkas' % (i, r['kode'], len(disimpan)))
    tab.tutup()
    json.dump(ringkas, open(os.path.join(bc.K, 'tugas', 'hasil_ma_langsung.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    bc.catat('MA LANGSUNG SELESAI: ' + ', '.join('#%s=%d' % (a, len(b)) for a, b in ringkas.items()))


if __name__ == '__main__':
    main()
