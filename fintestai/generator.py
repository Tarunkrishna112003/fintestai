from __future__ import annotations

from copy import deepcopy

from fintestai.models import PaymentRail, PaymentRequest, TestCase


def baseline_payment(transaction_id: str = "TXN-BASE-0001") -> PaymentRequest:
    return PaymentRequest(
        transaction_id=transaction_id,
        amount=1250.75,
        currency="USD",
        debtor_account="US1234567890",
        creditor_account="US9988776655",
        creditor_name="Acme Supplies LLC",
        creditor_country="US",
        rail=PaymentRail.FEDWIRE,
        reference="Invoice 2026-042",
    )


def deterministic_ai_test_cases() -> list[TestCase]:
    """Generate banking edge cases without requiring any external LLM.

    The function behaves like a safe AI copilot: it expands a golden-path transaction into
    scenarios a banking engineer should remember during payment modernization.
    """
    base = baseline_payment()
    cases: list[TestCase] = [
        TestCase(
            name="golden_path_fedwire",
            category="regression",
            request=base,
            expected_status="ACCEPTED",
            expected_reason_code="OK",
            notes="Baseline valid domestic wire transfer.",
        )
    ]

    def mutated(name: str, category: str, **changes: object) -> TestCase:
        req = deepcopy(base)
        for key, value in changes.items():
            setattr(req, key, value)
        req.transaction_id = f"TXN-{name.upper().replace('_', '-')[:48]}"
        return TestCase(name=name, category=category, request=req)

    cases.extend(
        [
            mutated(
                "same_account_rejected",
                "validation",
                creditor_account=base.debtor_account,
            ),
            mutated(
                "unsupported_currency_rejected",
                "validation",
                currency="XYZ",
            ),
            mutated(
                "ach_limit_pending_review",
                "limits",
                rail=PaymentRail.ACH,
                amount=250_000.00,
            ),
            mutated(
                "sanctioned_country_pending_review",
                "aml_sanctions",
                creditor_country="IR",
            ),
            mutated(
                "high_risk_reference_pending_review",
                "aml_sanctions",
                reference="Possible sanctioned party review",
            ),
            mutated(
                "swift_large_amount_review",
                "limits",
                rail=PaymentRail.SWIFT,
                amount=3_500_000.00,
                currency="USD",
            ),
            mutated(
                "eur_fx_normalization",
                "currency",
                currency="EUR",
                amount=10_000.00,
            ),
            mutated(
                "chips_valid_high_value",
                "rail_behavior",
                rail=PaymentRail.CHIPS,
                amount=750_000.00,
            ),
        ]
    )
    return cases
