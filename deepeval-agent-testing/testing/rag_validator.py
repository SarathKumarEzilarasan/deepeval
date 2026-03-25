"""CSV validator for RAG test datasets.

Extends the standard agent CSV validation with RAG-specific checks:
  - Required column: `metrics` (comma-separated metric names)
  - Valid metric names checked against SUPPORTED_METRICS
  - `acceptance_criteria` required when `geval` is listed in metrics
"""

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from testing.rag_metrics import SUPPORTED_METRICS

USER_QUERY_ALIASES = {"user_query", "user_input"}
EXPECTED_OUTPUT_ALIASES = {"expected_output", "expected_answer"}
REQUIRED_FIXED_COLS = ("id", "metrics")


@dataclass
class ValidationError:
    row: Optional[int]
    column: Optional[str]
    message: str

    def __str__(self) -> str:
        location = f"Row {self.row}, " if self.row else ""
        col = f"column '{self.column}'" if self.column else ""
        return f"  [{location}{col}] {self.message}"


def validate_rag_csv(path: Path) -> List[ValidationError]:
    """Return a list of ValidationErrors for the given RAG CSV file.

    An empty list means the file is valid.
    """
    errors: List[ValidationError] = []

    if not path.exists():
        return [ValidationError(None, None, f"File not found: {path}")]

    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            headers = list(reader.fieldnames or [])
    except Exception as exc:
        return [ValidationError(None, None, f"Cannot parse CSV: {exc}")]

    headers_set = set(headers)

    # --- Header-level checks ---
    user_query_col = next((c for c in USER_QUERY_ALIASES if c in headers_set), None)
    if not user_query_col:
        errors.append(
            ValidationError(
                None,
                "user_query / user_input",
                "Missing required column: 'user_query' (or 'user_input')",
            )
        )

    expected_col = next((c for c in EXPECTED_OUTPUT_ALIASES if c in headers_set), None)
    if not expected_col:
        errors.append(
            ValidationError(
                None,
                "expected_output / expected_answer",
                "Missing required column: 'expected_output' (or 'expected_answer')",
            )
        )

    for col in REQUIRED_FIXED_COLS:
        if col not in headers_set:
            errors.append(
                ValidationError(None, col, f"Missing required column: '{col}'")
            )

    if errors:
        return errors

    # --- Row-level checks ---
    required_row_cols = [
        c for c in (user_query_col, expected_col, "id", "metrics") if c
    ]
    seen_ids: set = set()

    with open(path, newline="", encoding="utf-8") as f:
        for row_num, row in enumerate(csv.DictReader(f), start=2):
            # Required fields must be non-empty
            for col in required_row_cols:
                if not row.get(col, "").strip():
                    errors.append(
                        ValidationError(row_num, col, f"Empty value in required column '{col}'")
                    )

            # Unique IDs
            row_id = row.get("id", "").strip()
            if row_id:
                if row_id in seen_ids:
                    errors.append(
                        ValidationError(row_num, "id", f"Duplicate test case ID: '{row_id}'")
                    )
                seen_ids.add(row_id)

            # Threshold range
            threshold_raw = row.get("threshold", "").strip()
            if threshold_raw:
                try:
                    t = float(threshold_raw)
                    if not 0.0 <= t <= 1.0:
                        errors.append(
                            ValidationError(
                                row_num, "threshold",
                                f"Threshold {t} is out of range [0, 1]",
                            )
                        )
                except ValueError:
                    errors.append(
                        ValidationError(
                            row_num, "threshold",
                            f"Invalid threshold value: '{threshold_raw}'",
                        )
                    )

            # Validate metric names
            metrics_raw = row.get("metrics", "").strip()
            if metrics_raw:
                metric_names = [m.strip().lower() for m in metrics_raw.split(",") if m.strip()]
                unknown = [m for m in metric_names if m not in SUPPORTED_METRICS]
                if unknown:
                    errors.append(
                        ValidationError(
                            row_num, "metrics",
                            f"Unknown metric(s): {unknown}. "
                            f"Supported: {sorted(SUPPORTED_METRICS)}",
                        )
                    )

                # geval requires acceptance_criteria
                if "geval" in metric_names:
                    if not row.get("acceptance_criteria", "").strip():
                        errors.append(
                            ValidationError(
                                row_num, "acceptance_criteria",
                                "acceptance_criteria is required when 'geval' is listed in metrics",
                            )
                        )

    return errors
