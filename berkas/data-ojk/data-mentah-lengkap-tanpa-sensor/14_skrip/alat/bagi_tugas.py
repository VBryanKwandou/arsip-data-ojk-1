# Bagi penugasan P2 ke N agen: tiap entitas membawa isian inti yang masih kosong, isian tambahan yang belum ada,
# dan fakta pulihan yang belum cocok. Entitas dengan kebutuhan terbesar disebar merata (round robin terurut).
# Pakai: python -I bagi_tugas.py <folder_kerja> <jumlah_agen>
import os, sys, json, csv, collections
sys.stdout.reconfigure(encoding="utf-8")
K, N = sys.argv[1], int(sys.argv[2])
prof = json.load(open(os.path.join(K, "profil_120", "isian_profil_120.json"), encoding="utf-8"))["entitas"]
belum = json.load(open(os.path.join(K, "fakta_pulih", "belum_cocok.json"), encoding="utf-8"))
rows = {r["kode"]: r for r in csv.DictReader(open(os.environ.get('DATASET_CSV') or os.path.join(K, "dataset_90_30", "dataset_90_sukses_30_gagal.csv"), encoding="utf-8-sig"))}
TAMBAH = ["tahun_berdiri", "alamat_kantor", "pemegang_saham", "modal_disetor_aktual", "kinerja_penyaluran", "tkb90", "sertifikasi",
          "keanggotaan_asosiasi", "mitra_kerja_sama", "kontak_pengaduan", "laporan_keuangan"]
item = []
for e in prof:
    k = e["kode"]; r = rows[k]
    fk = e["fakta"]
    tambah_kosong = [t for t in TAMBAH if t not in fk and not any(x.startswith(t) for x in fk)]
    if r["label"] == "gagal" and "riwayat_perusahaan" not in fk:
        tambah_kosong.append("riwayat_perusahaan")
    bc = belum.get(k, [])
    bobot = 3 * len(e["masih_kosong"]) + len(tambah_kosong) + len(bc)
    item.append((bobot, k, {"kode": k, "label": r["label"], "nama_pt": r["nama_pt"], "aplikasi": r.get("aplikasi", ""), "situs": r.get("situs", ""),
                            "status_ojk": r.get("status_per_2026-08-28", r.get("status", "")),
                            "isian_kosong": e["masih_kosong"], "isian_tambahan_belum_ada": tambah_kosong,
                            "isian_sudah_ada": sorted(fk.keys()),
                            "fakta_belum_cocok": [{x: f[x] for x in ("isian", "isi", "kutipan", "berkas_lama", "url_lama", "pola")} for f in bc]}))
item.sort(key=lambda x: (-x[0], x[1]))
grup = collections.defaultdict(list)
for i, (b, k, d) in enumerate(item):
    grup[i % N].append(d)
os.makedirs(os.path.join(K, "tugas"), exist_ok=True)
for n in range(N):
    json.dump({"batch": f"P2_{n + 1}", "entitas": grup[n]}, open(os.path.join(K, "tugas", f"daftar_P2_{n + 1}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"P2_{n + 1}", len(grup[n]), "entitas:", " ".join(d["kode"] for d in grup[n]),
          "| kosong inti", sum(len(d["isian_kosong"]) for d in grup[n]), "| fakta belum cocok", sum(len(d["fakta_belum_cocok"]) for d in grup[n]))
