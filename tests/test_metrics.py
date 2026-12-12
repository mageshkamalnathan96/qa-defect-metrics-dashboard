"""Unit tests for each QA metric, using small hand-made data with known answers."""
import pandas as pd
import pytest

from qametrics import metrics
from tests.conftest import defects_df


def test_leakage_and_dre():
    d = defects_df([{"Environment Found": "QA"}] * 7 + [{"Environment Found": "UAT"}] * 2
                   + [{"Environment Found": "PROD"}])
    assert metrics.defect_leakage(d) == 10.0
    assert metrics.defect_removal_efficiency(d) == 90.0


def test_leakage_with_no_defects_is_zero():
    assert metrics.defect_leakage(defects_df([{}]).iloc[0:0]) == 0.0


def test_reopen_rate():
    d = defects_df([{"Reopened Count": "0"}] * 3 + [{"Reopened Count": "2"}])
    assert metrics.reopen_rate(d) == 25.0


@pytest.mark.parametrize("severity,hours,within", [
    ("Critical", 47, True), ("Critical", 49, False),
    ("High", 120, True), ("High", 121, False),
    ("Low", 480, True), ("Low", 481, False),
])
def test_sla_boundaries(severity, hours, within):
    created = pd.Timestamp("2026-11-01 00:00")
    resolved = created + pd.Timedelta(hours=hours)
    d = defects_df([{"Severity": severity, "Created": f"{created:%Y-%m-%d %H:%M}",
                     "Resolved": f"{resolved:%Y-%m-%d %H:%M}"}])
    assert metrics.sla_compliance(d) == (100.0 if within else 0.0)


def test_open_defects_are_excluded_from_resolution_time():
    d = defects_df([
        {"Severity": "High", "Created": "2026-11-01 00:00", "Resolved": "2026-11-03 00:00"},
        {"Severity": "High", "Status": "Open", "Resolved": ""},
    ])
    row = metrics.mttr_by_severity(d).set_index("severity").loc["High"]
    assert row["closed"] == 1
    assert row["mean_days"] == 2.0


def test_mttr_mean_and_median():
    d = defects_df([
        {"Severity": "Medium", "Created": "2026-11-01 00:00", "Resolved": "2026-11-02 00:00"},
        {"Severity": "Medium", "Created": "2026-11-01 00:00", "Resolved": "2026-11-04 00:00"},
        {"Severity": "Medium", "Created": "2026-11-01 00:00", "Resolved": "2026-11-12 00:00"},
    ])
    row = metrics.mttr_by_severity(d).set_index("severity").loc["Medium"]
    assert (row["mean_days"], row["median_days"]) == (5.0, 3.0)


def test_pareto_order_cumulative_and_vital_few():
    d = defects_df([{"Root Cause": "Code logic"}] * 6 + [{"Root Cause": "Requirements gap"}] * 3
                   + [{"Root Cause": "Test data"}])
    p = metrics.root_cause_pareto(d)
    assert list(p["root_cause"]) == ["Code logic", "Requirements gap", "Test data"]
    assert list(p["cumulative_pct"]) == [60.0, 90.0, 100.0]
    assert list(p["vital_few"]) == [True, True, False]


def test_pareto_ignores_open_defects_without_root_cause():
    d = defects_df([{"Root Cause": "Code logic"}, {"Status": "Open", "Root Cause": "", "Resolved": ""}])
    assert metrics.root_cause_pareto(d)["count"].sum() == 1


def test_density_by_sprint(runs):
    d = defects_df([{"Sprint": "Sprint 1"}] * 10 + [{"Sprint": "Sprint 2"}] * 2)
    s = metrics.density_by_sprint(d, runs).set_index("sprint")
    assert s.loc["Sprint 1", "defects_per_story_point"] == 0.5
    assert s.loc["Sprint 2", "defects_per_100_tests"] == 5.0
    assert s.loc["Sprint 2", "execution_rate_pct"] == 80.0
    assert s.loc["Sprint 2", "pass_rate_pct"] == 90.0


def test_sprint_without_defects_shows_zero(runs):
    s = metrics.density_by_sprint(defects_df([{"Sprint": "Sprint 1"}]), runs).set_index("sprint")
    assert s.loc["Sprint 2", "defects"] == 0


def test_weekly_trend_backlog_equals_open_count():
    d = defects_df([
        {"Created": "2026-11-02 10:00", "Resolved": "2026-11-03 10:00"},
        {"Created": "2026-11-02 10:00", "Status": "Open", "Resolved": ""},
        {"Created": "2026-11-10 10:00", "Status": "Open", "Resolved": ""},
    ])
    t = metrics.weekly_trend(d)
    assert t["opened"].sum() == 3
    assert t["closed"].sum() == 1
    assert t["backlog"].iloc[-1] == 2


@pytest.mark.parametrize("age_days,bucket", [(0, "0-7"), (7, "0-7"), (8, "8-14"), (14, "8-14"),
                                             (15, "15-30"), (30, "15-30"), (31, "30+")])
def test_open_defect_age_buckets(age_days, bucket):
    as_of = pd.Timestamp("2026-11-30 12:00")
    created = as_of - pd.Timedelta(days=age_days)
    d = defects_df([{"Status": "Open", "Resolved": "", "Created": f"{created:%Y-%m-%d %H:%M}"}])
    assert metrics.open_defect_aging(d, as_of)["age_bucket"].iloc[0] == bucket


@pytest.mark.parametrize("value,expected", [(96, "GREEN"), (95, "GREEN"), (94.9, "AMBER"), (90, "AMBER"), (89.9, "RED")])
def test_rag_higher_is_better(value, expected):
    assert metrics.rag(value, {"direction": "higher_is_better", "green": 95, "amber": 90}) == expected


@pytest.mark.parametrize("value,expected", [(0, "GREEN"), (5, "GREEN"), (5.1, "AMBER"), (10, "AMBER"), (10.1, "RED")])
def test_rag_lower_is_better(value, expected):
    assert metrics.rag(value, {"direction": "lower_is_better", "green": 5, "amber": 10}) == expected


def test_missing_required_column_is_reported():
    with pytest.raises(ValueError, match="missing columns"):
        from qametrics.loader import normalise_defects
        normalise_defects(pd.DataFrame([{"Issue key": "A-1"}]))
