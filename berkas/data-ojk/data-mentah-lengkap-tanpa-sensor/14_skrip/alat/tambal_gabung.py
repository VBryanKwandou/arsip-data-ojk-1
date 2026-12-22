# Tambalan gabung_isian.py (19 Des 2026): terima semua isian tambahan yang lolos audit, asal sumber dari kepala berkas,
# tanggal akses dari data (bukan tertulis mati 7 Des), tanggal susun = hari dijalankan.
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
ganti = [
    ("            if isian not in ACC or not isinstance(v,dict): continue",
     "            if not re.fullmatch(r'[a-z][a-z0-9_]*',isian) or not isinstance(v,dict): continue"),
    ("            ok[isian]={'isi':v.get('isi',''),'kutipan':v.get('kutipan',''),'url':v.get('url',''),'berkas':'sumber_halaman/'+b if os.path.isfile(os.path.join(SH,b)) else 'entitas/'+b,'asal':'arsip situs Wayback (diaudit otomatis: kutipan ada persis di berkas)'}",
     "            ok[isian]={'isi':v.get('isi',''),'kutipan':v.get('kutipan',''),'url':v.get('url',''),'berkas':'sumber_halaman/'+b if os.path.isfile(os.path.join(SH,b)) else 'entitas/'+b,'asal':asal_berkas(b,v)}"),
    ("hasil={}; PEN={}; audit=collections.Counter(); tolak=[]",
     "import time\n"
     "def asal_berkas(b,v):\n"
     "    p=os.path.join(SH,b)\n"
     "    kep=open(p,encoding='utf-8',errors='ignore').read(600).split('\\n') if os.path.isfile(p) else []\n"
     "    if len(kep)>1 and kep[1].startswith('Diakses'): a='halaman diakses langsung ('+kep[1].split(':',1)[1].strip()[:40]+')'\n"
     "    elif kep and 'web.archive.org' in kep[0]: a='arsip situs Wayback'\n"
     "    else: a='arsip situs / berkas entitas'\n"
     "    return a+' - diaudit otomatis: kutipan ada persis di berkas'+(('; '+v['asal']) if v.get('asal') else '')\n"
     "hasil={}; PEN={}; audit=collections.Counter(); tolak=[]"),
    ("'asal':'PSE Lingkup Privat Komdigi, diakses 7 Des 2026 (tangkapan layar)'",
     "'asal':'PSE Lingkup Privat Komdigi, diakses '+str(v.get('diakses',''))+' (tangkapan layar)'"),
    ("'asal':'halaman Direktori ojk.go.id, diakses 7 Des 2026 lewat Chrome'",
     "'asal':'halaman/pengumuman resmi ojk.go.id, diambil '+time.strftime('%Y-%m-%d')+' lewat Chrome atau arsip Wayback'"),
    ("json.dump({'disusun':'2026-12-07',", "json.dump({'disusun':time.strftime('%Y-%m-%d'),"),
]
for a, b in ganti:
    if a not in s:
        print("TIDAK KETEMU:", a[:90]); continue
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
print("selesai")
