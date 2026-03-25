# Testing an HTML Page / Component Generation RAG Application

This document explains what changes are required to use the existing RAG evaluation
framework to test a RAG application that generates **HTML pages and components**
(e.g. a design-system-aware code generator, a UI builder, a component scaffolder).

---

## Why the Default Setup Needs Adjustments

The existing RAG metrics were designed to evaluate **natural-language prose** answers.
When the `actual_output` is HTML code, several metrics misbehave:

| Metric | Problem |
|---|---|
| `answer_relevancy` | Scores how well text *answers* a question — HTML tags confuse the scorer |
| `faithfulness` | Checks whether factual *claims* are grounded in context — not meaningful for code |
| `contextual_recall` | Compares expected vs retrieved content — prose-biased, but partially usable |
| `contextual_relevancy` | Checks if retrieved docs are relevant to the query — **still useful** |
| `geval` | Fully customisable — **the primary metric for HTML** |

**Bottom line**: use `contextual_relevancy,geval` for HTML test cases. Drop `faithfulness`
and `answer_relevancy`.

---

## Step 1 — Wire Your Real RAG Agent

Open `testing/mock_rag_agent.py` and replace the body of `call_rag_agent` with an HTTP
call to your real endpoint:

```python
import httpx

def call_rag_agent(
    test_id: str,
    user_query: str,
    context=None,
    additional_system_instructions=None,
    host: str = "",
) -> tuple[str, list[str], str]:
    resp = httpx.post(
        f"{host}/generate-component",
        json={"query": user_query},
        timeout=60,
    )
    data = resp.json()
    # Your endpoint must return:
    #   data["html"]        — the generated HTML string
    #   data["sources"]     — list of retrieved document chunks
    #   data["session_url"] — (optional) link to the generation session
    return data["html"], data["sources"], data.get("session_url", "")
```

The function signature and return shape `(html_string, retrieval_context_chunks, session_url)`
**must not change** — the runner depends on this contract.

---

## Step 2 — Create HTML-Specific Test CSVs

Place CSV files in the appropriate folder:

```
tests/data_sets/rag/eval/       ← for regression (pass/fail)
tests/data_sets/rag/benchmark/  ← for performance tracking
```

### CSV column reference

| Column | Required | Notes |
|---|---|---|
| `id` | Yes | Unique test identifier, e.g. `navbar_basic` |
| `user_query` | Yes | The natural-language request sent to the RAG agent |
| `expected_output` | Yes | A reference HTML snippet for recall/comparison |
| `acceptance_criteria` | Yes | Structural rules in plain English (used by GEval) |
| `threshold` | No | Pass/fail threshold, default `0.5` |
| `metrics` | Yes | Comma-separated metric names — use `contextual_relevancy,geval` |
| `component_type` | No | Custom label, e.g. `Navbar`, `Card`, `Form` (appears in reports) |
| `design_system` | No | Custom label, e.g. `Tailwind`, `Bootstrap`, `Custom` |
| `context.chunk_1` | No | Pre-seeded retrieval context chunk 1 (offline testing) |
| `context.chunk_2` | No | Pre-seeded retrieval context chunk 2 |

Any column not in the standard set is treated as a **custom field** and appears in HTML reports.

### Example row

```csv
id,user_query,expected_output,acceptance_criteria,threshold,metrics,component_type,design_system,context.chunk_1,context.chunk_2
navbar_basic,"Generate a responsive navbar with Home About Contact links","<nav class='navbar'><a href='/'>Home</a>...</nav>","The output MUST be valid HTML. It MUST contain a <nav> element. It MUST have at least 3 <a> link elements. It MUST NOT use inline styles. Class names SHOULD follow BEM convention.",0.7,"contextual_relevancy,geval",Navbar,Tailwind,"Navbar components must use the <nav> semantic element. Links should be wrapped in <ul><li> for accessibility.","Tailwind utility classes for layout: flex, items-center, justify-between, gap-4."
card_component,"Create a product card with image title price and a buy button","<div class='card'>...</div>","The output MUST be valid HTML. It MUST contain an <img> element with an alt attribute. It MUST include a <button> or <a> element for the call-to-action. It MUST NOT use deprecated HTML tags like <font> or <center>. It SHOULD include a price element.",0.7,"contextual_relevancy,geval",Card,Custom,"Product cards must always include an accessible image with alt text and a clear CTA button.","Avoid deprecated HTML. Use semantic elements: <article> for cards, <figure> for images."
```

---

## Step 3 — Write Effective Acceptance Criteria for HTML

The `acceptance_criteria` column is passed to GEval as the judge's instructions.
For HTML output, use **structural rules** rather than content assertions:

### Effective patterns

```
The output MUST be valid HTML.
It MUST contain a <nav> element.
It MUST have at least 3 <a> link elements.
It MUST include an alt attribute on all <img> elements.
It MUST NOT use inline styles.
It MUST NOT include deprecated tags like <font> or <center>.
Class names SHOULD follow BEM naming convention (block__element--modifier).
It SHOULD use semantic HTML5 elements (<header>, <main>, <section>, <article>).
ARIA roles and labels SHOULD be present on interactive elements.
```

### Less effective patterns (avoid for HTML)

```
# Too vague — GEval won't know what "correct" means for code
The response should be correct HTML.

# Prose-style expectations — confuse the LLM judge when output is code
The response should explain how the navbar works.
```

---

## Step 4 — Pre-Seed Retrieval Context for Offline Testing

If you want to test the **generation quality** without relying on your live retrieval
system, populate the `context.*` columns in the CSV with your design system docs,
component guidelines, or accessibility standards.

The runner will use CSV-seeded context when present and fall back to agent-returned
context otherwise (`rag_runner.py` line 189).

Example context chunks to include:
- Design token definitions (colours, spacing, typography)
- Component API docs from your design system
- Accessibility checklists (WCAG 2.1 AA rules)
- Code style guides (BEM, utility-first, etc.)

---

## Step 5 — Add an HTML Validity Pre-Check (Recommended)

Before invoking the LLM judge (which is slow and costs tokens), add a fast deterministic
validity check using Python's built-in `html.parser`. This maps to **TODO item #4**
(Deterministic Pre-Checks).

Add a new file `testing/html_checks.py`:

```python
from html.parser import HTMLParser

class _ErrorCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.errors: list[str] = []

    def handle_error(self, message: str) -> None:
        self.errors.append(message)

def check_html_valid(html: str) -> tuple[bool, str]:
    """Return (is_valid, error_message). Fast, no LLM needed."""
    collector = _ErrorCollector()
    collector.feed(html)
    if collector.errors:
        return False, "; ".join(collector.errors)
    return True, ""

def check_contains_tag(html: str, tag: str) -> tuple[bool, str]:
    """Return (found, message). Check if a specific HTML tag is present."""
    import re
    pattern = rf"<{tag}[\s>]"
    if re.search(pattern, html, re.IGNORECASE):
        return True, ""
    return False, f"Missing required <{tag}> element"

def check_no_inline_styles(html: str) -> tuple[bool, str]:
    """Return (passes, message). Fail if inline style attributes are found."""
    import re
    if re.search(r'\bstyle\s*=', html, re.IGNORECASE):
        return False, "Inline style attributes detected"
    return True, ""
```

Then call these in `rag_runner.py` before the metric loop to fail fast and cheaply.

---

## Step 6 — Run the Evaluation

```bash
# Regression eval
python -m testing rag-eval \
  --agent your_html_component_csv \
  --host http://your-rag-api.example.com:8000

# Benchmark (score tracking over time)
python -m testing rag-benchmark \
  --agent your_html_component_csv \
  --host http://your-rag-api.example.com:8000 \
  --llm-model gpt-4o
```

---

## Metrics Recommendation Summary

| Metric | Use for HTML? | Why |
|---|---|---|
| `geval` | **Yes — primary** | Fully custom criteria, works for code |
| `contextual_relevancy` | **Yes** | Checks if retrieved design docs are relevant |
| `contextual_recall` | **Maybe** | Useful if expected_output is a reference snippet |
| `faithfulness` | **No** | Designed for prose factual grounding |
| `answer_relevancy` | **No** | Scores natural-language answer quality |
| `html_validity` (custom) | **Yes — add it** | Fast, deterministic, free |

---

## Suggested Project Structure

```
tests/data_sets/rag/
├── eval/
│   ├── science_qa_rag.csv          ← existing prose RAG tests
│   └── html_components.csv         ← new HTML generation tests
└── benchmark/
    ├── science_qa_rag.csv
    └── html_components.csv

testing/
├── mock_rag_agent.py               ← replace with real HTTP call
├── rag_metrics.py
├── rag_runner.py
├── rag_validator.py
└── html_checks.py                  ← new: deterministic HTML validators
```

---

## Pending Items (see TODO.md)

- [ ] Implement `testing/html_checks.py` with validity and structural checks
- [ ] Integrate pre-checks into `rag_runner.py` before metric loop
- [ ] Add `html_validity` as a supported metric name in `rag_metrics.py`
- [ ] Create `tests/data_sets/rag/eval/html_components.csv` with real component test cases
- [ ] Wire real HTML RAG agent endpoint in `mock_rag_agent.py`
