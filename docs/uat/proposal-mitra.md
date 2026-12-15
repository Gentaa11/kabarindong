# Proposal Kerja Sama Uji Coba Pengguna (*User Acceptance Testing*) — Kabarindong

**Judul Sistem:** **Kabarindong** — Platform Analisis Sentimen Berita Online Bahasa Indonesia (Web & Partner REST API)  
**Pelaksana:** Tim Project-Based Learning (PjBL) Mahasiswa — `[Isi Nama Program Studi / Fakultas / Universitas]`  
**Tujuan Surat:** Undangan Kemitraan Uji Coba (*User Acceptance Testing* / UAT) Tanpa Biaya  

---

## 1. Latar Belakang & Permasalahan

Setiap hari, ratusan hingga ribuan artikel berita online berbahasa Indonesia diterbitkan lintas portal mengenai kebijakan publik, layanan kampus/instansi, isu sosial, maupun reputasi lembaga. Bagi unit **Humas, Media Kampus (LPM), Program Studi Ilmu Komunikasi, maupun Instansi Publik (Diskominfo)**, memantau apakah pemberitaan suatu topik cenderung **Positif, Netral, atau Negatif** masih sering dilakukan secara manual dengan membaca artikel satu per satu—proses yang memakan waktu, sulit diukur secara konsisten, dan tidak menyediakan visualisasi tren atau kata pemicu sentimen secara cepat.

Di sisi lain, layanan *media monitoring* komersial umumnya berbiaya tinggi dan dirancang untuk korporasi besar, sehingga belum terjangkau untuk kebutuhan akademik, riset mahasiswa, maupun pemantauan harian unit kampus/instansi daerah.

---

## 2. Solusi yang Dikembangkan: **Kabarindong**

Kami mengembangkan **Kabarindong**, sebuah aplikasi web dan REST API untuk menganalisis sentimen artikel berita online berbahasa Indonesia secara **transparan, terukur, dan berbasis model pembelajaran mesin (*Natural Language Processing*)** yang dilatih khusus pada korpus berita Indonesia.

### Fitur Utama yang Dapat Dicoba Mitra:
1. **Analisis Instan dari URL Berita atau Teks Manual**: Cukup menempelkan tautan artikel berita (dilengkapi validasi URL 8 lapis) atau menyalin teks berita manual.
2. **8 Konten Analisis Mendalam (`K1–K8`)**:
   - **Ringkasan Sentimen Artikel (`K1`)**: Label sentimen utama, skor *Net Tone*, intensitas sentimen, tingkat keyakinan model, serta indikator berita *Campuran* (*Mixed*) dan *Keyakinan Rendah*.
   - **Distribusi & Alur Sentimen (`K2–K3`)**: Grafik proporsi kalimat Positif/Netral/Negatif serta grafik pergerakan sentimen dari judul hingga paragraf akhir.
   - **Keterjelasan / *Explainability* (`K5–K6`)**: Daftar kata/frasa pemicu sentimen Positif vs Negatif dan kutipan kalimat yang paling mewakili tiap sentimen.
   - **Analisis Leksikal & Wordcloud (`K7`)**: Top 15 kata, Bigram, Trigram, dan Wordcloud per kelas sentimen.
   - **Cuplikan Kalimat Ber-highlight & Riwayat (`K4, K8`)**: Tampilan hasil yang tersimpan di riwayat akun dan dapat dibuka ulang kapan saja tanpa mengurangi kuota.
3. **Partner REST API (`/v1`)**: Dokumentasi interaktif OpenAPI/Swagger bagi mitra teknis yang ingin mengintegrasikan analisis sentimen berita langsung ke dashboard internal mereka.

---

## 3. Ruang Lingkup & Jadwal Kemitraan UAT

Kami mengundang Bapak/Ibu atau perwakilan unit sebagai **Mitra Uji Coba (UAT)** dengan keterlibatan yang ringan dan **sepenuhnya gratis (tanpa komitmen biaya apa pun)**:

| Tahap | Estimasi Waktu | Aktivitas |
|---|---|---|
| **1. Konfirmasi Kesediaan** | Minggu 1–2 | Persetujuan informal / surat kesediaan singkat (LoI) dan penentuan 1–3 perwakilan penguji dari mitra |
| **2. Sesi Uji Coba Terpandu (UAT)** | Minggu 3 *(Hari 19–20, durasi ±30–45 menit, daring atau luring)* | Mitra mencoba langsung 5–7 artikel berita nyata relevan dengan bidang mitra melalui website Kabarindong (dan opsional mencoba REST API) |
| **3. Pengisian Kuesioner SUS & Masukan** | ±10 menit pasca uji coba | Pengisian kuesioner standar *System Usability Scale* (10 pertanyaan singkat) serta saran perbaikan fitur |

---

## 4. Manfaat Langsung bagi Mitra

1. **Akses Uji Coba Gratis dengan Kuota Khusus**: Perwakilan mitra mendapatkan akun uji coba dengan kredit analisis tambahan gratis (dan opsi akses *API Sandbox* 100 permintaan/bulan bila berminat mencoba API).
2. **Laporan Ringkas Uji Coba**: Mitra menerima rangkuman hasil analisis sentimen dari contoh pemberitaan yang diuji selama sesi UAT.
3. **Pengaruh Langsung pada Pengembangan Produk**: Masukan dari praktisi Humas/Komunikasi/Media menjadi prioritas perbaikan antarmuka dan akurasi model kami.
4. **Apresiasi Akademik**: Nama instansi/unit mitra (atas izin tertulis) dicantumkan sebagai Mitra UAT pada laporan resmi proyek PjBL 6 mata kuliah.

---

## 5. Etika Data, Privasi & Hak Cipta Berita

* **Kepatuhan Privasi (UU PDP No. 27/2022)**: Sistem hanya menyimpan akun email untuk autentikasi dan riwayat analisis milik akun yang bersangkutan; data tidak dijual atau dibagikan ke pihak ketiga.
* **Penghormatan Hak Cipta Portal Berita**: Kabarindong **tidak menerbitkan ulang artikel penuh**—sistem hanya menyimpan cuplikan kalimat privat (maks. 240 karakter) beserta tautan kembali ke portal berita asli, serta menghormati artikel berbayar (*paywall*) maupun pembatasan otomatis portal sumber.
* **Transparansi Akademik**: Sebagai sistem tahap awal (*Tahap 0*) karya mahasiswa, hasil analisis disediakan sebagai alat bantu pemantauan dan evaluasi, bukan pengganti pertimbangan redaksional/profesional.

---

## 6. Kontak & Lembar Kesediaan Singkat

Apabila Bapak/Ibu berkenan mendukung kegiatan uji coba ini, silakan menghubungi koordinator tim kami:

* **Nama Koordinator (Jalur 1)**: `[Isi Nama Lengkap]`
* **NIM / Program Studi**: `[Isi NIM & Prodi]`
* **Email**: `kabarindonglab@gmail.com` *(atau email koordinator)*
* **WhatsApp**: `[Isi Nomor WhatsApp]`
* **Repositori Terbuka**: `https://github.com/Gentaa11/kabarindong`

---

### Konfirmasi Kesediaan Mitra *(Opsional untuk ditandatangani / dibalas via email atau pesan resmi)*

> Dengan ini kami dari **`[Nama Instansi / Unit / Prodi / LPM]`** menyatakan bersedia berpartisipasi sebagai **Mitra Uji Coba (*User Acceptance Testing*)** sistem **Kabarindong** tanpa biaya pada periode `[Isi Tanggal Minggu ke-3]`.
>
> - **Nama Perwakilan / Jabatan**: `........................................`  
> - **Tanggal**: `........................................`  
> - **Tanda Tangan / Persetujuan**: `........................................`
