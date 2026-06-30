from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Literal

from fintestai.models import EventResult, PaymentRequest
from fintestai.rules import evaluate_payment

EventType = Literal["PAYMENT_CREATED", "PAYMENT_CANCELLED"]


@dataclass(frozen=True)
class PaymentEvent:
    event_id: str
    event_type: EventType
    payment: PaymentRequest
    attempt: int = 1


@dataclass
class EventProcessor:
    processed_transaction_ids: set[str] = field(default_factory=set)
    processed_event_ids: set[str] = field(default_factory=set)
    dead_letters: list[PaymentEvent] = field(default_factory=list)
    duplicates_ignored: int = 0

    async def handle(self, event: PaymentEvent) -> None:
        await asyncio.sleep(0)
        if event.event_id in self.processed_event_ids:
            self.duplicates_ignored += 1
            return
        self.processed_event_ids.add(event.event_id)
        if event.event_type != "PAYMENT_CREATED":
            self.dead_letters.append(event)
            return
        result = evaluate_payment(event.payment)
        if result.status == "REJECTED":
            self.dead_letters.append(event)
            return
        self.processed_transaction_ids.add(event.payment.transaction_id)


async def run_event_resilience_scenarios(seed_payment: PaymentRequest) -> list[EventResult]:
    scenarios: list[EventResult] = []

    processor = EventProcessor()
    event = PaymentEvent("EVT-001", "PAYMENT_CREATED", seed_payment)
    await processor.handle(event)
    await processor.handle(event)
    scenarios.append(
        EventResult(
            scenario="duplicate_event_id_is_idempotent",
            passed=processor.duplicates_ignored == 1 and len(processor.processed_transaction_ids) == 1,
            processed=len(processor.processed_transaction_ids),
            duplicates_ignored=processor.duplicates_ignored,
            dead_letters=len(processor.dead_letters),
            notes="Duplicate message delivery should not create duplicate processing.",
        )
    )

    processor = EventProcessor()
    events = [
        PaymentEvent("EVT-STATUS-2", "PAYMENT_CANCELLED", seed_payment),
        PaymentEvent("EVT-STATUS-1", "PAYMENT_CREATED", seed_payment),
    ]
    await asyncio.gather(*(processor.handle(item) for item in events))
    scenarios.append(
        EventResult(
            scenario="out_of_order_events_do_not_crash_consumer",
            passed=len(processor.dead_letters) == 1 and len(processor.processed_transaction_ids) == 1,
            processed=len(processor.processed_transaction_ids),
            duplicates_ignored=processor.duplicates_ignored,
            dead_letters=len(processor.dead_letters),
            notes="Unexpected status events are dead-lettered while valid created events continue.",
        )
    )

    processor = EventProcessor()
    bad_payment = seed_payment.model_copy(update={"creditor_account": seed_payment.debtor_account})
    await processor.handle(PaymentEvent("EVT-BAD-1", "PAYMENT_CREATED", bad_payment))
    scenarios.append(
        EventResult(
            scenario="invalid_payment_is_dead_lettered",
            passed=len(processor.dead_letters) == 1 and len(processor.processed_transaction_ids) == 0,
            processed=len(processor.processed_transaction_ids),
            duplicates_ignored=processor.duplicates_ignored,
            dead_letters=len(processor.dead_letters),
            notes="Invalid transactions should be isolated for review instead of poisoning the stream.",
        )
    )
    return scenarios
