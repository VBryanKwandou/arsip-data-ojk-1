# Cari di web lewat Brave Search dengan curl. Tidak membuka browser, jadi ringan untuk laptop yang sedang dipakai presentasi.
# Semua agen berbagi satu antrean: jarak antarpermintaan minimal 3 detik. Bila Brave membatasi (HTTP 429), semua agen
# beristirahat bersama sampai waktu yang dicatat di browser/brave_istirahat.txt. Selama istirahat, pakai alat WebSearch
# bawaan agen untuk menemukan URL, lalu ambil.py, tab.py, atau arsip.py untuk mengunduhnya.
# Bing dan DuckDuckGo tidak dipakai: DuckDuckGo tidak bisa dijangkau dari jaringan ini, dan Bing memberi hasil acak.
# Cetak judul, URL, cuplikan hasil teratas. Jejak pencarian dicatat ke browser/log_cari_agen.txt.
# Pakai: AGEN_ID=P4_n python -I cari.py "kata kunci" [jumlah=8]
import sys, os, time, urllib.parse, re, html, subprocess, collections, msvcrt
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
q = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
INFRA = re.compile(r"brave\.com|w3\.org|schema\.org|googleapis|gstatic|cloudflare|jsdelivr|unpkg", re.I)
ANTRE = os.path.join(K, "browser", "brave_jeda.txt")
ISTIRAHAT = os.path.join(K, "browser", "brave_istirahat.txt")


def bersih(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def curl(u, t=20):
    r = subprocess.run(["curl", "-s", "-L", "--compressed", "-m", str(t), "-A", UA, "-H", "Accept-Language: id-ID,id;q=0.9,en;q=0.8",
                        "-w", "\n%{http_code}", u], capture_output=True)
    b = r.stdout; i = b.rfind(b"\n")
    kode = b[i + 1:].decode("ascii", "ignore").strip()
    return b[:i].decode("utf-8", "ignore"), (int(kode) if kode.isdigit() else 0)


def baca_angka(p):
    try:
        return float(open(p, encoding="ascii").read().split()[0])
    except Exception:
        return 0.0


def giliran():
    # Antrean bersama antaragen: kunci berkas, tunggu jarak 3 detik sejak permintaan terakhir.
    f = open(ANTRE, "a+b")
    while True:
        try:
            f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); break
        except OSError:
            time.sleep(0.3)
    try:
        f.seek(0); t = float((f.read().decode("ascii", "ignore").split() or ["0"])[0])
    except ValueError:
        t = 0.0
    tunggu = t + 3.0 - time.time()
    if tunggu > 0:
        time.sleep(min(tunggu, 10))
    f.seek(0); f.truncate(); f.write(("%.3f" % time.time()).encode()); f.flush()
    f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1); f.close()


def lepas_go(href, situs):
    # Brave menyamarkan sebagian tautan (/go/v1/...). Halaman itu memuat URL tujuan; ambil yang cocok dengan situsnya.
    if not href.startswith("/go/v1/"):
        return href
    h, kode = curl("https://search.brave.com" + href, 15)
    urls = [u.rstrip(".,);") for u in re.findall(r"https?://[^\"'<>\s\\]+", h) if not INFRA.search(urllib.parse.urlparse(u).netloc)]
    if situs:
        urls = [u for u in urls if urllib.parse.urlparse(u).netloc.lower().endswith(situs.lower().replace("www.", ""))] or urls
    return collections.Counter(urls).most_common(1)[0][0] if urls else ""


def brave():
    sampai = baca_angka(ISTIRAHAT)
    if sampai > time.time():
        raise RuntimeError("Brave sedang membatasi permintaan; istirahat bersama sampai %s" % time.strftime("%H:%M:%S", time.localtime(sampai)))
    giliran()
    h, kode = curl("https://search.brave.com/search?q=" + urllib.parse.quote(q) + "&source=web", 25)
    if kode == 429 or (kode == 200 and "captcha" in h[:20000].lower() and 'data-type="web"' not in h):
        sampai = time.time() + 300
        open(ISTIRAHAT, "w", encoding="ascii").write("%.0f" % sampai)
        raise RuntimeError("Brave membatasi permintaan (HTTP %s); semua agen istirahat sampai %s" % (kode, time.strftime("%H:%M:%S", time.localtime(sampai))))
    if kode != 200:
        raise RuntimeError("Brave HTTP %s" % kode)
    hasil = []
    for blok in re.split(r'<div class="snippet[^"]*"[^>]*data-type="web"', h)[1:]:
        a = re.search(r'<a href="([^"]+)"', blok)
        t = re.search(r'class="title[^"]*"[^>]*title="([^"]*)"', blok)
        c = re.search(r"<cite[^>]*>(.*?)</cite>", blok, re.S)
        g = blok.find("generic-snippet")
        s = bersih(blok[g:g + 2500].split(">", 1)[-1])[:400] if g >= 0 else ""
        if not a:
            continue
        situs = ""
        if c:
            m = re.search(r"https?://\s*([^\s›]+)", bersih(c.group(1)))
            situs = m.group(1) if m else ""
        hasil.append([bersih(t.group(1)) if t else "", html.unescape(a.group(1)), s, situs])
    hasil = hasil[:n]
    with ThreadPoolExecutor(4) as ex:
        urls = list(ex.map(lambda x: lepas_go(x[1], x[3]), hasil))
    return [(t, u, s) for (t, _, s, _), u in zip(hasil, urls) if u]


out, galat = [], ""
try:
    out = brave()
except Exception as e:
    galat = str(e)[:200]
for i, (t, h, s) in enumerate(out[:n], 1):
    print(f"{i}. {t}\n   {h}\n   {s[:220]}")
if not out:
    print("TIDAK ADA HASIL" + (" (" + galat + ")" if galat else "") +
          "\nSaran: pakai alat WebSearch bawaan agen untuk menemukan URL, lalu unduh dengan ambil.py, tab.py, atau arsip.py.")
else:
    print("(mesin: brave)")
with open(os.path.join(K, "browser", "log_cari_agen.txt"), "a", encoding="utf-8") as f:
    f.write(time.strftime("%Y-%m-%d %H:%M") + "\t" + q + "\t" + ("brave" if out else "-") + "\t" + " | ".join(h for _, h, _ in out[:n]) + "\n")
