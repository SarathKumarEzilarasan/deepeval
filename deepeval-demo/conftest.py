"""
Pytest configuration for DeepEval.

DeepEval hooks into pytest automatically once imported. This file ensures
the plugin is active for all test files in this project and loads environment
variables before any test session begins.
"""

import deepeval  # noqa: F401  — activates DeepEval's pytest plugin
from dotenv import load_dotenv

load_dotenv()
