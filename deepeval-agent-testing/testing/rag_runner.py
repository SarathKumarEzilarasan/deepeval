"""RAG test runner for eval and benchmark modes.

Loads a RAG CSV dataset, calls the RAG agent for each test case, evaluates
responses with one or more DeepEval RAG metrics, and returns structured results.

Key differences from the standard agent runner:
  - RAG agent returns (answer, retrieval_context, session_url)
  - CSV `context.*` columns can pre-seed retrieval context for offline testing
  - CSV `metrics` column selects which metrics to run per test case
  - A test passes only when ALL selected metrics pass
  - Results carry per-metric scores alongside the overall minimum score
"""

import csv
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from deepeval.test_case import LLMTestCase

from testing.mock_rag_agent import call_rag_agent
from testing.rag_metrics import build_rag_metrics
from testing.rag_validator import validate_rag_csv

DATASET_DIR = Path("tests/data_sets/rag")
BENCHMARK_THRESHOLD = 1.0
DEFAULT_EVAL_THRESHOLD = 0.5
DEFAULT_MODEL = "gpt-4o"

USER_QUERY_ALIASES = ("user_query", "user_input")
EXPECTED_OUTPUT_ALIASES = ("expected_output", "expected_answer")

_STANDARD_COLS = frozenset(
    {
        "id",
        "user_query",
        "user_input",
        "expected_output",
        "expected_answer",
        "acceptance_criteria",
        "threshold",
        "metrics",
        "additional_system_instructions",
    }
)


@dataclass
class RagTestResult:
    id: str
    input: str
    expected_output: str
    actual_output: str
    acceptance_criteria: str
    threshold: float
    metric_score: float       # minimum score across all metrics (strictest view)
    metric_scores: dict[str, float]  # per-metric breakdown
    status: str               # "passed" | "failed" | "error"
    reason: str               # concatenated failure reasons from all metrics
    execution_time: float
    session_url: str
    retrieval_context: list[str] = field(default_factory=list)
    custom_fields: dict[str, str] = field(default_factory=dict)
    deviation: Optional[float] = None  # benchmark mode only


def _first(row: dict, aliases: tuple) -> str:
    for alias in aliases:
        if alias in row:
            return row[alias]
    return ""


def _parse_context_chunks(row: dict, headers: list[str]) -> list[str]:
    """Extract context.* column values as an ordered list of chunks."""
    chunks = [
        row.get(col, "").strip()
        for col in headers
        if col.startswith("context.")
    ]
    return [c for c in chunks if c]  # drop empty entries


def _parse_custom_fields(row: dict, headers: list[str]) -> dict:
    return {
        col: row.get(col, "")
        for col in headers
        if col not in _STANDARD_COLS and not col.startswith("context.")
    }


def _load_csv(path: Path) -> tuple[list[str], list[dict]]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        rows = list(reader)
    return headers, rows


def run(
    mode: str,
    agent_name: str,
    host: str,
    verbose: bool,
    llm_model: str,
) -> list[RagTestResult]:
    """Execute RAG test cases for the given agent in eval or benchmark mode.

    Args:
        mode:       "eval" or "benchmark"
        agent_name: Name matching the CSV filename (without .csv)
        host:       Base URL for real RAG agents (unused by mock agent)
        verbose:    Print each test result as it completes
        llm_model:  OpenAI model to use as evaluator
    """
    csv_path = DATASET_DIR / mode / f"{agent_name}.csv"

    errors = validate_rag_csv(csv_path)
    if errors:
        print(f"\n[Validation failed] {csv_path}\n")
        for err in errors:
            print(str(err))
        raise SystemExit(1)

    headers, rows = _load_csv(csv_path)
    results: list[RagTestResult] = []

    for row in rows:
        test_id = row.get("id", "").strip()
        user_query = _first(row, USER_QUERY_ALIASES).strip()
        expected_output = _first(row, EXPECTED_OUTPUT_ALIASES).strip()
        acceptance_criteria = row.get("acceptance_criteria", "").strip()
        additional_instructions = row.get("additional_system_instructions", "").strip() or None
        metrics_raw = row.get("metrics", "").strip()
        metric_names = [m.strip().lower() for m in metrics_raw.split(",") if m.strip()]
        csv_context_chunks = _parse_context_chunks(row, headers)
        custom_fields = _parse_custom_fields(row, headers)

        if mode == "benchmark":
            threshold = BENCHMARK_THRESHOLD
        else:
            raw = row.get("threshold", "").strip()
            threshold = float(raw) if raw else DEFAULT_EVAL_THRESHOLD

        # --- Call RAG agent ---
        t_start = time.perf_counter()
        try:
            actual_output, agent_context, session_url = call_rag_agent(
                test_id=test_id,
                user_query=user_query,
                additional_system_instructions=additional_instructions,
                host=host,
            )
            agent_error: Optional[str] = None
        except Exception as exc:
            actual_output = ""
            agent_context = []
            session_url = ""
            agent_error = str(exc)

        exec_time = time.perf_counter() - t_start

        if agent_error:
            results.append(
                RagTestResult(
                    id=test_id,
                    input=user_query,
                    expected_output=expected_output,
                    actual_output="",
                    acceptance_criteria=acceptance_criteria,
                    threshold=threshold,
                    metric_score=0.0,
                    metric_scores={},
                    status="error",
                    reason=f"Agent error: {agent_error}",
                    execution_time=exec_time,
                    session_url="",
                    retrieval_context=[],
                    custom_fields=custom_fields,
                    deviation=100.0 if mode == "benchmark" else None,
                )
            )
            if verbose:
                print(f"  ERROR  {test_id}: {agent_error}")
            continue

        # Use CSV-seeded context for offline testing; fall back to agent-returned context
        retrieval_context = csv_context_chunks if csv_context_chunks else agent_context

        # --- Build and run metrics ---
        metrics = build_rag_metrics(
            metric_names=metric_names,
            threshold=threshold,
            acceptance_criteria=acceptance_criteria,
            llm_model=llm_model,
        )
        test_case = LLMTestCase(
            input=user_query,
            actual_output=actual_output,
            expected_output=expected_output,
            retrieval_context=retrieval_context,
        )

        metric_scores: dict[str, float] = {}
        failure_reasons: list[str] = []
        all_passed = True

        for metric, name in zip(metrics, metric_names):
            try:
                metric.measure(test_case, _show_indicator=False)
                score = metric.score or 0.0
                passed = metric.is_successful()
                reason = metric.reason or ""
            except Exception as exc:
                score = 0.0
                passed = False
                reason = f"Evaluation error: {exc}"

            metric_scores[name] = round(score, 4)
            if not passed:
                all_passed = False
                failure_reasons.append(f"[{name}] {reason}")

        overall_score = min(metric_scores.values()) if metric_scores else 0.0
        combined_reason = " | ".join(failure_reasons) if failure_reasons else ""
        status = "passed" if all_passed else "failed"

        if mode == "benchmark":
            deviation = (overall_score - BENCHMARK_THRESHOLD) * 100
        else:
            deviation = None

        result = RagTestResult(
            id=test_id,
            input=user_query,
            expected_output=expected_output,
            actual_output=actual_output,
            acceptance_criteria=acceptance_criteria,
            threshold=threshold,
            metric_score=round(overall_score, 4),
            metric_scores=metric_scores,
            status=status,
            reason=combined_reason,
            execution_time=round(exec_time, 3),
            session_url=session_url,
            retrieval_context=retrieval_context,
            custom_fields=custom_fields,
            deviation=round(deviation, 2) if deviation is not None else None,
        )
        results.append(result)

        if verbose:
            icon = "PASSED" if status == "passed" else "FAILED"
            scores_str = "  ".join(f"{k}={v:.3f}" for k, v in metric_scores.items())
            print(f"  [{icon}] {test_id}  {scores_str}")
            for fr in failure_reasons:
                print(f"          {fr[:120]}")

    return results
