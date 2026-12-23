"""
Kafka topic names.

Kafka is the event backbone only.
It does not calculate money. The variance engine does that.
"""

CONTRACT_EVENTS = "contract-events"
USAGE_EVENTS = "usage-events"
BILLING_EVENTS = "billing-events"
PAYMENT_EVENTS = "payment-events"
VARIANCE_EVENTS = "variance-events"

RECONCILE_TOPICS = [
    CONTRACT_EVENTS,
    USAGE_EVENTS,
    BILLING_EVENTS,
    PAYMENT_EVENTS,
]

ALL_TOPICS = RECONCILE_TOPICS + [VARIANCE_EVENTS]