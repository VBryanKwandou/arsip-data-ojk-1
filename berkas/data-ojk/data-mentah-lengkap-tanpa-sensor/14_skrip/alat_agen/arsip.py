# Wayback Machine: daftar tangkapan untuk awalan URL, atau ambil satu tangkapan ke sumber_halaman.
# Pakai: python -I arsip.py daftar <domain_atau_awalan_url> [saring_kata] [maks=40]
#        python -I arsip.py ambil <KODE> <timestamp> <url_asli> [label]
import sys, os, re, time, subprocess, html, hashlib, urllib.parse
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = os.path.join(K, "sumber_halaman"); MENTAH = os.path.join(K, "mentah")

def curl(u, t=90):
    for i in range(3):
        r = subprocess.run(["curl", "-s", "-L", "--compressed", "-m", str(t), "-A", "Mozilla/5.0", u], capture_output=True)
        if r.returncode == 0 and r.stdout and b"Temporarily Offline" not in r.stdout[:3000] and b"429 Too Many" not in r.stdout[:3000]:
            return r.stdout
        time.sleep(15 * (i + 1))
    return b""

def teks_html(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?is)<!-- BEGIN WAYBACK TOOLBAR INSERT -->.*?<!-- END WAYBACK TOOLBAR INSERT -->", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|tr|td|th|section|article|span)>", "\n", h)
    h = html.unescape(re.sub(r"<[^>]+>", " ", h))
    h = re.sub(r"[ \t\r\f\v\xa0]+", " ", h)
    return re.sub(r"\n\s*\n+", "\n", h).strip()

if sys.argv[1] == "daftar":
    pre = re.sub(r"^https?://", "", sys.argv[2]).rstrip("/")
    saring = sys.argv[3].lower() if len(sys.argv) > 3 and sys.argv[3] != "-" else ""
    maks = int(sys.argv[4]) if len(sys.argv) > 4 else 40
    s = curl("http://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(pre) + "/*&fl=timestamp,original,mimetype,statuscode&collapse=urlkey&filter=statuscode:200&limit=3000").decode("utf-8", "ignore")
    rows = [l.split() for l in s.splitlines() if len(l.split()) >= 4]
    if saring:
        rows = [r for r in rows if re.search(saring, urllib.parse.unquote(r[1]).lower())]
    rows = [r for r in rows if not re.search(r"\.(css|js|png|jpe?g|gif|svg|ico|woff2?|ttf|json|xml)(\?|$)", r[1], re.I)]
    print(len(rows), "tangkapan (unik per URL)")
    for r in rows[:maks]:
        print(r[0], r[2], r[1])
    sys.exit(0)

kode, ts, asli = sys.argv[2].upper(), sys.argv[3], sys.argv[4]
label = re.sub(r"[^a-z0-9]+", "_", (sys.argv[5] if len(sys.argv) > 5 else urllib.parse.urlparse(asli).path or "beranda").lower()).strip("_")[:45] or "beranda"
b = curl("https://web.archive.org/web/" + ts + "id_/" + asli)
if not b:
    sys.exit("GAGAL ambil arsip")
if b[:5] == b"%PDF-":
    import fitz
    d = fitz.open(stream=b, filetype="pdf"); teks = "\n".join(p.get_text() for p in d); d.close(); ext = ".pdf"
else:
    teks = teks_html(b.decode("utf-8", "ignore")); ext = ".html"
if len(teks.strip()) < 100:
    sys.exit("KOSONG/terlalu pendek (%d karakter)" % len(teks))
os.makedirs(os.path.join(MENTAH, kode), exist_ok=True)
nama = f"{kode}__p2_wb_{ts[:8]}_{label}"
n = 1
while os.path.exists(os.path.join(SH, nama + ".txt")):
    n += 1; nama = f"{kode}__p2_wb_{ts[:8]}_{label}_{n}"
open(os.path.join(MENTAH, kode, nama + ext), "wb").write(b)
sha = hashlib.sha256(b).hexdigest()
open(os.path.join(SH, nama + ".txt"), "w", encoding="utf-8").write(
    f"Sumber: https://web.archive.org/web/{ts}/{asli}\nArsip Wayback {ts[:4]}-{ts[4:6]}-{ts[6:8]}, diambil {time.strftime('%Y-%m-%d')}; bahan mentah: mentah/{kode}/{nama}{ext} sha256 {sha}\n\n{teks.strip()}\n")
print("TERSIMPAN", nama + ".txt", "|", len(teks), "karakter")
print(re.sub(r"\s+", " ", teks)[:600])
