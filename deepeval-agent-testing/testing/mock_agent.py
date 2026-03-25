"""Mock science Q&A agent used for demo purposes.

Simulates an agent that answers science questions. Responses include:
  - Good answers (expected to pass)
  - Deliberately flawed answers (expected to fail) to showcase eval catching regressions

In a real project, replace `call_agent` with an HTTP call to your actual agent.
"""

import random
from typing import Optional

_RESPONSES: dict[str, str] = {
    "photosynthesis_basic": (
        "Photosynthesis is the process by which plants use sunlight, water, and carbon dioxide "
        "to produce glucose and oxygen. It occurs in the chloroplasts and is represented by the "
        "equation: 6CO₂ + 6H₂O + light → C₆H₁₂O₆ + 6O₂."
    ),
    "sky_blue_scattering": (
        "The sky appears blue due to Rayleigh scattering. Sunlight contains all colours, but "
        "shorter blue wavelengths scatter much more than longer red/yellow wavelengths as light "
        "passes through the atmosphere, making the sky look blue."
    ),
    "rain_formation": (
        "Rain forms when water vapour in the atmosphere cools and condenses around dust or pollen "
        "particles to form tiny droplets. These droplets combine in clouds and, when heavy enough, "
        "fall to the ground as precipitation."
    ),
    "newton_first_law": (
        "Newton's First Law of Motion states that an object at rest stays at rest, and an object "
        "in motion continues at the same speed and direction, unless acted upon by an unbalanced "
        "external force. This property is called inertia."
    ),
    "mitosis_stages": (
        "Mitosis is cell division producing two genetically identical daughter cells. It has four "
        "stages: prophase (chromosomes condense), metaphase (chromosomes align at the centre), "
        "anaphase (chromosomes are pulled to opposite poles), and telophase (nuclear envelopes "
        "reform). Cytokinesis then divides the cytoplasm."
    ),
    # Deliberately wrong — says Saturn instead of Jupiter
    "largest_planet": (
        "Saturn is the largest planet in our solar system, famous for its magnificent ring system "
        "and being larger than all other planets."
    ),
    # Deliberately vague — won't meet MUST criteria
    "vaccine_mechanism": (
        "Vaccines are a type of medicine that doctors recommend to help people stay healthy and "
        "avoid getting sick from certain diseases."
    ),
    "boiling_point": (
        "Water boils at 100 °C (212 °F) at standard atmospheric pressure (1 atm). At higher "
        "altitudes where air pressure is lower, water boils at a lower temperature."
    ),
}

_FALLBACK = (
    "I'm sorry, I don't have a specific answer for that question. "
    "Please consult a reliable science resource for accurate information."
)


def call_agent(
    test_id: str,
    user_query: str,  # noqa: ARG001 — kept for real-agent parity
    context: Optional[dict] = None,  # noqa: ARG001
    additional_system_instructions: Optional[str] = None,  # noqa: ARG001
    host: str = "",  # noqa: ARG001 — used only when swapped for a real HTTP agent
) -> tuple[str, str]:
    """Return (response_text, session_url) for the given test case.

    Swap the body of this function with an HTTP call to test a real agent:

        import httpx
        resp = httpx.post(f"{host}/chat", json={"query": user_query, "context": context})
        return resp.json()["answer"], resp.json().get("session_url", "")
    """
    response = _RESPONSES.get(test_id, _FALLBACK)
    session_id = random.randint(100_000, 999_999)
    session_url = f"https://mock-agent.example.com/sessions/mock-{session_id}"
    return response, session_url

