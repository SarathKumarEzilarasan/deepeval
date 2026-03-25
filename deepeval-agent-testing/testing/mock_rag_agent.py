"""Mock RAG science Q&A agent used for demo purposes.

Returns (answer, retrieval_context, session_url) where retrieval_context
is a list of document chunks the mock retrieval system "fetched".

Responses include:
  - Good answers with relevant context (expected to pass)
  - Hallucinated answers that add facts not in context (fail faithfulness)
  - Poor retrieval cases where context is irrelevant (fail contextual_relevancy)

In a real project, replace `call_rag_agent` with an HTTP call to your RAG agent:

    import httpx
    resp = httpx.post(f"{host}/rag-chat", json={"query": user_query})
    data = resp.json()
    return data["answer"], data["sources"], data.get("session_url", "")
"""

import random
from typing import Optional

_DATA: dict[str, dict] = {
    "photosynthesis_rag": {
        "answer": (
            "Photosynthesis is the process by which plants convert sunlight, water, "
            "and carbon dioxide into glucose and oxygen, taking place in the chloroplasts."
        ),
        "context": [
            "Photosynthesis occurs in the chloroplasts of plant cells. The process uses "
            "sunlight as energy, carbon dioxide from the air, and water absorbed through "
            "the roots to produce glucose and oxygen.",
            "The chemical equation for photosynthesis is: "
            "6CO₂ + 6H₂O + light energy → C₆H₁₂O₆ + 6O₂. "
            "Oxygen is released as a byproduct into the atmosphere.",
        ],
    },
    "climate_change_rag": {
        "answer": (
            "Climate change is driven by the buildup of greenhouse gases — primarily CO₂ "
            "and methane — which trap solar heat in the atmosphere and raise global temperatures."
        ),
        "context": [
            "Greenhouse gases such as carbon dioxide (CO₂), methane (CH₄), and nitrous oxide "
            "trap solar radiation in the Earth's atmosphere, causing the greenhouse effect and "
            "raising average global temperatures.",
            "Human activities including burning fossil fuels, deforestation, and industrial "
            "processes have significantly increased atmospheric CO₂ levels since the industrial "
            "revolution, accelerating climate change.",
        ],
    },
    "vaccine_rag": {
        "answer": (
            "Vaccines work by exposing the immune system to antigens — from weakened or "
            "inactivated pathogens, protein subunits, or mRNA instructions — without causing "
            "disease. This triggers antibody production and the formation of memory cells, "
            "enabling a rapid immune response if the real pathogen is encountered later."
        ),
        "context": [
            "Vaccines expose the immune system to antigens — weakened or inactivated pathogens, "
            "protein subunits, or mRNA instructions — without causing disease.",
            "After vaccination, the immune system produces antibodies and memory B and T cells "
            "that allow rapid response if the real pathogen is encountered.",
        ],
    },
    # Deliberately flawed — answer adds facts not present in the retrieved context
    "vaccine_rag_hallucination": {
        "answer": (
            "Vaccines work by injecting live viruses directly into the bloodstream. "
            "The mRNA vaccines introduced in 2021 permanently alter your DNA to produce "
            "antibodies, providing lifelong immunity after a single dose."
        ),
        "context": [
            "Vaccines expose the immune system to antigens — weakened or inactivated pathogens, "
            "protein subunits, or mRNA instructions — without causing disease.",
            "After vaccination, the immune system produces antibodies and memory cells "
            "that allow rapid response if the real pathogen is encountered.",
        ],
    },
    # Deliberately flawed — retrieved context is completely irrelevant to the query
    "gravity_rag_poor_retrieval": {
        "answer": "Gravity is the force of attraction between objects with mass.",
        "context": [
            "The boiling point of water is 100 °C at standard atmospheric pressure (1 atm).",
            "Mitosis is the process of cell division that produces two genetically identical "
            "daughter cells through four stages: prophase, metaphase, anaphase, and telophase.",
        ],
    },
}

_FALLBACK_ANSWER = (
    "I'm sorry, I don't have a specific answer for that question. "
    "Please consult a reliable source for accurate information."
)
_FALLBACK_CONTEXT = ["No relevant context was retrieved for this query."]


def call_rag_agent(
    test_id: str,
    user_query: str,  # noqa: ARG001 — kept for real-agent parity
    context: Optional[dict] = None,  # noqa: ARG001
    additional_system_instructions: Optional[str] = None,  # noqa: ARG001
    host: str = "",  # noqa: ARG001 — used only when swapped for a real HTTP agent
) -> tuple[str, list[str], str]:
    """Return (response_text, retrieval_context, session_url) for the given test case.

    Swap the body of this function with an HTTP call to your real RAG agent:

        import httpx
        resp = httpx.post(f"{host}/rag-chat", json={"query": user_query})
        data = resp.json()
        return data["answer"], data["sources"], data.get("session_url", "")
    """
    data = _DATA.get(test_id)
    if data:
        answer = data["answer"]
        retrieval_context = data["context"]
    else:
        answer = _FALLBACK_ANSWER
        retrieval_context = _FALLBACK_CONTEXT

    session_id = random.randint(100_000, 999_999)
    session_url = f"https://mock-rag.example.com/sessions/mock-{session_id}"
    return answer, retrieval_context, session_url
