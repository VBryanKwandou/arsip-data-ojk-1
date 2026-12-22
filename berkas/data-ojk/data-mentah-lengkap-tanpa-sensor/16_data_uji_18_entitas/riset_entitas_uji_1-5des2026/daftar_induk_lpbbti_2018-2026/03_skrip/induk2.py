# Ekstraksi tabel Direktori OJK per sel (PyMuPDF find_tables), fallback teks.
import sys,re,os,json,datetime,fitz
sys.stdout.reconfigure(encoding='utf-8')
BULAN={'januari':1,'februari':2,'feb':2,'maret':3,'april':4,'mei':5,'juni':6,'juli':7,'agustus':8,'september':9,'oktober':10,'okt':10,'november':11,'desember':12}
BRE='(januari|februari|feb|maret|april|mei|juni|juli|agustus|september|oktober|okt|november|desember)'
def tgl(s):
    s=s.lower().replace('_',' ')
    m=re.search(r'(\d{1,2})\s+'+BRE+r'\s+(20\d\d)',s)
    if m: return datetime.date(int(m.group(3)),BULAN[m.group(2)],int(m.group(1)))
    m=re.search(BRE+r'\s+(20\d\d)',s)
    if m: return datetime.date(int(m.group(2)),BULAN[m.group(1)],28)
    return None
def norm(n):
    n=(n or '').replace('\n',' ').upper().replace('PT.','PT ').replace(',',' ').replace('.',' ')
    n=re.sub(r'^\s*PT\s+','',n); n=re.sub(r'\bTBK\b','',n)
    n=re.sub(r'[^A-Z0-9& ]',' ',n); return re.sub(r'\s+',' ',n).strip()
KEP=re.compile(r'KEP\s*[-–�]?\s*(\d{1,3})\s*/\s*D\.?\s*0?5\s*/\s*(20\d\d)',re.I)
SDF=re.compile(r'\bS\s*[-–]?\s*\d{1,4}\s*/\s*[A-Z]{2}\.?\d{2}[^\s]*',re.I)
def baris_tabel(doc):
    out=[]
    for pg in doc:
        try: tabs=pg.find_tables().tables
        except Exception: tabs=[]
        for t in tabs:
            for r in t.extract():
                cells=[(c or '').replace('\n',' ').strip() for c in r]
                pt=[c for c in cells if re.match(r'^PT\.?\s',c,re.I)]
                if not pt: continue
                j=' | '.join(cells)
                k=KEP.search(j); s=SDF.search(j)
                web=[c for c in cells if re.search(r'(www\.|https?://|\.co\.id|\.id\b|\.com\b|\.asia\b)',c,re.I) and not c.upper().startswith('PT')]
                d=None
                for c in cells:
                    if tgl(c) and re.search(r'\d{1,2}\s+\w+\s+20\d\d',c): d=tgl(c).isoformat();break
                pti=cells.index(pt[0])
                app=''
                for c in cells:
                    if c and c not in pt and c not in web and not KEP.search(c) and not SDF.search(c) and not re.match(r'^\d+\.?$',c) and not tgl(c) and c.lower() not in ('konvensional','syariah','android','ios','-','android & ios','android dan ios','konvensional dan syariah') and 'android' not in c.lower() and 'konvensional' not in c.lower() and 'syariah'!=c.lower():
                        app=c;break
                jenis='syariah' if re.search(r'\bsyariah\b',' '.join(cells[pti+1:]),re.I) and not re.search('konvensional',' '.join(cells[pti+1:]),re.I) else ('konvensional' if re.search('konvensional',j,re.I) else '')
                out.append({'pt':pt[0],'norm':norm(pt[0]),'aplikasi':app,'situs':web[0] if web else '','kep':f"KEP-{int(k.group(1))}/D.05/{k.group(2)}" if k else '','tanda_terdaftar':s.group(0) if (s and not k) else '','tanggal_izin_daftar':d or '','jenis':jenis})
    return out
PT_RE=re.compile(r'\bPT\.?\s+([A-Z0-9][A-Za-z0-9&\.\'’\-]*(?:\s[A-Za-z0-9&\.\'’\-\(\)]+)*?)(?=\s{2,}|\s*$|\s+KEP|\s+S[-\s]?\d)')
def baris_teks(doc):
    out=[]
    for pg in doc:
        for line in pg.get_text().splitlines():
            for m in PT_RE.finditer(line):
                n=norm(m.group(1))
                if len(n)>=4: out.append({'pt':'PT '+m.group(1),'norm':n,'aplikasi':'','situs':'','kep':'','tanda_terdaftar':'','tanggal_izin_daftar':'','jenis':''})
    return out
dirs=sys.argv[1:-1]; out=sys.argv[-1]; ed=[]
for d in dirs:
    meta={}
    if os.path.exists(os.path.join(d,'daftar_unduhan.json')):
        for u in json.load(open(os.path.join(d,'daftar_unduhan.json'),encoding='utf-8'))['unduhan']: meta[u['berkas']]=u['judul']
    for f in sorted(os.listdir(d)):
        if not f.lower().endswith('.pdf'): continue
        doc=fitz.open(os.path.join(d,f))
        teks=' '.join(pg.get_text() for pg in doc)
        cara='tabel'; rows=baris_tabel(doc)
        if len({r['norm'] for r in rows})<20: cara='teks'; rows=baris_teks(doc)
        else:
            ada={r['norm'] for r in rows}
            tambahan=[r for r in baris_teks(doc) if r['norm'] not in ada and not any(r['norm'] in a or a in r['norm'] for a in ada)]
            for r in tambahan: r['dari_teks']=True
            rows+=tambahan
        hdr=' '.join(re.findall(r'(?i)\bper\s+\d{0,2}\s*[a-z]+\s+20\d\d',teks[:8000]))
        tg=tgl(meta.get(f,'')) or tgl(f) or tgl(hdr)
        if f.startswith('250118') or '250118' in f: tg=datetime.date(2018,1,25)
        uniq={}
        for r in rows:
            if r['norm'] not in uniq or (r['kep'] and not uniq[r['norm']]['kep']): uniq[r['norm']]=r
        ed.append({'berkas':f,'folder':d,'tanggal':tg.isoformat() if tg else None,'cara':cara,'jml':len(uniq),'jml_kep':sum(1 for r in uniq.values() if r['kep']),'jml_terdaftar':sum(1 for r in uniq.values() if r['tanda_terdaftar']),'baris':list(uniq.values()),'teks_kosong':len(teks.strip())<200})
        print(tg, cara, len(uniq), 'kep',ed[-1]['jml_kep'],'tdf',ed[-1]['jml_terdaftar'], f[:80])
json.dump(ed,open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
