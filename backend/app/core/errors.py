"""Standard RFC 7807 (`application/problem+json`) error catalog and handlers (TRD §5.4, T06)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import StrEnum

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_MEDIA_TYPE = "application/problem+json"
ERROR_TYPE_BASE = "https://kabarindong.docs/errors"

logger = logging.getLogger("kabarindong.errors")


class ErrorCode(StrEnum):
    """All 17 PRD/TRD standard error codes plus auth & system error codes."""

    # 17 Standard PRD §8.4 / TRD §5.4 Error Codes (always credit_charged=false)
    INVALID_URL_FORMAT = "INVALID_URL_FORMAT"
    UNSUPPORTED_SCHEME = "UNSUPPORTED_SCHEME"
    BLOCKED_DOMAIN = "BLOCKED_DOMAIN"
    PRIVATE_ADDRESS = "PRIVATE_ADDRESS"
    DNS_FAILED = "DNS_FAILED"
    SOURCE_NOT_FOUND = "SOURCE_NOT_FOUND"
    SOURCE_UNREACHABLE = "SOURCE_UNREACHABLE"
    SOURCE_TIMEOUT = "SOURCE_TIMEOUT"
    SOURCE_BLOCKED = "SOURCE_BLOCKED"
    NOT_HTML = "NOT_HTML"
    NOT_AN_ARTICLE = "NOT_AN_ARTICLE"
    CONTENT_TOO_SHORT = "CONTENT_TOO_SHORT"
    PAYWALLED = "PAYWALLED"
    NOT_INDONESIAN = "NOT_INDONESIAN"
    JS_REQUIRED = "JS_REQUIRED"
    INSUFFICIENT_CREDIT = "INSUFFICIENT_CREDIT"
    RATE_LIMITED = "RATE_LIMITED"

    # Auth, Authorization & System Error Codes
    UNAUTHORIZED = "UNAUTHORIZED"
    EMAIL_NOT_VERIFIED = "EMAIL_NOT_VERIFIED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


@dataclass(frozen=True)
class ErrorSpec:
    """Default HTTP status, RFC 7807 type slug, title, and user-facing detail."""

    status_code: int
    slug: str
    title: str
    detail: str


ERROR_CATALOG: dict[ErrorCode, ErrorSpec] = {
    ErrorCode.INVALID_URL_FORMAT: ErrorSpec(
        422,
        "invalid-url-format",
        "Format URL tidak valid",
        "Format URL tidak valid. Periksa kembali tautan yang Anda tempel.",
    ),
    ErrorCode.UNSUPPORTED_SCHEME: ErrorSpec(
        422,
        "unsupported-scheme",
        "Skema atau port URL tidak didukung",
        "Hanya tautan http/https pada port standar (80/443) yang didukung.",
    ),
    ErrorCode.BLOCKED_DOMAIN: ErrorSpec(
        422,
        "blocked-domain",
        "Domain bukan portal berita",
        "Situs ini bukan portal berita (media sosial/marketplace/video).",
    ),
    ErrorCode.PRIVATE_ADDRESS: ErrorSpec(
        422,
        "private-address",
        "Alamat tujuan tidak diizinkan",
        "Alamat tujuan tidak diizinkan demi keamanan sistem.",
    ),
    ErrorCode.DNS_FAILED: ErrorSpec(
        422,
        "dns-failed",
        "Domain tidak ditemukan",
        "Domain tidak ditemukan. Periksa kembali ejaan alamat situs berita.",
    ),
    ErrorCode.SOURCE_NOT_FOUND: ErrorSpec(
        422,
        "source-not-found",
        "Halaman berita tidak ditemukan",
        "Halaman tidak ditemukan di portal sumber (HTTP 404).",
    ),
    ErrorCode.SOURCE_UNREACHABLE: ErrorSpec(
        502,
        "source-unreachable",
        "Portal sumber tidak dapat dihubungi",
        "Portal sumber sedang tidak dapat dihubungi. Coba lagi atau gunakan Input Teks Manual.",
    ),
    ErrorCode.SOURCE_TIMEOUT: ErrorSpec(
        504,
        "source-timeout",
        "Portal sumber terlalu lama merespons",
        "Portal sumber terlalu lama merespons. Silakan coba lagi atau gunakan Input Teks Manual.",
    ),
    ErrorCode.SOURCE_BLOCKED: ErrorSpec(
        502,
        "source-blocked",
        "Portal membatasi akses otomatis",
        "Portal sumber mengembalikan HTTP 403 atau proteksi anti-bot. "
        "Gunakan tab Input Teks Manual.",
    ),
    ErrorCode.NOT_HTML: ErrorSpec(
        422,
        "not-html",
        "Tautan bukan halaman artikel HTML",
        "Tautan bukan halaman artikel web (misal PDF atau gambar).",
    ),
    ErrorCode.NOT_AN_ARTICLE: ErrorSpec(
        422,
        "not-an-article",
        "Halaman bukan artikel berita",
        "Halaman ini bukan artikel berita (misal beranda, indeks, video, atau galeri).",
    ),
    ErrorCode.CONTENT_TOO_SHORT: ErrorSpec(
        422,
        "content-too-short",
        "Isi artikel terlalu pendek",
        "Isi artikel terlalu pendek untuk dianalisis secara akurat (minimal 100 kata).",
    ),
    ErrorCode.PAYWALLED: ErrorSpec(
        422,
        "paywalled",
        "Artikel berbayar atau premium",
        "Artikel berbayar/premium tidak dapat diambil otomatis. Gunakan Input Teks Manual.",
    ),
    ErrorCode.NOT_INDONESIAN: ErrorSpec(
        422,
        "not-indonesian",
        "Bahasa artikel bukan Bahasa Indonesia",
        "Saat ini Kabarindong hanya mendukung berita berbahasa Indonesia.",
    ),
    ErrorCode.JS_REQUIRED: ErrorSpec(
        422,
        "js-required",
        "Konten portal membutuhkan JavaScript",
        "Konten portal dimuat dengan JavaScript. Silakan gunakan tab Input Teks Manual.",
    ),
    ErrorCode.INSUFFICIENT_CREDIT: ErrorSpec(
        402,
        "insufficient-credit",
        "Kredit atau kuota tidak mencukupi",
        "Kredit atau kuota analisis Anda habis. Silakan beli paket kredit.",
    ),
    ErrorCode.RATE_LIMITED: ErrorSpec(
        429,
        "rate-limited",
        "Terlalu banyak permintaan",
        "Terlalu banyak permintaan. Coba lagi sesuai waktu pada header Retry-After.",
    ),
    ErrorCode.UNAUTHORIZED: ErrorSpec(
        401,
        "unauthorized",
        "Autentikasi diperlukan",
        "Token autentikasi atau API key tidak valid atau telah kedaluwarsa.",
    ),
    ErrorCode.EMAIL_NOT_VERIFIED: ErrorSpec(
        403,
        "email-not-verified",
        "Email belum terverifikasi",
        "Silakan verifikasi alamat email Anda terlebih dahulu sebelum menggunakan layanan.",
    ),
    ErrorCode.FORBIDDEN: ErrorSpec(
        403,
        "forbidden",
        "Akses ditolak",
        "Anda tidak memiliki izin untuk mengakses sumber daya ini.",
    ),
    ErrorCode.NOT_FOUND: ErrorSpec(
        404,
        "not-found",
        "Sumber daya tidak ditemukan",
        "Data yang diminta tidak ditemukan atau bukan milik akun Anda.",
    ),
    ErrorCode.CONFLICT: ErrorSpec(
        409,
        "conflict",
        "Konflik status transaksi",
        "Permintaan tidak dapat diproses karena konflik dengan status data saat ini.",
    ),
    ErrorCode.VALIDATION_ERROR: ErrorSpec(
        422,
        "validation-error",
        "Input permintaan tidak valid",
        "Periksa kembali format dan kelengkapan field yang dikirimkan.",
    ),
    ErrorCode.INTERNAL_ERROR: ErrorSpec(
        500,
        "internal-error",
        "Terjadi kesalahan internal server",
        "Terjadi gangguan internal sementara. Silakan coba lagi beberapa saat lagi.",
    ),
}


class AppProblemException(Exception):
    """Domain exception rendered directly as an RFC 7807 `application/problem+json` response."""

    def __init__(
        self,
        code: ErrorCode,
        *,
        detail: str | None = None,
        title: str | None = None,
        status_code: int | None = None,
        credit_charged: bool = False,
        headers: dict[str, str] | None = None,
    ) -> None:
        spec = ERROR_CATALOG[code]
        self.code = code
        self.status_code = status_code if status_code is not None else spec.status_code
        self.slug = spec.slug
        self.title = title or spec.title
        self.detail = detail or spec.detail
        self.credit_charged = credit_charged
        self.headers = dict(headers) if headers else {}
        super().__init__(self.detail)


def _get_request_id(request: Request) -> str:
    req_id = getattr(request.state, "request_id", None)
    return str(req_id) if req_id else "req_unknown"


def build_problem_response(
    request: Request,
    *,
    code: ErrorCode,
    status_code: int | None = None,
    title: str | None = None,
    detail: str | None = None,
    credit_charged: bool = False,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Create a standardized RFC 7807 JSONResponse and record error_code on request.state."""
    spec = ERROR_CATALOG[code]
    final_status = status_code if status_code is not None else spec.status_code
    request_id = _get_request_id(request)
    request.state.error_code = code.value

    body = {
        "type": f"{ERROR_TYPE_BASE}/{spec.slug}",
        "title": title or spec.title,
        "status": final_status,
        "detail": detail or spec.detail,
        "instance": request.url.path,
        "code": code.value,
        "credit_charged": credit_charged,
        "request_id": request_id,
    }
    resp_headers = {"X-Request-Id": request_id}
    if headers:
        resp_headers.update(headers)

    return JSONResponse(
        status_code=final_status,
        content=body,
        media_type=PROBLEM_MEDIA_TYPE,
        headers=resp_headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global RFC 7807 exception handlers on a FastAPI application."""

    @app.exception_handler(AppProblemException)
    async def handle_app_problem(request: Request, exc: AppProblemException) -> JSONResponse:
        return build_problem_response(
            request,
            code=exc.code,
            status_code=exc.status_code,
            title=exc.title,
            detail=exc.detail,
            credit_charged=exc.credit_charged,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        first_err = exc.errors()[0] if exc.errors() else None
        if first_err:
            loc = ".".join(str(part) for part in first_err.get("loc", []))
            msg = str(first_err.get("msg", "Invalid input"))
            detail = f"Validasi gagal pada '{loc}': {msg}" if loc else f"Validasi gagal: {msg}"
        else:
            detail = ERROR_CATALOG[ErrorCode.VALIDATION_ERROR].detail

        return build_problem_response(
            request,
            code=ErrorCode.VALIDATION_ERROR,
            detail=detail,
            credit_charged=False,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        status_map: dict[int, ErrorCode] = {
            401: ErrorCode.UNAUTHORIZED,
            402: ErrorCode.INSUFFICIENT_CREDIT,
            403: ErrorCode.FORBIDDEN,
            404: ErrorCode.NOT_FOUND,
            409: ErrorCode.CONFLICT,
            422: ErrorCode.VALIDATION_ERROR,
            429: ErrorCode.RATE_LIMITED,
        }
        code = status_map.get(exc.status_code, ErrorCode.INTERNAL_ERROR)
        detail = str(exc.detail) if exc.detail else None
        return build_problem_response(
            request,
            code=code,
            status_code=exc.status_code,
            detail=detail,
            credit_charged=False,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "Unhandled server exception",
            extra={"request_id": _get_request_id(request)},
        )
        return build_problem_response(
            request,
            code=ErrorCode.INTERNAL_ERROR,
            credit_charged=False,
        )
