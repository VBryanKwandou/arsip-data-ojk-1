# Tugas L8 (5 Des 2026): isi `biaya` dan sisa isian entitas uji

Folder kerja: E:\Download\draf skripsi fintech ai agentic multiagent 18 nov 2026\13_penelitian_skripsi_des2026\01_entitas_uji
Simpan cache halaman ke cache_api\ (nama berkas dari URL). Skrip bantu taruh di folder lain (mis. ..\..\13_penelitian_skripsi_des2026\alat_L8\), bukan di cache_api.

## Arti isian
`biaya` = struktur biaya PENYELENGGARA (yang dibayar perusahaan): beban gaji/karyawan, beban teknologi/IT, beban pemasaran/akuisisi pengguna, beban umum dan administrasi, beban pokok pendapatan, beban penagihan, beban pendanaan, dsb.
BUKAN biaya yang ditagihkan ke peminjam atau pemberi dana (bunga, biaya layanan/platform/provisi/admin, denda). Itu pendapatan. Pengisian seperti itu sudah pernah dibuang; jangan diulang.

Boleh diisi bila salah satu ada:
1. Angka beban dari laporan keuangan perusahaan (PDF situs, arsip Wayback, salinan pihak ketiga, kutipan media yang menyebut laporan keuangan).
2. Pernyataan langsung pihak perusahaan (pendiri, direksi, juru bicara) di media atau situs resmi yang MENYEBUT komponen biayanya, walau tanpa angka (mis. "biaya terbesar kami adalah akuisisi pengguna dan teknologi"). Tulis jenis "langsung" dan sertakan kutipan persis.
3. Rumusan "disimpulkan" hanya bila kutipan sumber memuat fakta beban yang jelas (mis. jumlah karyawan + pernyataan beban gaji).
Tahun sumber bebas (2016-2026), asal milik entitas yang sama (cek nama PT; Crowdo ≠ Crowde).

## Cara yang BELUM dicoba (pakai dulu)
- Wayback CDX: `http://web.archive.org/cdx/search/cdx?url=<domain>/*&filter=mimetype:application/pdf&output=json&limit=500` dan juga filter urlkey berisi `laporan|keuangan|financial|annual|report`. Buka snapshot dengan `https://web.archive.org/web/<ts>id_/<url>` (akhiran id_ = berkas asli). PDF diubah ke teks dengan `pdftotext -layout` (ada di PATH) atau python pypdf.
- Halaman `/laporan-keuangan`, `/financial-report`, `/financial-statement`, `/tentang-kami/laporan-keuangan`, `/hubungan-investor` di situs live dan arsip. POJK 10/2022 mewajibkan penyelenggara memublikasikan laporan keuangan di situsnya.
- Situs yang diblokir Cloudflare (123dok, scribd, bisnis.com 403): coba Playwright (python -m playwright, Chromium headless; sudah terpasang) dengan user agent biasa, atau versi arsip Wayback dari URL itu, atau Google cache/Bing cache.
- Wawancara pendiri di media (dailysocial, techinasia, kontan, katadata, swa, marketeers, youngster.id, cnbcindonesia, bisnis) dengan kata kunci: "biaya operasional", "beban", "burn rate", "biaya akuisisi", "biaya terbesar", "efisiensi biaya", "PHK", "jumlah karyawan".
- Untuk anak usaha grup (Maucash = Astra WeLab Digital Arta/AWDA; OVO Finansial = PT Indonusa Bara Sejahtera, dulu Taralite): laporan tahunan induk (Astra International Tbk annual report, catatan entitas asosiasi/ventura bersama) bisa memuat rugi/beban AWDA.

## Format keluaran
Tulis `fakta_isi_lanjut_L8<x>.json`:
{"dicari_pada":"2026-12-05","kode":"L8x","entitas":[{"merek":"...","perusahaan":"PT ...","fakta":{"biaya":{"isi":"...","url":"...","kutipan":"kutipan persis dari teks sumber","tanggal_sumber":"YYYY-MM-DD","jenis":"langsung|disimpulkan"}},"masih_kosong":{"biaya":"apa saja yang dicoba (URL + hasil)"}}]}
Isian yang tidak ketemu JANGAN dikarang: catat di masih_kosong dengan daftar URL yang dicoba. Kutipan wajib benar-benar ada di teks yang kamu buka (simpan teksnya di cache_api agar bisa diaudit).
Jangan pernah menampilkan key/token. Jangan login ke situs apa pun. Jangan menghubungi siapa pun.
Laporan akhir ke saya: per entitas 1 baris (terisi/kosong, URL, kutipan pendek).
