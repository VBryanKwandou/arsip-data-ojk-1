import sys,fitz,json
sys.stdout.reconfigure(encoding='utf-8')
jobs=json.load(open(sys.argv[1],encoding='utf-8'))
for j in jobs:
    d=fitz.open(j['pdf']); hit=None
    order=range(len(d)-1,-1,-1) if j.get('dari_akhir') else range(len(d))
    for pno in order:
        pg=d[pno]; hs=pg.search_for(j['cari'])
        if hs: hit=(pg,hs[0]); break
    if not hit: print('TIDAK KETEMU',j['out'],j['cari']); continue
    pg,h=hit
    if j.get('kotak',True):
        pg.draw_rect(fitz.Rect(max(pg.rect.x0+6,h.x0-6 if j.get('sempit') else pg.rect.x0+6),h.y0-3,min(pg.rect.x1-6,h.x1+6 if j.get('sempit') else pg.rect.x1-6),h.y1+3),color=(0.85,0,0),width=2.2)
    top=max(pg.rect.y0,h.y0-j.get('atas',230)); bot=min(pg.rect.y1,h.y1+j.get('bawah',90))
    pg.get_pixmap(matrix=fitz.Matrix(2.4,2.4),clip=fitz.Rect(pg.rect.x0,top,pg.rect.x1,bot)).save(j['out'])
    print('ok',j['out'].split('/')[-1],'hal',pg.number+1)
