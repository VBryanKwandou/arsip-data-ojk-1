# Cari panggilan alat di transkrip yang menyebut kata kunci tertentu.
# Pakai: python -I cari_transkrip.py <folder_proyek_claude> <id_sesi> <kata1,kata2,...> [maks_karakter]
import json, sys, os, glob
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

proj, sesi, kata = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
maks = int(sys.argv[4]) if len(sys.argv) > 4 else 300
berkas = [os.path.join(proj, sesi + ".jsonl")] + sorted(glob.glob(os.path.join(proj, sesi, "subagents", "*.jsonl")))
for fj in berkas:
    with open(fj, encoding="utf-8", errors="replace") as f:
        for no, baris in enumerate(f):
            if '"tool_use"' not in baris or not any(k in baris for k in kata):
                continue
            try:
                d = json.loads(baris)
            except Exception:
                continue
            isi = (d.get("message") or {}).get("content")
            if not isinstance(isi, list):
                continue
            for b in isi:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    s = json.dumps(b.get("input"), ensure_ascii=False)
                    if any(k in s for k in kata):
                        print(os.path.basename(fj)[:22], no, b.get("name"), d.get("timestamp", "")[:19], s[:maks].replace("\n", " | "))
