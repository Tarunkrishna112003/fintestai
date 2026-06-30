from __future__ import annotations

from fintestai.models import PaymentRequest, PaymentResponse, PaymentRail

SANCTIONED_COUNTRIES = {"IR", "KP", "SY"}
HIGH_RISK_KEYWORDS = {"sanction", "blocked", "terror", "weapon"}
RAIL_LIMITS = {
    PaymentRail.ACH: 100_000.00,
    PaymentRail.FEDWIRE: 5_000_000.00,
    PaymentRail.SWIFT: 2_000_000.00,
    PaymentRail.CHIPS: 3_000_000.00,
}
FX_TO_USD = {
    "USD": 1.0,
    "EUR": 1.08,
    "GBP": 1.27,
    "CAD": 0.73,
    "INR": 0.012,
}


def normalize_amount_usd(payment: PaymentRequest) -> float:
    return round(payment.amount * FX_TO_USD.get(payment.currency, 1.0), 2)


def score_payment(payment: PaymentRequest) -> int:
    score = 5
    usd_amount = normalize_amount_usd(payment)
    if usd_amount > 50_000:
        score += 20
    if usd_amount > 500_000:
        score += 25
    if payment.creditor_country in SANCTIONED_COUNTRIES:
        score += 70
    lowered = f"{payment.creditor_name} {payment.reference}".lower()
    if any(keyword in lowered for keyword in HIGH_RISK_KEYWORDS):
        score += 45
    if payment.debtor_account == payment.creditor_account:
        score += 20
    return min(score, 100)


def evaluate_payment(payment: PaymentRequest) -> PaymentResponse:
    usd_amount = normalize_amount_usd(payment)
    limit = RAIL_LIMITS[payment.rail]
    risk_score = score_payment(payment)

    if payment.currency not in FX_TO_USD:
        return PaymentResponse(
            transaction_id=payment.transaction_id,
            status="REJECTED",
            reason_code="UNSUPPORTED_CURRENCY",
            reason="Currency is not supported by this payment platform.",
            risk_score=risk_score,
            normalized_amount_usd=usd_amount,
        )

    if payment.debtor_account == payment.creditor_account:
        return PaymentResponse(
            transaction_id=payment.transaction_id,
            status="REJECTED",
            reason_code="SAME_ACCOUNT",
            reason="Debtor and creditor accounts cannot be identical.",
            risk_score=risk_score,
            normalized_amount_usd=usd_amount,
        )

    if usd_amount > limit:
        return PaymentResponse(
            transaction_id=payment.transaction_id,
            status="PENDING_REVIEW",
            reason_code="RAIL_LIMIT_REVIEW",
            reason="Payment exceeds rail threshold and requires manual review.",
            risk_score=risk_score,
            normalized_amount_usd=usd_amount,
        )

    if payment.creditor_country in SANCTIONED_COUNTRIES or risk_score >= 80:
        return PaymentResponse(
            transaction_id=payment.transaction_id,
            status="PENDING_REVIEW",
            reason_code="AML_SANCTIONS_REVIEW",
            reason="Payment requires AML or sanctions review.",
            risk_score=risk_score,
            normalized_amount_usd=usd_amount,
        )

    return PaymentResponse(
        transaction_id=payment.transaction_id,
        status="ACCEPTED",
        reason_code="OK",
        reason="Payment accepted for processing.",
        risk_score=risk_score,
        normalized_amount_usd=usd_amount,
    )
