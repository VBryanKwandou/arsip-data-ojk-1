import sys,json,os,openpyxl
from openpyxl.styles import Font,PatternFill,Alignment
src,out=sys.argv[1],sys.argv[2]
d=json.load(open(src,encoding='utf-8'))
ISI=['deskripsi_singkat','segmen','calon_pelanggan_awal','produk','layanan','saluran','wilayah','jenis_pendanaan','pendapatan','biaya','tenor_dan_plafon','rencana_gagal_bayar','rencana_data','rencana_sdm','badan_hukum','modal_disetor','modal_disetor_aktual']
wb=openpyxl.Workbook(); ws=wb.active; ws.title='Profil_120'
hdr=['kode','label','nama_pt','aplikasi','situs','terisi_dari_14']+ISI
ws.append(hdr)
for e in d['entitas']:
    f=e['fakta']; ws.append([e['kode'],e['label'],e['nama_pt'],e['aplikasi'],e['situs'],14-len(e['masih_kosong'])]+[(f.get(i,{}).get('isi','') or ('[tidak ditemukan; %d berkas arsip diperiksa]'%e['penelusuran_isian_kosong'][i]['berkas_arsip_diperiksa'] if i in e.get('penelusuran_isian_kosong',{}) else '')) for i in ISI])
for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1F4E78'); c.alignment=Alignment(wrap_text=True,vertical='top')
for i,h in enumerate(hdr): ws.column_dimensions[openpyxl.utils.get_column_letter(i+1)].width=12 if i<6 else 38
for row in ws.iter_rows(min_row=2):
    for c in row: c.alignment=Alignment(wrap_text=True,vertical='top')
ws.freeze_panes='D2'; ws.auto_filter.ref=ws.dimensions
w2=wb.create_sheet('Bukti_kutipan'); w2.append(['kode','nama_pt','isian','isi','kutipan_persis','url_sumber','berkas_sumber','asal'])
for e in d['entitas']:
    for i,v in e['fakta'].items(): w2.append([e['kode'],e['nama_pt'],i,v.get('isi',''),v.get('kutipan',''),v.get('url',''),v.get('berkas',''),v.get('asal','')])
for c in w2[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1F4E78')
for col,wd in zip('ABCDEFGH',[8,30,20,45,60,45,35,30]): w2.column_dimensions[col].width=wd
w2.freeze_panes='D2'; w2.auto_filter.ref=w2.dimensions
w3=wb.create_sheet('Belum_terisi'); w3.append(['kode','label','nama_pt','isian','status','jumlah_berkas_arsip_diperiksa','berkas_diperiksa','penelusuran_tambahan','catatan'])
for e in d['entitas']:
    for i in e['masih_kosong']:
        p=e.get('penelusuran_isian_kosong',{}).get(i,{})
        w3.append([e['kode'],e['label'],e['nama_pt'],i,p.get('status',''),p.get('berkas_arsip_diperiksa',''),'; '.join(p.get('daftar_berkas',[]))[:30000],'; '.join(p.get('penelusuran_tambahan',[]))[:30000],e.get('catatan','')[:30000]])
for col,wd in zip('ABCDEFGHI',[8,8,30,20,30,12,60,60,60]): w3.column_dimensions[col].width=wd
w3.freeze_panes='E2'; w3.auto_filter.ref=w3.dimensions
I14=ISI[:14]
w4=wb.create_sheet('Ringkasan',0)
tot=sum(14-len(e['masih_kosong']) for e in d['entitas'])
w4.append(['Profil usaha 120 entitas (90 sukses, 30 gagal)']); w4.append([])
w4.append(['Sel isian formulir (120 x 14)',120*14]); w4.append(['Terisi dengan kutipan persis + URL arsip',tot,round(100*tot/1680,1)])
w4.append(['Tidak ditemukan, dengan daftar sumber yang diperiksa',1680-tot,round(100*(1680-tot)/1680,1)])
w4.append(['Sel yang punya status (terisi atau tercatat sudah dicari)',1680,100.0]); w4.append([])
w4.append(['isian','terisi','dari','persen'])
for i in I14:
    n=sum(1 for e in d['entitas'] if i in e['fakta']); w4.append([i,n,120,round(100*n/120,1)])
for lab in ('sukses','gagal'):
    xs=[e for e in d['entitas'] if e['label']==lab]; n=sum(14-len(e['masih_kosong']) for e in xs)
    w4.append([f'kelompok {lab} ({len(xs)} entitas)',n,len(xs)*14,round(100*n/(len(xs)*14),1)])
n=sum(1 for e in d['entitas'] if 'modal_disetor_aktual' in e['fakta']); w4.append(['modal_disetor_aktual (dari laporan keuangan, tambahan)',n,120,round(100*n/120,1)])
w4['A1'].font=Font(bold=True,size=13)
for c in w4[8]: c.font=Font(bold=True)
w4.column_dimensions['A'].width=58
for col in 'BCD': w4.column_dimensions[col].width=10
for c in w3[1]: c.font=Font(bold=True)
wb.save(out); print('ok',len(d['entitas']))
