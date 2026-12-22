import json, os, random, sys
D = r"E:\Download\draf skripsi fintech ai agentic multiagent 18 nov 2026\13_penelitian_skripsi_des2026\01_entitas_uji"
MEDAN = ["produk","segmen","wilayah","saluran","jenis_pendanaan","pendapatan","biaya","rencana_gagal_bayar",
         "rencana_data","badan_hukum","modal_disetor","rencana_sdm","layanan","calon_pelanggan_awal","tenor_dan_plafon"]
def muat(n):
    p = os.path.join(D, n)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"entitas": []}
samp = muat("sampel_berizin_acak.json")
sepuluh = [t.get("sistem") if isinstance(t, dict) else t for t in samp["terpilih"]]
delapan = random.Random(2361021).sample(sepuluh, 8)
DICABUT = ["TaniFund","Investree","Jembatan Emas","Danafix","Ringan","Crowde","Maucash","UangTeman"]
# urutan prioritas: arsip awal (api) dulu, lalu laman kini
AUDIT = ["fakta_audit_utama.json","fakta_audit_A1.json","fakta_audit_A2.json","fakta_audit_A3.json","fakta_audit_A4.json"]
SUMBER = AUDIT + ["fakta_isi_lanjut_L8a.json","fakta_isi_lanjut_L8b.json","fakta_isi_lanjut_L8c.json","fakta_isi_lanjut_L8e.json","fakta_isi_lanjut_L6.json","fakta_isi_lanjut_L7a.json","fakta_isi_lanjut_L7b.json","fakta_isi_lanjut_L7c.json","fakta_isi_lanjut_L7d.json","fakta_isi_lanjut_L5a.json","fakta_isi_lanjut_L5b.json","fakta_isi_lanjut_L5c.json","fakta_api_g1.json","fakta_api_g2.json","fakta_api_g3.json","fakta_api_g4.json","fakta_isi_lanjut_L1.json","fakta_isi_lanjut_L2.json","fakta_isi_lanjut_L3.json","fakta_isi_lanjut_L4.json",
          "dicabut_tambahan.json","fakta_berizin_1.json","fakta_berizin_2.json","fakta_dicabut_A.json","fakta_dicabut_B.json","fakta_modal_fallback.json"]
gab = {}
def nm(m): return "OVO Finansial" if m and m.startswith("OVO") else m
DIBUANG = {}
for a in AUDIT:
    for e in muat(a).get("entitas", []):
        for k, v in (e.get("dibuang") or {}).items():
            DIBUANG[(nm(e.get("merek")), k)] = set(v["berkas"]) if isinstance(v, dict) and v.get("berkas") else None
def dibuang(m, k, s):
    if (m, k) not in DIBUANG: return False
    b = DIBUANG[(m, k)]
    return b is None or s in b
for s in SUMBER:
    for e in muat(s).get("entitas", []):
        m = e.get("merek"); m = "OVO Finansial" if m and m.startswith("OVO") else m; g = gab.setdefault(m, {"merek": m, "perusahaan": e.get("perusahaan"), "fakta": {}, "catatan_peristiwa": []})
        for k, v in (e.get("fakta") or {}).items():
            if v and k not in g["fakta"] and (s in AUDIT or not dibuang(m, k, s)):
                v = dict(v) if isinstance(v, dict) else {"isi": v}; v["sumber_berkas"] = s; g["fakta"][k] = v
        if e.get("catatan_peristiwa"): g["catatan_peristiwa"].append(e["catatan_peristiwa"])
        for k in ("tanggal_izin", "izin_awal", "status"):
            if e.get(k) and k not in g: g[k] = e[k]
hasil = {"berizin_8": delapan, "berizin_10": sepuluh, "dicabut_8": DICABUT, "cara_8_dari_10": "random.Random(2361021).sample(berizin_10, 8)", "entitas": []}
kosong_total = 0
for grup, daftar in (("berizin", delapan), ("dicabut", DICABUT)):
    for m in daftar:
        g = gab.get(m, {"merek": m, "fakta": {}}); g["kelompok"] = grup
        g["kosong"] = [k for k in MEDAN if k not in g["fakta"]]
        kosong_total += len(g["kosong"])
        hasil["entitas"].append(g)
        print(f"{grup:8} {m:14} terisi {15-len(g['kosong']):2}/15  kosong: {', '.join(g['kosong'])}")
print("TOTAL KOSONG", kosong_total)
json.dump(hasil, open(os.path.join(D, "fakta_gabungan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
