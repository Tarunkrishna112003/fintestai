from fintestai.generator import baseline_payment
from fintestai.models import PaymentRail
from fintestai.rules import evaluate_payment


def test_golden_path_is_accepted() -> None:
    result = evaluate_payment(baseline_payment())
    assert result.status == "ACCEPTED"
    assert result.reason_code == "OK"


def test_same_account_rejected() -> None:
    payment = baseline_payment().model_copy(update={"creditor_account": "US1234567890"})
    result = evaluate_payment(payment)
    assert result.status == "REJECTED"
    assert result.reason_code == "SAME_ACCOUNT"


def test_ach_limit_pending_review() -> None:
    payment = baseline_payment().model_copy(update={"rail": PaymentRail.ACH, "amount": 250_000})
    result = evaluate_payment(payment)
    assert result.status == "PENDING_REVIEW"
    assert result.reason_code == "RAIL_LIMIT_REVIEW"


def test_sanctioned_country_pending_review() -> None:
    payment = baseline_payment().model_copy(update={"creditor_country": "IR"})
    result = evaluate_payment(payment)
    assert result.status == "PENDING_REVIEW"
    assert result.reason_code == "AML_SANCTIONS_REVIEW"
