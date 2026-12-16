import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Kebijakan Pengembalian — Kabarindong",
  description:
    "Mekanisme pengembalian kredit otomatis saat gagal dan prosedur refund pembelian paket kredit Kabarindong.",
};

export default function RefundPage() {
  return (
    <div className="mx-auto max-w-[920px] px-5 pb-24 pt-12 sm:px-8 sm:pt-16">
      <header className="max-w-2xl">
        <p className="text-sm text-ash-gray">Transparansi Kredit &amp; Pembayaran</p>
        <h1 className="font-editorial mt-3 text-[40px] leading-[1.2] tracking-[-0.015em] text-ink-black sm:text-[52px]">
          Kebijakan Pengembalian
        </h1>
        <p className="mt-4 text-[17px] leading-[1.5] text-slate-gray">
          Kami memastikan setiap transaksi kredit dan kuota API tercatat adil melalui mekanisme
          penahanan kredit atomik dan buku besar transaksi yang dapat diaudit.
        </p>
      </header>

      <div className="mt-12 space-y-6">
        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">
            1. Pengembalian Kredit Otomatis (Kegagalan Analisis)
          </h2>
          <p className="mt-3 text-[16px] leading-[1.6] text-ink-black/85">
            Saat Anda menjalankan analisis, 1 kredit ditahan sementara (<em>reserve</em>). Jika
            analisis gagal karena URL tidak valid, portal memblokir akses (HTTP 403/anti-bot),
            artikel terkena paywall, halaman bukan berita, teks di bawah 100 kata, bukan Bahasa
            Indonesia, timeout, atau gangguan internal server, kredit tersebut{" "}
            <strong>langsung dikembalikan secara otomatis</strong> ke saldo Anda. Penahanan
            kredit yang menggantung lebih dari 5 menit juga dilepaskan otomatis oleh sistem.
          </p>
        </section>

        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">
            2. Pengembalian Dana Pembelian Paket (Refund QRIS)
          </h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-[16px] leading-[1.6] text-ink-black/85">
            <li>
              Pengajuan pengembalian dana berlaku untuk pembelian paket kredit QRIS yang{" "}
              <strong>belum terpakai sama sekali</strong> dalam waktu maksimal{" "}
              <strong>7 hari kalender</strong> sejak pesanan disetujui, atau apabila terjadi
              kelebihan transfer / duplikasi pembayaran.
            </li>
            <li>
              Kredit yang sudah digunakan untuk analisis berhasil serta{" "}
              <strong>3 kredit bonus pendaftaran gratis</strong> tidak dapat diuangkan kembali.
            </li>
            <li>
              Pesanan berstatus <code>DITOLAK</code> karena nominal belum ditemukan di mutasi tidak
              memotong kredit maupun saldo akun Anda.
            </li>
          </ul>
        </section>

        <section className="rounded-[24px] bg-mist-gray p-6 sm:p-8">
          <h2 className="text-[20px] font-medium text-ink-black">3. Prosedur Pengajuan Refund</h2>
          <ol className="mt-3 list-decimal space-y-2 pl-5 text-[16px] leading-[1.6] text-ink-black/85">
            <li>
              Kirim email ke{" "}
              <a
                href="mailto:kabarindonglab@gmail.com"
                className="underline underline-offset-4 hover:opacity-75"
              >
                kabarindonglab@gmail.com
              </a>{" "}
              dengan subjek <code>[Refund] ORD-YYYYMMDD-XXXX</code>.
            </li>
            <li>
              Sertakan nomor pesanan (<code>ORD-...</code>), alamat email akun terdaftar, bukti
              transfer QRIS, alasan pengajuan, dan nomor rekening / dompet digital tujuan
              pengembalian.
            </li>
            <li>
              Tim operasional akan memeriksa buku besar kredit dan memproses pengembalian dalam
              waktu maksimal <strong>3×24 jam kerja</strong> setelah verifikasi lengkap.
            </li>
          </ol>
        </section>

        <div className="flex flex-wrap gap-3 pt-2">
          <Link
            href="/pricing/"
            className="inline-flex items-center rounded-full bg-ink-black px-5 py-2.5 text-[15px] text-paper-white hover:opacity-90 transition"
          >
            Lihat Paket Kredit
          </Link>
          <Link
            href="/terms/"
            className="inline-flex items-center rounded-full border border-ink-black px-5 py-2.5 text-[15px] text-ink-black hover:bg-fog-white transition"
          >
            Ketentuan Layanan
          </Link>
        </div>
      </div>
    </div>
  );
}
