"""Provider-agnostic payment adapter interface ready for Upgrade 2 Midtrans (TRD §9.2, T21)."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db.models import Order


@dataclass(frozen=True)
class PaymentInstructions:
    """Standard payment instructions returned to the frontend checkout view."""

    order_code: str
    merchant_name: str
    base_amount: int
    unique_code: int
    payable_amount: int
    qris_image_url: str | None
    whatsapp_confirm_url: str
    operational_hours: str
    expires_at_iso: str


class PaymentProvider(ABC):
    """Abstract payment provider implemented by `ManualQrisProvider` (Stage 0) & Midtrans (U2)."""

    @abstractmethod
    def create_order(
        self,
        db: Session,
        *,
        user_id: uuid.UUID,
        plan_id: uuid.UUID,
        org_id: uuid.UUID | None = None,
    ) -> Order:
        """Create a new order for the given user and plan."""

    @abstractmethod
    def get_payment_instructions(
        self,
        order: Order,
        *,
        user_email: str,
        plan_name: str,
    ) -> PaymentInstructions:
        """Build checkout instructions (QRIS image URL, payable amount, WhatsApp URL)."""

    @abstractmethod
    def confirm(
        self,
        db: Session,
        *,
        order_id: uuid.UUID,
        actor_id: uuid.UUID,
        note: str | None = None,
    ) -> Order:
        """Atomically approve/confirm an order and grant credits or API quota."""
