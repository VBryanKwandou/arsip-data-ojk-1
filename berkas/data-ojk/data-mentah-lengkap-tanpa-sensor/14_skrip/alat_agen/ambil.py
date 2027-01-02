# Ambil satu halaman/PDF untuk entitas KODE: coba curl dulu, bila diblokir pakai Chrome asli (Playwright).
# Simpan teks ke sumber_halaman/<KODE>__p2_<label>.txt (baris 1 "Sumber: <url>", baris 2 tanggal akses)
# dan bahan mentah (HTML/PDF asli) ke mentah/<KODE>/. Cetak nama berkas + cuplikan.
# Pakai: python -I ambil.py <KODE> <URL> [label]
import sys, os, re, time, subprocess, html, hashlib, urllib.parse
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desktop2
DI_D2 = desktop2.jalankan_di_desktop2()  # Chrome berjendela hanya di desktop tersembunyi AgenDesktop2; selain itu headless
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = os.path.join(K, "sumber_halaman"); MENTAH = os.path.join(K, "mentah")
kode, url = sys.argv[1].upper(), sys.argv[2]
label = re.sub(r"[^a-z0-9]+", "_", (sys.argv[3] if len(sys.argv) > 3 else urllib.parse.urlparse(url).path or "beranda").lower()).strip("_")[:50] or "beranda"
if not re.fullmatch(r"[SGAX]\d{3}", kode):
    sys.exit("KODE harus seperti S012, G007, A001, atau X012")
HARI = time.strftime("%Y-%m-%d")
# Halaman proteksi/captcha tidak boleh disimpan sebagai sumber. Captcha tidak dilewati.
BLOK = (r"captcha|cf-browser-verification|just a moment|access denied|akses ditolak|request rejected|enable javascript|"
        r"attention required|verify you are human|checking your browser|sistem proteksi|bukan robot|not a robot|"
        r"pencarian belum dapat diproses|performance & security by cloudflare")

def teks_html(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|tr|td|th|section|article|span)>", "\n", h)
    h = html.unescape(re.sub(r"<[^>]+>", " ", h))
    h = re.sub(r"[ \t\r\f\v\xa0]+", " ", h)
    return re.sub(r"\n\s*\n+", "\n", h).strip()

def pdf_teks(b):
    import fitz
    d = fitz.open(stream=b, filetype="pdf"); t = "\n".join(p.get_text() for p in d); n = len(d); d.close()
    return t, n

def curl(u):
    r = subprocess.run(["curl", "-s", "-L", "--compressed", "-m", "60", "-A",
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
                        "-w", "\n%{http_code} %{url_effective}", u], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None, None, 0
    b = r.stdout
    i = b.rfind(b"\n")
    tail = b[i + 1:].decode("utf-8", "ignore").split(" ", 1)
    code = int(tail[0]) if tail[0].isdigit() else 0
    return b[:i], (tail[1] if len(tail) > 1 else u), code

def chrome(u):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        jatah = desktop2.jatah_chrome(K)  # maksimal 2 Chrome agen sekaligus di seluruh laptop
        br = p.chromium.launch(channel="chrome", headless=not DI_D2, args=["--window-size=1200,900"] + desktop2.ARGS_HEMAT)
        ctx = br.new_context(locale="id-ID", accept_downloads=True)
        pg = ctx.new_page()
        try:
            resp = pg.goto(u, timeout=60000, wait_until="domcontentloaded")
            time.sleep(4)
            ct = (resp.headers.get("content-type", "") if resp else "")
            if "pdf" in ct.lower():
                b = resp.body(); fin = pg.url; br.close(); return b, fin, "pdf"
            body = pg.inner_text("body"); raw = pg.content(); fin = pg.url
        finally:
            try: br.close()
            except Exception: pass
        return (raw.encode("utf-8"), fin, body)

b, fin, code = curl(url)
jenis, teks, raw = "", "", b or b""
if b and b[:5] == b"%PDF-":
    jenis = "pdf"; teks, hal = pdf_teks(b)
elif b and code < 400:
    s = b.decode("utf-8", "ignore")
    teks = teks_html(s)
    blok = re.search(BLOK, s[:6000], re.I) or (len(teks) < 4000 and re.search(BLOK, teks, re.I))
    if len(teks) < 400 or blok:
        teks = ""
    else:
        jenis = "html"
if not teks:
    try:
        r = chrome(url)
        if r[2] == "pdf":
            raw, fin = r[0], r[1]; jenis = "pdf"; teks, hal = pdf_teks(raw)
        else:
            raw, fin, teks = r[0], r[1], r[2]; jenis = "html (Chrome)"
    except Exception as e:
        sys.exit("GAGAL ambil %s : %s" % (url, str(e)[:200]))
if teks and len(teks) < 4000 and re.search(BLOK, teks, re.I):
    sys.exit("TERBLOKIR: %s menampilkan halaman proteksi/captcha (%d karakter); tidak disimpan. "
             "Captcha tidak boleh dilewati: catat di penelusuran, lalu coba arsip Wayback (arsip.py) atau sumber lain." % (url, len(teks)))
# Putaran 18c: PDF pindaian (tanpa lapisan teks) tetap disimpan sebagai bahan mentah untuk OCR luring; teksnya diberi penanda.
if jenis == "pdf" and raw[:5] == b"%PDF-" and (not teks or len(teks.strip()) < 100):
    try:
        _hal = pdf_teks(raw)[1]
    except Exception:
        _hal = 0
    if _hal > 0:
        teks = ("[PDF berupa gambar tanpa lapisan teks (%d halaman); perlu OCR luring. Isi belum bisa dikutip dari berkas ini "
                "sebelum OCR dijalankan oleh pemberi tugas.]" % _hal)
if not teks or len(teks.strip()) < 100:
    sys.exit("KOSONG/terlalu pendek: %s (%d karakter)" % (url, len(teks or "")))
if jenis == "pdf" and b"%%EOF" not in raw[-2048:]:
    print("PERINGATAN: PDF tidak diakhiri %%EOF (kemungkinan terpotong); catat di penelusuran.")
os.makedirs(os.path.join(MENTAH, kode), exist_ok=True)
nama = f"{kode}__p2_{label}"
n = 1
while os.path.exists(os.path.join(SH, nama + ".txt")):
    n += 1; nama = f"{kode}__p2_{label}_{n}"
ext = ".pdf" if jenis == "pdf" else ".html"
open(os.path.join(MENTAH, kode, nama + ext), "wb").write(raw)
sha = hashlib.sha256(raw).hexdigest()
open(os.path.join(SH, nama + ".txt"), "w", encoding="utf-8").write(
    f"Sumber: {fin or url}\nDiakses langsung: {HARI} ({jenis}); bahan mentah: mentah/{kode}/{nama}{ext} sha256 {sha}\n\n{teks.strip()}\n")
print("TERSIMPAN", nama + ".txt", "|", jenis, "|", len(teks), "karakter |", fin or url)
print(re.sub(r"\s+", " ", teks)[:600])
