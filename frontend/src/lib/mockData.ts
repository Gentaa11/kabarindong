import type {
  AnalysisResponse,
  OrderDetailResponse,
  PaginatedHistoryResponse,
  PlanItem,
} from "./types";

/**
 * Contoh 1 (`sufficient_sentences`: positive=true, negative=true).
 * Kedua kelas memiliki >= 3 kalimat sehingga seluruh panel K1–K8 (termasuk Wordcloud & N-Gram K7) terisi penuh.
 */
export const MOCK_ANALYSIS_SUFFICIENT: AnalysisResponse = {
  id: "anl_01JSVM8X2K9M",
  schema_version: "1.0",
  model_version: "svm-linear-tfidf-v1.0",
  cached: false,
  article: {
    url: "https://news.detik.com/berita/d-7654321/harga-beras-naik-operasi-pasar-mulai-tekan-gejolak",
    portal: "detik.com",
    title:
      "Harga Beras Naik di Pasar Tradisional, Operasi Pasar Pemerintah Mulai Redam Gejolak",
    published_at: "2026-12-08T08:15:00+07:00",
    input_type: "url",
    stats: {
      word_count: 412,
      sentence_count: 11,
      reading_time_minutes: 2,
      sentiment_density: 0.73,
    },
  },
  sentiment: {
    label: "negative",
    confidence: 0.74,
    net_tone: -0.28,
    intensity: 0.62,
    mixed: true,
    low_confidence: false,
    probabilities: {
      positive: 0.31,
      neutral: 0.22,
      negative: 0.47,
    },
  },
  distribution: {
    counts: {
      positive: 4,
      neutral: 2,
      negative: 5,
    },
    percentages: {
      positive: 36.4,
      neutral: 18.2,
      negative: 45.4,
    },
  },
  sentiment_flow: [
    { index: 0, is_title: true, label: "negative", score: -0.35 },
    { index: 1, is_title: false, label: "negative", score: -0.78 },
    { index: 2, is_title: false, label: "negative", score: -0.72 },
    { index: 3, is_title: false, label: "negative", score: -0.61 },
    { index: 4, is_title: false, label: "neutral", score: -0.04 },
    { index: 5, is_title: false, label: "negative", score: -0.54 },
    { index: 6, is_title: false, label: "positive", score: 0.58 },
    { index: 7, is_title: false, label: "positive", score: 0.67 },
    { index: 8, is_title: false, label: "neutral", score: 0.08 },
    { index: 9, is_title: false, label: "positive", score: 0.62 },
    { index: 10, is_title: false, label: "positive", score: 0.52 },
  ],
  explainability: {
    method: "linear_svm_coef",
    top_positive_features: [
      { term: "stabil", contribution: 0.51 },
      { term: "bantuan", contribution: 0.44 },
      { term: "berhasil", contribution: 0.39 },
      { term: "terjangkau", contribution: 0.35 },
      { term: "operasi pasar", contribution: 0.28 },
    ],
    top_negative_features: [
      { term: "naik", contribution: 0.56 },
      { term: "mengeluh", contribution: 0.49 },
      { term: "lonjakan", contribution: 0.43 },
      { term: "menurun", contribution: 0.37 },
      { term: "terhambat", contribution: 0.31 },
    ],
  },
  representative_sentences: {
    positive: [
      {
        index: 7,
        text_snippet:
          "Penyaluran beras bantuan pangan berhasil membantu warga memperoleh harga lebih terjangkau di tiga kecamatan.",
        margin: 0.89,
      },
      {
        index: 9,
        text_snippet:
          "Stok gudang Bulog dipastikan aman hingga awal tahun sehingga pasokan ke pasar tradisional berangsur stabil.",
        margin: 0.81,
      },
      {
        index: 6,
        text_snippet:
          "Operasi pasar murah yang digelar pemerintah daerah mulai menekan gejolak harga di tingkat pengecer.",
        margin: 0.74,
      },
    ],
    negative: [
      {
        index: 1,
        text_snippet:
          "Sejumlah pedagang pasar tradisional mengeluh karena harga beras medium kembali naik hingga dua ribu rupiah per kilogram.",
        margin: 1.04,
      },
      {
        index: 2,
        text_snippet:
          "Lonjakan harga sejak awal pekan membuat daya beli konsumen menurun drastis dan omzet kios ikut merosot.",
        margin: 0.96,
      },
      {
        index: 3,
        text_snippet:
          "Distribusi gabah dari sentra produksi sempat terhambat akibat curah hujan tinggi yang melanda jalur logistik.",
        margin: 0.83,
      },
    ],
  },
  sentences: [
    {
      index: 0,
      is_title: true,
      text_snippet:
        "Harga Beras Naik di Pasar Tradisional, Operasi Pasar Pemerintah Mulai Redam Gejolak",
      label: "negative",
      confidence: 0.68,
      score: -0.35,
      top_terms: [
        { term: "naik", contribution: 0.42 },
        { term: "gejolak", contribution: 0.26 },
        { term: "operasi pasar", contribution: -0.18 },
      ],
    },
    {
      index: 1,
      is_title: false,
      text_snippet:
        "Sejumlah pedagang pasar tradisional mengeluh karena harga beras medium kembali naik hingga dua ribu rupiah per kilogram.",
      label: "negative",
      confidence: 0.88,
      score: -0.78,
      top_terms: [
        { term: "mengeluh", contribution: 0.49 },
        { term: "naik", contribution: 0.44 },
        { term: "harga beras", contribution: 0.21 },
      ],
    },
    {
      index: 2,
      is_title: false,
      text_snippet:
        "Lonjakan harga sejak awal pekan membuat daya beli konsumen menurun drastis dan omzet kios ikut merosot.",
      label: "negative",
      confidence: 0.85,
      score: -0.72,
      top_terms: [
        { term: "lonjakan", contribution: 0.43 },
        { term: "menurun", contribution: 0.37 },
        { term: "merosot", contribution: 0.33 },
      ],
    },
    {
      index: 3,
      is_title: false,
      text_snippet:
        "Distribusi gabah dari sentra produksi sempat terhambat akibat curah hujan tinggi yang melanda jalur logistik.",
      label: "negative",
      confidence: 0.79,
      score: -0.61,
      top_terms: [
        { term: "terhambat", contribution: 0.31 },
        { term: "hujan tinggi", contribution: 0.24 },
      ],
    },
    {
      index: 4,
      is_title: false,
      text_snippet:
        "Dinas Perdagangan mencatat pemantauan harga harian dilakukan di dua belas pasar utama sejak pukul enam pagi.",
      label: "neutral",
      confidence: 0.82,
      score: -0.04,
      top_terms: [
        { term: "mencatat", contribution: 0.19 },
        { term: "pemantauan", contribution: 0.14 },
      ],
    },
    {
      index: 5,
      is_title: false,
      text_snippet:
        "Pelaku usaha warung makan mengaku terpaksa mengurangi porsi lauk karena biaya belanja beras terus membengkak.",
      label: "negative",
      confidence: 0.77,
      score: -0.54,
      top_terms: [
        { term: "terpaksa", contribution: 0.29 },
        { term: "membengkak", contribution: 0.34 },
      ],
    },
    {
      index: 6,
      is_title: false,
      text_snippet:
        "Operasi pasar murah yang digelar pemerintah daerah mulai menekan gejolak harga di tingkat pengecer.",
      label: "positive",
      confidence: 0.76,
      score: 0.58,
      top_terms: [
        { term: "operasi pasar", contribution: 0.28 },
        { term: "murah", contribution: 0.25 },
      ],
    },
    {
      index: 7,
      is_title: false,
      text_snippet:
        "Penyaluran beras bantuan pangan berhasil membantu warga memperoleh harga lebih terjangkau di tiga kecamatan.",
      label: "positive",
      confidence: 0.84,
      score: 0.67,
      top_terms: [
        { term: "bantuan", contribution: 0.44 },
        { term: "berhasil", contribution: 0.39 },
        { term: "terjangkau", contribution: 0.35 },
      ],
    },
    {
      index: 8,
      is_title: false,
      text_snippet:
        "Rapat koordinasi antara Bulog, dinas terkait, dan asosiasi pedagang dijadwalkan berlangsung pada Kamis siang.",
      label: "neutral",
      confidence: 0.86,
      score: 0.08,
      top_terms: [
        { term: "koordinasi", contribution: 0.17 },
        { term: "dijadwalkan", contribution: 0.12 },
      ],
    },
    {
      index: 9,
      is_title: false,
      text_snippet:
        "Stok gudang Bulog dipastikan aman hingga awal tahun sehingga pasokan ke pasar tradisional berangsur stabil.",
      label: "positive",
      confidence: 0.81,
      score: 0.62,
      top_terms: [
        { term: "aman", contribution: 0.38 },
        { term: "stabil", contribution: 0.51 },
      ],
    },
    {
      index: 10,
      is_title: false,
      text_snippet:
        "Asosiasi pedagang optimistis pasokan panen raya bulan depan akan memulihkan transaksi harian di pasar.",
      label: "positive",
      confidence: 0.75,
      score: 0.52,
      top_terms: [
        { term: "optimistis", contribution: 0.32 },
        { term: "memulihkan", contribution: 0.29 },
      ],
    },
  ],
  lexical: {
    min_sentences_threshold: 3,
    sufficient_sentences: {
      positive: true,
      negative: true,
    },
    top_words: {
      positive: [
        { word: "pasokan", count: 3 },
        { word: "pasar", count: 3 },
        { word: "bantuan", count: 2 },
        { word: "stabil", count: 2 },
        { word: "terjangkau", count: 2 },
        { word: "berhasil", count: 1 },
        { word: "aman", count: 1 },
        { word: "memulihkan", count: 1 },
      ],
      negative: [
        { word: "harga", count: 4 },
        { word: "beras", count: 3 },
        { word: "naik", count: 2 },
        { word: "pedagang", count: 2 },
        { word: "mengeluh", count: 1 },
        { word: "lonjakan", count: 1 },
        { word: "menurun", count: 1 },
        { word: "terhambat", count: 1 },
      ],
    },
    ngrams: {
      bigram: {
        positive: [
          { phrase: "operasi pasar", count: 2 },
          { phrase: "bantuan pangan", count: 2 },
          { phrase: "pasokan stabil", count: 1 },
        ],
        negative: [
          { phrase: "harga beras", count: 3 },
          { phrase: "pasar tradisional", count: 2 },
          { phrase: "daya beli", count: 1 },
        ],
      },
      trigram: {
        positive: [
          { phrase: "operasi pasar murah", count: 1 },
          { phrase: "beras bantuan pangan", count: 1 },
        ],
        negative: [
          { phrase: "harga beras medium", count: 1 },
          { phrase: "daya beli konsumen", count: 1 },
        ],
      },
    },
    wordcloud: {
      positive: [
        { text: "pasokan", value: 3 },
        { text: "bantuan", value: 2 },
        { text: "stabil", value: 2 },
        { text: "terjangkau", value: 2 },
        { text: "berhasil", value: 1 },
        { text: "aman", value: 1 },
        { text: "optimistis", value: 1 },
        { text: "memulihkan", value: 1 },
      ],
      negative: [
        { text: "harga", value: 4 },
        { text: "beras", value: 3 },
        { text: "naik", value: 2 },
        { text: "mengeluh", value: 1 },
        { text: "lonjakan", value: 1 },
        { text: "menurun", value: 1 },
        { text: "terhambat", value: 1 },
        { text: "membengkak", value: 1 },
      ],
    },
  },
  processing_time_ms: 842,
  created_at: "2026-12-09T09:00:00+07:00",
};

/**
 * Contoh 2 (`sufficient_sentences.positive = false`, hanya 1 kalimat positif < ambang 3).
 * Digunakan untuk menguji empty state K7 pada sisi Positif dan lencana `low_confidence`.
 */
export const MOCK_ANALYSIS_INSUFFICIENT_POS: AnalysisResponse = {
  id: "anl_01JSVM9P4Q2R",
  schema_version: "1.0",
  model_version: "svm-linear-tfidf-v1.0",
  cached: true,
  article: {
    url: null,
    portal: "kompas.com",
    title:
      "Banjir Rendam Ratusan Rumah di Wilayah Pesisir, Warga Mengungsi ke Balai Desa",
    published_at: "2026-12-09T11:30:00+07:00",
    input_type: "text",
    stats: {
      word_count: 265,
      sentence_count: 7,
      reading_time_minutes: 2,
      sentiment_density: 0.71,
    },
  },
  sentiment: {
    label: "negative",
    confidence: 0.58,
    net_tone: -0.23,
    intensity: 0.54,
    mixed: false,
    low_confidence: true,
    probabilities: {
      positive: 0.14,
      neutral: 0.31,
      negative: 0.55,
    },
  },
  distribution: {
    counts: {
      positive: 1,
      neutral: 2,
      negative: 4,
    },
    percentages: {
      positive: 14.3,
      neutral: 28.6,
      negative: 57.1,
    },
  },
  sentiment_flow: [
    { index: 0, is_title: true, label: "negative", score: -0.68 },
    { index: 1, is_title: false, label: "negative", score: -0.74 },
    { index: 2, is_title: false, label: "negative", score: -0.62 },
    { index: 3, is_title: false, label: "neutral", score: -0.05 },
    { index: 4, is_title: false, label: "negative", score: -0.59 },
    { index: 5, is_title: false, label: "neutral", score: 0.04 },
    { index: 6, is_title: false, label: "positive", score: 0.48 },
  ],
  explainability: {
    method: "linear_svm_coef",
    top_positive_features: [
      { term: "evakuasi lancar", contribution: 0.34 },
      { term: "bantuan logistik", contribution: 0.28 },
    ],
    top_negative_features: [
      { term: "banjir", contribution: 0.61 },
      { term: "rendam", contribution: 0.47 },
      { term: "mengungsi", contribution: 0.42 },
      { term: "terputus", contribution: 0.38 },
    ],
  },
  representative_sentences: {
    positive: [
      {
        index: 6,
        text_snippet:
          "Tim gabungan telah menyalurkan bantuan logistik dan memastikan proses evakuasi warga berjalan lancar.",
        margin: 0.63,
      },
    ],
    negative: [
      {
        index: 1,
        text_snippet:
          "Banjir setinggi satu meter merendam ratusan rumah warga setelah tanggul sungai meluap sejak dini hari.",
        margin: 0.94,
      },
      {
        index: 2,
        text_snippet:
          "Akses jalan utama antar kecamatan terputus sehingga aktivitas sekolah dan pasar terpaksa dihentikan.",
        margin: 0.82,
      },
      {
        index: 4,
        text_snippet:
          "Sejumlah warga mengeluhkan minimnya pasokan air bersih di lokasi pengungsian sementara.",
        margin: 0.77,
      },
    ],
  },
  sentences: [
    {
      index: 0,
      is_title: true,
      text_snippet:
        "Banjir Rendam Ratusan Rumah di Wilayah Pesisir, Warga Mengungsi ke Balai Desa",
      label: "negative",
      confidence: 0.81,
      score: -0.68,
      top_terms: [
        { term: "banjir", contribution: 0.55 },
        { term: "rendam", contribution: 0.41 },
      ],
    },
    {
      index: 1,
      is_title: false,
      text_snippet:
        "Banjir setinggi satu meter merendam ratusan rumah warga setelah tanggul sungai meluap sejak dini hari.",
      label: "negative",
      confidence: 0.85,
      score: -0.74,
      top_terms: [
        { term: "banjir", contribution: 0.61 },
        { term: "meluap", contribution: 0.39 },
      ],
    },
    {
      index: 2,
      is_title: false,
      text_snippet:
        "Akses jalan utama antar kecamatan terputus sehingga aktivitas sekolah dan pasar terpaksa dihentikan.",
      label: "negative",
      confidence: 0.78,
      score: -0.62,
      top_terms: [
        { term: "terputus", contribution: 0.38 },
        { term: "dihentikan", contribution: 0.31 },
      ],
    },
    {
      index: 3,
      is_title: false,
      text_snippet:
        "BPBD setempat mencatat data awal sebanyak 240 kepala keluarga terdampak genangan air.",
      label: "neutral",
      confidence: 0.74,
      score: -0.05,
      top_terms: [{ term: "mencatat", contribution: 0.16 }],
    },
    {
      index: 4,
      is_title: false,
      text_snippet:
        "Sejumlah warga mengeluhkan minimnya pasokan air bersih di lokasi pengungsian sementara.",
      label: "negative",
      confidence: 0.76,
      score: -0.59,
      top_terms: [
        { term: "mengeluhkan", contribution: 0.36 },
        { term: "minimnya", contribution: 0.33 },
      ],
    },
    {
      index: 5,
      is_title: false,
      text_snippet:
        "Posko siaga dibuka di halaman kantor kecamatan untuk pendataan kebutuhan warga.",
      label: "neutral",
      confidence: 0.79,
      score: 0.04,
      top_terms: [{ term: "pendataan", contribution: 0.15 }],
    },
    {
      index: 6,
      is_title: false,
      text_snippet:
        "Tim gabungan telah menyalurkan bantuan logistik dan memastikan proses evakuasi warga berjalan lancar.",
      label: "positive",
      confidence: 0.71,
      score: 0.48,
      top_terms: [
        { term: "bantuan", contribution: 0.28 },
        { term: "lancar", contribution: 0.34 },
      ],
    },
  ],
  lexical: {
    min_sentences_threshold: 3,
    sufficient_sentences: {
      positive: false,
      negative: true,
    },
    top_words: {
      positive: [],
      negative: [
        { word: "banjir", count: 3 },
        { word: "warga", count: 3 },
        { word: "rumah", count: 2 },
        { word: "terputus", count: 1 },
        { word: "mengungsi", count: 1 },
        { word: "meluap", count: 1 },
      ],
    },
    ngrams: {
      bigram: {
        positive: [],
        negative: [
          { phrase: "ratusan rumah", count: 2 },
          { phrase: "tanggul sungai", count: 1 },
          { phrase: "air bersih", count: 1 },
        ],
      },
      trigram: {
        positive: [],
        negative: [
          { phrase: "merendam ratusan rumah", count: 1 },
          { phrase: "lokasi pengungsian sementara", count: 1 },
        ],
      },
    },
    wordcloud: {
      positive: [],
      negative: [
        { text: "banjir", value: 3 },
        { text: "warga", value: 3 },
        { text: "rumah", value: 2 },
        { text: "terputus", value: 1 },
        { text: "mengungsi", value: 1 },
        { text: "meluap", value: 1 },
      ],
    },
  },
  processing_time_ms: 412,
  created_at: "2026-12-09T11:45:00+07:00",
};

export const MOCK_ANALYSES_BY_ID: Record<string, AnalysisResponse> = {
  [MOCK_ANALYSIS_SUFFICIENT.id]: MOCK_ANALYSIS_SUFFICIENT,
  [MOCK_ANALYSIS_INSUFFICIENT_POS.id]: MOCK_ANALYSIS_INSUFFICIENT_POS,
};

/** 5 contoh item Riwayat Analisis untuk pengembangan paralel halaman `/history` (`T10`). */
export const MOCK_HISTORY_RESPONSE: PaginatedHistoryResponse = {
  items: [
    {
      id: MOCK_ANALYSIS_SUFFICIENT.id,
      input_type: "url",
      portal: "detik.com",
      title: MOCK_ANALYSIS_SUFFICIENT.article.title,
      label: "negative",
      confidence: 0.74,
      mixed: true,
      low_confidence: false,
      created_at: "2026-12-09T09:00:00+07:00",
    },
    {
      id: MOCK_ANALYSIS_INSUFFICIENT_POS.id,
      input_type: "text",
      portal: "kompas.com",
      title: MOCK_ANALYSIS_INSUFFICIENT_POS.article.title,
      label: "negative",
      confidence: 0.58,
      mixed: false,
      low_confidence: true,
      created_at: "2026-12-09T11:45:00+07:00",
    },
    {
      id: "anl_01JSVMA3C8T1",
      input_type: "url",
      portal: "antaranews.com",
      title:
        "Ekspor Produk UMKM Digital Tumbuh 18 Persen Sepanjang Kuartal Ketiga",
      label: "positive",
      confidence: 0.86,
      mixed: false,
      low_confidence: false,
      created_at: "2026-12-08T15:20:00+07:00",
    },
    {
      id: "anl_01JSVMB7D2K4",
      input_type: "url",
      portal: "tempo.co",
      title:
        "Kementerian Pendidikan Umumkan Jadwal Seleksi Nasional Mahasiswa Baru 2027",
      label: "neutral",
      confidence: 0.81,
      mixed: false,
      low_confidence: false,
      created_at: "2026-12-07T10:10:00+07:00",
    },
    {
      id: "anl_01JSVMC9F5N8",
      input_type: "url",
      portal: "cnnindonesia.com",
      title:
        "Timnas Bulu Tangkis Indonesia Raih Dua Gelar Juara di Turnamen Asia Terbuka",
      label: "positive",
      confidence: 0.91,
      mixed: false,
      low_confidence: false,
      created_at: "2026-12-06T20:05:00+07:00",
    },
  ],
  page: 1,
  page_size: 20,
  total_items: 5,
  total_pages: 1,
};

/** 1 contoh Order QRIS untuk pengembangan paralel halaman `/orders/detail` (`T17`). */
export const MOCK_ORDER_DETAIL: OrderDetailResponse = {
  id: "550e8400-e29b-41d4-a716-446655440001",
  order_code: "ORD-20261216-A1B2",
  plan_name: "Paket Hemat (10 Kredit)",
  status: "MENUNGGU_PEMBAYARAN",
  base_amount_idr: 10000,
  unique_code: 47,
  payable_amount_idr: 9953,
  expires_at: "2026-12-17T11:45:00+07:00",
  created_at: "2026-12-16T11:45:00+07:00",
  merchant_name: "Kabarindong Digital (QRIS Contoh Tahap 0)",
  qris_image_url: null,
  whatsapp_url:
    "https://wa.me/6281234567890?text=Halo%20Admin%20Kabarindong%2C%20saya%20konfirmasi%20pembayaran%20ORD-20261216-A1B2%20nominal%20Rp9.953",
  operational_hours: "08.00-21.00 WIB (maks. 1x24 jam)",
  proof_url: null,
  rejection_reason: null,
};

/** 4 paket harga awal Tahap 0 (sinkron dengan `backend/app/db/seed.py`). */
export const MOCK_PLANS: PlanItem[] = [
  {
    id: "11111111-1111-4111-8111-111111111101",
    code: "web_hemat_10",
    name: "Paket Hemat",
    channel: "web",
    price_idr: 10000,
    credits_or_quota: 10,
    validity_days: null,
    rate_limit_per_minute: 10,
    description: "10 kredit analisis berita sekali beli (tanpa masa hangus).",
    is_active: true,
  },
  {
    id: "11111111-1111-4111-8111-111111111102",
    code: "web_reguler_50",
    name: "Paket Reguler",
    channel: "web",
    price_idr: 35000,
    credits_or_quota: 50,
    validity_days: null,
    rate_limit_per_minute: 10,
    description: "50 kredit analisis berita sekali beli untuk kebutuhan riset & humas.",
    is_active: true,
  },
  {
    id: "11111111-1111-4111-8111-111111111103",
    code: "api_sandbox",
    name: "Partner API Sandbox",
    channel: "api",
    price_idr: 0,
    credits_or_quota: 100,
    validity_days: 30,
    rate_limit_per_minute: 10,
    description: "Kuota uji coba 100 permintaan/bulan khusus mitra akademik & komunitas (by approval).",
    is_active: true,
  },
  {
    id: "11111111-1111-4111-8111-111111111104",
    code: "api_basic_2000",
    name: "Partner API Basic",
    channel: "api",
    price_idr: 149000,
    credits_or_quota: 2000,
    validity_days: 30,
    rate_limit_per_minute: 30,
    description: "Kuota 2.000 permintaan/bulan untuk integrasi dasbor instansi & portal.",
    is_active: true,
  },
];
