# Coba ulang situs yang gagal lewat CDX (snapshot 200 text/html terdekat dengan masa tercatat).
import sys,csv,json,os,re,urllib.request,urllib.parse,hashlib,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from arsip_situs_fn import teks
src,out=sys.argv[1],sys.argv[2]
rows={r['nama_pt']:r for r in csv.DictReader(open(src,encoding='utf-8-sig'))}
lp=os.path.join(out,'_log_arsip_situs.json'); log=json.load(open(lp,encoding='utf-8'))
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131'}
get=lambda u,t=90: urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t).read()
for ent in log:
    if ent['snapshot'] or not ent['situs']: continue
    r=rows[ent['nama_pt']]; dom=re.sub(r'^https?://','',ent['situs']).strip('/').split('/')[0]
    ts=(r['terakhir_tercatat'] or '2021-01-01').replace('-','')
    try:
        c=get(f'http://web.archive.org/cdx/search/cdx?url={urllib.parse.quote(dom)}&filter=statuscode:200&filter=mimetype:text/html&output=json&limit=200&fl=timestamp,original').decode()
        arr=json.loads(c)[1:] if c.strip() else []
        if not arr: print('X',dom); continue
        arr.sort(key=lambda x:abs(int(x[0][:8])-int(ts)))
        sts,ourl=arr[0]
        b=get(f'https://web.archive.org/web/{sts}id_/{ourl}')
        slug=re.sub(r'[^a-z0-9]+','_',r['nama_pt'].lower()).strip('_')[:60]
        open(os.path.join(out,slug+'.html'),'wb').write(b); t=teks(b)
        open(os.path.join(out,slug+'.txt'),'w',encoding='utf-8').write(f"Sumber: https://web.archive.org/web/{sts}/{ourl}\nPenyelenggara: {r['nama_pt']}\nStatus OJK per Agustus 2026: {r['status_per_2026-08-28']}\nTercatat di Direktori OJK: {r['pertama_tercatat']} s.d. {r['terakhir_tercatat']}\n\n"+t)
        ent.update(snapshot=f'https://web.archive.org/web/{sts}/{ourl}',berkas_html=slug+'.html',berkas_txt=slug+'.txt',jumlah_karakter_teks=len(t),sha256_html=hashlib.sha256(b).hexdigest(),catatan='diambil lewat CDX')
        print('OK',sts,dom,len(t))
    except Exception as e: print('ERR',dom,type(e).__name__)
    json.dump(log,open(lp,'w',encoding='utf-8'),ensure_ascii=False,indent=1); time.sleep(1)
print('berhasil total',sum(1 for x in log if x['snapshot']),'dari',len(log))
