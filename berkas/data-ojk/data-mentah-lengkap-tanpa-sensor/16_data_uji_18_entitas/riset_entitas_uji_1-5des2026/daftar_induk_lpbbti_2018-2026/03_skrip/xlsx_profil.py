import sys,json,os,openpyxl
from openpyxl.styles import Font,PatternFill,Alignment
src,out=sys.argv[1],sys.argv[2]
d=json.load(open(src,encoding='utf-8'))
ISI=['deskripsi_singkat','segmen','calon_pelanggan_awal','produk','layanan','saluran','wilayah','jenis_pendanaan','pendapatan','biaya','tenor_dan_plafon','rencana_gagal_bayar','rencana_data','rencana_sdm','badan_hukum','modal_disetor']
wb=openpyxl.Workbook(); ws=wb.active; ws.title='Profil_120'
hdr=['kode','label','nama_pt','aplikasi','situs','terisi_dari_14']+ISI
ws.append(hdr)
for e in d['entitas']:
    f=e['fakta']; ws.append([e['kode'],e['label'],e['nama_pt'],e['aplikasi'],e['situs'],14-len(e['masih_kosong'])]+[f.get(i,{}).get('isi','') for i in ISI])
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
w3=wb.create_sheet('Belum_terisi'); w3.append(['kode','label','nama_pt','isian_belum_terisi','catatan'])
for e in d['entitas']: w3.append([e['kode'],e['label'],e['nama_pt'],', '.join(e['masih_kosong']),e.get('catatan','')])
for c in w3[1]: c.font=Font(bold=True)
wb.save(out); print('ok',len(d['entitas']))
