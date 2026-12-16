/**
 * Contoh Klien JavaScript (Node.js 20+) untuk Kabarindong Partner REST API /v1 (T20).
 *
 * Cara menjalankan:
 *   KABARINDONG_BASE_URL="http://127.0.0.1:7860" KABARINDONG_API_KEY="sk_test_..." node docs/examples/client_js.mjs
 */

const BASE_URL = (process.env.KABARINDONG_BASE_URL || "http://127.0.0.1:7860").replace(/\/+$/, "");
const API_KEY = (process.env.KABARINDONG_API_KEY || "").trim();

const SAMPLE_TITLE = "Harga Beras Naik di Pasar Tradisional, Pedagang Mengeluh";
const SAMPLE_CONTENT = [
  "Harga beras medium di sejumlah pasar tradisional mengalami kenaikan signifikan selama dua pekan terakhir.",
  "Para pedagang mengeluh karena pasokan dari distributor menurun dan pembeli mulai mengurangi jumlah belanja harian.",
  "Seorang pedagang beras mengatakan bahwa omzet penjualan anjlok hingga tiga puluh persen dibandingkan bulan lalu.",
  "Warga juga merasa terbebani dengan lonjakan harga kebutuhan pokok yang terjadi secara bersamaan di berbagai daerah.",
  "Pengamat ekonomi menilai gangguan distribusi logistik akibat cuaca buruk menjadi pemicu utama ketidakstabilan pasokan.",
  "Selain itu, biaya angkut barang dari sentra produksi menuju pasar kota turut meningkat tajam sehingga menekan margin pedagang kecil.",
  "Masyarakat berharap pemerintah segera menggelar operasi pasar murah secara merata agar harga pangan kembali stabil.",
  "Dinas perdagangan setempat menyatakan sedang berkoordinasi dengan Bulog untuk mempercepat penyaluran stok cadangan ke pasar rakyat.",
].join(" ");

async function requestJson(method, path, { payload, useApiKey = true } = {}) {
  const headers = {
    Accept: "application/json, application/problem+json",
    "User-Agent": "KabarindongExampleClient/1.0 (NodeJS)",
  };
  if (useApiKey && API_KEY) {
    headers["X-API-Key"] = API_KEY;
  }
  if (payload !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: payload !== undefined ? JSON.stringify(payload) : undefined,
  });

  const text = await res.text();
  let body = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    body = { detail: text };
  }

  return { status: res.status, headers: res.headers, body };
}

async function main() {
  console.log(`Target API: ${BASE_URL}`);

  // 1. Cek kesehatan layanan
  const health = await requestJson("GET", "/v1/health", { useApiKey: false });
  console.log(`\n[1] GET /v1/health -> HTTP ${health.status}`);
  console.log(JSON.stringify(health.body, null, 2));
  if (health.status !== 200) {
    process.exitCode = 1;
    return;
  }

  if (!API_KEY) {
    console.log("\nSet env KABARINDONG_API_KEY (contoh: sk_test_...) untuk menjalankan analisis.");
    return;
  }

  // 2. Analisis Teks Manual (K1-K8)
  const created = await requestJson("POST", "/v1/analyses/text", {
    payload: {
      title: SAMPLE_TITLE,
      content: SAMPLE_CONTENT,
      portal: "contoh-portal.id",
    },
  });
  console.log(`\n[2] POST /v1/analyses/text -> HTTP ${created.status}`);
  console.log(
    `    X-Request-Id=${created.headers.get("x-request-id")} | ` +
      `X-RateLimit-Remaining=${created.headers.get("x-ratelimit-remaining")} | ` +
      `X-Quota-Remaining=${created.headers.get("x-quota-remaining")}`
  );
  if (created.status !== 200) {
    console.log(JSON.stringify(created.body, null, 2));
    process.exitCode = 1;
    return;
  }

  const { id, sentiment } = created.body;
  console.log(
    `    ID=${id} | Label=${sentiment.label} | ` +
      `Confidence=${sentiment.confidence.toFixed(2)} | NetTone=${sentiment.net_tone.toFixed(2)}`
  );

  // 3. Ambil ulang detail analisis (0 kredit)
  const detail = await requestJson("GET", `/v1/analyses/${encodeURIComponent(id)}`);
  console.log(`\n[3] GET /v1/analyses/${id} (0 kredit) -> HTTP ${detail.status}`);
  console.log(
    `    Judul=${detail.body.article.title} | ` +
      `Jumlah Kalimat=${detail.body.article.stats.sentence_count}`
  );

  // 4. Daftar riwayat analisis
  const history = await requestJson("GET", "/v1/analyses?page=1&page_size=5");
  console.log(`\n[4] GET /v1/analyses -> HTTP ${history.status} (total=${history.body.total_items})`);
}

main().catch((err) => {
  console.error("Gagal menjalankan contoh klien:", err);
  process.exitCode = 1;
});
