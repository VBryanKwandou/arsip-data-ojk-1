# Audit kutipan isian agen terhadap berkas sumber, gabungkan dengan fakta entitas uji, tambah isian dari Direktori/aturan.
import sys,os,json,glob,csv,re,collections,unicodedata
sys.stdout.reconfigure(encoding='utf-8')
SP,ENT,out=sys.argv[1],sys.argv[2],sys.argv[3]
DS=os.path.join(SP,'dataset_90_30'); SH=os.path.join(SP,'sumber_halaman')
rows={r['kode']:r for r in csv.DictReader(open(os.path.join(DS,'dataset_90_sukses_30_gagal.csv'),encoding='utf-8-sig'))}
ISI14=['deskripsi_singkat','segmen','calon_pelanggan_awal','produk','layanan','saluran','wilayah','jenis_pendanaan','pendapatan','biaya','tenor_dan_plafon','rencana_gagal_bayar','rencana_data','rencana_sdm']
def nz(s): s=unicodedata.normalize('NFKC',s or ''); s=s.replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"'); return re.sub(r'\s+',' ',s).strip().lower()
cache={}
def teks_berkas(kode,b):
    for p in (os.path.join(SH,b),os.path.join(DS,'entitas',b),os.path.join(DS,b)):
        if os.path.isfile(p):
            if p not in cache: cache[p]=nz(open(p,encoding='utf-8',errors='ignore').read())
            return cache[p]
    for p in glob.glob(os.path.join(SH,kode+'__*'))+glob.glob(os.path.join(DS,'entitas',kode+'_*')):
        if os.path.basename(p)==os.path.basename(b or ''): return nz(open(p,encoding='utf-8').read())
    return None
hasil={}; audit=collections.Counter(); tolak=[]
for f in sorted(glob.glob(os.path.join(SP,'isian_profil','isian_*.json'))):
    d=json.load(open(f,encoding='utf-8'))
    for e in d['entitas']:
        k=e['kode']; ok={}
        for isian,v in (e.get('fakta') or {}).items():
            if isian not in ISI14 or not isinstance(v,dict): continue
            b=os.path.basename(v.get('berkas') or ''); q=nz(v.get('kutipan'))
            if not b.startswith(k): audit['berkas_bukan_milik_entitas']+=1; tolak.append((k,isian,'berkas bukan milik entitas',b)); continue
            t=teks_berkas(k,b)
            if t is None: audit['berkas_tidak_ada']+=1; tolak.append((k,isian,'berkas tidak ada',b)); continue
            if len(q)<15 or q not in t:
                # toleransi: semua potongan kutipan yang dipisah '...' harus ada
                parts=[p.strip() for p in re.split(r'\.\.\.|…',q) if len(p.strip())>=15]
                if not parts or not all(p in t for p in parts): audit['kutipan_tidak_ditemukan']+=1; tolak.append((k,isian,'kutipan tidak ditemukan persis',v.get('kutipan','')[:80])); continue
            audit['lolos']+=1
            ok[isian]={'isi':v.get('isi',''),'kutipan':v.get('kutipan',''),'url':v.get('url',''),'berkas':'sumber_halaman/'+b if os.path.isfile(os.path.join(SH,b)) else 'entitas/'+b,'asal':'arsip situs Wayback (diaudit otomatis: kutipan ada persis di berkas)'}
        h=hasil.setdefault(k,{'fakta':{},'catatan':''})
        h['fakta'].update(ok)
        if e.get('catatan'): h['catatan']=(h['catatan']+' | ' if h['catatan'] else '')+os.path.basename(f)[7:-5]+': '+e['catatan']
# fakta entitas uji (riset 1-5 Des 2026)
uji={}
for f in sorted(glob.glob(os.path.join(ENT,'fakta_*.json'))):
    try: d=json.load(open(f,encoding='utf-8'))
    except Exception: continue
    for e in (d.get('entitas') or []):
        if not isinstance(e,dict) or not e.get('merek'): continue
        for isian,v in (e.get('fakta') or {}).items():
            if isian in ISI14 and isinstance(v,dict) and v.get('isi') and v.get('kutipan'):
                uji.setdefault(e['merek'].lower(),{})[isian]={'isi':v['isi'],'kutipan':v['kutipan'],'url':v.get('url',''),'berkas':v.get('sumber_berkas') or os.path.basename(f),'asal':'riset entitas uji 1-5 Des 2026 ('+os.path.basename(f)+')'}
g=json.load(open(os.path.join(ENT,'fakta_gabungan.json'),encoding='utf-8'))
for e in g['entitas']:
    for isian,v in e['fakta'].items():
        if isian in ISI14 and v.get('isi'):
            uji.setdefault(e['merek'].lower(),{})[isian]={'isi':v['isi'],'kutipan':v.get('kutipan',''),'url':v.get('url',''),'berkas':v.get('sumber_berkas','fakta_gabungan.json'),'asal':'riset entitas uji 1-5 Des 2026 (fakta_gabungan.json)'}
ALIAS={'restock':'restock.id','danarupiah':'','duha syariah':'duha syariah'}
for k,r in rows.items():
    if r['entitas_uji_naskah']=='ya':
        m=(r['aplikasi'] or '').lower(); cand=[x for x in uji if x==m or x.replace('.id','')==m.replace('.id','') or m.startswith(x) or x.startswith(m)]
        if not cand:
            for x in uji:
                if x.split()[0] in (r['nama_pt'].lower()+' '+m): cand=[x];break
        if cand: hasil[k]={'fakta':uji[cand[0]],'catatan':'isian dari riset entitas uji ('+cand[0]+')'}
        else: print('ENTITAS UJI TANPA FAKTA',k,r['nama_pt'],m)
# isian dari Direktori dan aturan
for k,r in rows.items():
    h=hasil.setdefault(k,{'fakta':{},'catatan':'belum diisi agen'})
    if r['kep_izin_usaha']:
        h['fakta']['badan_hukum']={'isi':f"{r['nama_pt']}, izin usaha {r['kep_izin_usaha']} tanggal {r['tanggal_izin_usaha']}",'kutipan':'','url':'','berkas':'Direktori OJK (lihat kolom berkas_terakhir di daftar induk)','asal':'Direktori OJK'}
        h['fakta']['tanggal_izin_usaha']={'isi':r['tanggal_izin_usaha'],'kutipan':'','url':'','berkas':'Direktori OJK','asal':'Direktori OJK'}
        h['fakta']['modal_disetor']={'isi':'Paling sedikit Rp2,5 miliar saat mengajukan izin (syarat Pasal 4 ayat 3 POJK 77/POJK.01/2016; izin terbit sebelum POJK 10/POJK.05/2022). Angka modal aktual tidak tercantum di Direktori.','kutipan':'Penyelenggara wajib memiliki modal disetor ... paling sedikit Rp2.500.000.000,00 (dua miliar lima ratus juta rupiah) pada saat mengajukan permohonan perizinan.','url':'','berkas':'data-ojk/aturan-ojk-2015-2026/_ringkasan_dan_FAQ/01_POJK_77_POJK.01_2016_salinan_resmi.pdf','asal':'syarat aturan, bukan angka laporan keuangan'}
    else:
        h['fakta']['badan_hukum']={'isi':f"{r['nama_pt']}, tanda terdaftar {r['tanda_terdaftar']} tanggal {r['tanggal_terdaftar']}".strip(),'kutipan':'','url':'','berkas':'Direktori OJK','asal':'Direktori OJK'}
        h['fakta']['modal_disetor']={'isi':'Paling sedikit Rp1 miliar saat pendaftaran (syarat Pasal 4 ayat 1 POJK 77/POJK.01/2016). Angka modal aktual tidak tercantum di Direktori.','kutipan':'Penyelenggara berbentuk badan hukum perseroan terbatas wajib memiliki modal disetor paling sedikit Rp1.000.000.000,00 (satu miliar rupiah) pada saat pendaftaran.','url':'','berkas':'data-ojk/aturan-ojk-2015-2026/_ringkasan_dan_FAQ/01_POJK_77_POJK.01_2016_salinan_resmi.pdf','asal':'syarat aturan, bukan angka laporan keuangan'}
ALL=ISI14+['badan_hukum','modal_disetor']
os.makedirs(out,exist_ok=True)
ent=[]; flat=[]
for k in sorted(rows,key=lambda x:(x[0]!='S',x)):
    r=rows[k]; h=hasil[k]; kos=[i for i in ISI14 if i not in h['fakta']]
    ent.append({'kode':k,'label':r['label'],'nama_pt':r['nama_pt'],'aplikasi':r['aplikasi'],'situs':r['situs'],'fakta':h['fakta'],'masih_kosong':kos,'catatan':h.get('catatan','')})
    fr={'kode':k,'label':r['label'],'nama_pt':r['nama_pt'],'aplikasi':r['aplikasi'],'terisi_dari_14':14-len(kos)}
    for i in ALL: fr[i]=h['fakta'].get(i,{}).get('isi','')
    for i in ISI14: fr['sumber_'+i]=h['fakta'].get(i,{}).get('url','')
    flat.append(fr)
json.dump({'disusun':'2026-12-06','keterangan':'Isian profil 120 entitas (90 sukses, 30 gagal). Isian dari arsip situs lolos audit otomatis: kutipan ada persis di berkas sumber.','entitas':ent},open(os.path.join(out,'isian_profil_120.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
with open(os.path.join(out,'isian_profil_120.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(flat[0])); w.writeheader(); w.writerows(flat)
with open(os.path.join(out,'audit_kutipan_ditolak.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['kode','isian','alasan','petunjuk']); w.writerows(tolak)
c=collections.Counter(); 
for x in flat: c[(x['label'],min(14,x['terisi_dari_14'])//5)]+=1
print('audit',dict(audit))
for lab in ('sukses','gagal'):
    xs=[x for x in flat if x['label']==lab]; print(lab,len(xs),'rerata isian',round(sum(x['terisi_dari_14'] for x in xs)/len(xs),1),'>=7 isian:',sum(1 for x in xs if x['terisi_dari_14']>=7),'0 isian:',sum(1 for x in xs if x['terisi_dari_14']==0))
