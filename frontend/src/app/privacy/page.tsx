import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Kebijakan Privasi — Kabarindong",
  description:
    "Kebijakan perlindungan data pribadi Kabarindong sesuai prinsip UU PDP No. 27 Tahun 2022.",
};

export default function PrivacyPage() {
  return (
    <div className="mx-auto max-w-[920px] px-5 pb-24 pt-12 sm:px-8 sm:pt-16">
      <header className="max-w-2xl">
        <p className="text-sm text-ash-gray">
          Perlindungan Data Pribadi &middot; Acuan UU No. 27 Tahun 2022 (UU PDP)
        </p>
        <h1 className="font-editorial mt-3 text-[40px] leading-[1.2] tracking-[-0.015em] text-ink-black sm:text-[52px]">
          Kebijakan Privasi
        </h1>
        <p className="mt-4 text-[17px] leading-[1.5] text-slate-gray">
          Kabarindong berkomitmen menjaga privasi data pengguna dan menghormati hak cipta portal
          berita Indonesia sesuai prinsip Undang-Undang Pelindungan Data Pribadi (UU PDP No. 27
          Tahun 2022).
        </p>
      </header>

      <div className="mt-12 space-y-6">
        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">1. Data yang Kami Kumpulkan</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-[16px] leading-[1.6] text-ink-black/85">
            <li>
              <strong>Data Akun</strong>: alamat email, nama tampilan, dan penyedia autentikasi
              (Email atau Google OAuth) yang dikelola melalui Supabase Auth.
            </li>
            <li>
              <strong>Riwayat Analisis</strong>: URL kanonik (atau tipe input teks manual), judul,
              nama portal, hasil analisis sentimen terstruktur (K1–K8), serta cuplikan kalimat
              terbatas maksimal <strong>240 karakter per kalimat</strong>.
            </li>
            <li>
              <strong>Data Transaksi &amp; Mitra API</strong>: nomor pesanan QRIS, nominal bayar,
              bukti pembayaran opsional (disimpan pada bucket Storage privat), nama organisasi
              mitra, dan hash SHA-256 kunci API (kunci mentah tidak pernah disimpan).
            </li>
          </ul>
        </section>

        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">
            2. Kebijakan Retensi Teks &amp; Kepatuhan Hak Cipta
          </h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-[16px] leading-[1.6] text-ink-black/85">
            <li>
              <strong>Teks berita penuh tidak pernah disimpan secara permanen</strong> di tabel
              riwayat dan tidak pernah dipublikasikan ulang secara terbuka.
            </li>
            <li>
              Cache hasil ekstraksi pada tabel <code>analysis_cache</code> memiliki masa berlaku
              ketat <strong>TTL 24 jam</strong> dan dihapus otomatis oleh tugas pemeliharaan harian.
            </li>
            <li>
              Panel cuplikan kalimat ber-highlight (K4) bersifat <strong>privat</strong> dan hanya
              dapat dibuka oleh pemilik akun atau organisasi Partner API yang bersangkutan.
            </li>
          </ul>
        </section>

        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">3. Keamanan &amp; Isolasi Akses</h2>
          <p className="mt-3 text-[16px] leading-[1.6] text-ink-black/85">
            Seluruh komunikasi menggunakan enkripsi HTTPS/TLS. Akses langsung ke basis data
            diblokir dengan kebijakan Row Level Security (RLS) <em>deny-all</em>; seluruh
            permintaan data melewati API FastAPI dengan pemeriksaan kepemilikan objek (anti-IDOR).
            Log server terstruktur tidak mencatat token JWT, kunci API mentah, kata sandi, ataupun
            isi artikel berita penuh.
          </p>
        </section>

        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">4. Hak Pemilik Data Pribadi</h2>
          <p className="mt-3 text-[16px] leading-[1.6] text-ink-black/85">
            Sesuai UU PDP No. 27 Tahun 2022, Anda berhak meminta akses, koreksi, atau penghapusan
            akun dan riwayat analisis Anda kapan saja dengan menghubungi admin melalui email resmi{" "}
            <a
              href="mailto:kabarindonglab@gmail.com"
              className="underline underline-offset-4 hover:opacity-75"
            >
              kabarindonglab@gmail.com
            </a>
            .
          </p>
        </section>

        <div className="flex flex-wrap gap-3 pt-2">
          <Link
            href="/terms/"
            className="inline-flex items-center rounded-full bg-ink-black px-5 py-2.5 text-[15px] text-paper-white hover:opacity-90 transition"
          >
            Ketentuan Layanan
          </Link>
          <Link
            href="/refund/"
            className="inline-flex items-center rounded-full border border-ink-black px-5 py-2.5 text-[15px] text-ink-black hover:bg-fog-white transition"
          >
            Kebijakan Pengembalian
          </Link>
        </div>
      </div>
    </div>
  );
}
