import sys,json,difflib,collections,csv
sys.stdout.reconfigure(encoding='utf-8')
ed=json.load(open(sys.argv[1],encoding='utf-8')); out=sys.argv[2]
ed=[e for e in ed if e['tanggal'] and e['jml']>=20]
byd={}
for e in ed:
    if e['tanggal'] not in byd or (e['jml_kep'],e['jml'])>(byd[e['tanggal']]['jml_kep'],byd[e['tanggal']]['jml']): byd[e['tanggal']]=e
ed=[byd[k] for k in sorted(byd)]
co=collections.defaultdict(set)
for i,e in enumerate(ed):
    for r in e['baris']: co[r['norm']].add(i)
freq={n:len(v) for n,v in co.items()}
canon=[];kanon={}
for n in sorted(freq,key=lambda n:(-freq[n],n)):
    best=None
    for c in canon:
        if co[n]&co[c]: continue
        r=difflib.SequenceMatcher(None,n,c).ratio()
        pre=(n.startswith(c+' ') or c.startswith(n+' ')) and min(len(n.split()),len(c.split()))>=2
        if r>=0.88 or pre:
            best=c;break
    if best is None: canon.append(n); best=n
    kanon[n]=best
import re
def kunci(r):
    ks=[]
    if r.get('kep'): ks.append(r['kep'])
    t=r.get('tanda_terdaftar') or ''
    m=re.search(r'S\s*-?\s*(\d{1,4})\s*/\s*NB\.?\s*(\d{3})[./](20\d\d)',t,re.I)
    if m: ks.append(f"S-{m.group(1)}/NB.{m.group(2)}/{m.group(3)}")
    return ks
# gabung kanon yang berbagi nomor tanda terdaftar / KEP, selama tidak muncul bersamaan dalam satu edisi
par={c:c for c in set(kanon.values())}
def cari(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
occ=collections.defaultdict(set)
for c in par:
    for n,cc in kanon.items():
        if cc==c: occ[c]|=co[n]
pemilik=collections.defaultdict(set)
for e in ed:
    for r in e['baris']:
        for k in kunci(r): pemilik[k].add(kanon[r['norm']])
for k,cs in pemilik.items():
    cs=sorted(cs)
    for a in cs[1:]:
        ra,rb=cari(cs[0]),cari(a)
        if ra==rb: continue
        if occ[ra]&occ[rb]: continue
        if len(occ[ra])<len(occ[rb]): ra,rb=rb,ra
        par[rb]=ra; occ[ra]|=occ[rb]
for n in kanon: kanon[n]=cari(kanon[n])
akhir=ed[-1]; A=len(ed)-1
kep_akhir={}
for r in akhir['baris']:
    if r['kep']: kep_akhir[r['kep']]=r
rec={}
for i,e in enumerate(ed):
    for r in e['baris']:
        c=kanon[r['norm']]; x=rec.setdefault(c,{'idx':set(),'var':collections.Counter(),'kep':collections.Counter(),'tdf':collections.Counter(),'app':'','situs':'','tgl':collections.Counter(),'tgld':collections.Counter(),'jenis':''})
        x['idx'].add(i); x['var'][r['pt']]+=1
        if r['kep']: x['kep'][r['kep']]+=1
        if r['tanda_terdaftar']: x['tdf'][r['tanda_terdaftar']]+=1
        if r['aplikasi'] and r['aplikasi'].upper()!='LPBBTI': x['app']=r['aplikasi']
        x['last_pt']=r['pt']
        if r['situs']: x['situs']=r['situs']
        if r['kep'] and r['tanggal_izin_daftar']: x['tgl'][r['tanggal_izin_daftar']]+=1
        if r['jenis']: x['jenis']=r['jenis']
        if r['tanda_terdaftar'] and r['tanggal_izin_daftar']: x['tgld'][r['tanggal_izin_daftar']]+=1
rows=[]
for c,x in rec.items():
    f=min(x['idx']); l=max(x['idx'])
    kep=x['kep'].most_common(1)[0][0] if x['kep'] else ''
    if l==A: st='berizin'; baru=''
    elif kep and kep in kep_akhir: st='berizin, ganti nama'; baru=kep_akhir[kep]['pt']
    else: st='keluar'; baru=''
    jalur='izin usaha (KEP)' if kep else ('hanya tanda terdaftar' if x['tdf'] or ed[l]['tanggal']<'2021-11-01' else 'tidak terbaca')
    rows.append({'nama_pt':x['last_pt'],'aplikasi_terakhir':x['app'],'situs_terakhir':x['situs'],'kep_izin_usaha':kep,'tanggal_izin_usaha':(x['tgl'].most_common(1)[0][0] if x['tgl'] else ''),'tanda_terdaftar':(x['tdf'].most_common(1)[0][0] if x['tdf'] else ''),'tanggal_terdaftar':(x['tgld'].most_common(1)[0][0] if x['tgld'] else ''),'jenis':x['jenis'],'jalur':jalur,'pertama_tercatat':ed[f]['tanggal'],'terakhir_tercatat':ed[l]['tanggal'],'tidak_ada_lagi_per':(ed[l+1]['tanggal'] if l<A else ''),'jumlah_edisi_tercatat':len(x['idx']),'status_per_'+akhir['tanggal']:st,'nama_baru_bila_ganti':baru,'varian_nama':'; '.join(sorted(x['var'])),'berkas_terakhir':ed[l]['berkas']})
k='status_per_'+akhir['tanggal']
rows.sort(key=lambda r:({'berizin':0,'berizin, ganti nama':1,'keluar':2}[r[k]],r['terakhir_tercatat'],r['nama_pt']))
with open(out,'w',newline='',encoding='utf-8-sig') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump([{'tanggal':e['tanggal'],'berkas':e['berkas'],'jumlah':e['jml'],'dengan_kep':e['jml_kep'],'tanda_terdaftar':e['jml_terdaftar'],'cara':e['cara']} for e in ed],open(out.replace('.csv','_edisi.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
C=collections.Counter(r[k] for r in rows)
print('edisi',len(ed),ed[0]['tanggal'],'..',akhir['tanggal'],'| entitas unik',len(rows),dict(C))
print('keluar per jalur',collections.Counter(r['jalur'] for r in rows if r[k]=='keluar'))
for e in ed: print(' ',e['tanggal'],e['jml'],'kep',e['jml_kep'],e['cara'],e['berkas'][:60])
