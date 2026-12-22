# Ambil snapshot Wayback situs tiap penyelenggara pada masa masih tercatat di Direktori OJK.
import sys,csv,json,os,re,urllib.request,urllib.parse,hashlib,html,time
sys.stdout.reconfigure(encoding='utf-8')
src,out=sys.argv[1],sys.argv[2]
rows=list(csv.DictReader(open(src,encoding='utf-8-sig')))
k=[c for c in rows[0] if c.startswith('status_per')][0]
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131'}
def get(u,t=60):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t).read()
def teks(b):
    s=b.decode('utf-8','ignore')
    s=re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>',' ',s)
    s=re.sub(r'(?s)<!--.*?-->',' ',s); s=re.sub(r'(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>','\n',s)
    s=html.unescape(re.sub(r'<[^>]+>',' ',s)); s=re.sub(r'[ \t\r\f\v]+',' ',s)
    return '\n'.join(l.strip() for l in s.split('\n') if len(l.strip())>2)
log=[]
for r in rows:
    situs=(r['situs_terakhir'] or '').strip().replace(' ','')
    slug=re.sub(r'[^a-z0-9]+','_',r['nama_pt'].lower()).strip('_')[:60]
    ent={'nama_pt':r['nama_pt'],'status':r[k],'situs':situs,'snapshot':None,'berkas_html':None,'berkas_txt':None,'jumlah_karakter_teks':0,'catatan':''}
    if not situs:
        ent['catatan']='situs tidak tercantum di Direktori'; log.append(ent); continue
    dom=re.sub(r'^https?://','',situs).strip('/').split('/')[0]
    ts=(r['terakhir_tercatat'] or '2021-01-01').replace('-','')
    try:
        a=json.loads(get('http://archive.org/wayback/available?url='+urllib.parse.quote(dom)+'&timestamp='+ts))
        snap=a.get('archived_snapshots',{}).get('closest')
        if not snap or not snap.get('available'):
            ent['catatan']='tidak ada arsip Wayback'; log.append(ent); print('X',dom); continue
        sts=snap['timestamp']; ourl=re.sub(r'^https?://web\.archive\.org/web/\d+/','',snap['url'])
        b=get(f'https://web.archive.org/web/{sts}id_/{ourl}',90)
        h=os.path.join(out,slug+'.html'); open(h,'wb').write(b)
        t=teks(b); tf=os.path.join(out,slug+'.txt')
        open(tf,'w',encoding='utf-8').write(f"Sumber: https://web.archive.org/web/{sts}/{ourl}\nPenyelenggara: {r['nama_pt']}\nStatus OJK per Agustus 2026: {r[k]}\nTercatat di Direktori OJK: {r['pertama_tercatat']} s.d. {r['terakhir_tercatat']}\n\n"+t)
        ent.update(snapshot=f'https://web.archive.org/web/{sts}/{ourl}',berkas_html=os.path.basename(h),berkas_txt=os.path.basename(tf),jumlah_karakter_teks=len(t),sha256_html=hashlib.sha256(b).hexdigest())
        print('OK',sts,dom,len(t))
    except Exception as e:
        ent['catatan']='gagal diambil: '+type(e).__name__; print('ERR',dom,type(e).__name__)
    log.append(ent); time.sleep(1)
    json.dump(log,open(os.path.join(out,'_log_arsip_situs.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
json.dump(log,open(os.path.join(out,'_log_arsip_situs.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('selesai',sum(1 for x in log if x['snapshot']),'dari',len(log))
