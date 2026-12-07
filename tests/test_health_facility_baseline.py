import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from reporting import assess_dataset


def test_committed_960_row_baseline_reproduces_documented_metrics():
    raw = pd.read_csv(ROOT / "data" / "raw" / "synthetic_health_facility_data.csv")
    assessed = assess_dataset(raw)

    assert len(assessed) == 960
    assert round(assessed["Calculated_Completeness"].mean() * 100, 2) == 99.51
    assert assessed["Calculated_Timeliness"].eq("On Time").sum() == 776
    assert assessed["Calculated_Timeliness"].eq("Late").sum() == 184
    assert assessed["Reported_Value_Missing"].sum() == 28
    assert assessed["Consistency_Flag"].eq("Consistent").sum() == 896
    assert assessed["Consistency_Flag"].eq("Review Required").sum() == 64
    assert assessed["Outlier_Flag"].sum() == 14
    assert assessed["Primary_Issue"].ne("No Major Issue").sum() == 271
