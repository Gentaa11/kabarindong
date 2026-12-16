"""Contoh Klien Python untuk Kabarindong Partner REST API /v1 (T20).

Cara menjalankan:
    export KABARINDONG_BASE_URL="http://127.0.0.1:7860"
    export KABARINDONG_API_KEY="sk_test_..."
    python docs/examples/client_python.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

BASE_URL = os.getenv("KABARINDONG_BASE_URL", "http://127.0.0.1:7860").rstrip("/")
API_KEY = os.getenv("KABARINDONG_API_KEY", "").strip()

SAMPLE_TITLE = "Pemerintah Salurkan Bantuan Pangan, Warga Merasa Terbantu"
SAMPLE_CONTENT = (
    "Pemerintah daerah bersama dinas ketahanan pangan resmi menyalurkan bantuan beras "
    "kepada ribuan keluarga penerima manfaat di berbagai kecamatan pada hari Selasa. "
    "Program bantuan pangan ini berjalan tertib dan transparan sehingga warga mengaku "
    "sangat terbantu untuk memenuhi kebutuhan pokok menjelang akhir bulan. "
    "Kepala dinas menyatakan bahwa stok beras di gudang logistik berada dalam kondisi "
    "aman dan harga bahan pokok di pasar tradisional mulai kembali stabil secara bertahap. "
    "Para pedagang pasar menyambut baik langkah operasi pasar tersebut karena daya beli "
    "masyarakat kembali pulih dan distribusi logistik tidak lagi mengalami hambatan berarti. "
    "Selain bantuan beras, pemerintah juga menyiapkan pemantauan harga harian agar tidak "
    "terjadi lonjakan harga yang merugikan konsumen maupun petani lokal di daerah sekitar. "
    "Warga berharap program serupa dapat dilanjutkan secara berkala demi menjaga stabilitas "
    "ekonomi rumah tangga di wilayah perkotaan maupun pedesaan."
)


def request_json(
    method: str,
    path: str,
    *,
    payload: dict[str, Any] | None = None,
    use_api_key: bool = True,
) -> tuple[int, dict[str, str], dict[str, Any]]:
    """Send an HTTP JSON request and return (status_code, headers, parsed_body)."""
    url = f"{BASE_URL}{path}"
    headers = {
        "Accept": "application/json, application/problem+json",
        "User-Agent": "KabarindongExampleClient/1.0 (Python)",
    }
    if use_api_key and API_KEY:
        headers["X-API-Key"] = API_KEY

    data: bytes | None = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp_headers, body
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {"detail": raw}
        resp_headers = {k.lower(): v for k, v in exc.headers.items()}
        return exc.code, resp_headers, body


def main() -> int:
    print(f"Target API: {BASE_URL}")

    # 1. Cek kesehatan API (tanpa auth)
    status, _, health = request_json("GET", "/v1/health", use_api_key=False)
    print(f"\n[1] GET /v1/health -> HTTP {status}")
    print(json.dumps(health, indent=2, ensure_ascii=False))
    if status != 200:
        return 1

    if not API_KEY:
        print("\nSet env KABARINDONG_API_KEY (contoh: sk_test_...) untuk menjalankan analisis.")
        return 0

    # 2. Analisis Teks Manual (K1-K8)
    status, headers, analysis = request_json(
        "POST",
        "/v1/analyses/text",
        payload={
            "title": SAMPLE_TITLE,
            "content": SAMPLE_CONTENT,
            "portal": "contoh-portal.id",
        },
    )
    print(f"\n[2] POST /v1/analyses/text -> HTTP {status}")
    print(
        f"    X-Request-Id={headers.get('x-request-id')} | "
        f"X-RateLimit-Remaining={headers.get('x-ratelimit-remaining')} | "
        f"X-Quota-Remaining={headers.get('x-quota-remaining')}"
    )
    if status != 200:
        print(json.dumps(analysis, indent=2, ensure_ascii=False))
        return 1

    sentiment = analysis["sentiment"]
    print(
        f"    ID={analysis['id']} | Label={sentiment['label']} | "
        f"Confidence={sentiment['confidence']:.2f} | NetTone={sentiment['net_tone']:.2f}"
    )

    # 3. Ambil ulang detail analisis (0 kredit)
    analysis_id = analysis["id"]
    status, _, detail = request_json("GET", f"/v1/analyses/{analysis_id}")
    print(f"\n[3] GET /v1/analyses/{analysis_id} (0 kredit) -> HTTP {status}")
    print(
        f"    Judul={detail['article']['title']} | "
        f"Jumlah Kalimat={detail['article']['stats']['sentence_count']}"
    )

    # 4. Daftar riwayat analisis
    status, _, history = request_json("GET", "/v1/analyses?page=1&page_size=5")
    print(f"\n[4] GET /v1/analyses -> HTTP {status} (total={history.get('total_items')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
