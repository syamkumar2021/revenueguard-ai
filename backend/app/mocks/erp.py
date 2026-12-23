"""
Mock ERP system.

This stands in for SAP / Oracle. For the MVP we only record that
the ERP was updated. No external HTTP call is made.
"""

import logging
from decimal import Decimal

logger = logging.getLogger(__name__)


async def post_revenue_adjustment(contract_id: int, amount: Decimal, reference: str) -> dict:
    logger.info(
        "ERP mock posted adjustment. contract_id=%s amount=%s reference=%s",
        contract_id,
        amount,
        reference,
    )
    return {
        "system": "erp-mock",
        "status": "posted",
        "contract_id": contract_id,
        "amount": str(amount),
        "reference": reference,
    }