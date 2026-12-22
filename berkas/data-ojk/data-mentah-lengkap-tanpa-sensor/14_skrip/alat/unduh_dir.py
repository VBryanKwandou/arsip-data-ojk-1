import sys,re,os,json,urllib.request,urllib.parse,time,hashlib
sys.stdout.reconfigure(encoding='utf-8')
src=sys.argv[1:-1]; out=sys.argv[-1]
rows=[]
for f in src:
    for l in open(f,encoding='utf-8',errors='ignore'):
        p=l.split()
        if len(p)<4: continue
        url,ts,st,mt=p[0],p[1],p[2],p[3]
        if st!='200' or mt!='application/pdf': continue
        u=urllib.parse.unquote(url).lower()
        if 'ikd' in u or 'checklist' in u or 'perkembangan' in u or 'ref=' in u: continue
        if not re.search(r'(terdaftar|berizin|lpmubti)',u): continue
        rows.append((url,ts))
seen={};
for url,ts in rows:
    k=urllib.parse.unquote(url).lower().split('/documents/')[-1]
    if k not in seen: seen[k]=(url,ts)
log=[]
for k,(url,ts) in sorted(seen.items()):
    name=re.sub(r'[^A-Za-z0-9 ._-]','_',urllib.parse.unquote(url).split('/')[-1])[:150]
    if not name.lower().endswith('.pdf'): name+='.pdf'
    dst=os.path.join(out,name)
    ok=False;src_used=None
    for cand in (url, f'https://web.archive.org/web/{ts}id_/{url}'):
        try:
            req=urllib.request.Request(cand,headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131'})
            b=urllib.request.urlopen(req,timeout=90).read()
            if b[:5]==b'%PDF-':
                open(dst,'wb').write(b); ok=True; src_used=cand; break
        except Exception as e: pass
    log.append({'berkas':name,'url_ojk':url,'diambil_dari':src_used,'arsip_wayback':ts,'ok':ok,'sha256':hashlib.sha256(open(dst,'rb').read()).hexdigest() if ok else None})
    print(ok, name, 'LIVE' if src_used==url else 'WAYBACK')
json.dump(log,open(os.path.join(out,'_log_unduhan.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
