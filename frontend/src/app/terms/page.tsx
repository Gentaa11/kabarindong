import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Ketentuan Layanan — Kabarindong",
  description:
    "Syarat dan ketentuan penggunaan platform analisis sentimen berita online Bahasa Indonesia Kabarindong.",
};

export default function TermsPage() {
  return (
    <div className="mx-auto max-w-[920px] px-5 pb-24 pt-12 sm:px-8 sm:pt-16">
      <header className="max-w-2xl">
        <p className="text-sm text-ash-gray">Dokumen Legal &middot; Terakhir diperbarui 16 Desember 2026</p>
        <h1 className="font-editorial mt-3 text-[40px] leading-[1.2] tracking-[-0.015em] text-ink-black sm:text-[52px]">
          Ketentuan Layanan
        </h1>
        <p className="mt-4 text-[17px] leading-[1.5] text-slate-gray">
          Ketentuan ini mengatur penggunaan situs web B2C dan REST API B2B Kabarindong.
          Dengan mendaftar atau menggunakan layanan, Anda menyetujui seluruh poin di bawah ini.
        </p>
      </header>

      <div className="mt-12 space-y-6">
        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">
            1. Status Proyek Akademik &amp; Batasan Ketersediaan
          </h2>
          <p className="mt-3 text-[16px] leading-[1.6] text-ink-black/85">
            Kabarindong adalah produk perangkat lunak yang dikembangkan dalam kerangka Proyek
            Berbasis Pembelajaran (PjBL) akademik dan dijalankan pada infrastruktur hemat biaya.
            Layanan disediakan sebagaimana adanya (<em>as-is</em>) tanpa jaminan tingkat layanan
            (SLA) 99,9% dan dapat mengalami waktu jeda awal (<em>cold start</em>) saat server
            sedang tidak aktif.
          </p>
        </section>

        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">
            2. Definisi Sentimen (Polaritas Peristiwa)
          </h2>
          <p className="mt-3 text-[16px] leading-[1.6] text-ink-black/85">
            Label <strong>Positif</strong>, <strong>Netral</strong>, dan <strong>Negatif</strong>{" "}
            yang dihasilkan model mengukur <strong>polaritas peristiwa yang diberitakan</strong>{" "}
            pada tingkat kalimat, kemudian diagregasi ke tingkat artikel. Hasil analisis bukan
            merupakan verifikasi kebenaran fakta, penilaian editorial media, rekomendasi investasi,
            maupun opini hukum.
          </p>
        </section>

        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">
            3. Aturan Akun, Kredit &amp; Kuota API
          </h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-[16px] leading-[1.6] text-ink-black/85">
            <li>
              Setiap akun Web yang terverifikasi email atau Google OAuth menerima{" "}
              <strong>3 kredit gratis</strong> satu kali seumur akun.
            </li>
            <li>
              <strong>Kredit hanya dipotong saat analisis berhasil.</strong> Jika validasi URL 8
              lapis, pengambilan halaman, atau pemrosesan sistem gagal, kredit yang ditahan
              otomatis dikembalikan (<code>credit_charged: false</code>).
            </li>
            <li>
              Analisis ulang terhadap URL kanonik yang sama oleh akun yang sama dalam rentang{" "}
              <strong>24 jam</strong> dilayani dari cache dengan biaya <strong>0 kredit</strong>.
            </li>
            <li>
              Membuka kembali hasil analisis melalui halaman{" "}
              <Link href="/history/" className="underline underline-offset-4 hover:opacity-75">
                Riwayat Analisis
              </Link>{" "}
              tidak memotong kredit.
            </li>
            <li>
              Pembayaran paket kredit dilakukan secara manual via QRIS usaha mikro dan diverifikasi
              admin pada jam operasional <strong>08.00–21.00 WIB (maks. 1×24 jam)</strong>. Tidak
              ada pemberian kredit bonus sementara sebelum mutasi terkonfirmasi.
            </li>
          </ul>
        </section>

        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">
            4. Larangan Penyalahgunaan Layanan
          </h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-[16px] leading-[1.6] text-ink-black/85">
            <li>
              Dilarang menggunakan alamat jaringan internal, loopback, atau metadata cloud untuk
              mencoba serangan SSRF terhadap infrastruktur server.
            </li>
            <li>
              Dilarang menyalahgunakan Partner API untuk melakukan <em>crawling</em> massal,
              menyebarkan disinformasi, atau mengakali batas rate limit dan sistem autentikasi.
            </li>
            <li>
              Kabarindong tidak mengakali paywall atau CAPTCHA portal berita; pengguna yang
              memiliki akses sah terhadap teks artikel dapat menggunakan tab Input Teks Manual.
            </li>
          </ul>
        </section>

        <section className="rounded-[24px] bg-blush-peach p-6 text-sienna-brown sm:p-8">
          <h2 className="text-[20px] font-medium">5. Kontak &amp; Dokumen Terkait</h2>
          <p className="mt-2 text-[16px] leading-[1.6] opacity-90">
            Pertanyaan mengenai ketentuan layanan dapat dikirimkan ke{" "}
            <a
              href="mailto:kabarindonglab@gmail.com"
              className="underline underline-offset-4 hover:opacity-75"
            >
              kabarindonglab@gmail.com
            </a>
            . Baca juga dokumen terkait di bawah ini.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Link
              href="/privacy/"
              className="inline-flex items-center rounded-full bg-ink-black px-5 py-2.5 text-[15px] text-paper-white hover:opacity-90 transition"
            >
              Kebijakan Privasi
            </Link>
            <Link
              href="/refund/"
              className="inline-flex items-center rounded-full border border-sienna-brown px-5 py-2.5 text-[15px] text-sienna-brown hover:bg-paper-white/40 transition"
            >
              Kebijakan Pengembalian
            </Link>
          </div>
        </section>
      </div>
    </div>
  );
}
