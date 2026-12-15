# Panduan Anotasi Sentimen Berita Online Bahasa Indonesia — v1.0 (Kabarindong)

> Dokumen acuan resmi untuk sesi kalibrasi dan sprint anotasi 7 anggota tim di Google Sheets (`Dataset Anotasi Kabarindong`).  
> Setiap perubahan aturan hasil rapat kalibrasi **wajib** dicatat pada bagian **Log Keputusan** di akhir dokumen dan menaikkan nomor versi (`v1.1`, dst.).

---

## Bagian A — Tujuan

Dataset ini digunakan untuk melatih dan mengevaluasi model yang menentukan **polaritas isi** kalimat berita berbahasa Indonesia, serta (sebagai fitur tambahan pada tahap pengembangan lanjutan) **sentimen kalimat terhadap entitas** tertentu.

---

## Bagian B — Definisi Utama: Polaritas Isi Kalimat (Tugas 1)

> **Polaritas isi** adalah penilaian apakah **peristiwa, keadaan, atau informasi yang disampaikan oleh kalimat** merupakan sesuatu yang **baik** atau **buruk** bagi pihak yang terdampak atau bagi masyarakat umum, menurut sudut pandang **pembaca umum Indonesia yang wajar**.

Yang dinilai adalah **APA yang diberitakan**, bukan:

- ❌ pendapat pribadi atau afiliasi politik anotator,
- ❌ gaya bahasa/nada penulis (karena berita formal hampir selalu bernada objektif),
- ❌ kesan dari kalimat-kalimat lain di artikel yang sama.

---

## Bagian C — Label

| Label | Definisi | Kata Kunci Umum (hanya petunjuk, bukan aturan) |
|---|---|---|
| **POSITIF** | Kalimat menyampaikan keberhasilan, perbaikan, keuntungan, bantuan, prestasi, penyelesaian masalah, kabar menggembirakan, atau penegakan hukum yang berhasil | berhasil, meningkat (hal baik), juara, diresmikan, disalurkan, pulih, turun (hal buruk), ditangkap |
| **NEGATIF** | Kalimat menyampaikan kegagalan, kerugian, bencana, korban, konflik, pelanggaran, kejahatan, penurunan hal baik, kenaikan hal buruk, kritik, ancaman, atau keluhan | tewas, banjir, korupsi, anjlok, mengeluh, dikritik, gagal, waspada |
| **NETRAL** | Kalimat bersifat informatif/prosedural tanpa muatan baik atau buruk: jadwal, identitas, latar belakang, definisi, deskripsi, atau angka tanpa arah penilaian | digelar, pukul, berlokasi, menurut data, terdiri dari |
| **BUANG** | Bukan kalimat berita yang layak: boilerplate, caption foto, ajakan membaca, kalimat terpotong, iklan, kredit penulis | "Baca juga:", "Simak video berikut", "(Foto: ...)", "Editor: ..." |

Selain label, anotator mengisi **tingkat keyakinan** (`1` = ragu, `2` = cukup yakin, `3` = sangat yakin) dan **catatan** jika perlu.

---

## Bagian D — 20 Aturan Anotasi (`R1`–`R20`)

| Kode | Aturan | Contoh | Label |
|---|---|---|---|
| **R1** | **Nilai isi, bukan kata.** Jangan terpancing kata tertentu; pahami peristiwanya. | "Angka pengangguran berhasil ditekan hingga 4,8 persen." | POSITIF |
| **R2** | **Kalimat yang berdiri sendiri.** Nilai kalimat apa adanya. Judul artikel boleh dibaca hanya untuk memahami rujukan (misal "ia" merujuk siapa), **bukan** untuk mewarisi sentimennya. | Judul negatif, kalimat: "Rapat dimulai pukul 09.00 WIB." | NETRAL |
| **R3** | **Prosedural, jadwal, identitas, latar → NETRAL.** | "Sidang lanjutan akan digelar Senin depan di PN Jakarta Pusat." | NETRAL |
| **R4** | **Angka dan statistik: lihat arah dan maknanya.** Kenaikan hal baik/penurunan hal buruk → POSITIF; sebaliknya → NEGATIF; angka tanpa arah → NETRAL. | "Inflasi Oktober turun menjadi 2,1 persen." / "Jumlah penduduk kota itu 2,4 juta jiwa." | POSITIF / NETRAL |
| **R5** | **Kutipan: nilai isi yang dikutip**, bukan fakta bahwa seseorang berbicara. | "Menteri mengatakan ekonomi kuartal III tumbuh 5,2 persen." | POSITIF |
| **R6** | **Kalimat campuran: ikuti klausa utama.** Klausa setelah "namun/tetapi/meski demikian" umumnya menjadi inti. Jika benar-benar seimbang → NETRAL + catatan "campuran". | "Meski diguyur hujan, upacara berjalan lancar." | POSITIF |
| **R7** | **Kabar baik di tengah peristiwa buruk**: jika inti kalimat adalah kabar baiknya, beri POSITIF. | "Dalam kebakaran itu tidak ada korban jiwa." | POSITIF |
| **R8** | **Rencana, janji, program dengan tujuan baik → POSITIF**; **ancaman, peringatan, potensi bencana → NEGATIF.** | "Pemkot akan membangun 5 sekolah baru tahun depan." / "BMKG memperingatkan potensi banjir rob." | POSITIF / NEGATIF |
| **R9** | **Hukum & kriminal**: kalimat yang fokus pada **kejahatan/pelanggaran/kerugian** → NEGATIF; kalimat yang fokus pada **penindakan berhasil** (ditangkap, divonis, diungkap, uang negara dikembalikan) → POSITIF; status prosedural murni → NETRAL. | "Pelaku membobol rumah warga dan menggasak perhiasan." / "Polisi menangkap dua pelaku pembobolan." / "Sidang ditunda hingga pekan depan." | NEGATIF / POSITIF / NETRAL |
| **R10** | **Penetapan tersangka/dugaan pelanggaran terhadap pejabat → NEGATIF** (yang dominan adalah dugaan pelanggarannya). | "KPK menetapkan Bupati X sebagai tersangka suap." | NEGATIF |
| **R11** | **Olahraga**: kemenangan/prestasi subjek kalimat → POSITIF; kekalahan subjek → NEGATIF; hasil imbang/jadwal → NETRAL. | "Timnas U-23 kalah 0-2 dari Vietnam." | NEGATIF |
| **R12** | **Bencana, kecelakaan, kematian, penyakit, duka → NEGATIF**, termasuk ucapan belasungkawa. | "Presiden menyampaikan duka cita atas wafatnya korban." | NEGATIF |
| **R13** | **Penanganan, bantuan, pemulihan → POSITIF.** | "Pemerintah menyalurkan 10 ton beras kepada korban banjir." | POSITIF |
| **R14** | **Kritik, protes, keluhan, demonstrasi menentang → NEGATIF** (menggambarkan masalah/ketidakpuasan), terlepas dari setuju tidaknya anotator. | "Ratusan buruh berunjuk rasa menolak kenaikan iuran." | NEGATIF |
| **R15** | **Perspektif berbeda antar-kelompok**: ikuti dampak bagi **masyarakat umum/pihak yang disebut dalam kalimat**. Jika kalimat eksplisit menyebut pihak yang diuntungkan/dirugikan, ikuti kalimat. | "Harga gabah naik, petani menyambut gembira." / "Harga beras naik, warga mengeluh." | POSITIF / NEGATIF |
| **R16** | **Pertanyaan (termasuk judul bertanya)**: nilai implikasinya; jika tidak ada implikasi jelas → NETRAL. | "Benarkah stok vaksin akan habis bulan depan?" | NEGATIF |
| **R17** | **Sarkasme/ironi**: label sesuai makna sebenarnya. | "Hebat, jalan baru diperbaiki sudah berlubang lagi." | NEGATIF |
| **R18** | **Tokoh politik**: nilai peristiwanya, bukan tokohnya. Jangan biarkan preferensi politik memengaruhi. | "Gubernur meresmikan rumah sakit daerah." / "Gubernur dilaporkan ke Bawaslu." | POSITIF / NEGATIF |
| **R19** | **Pernyataan bantahan/klarifikasi**: nilai isi bantahannya. Bantahan atas tuduhan buruk umumnya NETRAL kecuali menyatakan hasil baik yang jelas. | "Kemenkes membantah adanya kasus baru." | NETRAL |
| **R20** | **Jika ragu** antara dua label, pilih yang paling sesuai, beri keyakinan = 1, dan tulis catatan. **Jangan menebak acak**; kalimat dengan keyakinan 1 akan dibahas di rapat kalibrasi. | – | – |

> [!NOTE]
> Aturan `R7`, `R9`, `R10`, dan `R15` adalah wilayah yang paling sering diperdebatkan. Keputusan di atas adalah keputusan awal tim. Jika rapat kalibrasi memutuskan berbeda, ubah aturan, naikkan versi panduan (`v1.1`), dan catat di **Log Keputusan** agar konsisten.

---

## Bagian E — Pohon Keputusan Tugas 1

```mermaid
flowchart TD
    A["Baca kalimat"] --> B{"Kalimat berita yang layak? Bukan boilerplate, caption, atau terpotong"}
    B -->|"Tidak"| BUANG["BUANG"]
    B -->|"Ya"| C{"Apakah kalimat menyampaikan peristiwa atau keadaan yang bernilai baik atau buruk?"}
    C -->|"Tidak: jadwal, identitas, latar, angka tanpa arah"| NET["NETRAL"]
    C -->|"Ya"| D{"Kalimat campuran?"}
    D -->|"Ya"| E["Ambil klausa utama, R6 dan R7"]
    D -->|"Tidak"| F{"Isi utama baik bagi pihak terdampak atau publik?"}
    E --> F
    F -->|"Baik: keberhasilan, bantuan, perbaikan, penindakan berhasil"| POS["POSITIF"]
    F -->|"Buruk: kerugian, bencana, pelanggaran, kritik, ancaman"| NEG["NEGATIF"]
    F -->|"Seimbang atau tidak jelas"| NET2["NETRAL + catatan, keyakinan 1"]
```

---

## Bagian F — Contoh Referensi (40 Kalimat)

| No | Kalimat | Label | Aturan |
|---|---|---|---|
| 1 | Timnas Indonesia lolos ke putaran final setelah menang 2-0. | POSITIF | R11 |
| 2 | Banjir merendam ratusan rumah warga dan menyebabkan dua orang meninggal. | NEGATIF | R12 |
| 3 | Rapat paripurna akan digelar pada Selasa pukul 10.00 WIB. | NETRAL | R3 |
| 4 | Ekspor nonmigas pada Oktober naik 7 persen dibanding bulan sebelumnya. | POSITIF | R4 |
| 5 | Nilai tukar rupiah melemah ke level Rp16.400 per dolar AS. | NEGATIF | R4 |
| 6 | Data BPS mencatat jumlah wisatawan mencapai 1,2 juta orang. | NETRAL | R4 (tanpa arah) |
| 7 | Jumlah kasus DBD menurun drastis dibanding tahun lalu. | POSITIF | R4 |
| 8 | Kepala dinas mengatakan pihaknya akan segera memperbaiki jalan rusak itu. | POSITIF | R5, R8 |
| 9 | Warga mengeluhkan pelayanan puskesmas yang lambat. | NEGATIF | R14 |
| 10 | Meski sempat tertunda, proyek jembatan akhirnya rampung. | POSITIF | R6 |
| 11 | Proyek jembatan rampung, tetapi biayanya membengkak dua kali lipat. | NEGATIF | R6 |
| 12 | Kebakaran melanda pasar, namun tidak ada korban jiwa. | POSITIF | R6, R7 |
| 13 | Polisi menangkap tiga tersangka pengedar narkoba di Medan. | POSITIF | R9 |
| 14 | Komplotan pencuri menggasak motor milik warga di parkiran masjid. | NEGATIF | R9 |
| 15 | Sidang perkara tersebut ditunda hingga pekan depan. | NETRAL | R9 |
| 16 | Terdakwa korupsi dana desa divonis enam tahun penjara. | POSITIF | R9 |
| 17 | KPK menetapkan Wali Kota X sebagai tersangka suap perizinan. | NEGATIF | R10 |
| 18 | BMKG mengimbau warga pesisir mewaspadai gelombang tinggi. | NEGATIF | R8 |
| 19 | Pemerintah berencana membangun 1.000 rumah layak huni bagi nelayan. | POSITIF | R8 |
| 20 | Presiden menyampaikan belasungkawa kepada keluarga korban. | NEGATIF | R12 |
| 21 | Relawan membagikan makanan kepada pengungsi gempa. | POSITIF | R13 |
| 22 | Ribuan mahasiswa berdemonstrasi menolak revisi undang-undang tersebut. | NEGATIF | R14 |
| 23 | Harga cabai naik, petani di Brebes meraup untung besar. | POSITIF | R15 |
| 24 | Harga cabai naik, ibu rumah tangga mengeluh. | NEGATIF | R15 |
| 25 | Benarkah tarif listrik akan naik tahun depan? | NEGATIF | R16 |
| 26 | Apa saja syarat mendaftar CPNS tahun ini? | NETRAL | R16 |
| 27 | Luar biasa, baru seminggu diresmikan, atap gedung itu sudah bocor. | NEGATIF | R17 |
| 28 | Gubernur meresmikan pasar tradisional yang telah direnovasi. | POSITIF | R18 |
| 29 | Anggota DPRD itu dilaporkan ke Badan Kehormatan atas dugaan pelanggaran etik. | NEGATIF | R18 |
| 30 | Pihak perusahaan membantah tudingan pencemaran sungai. | NETRAL | R19 |
| 31 | Menurut keterangan polisi, kecelakaan terjadi sekitar pukul 02.00 dini hari. | NEGATIF | R12 (inti: kecelakaan) |
| 32 | Gedung tersebut berlokasi di Jalan Sudirman Nomor 5. | NETRAL | R3 |
| 33 | Siswa SMA asal Bandung meraih medali emas olimpiade sains internasional. | POSITIF | R1 |
| 34 | Ribuan buruh terkena PHK akibat pabrik tutup. | NEGATIF | R1 |
| 35 | Ia menjabat sebagai kepala dinas sejak 2021. | NETRAL | R3 |
| 36 | Layanan kereta kembali normal setelah gangguan selama tiga jam. | POSITIF | R6, R13 |
| 37 | Pertandingan berakhir imbang 1-1. | NETRAL | R11 |
| 38 | Baca juga: Lima Fakta Banjir Bandang di Garut | BUANG | – |
| 39 | (Foto: Dok. Humas Pemkot) | BUANG | – |
| 40 | Kebijakan itu dinilai sejumlah ekonom berpotensi membebani UMKM. | NEGATIF | R8, R14 |

---

## Bagian G — Prosedur Anotasi & Kalibrasi Tim (7 Orang)

```mermaid
flowchart LR
    A["Pelatihan 30 menit: baca panduan"] --> B["Putaran kalibrasi: 100 kalimat, semua 7 anotator"]
    B --> C["Rapat: bahas ketidaksepakatan, revisi panduan ke v1.1"]
    C --> D["Cek ulang / kalibrasi lanjutan bila perlu"]
    D --> E{"Kappa minimal 0,61?"}
    E -->|"Belum"| C
    E -->|"Ya"| F["Anotasi utama: 2.500 Train/Val (ber-prelabel)"]
    F --> G["Test set 600 kalimat: 2 anotator independen TANPA prelabel"]
    G --> H["Adjudikasi konflik oleh anotator ketiga (Jalur 1 / Jalur 2)"]
    F --> I["Audit acak 5 persen setiap hari"]
```

- **Ukuran kesepakatan**: Cohen's Kappa untuk 2 anotator, Fleiss' Kappa untuk > 2 anotator. Interpretasi Landis & Koch (1977): `0,41–0,60` *moderate*, **`0,61–0,80` *substantial* (target wajib)**, `> 0,80` *almost perfect*.
- **Adjudikasi**: Kalimat dengan label berbeda pada Test Set diputuskan oleh anotator ketiga mengacu pada panduan ini.
- **Sesi kerja**: Maksimal 60–90 menit per sesi agar tidak lelah dan tetap konsisten.
- **Aturan Emas Google Sheets**: **DILARANG** mengubah atau menghapus kolom `raw_text` (kalimat mentah asli) dan `article_id`, agar dataset selalu bersih dan siap dipakai melatih IndoBERT di Upgrade 3 tanpa anotasi ulang.

---

## Bagian H — Format Data Google Sheets & Label Studio

| Kolom | Keterangan |
|---|---|
| `sentence_id` | ID unik kalimat |
| `article_id`, `url`, `portal`, `category` | Asal artikel berita (dipakai untuk split ketat berbasis `article_id`) |
| `position` | `title` / `lead` / `body` |
| `sentence_index` | Urutan kalimat dalam artikel (`0` = judul) |
| `title_context` | Judul artikel (hanya untuk konteks rujukan `R2`, bukan mewarisi sentimen) |
| `raw_text` | Teks kalimat mentah asli (wajib utuh, tanpa stemming/stopword removal) |
| `prelabel_auto` | Saran label otomatis (hanya di Tab `3_Train_Val_2500`; **WAJIB KOSONG / TIDAK ADA** di Tab `4_Test_600`) |
| `assigned_to` / `anotator_1`, `anotator_2` | Pembagian jatah anotator |
| `gold_label` | Label final (`POSITIF` / `NEGATIF` / `NETRAL` / `BUANG`) |
| `confidence` | Tingkat keyakinan (`1` / `2` / `3`) |
| `notes` | Catatan keraguan/kasus khusus |
| `guideline_version` | Versi panduan saat melabel (misal `v1.0`, `v1.1`) |

**Konfigurasi Opsional Label Studio (Tugas 1):**

```xml
<View>
  <Header value="Konteks judul: $title"/>
  <Text name="sentence" value="$text"/>
  <Choices name="polarity" toName="sentence" choice="single" required="true">
    <Choice value="POSITIF"/>
    <Choice value="NEGATIF"/>
    <Choice value="NETRAL"/>
    <Choice value="BUANG"/>
  </Choices>
  <Rating name="confidence" toName="sentence" maxRating="3"/>
  <TextArea name="notes" toName="sentence" placeholder="Catatan (opsional)"/>
</View>
```

---

## Log Keputusan Kalibrasi

Catat setiap revisi atau klarifikasi aturan yang disepakati saat sesi kalibrasi Hari ke-3 dan adjudikasi Hari ke-5:

| Tanggal | Kasus / Kalimat Pemicu | Keputusan Tim | Aturan Baru / Diubah | Versi |
|---|---|---|---|---|
| `[Hari 1]` | Inisialisasi panduan v1.0 | Mengadopsi 20 aturan `R1–R20` & 40 contoh referensi | Awal (`R1–R20`) | `v1.0` |
| `[Hari 3]` | `[Isi saat rapat kalibrasi 100 kalimat]` | `[Keputusan]` | `[Kode aturan]` | `v1.1` |
