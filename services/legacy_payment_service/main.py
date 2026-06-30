from __future__ import annotations

from fastapi import FastAPI
from pydantic import ValidationError

from fintestai.models import PaymentRequest, PaymentResponse
from fintestai.rules import evaluate_payment

app = FastAPI(
    title="Legacy Payment Service Simulator",
    version="0.1.0",
    description="A stable legacy payment API used as the behavioral baseline.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "legacy"}


@app.post("/payments", response_model=PaymentResponse)
def create_payment(payment: PaymentRequest) -> PaymentResponse:
    try:
        return evaluate_payment(payment)
    except ValidationError as exc:
        raise exc
