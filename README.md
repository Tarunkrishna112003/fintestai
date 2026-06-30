# FinTestAI

FinTestAI is a portfolio-ready MVP for **AI-assisted regression, contract, resilience, and load testing during legacy-to-microservices payment modernization**.

It is designed to demonstrate the kind of engineering story that large banking technology teams care about:

- safe modernization of legacy behavior,
- automated testing from realistic payment edge cases,
- API behavioral parity checks,
- event-driven resilience testing,
- basic scalability/load testing,
- audit-style evidence reports for regulated environments.

> This is not a production banking system. It is a clean, runnable demo you can discuss in interviews and extend into a stronger capstone or SaaS prototype.

---

## What this project includes

```text
fintestai/
  cli.py                  # Typer CLI: generate cases and run full test suite
  generator.py            # AI-style deterministic test case generator
  runner.py               # async regression/contract/load runner
  events.py               # Kafka-like event resilience simulation
  report.py               # JSON and HTML evidence report generator
  rules.py                # shared payment business rules
  models.py               # Pydantic models
services/
  legacy_payment_service/ # baseline legacy API simulator
  modern_payment_service/ # modernization target API simulator
tests/                    # unit tests
.github/workflows/ci.yml  # CI pipeline
Dockerfile
docker-compose.yml
```

---

## Architecture

```text
          Generated banking edge cases
                    |
                    v
+-------------------+-------------------+
|               FinTestAI               |
| regression | contract | events | load |
+---------+-------------------+---------+
          |                   |
          v                   v
 Legacy Payment API     Modern Payment API
 baseline behavior      migration target
          |                   |
          +---------+---------+
                    v
          Evidence report: JSON + HTML
```

---

## Demo value for Bank of America-style roles

This project maps well to modernization roles involving Java/Spring Boot, APIs, Kafka/event-driven systems, Docker/Kubernetes, CI/CD, testing, risk controls, and observability.

The key interview message:

> “I built a tool that helps modernize critical payment systems safely by comparing legacy and modern behavior, generating edge-case tests, simulating event failure modes, checking scalability, and producing audit-ready evidence.”

---

## Fast start with Docker

```bash
docker compose up --build
```

When the run finishes, reports are written to:

```text
reports/evidence_report.json
reports/evidence_report.html
```

Open the HTML file in your browser.

---

## Local development setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .
```

Run tests:

```bash
pytest -q
```

Run linting and type checks:

```bash
ruff check .
mypy fintestai services
```

---

## Run the services manually

Terminal 1:

```bash
uvicorn services.legacy_payment_service.main:app --host 127.0.0.1 --port 8001
```

Terminal 2:

```bash
uvicorn services.modern_payment_service.main:app --host 127.0.0.1 --port 8002
```

Terminal 3:

```bash
fintestai run --legacy-url http://127.0.0.1:8001 --modern-url http://127.0.0.1:8002
```

---

## Generate test cases only

```bash
fintestai generate-cases --output sample_data/generated_cases.json
```

The generated scenarios include:

- valid Fedwire payment,
- same-account rejection,
- unsupported currency,
- ACH rail limit review,
- sanctioned-country review,
- risky payment reference review,
- large SWIFT review,
- FX normalization,
- CHIPS high-value payment.

---

## What the evidence report proves

The report shows:

1. **Regression and contract parity**  
   The modern API is compared against the legacy API on critical business fields such as status, reason code, risk score, and normalized amount.

2. **Event resilience**  
   The event simulator checks duplicate event handling, out-of-order events, and dead-letter behavior for invalid transactions.

3. **Load test signal**  
   The load runner reports success rate, p50, p95, p99, and max latency.

4. **Audit-style traceability**  
   JSON and HTML reports show what was tested, what passed, and what needs review.

---

## Example resume bullet

> Built FinTestAI, an AI-assisted regression, contract, and resilience testing platform for legacy-to-microservices payment modernization. Integrated FastAPI, async HTTP testing, event-driven failure simulation, CI/CD checks, load metrics, and audit-ready evidence reports for regulated banking workflows.

---

## How to make it stronger before applying

Recommended next upgrades:

1. Add a Java Spring Boot version of the modern service.
2. Replace the in-memory event simulator with real Kafka using Testcontainers.
3. Add OpenTelemetry traces and Prometheus metrics.
4. Add Pact contract tests.
5. Add a small React dashboard for report history.
6. Add optional LLM integration that converts user stories or OpenAPI specs into test cases.

---

## Design choices

- **No external AI API is required by default.** The generator is deterministic so the demo is repeatable and safe.
- **FastAPI is used for speed of demonstration.** The architecture is intentionally service-oriented and can be ported to Spring Boot.
- **Reports are file-based.** This keeps the project easy to run in interviews, GitHub Actions, and Docker.
- **Business rules are shared in this MVP.** In a real modernization, the modern service would evolve separately, and FinTestAI would catch behavioral drift.

---

## Useful interview explanation

A concise explanation you can give:

> “FinTestAI simulates a legacy payment API and a modern microservice. It generates banking edge cases, sends them to both systems, compares behavior, simulates Kafka-like duplicate and out-of-order events, runs load checks, and produces an evidence report. The project shows I understand not only AI automation, but also modernization risk, testing discipline, resilience, and regulated-system traceability.”
