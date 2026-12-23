# Serahkan berkas bukti (hasil agen, arsip Wayback, atau unduhan lain) ke saluran unduhan manual agar diserap
# alat_agen/serap_manual.py dengan alamat sumber yang tepat. Pemeriksaan isi (teks >= 100 karakter, bukan halaman
# captcha, tanpa data pribadi pengguna) tetap dilakukan serap_manual.py; alat ini hanya menyalin dan mencatat sumber.
#
# Pakai: python -I alat_agen/serahkan.py <id_permintaan> <berkas.pdf|.html|.txt> <url_sumber> [cara akses]
#   - berkas disalin ke unduhan_manual/<nama_saran permintaan><ext> (akhiran " (2)", " (3)" bila sudah ada)
#   - unduhan_manual/sumber_berkas_agen.json mencatat nama berkas -> {url, cara}; serap memakai URL ini di baris "Sumber:"
import sys, os, json, shutil, time, msvcrt
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(K, 'unduhan_manual')
FJ = os.path.join(D, 'permintaan.json')
FS = os.path.join(D, 'sumber_berkas_agen.json')


def serahkan(idp, berkas, url, cara=''):
    daftar = json.load(open(FJ, encoding='utf-8'))
    r = next((x for x in daftar if x['id'] == int(idp)), None)
    if not r:
        sys.exit('Permintaan #%s tidak ada' % idp)
    if not os.path.isfile(berkas):
        sys.exit('Berkas tidak ada: %s' % berkas)
    ext = os.path.splitext(berkas)[1].lower() or '.pdf'
    kunci = open(os.path.join(D, 'sumber_agen.kunci'), 'a+b')
    for _ in range(300):
        try:
            kunci.seek(0); msvcrt.locking(kunci.fileno(), msvcrt.LK_NBLCK, 1); break
        except OSError:
            time.sleep(0.2)
    else:
        sys.exit('Catatan sumber sedang dipakai, coba lagi.')
    try:
        tujuan = os.path.join(D, r['nama_saran'] + ext); n = 1
        while os.path.exists(tujuan):
            n += 1; tujuan = os.path.join(D, '%s (%d)%s' % (r['nama_saran'], n, ext))
        catatan = json.load(open(FS, encoding='utf-8')) if os.path.exists(FS) else {}
        catatan[os.path.basename(tujuan)] = {'url': url, 'cara': cara or 'Diambil agen dari sumber publik', 'permintaan': r['id'],
                                             'asal_berkas': os.path.basename(berkas), 'waktu': time.strftime('%Y-%m-%d %H:%M:%S')}
        json.dump(catatan, open(FS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)  # catatan sumber ditulis lebih dulu
        shutil.copy2(berkas, tujuan)
    finally:
        kunci.close()
    print('DISERAHKAN #%d %s <- %s | %s' % (r['id'], os.path.basename(tujuan), os.path.basename(berkas), url))
    return tujuan


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit('Pakai: python -I alat_agen/serahkan.py <id_permintaan> <berkas> <url_sumber> [cara akses]')
    serahkan(sys.argv[1], sys.argv[2], sys.argv[3], ' '.join(sys.argv[4:]))
