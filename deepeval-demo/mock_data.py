"""
Mock test data simulating a simple science Q&A assistant.

Each entry contains:
  - input: the user question
  - actual_output: a simulated LLM response (some good, some deliberately flawed)
  - expected_output: the ideal ground-truth answer
  - retrieval_context: mock document chunks that a RAG system would retrieve
"""

from deepeval.test_case import LLMTestCase

# ---------------------------------------------------------------------------
# RAG test cases (include retrieval_context for RAG metrics)
# ---------------------------------------------------------------------------

RAG_TEST_CASES = [
    # Good: answer is faithful and relevant to context
    LLMTestCase(
        input="What causes rain?",
        actual_output=(
            "Rain forms when water vapor in the atmosphere cools and condenses "
            "into tiny droplets around dust particles, forming clouds. When the "
            "droplets combine and grow heavy enough, they fall as rain."
        ),
        expected_output=(
            "Rain is caused by water vapor condensing in the atmosphere to form "
            "clouds. When cloud droplets coalesce and become heavy enough, they "
            "fall to Earth as precipitation."
        ),
        retrieval_context=[
            (
                "The water cycle describes how water evaporates from surfaces, "
                "rises into the atmosphere, cools and condenses into clouds, and "
                "eventually falls back to Earth as precipitation such as rain or snow."
            ),
            (
                "Clouds form when moist air rises and cools to its dew point. "
                "Condensation nuclei — tiny particles like dust or pollen — "
                "allow water vapor to condense into droplets, which collectively "
                "make up a cloud."
            ),
        ],
    ),
    # Good: concise and grounded answer
    LLMTestCase(
        input="Why is the sky blue?",
        actual_output=(
            "The sky appears blue because of Rayleigh scattering. Sunlight "
            "contains all colors, but shorter blue wavelengths scatter more "
            "than other colors as light passes through the atmosphere, making "
            "the sky look blue."
        ),
        expected_output=(
            "The sky is blue due to Rayleigh scattering, where the atmosphere "
            "scatters shorter blue wavelengths of sunlight more than longer "
            "wavelengths."
        ),
        retrieval_context=[
            (
                "Rayleigh scattering occurs when light interacts with particles "
                "much smaller than its wavelength. Blue light has a shorter "
                "wavelength (~450 nm) than red light (~700 nm) and is scattered "
                "roughly 5.5 times more, which is why the daytime sky looks blue."
            ),
        ],
    ),
    # Flawed: answer adds information not present in the context (hallucination risk)
    LLMTestCase(
        input="What is photosynthesis?",
        actual_output=(
            "Photosynthesis is the process by which plants use sunlight, water, "
            "and carbon dioxide to produce glucose and oxygen. It also requires "
            "nitrogen and phosphorus as key inputs and occurs mainly at night."
        ),
        expected_output=(
            "Photosynthesis is the process by which plants convert sunlight, "
            "water, and carbon dioxide into glucose and oxygen, primarily in "
            "the chloroplasts."
        ),
        retrieval_context=[
            (
                "Photosynthesis takes place in the chloroplasts of plant cells. "
                "The overall reaction converts carbon dioxide and water into "
                "glucose and oxygen using light energy: "
                "6CO2 + 6H2O + light → C6H12O6 + 6O2."
            ),
        ],
    ),
    # Flawed: answer is vague and misses the point of the question
    LLMTestCase(
        input="How do vaccines work?",
        actual_output="Vaccines are medicine that doctors give to patients sometimes.",
        expected_output=(
            "Vaccines introduce a harmless antigen (or instructions to produce one) "
            "into the body, training the immune system to recognize and fight the "
            "real pathogen without causing disease."
        ),
        retrieval_context=[
            (
                "A vaccine exposes the immune system to an antigen — a weakened or "
                "inactivated pathogen, a protein subunit, or mRNA instructions — "
                "prompting it to produce antibodies and memory cells so it can "
                "respond quickly if the real pathogen is encountered later."
            ),
        ],
    ),
]

# ---------------------------------------------------------------------------
# Plain LLM test cases (no retrieval context — for basic LLM metrics)
# ---------------------------------------------------------------------------

LLM_TEST_CASES = [
    # Good: relevant and accurate
    LLMTestCase(
        input="What is the boiling point of water?",
        actual_output="Water boils at 100°C (212°F) at standard atmospheric pressure.",
        expected_output="The boiling point of water is 100°C or 212°F at 1 atm.",
    ),
    # Good: relevant answer
    LLMTestCase(
        input="Who wrote Romeo and Juliet?",
        actual_output="Romeo and Juliet was written by William Shakespeare.",
        expected_output="Romeo and Juliet was written by William Shakespeare.",
    ),
    # Flawed: completely off-topic response
    LLMTestCase(
        input="What is the speed of light?",
        actual_output="The speed of light is very fast and scientists study it a lot.",
        expected_output=(
            "The speed of light in a vacuum is approximately 299,792,458 metres "
            "per second (about 3 × 10⁸ m/s)."
        ),
    ),
    # Flawed: contains a factual error (hallucination)
    LLMTestCase(
        input="What is the largest planet in our solar system?",
        actual_output=(
            "Saturn is the largest planet in our solar system, famous for its "
            "large rings and being bigger than all other planets."
        ),
        expected_output=(
            "Jupiter is the largest planet in our solar system, with a mass "
            "more than twice that of all other planets combined."
        ),
    ),
]
