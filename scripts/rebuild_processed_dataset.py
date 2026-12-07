"""Rebuild the processed 960-row health-facility demonstration dataset.

Run from the repository root:
    python scripts/rebuild_processed_dataset.py

All records are synthetic. This script uses the shared assessment rules in
src/reporting.py and writes the Power BI input CSV in data/processed/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporting import assess_dataset, validate_dataset  # noqa: E402


def main() -> None:
    raw_path = ROOT / "data" / "raw" / "synthetic_health_facility_data.csv"
    output_path = ROOT / "data" / "processed" / "health_facility_data_processed.csv"

    raw = pd.read_csv(raw_path)
    validation = validate_dataset(raw)
    if not validation["valid"]:
        raise ValueError(f"Raw dataset failed validation: {validation}")

    assessed = assess_dataset(raw)

    # Keep the original Power BI field names while exposing the explicit
    # baseline and hybrid-rule fields used by the current assessment.
    assessed["Source_Discrepancy"] = assessed["Source_Discrepancy_Abs"]
    assessed["Source_Discrepancy_Pct"] = assessed["Source_Discrepancy_Pct_Baseline"]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    assessed.to_csv(output_path, index=False)

    total = len(assessed)
    flagged = int(assessed["Primary_Issue"].ne("No Major Issue").sum())
    source_reviews = int(assessed["Consistency_Flag"].eq("Review Required").sum())
    timely = int(assessed["Calculated_Timeliness"].eq("On Time").sum())

    print(f"Processed records: {total:,}")
    print(f"Calculated field completeness: {assessed['Calculated_Completeness'].mean():.1%}")
    print(f"On-time reporting: {timely:,}/{total:,} ({timely / total:.1%})")
    print(f"Source reviews (20% AND 5-unit hybrid rule): {source_reviews:,}")
    print(f"Distinct records with a primary quality issue: {flagged:,} ({flagged / total:.1%})")
    print(f"Saved Power BI input: {output_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
