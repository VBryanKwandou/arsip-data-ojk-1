import sys,csv,json,os,datetime,collections,openpyxl
from openpyxl.styles import Font,Alignment,PatternFill
sys.stdout.reconfigure(encoding='utf-8')
induk,verif,edisi_js,arsip_log,out=sys.argv[1:6]
rows=list(csv.DictReader(open(induk,encoding='utf-8-sig')))
K='status_per_2026-08-28'
V={r['merek']:r for r in csv.DictReader(open(verif,encoding='utf-8-sig'))}
MEREK={'PT Tani Fund Madani Indonesia':'TaniFund','PT Investree Radhika Jaya':'Investree','PT Akur Dana Abadi':'Jembatan Emas','PT Danafix Online Indonesia':'Danafix','PT Ringan Teknologi Indonesia':'Ringan','PT Crowde Membangun Bangsa':'Crowde','PT Astra Welab Digital Arta':'Maucash','PT Digital Alpha Indonesia':'UangTeman','PT Semangat Gotong Royong':'Dhanapala'}
AR={}
if os.path.exists(arsip_log):
    for a in json.load(open(arsip_log,encoding='utf-8')): AR[a['nama_pt']]=a
AKHIR=datetime.date(2026,8,28)
def thn(a,b):
    try: return round((b-datetime.date.fromisoformat(a)).days/365.25,1)
    except Exception: return ''
for r in rows:
    if r['nama_pt']=='PT Bursa Akselerasi Indonesia' and not r['aplikasi_terakhir']: r['aplikasi_terakhir']='Indofund.id'
    a=AR.get(r['nama_pt']) or next((AR[v.strip()] for v in r['varian_nama'].split(';') if v.strip() in AR),None)
    r['arsip_situs_wayback']=(a or {}).get('snapshot') or ''
    r['berkas_arsip_situs']=('02_arsip_situs_wayback/'+a['berkas_txt']) if a and a.get('berkas_txt') else ''
    r['catatan_arsip']=(a or {}).get('catatan','')
    r['karakter_teks_arsip']=(a or {}).get('jumlah_karakter_teks','') if a and a.get('snapshot') else ''
    m=MEREK.get(r['nama_pt']); v=V.get(m) if m else None
    r['kep_pencabutan']=v['kep_pencabutan'] if v else ''
    r['tanggal_pencabutan']=v['tanggal_pencabutan'] if v else ''
    r['jenis_pencabutan']=v['jenis'] if v else ''
    r['alasan_menurut_ojk']=v['alasan_menurut_ojk'] if v else ''
    r['bukti_pencabutan']=('../bukti-entitas-uji/'+v['bukti_pencabutan']) if v else ''
    if r[K]=='berizin': r['lama_berizin_tahun']=thn(r['tanggal_izin_usaha'],AKHIR)
    elif v and v['tanggal_pencabutan'][:4].isdigit(): r['lama_berizin_tahun']=thn(r['tanggal_izin_usaha'],datetime.date.fromisoformat(v['tanggal_pencabutan'][:10]))
    else: r['lama_berizin_tahun']=''
    r['lama_tercatat_di_ojk_tahun']=thn(r['tanggal_terdaftar'] or r['pertama_tercatat'],datetime.date.fromisoformat(r['tidak_ada_lagi_per']) if r['tidak_ada_lagi_per'] else AKHIR)
    r['entitas_uji_naskah']='ya' if (m and m!='Dhanapala') or r['nama_pt'] in [V[x]['perusahaan'] for x in V if V[x]['kelompok']=='berizin'] else ''
berizin=[r for r in rows if r[K]=='berizin']
keluar_kep=[r for r in rows if r[K]=='keluar' and r['kep_izin_usaha']]
keluar_tdf=[r for r in rows if r[K]=='keluar' and not r['kep_izin_usaha']]
C_ID=['nama_pt','aplikasi_terakhir','situs_terakhir','jenis']
sets={
 'Berizin_94':(berizin,C_ID+['kep_izin_usaha','tanggal_izin_usaha','lama_berizin_tahun','tanda_terdaftar','tanggal_terdaftar','pertama_tercatat','jumlah_edisi_tercatat','varian_nama','entitas_uji_naskah','arsip_situs_wayback','berkas_arsip_situs','karakter_teks_arsip','catatan_arsip']),
 'Keluar_izin_usaha_9':(keluar_kep,C_ID+['kep_izin_usaha','tanggal_izin_usaha','terakhir_tercatat','tidak_ada_lagi_per','kep_pencabutan','tanggal_pencabutan','jenis_pencabutan','alasan_menurut_ojk','lama_berizin_tahun','bukti_pencabutan','varian_nama','entitas_uji_naskah','arsip_situs_wayback','berkas_arsip_situs','karakter_teks_arsip','catatan_arsip']),
 'Keluar_terdaftar_67':(keluar_tdf,C_ID+['tanda_terdaftar','tanggal_terdaftar','pertama_tercatat','terakhir_tercatat','tidak_ada_lagi_per','lama_tercatat_di_ojk_tahun','jumlah_edisi_tercatat','varian_nama','berkas_terakhir','arsip_situs_wayback','berkas_arsip_situs','karakter_teks_arsip','catatan_arsip']),
 'Semua_170':(rows,['nama_pt',K,'jalur']+C_ID[1:]+['kep_izin_usaha','tanggal_izin_usaha','tanda_terdaftar','tanggal_terdaftar','pertama_tercatat','terakhir_tercatat','tidak_ada_lagi_per','jumlah_edisi_tercatat','kep_pencabutan','tanggal_pencabutan','jenis_pencabutan','varian_nama','berkas_terakhir','arsip_situs_wayback','berkas_arsip_situs']),
}
ed=json.load(open(edisi_js,encoding='utf-8'))
wb=openpyxl.Workbook(); ws=wb.active; ws.title='Ringkasan'
ring=[['Daftar induk penyelenggara LPBBTI (fintech lending) yang pernah tercatat di Direktori OJK, 25 Januari 2018 sampai Agustus 2026'],[],
 ['Edisi Direktori OJK yang dibaca',len(ed)],['Penyelenggara unik yang pernah tercatat',len(rows)],['Masih berizin per Direktori Agustus 2026',len(berizin)],
 ['Keluar setelah memperoleh izin usaha (izin dicabut atau dikembalikan)',len(keluar_kep)],['  dicabut sebagai sanksi',sum(1 for r in keluar_kep if 'sanksi' in r['jenis_pencabutan'])],
 ['  dikembalikan oleh perusahaan',sum(1 for r in keluar_kep if 'dikembalikan' in r['jenis_pencabutan'])],['  jenis tidak disebut OJK (UangTeman)',sum(1 for r in keluar_kep if 'tidak disebut' in r['jenis_pencabutan'])],
 ['Keluar ketika masih berstatus terdaftar (belum memperoleh izin usaha)',len(keluar_tdf)],['Jumlah penyelenggara tertinggi dalam satu edisi',max(e['jumlah'] for e in ed),[e['tanggal'] for e in ed if e['jumlah']==max(x['jumlah'] for x in ed)][0]],
 ['Jumlah penyelenggara berizin (KEP) tertinggi dalam satu edisi',max(e['dengan_kep'] for e in ed),[e['tanggal'] for e in ed if e['dengan_kep']==max(x['dengan_kep'] for x in ed)][0]],
 ['Izin usaha terakhir yang diterbitkan di antara yang masih berizin',max(r['tanggal_izin_usaha'] for r in berizin)],
 ['Situs penyelenggara yang berhasil diambil dari arsip Wayback',sum(1 for r in rows if r['arsip_situs_wayback'])],['  di antaranya berisi teks terbaca minimal 500 karakter',sum(1 for r in rows if r['karakter_teks_arsip'] not in ('',None) and int(r['karakter_teks_arsip'])>=500)],[],
 ['Cara membaca: jumlah dihitung dari tabel PDF Direktori OJK per sel (PyMuPDF). Nama yang berganti digabung bila nomor KEP atau nomor tanda terdaftar sama. Lihat JAWABAN_KETERSEDIAAN_DATA.pdf.']]
for x in ring: ws.append(x)
ws['A1'].font=Font(bold=True,size=12); ws.column_dimensions['A'].width=75; ws.column_dimensions['B'].width=14; ws.column_dimensions['C'].width=14
os.makedirs(out,exist_ok=True)
for name,(rs,cols) in sets.items():
    w=wb.create_sheet(name); w.append(cols)
    for r in rs: w.append([r.get(c,'') for c in cols])
    for c in w[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1F4E78'); c.alignment=Alignment(wrap_text=True,vertical='top')
    for i,c in enumerate(cols): w.column_dimensions[openpyxl.utils.get_column_letter(i+1)].width=min(45,max(12,len(c)+2))
    w.freeze_panes='B2'; w.auto_filter.ref=w.dimensions
    with open(os.path.join(out,name.lower()+'.csv'),'w',newline='',encoding='utf-8-sig') as f:
        cw=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore'); cw.writeheader(); cw.writerows(rs)
w=wb.create_sheet('Jumlah_per_edisi'); w.append(['tanggal_edisi','jumlah_penyelenggara','dengan_KEP_izin_usaha','dengan_tanda_terdaftar','berkas_PDF','cara_baca'])
for e in ed: w.append([e['tanggal'],e['jumlah'],e['dengan_kep'],e['tanda_terdaftar'],e['berkas'],e['cara']])
with open(os.path.join(out,'jumlah_per_edisi.csv'),'w',newline='',encoding='utf-8-sig') as f:
    cw=csv.writer(f); cw.writerow(['tanggal_edisi','jumlah_penyelenggara','dengan_KEP_izin_usaha','dengan_tanda_terdaftar','berkas_PDF','cara_baca'])
    for e in ed: cw.writerow([e['tanggal'],e['jumlah'],e['dengan_kep'],e['tanda_terdaftar'],e['berkas'],e['cara']])
for c in w[1]: c.font=Font(bold=True)
w.column_dimensions['E'].width=80
wb.save(os.path.join(out,'DAFTAR_INDUK_LPBBTI_2018-2026.xlsx'))
print({k:len(v[0]) for k,v in sets.items()}, 'sanksi',ring[6][1],'kembali',ring[7][1])
