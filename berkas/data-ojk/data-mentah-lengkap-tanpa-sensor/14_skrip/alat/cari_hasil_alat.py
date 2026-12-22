# Cari blok tool_result di transkrip yang memuat kata kunci; tampilkan panjang dan cuplikan.
# Pakai: python -I cari_hasil_alat.py <folder_proyek_claude> <id_sesi> <kata1,kata2> [simpan_ke_folder]
import json, sys, os, glob
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

proj, sesi, kata = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
simpan = sys.argv[4] if len(sys.argv) > 4 else None
berkas = [os.path.join(proj, sesi + ".jsonl")] + sorted(glob.glob(os.path.join(proj, sesi, "subagents", "*.jsonl")))
n = 0
for fj in berkas:
    with open(fj, encoding="utf-8", errors="replace") as f:
        for no, baris in enumerate(f):
            if '"tool_result"' not in baris or not all(k in baris for k in kata):
                continue
            try:
                d = json.loads(baris)
            except Exception:
                continue
            isi = (d.get("message") or {}).get("content")
            if not isinstance(isi, list):
                continue
            for b in isi:
                if not isinstance(b, dict) or b.get("type") != "tool_result":
                    continue
                c = b.get("content")
                if isinstance(c, list):
                    c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
                c = c or ""
                if all(k in c for k in kata):
                    n += 1
                    print(os.path.basename(fj)[:22], no, d.get("timestamp", "")[:19], len(c), c[:160].replace("\n", " | "))
                    if simpan:
                        os.makedirs(simpan, exist_ok=True)
                        with open(os.path.join(simpan, f"{os.path.basename(fj)[:22]}_{no}.txt"), "w", encoding="utf-8") as g:
                            g.write(c)
print("jumlah", n)
