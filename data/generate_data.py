"""Generate a fictional Jira defect export and sprint test-execution data.

Release: "AP Modernization R1" (fictional), 6 two-week sprints, Sep to Nov 2026.

    python -m data.generate_data
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent

SPRINTS = [
    ("Sprint 1", datetime(2026, 9, 1), 34, 120),
    ("Sprint 2", datetime(2026, 9, 15), 38, 160),
    ("Sprint 3", datetime(2026, 9, 29), 41, 210),
    ("Sprint 4", datetime(2026, 10, 13), 36, 250),
    ("Sprint 5", datetime(2026, 10, 27), 40, 290),
    ("Sprint 6", datetime(2026, 11, 10), 33, 320),
]  # name, start, story points delivered, regression test cases

COMPONENTS = ["Invoice Capture", "Three-Way Match", "Approvals", "Payments", "Vendor Master",
              "Reporting", "ERP Integration"]
COMPONENT_WEIGHTS = [22, 20, 14, 16, 8, 8, 12]
ROOT_CAUSES = ["Code logic", "Requirements gap", "Data issue", "Configuration", "Integration",
               "Environment", "Test data"]
ROOT_CAUSE_WEIGHTS = [34, 22, 14, 10, 9, 6, 5]
SEVERITIES = ["Critical", "High", "Medium", "Low"]
SEVERITY_WEIGHTS = [6, 22, 45, 27]
FIX_DAYS = {"Critical": (0.3, 2.4), "High": (0.5, 5.8), "Medium": (1, 11.5), "Low": (2, 23)}

SUMMARIES = {
    "Invoice Capture": ["Invoice date read in wrong format", "Line items missing on multi-page PDF",
                        "Upload fails for files over 5 MB", "Vendor ID not populated from PDF"],
    "Three-Way Match": ["Price tolerance not applied to negative variance", "Partial receipt not considered",
                        "Match fails when PO line has trailing spaces", "Quantity check ignores earlier invoices"],
    "Approvals": ["Approval routed to wrong level at limit", "Approver can approve own invoice",
                  "Delegation not respected during absence", "Approval email has broken link"],
    "Payments": ["Payment run includes held invoice", "Remittance shows wrong total",
                 "Duplicate payment not blocked", "EFT file has wrong value date"],
    "Vendor Master": ["Inactive vendor selectable on invoice", "Bank change not audited",
                      "Search by tax ID returns no results"],
    "Reporting": ["Aging report bucket off by one day", "Export to Excel drops currency column",
                  "Dashboard total differs from detail"],
    "ERP Integration": ["GL posting fails for tax line", "Timeout when syncing vendors",
                        "Cost centre mapping missing for new entity"],
}


def generate(out_dir: Path = OUT, seed: int = 11, as_of: datetime = datetime(2026, 11, 30, 17, 0)) -> None:
    rng = random.Random(seed)
    rows = []
    key = 100
    for s_idx, (sprint, start, _sp, _tc) in enumerate(SPRINTS):
        n = rng.randint(30, 48) - s_idx * 2  # quality improves over the release
        for _ in range(n):
            key += 1
            component = rng.choices(COMPONENTS, COMPONENT_WEIGHTS)[0]
            severity = rng.choices(SEVERITIES, SEVERITY_WEIGHTS)[0]
            env = rng.choices(["QA", "UAT", "PROD"], [72, 21, 7])[0]
            created = start + timedelta(days=rng.uniform(0, 13.5))
            lo, hi = FIX_DAYS[severity]
            fix = timedelta(days=rng.uniform(lo, hi) * (1.6 if rng.random() < 0.12 else 1.0))
            resolved = created + fix
            reopened = rng.choices([0, 1, 2], [91, 7, 2])[0]
            if reopened:
                resolved += timedelta(days=rng.uniform(1, 5) * reopened)
            if resolved > as_of or (s_idx == 5 and rng.random() < 0.35):
                status, resolved_at = rng.choice(["Open", "In Progress", "Ready for Retest"]), None
            else:
                status, resolved_at = rng.choice(["Closed", "Closed", "Closed", "Done"]), resolved
            rows.append({
                "Issue key": f"APM-{key}",
                "Issue Type": "Bug",
                "Summary": rng.choice(SUMMARIES[component]),
                "Status": status,
                "Severity": severity,
                "Priority": {"Critical": "Highest", "High": "High", "Medium": "Medium", "Low": "Low"}[severity],
                "Component/s": component,
                "Sprint": sprint,
                "Environment Found": env,
                "Root Cause": rng.choices(ROOT_CAUSES, ROOT_CAUSE_WEIGHTS)[0] if resolved_at else "",
                "Reopened Count": reopened,
                "Created": created.strftime("%Y-%m-%d %H:%M"),
                "Resolved": resolved_at.strftime("%Y-%m-%d %H:%M") if resolved_at else "",
            })
    pd.DataFrame(rows).to_csv(out_dir / "jira_defects_export.csv", index=False)

    runs = []
    for sprint, start, sp, cases in SPRINTS:
        executed = cases - rng.randint(0, max(1, cases // 25))
        failed = int(executed * rng.uniform(0.11, 0.18) * (1 - SPRINTS.index((sprint, start, sp, cases)) * 0.13))
        blocked = rng.randint(0, 4)
        runs.append({"Sprint": sprint, "Sprint Start": start.date().isoformat(), "Story Points": sp,
                     "Tests Planned": cases, "Tests Executed": executed,
                     "Passed": executed - failed - blocked, "Failed": failed, "Blocked": blocked})
    pd.DataFrame(runs).to_csv(out_dir / "test_execution.csv", index=False)


if __name__ == "__main__":
    generate()
    print("Wrote data/jira_defects_export.csv and data/test_execution.csv")
