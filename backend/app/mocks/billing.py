"""
Mock billing system.

This stands in for a real billing platform (Stripe, Zuora, SAP Convergent Invoicing).
It only creates an adjustment invoice in our database.
"""

import logging
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Invoice, InvoiceLine
from app.db.models.enums import InvoiceStatus

logger = logging.getLogger(__name__)


async def create_adjustment_invoice(
    session: AsyncSession,
    contract_id: int,
    amount: Decimal,
    description: str,
) -> Invoice:
    count_result = await session.execute(select(Invoice).where(Invoice.contract_id == contract_id))
    existing = len(count_result.scalars().all())
    invoice_number = f"ADJ-{contract_id:04d}-{existing + 1:03d}"

    invoice = Invoice(
        contract_id=contract_id,
        invoice_number=invoice_number,
        invoice_date=date.today(),
        total_amount=amount,
        status=InvoiceStatus.ISSUED,
    )
    session.add(invoice)
    await session.flush()

    session.add(
        InvoiceLine(
            invoice_id=invoice.id,
            description=description,
            quantity=Decimal("1"),
            unit_price=amount,
            line_amount=amount,
        )
    )
    await session.flush()
    logger.info("Billing mock created adjustment invoice %s for %s", invoice_number, amount)
    return invoice