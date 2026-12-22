import sys,os
from PIL import Image,ImageDraw,ImageFont
O=sys.argv[1]; out=sys.argv[2]
F=lambda s,b=False: ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if b else 'arial.ttf'),s)
W,H=1920,1080; NAVY=(31,78,120); RED=(190,0,0)
REPO='github.com/bryankwandou/referensi-usulan-ta-2361021'
def wrap(d,t,f,w):
    out=[];
    for para in t.split('\n'):
        line=''
        for wd in para.split(' '):
            tt=(line+' '+wd).strip()
            if d.textlength(tt,font=f)<=w: line=tt
            else: out.append(line); line=wd
        out.append(line)
    return out
def slide(judul,klaim,imgs,sumber,no):
    im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
    d.rectangle([0,0,W,12],fill=NAVY)
    d.text((70,40),judul,font=F(50,True),fill=NAVY)
    y=115
    for l in wrap(d,klaim,F(33),W-140): d.text((70,y),l,font=F(33),fill=(20,20,20)); y+=44
    y+=12; bot=H-95; avail=bot-y
    if imgs:
        ims=[Image.open(os.path.join(O,p)).convert('RGB') for p in imgs]
        gap=14; tot=sum(i.height*(W-140)/i.width for i in ims)+gap*(len(ims)-1)
        sc=min(1.0,(avail)/tot)
        for i in ims:
            w=int((W-140)*sc); h=int(i.height*w/i.width)
            r=i.resize((w,h),Image.LANCZOS); x=(W-w)//2
            im.paste(r,(x,y)); d.rectangle([x-1,y-1,x+w,y+h],outline=(160,160,160),width=2); y+=h+gap
    d.line([70,H-80,W-70,H-80],fill=(200,200,200),width=2)
    for k,l in enumerate(wrap(d,'Sumber: '+sumber,F(22),W-260)[:2]): d.text((70,H-70+k*28),l,font=F(22),fill=(80,80,80))
    d.text((W-130,H-58),str(no),font=F(24,True),fill=NAVY)
    return im
def teks_slide(judul,baris,no,sumber):
    im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
    d.rectangle([0,0,W,12],fill=NAVY); d.text((70,40),judul,font=F(50,True),fill=NAVY); y=140
    for b,(t,bold) in enumerate(baris):
        for l in wrap(d,t,F(36,bold),W-160): d.text((80,y),l,font=F(36,bold),fill=(20,20,20)); y+=50
        y+=14
    d.line([70,H-80,W-70,H-80],fill=(200,200,200),width=2)
    for k,l in enumerate(wrap(d,'Sumber: '+sumber,F(22),W-260)[:2]): d.text((70,H-70+k*28),l,font=F(22),fill=(80,80,80))
    d.text((W-130,H-58),str(no),font=F(24,True),fill=NAVY)
    return im
P='data-ojk/daftar-induk-lpbbti/'; B='data-ojk/bukti-entitas-uji/'
S=[]
S.append(teks_slide('Jumlah penyelenggara LPBBTI menurut Direktori OJK',[
 ('Berizin per 14 Agustus 2026: 94 penyelenggara (slide 2). Angka 100 tidak ada.',True),
 ('Paling banyak berizin sepanjang sejarah: 103, per 3 Januari 2022 (slide 3). Izin usaha terakhir terbit 23 Desember 2021.',False),
 ('Paling banyak tercatat (terdaftar + berizin): 164, per 20 Desember 2019 (slide 4).',False),
 ('Yang kehilangan izin usaha sepanjang 2019-2026: 9 penyelenggara. Angka 30 tidak ada (slide 5-12).',True),
 ('   3 dicabut sebagai sanksi: TaniFund, Investree, Crowde',False),
 ('   5 dikembalikan perusahaan: Danafix, Jembatan Emas, Dhanapala, Ringan, Maucash',False),
 ('   1 tanpa keterangan jenis: UangTeman',False),
 ('Selain itu 67 penyelenggara keluar saat masih berstatus terdaftar (belum berizin). Total pernah tercatat: 170.',False)],1,
 '65 edisi Direktori OJK 25 Jan 2018 - Agustus 2026, ojk.go.id. Excel: '+REPO+' > '+P+'DAFTAR_INDUK_LPBBTI_2018-2026.xlsx'))
S.append(slide('Direktori OJK per 14 Agustus 2026: 94 berizin','Baris terakhir tabel Direktori resmi OJK per 14 Agustus 2026 bernomor 94 (PT Mapan Global Reksa / Findaya). Atas: judul halaman 1. Bawah: halaman 6, baris terakhir.',['a_agu2026_judul.png','a_agu2026_akhir.png'],B+'01_direktori_lpbbti_2026/Direktori LPBBTI Agustus 2026.pdf (ojk.go.id)',2))
S.append(slide('Direktori OJK 3 Januari 2022: 103 berizin (angka tertinggi)','Baris terakhir bernomor 103. Sesudah edisi ini tidak ada izin usaha baru; jumlahnya hanya turun sampai 94.',['b_jan2022_akhir.png'],P+'01_direktori_ojk_2018-2025/penyelenggara fintech lending berizin per 3 Januari 2022.pdf (ojk.go.id)',3))
S.append(slide('Direktori OJK 20 Desember 2019: 164 tercatat (terdaftar + berizin)','Baris terakhir bernomor 164. Sebagian besar saat itu baru berstatus terdaftar, belum berizin usaha.',['c_des2019_akhir.png'],P+'01_direktori_ojk_2018-2025/Penyelenggara fintech terdaftar dan berizin 20 Desember 2019.pdf (ojk.go.id)',4))
pp=[('TaniFund: izin usaha dicabut (sanksi)','KEP-19/D.06/2024 tanggal 3 Mei 2024. Tidak memenuhi ekuitas minimum dan tidak melaksanakan rekomendasi pengawasan.','p1_tanifund.png','tanifund__SP OJK Cabut Izin Usaha PT Tani Fund Madani Indonesia.pdf'),
('Investree: izin usaha dicabut (sanksi)','KEP-53/D.06/2024 tanggal 21 Oktober 2024 (SP-158/GKPB/OJK/X/2024).','p2_investree.png','investree__SP-OJK CABUT IZIN USAHA PT INVESTREE RADHIKA JAYA.pdf'),
('Crowde: izin usaha dicabut (sanksi)','KEP-68/D.06/2025 tanggal 6 November 2025 (SP 191/GKPB/OJK/XI/2025).','p3_crowde.png','crowde__SP 191 OJK Cabut Izin Usaha PT Crowde Membangun Bangsa.pdf'),
('Danafix: izin usaha dikembalikan','KEP-6/D.06/2023 tanggal 29 Agustus 2023 (PENG-20/PL.02/2023).','p4_danafix.png','danafix__PENG-20-PL.02-2023 Pencabutan Izin Usaha PT Danafix Online Indonesia.pdf'),
('Jembatan Emas dan Dhanapala: izin usaha dikembalikan','KEP-33/D.06/2024 (3 Juli 2024, Jembatan Emas) dan KEP-35/D.06/2024 (5 Juli 2024, Dhanapala), SP 95/OJK/GKPB/VII/2024.','p5_jembatan_dhanapala.png','pengembalian_dua__SP Pengembalian 2 Izin Usaha Penyelenggara LPBBTI.pdf'),
('Ringan: izin usaha dikembalikan','KEP-17/D.06/2025 tanggal 24 April 2025 (PENG-22/PL.02/2025).','p6_ringan.png','ringan__PENG-22.PL.02.2025 Pencabutan Izin Usaha Penyelenggara LPBBTI PT Ringan Teknologi Indonesia.pdf'),
('Maucash: izin usaha dikembalikan','KEP-11/D.06/2026 tanggal 2 April 2026 (PENG-6/PL.02/2026). Direktori turun dari 95 menjadi 94.','p7_maucash.png','maucash__PENG-6.PL.02.2026 CIU PT Astra Welab Digital Arta.pdf')]
for k,(j,c,img,f) in enumerate(pp): S.append(slide(j,c,[img],B+'02_pengumuman_pencabutan_izin_ojk/'+f+' (ojk.go.id)',5+k))
S.append(slide('UangTeman: izin usaha dicabut, jenis tidak disebut OJK','Masih tercantum di Direktori 3 Januari 2022 (gambar). Halaman OJK per 2 Maret 2022: "total ... yang berizin di OJK adalah sebanyak 102 perusahaan. Terdapat 1 (satu) pencabutan izin usaha fintech lending, yaitu PT Digital Alpha Indonesia (Uang Teman)."',['p9_uangteman_jan2022.png'],'ojk.go.id, halaman "Penyelenggara Fintech Lending Berizin di OJK per 2 Maret 2022"; teks tersimpan di '+B+'02_pengumuman_pencabutan_izin_ojk/uangteman_2maret2022__halaman.txt',12))
S.append(teks_slide('Data mentah 90 sukses + 30 gagal: profil usaha 120 entitas',[
 ('90 sukses = 10 entitas uji + 80 acak (benih 2361021) dari penyelenggara berizin Agustus 2026.',False),
 ('30 gagal = 8 entitas uji yang izinnya dicabut/dikembalikan + 22 acak dari 67 yang keluar saat masih terdaftar.',False),
 ('14 isian formulir per entitas (segmen, produk, layanan, saluran, wilayah, pendapatan, tenor dan plafon, penilaian kredit, data pribadi, SDM, dll.).',False),
 ('Terisi 1.002 dari 1.680 isian (60%). Rerata 8,6 isian (sukses) dan 7,6 isian (gagal).',True),
 ('945 kutipan dicek otomatis ada persis di halaman sumber (arsip Wayback situs penyelenggara). Kutipan yang tidak cocok dibuang.',True),
 ('10 entitas tanpa sumber layak (situs tanpa arsip, kosong, atau domain sudah dipakai pihak lain) dicatat apa adanya.',False),
 ('Berkas: PROFIL_USAHA_120_ENTITAS.xlsx (lembar Profil_120, Bukti_kutipan, Belum_terisi).',False)],13,REPO+' > '+P+'04_dataset_90_sukses_30_gagal/'))
S.append(teks_slide('Letak semua berkas bukti',[
 ('GitHub: '+REPO,True),('data-ojk/daftar-induk-lpbbti/  : Excel 170 penyelenggara, 59 PDF Direktori 2018-2025, arsip situs, dataset 90 sukses + 30 gagal',False),
 ('data-ojk/bukti-entitas-uji/  : 10 Direktori 2026 dan 9 pengumuman pencabutan OJK (PDF asli)',False),
 ('data-ojk/aturan-ojk-2015-2026/ dan aturan-bi-uu-dan-ojk-sebelum-2015/  : 224 dokumen PDF aturan',False),
 ('Laptop: E:\\Download\\draf skripsi fintech ai agentic multiagent 18 nov 2026\\13_penelitian_skripsi_des2026\\01_entitas_uji\\',True),
 ('Setiap berkas punya sidik SHA-256 di MANIFEST_SHA256.csv, sehingga isinya dapat dicek sama dengan unduhan dari ojk.go.id.',False)],14,'semua PDF diunduh dari ojk.go.id; log URL asli di _log_unduhan.json'))
import fitz
doc=fitz.open(); os.makedirs(out.replace('.pdf','_png'),exist_ok=True)
for i,s in enumerate(S):
    pn=os.path.join(out.replace('.pdf','_png'),f'slide_{i+1:02d}.png'); s.save(pn)
    pg=doc.new_page(width=960,height=540); pg.insert_image(pg.rect,filename=pn)
doc.save(out,deflate=True)
print(len(S))
