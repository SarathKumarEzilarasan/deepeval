# TODO — Deepeval Agent & RAG Testing Framework

Gaps identified against 2026 LLM evaluation best practices. Ordered by priority.

---

## 🔴 High Priority

### 1. CI/CD Integration (GitHub Actions)
- [ ] Create `.github/workflows/eval.yml` that runs `eval` on push to `main`/`develop`
- [ ] Fail the build if pass rate drops below a configurable threshold
- [ ] Post a summary of results as a PR comment
- [ ] Support both agent and RAG eval modes in the workflow
- **Effort**: Low (~30 lines of YAML + minor CLI changes)

### 2. Baseline Compare Command
- [ ] Add a `compare` CLI command that accepts two benchmark result CSVs
- [ ] Diff scores per test case and highlight regressions / improvements
- [ ] Output a side-by-side HTML report with delta columns
- [ ] Useful for comparing two judge models or two versions of the agent
- **Effort**: Low (mostly CSV parsing + reporter extension)

### 3. Pending: `llm_model` in CSV Filename
- [ ] Pass `llm_model` to `reporter.write_csv()` in `cli.py`
- [ ] Update `reporter.py` to embed `llm_model` in the CSV filename (same as it already does for HTML)
- **Effort**: Trivial (2-line change)

---

## 🟡 Medium Priority

### 4. Deterministic / Code-Based Pre-Checks
- [ ] Add a `pre_checks` column to CSVs (e.g. `min_length:50`, `contains:keyword`, `not_contains:error`)
- [ ] Run these rule-based checks before invoking the LLM judge — fast and free
- [ ] Fail the test immediately on pre-check failure without spending a judge call
- **Effort**: Medium (new validator + runner logic)

### 5. Pass@k Scoring
- [ ] Add a `--runs` CLI flag (default `1`) to run each test case `k` times
- [ ] Report pass rate per test case across `k` runs (e.g. `3/5 passed`)
- [ ] Aggregate Pass@k into the benchmark summary
- [ ] Handles non-determinism — a single pass/fail is noisy for borderline cases
- **Effort**: Medium (runner loop + reporter changes)

### 6. Judge LLM Cost / Token Tracking
- [ ] Capture token usage from judge LLM calls per test case (input + output tokens)
- [ ] Estimate cost based on model pricing (configurable rate table)
- [ ] Include token count and estimated cost in CSV and HTML reports
- **Effort**: Medium (requires hooking into DeepEval's metric callbacks)

### 7. Prompt Regression Detection (`--baseline` flag)
- [ ] Add `--baseline <csv_path>` flag to `eval` and `rag-eval` commands
- [ ] Compare current scores against a stored baseline run
- [ ] Surface which test cases regressed (score dropped) since the baseline
- [ ] Useful when system prompts or retrieval configs change
- **Effort**: Medium

---

## 🟢 Nice to Have

### 8. Human-in-the-Loop Review Queue
- [ ] Add a `review` column to CSVs (boolean flag)
- [ ] Automatically flag borderline scores (e.g. 0.4–0.6) for human review
- [ ] Generate a separate `review_queue.csv` with flagged test cases after each run
- **Effort**: Low

### 9. Test Case Auto-Generation (DeepEval Synthesizer)
- [ ] Add a `synthesize` CLI command using DeepEval's built-in `Synthesizer`
- [ ] Generate additional test cases from a seed document or existing CSV
- [ ] Output new cases to the appropriate `data_sets/agent/` or `data_sets/rag/` folder
- [ ] Expands coverage without manual effort
- **Effort**: Medium

### 10. Confidence Intervals on Scores
- [ ] When `--runs > 1`, compute mean ± std deviation for each score
- [ ] Display in reports as `0.72 ± 0.08` rather than a single value
- [ ] A score of `0.7 ± 0.15` tells a very different story than `0.7 ± 0.02`
- **Effort**: Low (once Pass@k is implemented)

### 11. Context Precision Metric for RAG
- [ ] Approximate `context_precision` — whether retrieved chunks are ranked most-relevant-first
- [ ] DeepEval doesn't expose this natively; can be implemented as a custom GEval step
- [ ] Add to the supported `metrics` column values in RAG CSVs
- **Effort**: Medium

### 12. Production Drift Detection / Sampling Pipeline
- [ ] Build a collector that logs real production queries + responses to a store
- [ ] Periodically sample N queries and feed into the RAG eval pipeline
- [ ] Alert when faithfulness or relevancy scores drift below threshold
- [ ] Catches silent degradation from embedding/chunking/LLM version changes
- **Effort**: High (requires production integration hooks)

---

## 🔵 Evaluation & Observability Concepts (Future Roadmap)

Additional concepts identified for long-term framework completeness.

### 13. Prompt Robustness / Sensitivity Testing
- [ ] Run paraphrased variants of the same test case (e.g. 3–5 rephrasings)
- [ ] Compare scores across variants — high variance means the agent is fragile
- [ ] Add a `--paraphrase-runs` CLI flag or a `variants` column in CSVs
- [ ] Especially important for HTML generation where phrasing affects output structure
- **Effort**: Medium

### 14. Boundary & Edge Case Handling
- [ ] Add an `edge_case_type` column to CSVs (e.g. `ambiguous`, `out_of_scope`, `contradictory`)
- [ ] Evaluate whether the agent handles gracefully (refuses clearly vs produces garbage)
- [ ] Create dedicated edge case test datasets per agent type
- **Effort**: Medium

### 15. Response Consistency / Determinism Tracking
- [ ] Run the same input N times and measure output variance
- [ ] Flag high-variance test cases in reports
- [ ] Complements Pass@k (TODO #5) — variance in score mirrors variance in output
- **Effort**: Low (once Pass@k is implemented)

### 16. Data Drift Detection (Query Distribution Shift)
- [ ] Log real production queries and compare their embedding distribution to the golden dataset
- [ ] Alert when real queries diverge significantly from what the golden dataset covers
- [ ] Prevents the eval suite from becoming irrelevant as user behaviour evolves
- **Effort**: High (requires production query logging + embedding comparison)

### 17. Concept Drift Detection (Stale Knowledge Base)
- [ ] Track contextual_relevancy and faithfulness scores over time per document source
- [ ] Flag documents whose associated test cases start degrading — signals outdated content
- [ ] Prompt knowledge base refresh when drift is detected
- **Effort**: High

### 18. HTML Validity Pre-Check (`html_checks.py`)
- [ ] Create `testing/html_checks.py` with `check_html_valid`, `check_contains_tag`, `check_no_inline_styles`
- [ ] Integrate into `rag_runner.py` before metric loop — fail fast without LLM judge call
- [ ] Add `html_validity` as a supported metric name in `rag_metrics.py` and `rag_validator.py`
- [ ] Enables fast, free structural validation for HTML generation RAG apps
- **Effort**: Medium (see HTML_RAG_TESTING.md for implementation details)

### 19. Intent Classification & Metric Routing
- [ ] Add an `intent` column to CSVs (e.g. `generate_component`, `fix_component`, `explain_component`)
- [ ] Route different intents to different metric sets and thresholds automatically
- [ ] Allows one CSV to cover multiple query types with appropriate evaluation per type
- **Effort**: Medium-High (new routing layer in runner)

### 20. Judge Bias / Inter-Rater Agreement Analysis
- [ ] Score the same test cases with two different judge models (e.g. GPT-4o vs llama3.1)
- [ ] Measure agreement rate (Cohen's kappa or simple correlation)
- [ ] Surface test cases where judges strongly disagree — likely ambiguous criteria
- [ ] Complements the `--llm-model` benchmark comparison already implemented
- **Effort**: Medium

### 21. Latency Percentiles (p50 / p95 / p99)
- [ ] Aggregate per-test `execution_time` into p50, p95, p99 in the summary
- [ ] Add latency distribution to HTML reports
- [ ] A p99 outlier indicates rare but severe slow responses
- **Effort**: Low

### 22. Hallucination Rate Trending
- [ ] Track faithfulness scores across benchmark runs over time
- [ ] Plot or report the trend (improving / stable / degrading)
- [ ] Requires persisting benchmark history — can reuse existing `agent_results/` CSVs
- **Effort**: Low-Medium (once baseline compare is implemented)

### 23. Verbosity / Over-generation Check
- [ ] Add a `max_length` pre-check column to CSVs
- [ ] Fail if `actual_output` exceeds a character/token threshold
- [ ] Prevents bloated responses that are technically correct but unusable
- [ ] Part of the deterministic pre-checks system (TODO #4)
- **Effort**: Low (extension of TODO #4)

---

## Summary Table

| # | Feature | Priority | Effort |
|---|---------|----------|--------|
| 1 | CI/CD GitHub Actions workflow | 🔴 High | Low |
| 2 | Baseline compare command | 🔴 High | Low |
| 3 | `llm_model` in CSV filename | 🔴 High | Trivial |
| 4 | Deterministic pre-checks | 🟡 Medium | Medium |
| 5 | Pass@k scoring | 🟡 Medium | Medium |
| 6 | Judge LLM cost/token tracking | 🟡 Medium | Medium |
| 7 | Prompt regression (`--baseline`) | 🟡 Medium | Medium |
| 8 | Human-in-the-loop review queue | 🟢 Nice | Low |
| 9 | Test case auto-generation | 🟢 Nice | Medium |
| 10 | Confidence intervals on scores | 🟢 Nice | Low |
| 11 | Context precision RAG metric | 🟢 Nice | Medium |
| 12 | Production drift detection | 🟢 Nice | High |
| 13 | Prompt robustness / sensitivity | 🔵 Roadmap | Medium |
| 14 | Boundary & edge case handling | 🔵 Roadmap | Medium |
| 15 | Response consistency tracking | 🔵 Roadmap | Low |
| 16 | Data drift (query distribution) | 🔵 Roadmap | High |
| 17 | Concept drift (stale knowledge) | 🔵 Roadmap | High |
| 18 | HTML validity pre-check | 🔵 Roadmap | Medium |
| 19 | Intent classification & routing | 🔵 Roadmap | Medium-High |
| 20 | Judge bias / inter-rater agreement | 🔵 Roadmap | Medium |
| 21 | Latency percentiles (p50/p95/p99) | 🔵 Roadmap | Low |
| 22 | Hallucination rate trending | 🔵 Roadmap | Low-Medium |
| 23 | Verbosity / over-generation check | 🔵 Roadmap | Low |
