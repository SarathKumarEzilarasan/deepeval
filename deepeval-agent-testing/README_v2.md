# DeepEval Agent & RAG Testing Framework

A production-grade evaluation framework built on [DeepEval](https://deepeval.com) supporting two independent testing pipelines:

- **Agent testing** — GEval-based regression and benchmark testing for any AI agent
- **RAG testing** — Multi-metric evaluation (Faithfulness, Contextual Relevancy, Contextual Recall, Answer Relevancy, GEval) for RAG pipelines

> **Requires Python 3.10+**

---

## Project Structure

```
deepeval-agent-testing/
├── requirements.txt
├── .env.example
├── testing/
│   ├── __main__.py           # Entry point: python -m testing
│   ├── cli.py                # Typer CLI (eval, benchmark, rag-eval, rag-benchmark)
│   ├── runner.py             # Agent test runner
│   ├── rag_runner.py         # RAG test runner
│   ├── metrics.py            # GEval metric builder with per-bullet criteria parsing
│   ├── rag_metrics.py        # RAG metric builders (Faithfulness, ContextualRelevancy, etc.)
│   ├── mock_agent.py         # Demo agent — swap with real HTTP agent
│   ├── mock_rag_agent.py     # Demo RAG agent — swap with real HTTP RAG agent
│   ├── reporter.py           # CSV + HTML report generator (shared)
│   ├── validator.py          # Agent CSV validator
│   └── rag_validator.py      # RAG CSV validator
└── tests/
    └── data_sets/
        ├── agent/
        │   ├── eval/
        │   │   └── science_qa_agent.csv
        │   └── benchmark/
        │       └── science_qa_agent.csv
        └── rag/
            ├── eval/
            │   └── science_qa_rag.csv
            └── benchmark/
                └── science_qa_rag.csv
```

Results are written to `agent_results/` (auto-created).

---

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and configure your judge LLM (OpenAI or Ollama — see [Judge LLM Configuration](#judge-llm-configuration)).

---

## Running Tests

### Agent — Eval mode (regression)

```bash
python -m testing eval --agent science_qa_agent
python -m testing eval --agent science_qa_agent --verbose
python -m testing eval --agent science_qa_agent --llm-model gpt-4o
```

### Agent — Benchmark mode (performance tracking)

```bash
python -m testing benchmark --agent science_qa_agent
python -m testing benchmark --agent science_qa_agent --verbose
```

### RAG — Eval mode

```bash
python -m testing rag-eval --agent science_qa_rag
python -m testing rag-eval --agent science_qa_rag --verbose
```

### RAG — Benchmark mode

```bash
python -m testing rag-benchmark --agent science_qa_rag
python -m testing rag-benchmark --agent science_qa_rag --verbose
```

### All CLI options (apply to all four commands)

| Option | Description | Default |
|---|---|---|
| `--agent` | Agent name (matches CSV filename without `.csv`) | required |
| `--host` | Base URL for real agent/RAG agent API | `http://local.in:9000` |
| `--verbose` / `-v` | Print each result as it runs | false |
| `--llm-model` | OpenAI model for evaluation (ignored when Ollama is configured) | `gpt-4o` |
| `--no-banner` | Suppress the ASCII banner | false |

---

## Testing Modes

### Eval Mode (Regression Testing)
- Pass/fail based on per-test thresholds (default: `0.5`)
- Detects regressions when scores drop below threshold
- Output: pass rate, per-test status, detailed failure reasons

### Benchmark Mode (Performance Tracking)
- Threshold is always `1.0` — focus is on deviation from perfect
- Deviation = `(score − 1.0) × 100` (negative = below perfect)
- Output: avg/min/max deviation, score trends

---

## Agent CSV Format

Stored in `tests/data_sets/agent/eval/` and `tests/data_sets/agent/benchmark/`.

### Required columns

| Column | Aliases | Description |
|---|---|---|
| `id` | — | Unique test case identifier |
| `user_query` | `user_input` | Question sent to the agent |
| `expected_output` | `expected_answer` | Ideal ground-truth answer |
| `acceptance_criteria` | — | Evaluation instructions (see below) |

### Optional columns

| Column | Description |
|---|---|
| `threshold` | Pass threshold 0–1 (eval mode only; defaults to `0.5`) |
| `additional_system_instructions` | Extra context passed to the agent |
| `context.{field}` | Context fields passed to the agent as a dict |
| Any other column | Custom field — used for breakdown statistics in reports |

### Example

```csv
id,user_query,expected_output,acceptance_criteria,threshold,category,complexity
photosynthesis_basic,"What is photosynthesis?","Plants use sunlight, CO₂, and water to make glucose and oxygen.","The response MUST mention sunlight. The response MUST mention chloroplasts. The response MUST NOT say photosynthesis occurs in the nucleus.",0.7,Biology,Simple
```

---

## RAG CSV Format

Stored in `tests/data_sets/rag/eval/` and `tests/data_sets/rag/benchmark/`.

### Required columns

| Column | Aliases | Description |
|---|---|---|
| `id` | — | Unique test case identifier |
| `user_query` | `user_input` | Question sent to the RAG agent |
| `expected_output` | `expected_answer` | Ideal ground-truth answer |
| `metrics` | — | Comma-separated list of metrics to run (see below) |

### Optional columns

| Column | Description |
|---|---|
| `acceptance_criteria` | Required when `geval` is listed in `metrics` |
| `threshold` | Pass threshold 0–1 (eval mode only; defaults to `0.5`) |
| `context.chunk_1`, `context.chunk_2`, … | Pre-seeded retrieval context for offline testing. If empty, chunks come from the live agent response |
| Any other column | Custom field — used for breakdown statistics |

### Supported metric names

| Value | Metric | What it checks | Requires |
|---|---|---|---|
| `faithfulness` | FaithfulnessMetric | Is the answer grounded in the retrieved context? | `actual_output` + `retrieval_context` |
| `contextual_relevancy` | ContextualRelevancyMetric | Is the retrieved context relevant to the query? | `input` + `retrieval_context` |
| `contextual_recall` | ContextualRecallMetric | Does the context cover the expected answer? | `expected_output` + `retrieval_context` |
| `answer_relevancy` | AnswerRelevancyMetric | Is the answer on-topic for the question? | `input` + `actual_output` |
| `geval` | GEval (custom) | Custom criteria scoring | `acceptance_criteria` column required |

A test passes only when **all listed metrics** pass.

### Example

```csv
id,user_query,expected_output,acceptance_criteria,threshold,metrics,category
climate_rag,"What causes climate change?","Greenhouse gases trap heat...","The response MUST mention CO₂. The response MUST mention greenhouse effect.",0.7,"faithfulness,contextual_relevancy,geval",Earth Science
```

---

## GEval Scoring (Agent & RAG)

### With acceptance criteria — 75/25 weighting

Each sentence in `acceptance_criteria` is parsed into a **separate evaluation step** for the judge model. This prevents the judge from misinterpreting a multi-requirement blob.

| Step type | Triggered by | Behaviour |
|---|---|---|
| `CHECK (mandatory)` | `MUST` | Score capped at 5/10 if requirement not met |
| `CRITICAL` | `MUST NOT` / `DOES NOT` | Score ≤ 3/10 if requirement is violated |
| `CHECK (preferred)` | `SHOULD` | Lowers score but no hard cap |

**Final score** = 75% criteria compliance + 25% expected output alignment.

### Without acceptance criteria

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

## Judge LLM Configuration

The judge LLM scores every response. Two options:

### Option A — OpenAI (default)

Set `OPENAI_API_KEY` in `.env`:

```
OPENAI_API_KEY=sk-...
```

Run with any OpenAI model:

```bash
python -m testing eval --agent science_qa_agent --llm-model gpt-4o-mini
```

### Option B — Ollama (local/remote)

```bash
deepeval set-ollama --model=llama3.1 --base-url="http://your-ollama-host:11434"
```

Or set directly in `.env`:

```
OLLAMA_MODEL_NAME=llama3.1
LOCAL_MODEL_BASE_URL=http://your-ollama-host:11434
LOCAL_MODEL_NAME=llama3.1
LOCAL_MODEL_API_KEY=ollama
```

**Recommended Ollama models for GEval** (in order of suitability):

| Model | Notes |
|---|---|
| `llama3.1` | Best balance of speed and accuracy |
| `deepseek-r1` | Strongest reasoning, best for eval tasks |
| `qwen2.5` | Good JSON compliance |
| `mistral` | Fast but prone to misreading complex criteria |

> Avoid models under ~7B parameters — they often fail structured GEval scoring.

### Timeout configuration for local models

Local models can be slow. Increase the timeout budget in `.env`:

```
DEEPEVAL_PER_TASK_TIMEOUT_SECONDS_OVERRIDE=600   # 10 minutes per test case
```

---

## Wiring in a Real Agent

### Standard agent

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

```bash
python -m testing eval --agent my_agent --host http://localhost:9000
```

### RAG agent

Replace the body of `call_rag_agent` in `testing/mock_rag_agent.py`:

```python
import httpx

def call_rag_agent(test_id, user_query, context=None, additional_system_instructions=None, host=""):
    resp = httpx.post(
        f"{host}/rag-chat",
        json={"query": user_query},
        timeout=60,
    )
    data = resp.json()
    # sources must be a list of strings (document chunks)
    return data["answer"], data["sources"], data.get("session_url", "")
```

```bash
python -m testing rag-eval --agent my_rag_agent --host http://localhost:9000
```

> **Offline RAG testing:** If your agent doesn't return source chunks, pre-seed them in the CSV using `context.chunk_1`, `context.chunk_2`, … columns. The runner uses CSV chunks when present and falls back to agent-returned chunks otherwise.

---

## Adding New Test Cases

### Agent

1. Open `tests/data_sets/agent/eval/<agent_name>.csv`
2. Add a row with all required columns
3. Write acceptance criteria using `MUST`/`MUST NOT`/`SHOULD` sentences — one requirement per sentence

### RAG

1. Open `tests/data_sets/rag/eval/<agent_name>.csv`
2. Add a row with required columns plus a `metrics` column
3. Include `geval` in `metrics` if you want custom acceptance criteria scoring
4. Optionally add `context.chunk_1`, `context.chunk_2`, … for offline testing

---

## Generated Reports

All four commands produce two files in `agent_results/`:

- **`<agent>_<mode>_results_<suffix>.csv`** — machine-readable results with scores and reasons
- **`<agent>_<mode>_report_<suffix>.html`** — interactive HTML report

The HTML report includes:
- Overall statistics (pass rate / deviation stats)
- Time statistics (avg, min, max, p50/p75/p90/p99)
- Breakdown by custom fields (category, complexity, etc.)
- Expandable results table with full input/output/reason per row

---

## Environment Variables Reference

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | OpenAI API key for judge LLM |
| `OLLAMA_MODEL_NAME` | Ollama model name (overrides OpenAI when set) |
| `LOCAL_MODEL_BASE_URL` | Ollama server base URL |
| `LOCAL_MODEL_NAME` | Required by deepeval's LocalModel path |
| `LOCAL_MODEL_API_KEY` | Dummy API key for Ollama (`ollama`) |
| `DEEPEVAL_PER_TASK_TIMEOUT_SECONDS_OVERRIDE` | Max seconds per test case evaluation (default: 180) |
| `DEEPEVAL_TELEMETRY_OPT_OUT` | Set to `YES` to disable deepeval telemetry |
