from __future__ import annotations

from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


class PaymentRail(str, Enum):
    ACH = "ACH"
    FEDWIRE = "FEDWIRE"
    SWIFT = "SWIFT"
    CHIPS = "CHIPS"


class PaymentRequest(BaseModel):
    transaction_id: str = Field(min_length=8, max_length=64)
    amount: float = Field(gt=0, le=10_000_000)
    currency: str = Field(min_length=3, max_length=3)
    debtor_account: str = Field(min_length=6, max_length=34)
    creditor_account: str = Field(min_length=6, max_length=34)
    creditor_name: str = Field(min_length=1, max_length=100)
    creditor_country: str = Field(min_length=2, max_length=2)
    rail: PaymentRail
    reference: str = Field(default="", max_length=140)

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.upper()

    @field_validator("creditor_country")
    @classmethod
    def uppercase_country(cls, value: str) -> str:
        return value.upper()


class PaymentResponse(BaseModel):
    transaction_id: str
    status: Literal["ACCEPTED", "REJECTED", "PENDING_REVIEW"]
    reason_code: str
    reason: str
    risk_score: int = Field(ge=0, le=100)
    normalized_amount_usd: float


class TestCase(BaseModel):
    name: str
    category: str
    request: PaymentRequest
    expected_status: str | None = None
    expected_reason_code: str | None = None
    notes: str = ""


class TestResult(BaseModel):
    name: str
    category: str
    passed: bool
    legacy_status_code: int
    modern_status_code: int
    legacy_response: dict[str, Any]
    modern_response: dict[str, Any]
    differences: list[str]


class EventResult(BaseModel):
    scenario: str
    passed: bool
    processed: int
    duplicates_ignored: int
    dead_letters: int
    notes: str


class LoadResult(BaseModel):
    total_requests: int
    concurrency: int
    success_rate: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    max_ms: float


class RunSummary(BaseModel):
    regression: list[TestResult]
    event_resilience: list[EventResult]
    load: LoadResult | None
    overall_passed: bool
