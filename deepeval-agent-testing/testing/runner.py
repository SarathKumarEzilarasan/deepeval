"""Core test runner for eval and benchmark modes.

Loads a CSV dataset, calls the agent for each test case, evaluates responses
with GEval, and returns structured results ready for report generation.
"""

import csv
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from deepeval.test_case import LLMTestCase

from testing.metrics import build_geval_metric
from testing.mock_agent import call_agent
from testing.validator import validate_csv

DATASET_DIR = Path("tests/data_sets/agent")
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
        "additional_system_instructions",
    }
)


@dataclass
class TestResult:
    id: str
    input: str
    expected_output: str
    actual_output: str
    acceptance_criteria: str
    threshold: float
    metric_score: float
    status: str  # "passed" | "failed" | "error"
    reason: str
    execution_time: float
    session_url: str
    custom_fields: dict[str, str] = field(default_factory=dict)
    deviation: Optional[float] = None  # benchmark mode only


def _first(row: dict, aliases: tuple) -> str:
    for alias in aliases:
        if alias in row:
            return row[alias]
    return ""


def _parse_context_fields(row: dict, headers: list[str]) -> dict:
    return {
        col[len("context."):]: row.get(col, "")
        for col in headers
        if col.startswith("context.")
    }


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
) -> list[TestResult]:
    """Execute test cases for the given agent in eval or benchmark mode.

    Args:
        mode: "eval" or "benchmark"
        agent_name: Name matching the CSV filename (without .csv)
        host: Base URL for real agents (unused by mock agent)
        verbose: Print each test result as it completes
        llm_model: OpenAI model to use as evaluator
    """
    csv_path = DATASET_DIR / mode / f"{agent_name}.csv"

    errors = validate_csv(csv_path)
    if errors:
        print(f"\n[Validation failed] {csv_path}\n")
        for err in errors:
            print(str(err))
        raise SystemExit(1)

    headers, rows = _load_csv(csv_path)
    results: list[TestResult] = []

    for row in rows:
        test_id = row.get("id", "").strip()
        user_query = _first(row, USER_QUERY_ALIASES).strip()
        expected_output = _first(row, EXPECTED_OUTPUT_ALIASES).strip()
        acceptance_criteria = row.get("acceptance_criteria", "").strip()
        additional_instructions = row.get("additional_system_instructions", "").strip() or None
        context_fields = _parse_context_fields(row, headers)
        custom_fields = _parse_custom_fields(row, headers)

        if mode == "benchmark":
            threshold = BENCHMARK_THRESHOLD
        else:
            raw = row.get("threshold", "").strip()
            threshold = float(raw) if raw else DEFAULT_EVAL_THRESHOLD

        # --- Call agent ---
        t_start = time.perf_counter()
        try:
            actual_output, session_url = call_agent(
                test_id=test_id,
                user_query=user_query,
                context=context_fields or None,
                additional_system_instructions=additional_instructions,
                host=host,
            )
            agent_error: Optional[str] = None
        except Exception as exc:
            actual_output = ""
            session_url = ""
            agent_error = str(exc)

        exec_time = time.perf_counter() - t_start

        if agent_error:
            results.append(
                TestResult(
                    id=test_id,
                    input=user_query,
                    expected_output=expected_output,
                    actual_output="",
                    acceptance_criteria=acceptance_criteria,
                    threshold=threshold,
                    metric_score=0.0,
                    status="error",
                    reason=f"Agent error: {agent_error}",
                    execution_time=exec_time,
                    session_url="",
                    custom_fields=custom_fields,
                    deviation=100.0 if mode == "benchmark" else None,
                )
            )
            if verbose:
                print(f"  ERROR  {test_id}: {agent_error}")
            continue

        # --- Evaluate ---
        metric = build_geval_metric(
            acceptance_criteria=acceptance_criteria,
            threshold=threshold,
            model=llm_model,
        )
        test_case = LLMTestCase(
            input=user_query,
            actual_output=actual_output,
            expected_output=expected_output,
        )

        try:
            metric.measure(test_case, _show_indicator=False)
            score = metric.score or 0.0
            reason = metric.reason or ""
            passed = metric.is_successful()
        except Exception as exc:
            score = 0.0
            reason = f"Evaluation error: {exc}"
            passed = False

        if mode == "benchmark":
            deviation = (score - BENCHMARK_THRESHOLD) * 100
            status = "passed" if passed else "failed"
        else:
            deviation = None
            status = "passed" if passed else "failed"

        result = TestResult(
            id=test_id,
            input=user_query,
            expected_output=expected_output,
            actual_output=actual_output,
            acceptance_criteria=acceptance_criteria,
            threshold=threshold,
            metric_score=round(score, 4),
            status=status,
            reason=reason,
            execution_time=round(exec_time, 3),
            session_url=session_url,
            custom_fields=custom_fields,
            deviation=round(deviation, 2) if deviation is not None else None,
        )
        results.append(result)

        if verbose:
            icon = "PASSED" if status == "passed" else "FAILED"
            print(f"  [{icon}] {test_id}  score={score:.3f}")
            if status == "failed":
                print(f"          Reason: {reason}")

    return results
