# Ekstrak seluruh pasal batang tubuh POJK dari PDF salinan resmi JDIH OJK menjadi CSV/JSON/XLSX.
# Kolom: bab, judul_bab, bagian, paragraf, pasal, jumlah_ayat, isi. Footer "https://jdih.ojk.go.id/" dan
# blok penutup (Salinan ini sesuai dengan aslinya ... tanda tangan) dibuang dari isi pasal.
# Pakai: python -I pojk_pasal.py <pdf> <awalan_keluaran>
import sys, re, csv, json, fitz
sys.stdout.reconfigure(encoding='utf-8')
pdf, out = sys.argv[1], sys.argv[2]
d = fitz.open(pdf); txt = '\n'.join(p.get_text() for p in d); hal = len(d); d.close()
cut = re.search(r'\n\s*PENJELASAN\s*\n\s*ATAS\s*\n', txt)
batang = txt[:cut.start()] if cut else txt
lines = [l.rstrip() for l in batang.split('\n')]

def judul_berikut(i):
    j = i + 1
    while j < len(lines) and (not lines[j].strip() or 'jdih.ojk.go.id' in lines[j]):
        j += 1
    return (lines[j].strip() if j < len(lines) else ''), j

bab = judul_bab = bagian = paragraf = ''
rows, cur, i = [], None, 0
while i < len(lines):
    l = lines[i].strip()
    if 'jdih.ojk.go.id' in l:
        i += 1; continue
    if l.startswith('Salinan ini sesuai dengan aslinya'):
        break
    m = re.fullmatch(r'BAB\s+([IVXLC]+)', l)
    if m:
        bab = m.group(1); judul_bab, j = judul_berikut(i); bagian = paragraf = ''; i = j + 1; continue
    if re.fullmatch(r'Bagian\s+Ke\w+', l):
        jd, j = judul_berikut(i); bagian = l + ' ' + jd; paragraf = ''; i = j + 1; continue
    if re.fullmatch(r'Paragraf\s+\d+', l):
        jd, j = judul_berikut(i); paragraf = l + ' ' + jd; i = j + 1; continue
    m = re.fullmatch(r'Pasal\s+(\d+[A-Z]?)', l)
    if m:
        if cur: rows.append(cur)
        cur = {'bab': bab, 'judul_bab': judul_bab, 'bagian': bagian, 'paragraf': paragraf, 'pasal': m.group(1), 'isi': ''}
        i += 1; continue
    if cur and l and not re.fullmatch(r'-\s*\d+\s*-', l) and not re.fullmatch(r'\d+', l):
        cur['isi'] += l + ' '
    i += 1
if cur: rows.append(cur)
seen, uniq = set(), []
for r in rows:
    if r['pasal'] in seen: continue
    seen.add(r['pasal']); r['isi'] = re.sub(r'\s+', ' ', r['isi']).strip()
    r['jumlah_ayat'] = len(re.findall(r'(?:^|\s)\((\d+)\)\s', ' ' + r['isi'])) or ''
    uniq.append(r)
KOL = ['bab', 'judul_bab', 'bagian', 'paragraf', 'pasal', 'jumlah_ayat', 'isi']
with open(out + '.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=KOL); w.writeheader(); w.writerows([{k: r[k] for k in KOL} for r in uniq])
json.dump({'sumber_pdf': pdf.replace('\\', '/').split('/data-ojk/')[-1], 'halaman_pdf': hal, 'jumlah_pasal': len(uniq),
           'pasal': [{k: r[k] for k in KOL} for r in uniq]}, open(out + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
import openpyxl
from openpyxl.styles import Font, Alignment
wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'POJK 40-2024'
ws.append(KOL)
for c in ws[1]: c.font = Font(bold=True)
for r in uniq: ws.append([r[k] if k != 'isi' else r[k][:32000] for k in KOL])
for col, wd in zip('ABCDEFG', (6, 30, 30, 30, 7, 8, 120)): ws.column_dimensions[col].width = wd
for row in ws.iter_rows(min_row=2):
    row[6].alignment = Alignment(wrap_text=True, vertical='top')
ws.freeze_panes = 'A2'
wb.save(out + '.xlsx')
print('pasal', len(uniq), 'bab', len({r['bab'] for r in uniq}), 'terakhir', uniq[-1]['pasal'] if uniq else '',
      'sisa_jdih', sum('jdih' in r['isi'].lower() for r in uniq), 'sisa_salinan', sum('Salinan ini sesuai' in r['isi'] for r in uniq),
      'sisa_judul_bagian', sum(bool(re.search(r'Bagian Ke\w+ \w', r['isi'])) for r in uniq))
