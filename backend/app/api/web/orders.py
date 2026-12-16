"""Web QRIS order checkout & payment confirmation endpoints (`/orders*`) (T21)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_web_user
from app.billing.manual_qris import (
    ManualQrisProvider,
    expire_stale_orders,
    to_order_detail_response,
    to_order_summary,
)
from app.billing.storage import MAX_PROOF_BYTES, upload_payment_proof
from app.core.errors import AppProblemException, ErrorCode
from app.db.models import Order, Plan, User
from app.db.session import get_db
from app.schemas.billing import (
    CreateOrderRequest,
    OrderDetailResponse,
    OrderListResponse,
)

router = APIRouter(prefix="/orders", tags=["Orders"])
_qris_provider = ManualQrisProvider()


async def _read_bounded_upload(upload: UploadFile, max_bytes: int = MAX_PROOF_BYTES) -> bytes:
    """Read uploaded file incrementally and fail fast if size exceeds max_bytes."""
    chunks: list[bytes] = []
    total = 0
    chunk_size = 64 * 1024
    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise AppProblemException(
                ErrorCode.VALIDATION_ERROR,
                detail="Ukuran file bukti pembayaran melebihi batas maksimum 2 MB.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@router.post(
    "",
    response_model=OrderDetailResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="createOrder",
)
def create_order(
    payload: CreateOrderRequest,
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetailResponse:
    """Create a manual QRIS order with collision-free 1-99 unique code and 24h expiry."""
    order = _qris_provider.create_order(
        db,
        user_id=user.id,
        plan_id=payload.plan_id,
        org_id=payload.org_id,
    )
    plan = db.get(Plan, order.plan_id)
    plan_name = plan.name if plan is not None else "Paket Kredit"
    return to_order_detail_response(
        _qris_provider,
        order,
        plan_name=plan_name,
        user_email=user.email,
    )


@router.get("", response_model=OrderListResponse, operation_id="listUserOrders")
def list_user_orders(
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderListResponse:
    """List all orders belonging to the authenticated Web user."""
    expire_stale_orders(db, user_id=user.id)

    rows = db.execute(
        select(Order, Plan.name)
        .join(Plan, Plan.id == Order.plan_id)
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
    ).all()
    items = [to_order_summary(order, plan_name=str(plan_name)) for order, plan_name in rows]
    return OrderListResponse(items=items)


@router.get("/{id}", response_model=OrderDetailResponse, operation_id="getOrderDetail")
def get_order_detail(
    id: uuid.UUID,
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetailResponse:
    """Return QRIS payment instructions and status for an order owned by the current user."""
    expire_stale_orders(db, user_id=user.id)

    row = db.execute(
        select(Order, Plan.name)
        .join(Plan, Plan.id == Order.plan_id)
        .where(Order.id == id, Order.user_id == user.id)
    ).first()
    if row is None:
        raise AppProblemException(ErrorCode.NOT_FOUND, detail="Pesanan tidak ditemukan.")

    order, plan_name = row[0], str(row[1])
    return to_order_detail_response(
        _qris_provider,
        order,
        plan_name=plan_name,
        user_email=user.email,
    )


@router.post(
    "/{id}/confirm-payment",
    response_model=OrderDetailResponse,
    operation_id="confirmOrderPayment",
)
async def confirm_order_payment(
    id: uuid.UUID,
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
    proof: Annotated[UploadFile | None, File()] = None,
    notes: Annotated[str | None, Form(max_length=300)] = None,
) -> OrderDetailResponse:
    """Move order to MENUNGGU_VERIFIKASI and optionally upload magic-bytes-validated proof."""
    _ = notes  # Accepted per OpenAPI contract; payment verification relies on QRIS mutation
    expire_stale_orders(db, user_id=user.id)

    order = db.execute(
        select(Order).where(Order.id == id, Order.user_id == user.id)
    ).scalar_one_or_none()
    if order is None:
        raise AppProblemException(ErrorCode.NOT_FOUND, detail="Pesanan tidak ditemukan.")

    now = datetime.now(UTC)
    if order.status != "MENUNGGU_PEMBAYARAN":
        raise AppProblemException(
            ErrorCode.CONFLICT,
            detail=f"Pesanan berstatus '{order.status}' dan tidak dapat dikonfirmasi lagi.",
        )
    if order.expires_at < now:
        order.status = "KEDALUWARSA"
        db.commit()
        raise AppProblemException(
            ErrorCode.CONFLICT,
            detail="Pesanan telah kedaluwarsa (> 24 jam). Silakan buat pesanan baru.",
        )

    if proof is not None:
        raw_bytes = await _read_bounded_upload(proof)
        if raw_bytes or proof.filename:
            storage_path = upload_payment_proof(order_id=order.id, data=raw_bytes)
            order.proof_storage_path = storage_path

    # No temporary bonus credits are ever granted prior to manual admin mutation verification
    order.status = "MENUNGGU_VERIFIKASI"
    order.confirmed_by_user_at = now
    db.commit()
    db.refresh(order)

    plan = db.get(Plan, order.plan_id)
    plan_name = plan.name if plan is not None else "Paket Kredit"
    return to_order_detail_response(
        _qris_provider,
        order,
        plan_name=plan_name,
        user_email=user.email,
    )
