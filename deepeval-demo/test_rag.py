"""
RAG pipeline evaluation tests using DeepEval.

Metrics used:
  - FaithfulnessMetric         : is the answer grounded in the retrieved context?
  - ContextualRecallMetric     : does the context cover what's needed for the answer?
  - ContextualRelevancyMetric  : is the retrieved context actually relevant to the query?
  - AnswerRelevancyMetric      : is the final answer relevant to the question?

Run with:
    deepeval test run test_rag.py
or:
    pytest test_rag.py -v
"""

import pytest
from dotenv import load_dotenv

from deepeval import assert_test
from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualRecallMetric,
    ContextualRelevancyMetric,
    FaithfulnessMetric,
)
from deepeval.test_case import LLMTestCase

from mock_data import RAG_TEST_CASES

load_dotenv()

# ---------------------------------------------------------------------------
# Metric definitions
# ---------------------------------------------------------------------------

faithfulness = FaithfulnessMetric(
    threshold=0.7,
    model="gpt-4o",
    include_reason=True,
)

contextual_relevancy = ContextualRelevancyMetric(
    threshold=0.7,
    model="gpt-4o",
    include_reason=True,
)

contextual_recall = ContextualRecallMetric(
    threshold=0.7,
    model="gpt-4o",
    include_reason=True,
)

answer_relevancy = AnswerRelevancyMetric(
    threshold=0.7,
    model="gpt-4o",
    include_reason=True,
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("test_case", RAG_TEST_CASES)
def test_faithfulness(test_case: LLMTestCase):
    """The answer must not contain claims unsupported by the retrieved context."""
    assert_test(test_case, [faithfulness])


@pytest.mark.parametrize("test_case", RAG_TEST_CASES)
def test_contextual_relevancy(test_case: LLMTestCase):
    """Retrieved chunks should be relevant to the user's question."""
    assert_test(test_case, [contextual_relevancy])


@pytest.mark.parametrize("test_case", RAG_TEST_CASES)
def test_contextual_recall(test_case: LLMTestCase):
    """Retrieved context should cover the information needed for the expected answer."""
    assert_test(test_case, [contextual_recall])


@pytest.mark.parametrize("test_case", RAG_TEST_CASES)
def test_full_rag_pipeline(test_case: LLMTestCase):
    """
    End-to-end RAG quality check: runs all four metrics together.
    A test case must pass all metrics to be considered fully healthy.
    """
    assert_test(
        test_case,
        [faithfulness, contextual_relevancy, contextual_recall, answer_relevancy],
    )
