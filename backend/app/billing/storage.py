"""Magic-bytes image validation and Supabase Storage REST helper (TRD §6.3, T21)."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.core.errors import AppProblemException, ErrorCode

logger = logging.getLogger("kabarindong.storage")

MAX_PROOF_BYTES = 2 * 1024 * 1024  # 2 MB
SIGNED_URL_TTL_SECONDS = 300  # 5 minutes
PAYMENT_PROOFS_BUCKET = "payment-proofs"


@dataclass(frozen=True)
class DetectedImage:
    """Validated image type detected strictly from file magic bytes."""

    extension: str
    content_type: str


def detect_image_magic_bytes(data: bytes) -> DetectedImage:
    """Verify JPG/PNG/WebP strictly via binary magic bytes and enforce <= 2 MB cap."""
    if not data:
        raise AppProblemException(
            ErrorCode.VALIDATION_ERROR,
            detail="File bukti pembayaran tidak boleh kosong.",
        )
    if len(data) > MAX_PROOF_BYTES:
        raise AppProblemException(
            ErrorCode.VALIDATION_ERROR,
            detail="Ukuran file bukti pembayaran melebihi batas maksimum 2 MB.",
        )

    if data.startswith(b"\xff\xd8\xff"):
        return DetectedImage(extension="jpg", content_type="image/jpeg")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return DetectedImage(extension="png", content_type="image/png")
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return DetectedImage(extension="webp", content_type="image/webp")

    raise AppProblemException(
        ErrorCode.VALIDATION_ERROR,
        detail=(
            "Format file bukti tidak valid. Hanya gambar JPG, PNG, atau WebP asli yang diizinkan."
        ),
    )


def _split_storage_path(storage_path: str) -> tuple[str, str] | None:
    cleaned = (storage_path or "").strip().lstrip("/")
    if "/" not in cleaned:
        return None
    bucket, obj_path = cleaned.split("/", 1)
    if not bucket or not obj_path:
        return None
    return bucket, obj_path


def _is_supabase_storage_configured() -> bool:
    url = settings.SUPABASE_URL.strip().lower()
    key = settings.SUPABASE_SERVICE_ROLE_KEY.strip()
    return bool(url and key and "example.supabase.co" not in url and settings.APP_ENV != "test")


def upload_payment_proof(
    *,
    order_id: uuid.UUID,
    data: bytes,
) -> str:
    """Validate magic bytes and upload payment proof to private `payment-proofs` bucket.

    Returns the canonical storage path `payment-proofs/{order_id}/{uuid}.{ext}`.
    """
    detected = detect_image_magic_bytes(data)
    object_path = f"{order_id}/{uuid.uuid4().hex}.{detected.extension}"
    full_path = f"{PAYMENT_PROOFS_BUCKET}/{object_path}"

    if not _is_supabase_storage_configured():
        return full_path

    base_url = settings.SUPABASE_URL.rstrip("/")
    service_key = settings.SUPABASE_SERVICE_ROLE_KEY.strip()
    endpoint = f"{base_url}/storage/v1/object/{PAYMENT_PROOFS_BUCKET}/{object_path}"

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                endpoint,
                content=data,
                headers={
                    "Authorization": f"Bearer {service_key}",
                    "apikey": service_key,
                    "Content-Type": detected.content_type,
                    "x-upsert": "true",
                },
            )
        if resp.status_code not in {200, 201}:
            logger.warning(
                "supabase_proof_upload_failed",
                extra={"extra_fields": {"status_code": resp.status_code}},
            )
            raise AppProblemException(
                ErrorCode.INTERNAL_ERROR,
                detail="Gagal mengunggah bukti pembayaran ke penyimpanan. Silakan coba lagi.",
            )
    except AppProblemException:
        raise
    except httpx.HTTPError as exc:
        logger.warning("supabase_proof_upload_network_error", exc_info=True)
        raise AppProblemException(
            ErrorCode.INTERNAL_ERROR,
            detail="Koneksi ke penyimpanan bukti pembayaran bermasalah. Silakan coba lagi.",
        ) from exc

    return full_path


def create_signed_storage_url(
    storage_path: str | None,
    *,
    expires_in: int = SIGNED_URL_TTL_SECONDS,
) -> str | None:
    """Generate a temporary 5-minute signed URL for a private Supabase Storage object."""
    if not storage_path:
        return None
    parts = _split_storage_path(storage_path)
    if parts is None:
        return None
    bucket, object_path = parts

    if not _is_supabase_storage_configured():
        return None

    base_url = settings.SUPABASE_URL.rstrip("/")
    service_key = settings.SUPABASE_SERVICE_ROLE_KEY.strip()
    endpoint = f"{base_url}/storage/v1/object/sign/{bucket}/{object_path}"

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                endpoint,
                json={"expiresIn": expires_in},
                headers={
                    "Authorization": f"Bearer {service_key}",
                    "apikey": service_key,
                    "Content-Type": "application/json",
                },
            )
        if resp.status_code != 200:
            logger.warning(
                "supabase_signed_url_failed",
                extra={"extra_fields": {"status_code": resp.status_code, "bucket": bucket}},
            )
            return None

        payload = resp.json()
        signed_path = str(payload.get("signedURL") or payload.get("signedUrl") or "").strip()
        if not signed_path:
            return None
        if signed_path.startswith("http://") or signed_path.startswith("https://"):
            return signed_path
        if signed_path.startswith("/storage/v1/"):
            return f"{base_url}{signed_path}"
        return f"{base_url}/storage/v1/{signed_path.lstrip('/')}"
    except Exception:
        logger.warning("supabase_signed_url_error", exc_info=True)
        return None
