"""RAG metric builders.

Builds DeepEval metrics for evaluating RAG pipeline quality.

Supported metric names (used in the CSV `metrics` column):
  - faithfulness        : Is the answer grounded in the retrieved context?
  - contextual_relevancy: Is the retrieved context relevant to the query?
  - contextual_recall   : Does the context cover the expected answer?
  - answer_relevancy    : Is the answer relevant to the query?
  - geval               : Custom GEval scoring (uses acceptance_criteria from CSV)

All metrics share the same judge model (Ollama or OpenAI), configured via
environment variables or the --llm-model CLI flag.
"""

import os
from typing import Optional

from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualRecallMetric,
    ContextualRelevancyMetric,
    FaithfulnessMetric,
)
from deepeval.models import OllamaModel

from testing.metrics import DEFAULT_MODEL, _OLLAMA_TIMEOUT, build_geval_metric

SUPPORTED_METRICS = frozenset({
    "faithfulness",
    "contextual_relevancy",
    "contextual_recall",
    "answer_relevancy",
    "geval",
})


def _get_judge_model(llm_model: str = DEFAULT_MODEL):
    """Return the configured judge model — OllamaModel instance or a model name string."""
    ollama_model_name = os.getenv("OLLAMA_MODEL_NAME")
    if ollama_model_name:
        base_url = os.getenv("LOCAL_MODEL_BASE_URL", "http://localhost:11434")
        return OllamaModel(
            model=ollama_model_name,
            base_url=base_url,
            temperature=0,
            timeout=_OLLAMA_TIMEOUT,
        )
    return llm_model


def build_rag_metrics(
    metric_names: list[str],
    threshold: float,
    acceptance_criteria: Optional[str],
    llm_model: str = DEFAULT_MODEL,
) -> list:
    """Build a list of DeepEval metric instances for the given metric names.

    Args:
        metric_names: Metric identifiers (e.g. ["faithfulness", "contextual_relevancy", "geval"]).
        threshold:    Pass/fail threshold applied to all metrics.
        acceptance_criteria: Required when "geval" is in metric_names.
        llm_model:    OpenAI model name (ignored when OLLAMA_MODEL_NAME env var is set).

    Returns:
        List of instantiated DeepEval metric objects ready to call .measure() on.
    """
    judge = _get_judge_model(llm_model)
    metrics = []

    for name in metric_names:
        name = name.strip().lower()
        if name == "faithfulness":
            metrics.append(FaithfulnessMetric(threshold=threshold, model=judge))
        elif name == "contextual_relevancy":
            metrics.append(ContextualRelevancyMetric(threshold=threshold, model=judge))
        elif name == "contextual_recall":
            metrics.append(ContextualRecallMetric(threshold=threshold, model=judge))
        elif name == "answer_relevancy":
            metrics.append(AnswerRelevancyMetric(threshold=threshold, model=judge))
        elif name == "geval":
            metrics.append(
                build_geval_metric(
                    acceptance_criteria=acceptance_criteria,
                    threshold=threshold,
                    model=llm_model,
                )
            )
        # Unknown names are silently skipped — rag_validator catches them before we get here

    return metrics
