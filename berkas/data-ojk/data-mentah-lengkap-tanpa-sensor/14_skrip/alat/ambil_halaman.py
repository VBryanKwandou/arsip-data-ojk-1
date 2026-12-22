# Ambil halaman profil (tentang, FAQ, biaya, syarat, privasi, produk) dari Wayback untuk tiap entitas dataset.
import sys,csv,json,os,re,urllib.request,urllib.parse,html,time,concurrent.futures as cf
sys.stdout.reconfigure(encoding='utf-8')
ds,out=sys.argv[1],sys.argv[2]
rows=list(csv.DictReader(open(ds,encoding='utf-8-sig')))
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131'}
def get(u,t=60): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t).read()
def teks(b):
    s=b.decode('utf-8','ignore')
    s=re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>',' ',s); s=re.sub(r'(?s)<!--.*?-->',' ',s)
    s=re.sub(r'(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>|</tr>','\n',s); s=html.unescape(re.sub(r'<[^>]+>',' ',s)); s=re.sub(r'[ \t\r\f\v]+',' ',s)
    return '\n'.join(l.strip() for l in s.split('\n') if len(l.strip())>2)
KUNCI=['tentang','about','faq','tanya','biaya','fee','syarat','ketentuan','terms','privasi','privacy','kebijakan','produk','product','layanan','service','cara','how','pinjam','loan','borrow','lender','pendana','investasi','karir','career','tim','team','kontak','contact','riplay','risiko','laporan','report']
def kerja(r):
    kode=r['kode']; dom=re.sub(r'^https?://','',r['situs'] or '').strip('/').split('/')[0].replace(' ','')
    if not dom: return kode,0,'tanpa situs'
    ts=int((r['terakhir_tercatat'] or '2026-08-28').replace('-',''))
    try:
        c=get(f'http://web.archive.org/cdx/search/cdx?url={urllib.parse.quote(dom)}/*&filter=statuscode:200&filter=mimetype:text/html&collapse=urlkey&output=json&limit=3000&fl=timestamp,original',120).decode()
        arr=json.loads(c)[1:] if c.strip() else []
    except Exception as e: return kode,0,'cdx gagal '+type(e).__name__
    cand=[]
    for t_,u in arr:
        path=urllib.parse.urlparse(u).path.lower()
        if re.search(r'\.(js|css|png|jpg|svg|ico|xml|json|txt|pdf)$',path) or '?' in u or len(path)>80: continue
        sk=sum(k in path for k in KUNCI)
        if sk==0: continue
        cand.append((-sk,abs(int(t_[:8])-ts),len(path),t_,u))
    cand.sort(); pilih=[];seen=set()
    for x in cand:
        p=re.sub(r'/(id|en)(/|$)','/',urllib.parse.urlparse(x[4]).path.lower().rstrip('/'))
        if p in seen: continue
        seen.add(p); pilih.append(x)
        if len(pilih)>=6: break
    n=0
    for _,_,_,t_,u in pilih:
        try:
            b=get(f'https://web.archive.org/web/{t_}id_/{u}',90); tx=teks(b)
            if len(tx)<300: continue
            slug=re.sub(r'[^a-z0-9]+','_',urllib.parse.urlparse(u).path.lower()).strip('_')[:50] or 'beranda'
            open(os.path.join(out,f'{kode}__{slug}.txt'),'w',encoding='utf-8').write(f'Sumber: https://web.archive.org/web/{t_}/{u}\nEntitas: {kode} {r["nama_pt"]}\n\n'+tx); n+=1
        except Exception: pass
        time.sleep(0.5)
    return kode,n,f'{len(arr)} url di arsip'
with cf.ThreadPoolExecutor(4) as ex:
    for kode,n,cat in ex.map(kerja,rows): print(kode,n,cat,flush=True)
