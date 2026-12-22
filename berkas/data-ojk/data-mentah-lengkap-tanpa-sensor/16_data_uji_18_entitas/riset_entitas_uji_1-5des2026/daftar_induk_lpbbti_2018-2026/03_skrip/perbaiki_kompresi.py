# Unduh ulang halaman arsip yang tersimpan terkompresi (gzip/zstd/br) dengan curl --compressed, lalu ekstrak ulang teks.
import sys,os,re,json,subprocess,gzip,hashlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from arsip_situs_fn import teks
SP=sys.argv[1]; AS=os.path.join(SP,'arsip_situs'); SH=os.path.join(SP,'sumber_halaman')
def unduh(url):
    u=re.sub(r'/web/(\d+)/',r'/web/\1id_/',url,1)
    r=subprocess.run(['curl','-s','-L','--compressed','--max-time','90','-A','Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131',u],capture_output=True)
    return r.stdout
def rusak(t):
    if not t: return True
    huruf=sum(ch.isalpha() or ch.isspace() for ch in t[:4000]); return huruf/max(1,len(t[:4000]))<0.75
# 1) arsip halaman depan
lp=os.path.join(AS,'_log_arsip_situs.json'); log=json.load(open(lp,encoding='utf-8')); nA=0
for e in log:
    if not e.get('berkas_html'): continue
    hp=os.path.join(AS,e['berkas_html']); b=open(hp,'rb').read()
    if b[:2]==b'\x1f\x8b' or b[:4]==b'\x28\xb5\x2f\xfd' or rusak(teks(b)):
        nb=None
        if b[:2]==b'\x1f\x8b':
            try: nb=gzip.decompress(b)
            except Exception: nb=None
        if nb is None: nb=unduh(e['snapshot'])
        if nb and not rusak(teks(nb)):
            open(hp,'wb').write(nb); t=teks(nb); tp=os.path.join(AS,e['berkas_txt'])
            head=open(tp,encoding='utf-8',errors='ignore').read().split('\n\n',1)[0]
            open(tp,'w',encoding='utf-8').write(head+'\n\n'+t)
            e['jumlah_karakter_teks']=len(t); e['sha256_html']=hashlib.sha256(nb).hexdigest(); e['catatan']=(e.get('catatan','')+'; didekompresi ulang').strip('; '); nA+=1
json.dump(log,open(lp,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
# 2) halaman sumber tambahan
nS=0; diperbaiki=set()
for f in sorted(os.listdir(SH)):
    p=os.path.join(SH,f); s=open(p,encoding='utf-8',errors='ignore').read()
    head,_,body=s.partition('\n\n')
    if not rusak(body): continue
    m=re.match(r'Sumber: (\S+)',head)
    if not m: continue
    nb=unduh(m.group(1)); t=teks(nb) if nb else ''
    if t and not rusak(t) and len(t)>=300:
        open(p,'w',encoding='utf-8').write(head+'\n\n'+t); nS+=1; diperbaiki.add(f.split('__')[0])
    else:
        os.remove(p)  # tetap rusak: dibuang agar tidak dipakai
print('halaman depan diperbaiki',nA,'| halaman sumber diperbaiki',nS,'| entitas terdampak',sorted(diperbaiki))
json.dump(sorted(diperbaiki),open(os.path.join(SP,'entitas_sumber_diperbaiki.json'),'w'),indent=0)
