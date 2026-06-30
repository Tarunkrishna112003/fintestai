from __future__ import annotations

from fastapi import FastAPI

from fintestai.models import PaymentRequest, PaymentResponse
from fintestai.rules import evaluate_payment

app = FastAPI(
    title="Modern Payment Microservice Simulator",
    version="0.1.0",
    description="A cloud-ready payment microservice used as the modernization target.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "modern"}


@app.post("/payments", response_model=PaymentResponse)
def create_payment(payment: PaymentRequest) -> PaymentResponse:
    # Keep this function intentionally thin. In a real migration, this service would evolve
    # independently, and FinTestAI would catch behavioral drift against the legacy baseline.
    return evaluate_payment(payment)
