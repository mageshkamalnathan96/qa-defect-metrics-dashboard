"""Generate the weekly quality report, charts and metric CSVs.

    python -m qametrics.cli --defects data/jira_defects_export.csv --runs data/test_execution.csv \
        --as-of 2026-11-30 --out reports
    python -m qametrics.cli ... --fail-on red      # exit 1 if any measure is RED (quality gate for CI)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from qametrics import charts, loader, metrics, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QA defect metrics and weekly quality report")
    parser.add_argument("--defects", default="data/jira_defects_export.csv")
    parser.add_argument("--runs", default="data/test_execution.csv")
    parser.add_argument("--as-of", default=pd.Timestamp.today().strftime("%Y-%m-%d"))
    parser.add_argument("--out", default="reports")
    parser.add_argument("--fail-on", choices=["none", "red", "amber"], default="none",
                        help="exit 1 if any scorecard measure is at or below this status")
    args = parser.parse_args(argv)

    defects = loader.load_defects(args.defects)
    runs = loader.load_test_runs(args.runs)
    as_of = pd.Timestamp(args.as_of) + pd.Timedelta(hours=23, minutes=59)

    out = Path(args.out)
    charts.all_charts(defects, runs, out / "charts")
    report.write(report.build_report(defects, runs, as_of), out / "weekly_quality_report.md")

    card = metrics.scorecard(defects, runs)
    card.to_csv(out / "scorecard.csv", index=False)
    metrics.mttr_by_severity(defects).to_csv(out / "mttr_by_severity.csv", index=False)
    metrics.root_cause_pareto(defects).to_csv(out / "root_cause_pareto.csv", index=False)
    metrics.density_by_sprint(defects, runs).to_csv(out / "sprint_quality.csv", index=False)
    (out / "scorecard.json").write_text(json.dumps(card.to_dict(orient="records"), indent=2))

    print(f"Overall status: {report.overall_status(card)}")
    for r in card.itertuples():
        print(f"  {r.status:<6} {r.label}: {r.value:g} (target {r.target:g})")
    print(f"Report: {out / 'weekly_quality_report.md'}")

    failing = {"none": set(), "red": {"RED"}, "amber": {"RED", "AMBER"}}[args.fail_on]
    return 1 if card["status"].isin(failing).any() else 0


if __name__ == "__main__":
    sys.exit(main())
