"""
Email notifications via Mailpit SMTP.
"""

import logging
from datetime import datetime
from email.message import EmailMessage
from typing import Any
from zoneinfo import ZoneInfo

import aiosmtplib

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
IST = ZoneInfo("Asia/Kolkata")


def _ist_now() -> str:
    return datetime.now(IST).strftime("%d %b %Y, %I:%M:%S %p IST")


def _money(value: Any) -> str:
    try:
        return f"USD {float(value):,.2f}"
    except (TypeError, ValueError):
        return str(value or "n/a")


def _build_message(subject: str, body: str, to_email: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body)
    return message


async def send_email(subject: str, body: str, to_email: str | None = None) -> None:
    if not settings.MAIL_ENABLED:
        logger.info("Mail disabled. Skip send: %s", subject)
        return

    target = to_email or settings.MAIL_TO_FINANCE
    message = _build_message(subject, body, target)
    try:
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            start_tls=False,
        )
        logger.info("Email sent via Mailpit: %s -> %s", subject, target)
    except Exception as e:
        logger.warning("Email send failed: %s", e)


async def notify(event_type: str, payload: dict[str, Any]) -> None:
    logger.info("Notification queued [%s]: %s", event_type, payload)
    when = _ist_now()
    customer = payload.get("customer_name") or "Customer"
    contract = payload.get("contract_number") or f"Contract {payload.get('contract_id', '')}".strip()
    variance_id = payload.get("variance_id")
    amount = _money(payload.get("amount") or payload.get("variance_amount"))

    if event_type == "investigation.completed":
        subject = f"RevenueGuard · Approval needed · {customer} {contract} · Case {variance_id}"
        body = (
            f"Finance Manager,\n\n"
            f"Investigation for {customer} ({contract}) is complete and waiting for your decision.\n\n"
            f"Case ID: {variance_id}\n"
            f"Investigation ID: {payload.get('investigation_id')}\n"
            f"Expected: {_money(payload.get('expected_amount'))}\n"
            f"Actual: {_money(payload.get('actual_amount'))}\n"
            f"Variance: {_money(payload.get('variance_amount'))}\n"
            f"Root cause: {payload.get('root_cause') or 'See case file'}\n"
            f"Queued at: {when}\n\n"
            f"Approve in Control Tower to post the billing adjustment, or reject to leave billing unchanged.\n\n"
            f"RevenueGuard AI\n"
        )
        await send_email(subject, body)
    elif event_type == "recovery.completed":
        subject = (
            f"RevenueGuard · Recovery posted · {customer} {contract} · "
            f"{payload.get('invoice_number')} · {amount}"
        )
        body = (
            f"Finance Manager,\n\n"
            f"The approved recovery for {customer} ({contract}) has been posted to billing.\n\n"
            f"Case ID: {variance_id}\n"
            f"Recovery ID: {payload.get('recovery_id')}\n"
            f"Adjustment amount: {amount}\n"
            f"Adjustment invoice: {payload.get('invoice_number')}\n"
            f"Contract ID: {payload.get('contract_id')}\n"
            f"Posted at: {when}\n\n"
            f"Expected and Actual now match for this period. No further action is required unless a new source event arrives.\n\n"
            f"RevenueGuard AI\n"
        )
        await send_email(subject, body)
    elif event_type == "variance.detected":
        subject = (
            f"RevenueGuard · Variance detected · {contract} · "
            f"{amount} · {str(payload.get('severity') or 'unrated').upper()}"
        )
        body = (
            f"Finance Operations,\n\n"
            f"A revenue variance was detected on {contract}.\n\n"
            f"Expected: {_money(payload.get('expected_amount'))}\n"
            f"Actual: {_money(payload.get('actual_amount'))}\n"
            f"Variance: {amount}\n"
            f"Severity: {payload.get('severity')}\n"
            f"Case ID: {variance_id}\n"
            f"Detected at: {when}\n\n"
            f"Investigation will run next if the leak is above the review threshold.\n\n"
            f"RevenueGuard AI\n"
        )
        await send_email(subject, body)
    else:
        subject = f"RevenueGuard · {event_type} · {customer} {contract}".strip()
        body = (
            f"RevenueGuard event: {event_type}\n"
            f"Time: {when}\n\n"
            + "\n".join(f"{key}: {value}" for key, value in payload.items())
            + "\n\nRevenueGuard AI\n"
        )
        await send_email(subject, body)