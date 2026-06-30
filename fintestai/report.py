from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from jinja2 import Template

from fintestai.models import RunSummary

HTML_TEMPLATE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>FinTestAI Evidence Report</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 32px; color: #1f2937; }
    h1, h2 { color: #111827; }
    .badge { padding: 4px 8px; border-radius: 6px; font-weight: 700; }
    .pass { background: #dcfce7; color: #166534; }
    .fail { background: #fee2e2; color: #991b1b; }
    table { border-collapse: collapse; width: 100%; margin-bottom: 24px; }
    th, td { border: 1px solid #d1d5db; padding: 8px; text-align: left; vertical-align: top; }
    th { background: #f3f4f6; }
    code { background: #f3f4f6; padding: 2px 4px; border-radius: 4px; }
    .small { color: #6b7280; font-size: 12px; }
  </style>
</head>
<body>
  <h1>FinTestAI Evidence Report</h1>
  <p class="small">Generated at {{ generated_at }}</p>
  <p>Overall result:
    {% if summary.overall_passed %}<span class="badge pass">PASSED</span>{% else %}<span class="badge fail">FAILED</span>{% endif %}
  </p>

  <h2>Regression and Contract Results</h2>
  <table>
    <thead><tr><th>Test</th><th>Category</th><th>Status</th><th>Differences</th></tr></thead>
    <tbody>
    {% for result in summary.regression %}
      <tr>
        <td>{{ result.name }}</td>
        <td>{{ result.category }}</td>
        <td>{% if result.passed %}<span class="badge pass">PASS</span>{% else %}<span class="badge fail">FAIL</span>{% endif %}</td>
        <td>{% if result.differences %}<ul>{% for diff in result.differences %}<li><code>{{ diff }}</code></li>{% endfor %}</ul>{% else %}No behavioral drift detected.{% endif %}</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>

  <h2>Event Resilience Results</h2>
  <table>
    <thead><tr><th>Scenario</th><th>Status</th><th>Processed</th><th>Duplicates Ignored</th><th>Dead Letters</th><th>Notes</th></tr></thead>
    <tbody>
    {% for result in summary.event_resilience %}
      <tr>
        <td>{{ result.scenario }}</td>
        <td>{% if result.passed %}<span class="badge pass">PASS</span>{% else %}<span class="badge fail">FAIL</span>{% endif %}</td>
        <td>{{ result.processed }}</td>
        <td>{{ result.duplicates_ignored }}</td>
        <td>{{ result.dead_letters }}</td>
        <td>{{ result.notes }}</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>

  {% if summary.load %}
  <h2>Load Test</h2>
  <table>
    <tr><th>Total Requests</th><td>{{ summary.load.total_requests }}</td></tr>
    <tr><th>Concurrency</th><td>{{ summary.load.concurrency }}</td></tr>
    <tr><th>Success Rate</th><td>{{ summary.load.success_rate }}</td></tr>
    <tr><th>p50</th><td>{{ summary.load.p50_ms }} ms</td></tr>
    <tr><th>p95</th><td>{{ summary.load.p95_ms }} ms</td></tr>
    <tr><th>p99</th><td>{{ summary.load.p99_ms }} ms</td></tr>
    <tr><th>Max</th><td>{{ summary.load.max_ms }} ms</td></tr>
  </table>
  {% endif %}

  <h2>Audit Notes</h2>
  <p>This report is intended as portfolio evidence for migration testing: behavioral parity, event resilience, and basic scalability checks. It is not a substitute for formal bank certification, security review, or production validation.</p>
</body>
</html>
"""


def write_reports(summary: RunSummary, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "evidence_report.json"
    html_path = output_dir / "evidence_report.html"
    json_path.write_text(summary.model_dump_json(indent=2), encoding="utf-8")
    html = Template(HTML_TEMPLATE).render(
        summary=summary,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )
    html_path.write_text(html, encoding="utf-8")
    return json_path, html_path


def print_machine_summary(summary: RunSummary) -> str:
    return json.dumps(summary.model_dump(), indent=2)
