import pytest

from fintestai.events import run_event_resilience_scenarios
from fintestai.generator import baseline_payment


@pytest.mark.asyncio
async def test_event_resilience_scenarios_pass() -> None:
    results = await run_event_resilience_scenarios(baseline_payment())
    assert len(results) == 3
    assert all(result.passed for result in results)
