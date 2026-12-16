"""Admin FIFO QRIS verification queue & atomic approve/reject endpoints (`/admin/orders`) (T21)."""

from __future__ import annotations

import math
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.billing.manual_qris import (
    ManualQrisProvider,
    expire_stale_orders,
    to_order_detail_response,
)
from app.db.models import Order, Plan, User
from app.db.session import get_db
from app.schemas.billing import (
    OrderDetailResponse,
    PaginatedAdminOrdersResponse,
    RejectReasonRequest,
)
from app.schemas.common import OrderStatus

router = APIRouter(prefix="/admin/orders", tags=["Admin"])
_qris_provider = ManualQrisProvider()


@router.get("", response_model=PaginatedAdminOrdersResponse, operation_id="listAdminOrders")
def list_admin_orders(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    status: Annotated[OrderStatus, Query()] = "MENUNGGU_VERIFIKASI",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedAdminOrdersResponse:
    """List QRIS orders in FIFO order for manual admin verification."""
    expire_stale_orders(db)

    total_items = int(
        db.execute(
            select(func.count()).select_from(Order).where(Order.status == status)
        ).scalar_one()
    )
    total_pages = math.ceil(total_items / page_size) if total_items > 0 else 0

    rows = db.execute(
        select(Order, Plan.name, User.email)
        .join(Plan, Plan.id == Order.plan_id)
        .join(User, User.id == Order.user_id)
        .where(Order.status == status)
        .order_by(Order.confirmed_by_user_at.asc().nulls_last(), Order.created_at.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        to_order_detail_response(
            _qris_provider,
            order,
            plan_name=str(plan_name),
            user_email=str(user_email),
        )
        for order, plan_name, user_email in rows
    ]
    return PaginatedAdminOrdersResponse(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=total_pages,
    )


@router.post(
    "/{id}/approve",
    response_model=OrderDetailResponse,
    operation_id="approveAdminOrder",
)
def approve_admin_order(
    id: uuid.UUID,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetailResponse:
    """Atomically approve a MENUNGGU_VERIFIKASI order after checking QRIS mutation."""
    order = _qris_provider.confirm(db, order_id=id, actor_id=admin.id)
    plan = db.get(Plan, order.plan_id)
    owner = db.get(User, order.user_id)
    return to_order_detail_response(
        _qris_provider,
        order,
        plan_name=plan.name if plan is not None else "Paket Kredit",
        user_email=owner.email if owner is not None else "",
    )


@router.post(
    "/{id}/reject",
    response_model=OrderDetailResponse,
    operation_id="rejectAdminOrder",
)
def reject_admin_order(
    id: uuid.UUID,
    payload: RejectReasonRequest,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetailResponse:
    """Reject a QRIS order with a mandatory reason and immutable audit log."""
    order = _qris_provider.reject(db, order_id=id, actor_id=admin.id, reason=payload.reason)
    plan = db.get(Plan, order.plan_id)
    owner = db.get(User, order.user_id)
    return to_order_detail_response(
        _qris_provider,
        order,
        plan_name=plan.name if plan is not None else "Paket Kredit",
        user_email=owner.email if owner is not None else "",
    )
