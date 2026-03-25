# DeepEval Agent Testing Framework

A production-grade agent evaluation framework built on DeepEval, with two testing modes, CSV-based test datasets, GEval scoring with acceptance criteria, and rich HTML reports.

> **Requires Python 3.10+**

---

## Project Structure

```
deepeval-agent-testing/
├── requirements.txt
├── .env.example
├── testing/
│   ├── __main__.py          # Entry point: python -m testing
│   ├── cli.py               # Typer CLI (eval + benchmark commands)
│   ├── runner.py            # Core test runner
│   ├── metrics.py           # GEval metric builder (75/25 weighting)
│   ├── mock_agent.py        # Demo agent (swap with real HTTP agent)
│   ├── reporter.py          # CSV + HTML report generator
│   └── validator.py         # CSV dataset validator
└── tests/
    └── data_sets/
        ├── eval/
        │   └── science_qa_agent.csv
        └── benchmark/
            └── science_qa_agent.csv
```

Results are written to `agent_results/` (auto-created, git-ignored).

---

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your OPENAI_API_KEY
```

---

## Running Tests

### Eval mode (regression testing)

```bash
python -m testing eval --agent science_qa_agent
python -m testing eval --agent science_qa_agent --verbose
python -m testing eval --agent science_qa_agent --llm-model gpt-4o
```

### Benchmark mode (performance tracking)

```bash
python -m testing benchmark --agent science_qa_agent
python -m testing benchmark --agent science_qa_agent --verbose
```

### All CLI options

| Option | Description | Default |
|---|---|---|
| `--agent` | Agent name (matches CSV filename) | required |
| `--host` | Base URL for real agent API | `http://local.in:9000` |
| `--verbose` / `-v` | Print each result as it runs | false |
| `--llm-model` | OpenAI model for evaluation | `gpt-4o` |
| `--no-banner` | Suppress the ASCII banner | false |

---

## Testing Modes

### Eval Mode (Regression Testing)
- Pass/fail based on per-test thresholds (default: 0.5)
- Detects regressions when agent scores drop below threshold
- Output: pass rate, per-test status, detailed failure reasons

### Benchmark Mode (Performance Comparison)
- Threshold is always 1.0 — focus is on deviation from perfect
- Deviation = `(score − 1.0) × 100` (negative = below perfect)
- Output: avg/min/max deviation, score trends

---

## Test Case CSV Format

### Required Columns

| Column | Aliases | Description |
|---|---|---|
| `id` | — | Unique test case identifier |
| `user_query` | `user_input` | Question sent to the agent |
| `expected_output` | `expected_answer` | Ideal ground-truth answer |
| `acceptance_criteria` | — | Evaluation instructions |

### Optional Columns

| Column | Description |
|---|---|
| `threshold` | Pass threshold 0–1 (eval mode only; defaults to 0.5) |
| `additional_system_instructions` | Extra context passed to agent |
| `context.{field}` | Context fields grouped into a context object |
| Any other column | Custom field — used for breakdown statistics |

### Example

```csv
id,user_query,expected_output,acceptance_criteria,threshold,category,complexity
photosynthesis_basic,What is photosynthesis?,"Plants use sunlight, CO₂, and water to make glucose and oxygen.","The response MUST mention sunlight and chloroplasts. The response MUST NOT say photosynthesis occurs in the nucleus.",0.7,Biology,Simple
```

---

## Metrics and Scoring

### With Acceptance Criteria (75/25 weighting)

| Component | Weight | Description |
|---|---|---|
| Acceptance Criteria Compliance | 75% | Each stated criterion must be met |
| Expected Output Alignment | 25% | Core content should match expected output |

**Strict caps:**
- Any `MUST` criterion not met → score capped at 5/10
- Any `must NOT` / `Does NOT` criterion violated → score ≤ 3/10
- Missing required links → score capped at 4/10

### Without Acceptance Criteria

Standard expected-output comparison — scores how many key points from the expected output are covered.

### Rubric (0–10 scale, normalised to 0–1)

| Score | Meaning |
|---|---|
| 0–2 | Fails critical requirements |
| 3–5 | Misses multiple requirements |
| 6–7 | Captures core content, misses 1–2 elements |
| 8–9 | Meets most requirements, minor differences |
| 10 | Fully aligned with all criteria |

---

## Adding a Real Agent

Replace the body of `call_agent` in `testing/mock_agent.py`:

```python
import httpx

def call_agent(test_id, user_query, context=None, additional_system_instructions=None, host=""):
    resp = httpx.post(
        f"{host}/chat",
        json={"query": user_query, "context": context},
        timeout=30,
    )
    data = resp.json()
    return data["answer"], data.get("session_url", "")
```

Then point to your server with `--host`:

```bash
python -m testing eval --agent my_agent --host http://localhost:9000
```

---

## Adding New Test Cases

1. Open (or create) `tests/data_sets/eval/<agent_name>.csv`
2. Add a row with all required columns
3. Use descriptive IDs: `create_customer_api`, `list_active_subscriptions`
4. Write clear acceptance criteria — use `MUST` for critical requirements
5. Add custom columns (`category`, `complexity`, etc.) for breakdown analysis

---

## Generated Reports

Both modes produce two files in `agent_results/`:

- **`<agent>_<mode>_results_<suffix>.csv`** — machine-readable results
- **`<agent>_<mode>_report_<suffix>.html`** — interactive HTML report

The HTML report includes:
- Overall statistics (pass rate / deviation stats)
- Time statistics (avg, min, max, p50/p75/p90/p99)
- Breakdown by custom fields (category, complexity, etc.)
- Expandable results table with full input/output/reason per row
