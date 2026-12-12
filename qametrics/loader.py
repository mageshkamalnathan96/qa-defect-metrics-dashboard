"""Load a Jira defect export (CSV) and test execution data into clean DataFrames."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

# Jira export column -> internal name. Extra columns are ignored.
JIRA_COLUMNS = {
    "Issue key": "key",
    "Summary": "summary",
    "Status": "status",
    "Severity": "severity",
    "Priority": "priority",
    "Component/s": "component",
    "Sprint": "sprint",
    "Environment Found": "environment",
    "Root Cause": "root_cause",
    "Reopened Count": "reopened",
    "Created": "created",
    "Resolved": "resolved",
}
REQUIRED = ["key", "status", "severity", "component", "created"]
CLOSED_STATUSES = {"Closed", "Done", "Resolved"}
SEVERITY_ORDER = ["Critical", "High", "Medium", "Low"]


def normalise_defects(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns=JIRA_COLUMNS)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Defect export is missing columns: {missing}")
    for col in JIRA_COLUMNS.values():
        if col not in df.columns:
            df[col] = None
    df = df[list(JIRA_COLUMNS.values())].copy()
    df["created"] = pd.to_datetime(df["created"], errors="coerce")
    df["resolved"] = pd.to_datetime(df["resolved"], errors="coerce")
    df["reopened"] = pd.to_numeric(df["reopened"], errors="coerce").fillna(0).astype(int)
    df["environment"] = df["environment"].fillna("QA").str.upper()
    df["root_cause"] = df["root_cause"].replace("", pd.NA)
    df["is_closed"] = df["status"].isin(CLOSED_STATUSES)
    df["severity"] = pd.Categorical(df["severity"], categories=SEVERITY_ORDER, ordered=True)
    return df


def load_defects(path: str | Path) -> pd.DataFrame:
    return normalise_defects(pd.read_csv(path, dtype=str, keep_default_na=False))


def load_test_runs(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df
