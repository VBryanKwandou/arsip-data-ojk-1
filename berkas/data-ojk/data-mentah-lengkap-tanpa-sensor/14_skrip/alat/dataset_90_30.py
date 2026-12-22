# Menyusun dataset 90 sukses + 30 gagal dari daftar induk, dengan aturan pemilihan tetap (benih 2361021).
import sys,csv,os,random,re,openpyxl
from openpyxl.styles import Font,PatternFill
sys.stdout.reconfigure(encoding='utf-8')
K,out=sys.argv[1],sys.argv[2]
rd=lambda f:list(csv.DictReader(open(os.path.join(K,f),encoding='utf-8-sig')))
b=rd('berizin_94.csv'); c=rd('keluar_izin_usaha_9.csv'); t=rd('keluar_terdaftar_67.csv')
rng=random.Random(2361021)
uji=[r for r in b if r['entitas_uji_naskah']]; lain=sorted([r for r in b if not r['entitas_uji_naskah']],key=lambda r:r['nama_pt'])
sukses=uji+rng.sample(lain,80)
cab=[r for r in c if r['nama_pt']!='PT Semangat Gotong Royong']
tdf=rng.sample(sorted(t,key=lambda r:r['nama_pt']),22)
gagal=cab+tdf
os.makedirs(os.path.join(out,'entitas'),exist_ok=True)
def ada_teks(r): return r.get('karakter_teks_arsip') not in ('',None) and int(r['karakter_teks_arsip'])>=500
rows=[]
def tulis(kode,label,alasan,r):
    slug=re.sub(r'[^a-z0-9]+','_',r['nama_pt'].lower()).strip('_')[:50]
    fn=f'entitas/{kode}_{slug}.txt'
    L=[f'Kode: {kode}',f'Label: {label}',f'Dasar label: {alasan}',f"Perusahaan: {r['nama_pt']}",f"Nama lain di Direktori: {r.get('varian_nama','')}",f"Aplikasi: {r.get('aplikasi_terakhir','')}",f"Situs: {r.get('situs_terakhir','')}",f"Jenis usaha: {r.get('jenis','')}",
       f"Tanda terdaftar: {r.get('tanda_terdaftar','')} {r.get('tanggal_terdaftar','')}".rstrip(),f"Izin usaha: {r.get('kep_izin_usaha','')} {r.get('tanggal_izin_usaha','')}".rstrip(),
       f"Tercatat di Direktori OJK: {r.get('pertama_tercatat','')} s.d. {r.get('terakhir_tercatat','2026-08-28') or '2026-08-28'}" + (f"; tidak tercantum lagi per {r['tidak_ada_lagi_per']}" if r.get('tidak_ada_lagi_per') else '')]
    if r.get('kep_pencabutan'): L+= [f"KEP pencabutan: {r['kep_pencabutan']} ({r['tanggal_pencabutan']})",f"Jenis menurut OJK: {r['jenis_pencabutan']}",f"Alasan menurut OJK: {r['alasan_menurut_ojk']}",f"Bukti: {r['bukti_pencabutan']}"]
    L+=[f"Arsip situs: {r.get('arsip_situs_wayback') or 'tidak ada'}",'', '--- Teks halaman depan situs (arsip Wayback, apa adanya) ---']
    p=r.get('berkas_arsip_situs')
    if p and os.path.exists(os.path.join(K,p)):
        tx=open(os.path.join(K,p),encoding='utf-8').read().split('\n\n',1); L.append(tx[1] if len(tx)>1 else tx[0])
    else: L.append('(tidak ada arsip situs)')
    open(os.path.join(out,fn),'w',encoding='utf-8').write('\n'.join(L))
    rows.append({'kode':kode,'label':label,'dasar_label':alasan,'nama_pt':r['nama_pt'],'aplikasi':r.get('aplikasi_terakhir',''),'situs':r.get('situs_terakhir',''),'jenis':r.get('jenis',''),
      'kep_izin_usaha':r.get('kep_izin_usaha',''),'tanggal_izin_usaha':r.get('tanggal_izin_usaha',''),'tanda_terdaftar':r.get('tanda_terdaftar',''),'tanggal_terdaftar':r.get('tanggal_terdaftar',''),
      'pertama_tercatat':r.get('pertama_tercatat',''),'terakhir_tercatat':r.get('terakhir_tercatat','') or '2026-08-28','tidak_ada_lagi_per':r.get('tidak_ada_lagi_per',''),
      'kep_pencabutan':r.get('kep_pencabutan',''),'tanggal_pencabutan':r.get('tanggal_pencabutan',''),'jenis_pencabutan':r.get('jenis_pencabutan',''),
      'entitas_uji_naskah':r.get('entitas_uji_naskah',''),'arsip_situs':r.get('arsip_situs_wayback',''),'karakter_teks_arsip':r.get('karakter_teks_arsip',''),'teks_situs_terbaca':'ya' if ada_teks(r) else 'tidak','berkas_data_mentah':fn})
for i,r in enumerate(sukses,1): tulis(f'S{i:03d}','sukses','berizin dan tercantum di Direktori OJK Agustus 2026',r)
for i,r in enumerate(cab,1): tulis(f'G{i:03d}','gagal','izin usaha dicabut atau dikembalikan (pengumuman OJK)',r)
for i,r in enumerate(tdf,len(cab)+1): tulis(f'G{i:03d}','gagal','tanda terdaftar berakhir sebelum memperoleh izin usaha (hilang dari Direktori OJK)',r)
cols=list(rows[0])
with open(os.path.join(out,'dataset_90_sukses_30_gagal.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
wb=openpyxl.Workbook(); ws=wb.active; ws.title='Dataset_120'; ws.append(cols)
for r in rows: ws.append([r[c] for c in cols])
for x in ws[1]: x.font=Font(bold=True,color='FFFFFF'); x.fill=PatternFill('solid',fgColor='1F4E78')
ws.freeze_panes='C2'; ws.auto_filter.ref=ws.dimensions
for i,cn in enumerate(cols): ws.column_dimensions[openpyxl.utils.get_column_letter(i+1)].width=min(40,max(10,len(cn)+2))
s=wb.create_sheet('Ringkasan')
n=lambda lab,cond: sum(1 for r in rows if r['label']==lab and cond(r))
for x in [['Kelompok','Jumlah','Teks situs terbaca (>=500 karakter)','Ada arsip situs'],
          ['Sukses (berizin Agustus 2026)',n('sukses',lambda r:1),n('sukses',lambda r:r['teks_situs_terbaca']=='ya'),n('sukses',lambda r:r['arsip_situs'])],
          ['Gagal: izin usaha dicabut/dikembalikan',len(cab),sum(1 for r in rows[90:98] if r['teks_situs_terbaca']=='ya'),sum(1 for r in rows[90:98] if r['arsip_situs'])],
          ['Gagal: terdaftar lalu keluar tanpa izin usaha',len(tdf),sum(1 for r in rows[98:] if r['teks_situs_terbaca']=='ya'),sum(1 for r in rows[98:] if r['arsip_situs'])]]: s.append(x)
s.column_dimensions['A'].width=50
wb.save(os.path.join(out,'dataset_90_sukses_30_gagal.xlsx'))
for x in s.iter_rows(values_only=True): print(x)
