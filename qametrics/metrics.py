"""QA metric calculations. Every function takes DataFrames and returns plain numbers or DataFrames,
so each one can be unit tested with a few hand-made rows."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from qametrics.loader import SEVERITY_ORDER

# Resolution SLA in days, by severity
SLA_DAYS = {"Critical": 2, "High": 5, "Medium": 10, "Low": 20}
PRE_PROD = {"QA", "UAT"}
THRESHOLDS_FILE = Path(__file__).with_name("thresholds.json")


def _pct(numerator: float, denominator: float) -> float:
    return round(100.0 * numerator / denominator, 1) if denominator else 0.0


def defect_leakage(defects: pd.DataFrame) -> float:
    """% of defects found in production (escaped testing). Lower is better."""
    return _pct((defects["environment"] == "PROD").sum(), len(defects))


def defect_removal_efficiency(defects: pd.DataFrame) -> float:
    """DRE = defects found before production / all defects. Higher is better."""
    return _pct(defects["environment"].isin(PRE_PROD).sum(), len(defects))


def reopen_rate(defects: pd.DataFrame) -> float:
    """% of defects reopened at least once (fix did not work first time)."""
    return _pct((defects["reopened"] > 0).sum(), len(defects))


def closed_with_resolution(defects: pd.DataFrame) -> pd.DataFrame:
    """Closed defects with resolution time in days and whether the severity SLA was met."""
    closed = defects[defects["is_closed"] & defects["resolved"].notna()].copy()
    closed["days"] = (closed["resolved"] - closed["created"]).dt.total_seconds() / 86400
    closed["sla_days"] = closed["severity"].astype(str).map(SLA_DAYS)
    closed["within_sla"] = closed["days"] <= closed["sla_days"]
    return closed


def mttr_by_severity(defects: pd.DataFrame) -> pd.DataFrame:
    """Mean and median time to resolve (days) and SLA compliance per severity."""
    closed = closed_with_resolution(defects)
    rows = []
    for sev in SEVERITY_ORDER:
        group = closed[closed["severity"] == sev]
        rows.append({
            "severity": sev,
            "closed": int(len(group)),
            "mean_days": round(group["days"].mean(), 1) if len(group) else 0.0,
            "median_days": round(group["days"].median(), 1) if len(group) else 0.0,
            "sla_days": SLA_DAYS[sev],
            "sla_compliance_pct": _pct(group["within_sla"].sum(), len(group)),
        })
    return pd.DataFrame(rows)


def sla_compliance(defects: pd.DataFrame) -> float:
    closed = closed_with_resolution(defects)
    return _pct(closed["within_sla"].sum(), len(closed))


def open_defect_aging(defects: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    open_ = defects[~defects["is_closed"]].copy()
    open_["age_days"] = (as_of - open_["created"]).dt.days
    open_["age_bucket"] = pd.cut(open_["age_days"], bins=[-1, 7, 14, 30, 10_000],
                                 labels=["0-7", "8-14", "15-30", "30+"])
    return open_.sort_values("age_days", ascending=False)


def open_by_severity(defects: pd.DataFrame) -> dict:
    open_ = defects[~defects["is_closed"]]
    return {sev: int((open_["severity"] == sev).sum()) for sev in SEVERITY_ORDER}


def root_cause_pareto(defects: pd.DataFrame) -> pd.DataFrame:
    """Root causes sorted by count with cumulative %, and a flag for the 'vital few' (first 80%)."""
    rc = defects["root_cause"].dropna()
    table = rc.value_counts().rename_axis("root_cause").reset_index(name="count")
    table["percent"] = (table["count"] / table["count"].sum() * 100).round(1)
    table["cumulative_pct"] = (table["count"].cumsum() / table["count"].sum() * 100).round(1)
    previous = table["cumulative_pct"].shift(fill_value=0)
    table["vital_few"] = previous < 80
    return table


def density_by_sprint(defects: pd.DataFrame, runs: pd.DataFrame) -> pd.DataFrame:
    """Defects per story point and per 100 executed tests, plus pass and execution rate, per sprint."""
    counts = defects.groupby("sprint").size().rename("defects")
    out = runs.set_index("sprint").join(counts).fillna({"defects": 0}).reset_index()
    out["defects"] = out["defects"].astype(int)
    out["defects_per_story_point"] = (out["defects"] / out["story_points"]).round(2)
    out["defects_per_100_tests"] = (out["defects"] / out["tests_executed"] * 100).round(1)
    out["pass_rate_pct"] = (out["passed"] / out["tests_executed"] * 100).round(1)
    out["execution_rate_pct"] = (out["tests_executed"] / out["tests_planned"] * 100).round(1)
    return out


def weekly_trend(defects: pd.DataFrame) -> pd.DataFrame:
    """Defects opened and closed per week, and the open backlog at the end of each week."""
    opened = defects.set_index("created").resample("W-SUN").size().rename("opened")
    closed = defects.dropna(subset=["resolved"]).set_index("resolved").resample("W-SUN").size().rename("closed")
    trend = pd.concat([opened, closed], axis=1).fillna(0).astype(int)
    trend["backlog"] = (trend["opened"] - trend["closed"]).cumsum()
    trend.index.name = "week_ending"
    return trend.reset_index()


def load_thresholds(path: Path = THRESHOLDS_FILE) -> dict:
    return json.loads(Path(path).read_text())


def rag(value: float, rule: dict) -> str:
    """Return GREEN, AMBER or RED. rule = {"direction": "higher_is_better"|"lower_is_better", "green": x, "amber": y}"""
    if rule["direction"] == "higher_is_better":
        return "GREEN" if value >= rule["green"] else "AMBER" if value >= rule["amber"] else "RED"
    return "GREEN" if value <= rule["green"] else "AMBER" if value <= rule["amber"] else "RED"


def scorecard(defects: pd.DataFrame, runs: pd.DataFrame, thresholds: dict | None = None) -> pd.DataFrame:
    thresholds = thresholds or load_thresholds()
    latest = density_by_sprint(defects, runs).iloc[-1]
    values = {
        "defect_leakage_pct": defect_leakage(defects),
        "defect_removal_efficiency_pct": defect_removal_efficiency(defects),
        "reopen_rate_pct": reopen_rate(defects),
        "sla_compliance_pct": sla_compliance(defects),
        "open_critical": open_by_severity(defects)["Critical"],
        "latest_pass_rate_pct": float(latest["pass_rate_pct"]),
    }
    rows = []
    for metric, value in values.items():
        rule = thresholds[metric]
        rows.append({"metric": metric, "label": rule["label"], "value": value,
                     "target": rule["green"], "status": rag(value, rule)})
    return pd.DataFrame(rows)
