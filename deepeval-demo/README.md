# DeepEval Demo Test Framework

A self-contained DeepEval evaluation suite with mock data — no real application required. Use this to explore LLM and RAG evaluation metrics locally.

---

## Project Structure

```
deepeval-demo/
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template
├── conftest.py            # Pytest + DeepEval bootstrap
├── mock_data.py           # Mock Q&A test cases (good & flawed answers)
├── test_llm_basic.py      # Basic LLM metrics: AnswerRelevancy, Hallucination
└── test_rag.py            # RAG metrics: Faithfulness, ContextualRecall, ContextualRelevancy
```

---

## Setup

### 1. Create a virtual environment

> **Requires Python 3.10+.** DeepEval uses union type syntax (`X | None`) that is not supported in Python 3.9.

```bash
python3.11 -m venv .venv       # or python3.10
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure your OpenAI API key

DeepEval uses an LLM (GPT-4o by default) as a judge to score metrics.

```bash
cp .env.example .env
# Open .env and set your key:
# OPENAI_API_KEY=sk-...
```

---

## Running Tests

### Run all tests

```bash
deepeval test run test_llm_basic.py test_rag.py
```

### Run only RAG tests

```bash
deepeval test run test_rag.py
```

### Run with pytest directly (verbose output)

```bash
pytest test_llm_basic.py -v
pytest test_rag.py -v
```

---

## What's Being Tested

### `test_llm_basic.py` — Basic LLM Metrics

| Test | Metric | Description |
|---|---|---|
| `test_answer_relevancy` | AnswerRelevancy | Is the answer on-topic for the question? |
| `test_hallucination` | Hallucination | Does the answer invent facts not in the reference? |

### `test_rag.py` — RAG Pipeline Metrics

| Test | Metric | Description |
|---|---|---|
| `test_faithfulness` | Faithfulness | Is the answer grounded in the retrieved context? |
| `test_contextual_relevancy` | ContextualRelevancy | Is the retrieved context relevant to the query? |
| `test_contextual_recall` | ContextualRecall | Does the context cover the expected answer? |
| `test_full_rag_pipeline` | All four above | End-to-end RAG quality check |

---

## Mock Data Overview (`mock_data.py`)

The test cases simulate a science Q&A assistant. They include both **good answers** (expected to pass) and **deliberately flawed answers** (expected to fail), so you can see how DeepEval catches issues.

| Question | Answer Quality | Issue |
|---|---|---|
| What causes rain? | Good | — |
| Why is the sky blue? | Good | — |
| What is photosynthesis? | Flawed | Adds false details not in context |
| How do vaccines work? | Flawed | Vague, misses the point |
| What is the boiling point of water? | Good | — |
| Who wrote Romeo and Juliet? | Good | — |
| What is the speed of light? | Flawed | Irrelevant, vague answer |
| What is the largest planet? | Flawed | Factual error (Saturn vs Jupiter) |

---

## Customising Thresholds

All metrics are defined at the top of each test file. Adjust the `threshold` (0–1) to make tests stricter or more lenient:

```python
faithfulness = FaithfulnessMetric(threshold=0.8, model="gpt-4o")
```

---

## Cost Note

Each metric evaluation makes one or more LLM API calls. Running the full suite (~8 test cases × multiple metrics) will use a modest amount of OpenAI credits. Expect a few cents per full run.
