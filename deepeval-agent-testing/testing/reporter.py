"""Report generator for eval and benchmark test runs.

Produces:
  - A CSV results file for programmatic analysis
  - A self-contained HTML report with statistics, custom-field breakdowns,
    and an interactive results table (expandable rows, resizable columns)
"""

import csv
import random
from datetime import datetime
from pathlib import Path
from typing import Optional

from testing.runner import TestResult

RESULTS_DIR = Path("agent_results")

_COLOR_SUFFIXES = [
    "crimson_rose", "azure_sky", "emerald_dawn", "golden_tide",
    "silver_mist", "violet_peak", "cobalt_wave", "amber_glow",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _suffix() -> str:
    return random.choice(_COLOR_SUFFIXES)


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    sorted_v = sorted(values)
    idx = int(len(sorted_v) * p / 100)
    return round(sorted_v[min(idx, len(sorted_v) - 1)], 3)


def _time_stats(results: list[TestResult]) -> dict:
    times = [r.execution_time for r in results]
    if not times:
        return {}
    return {
        "avg": round(sum(times) / len(times), 3),
        "min": round(min(times), 3),
        "max": round(max(times), 3),
        "p50": _percentile(times, 50),
        "p75": _percentile(times, 75),
        "p90": _percentile(times, 90),
        "p99": _percentile(times, 99),
    }


def _breakdown_by_field(
    results: list[TestResult], mode: str
) -> dict[str, dict[str, dict]]:
    """Return per-field breakdown statistics."""
    if not results:
        return {}

    custom_keys = list(results[0].custom_fields.keys()) if results else []
    breakdown: dict[str, dict[str, dict]] = {}

    for key in custom_keys:
        groups: dict[str, list[TestResult]] = {}
        for r in results:
            val = r.custom_fields.get(key, "—")
            groups.setdefault(val, []).append(r)

        field_stats: dict[str, dict] = {}
        for val, group in groups.items():
            total = len(group)
            if mode == "eval":
                passed = sum(1 for r in group if r.status == "passed")
                field_stats[val] = {
                    "total": total,
                    "passed": passed,
                    "failed": total - passed,
                    "pass_rate": f"{passed / total * 100:.1f}%",
                }
            else:
                devs = [r.deviation for r in group if r.deviation is not None]
                field_stats[val] = {
                    "total": total,
                    "avg_deviation": f"{sum(devs) / len(devs):.1f}%" if devs else "—",
                    "min_deviation": f"{min(devs):.1f}%" if devs else "—",
                    "max_deviation": f"{max(devs):.1f}%" if devs else "—",
                }
        breakdown[key] = field_stats

    return breakdown


# ---------------------------------------------------------------------------
# CSV report
# ---------------------------------------------------------------------------

def write_csv(results: list[TestResult], mode: str, agent_name: str) -> Path:
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / f"{agent_name}_{mode}_results_{_suffix()}.csv"

    custom_keys = list(results[0].custom_fields.keys()) if results else []
    base_cols = [
        "id", "status", "metric_score", "threshold",
        "execution_time", "session_url", "reason",
        "input", "expected_output", "actual_output", "acceptance_criteria",
    ]
    if mode == "benchmark":
        base_cols.insert(2, "deviation")

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=base_cols + custom_keys)
        writer.writeheader()
        for r in results:
            row = {
                "id": r.id,
                "status": r.status,
                "metric_score": r.metric_score,
                "threshold": r.threshold,
                "execution_time": r.execution_time,
                "session_url": r.session_url,
                "reason": r.reason,
                "input": r.input,
                "expected_output": r.expected_output,
                "actual_output": r.actual_output,
                "acceptance_criteria": r.acceptance_criteria,
            }
            if mode == "benchmark":
                row["deviation"] = f"{r.deviation:+.1f}%" if r.deviation is not None else "—"
            row.update(r.custom_fields)
            writer.writerow(row)

    return path


# ---------------------------------------------------------------------------
# HTML report
# ---------------------------------------------------------------------------

def _esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _stat_card(label: str, value: str, colour: str = "blue") -> str:
    colours = {
        "blue": "bg-blue-50 border-blue-200 text-blue-800",
        "green": "bg-green-50 border-green-200 text-green-700",
        "red": "bg-red-50 border-red-200 text-red-700",
        "yellow": "bg-yellow-50 border-yellow-200 text-yellow-800",
        "gray": "bg-gray-50 border-gray-200 text-gray-700",
    }
    cls = colours.get(colour, colours["blue"])
    return (
        f'<div class="rounded-lg border {cls} p-4 text-center">'
        f'<p class="text-xs font-medium uppercase tracking-wide opacity-70">{_esc(label)}</p>'
        f'<p class="mt-1 text-2xl font-bold">{_esc(value)}</p>'
        f"</div>"
    )


def _breakdown_table(
    field_name: str, stats: dict[str, dict], mode: str
) -> str:
    if mode == "eval":
        headers = ["Value", "Total", "Passed", "Failed", "Pass Rate"]
    else:
        headers = ["Value", "Total", "Avg Deviation", "Min Deviation", "Max Deviation"]

    rows_html = ""
    for val, s in stats.items():
        if mode == "eval":
            badge_cls = "text-green-700 bg-green-100" if s["passed"] == s["total"] else "text-red-700 bg-red-100"
            cells = [
                _esc(val),
                str(s["total"]),
                str(s["passed"]),
                str(s["failed"]),
                f'<span class="px-2 py-0.5 rounded-full text-xs font-semibold {badge_cls}">{_esc(s["pass_rate"])}</span>',
            ]
        else:
            cells = [
                _esc(val),
                str(s["total"]),
                _esc(s["avg_deviation"]),
                _esc(s["min_deviation"]),
                _esc(s["max_deviation"]),
            ]
        rows_html += "<tr class='hover:bg-gray-50'>" + "".join(
            f"<td class='px-4 py-2 text-sm'>{c}</td>" for c in cells
        ) + "</tr>"

    header_html = "".join(
        f"<th class='px-4 py-2 text-left text-xs font-semibold text-gray-600 uppercase'>{h}</th>"
        for h in headers
    )

    return f"""
<div class="mb-6">
  <h3 class="text-sm font-semibold text-gray-700 mb-2 capitalize">Breakdown by {_esc(field_name)}</h3>
  <div class="overflow-x-auto rounded-lg border border-gray-200">
    <table class="min-w-full divide-y divide-gray-200">
      <thead class="bg-gray-50"><tr>{header_html}</tr></thead>
      <tbody class="divide-y divide-gray-100">{rows_html}</tbody>
    </table>
  </div>
</div>"""


def _results_table(results: list[TestResult], mode: str) -> str:
    custom_keys = list(results[0].custom_fields.keys()) if results else []

    # Build header
    base_headers = ["ID", "Status", "Score", "Threshold", "Time (s)"]
    if mode == "benchmark":
        base_headers.insert(2, "Deviation")
    all_headers = base_headers + [k.capitalize() for k in custom_keys] + ["Session"]
    header_html = "".join(
        f'<th class="px-3 py-2 text-left text-xs font-semibold text-gray-600 uppercase whitespace-nowrap cursor-col-resize select-none" '
        f'style="min-width:60px">{h}</th>'
        for h in all_headers
    )

    rows_html = ""
    for r in results:
        status_badge = (
            '<span class="px-2 py-0.5 rounded-full text-xs font-semibold bg-green-100 text-green-700">passed</span>'
            if r.status == "passed"
            else '<span class="px-2 py-0.5 rounded-full text-xs font-semibold bg-red-100 text-red-700">failed</span>'
            if r.status == "failed"
            else '<span class="px-2 py-0.5 rounded-full text-xs font-semibold bg-yellow-100 text-yellow-700">error</span>'
        )

        session_link = (
            f'<a href="{_esc(r.session_url)}" target="_blank" '
            f'class="text-blue-600 underline text-xs">view</a>'
            if r.session_url
            else "—"
        )

        base_cells = [
            f'<span title="{_esc(r.id)}">{_esc(r.id[:30] + "…" if len(r.id) > 30 else r.id)}</span>',
            status_badge,
            _esc(f"{r.metric_score:.4f}"),
            _esc(str(r.threshold)),
            _esc(str(r.execution_time)),
        ]
        if mode == "benchmark":
            dev_str = f"{r.deviation:+.1f}%" if r.deviation is not None else "—"
            base_cells.insert(2, _esc(dev_str))

        custom_cells = [_esc(r.custom_fields.get(k, "—")) for k in custom_keys]
        all_cells = base_cells + custom_cells + [session_link]
        main_row = (
            '<tr class="hover:bg-gray-50 cursor-pointer border-b border-gray-100" '
            f'onclick="toggle(\'{_esc(r.id)}\')">'
            + "".join(f'<td class="px-3 py-2 text-sm">{c}</td>' for c in all_cells)
            + "</tr>"
        )

        # Expandable detail row
        colspan = len(all_headers)
        detail_row = f"""
<tr id="detail-{_esc(r.id)}" class="hidden bg-gray-50">
  <td colspan="{colspan}" class="px-4 py-4 text-sm space-y-3">
    <div><span class="font-semibold">Input:</span> <span class="whitespace-pre-wrap">{_esc(r.input)}</span></div>
    <div><span class="font-semibold">Expected Output:</span> <span class="whitespace-pre-wrap">{_esc(r.expected_output)}</span></div>
    <div><span class="font-semibold">Actual Output:</span> <span class="whitespace-pre-wrap">{_esc(r.actual_output)}</span></div>
    <div><span class="font-semibold">Acceptance Criteria:</span> <span class="whitespace-pre-wrap">{_esc(r.acceptance_criteria)}</span></div>
    <div><span class="font-semibold">Reason:</span> <span class="whitespace-pre-wrap text-gray-600">{_esc(r.reason)}</span></div>
  </td>
</tr>"""
        rows_html += main_row + detail_row

    return f"""
<div class="overflow-x-auto rounded-lg border border-gray-200">
  <table class="min-w-full divide-y divide-gray-200" id="results-table">
    <thead class="bg-gray-100"><tr>{header_html}</tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</div>"""


def write_html(
    results: list[TestResult],
    mode: str,
    agent_name: str,
    llm_model: str,
    started_at: Optional[datetime] = None,
) -> Path:
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / f"{agent_name}_{mode}_report_{_suffix()}.html"

    ts = (started_at or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    total = len(results)
    time_stats = _time_stats(results)
    breakdown = _breakdown_by_field(results, mode)

    # --- Mode-specific stats section ---
    if mode == "eval":
        passed = sum(1 for r in results if r.status == "passed")
        failed = sum(1 for r in results if r.status == "failed")
        errors = sum(1 for r in results if r.status == "error")
        pass_rate = f"{passed / total * 100:.1f}%" if total else "—"

        stats_cards = (
            _stat_card("Total Tests", str(total), "blue")
            + _stat_card("Passed", str(passed), "green")
            + _stat_card("Failed", str(failed), "red")
            + _stat_card("Errors", str(errors), "yellow")
            + _stat_card("Pass Rate", pass_rate, "blue")
        )
        mode_label = "Eval (Regression)"
    else:
        devs = [r.deviation for r in results if r.deviation is not None]
        avg_dev = f"{sum(devs) / len(devs):+.1f}%" if devs else "—"
        min_dev = f"{min(devs):+.1f}%" if devs else "—"
        max_dev = f"{max(devs):+.1f}%" if devs else "—"

        stats_cards = (
            _stat_card("Total Tests", str(total), "blue")
            + _stat_card("Avg Deviation", avg_dev, "yellow")
            + _stat_card("Min Deviation", min_dev, "green")
            + _stat_card("Max Deviation", max_dev, "red")
        )
        mode_label = "Benchmark (Performance)"

    # --- Time stats cards ---
    time_cards_html = ""
    if time_stats:
        for label, val in time_stats.items():
            time_cards_html += _stat_card(label.upper(), f"{val}s", "gray")

    # --- Breakdown tables ---
    breakdown_html = "".join(
        _breakdown_table(field_name, stats, mode)
        for field_name, stats in breakdown.items()
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Agent {_esc(mode_label)} Report — {_esc(agent_name)}</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-gray-50 text-gray-900 font-sans p-6 min-h-screen">

  <!-- Header -->
  <div class="max-w-7xl mx-auto mb-8">
    <div class="flex items-start justify-between flex-wrap gap-4">
      <div>
        <h1 class="text-2xl font-bold text-gray-900">Agent {_esc(mode_label)} Report</h1>
        <p class="text-sm text-gray-500 mt-1">Agent: <strong>{_esc(agent_name)}</strong> &nbsp;|&nbsp; Model: <strong>{_esc(llm_model)}</strong> &nbsp;|&nbsp; Started: {_esc(ts)}</p>
      </div>
    </div>
  </div>

  <div class="max-w-7xl mx-auto space-y-8">

    <!-- Overall Statistics -->
    <section>
      <h2 class="text-lg font-semibold mb-3 text-gray-800">Overall Statistics</h2>
      <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {stats_cards}
      </div>
    </section>

    <!-- Time Statistics -->
    <section>
      <h2 class="text-lg font-semibold mb-3 text-gray-800">Time Statistics</h2>
      <div class="grid grid-cols-3 sm:grid-cols-4 lg:grid-cols-7 gap-3">
        {time_cards_html}
      </div>
    </section>

    <!-- Breakdown by Custom Fields -->
    {"<section><h2 class='text-lg font-semibold mb-3 text-gray-800'>Breakdown by Category</h2>" + breakdown_html + "</section>" if breakdown_html else ""}

    <!-- Detailed Results -->
    <section>
      <h2 class="text-lg font-semibold mb-3 text-gray-800">
        Detailed Results
        <span class="text-sm font-normal text-gray-500 ml-2">Click any row to expand</span>
      </h2>
      {_results_table(results, mode)}
    </section>

  </div>

  <script>
    function toggle(id) {{
      const row = document.getElementById('detail-' + id);
      if (row) row.classList.toggle('hidden');
    }}
  </script>
</body>
</html>"""

    path.write_text(html, encoding="utf-8")
    return path
