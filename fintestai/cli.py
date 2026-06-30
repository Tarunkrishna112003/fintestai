from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from fintestai.events import run_event_resilience_scenarios
from fintestai.generator import baseline_payment, deterministic_ai_test_cases
from fintestai.models import RunSummary
from fintestai.report import write_reports
from fintestai.runner import ServicePair, run_load, run_regression

app = typer.Typer(help="FinTestAI: AI-assisted payment modernization testing.")
console = Console()


@app.command()
def generate_cases(output: Path = typer.Option(Path("sample_data/generated_cases.json"))) -> None:
    """Generate AI-style deterministic banking test cases."""
    cases = deterministic_ai_test_cases()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "[\n" + ",\n".join(case.model_dump_json(indent=2) for case in cases) + "\n]",
        encoding="utf-8",
    )
    console.print(f"Wrote {len(cases)} cases to {output}")


@app.command()
def run(
    legacy_url: str = typer.Option("http://127.0.0.1:8001"),
    modern_url: str = typer.Option("http://127.0.0.1:8002"),
    output_dir: Path = typer.Option(Path("reports")),
    load_requests: int = typer.Option(100, min=1),
    load_concurrency: int = typer.Option(10, min=1),
    skip_load: bool = typer.Option(False),
) -> None:
    """Run regression, event resilience, and optional load tests."""

    async def _run() -> RunSummary:
        cases = deterministic_ai_test_cases()
        pair = ServicePair(legacy_url=legacy_url, modern_url=modern_url)
        regression = await run_regression(pair, cases)
        event_results = await run_event_resilience_scenarios(baseline_payment())
        load = None
        if not skip_load:
            load = await run_load(modern_url, cases[0], load_requests, load_concurrency)
        overall_passed = (
            all(result.passed for result in regression)
            and all(result.passed for result in event_results)
            and (load is None or load.success_rate >= 0.99)
        )
        return RunSummary(
            regression=regression,
            event_resilience=event_results,
            load=load,
            overall_passed=overall_passed,
        )

    summary = asyncio.run(_run())
    json_path, html_path = write_reports(summary, output_dir)

    table = Table(title="FinTestAI Run Summary")
    table.add_column("Area")
    table.add_column("Passed")
    table.add_column("Total")
    table.add_row(
        "Regression",
        str(sum(result.passed for result in summary.regression)),
        str(len(summary.regression)),
    )
    table.add_row(
        "Event Resilience",
        str(sum(result.passed for result in summary.event_resilience)),
        str(len(summary.event_resilience)),
    )
    if summary.load:
        table.add_row("Load Success Rate", f"{summary.load.success_rate:.2%}", str(summary.load.total_requests))
    console.print(table)
    console.print(f"JSON report: {json_path}")
    console.print(f"HTML report: {html_path}")
    raise typer.Exit(code=0 if summary.overall_passed else 1)


if __name__ == "__main__":
    app()
