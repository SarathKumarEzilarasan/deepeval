"""
Basic LLM evaluation tests using DeepEval.

Metrics used:
  - AnswerRelevancyMetric : checks whether the answer addresses the question
  - HallucinationMetric   : checks whether the answer contains fabricated facts
                            (requires `context` — we pass expected_output as context)

Run with:
    deepeval test run test_llm_basic.py
or:
    pytest test_llm_basic.py -v
"""

import pytest
from dotenv import load_dotenv

from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric, HallucinationMetric
from deepeval.test_case import LLMTestCase

from mock_data import LLM_TEST_CASES

load_dotenv()

# ---------------------------------------------------------------------------
# Metric definitions
# ---------------------------------------------------------------------------

answer_relevancy = AnswerRelevancyMetric(
    threshold=0.7,
    model="gpt-4o",
    include_reason=True,
)

hallucination = HallucinationMetric(
    threshold=0.5,   # score above 0.5 means too much hallucination → fail
    model="gpt-4o",
    include_reason=True,
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("test_case", LLM_TEST_CASES)
def test_answer_relevancy(test_case: LLMTestCase):
    """Each answer should be relevant to the question asked."""
    assert_test(test_case, [answer_relevancy])


@pytest.mark.parametrize("test_case", LLM_TEST_CASES)
def test_hallucination(test_case: LLMTestCase):
    """
    Hallucination metric needs a `context` to compare against.
    We wrap each test_case to inject expected_output as context.
    """
    tc = LLMTestCase(
        input=test_case.input,
        actual_output=test_case.actual_output,
        context=[test_case.expected_output],
    )
    assert_test(tc, [hallucination])
