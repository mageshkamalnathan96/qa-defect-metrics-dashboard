"""Integration tests: generated release data, report, CLI quality gate, Jira mapping and the dashboard."""
import json
from pathlib import Path

import pandas as pd
import pytest

from data.generate_data import generate
from qametrics import cli, jira_client, loader, metrics, report

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    folder = tmp_path_factory.mktemp("data")
    generate(folder)
    return folder


@pytest.fixture(scope="module")
def loaded(dataset):
    return (loader.load_defects(dataset / "jira_defects_export.csv"),
            loader.load_test_runs(dataset / "test_execution.csv"))


def test_generated_data_is_consistent(loaded):
    defects, runs = loaded
    assert defects["key"].is_unique
    assert set(defects["sprint"]) <= set(runs["sprint"])
    closed = defects[defects["is_closed"]]
    assert closed["resolved"].notna().all()
    assert (closed["resolved"] >= closed["created"]).all()
    assert defects.loc[~defects["is_closed"], "resolved"].isna().all()


def test_scorecard_has_every_threshold(loaded):
    card = metrics.scorecard(*loaded)
    assert set(card["metric"]) == set(metrics.load_thresholds())
    assert set(card["status"]) <= {"GREEN", "AMBER", "RED"}


def test_dre_and_leakage_add_up_to_100(loaded):
    defects, _ = loaded
    assert metrics.defect_leakage(defects) + metrics.defect_removal_efficiency(defects) == pytest.approx(100, abs=0.1)


def test_report_contains_key_sections(loaded):
    md = report.build_report(*loaded, as_of=pd.Timestamp("2026-11-30"))
    for heading in ["## Scorecard", "## Resolution time vs SLA", "## Root causes", "## Sprint quality",
                    "## Oldest open defects", "## Recommended actions"]:
        assert heading in md


def test_cli_writes_outputs_and_quality_gate(dataset, tmp_path):
    args = ["--defects", str(dataset / "jira_defects_export.csv"), "--runs", str(dataset / "test_execution.csv"),
            "--as-of", "2026-11-30", "--out", str(tmp_path)]
    assert cli.main(args) == 0
    assert cli.main(args + ["--fail-on", "amber"]) == 1  # sample release is AMBER
    for name in ["weekly_quality_report.md", "scorecard.csv", "scorecard.json", "charts/trend.png",
                 "charts/root_cause_pareto.png", "charts/components.png", "charts/sprint_quality.png"]:
        assert (tmp_path / name).exists(), name
    assert len(json.loads((tmp_path / "scorecard.json").read_text())) == 6


def test_jira_issue_mapping():
    issue = {"key": "APM-9", "fields": {
        "summary": "Payment run includes held invoice",
        "status": {"name": "Done"}, "priority": {"name": "High"},
        "components": [{"name": "Payments"}],
        "customfield_10050": {"value": "Critical"},
        "customfield_10051": {"value": "Code logic"},
        "customfield_10052": {"value": "UAT"},
        "customfield_10020": [{"name": "Sprint 5"}, {"name": "Sprint 6"}],
        "created": "2026-11-02T10:15:00.000-0500", "resolutiondate": "2026-11-03T09:00:00.000-0500"}}
    fields = {"severity": "customfield_10050", "root_cause": "customfield_10051",
              "environment": "customfield_10052", "sprint": "customfield_10020"}
    row = jira_client.issue_to_row(issue, fields)
    df = loader.normalise_defects(pd.DataFrame([row]))
    r = df.iloc[0]
    assert (r.key, r.status, r.severity, r.component, r.sprint, r.environment, r.root_cause) == \
        ("APM-9", "Done", "Critical", "Payments", "Sprint 6", "UAT", "Code logic")
    assert r.is_closed and r.created == pd.Timestamp("2026-11-02 10:15")


def test_dashboard_renders_without_errors():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "dashboard.py"), default_timeout=60).run()
    assert not at.exception
    assert "Overall status" in at.subheader[0].value
    assert len(at.metric) == 6
