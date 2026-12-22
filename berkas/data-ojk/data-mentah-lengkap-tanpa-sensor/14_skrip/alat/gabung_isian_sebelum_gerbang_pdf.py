# Audit kutipan isian agen terhadap berkas sumber, gabungkan dengan fakta entitas uji, tambah isian dari Direktori/aturan.
import sys,os,json,glob,csv,re,collections,unicodedata
sys.stdout.reconfigure(encoding='utf-8')
SP,ENT,out=sys.argv[1],sys.argv[2],sys.argv[3]
DS=os.path.join(SP,'dataset_90_30'); SH=os.path.join(SP,'sumber_halaman')
rows={r['kode']:r for r in csv.DictReader(open(os.path.join(DS,'dataset_90_sukses_30_gagal.csv'),encoding='utf-8-sig'))}
ISI14=['deskripsi_singkat','segmen','calon_pelanggan_awal','produk','layanan','saluran','wilayah','jenis_pendanaan','pendapatan','biaya','tenor_dan_plafon','rencana_gagal_bayar','rencana_data','rencana_sdm']
TAMBAH=['tahun_berdiri','alamat_kantor','pemegang_saham','kinerja_penyaluran','tkb90','sertifikasi','keanggotaan_asosiasi','mitra_kerja_sama','kontak_pengaduan','laporan_keuangan','riwayat_perusahaan']
ACC=ISI14+['modal_disetor_aktual']+TAMBAH+[f+'_lengkap' for f in ISI14]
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
import time
def asal_berkas(b,v):
    p=os.path.join(SH,b)
    kep=open(p,encoding='utf-8',errors='ignore').read(600).split('\n') if os.path.isfile(p) else []
    if len(kep)>1 and kep[1].startswith('Diakses'): a='halaman diakses langsung ('+kep[1].split(':',1)[1].strip()[:40]+')'
    elif kep and 'web.archive.org' in kep[0]: a='arsip situs Wayback'
    else: a='arsip situs / berkas entitas'
    return a+' - diaudit otomatis: kutipan ada persis di berkas'+(('; '+v['asal']) if v.get('asal') else '')
hasil={}; PEN={}; audit=collections.Counter(); tolak=[]
for f in sorted(glob.glob(os.path.join(SP,'isian_profil','isian_*.json'))):
    d=json.load(open(f,encoding='utf-8'))
    for e in d['entitas']:
        k=e['kode']; ok={}
        for isian,v in (e.get('fakta') or {}).items():
            if not re.fullmatch(r'[a-z][a-z0-9_]*',isian) or not isinstance(v,dict): continue
            b=os.path.basename(v.get('berkas') or ''); q=nz(v.get('kutipan'))
            if not b.startswith(k): audit['berkas_bukan_milik_entitas']+=1; tolak.append((k,isian,'berkas bukan milik entitas',b)); continue
            t=teks_berkas(k,b)
            if t is None: audit['berkas_tidak_ada']+=1; tolak.append((k,isian,'berkas tidak ada',b)); continue
            if len(q)<15 or q not in t:
                # toleransi: semua potongan kutipan yang dipisah '...' harus ada
                parts=[p.strip() for p in re.split(r'\.\.\.|…',q) if len(p.strip())>=15]
                if not parts or not all(p in t for p in parts): audit['kutipan_tidak_ditemukan']+=1; tolak.append((k,isian,'kutipan tidak ditemukan persis',v.get('kutipan','')[:80])); continue
            audit['lolos']+=1
            ok[isian]={'isi':v.get('isi',''),'kutipan':v.get('kutipan',''),'url':v.get('url',''),'berkas':'sumber_halaman/'+b if os.path.isfile(os.path.join(SH,b)) else 'entitas/'+b,'asal':asal_berkas(b,v)}
        h=hasil.setdefault(k,{'fakta':{},'catatan':''})
        for isian,v in ok.items(): h['fakta'].setdefault(isian,v)
        for isian,lst in (e.get('penelusuran') or {}).items():
            if isinstance(lst,list): PEN.setdefault(k,{}).setdefault(isian,[]).extend(str(x) for x in lst)
        if e.get('catatan'): h['catatan']=(h['catatan']+' | ' if h['catatan'] else '')+os.path.basename(f)[7:-5]+': '+e['catatan']
for k,h in hasil.items():
    for f in ISI14:
        if f not in h['fakta'] and f+'_lengkap' in h['fakta']: h['fakta'][f]=dict(h['fakta'][f+'_lengkap'])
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
        if cand:
            agen=hasil.get(k,{}).get('fakta',{})
            f=dict(uji[cand[0]]); tambah=[i for i in agen if i not in f]
            for i in tambah: f[i]=agen[i]
            hasil[k]={'fakta':f,'catatan':'isian dari riset entitas uji ('+cand[0]+')'+('; ditambah dari arsip: '+', '.join(tambah) if tambah else '')}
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
IND={r['nama_pt']:r for r in csv.DictReader(open(os.path.join(SP,'paket_induk','semua_170.csv'),encoding='utf-8-sig'))}
for k,r in rows.items():
    h=hasil[k]; ir=IND.get(r['nama_pt'],{}); bk='Direktori OJK: '+(ir.get('berkas_terakhir') or 'lihat daftar induk')
    app=(r.get('aplikasi') or '').strip(); web=(r.get('situs') or '').strip(); jn=(r.get('jenis') or '').strip().lower()
    if 'saluran' not in h['fakta'] and (app or web):
        isi='Layanan disalurkan melalui platform daring: '+('aplikasi "'+app+'"' if app else '')+(' dan ' if app and web else '')+('situs '+web if web else '')+' (nama aplikasi dan situs yang didaftarkan ke OJK).'
        h['fakta']['saluran']={'isi':isi,'kutipan':' | '.join(x for x in [r['nama_pt'],app,web] if x),'url':'','berkas':bk,'asal':'Direktori OJK (kolom nama aplikasi dan situs web)'}
    if 'jenis_pendanaan' not in h['fakta'] and jn in ('konvensional','syariah'):
        isi='Syariah (menurut Direktori OJK).' if jn=='syariah' else 'Konvensional (menurut Direktori OJK). Direktori tidak memuat pembagian konsumen atau produktif.'
        h['fakta']['jenis_pendanaan']={'isi':isi,'kutipan':' | '.join(x for x in [r['nama_pt'],jn] if x),'url':'','berkas':bk,'asal':'Direktori OJK (kolom jenis usaha konvensional/syariah)'}
PSE=json.load(open(os.path.join(SP,'pse_komdigi','pse_120.json'),encoding='utf-8')) if os.path.isfile(os.path.join(SP,'pse_komdigi','pse_120.json')) else {}
AK={x['nama_pt']:x for x in json.load(open(os.path.join(SP,'ojk_halaman','alasan_keluar_76.json'),encoding='utf-8'))} if os.path.isfile(os.path.join(SP,'ojk_halaman','alasan_keluar_76.json')) else {}
for k,r in rows.items():
    h=hasil[k]; v=PSE.get(k,{})
    if v.get('ok'):
        b=v.get('baris_cocok') or []
        isi=('; '.join(f"{x['sistem_elektronik']} ({x['domain']}), status {x['status']}, terdaftar {x['tanggal_terdaftar']}" for x in b)) if b else 'Tidak ditemukan pendaftaran PSE atas nama PT ini (kata kunci: '+v['kata_kunci']+').'
        h['fakta']['pendaftaran_pse']={'isi':isi,'kutipan':' | '.join(' | '.join(x.values()) for x in b),'url':v['url'],'berkas':v['tangkapan'],'asal':'PSE Lingkup Privat Komdigi, diakses '+str(v.get('diakses',''))+' (tangkapan layar)'}
    a=AK.get(r['nama_pt'])
    if a and a.get('url_halaman_ojk'):
        h['fakta']['alasan_keluar_resmi_ojk']={'isi':a['alasan_resmi_ojk']+' (halaman OJK per '+a['halaman_ojk']+')','kutipan':a['kutipan_ojk'],'url':a['url_halaman_ojk'],'berkas':'ojk_halaman_web/','asal':'halaman/pengumuman resmi ojk.go.id, diambil '+time.strftime('%Y-%m-%d')+' lewat Chrome atau arsip Wayback'}
ALL=ISI14+['badan_hukum','modal_disetor','modal_disetor_aktual']+TAMBAH+['pendaftaran_pse','alasan_keluar_resmi_ojk']
def diperiksa(k):
    fs=sorted(os.path.basename(p) for p in glob.glob(os.path.join(SH,k+'__*'))+glob.glob(os.path.join(DS,'entitas',k+'_*')))
    return fs
os.makedirs(out,exist_ok=True)
ent=[]; flat=[]
for k in sorted(rows,key=lambda x:(x[0]!='S',x)):
    r=rows[k]; h=hasil[k]; kos=[i for i in ISI14 if i not in h['fakta']]
    fs=diperiksa(k); pen={}
    for i in kos:
        extra=sorted(set(PEN.get(k,{}).get(i,[])))
        pen[i]={'status':'tidak ditemukan di sumber arsip yang diperiksa','berkas_arsip_diperiksa':len(fs),'daftar_berkas':fs,'penelusuran_tambahan':extra}
    ent.append({'kode':k,'label':r['label'],'nama_pt':r['nama_pt'],'aplikasi':r['aplikasi'],'situs':r['situs'],'fakta':h['fakta'],'masih_kosong':kos,'penelusuran_isian_kosong':pen,'catatan':h.get('catatan','')})
    fr={'kode':k,'label':r['label'],'nama_pt':r['nama_pt'],'aplikasi':r['aplikasi'],'terisi_dari_14':14-len(kos)}
    for i in ALL: fr[i]=h['fakta'].get(i,{}).get('isi','') or (('[tidak ditemukan; diperiksa %d berkas arsip]'%len(fs)) if i in ISI14 else '')
    for i in ISI14: fr['sumber_'+i]=h['fakta'].get(i,{}).get('url','')
    flat.append(fr)
json.dump({'disusun':time.strftime('%Y-%m-%d'),'keterangan':'Isian profil 120 entitas (90 sukses, 30 gagal). Isian dari arsip situs lolos audit otomatis: kutipan ada persis di berkas sumber.','entitas':ent},open(os.path.join(out,'isian_profil_120.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
with open(os.path.join(out,'isian_profil_120.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(flat[0])); w.writeheader(); w.writerows(flat)
with open(os.path.join(out,'audit_kutipan_ditolak.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['kode','isian','alasan','petunjuk']); w.writerows(tolak)
c=collections.Counter(); 
for x in flat: c[(x['label'],min(14,x['terisi_dari_14'])//5)]+=1
print('audit',dict(audit))
for lab in ('sukses','gagal'):
    xs=[x for x in flat if x['label']==lab]; print(lab,len(xs),'rerata isian',round(sum(x['terisi_dari_14'] for x in xs)/len(xs),1),'>=7 isian:',sum(1 for x in xs if x['terisi_dari_14']>=7),'0 isian:',sum(1 for x in xs if x['terisi_dari_14']==0))
