"""GEval metric builder.

Implements the 75/25 weighting system:
  - 75% weight: acceptance criteria compliance (per-bullet CHECK/CRITICAL steps)
  - 25% weight: expected output alignment

Each acceptance criteria sentence is parsed into a separate evaluation step:
  - MUST     → CHECK (mandatory): cap score at 5/10 if not met
  - MUST NOT → CRITICAL: score ≤ 3/10 if violated
  - SHOULD   → CHECK (preferred): softer requirement, no hard cap

When no acceptance criteria is provided the metric falls back to a
standard expected-output comparison.
"""

import os
import re
from typing import Optional

from deepeval.metrics import GEval
from deepeval.models import OllamaModel
from deepeval.test_case import LLMTestCaseParams

DEFAULT_MODEL = "gpt-4o"
_OLLAMA_TIMEOUT = 300  # 5 minutes — local models can be slow

_EVAL_PARAMS = [
    LLMTestCaseParams.INPUT,
    LLMTestCaseParams.ACTUAL_OUTPUT,
    LLMTestCaseParams.EXPECTED_OUTPUT,
]

_RUBRIC_WITH_CRITERIA = """Score the response on a scale of 0–10:
  0–2 : Fails critical requirements — fundamentally incorrect, contradicts expected output, or violates a MUST NOT criterion.
  3–5 : Misses multiple MUST requirements from the acceptance criteria or expected output.
  6–7 : Captures core content but misses 1–2 important elements.
  8–9 : Meets most requirements with only minor differences in style or detail.
  10  : Fully aligned with expected output and compliant with ALL acceptance criteria."""

_RUBRIC_WITHOUT_CRITERIA = """Score the response on a scale of 0–10:
  0–2 : Fundamentally incorrect, irrelevant, or contradicts the expected output.
  3–5 : Partially correct but missing significant content.
  6–7 : Mostly correct but missing one or two notable details.
  8–9 : Almost complete with only trivial differences from the expected output.
  10  : Complete and accurate — matches all key points in the expected output."""


def _parse_criteria_to_steps(acceptance_criteria: str) -> list[str]:
    """Split acceptance criteria into individual CHECK/CRITICAL evaluation steps.

    Each sentence in the criteria string becomes one step so the judge model
    evaluates requirements one at a time rather than as a blob.

    Classification:
      - "MUST NOT" / "does not" → CRITICAL step (score ≤ 3/10 if violated)
      - "MUST"                  → CHECK mandatory step (score capped at 5/10 if not met)
      - "SHOULD"                → CHECK preferred step (no hard score cap)
    """
    # Split on ". " followed by an uppercase letter to separate sentences
    raw = acceptance_criteria.strip().rstrip(".")
    sentences = re.split(r"\.\s+(?=[A-Z])", raw)

    steps = []
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        upper = sentence.upper()
        is_negative = "MUST NOT" in upper or "DOES NOT" in upper
        is_must = "MUST" in upper and not is_negative
        is_should = "SHOULD" in upper

        if is_negative:
            steps.append(
                f'CRITICAL — Negative requirement: "{sentence}". '
                "Check whether the actual output violates this. "
                "If it does, the score MUST be 3/10 or lower."
            )
        elif is_must:
            steps.append(
                f'CHECK (mandatory) — Required: "{sentence}". '
                "Verify whether the actual output satisfies this. "
                "If this MUST requirement is NOT met, cap the score at 5/10."
            )
        elif is_should:
            steps.append(
                f'CHECK (preferred) — Preferred: "{sentence}". '
                "Verify whether the actual output satisfies this. "
                "This is a soft requirement — missing it lowers the score but does not cap it."
            )
        else:
            steps.append(f'CHECK: "{sentence}". Verify whether the actual output satisfies this.')

    return steps


def build_geval_metric(
    acceptance_criteria: Optional[str],
    threshold: float,
    model: str = DEFAULT_MODEL,
) -> GEval:
    """Build a GEval metric configured for the given acceptance criteria.

    Args:
        acceptance_criteria: Free-text evaluation instructions from the CSV.
                             Pass None or empty string for criteria-free evaluation.
        threshold: Pass/fail threshold (0–1).
        model: LLM model name to use as judge (ignored when OLLAMA_MODEL_NAME is set).
    """
    has_criteria = bool(acceptance_criteria and acceptance_criteria.strip())

    if has_criteria:
        # One step per criteria sentence + secondary check + final scoring
        per_bullet_steps = _parse_criteria_to_steps(acceptance_criteria)
        evaluation_steps = [
            *per_bullet_steps,
            # Expected output alignment (25% weight)
            "SECONDARY CHECK (25% weight) — Expected output alignment: "
            "Identify all key facts, concepts, and steps present in the expected output. "
            "Check whether each key point is correctly addressed in the actual output. "
            "Score this component based on the proportion of key points covered.",
            # Final weighted score
            "FINAL SCORE — Weight: 75% criteria compliance (all CHECK/CRITICAL steps above) "
            "+ 25% expected output alignment (SECONDARY CHECK). "
            "Apply all score caps from CRITICAL and mandatory CHECK steps before computing the final score. "
            + _RUBRIC_WITH_CRITERIA,
        ]
        criteria_summary = acceptance_criteria
    else:
        evaluation_steps = [
            "Identify all key facts, concepts, and steps present in the expected output.",
            "Check whether each key point from the expected output is correctly addressed in the actual output.",
            "Score based on the proportion of key points covered correctly. " + _RUBRIC_WITHOUT_CRITERIA,
        ]
        criteria_summary = "Determine if the actual output is correct based on the expected output."

    ollama_model_name = os.getenv("OLLAMA_MODEL_NAME")
    if ollama_model_name:
        base_url = os.getenv("LOCAL_MODEL_BASE_URL", "http://localhost:11434")
        judge_model = OllamaModel(
            model=ollama_model_name,
            base_url=base_url,
            temperature=0,
            timeout=_OLLAMA_TIMEOUT,
        )
    else:
        judge_model = model

    return GEval(
        name="Correctness",
        criteria=criteria_summary,
        evaluation_params=_EVAL_PARAMS,
        evaluation_steps=evaluation_steps,
        threshold=threshold,
        model=judge_model,
        async_mode=False,
    )
