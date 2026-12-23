"""Tests for modules that were omitted from coverage."""

import pytest

import app.services.notification as notification
from app.kafka.topics import ALL_TOPICS, RECONCILE_TOPICS, VARIANCE_EVENTS
from app.mocks.erp import post_revenue_adjustment


def test_kafka_topic_names():
    assert VARIANCE_EVENTS == "variance-events"
    assert "billing-events" in RECONCILE_TOPICS
    assert VARIANCE_EVENTS in ALL_TOPICS
    assert len(ALL_TOPICS) >= 4


@pytest.mark.asyncio
async def test_erp_mock_posts_adjustment():
    result = await post_revenue_adjustment(1, 50000, "ADJ-0001-001")
    assert result["system"] == "erp-mock"
    assert result["status"] == "posted"
    assert result["contract_id"] == 1
    assert result["reference"] == "ADJ-0001-001"


def test_build_email_message():
    message = notification._build_message("Hello", "Body text", "finance@revenueguard.local")
    assert message["Subject"] == "Hello"
    assert message["To"] == "finance@revenueguard.local"


@pytest.mark.asyncio
async def test_send_email_skipped_when_disabled(monkeypatch):
    monkeypatch.setattr(notification.settings, "MAIL_ENABLED", False)
    await notification.send_email("Skip me", "no send")


@pytest.mark.asyncio
async def test_send_email_handles_smtp_error(monkeypatch):
    monkeypatch.setattr(notification.settings, "MAIL_ENABLED", True)

    async def fail_send(*args, **kwargs):
        raise RuntimeError("smtp down")

    monkeypatch.setattr(notification.aiosmtplib, "send", fail_send)
    await notification.send_email("Fail", "body", "ops@revenueguard.local")


@pytest.mark.asyncio
async def test_notify_all_event_types(monkeypatch):
    monkeypatch.setattr(notification.settings, "MAIL_ENABLED", False)
    await notification.notify("investigation.completed", {"investigation_id": 1, "variance_id": 1})
    await notification.notify("recovery.completed", {"recovery_id": 1, "amount": "50000"})
    await notification.notify("variance.detected", {"contract_number": "CNT-2026-0012"})
    await notification.notify("custom.event", {"ok": True})