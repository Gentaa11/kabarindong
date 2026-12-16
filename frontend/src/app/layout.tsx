import type { Metadata } from "next";
import Link from "next/link";
import { Inter, Source_Serif_4 } from "next/font/google";
import { AuthProvider } from "@/components/AuthProvider";
import { ColdStartBanner } from "@/components/ColdStartBanner";
import { Navbar } from "@/components/Navbar";
import "./globals.css";

const sourceSerif = Source_Serif_4({
  subsets: ["latin"],
  weight: ["400"],
  style: ["normal", "italic"],
  variable: "--font-signifier",
  display: "swap",
});

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-sohne",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Kabarindong — Analisis Sentimen Berita Online Bahasa Indonesia",
  description:
    "Platform analisis sentimen artikel berita Bahasa Indonesia berbasis TF-IDF + Linear SVM terkalibrasi dengan 8 konten analisis transparan.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id" className={`${sourceSerif.variable} ${inter.variable}`}>
      <body className="min-h-screen bg-paper-white text-ink-black antialiased flex flex-col">
        <AuthProvider>
          <ColdStartBanner />
          <Navbar />
          <main className="flex-1">{children}</main>
          <footer className="border-t border-hairline bg-fog-white">
            <div className="mx-auto flex max-w-[1200px] flex-col items-start justify-between gap-4 px-5 py-8 text-sm text-slate-gray sm:flex-row sm:items-center sm:px-8">
              <p>
                Kabarindong &middot; Proyek PjBL Analisis Sentimen Berita Bahasa Indonesia
              </p>
              <div className="flex flex-wrap items-center gap-6">
                <Link href="/terms/" className="hover:text-ink-black transition">
                  Ketentuan Layanan
                </Link>
                <Link href="/privacy/" className="hover:text-ink-black transition">
                  Kebijakan Privasi
                </Link>
                <Link href="/refund/" className="hover:text-ink-black transition">
                  Kebijakan Pengembalian
                </Link>
              </div>
            </div>
          </footer>
        </AuthProvider>
      </body>
    </html>
  );
}
