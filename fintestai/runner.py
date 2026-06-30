from __future__ import annotations

import asyncio
import json
import statistics
import time
from dataclasses import dataclass
from typing import Any

import httpx

from fintestai.models import LoadResult, TestCase, TestResult

COMPARE_FIELDS = ["status", "reason_code", "risk_score", "normalized_amount_usd"]


@dataclass(frozen=True)
class ServicePair:
    legacy_url: str
    modern_url: str


def diff_responses(legacy: dict[str, Any], modern: dict[str, Any]) -> list[str]:
    differences: list[str] = []
    for field in COMPARE_FIELDS:
        if legacy.get(field) != modern.get(field):
            differences.append(f"{field}: legacy={legacy.get(field)!r}, modern={modern.get(field)!r}")
    return differences


async def _post_payment(client: httpx.AsyncClient, base_url: str, case: TestCase) -> tuple[int, dict[str, Any]]:
    response = await client.post(f"{base_url.rstrip('/')}/payments", json=case.request.model_dump(mode="json"))
    try:
        body = response.json()
    except json.JSONDecodeError:
        body = {"raw": response.text}
    return response.status_code, body


async def run_regression(pair: ServicePair, cases: list[TestCase], timeout_s: float = 10.0) -> list[TestResult]:
    limits = httpx.Limits(max_connections=50, max_keepalive_connections=20)
    async with httpx.AsyncClient(timeout=timeout_s, limits=limits) as client:
        results: list[TestResult] = []
        for case in cases:
            legacy_status, legacy_body = await _post_payment(client, pair.legacy_url, case)
            modern_status, modern_body = await _post_payment(client, pair.modern_url, case)
            differences = diff_responses(legacy_body, modern_body)
            if legacy_status != modern_status:
                differences.append(f"http_status: legacy={legacy_status}, modern={modern_status}")
            if case.expected_status and modern_body.get("status") != case.expected_status:
                differences.append(
                    f"expected_status: expected={case.expected_status}, actual={modern_body.get('status')}"
                )
            if case.expected_reason_code and modern_body.get("reason_code") != case.expected_reason_code:
                differences.append(
                    "expected_reason_code: "
                    f"expected={case.expected_reason_code}, actual={modern_body.get('reason_code')}"
                )
            results.append(
                TestResult(
                    name=case.name,
                    category=case.category,
                    passed=not differences,
                    legacy_status_code=legacy_status,
                    modern_status_code=modern_status,
                    legacy_response=legacy_body,
                    modern_response=modern_body,
                    differences=differences,
                )
            )
        return results


async def run_load(
    target_url: str,
    case: TestCase,
    total_requests: int = 100,
    concurrency: int = 10,
    timeout_s: float = 10.0,
) -> LoadResult:
    if total_requests <= 0:
        raise ValueError("total_requests must be positive")
    if concurrency <= 0:
        raise ValueError("concurrency must be positive")

    semaphore = asyncio.Semaphore(concurrency)
    latencies_ms: list[float] = []
    successes = 0
    limits = httpx.Limits(max_connections=concurrency * 2, max_keepalive_connections=concurrency)

    async with httpx.AsyncClient(timeout=timeout_s, limits=limits) as client:

        async def one(index: int) -> bool:
            nonlocal successes
            payload = case.request.model_copy(update={"transaction_id": f"LOAD-{index:08d}"})
            async with semaphore:
                start = time.perf_counter()
                try:
                    response = await client.post(
                        f"{target_url.rstrip('/')}/payments", json=payload.model_dump(mode="json")
                    )
                    ok = response.status_code == 200
                except httpx.HTTPError:
                    ok = False
                elapsed = (time.perf_counter() - start) * 1000
                latencies_ms.append(elapsed)
                if ok:
                    successes += 1
                return ok

        await asyncio.gather(*(one(i) for i in range(total_requests)))

    sorted_latencies = sorted(latencies_ms)

    def percentile(p: float) -> float:
        if not sorted_latencies:
            return 0.0
        index = min(round((len(sorted_latencies) - 1) * p), len(sorted_latencies) - 1)
        return round(sorted_latencies[index], 2)

    return LoadResult(
        total_requests=total_requests,
        concurrency=concurrency,
        success_rate=round(successes / total_requests, 4),
        p50_ms=round(statistics.median(sorted_latencies), 2),
        p95_ms=percentile(0.95),
        p99_ms=percentile(0.99),
        max_ms=round(max(sorted_latencies), 2),
    )
