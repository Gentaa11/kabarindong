# Offline HTML Fixtures (`T09` — Jalur 7)

Kumpulan halaman HTML offline bebas hak cipta untuk pengujian deterministik scraper 8 lapis (`T13`) dan security/integration test (`T16`) tanpa bergantung pada koneksi internet.

| File | Skenario Uji | Ekspektasi L7–L8 |
|---|---|---|
| `valid_detik.html` | Artikel berita Indonesia ≥ 250 kata + canonical + JSON-LD + boilerplate `"Baca juga:"` | Lolos ekstraksi & Bahasa Indonesia |
| `valid_kompas.html` | Artikel berita Indonesia ≥ 250 kata + canonical + JSON-LD + boilerplate `"Simak breaking news..."` | Lolos ekstraksi & Bahasa Indonesia |
| `valid_antara.html` | Artikel berita Indonesia netral ≥ 220 kata berisi singkatan (`dr.`, `H.`, `No.`, `Rp2,5`, `1.500`) | Lolos ekstraksi, Bahasa Indonesia & uji segmenter |
| `homepage_index.html` | Halaman beranda / daftar link pendek (`og:type=website`) | `NOT_AN_ARTICLE` |
| `video_page.html` | Halaman `/video/` dengan `<video>` & caption singkat | `NOT_AN_ARTICLE` |
| `too_short.html` | Artikel valid secara struktur tetapi isi < 100 kata | `CONTENT_TOO_SHORT` |
| `english_news.html` | Artikel berita Bahasa Inggris ≥ 220 kata | `NOT_INDONESIAN` |
| `paywall_page.html` | JSON-LD `"isAccessibleForFree": false` & gerbang pelanggan premium | `PAYWALLED` |
| `js_shell.html` | Kerangka SPA React kosong (`<div id="root"></div>` + `<noscript>`) | `JS_REQUIRED` |
