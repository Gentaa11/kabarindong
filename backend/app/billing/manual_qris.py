"""Manual QRIS PaymentProvider with collision-free unique codes & atomic approval (TRD §9.2)."""

from __future__ import annotations

import secrets
import string
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal, cast
from urllib.parse import quote

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.billing.provider import PaymentInstructions, PaymentProvider
from app.billing.storage import create_signed_storage_url
from app.core.config import settings
from app.core.errors import AppProblemException, ErrorCode
from app.db.models import AuditLog, CreditTransaction, Order, Organization, OrgMember, Plan, User
from app.schemas.billing import OrderDetailResponse, OrderSummary
from app.schemas.common import OrderStatus

ORDER_TTL_HOURS = 24
MAX_UNIQUE_CODE_RETRIES = 5
_ORDER_CODE_ALPHABET = string.ascii_uppercase + string.digits


def generate_order_code(now: datetime | None = None) -> str:
    """Generate a human-readable order code `ORD-YYYYMMDD-XXXX`."""
    ts = (now or datetime.now(UTC)).astimezone(UTC)
    suffix = "".join(secrets.choice(_ORDER_CODE_ALPHABET) for _ in range(4))
    return f"ORD-{ts.strftime('%Y%m%d')}-{suffix}"


def format_idr(amount: int) -> str:
    """Format integer rupiah amount as `Rp9.953`."""
    return f"Rp{amount:,}".replace(",", ".")


def build_whatsapp_url(
    *,
    order_code: str,
    payable_amount: int,
    plan_name: str,
    user_email: str,
) -> str:
    """Construct pre-filled WhatsApp confirmation URL (`https://wa.me/...`)."""
    phone = "".join(ch for ch in settings.ADMIN_WHATSAPP_NUMBER if ch.isdigit())
    if not phone:
        phone = "6280000000000"
    msg = (
        f"Halo Admin Kabarindong, saya sudah melakukan pembayaran QRIS.\n"
        f"Nomor Pesanan: {order_code}\n"
        f"Paket: {plan_name}\n"
        f"Nominal Transfer: {format_idr(payable_amount)}\n"
        f"Email Akun: {user_email}\n"
        f"Mohon bantuannya untuk verifikasi. Terima kasih."
    )
    return f"https://wa.me/{phone}?text={quote(msg, safe='')}"


def expire_stale_orders(db: Session, *, user_id: uuid.UUID | None = None) -> int:
    """Lazy-expire overdue MENUNGGU_PEMBAYARAN orders (> 24h) safely."""
    if user_id is not None:
        sql = text(
            """
            UPDATE public.orders
            SET status = 'KEDALUWARSA'
            WHERE user_id = :uid
              AND status = 'MENUNGGU_PEMBAYARAN'
              AND expires_at < NOW()
            """
        )
        res = db.execute(sql, {"uid": user_id})
    else:
        sql = text(
            """
            UPDATE public.orders
            SET status = 'KEDALUWARSA'
            WHERE status = 'MENUNGGU_PEMBAYARAN'
              AND expires_at < NOW()
            """
        )
        res = db.execute(sql)
    count = int(getattr(res, "rowcount", 0) or 0)
    if count > 0:
        db.commit()
    return count


class ManualQrisProvider(PaymentProvider):
    """Stage 0 manual static QRIS provider with 1-99 subtracting unique code."""

    def create_order(
        self,
        db: Session,
        *,
        user_id: uuid.UUID,
        plan_id: uuid.UUID,
        org_id: uuid.UUID | None = None,
    ) -> Order:
        """Create a QRIS order with collision-free unique code (1..99) and 24h expiry."""
        expire_stale_orders(db)

        plan = db.get(Plan, plan_id)
        if plan is None or not plan.is_active:
            raise AppProblemException(
                ErrorCode.NOT_FOUND,
                detail="Paket kredit tidak ditemukan atau sudah tidak aktif.",
            )
        if plan.price_idr <= 0:
            raise AppProblemException(
                ErrorCode.VALIDATION_ERROR,
                detail=(
                    "Paket gratis (Rp0) tidak dipesan lewat checkout QRIS. "
                    "Untuk API Sandbox, ajukan melalui halaman Partner API."
                ),
            )
        if plan.price_idr <= 99:
            raise AppProblemException(
                ErrorCode.VALIDATION_ERROR,
                detail="Harga paket tidak memenuhi syarat kode unik QRIS.",
            )

        resolved_org_id: uuid.UUID | None = org_id
        if plan.channel == "api":
            if resolved_org_id is None:
                member = db.execute(
                    select(OrgMember)
                    .where(OrgMember.user_id == user_id)
                    .order_by(OrgMember.created_at.desc())
                    .limit(1)
                ).scalar_one_or_none()
                resolved_org_id = member.org_id if member is not None else None
            if resolved_org_id is None:
                raise AppProblemException(
                    ErrorCode.VALIDATION_ERROR,
                    detail="Paket Partner API memerlukan organisasi yang sudah terdaftar.",
                )
            org = db.get(Organization, resolved_org_id)
            membership = db.get(OrgMember, (user_id, resolved_org_id))
            if org is None or membership is None or org.status != "APPROVED":
                raise AppProblemException(
                    ErrorCode.FORBIDDEN,
                    detail="Organisasi Partner API harus berstatus APPROVED sebelum memesan kuota.",
                )
        else:
            resolved_org_id = None

        now = datetime.now(UTC)
        expires_at = now + timedelta(hours=ORDER_TTL_HOURS)

        # Query currently active payable amounts to minimize collision retries
        active_amounts = set(
            db.execute(
                select(Order.payable_amount).where(
                    Order.status.in_(("MENUNGGU_PEMBAYARAN", "MENUNGGU_VERIFIKASI"))
                )
            )
            .scalars()
            .all()
        )
        candidate_codes = [
            code for code in range(1, 100) if (plan.price_idr - code) not in active_amounts
        ]
        if not candidate_codes:
            raise AppProblemException(
                ErrorCode.CONFLICT,
                detail=(
                    "Antrean kode unik nominal untuk paket ini sedang penuh. "
                    "Silakan coba kembali beberapa saat lagi."
                ),
            )

        for _attempt in range(MAX_UNIQUE_CODE_RETRIES):
            if not candidate_codes:
                break
            unique_code = secrets.choice(candidate_codes)
            candidate_codes.remove(unique_code)
            payable_amount = plan.price_idr - unique_code

            order = Order(
                order_code=generate_order_code(now),
                user_id=user_id,
                org_id=resolved_org_id,
                plan_id=plan.id,
                provider="manual_qris",
                base_amount=plan.price_idr,
                unique_code=unique_code,
                payable_amount=payable_amount,
                status="MENUNGGU_PEMBAYARAN",
                expires_at=expires_at,
            )
            db.add(order)
            try:
                db.commit()
                db.refresh(order)
                return order
            except IntegrityError:
                db.rollback()
                continue

        raise AppProblemException(
            ErrorCode.CONFLICT,
            detail="Gagal mengalokasikan nominal unik pesanan. Silakan coba lagi.",
        )

    def get_payment_instructions(
        self,
        order: Order,
        *,
        user_email: str,
        plan_name: str,
    ) -> PaymentInstructions:
        """Build checkout instructions with signed QRIS URL and WhatsApp link."""
        qris_url = create_signed_storage_url(settings.QRIS_IMAGE_STORAGE_PATH)
        wa_url = build_whatsapp_url(
            order_code=order.order_code,
            payable_amount=order.payable_amount,
            plan_name=plan_name,
            user_email=user_email,
        )
        return PaymentInstructions(
            order_code=order.order_code,
            merchant_name=settings.QRIS_MERCHANT_NAME,
            base_amount=order.base_amount,
            unique_code=order.unique_code,
            payable_amount=order.payable_amount,
            qris_image_url=qris_url,
            whatsapp_confirm_url=wa_url,
            operational_hours=settings.ADMIN_OPERATIONAL_HOURS,
            expires_at_iso=order.expires_at.isoformat(),
        )

    def confirm(
        self,
        db: Session,
        *,
        order_id: uuid.UUID,
        actor_id: uuid.UUID,
        note: str | None = None,
    ) -> Order:
        """Atomically approve a MENUNGGU_VERIFIKASI order with FOR UPDATE lock (idempotent)."""
        order = db.execute(
            select(Order).where(Order.id == order_id).with_for_update()
        ).scalar_one_or_none()
        if order is None:
            db.rollback()
            raise AppProblemException(ErrorCode.NOT_FOUND, detail="Pesanan tidak ditemukan.")

        if order.status != "MENUNGGU_VERIFIKASI":
            db.rollback()
            raise AppProblemException(
                ErrorCode.CONFLICT,
                detail=(
                    f"Pesanan berstatus '{order.status}' dan tidak dapat disetujui "
                    "(hanya status MENUNGGU_VERIFIKASI yang dapat disetujui)."
                ),
            )

        plan = db.get(Plan, order.plan_id)
        if plan is None:
            db.rollback()
            raise AppProblemException(ErrorCode.NOT_FOUND, detail="Paket pesanan tidak ditemukan.")

        now = datetime.now(UTC)
        order.status = "DISETUJUI"
        order.reviewed_at = now
        order.rejection_reason = None

        if plan.channel == "api" and order.org_id is not None:
            org = db.execute(
                select(Organization).where(Organization.id == order.org_id).with_for_update()
            ).scalar_one_or_none()
            if org is None:
                db.rollback()
                raise AppProblemException(
                    ErrorCode.NOT_FOUND, detail="Organisasi pesanan tidak ditemukan."
                )
            org.api_quota_total = int(org.api_quota_total) + int(plan.credits_or_quota)
            validity_days = int(plan.validity_days or 30)
            base_expiry = (
                org.quota_expires_at
                if org.quota_expires_at and org.quota_expires_at > now
                else now
            )
            org.quota_expires_at = base_expiry + timedelta(days=validity_days)
            org.updated_at = now
        else:
            user = db.execute(
                select(User).where(User.id == order.user_id).with_for_update()
            ).scalar_one_or_none()
            if user is None:
                db.rollback()
                raise AppProblemException(
                    ErrorCode.NOT_FOUND, detail="Pengguna pemilik pesanan tidak ditemukan."
                )
            user.credit_balance = int(user.credit_balance) + int(plan.credits_or_quota)
            user.updated_at = now
            db.add(
                CreditTransaction(
                    user_id=user.id,
                    amount=int(plan.credits_or_quota),
                    reason="ORDER_TOPUP",
                    reference_id=order.order_code,
                    note=f"Top-up {plan.name} ({order.order_code})",
                )
            )

        db.add(
            AuditLog(
                actor_id=actor_id,
                action="ORDER_APPROVED",
                target_type="order",
                target_id=str(order.id),
                note=note or f"Verifikasi mutasi QRIS untuk {order.order_code}",
                metadata_={
                    "order_code": order.order_code,
                    "plan_code": plan.code,
                    "channel": plan.channel,
                    "payable_amount_idr": order.payable_amount,
                    "credits_or_quota": plan.credits_or_quota,
                },
            )
        )
        db.commit()
        db.refresh(order)
        return order

    def reject(
        self,
        db: Session,
        *,
        order_id: uuid.UUID,
        actor_id: uuid.UUID,
        reason: str,
    ) -> Order:
        """Atomically reject a pending QRIS order with mandatory reason and audit log."""
        order = db.execute(
            select(Order).where(Order.id == order_id).with_for_update()
        ).scalar_one_or_none()
        if order is None:
            db.rollback()
            raise AppProblemException(ErrorCode.NOT_FOUND, detail="Pesanan tidak ditemukan.")

        if order.status not in {"MENUNGGU_PEMBAYARAN", "MENUNGGU_VERIFIKASI"}:
            db.rollback()
            raise AppProblemException(
                ErrorCode.CONFLICT,
                detail=f"Pesanan berstatus '{order.status}' tidak dapat ditolak.",
            )

        clean_reason = reason.strip()
        order.status = "DITOLAK"
        order.rejection_reason = clean_reason
        order.reviewed_at = datetime.now(UTC)

        db.add(
            AuditLog(
                actor_id=actor_id,
                action="ORDER_REJECTED",
                target_type="order",
                target_id=str(order.id),
                note=clean_reason,
                metadata_={
                    "order_code": order.order_code,
                    "payable_amount_idr": order.payable_amount,
                    "reason": clean_reason,
                },
            )
        )
        db.commit()
        db.refresh(order)
        return order


def to_order_summary(order: Order, *, plan_name: str) -> OrderSummary:
    """Serialize an Order ORM row to OrderSummary."""
    return OrderSummary(
        id=order.id,
        order_code=order.order_code,
        plan_name=plan_name,
        status=cast(OrderStatus, order.status),
        base_amount_idr=order.base_amount,
        unique_code=max(1, order.unique_code),
        payable_amount_idr=order.payable_amount,
        expires_at=order.expires_at,
        created_at=order.created_at,
    )


def to_order_detail_response(
    provider: ManualQrisProvider,
    order: Order,
    *,
    plan_name: str,
    user_email: str,
) -> OrderDetailResponse:
    """Serialize an Order ORM row with signed QRIS/proof URLs and WhatsApp link."""
    instructions = provider.get_payment_instructions(
        order,
        user_email=user_email,
        plan_name=plan_name,
    )
    proof_url = create_signed_storage_url(order.proof_storage_path)
    return OrderDetailResponse(
        id=order.id,
        order_code=order.order_code,
        plan_name=plan_name,
        status=cast(
            Literal[
                "MENUNGGU_PEMBAYARAN",
                "MENUNGGU_VERIFIKASI",
                "DISETUJUI",
                "DITOLAK",
                "KEDALUWARSA",
            ],
            order.status,
        ),
        base_amount_idr=order.base_amount,
        unique_code=max(1, order.unique_code),
        payable_amount_idr=order.payable_amount,
        expires_at=order.expires_at,
        created_at=order.created_at,
        merchant_name=instructions.merchant_name,
        qris_image_url=instructions.qris_image_url,
        whatsapp_url=instructions.whatsapp_confirm_url,
        operational_hours=instructions.operational_hours,
        proof_url=proof_url,
        rejection_reason=order.rejection_reason,
    )
