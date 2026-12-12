import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qametrics.loader import normalise_defects  # noqa: E402


def defects_df(rows):
    """Build a normalised defect frame from short dicts; unspecified columns get sensible defaults."""
    base = {"Issue key": "APM-1", "Summary": "s", "Status": "Closed", "Severity": "Medium",
            "Priority": "Medium", "Component/s": "Payments", "Sprint": "Sprint 1",
            "Environment Found": "QA", "Root Cause": "Code logic", "Reopened Count": "0",
            "Created": "2026-11-01 09:00", "Resolved": "2026-11-02 09:00"}
    data = []
    for i, r in enumerate(rows):
        row = {**base, "Issue key": f"APM-{i + 1}", **r}
        data.append(row)
    return normalise_defects(pd.DataFrame(data))


@pytest.fixture()
def runs():
    return pd.DataFrame([
        {"sprint": "Sprint 1", "story_points": 20, "tests_planned": 100, "tests_executed": 100,
         "passed": 96, "failed": 4, "blocked": 0},
        {"sprint": "Sprint 2", "story_points": 10, "tests_planned": 50, "tests_executed": 40,
         "passed": 36, "failed": 4, "blocked": 0},
    ])
