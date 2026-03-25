# DeepEval Integration

This document explains how [DeepEval](https://deepeval.com) is integrated into the agent testing framework in this repo.

## What DeepEval Does Here

DeepEval acts as the **LLM-as-judge** layer. After an agent produces a response to a test query, DeepEval metrics score that response against the expected output and (optionally) acceptance criteria. The framework does **not** use DeepEval's pytest runner — it calls `metric.measure()` directly inside a custom CLI harness.

---

## Dependency

DeepEval is declared as a Poetry dependency in `apps/api/pyproject.toml` and requires an `OPENAI_API_KEY` at runtime (used by the judge LLM).

---

## Key Components

### 1. `MetricFactory` — `ai_agents/testing/metrics/metric_factory.py`

The single entry point for constructing DeepEval metrics. The rest of the testing framework never imports DeepEval directly.

**Imports used:**

```python
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, GEval
from deepeval.metrics.g_eval import Rubric
from deepeval.test_case import LLMTestCaseParams
```

### 2. `base_cli.py` — `ai_agents/testing/base_cli.py`

Imports `LLMTestCase`, wraps each test's inputs/outputs into it, and runs `metric.measure()`.

```python
from deepeval.test_case import LLMTestCase
```

---

## Metrics

### Primary: `GEval` (LLM-as-judge)

`GEval` is the only metric used in practice. It calls an LLM to evaluate and score the agent response. Two variants are created depending on whether acceptance criteria is present.

#### Variant A — With acceptance criteria

When the CSV row has an `acceptance_criteria` column, the criteria string is wrapped in `<acceptance_criteria>...</acceptance_criteria>` tags. `MetricFactory` detects this and creates a richer `GEval` with:

- `evaluation_steps` derived from each bullet in the acceptance criteria
- a 5-tier `rubric` for nuanced scoring

```python
GEval(
    name="Correctness",
    criteria=criteria,          # full criteria string
    evaluation_steps=steps,     # parsed from acceptance_criteria bullets
    evaluation_params=[
        LLMTestCaseParams.ACTUAL_OUTPUT,
        LLMTestCaseParams.EXPECTED_OUTPUT,
    ],
    rubric=EVALUATION_RUBRIC,
    threshold=threshold,
)
```

#### Variant B — Without acceptance criteria

A simpler `GEval` that compares actual vs expected output directly:

```python
GEval(
    name="Correctness",
    criteria="Determine if the 'actual output' is correct based on the 'expected output'.",
    evaluation_params=[
        LLMTestCaseParams.ACTUAL_OUTPUT,
        LLMTestCaseParams.EXPECTED_OUTPUT,
    ],
    threshold=threshold,
)
```

---

### The Rubric (`EVALUATION_RUBRIC`)

Used only in Variant A. Defines five scoring tiers:

| Score Range | Outcome |
|-------------|---------|
| 0–2 | Fails critical requirements: fundamentally incorrect, contradicts expected output, or violates "must NOT" criteria |
| 3–5 | Misses multiple requirements from expected output or acceptance criteria |
| 6–7 | Captures core content but misses 1–2 important elements |
| 8–9 | Meets most requirements with only minor differences in style or detail |
| 10 | Fully aligned with expected output and compliant with all acceptance criteria |

---

### Evaluation Steps (Variant A)

`MetricFactory._parse_acceptance_criteria_to_steps()` converts each acceptance criteria bullet into an explicit judge instruction:

- **Step 1** — Acceptance criteria compliance (75% weight, PRIMARY)
- **Step 2** — Expected output alignment (25% weight, SECONDARY)
- One `CHECK:` step per positive criteria bullet
- One `CRITICAL:` step per negative criteria bullet (`does not` / `must not` language)
- **Final scoring step** — weighted 75/25 aggregation with explicit score bands

**Scoring rules enforced via steps:**

| Condition | Score Cap |
|-----------|-----------|
| Any "MUST" criteria not met | ≤ 0.5 |
| Any "must NOT" / "does not" criteria violated | ≤ 0.3 |
| Missing required documentation links | ≤ 0.4 |

---

### Optional Metrics (`AnswerRelevancyMetric`, `FaithfulnessMetric`)

These are imported and supported via `MetricFactory.create_metric()`, which handles a `type` field in `test_data["metrics"]`:

| `type` value | Metric class |
|---|---|
| `geval` | `GEval` (custom config) |
| `relevancy` | `AnswerRelevancyMetric` |
| `faithfulness` | `FaithfulnessMetric` |

However, the current CSV loader does not populate `test_data["metrics"]`, so these metrics are effectively unused today. To activate them, extend `CSVTestCaseLoader` to parse a JSON column into a `metrics` config list.

---

## `LLMTestCase` — How Each Test Is Wrapped

Every test case becomes a DeepEval `LLMTestCase` before metrics are applied:

```python
llm_test_case = LLMTestCase(
    input=input_query,        # user_query from CSV
    actual_output=actual_output,  # agent's response via HTTP
    expected_output=expected_output,  # expected_output from CSV
)
```

---

## Metric Evaluation Loop

DeepEval's pytest integration is intentionally **not used**. Instead, `metric.measure()` is called directly in a loop:

```python
for metric in metrics:
    try:
        metric.measure(llm_test_case)
    except Exception:
        pass

    score = getattr(metric, "score", None)
    threshold = getattr(metric, "threshold", None)
    reason = getattr(metric, "reason", None)
```

A test case passes only when **all metrics** have `score >= threshold`. If `score` is `None`, the test is marked as failed.

---

## Thresholds

| Mode | Default threshold | Behaviour |
|------|-------------------|-----------|
| `eval` | `0.5` | Per-row override via `threshold` CSV column |
| `benchmark` | `1.0` | Fixed; deviation `= (threshold - score) × 100` |

---

## Environment Variables

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | **Required.** Used by `GEval` as the judge LLM key. |
| `DEEPEVAL_TELEMETRY_OPT_OUT=YES` | Set in CI to disable DeepEval telemetry. |

---

## CI Integration

The GitHub Actions workflow (`.github/workflows/agent-test.yml`) sets `DEEPEVAL_TELEMETRY_OPT_OUT=YES` and injects `OPENAI_API_KEY` from secrets. It runs on a daily schedule (Mon–Fri, 5:30 AM IST) and on pushes to `develop` that touch agent definitions.

---

## Extending DeepEval Usage

### Add a new metric type

Add a new branch in `MetricFactory.create_metric()`:

```python
elif metric_type == "my_metric":
    return MyCustomMetric(threshold=config.get("threshold", 0.5))
```

### Enable per-row metrics from CSV

Extend `CSVTestCaseLoader` to parse a column (e.g., `metrics_json`) into a list of metric configs and assign it to `test_data["metrics"]`. `MetricFactory.get_metrics()` will pick it up automatically.

### Change the rubric

Edit `EVALUATION_RUBRIC` in `metric_factory.py`. The rubric is shared across all Variant A evaluations.

---

## File Reference

| File | Role |
|------|------|
| `ai_agents/testing/metrics/metric_factory.py` | All DeepEval metric construction |
| `ai_agents/testing/base_cli.py` | `LLMTestCase` creation and `metric.measure()` loop |
| `ai_agents/testing/context.md` | Canonical design doc for the full testing framework |
| `apps/api/docs/agent_testing.md` | User-facing guide (CSV format, CLI usage, reports) |
| `.github/workflows/agent-test.yml` | CI pipeline |
