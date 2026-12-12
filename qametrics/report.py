"""Weekly quality report in Markdown, written for stakeholders (not only testers)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from qametrics import metrics

STATUS_ICON = {"GREEN": "🟢 GREEN", "AMBER": "🟠 AMBER", "RED": "🔴 RED"}


def overall_status(card: pd.DataFrame) -> str:
    if (card["status"] == "RED").any():
        return "RED"
    if (card["status"] == "AMBER").any():
        return "AMBER"
    return "GREEN"


def build_report(defects: pd.DataFrame, runs: pd.DataFrame, as_of: pd.Timestamp,
                 charts_rel: str = "charts", release: str = "AP Modernization R1") -> str:
    card = metrics.scorecard(defects, runs)
    mttr = metrics.mttr_by_severity(defects)
    pareto = metrics.root_cause_pareto(defects)
    aging = metrics.open_defect_aging(defects, as_of)
    open_sev = metrics.open_by_severity(defects)
    density = metrics.density_by_sprint(defects, runs)
    latest, previous = density.iloc[-1], density.iloc[-2]
    vital = pareto[pareto["vital_few"]]

    status = overall_status(card)
    lines = [
        f"# Weekly Quality Report: {release}",
        f"**Week ending {as_of:%B %d, %Y}** · Overall status: **{STATUS_ICON[status]}**",
        "",
        "## Summary",
        f"- **{len(defects)}** defects logged this release; **{int((~defects['is_closed']).sum())}** open "
        f"({open_sev['Critical']} critical, {open_sev['High']} high).",
        f"- Latest sprint ({latest['sprint']}): pass rate **{latest['pass_rate_pct']}%** "
        f"({latest['pass_rate_pct'] - previous['pass_rate_pct']:+.1f} pts vs {previous['sprint']}), "
        f"**{latest['defects_per_story_point']}** defects per story point.",
        f"- **{len(vital)} root causes** ({', '.join(vital['root_cause'])}) explain "
        f"**{vital['percent'].sum():.0f}%** of resolved defects. Prevention effort should start there.",
        f"- **{metrics.defect_leakage(defects)}%** of defects were found in production "
        f"(target ≤ {card.loc[card.metric == 'defect_leakage_pct', 'target'].iloc[0]}%).",
        "",
        "## Scorecard",
        "| Measure | Value | Target | Status |",
        "|---|---:|---:|---|",
        *[f"| {r.label} | {r.value:g} | {'≤' if 'leakage' in r.metric or 'reopen' in r.metric or 'critical' in r.metric else '≥'} {r.target:g} | {STATUS_ICON[r.status]} |"
          for r in card.itertuples()],
        "",
        "## Trend",
        f"![Defect trend]({charts_rel}/trend.png)",
        "",
        "## Resolution time vs SLA",
        "| Severity | Closed | Mean days | Median days | SLA (days) | Within SLA |",
        "|---|---:|---:|---:|---:|---:|",
        *[f"| {r.severity} | {r.closed} | {r.mean_days} | {r.median_days} | {r.sla_days} | {r.sla_compliance_pct}% |"
          for r in mttr.itertuples()],
        "",
        "## Root causes",
        f"![Root cause Pareto]({charts_rel}/root_cause_pareto.png)",
        "",
        "| Root cause | Defects | % | Cumulative % |",
        "|---|---:|---:|---:|",
        *[f"| {r.root_cause} | {r.count} | {r.percent} | {r.cumulative_pct} |" for r in pareto.itertuples()],
        "",
        "## Where defects are",
        f"![Components]({charts_rel}/components.png)",
        "",
        "## Sprint quality",
        f"![Sprint quality]({charts_rel}/sprint_quality.png)",
        "",
        "| Sprint | Defects | Per story point | Per 100 tests | Pass rate | Execution rate |",
        "|---|---:|---:|---:|---:|---:|",
        *[f"| {r.sprint} | {r.defects} | {r.defects_per_story_point} | {r.defects_per_100_tests} | "
          f"{r.pass_rate_pct}% | {r.execution_rate_pct}% |" for r in density.itertuples()],
        "",
        "## Oldest open defects",
        "| Key | Severity | Component | Status | Age (days) | Summary |",
        "|---|---|---|---|---:|---|",
        *[f"| {r.key} | {r.severity} | {r.component} | {r.status} | {r.age_days} | {r.summary} |"
          for r in aging.head(10).itertuples()],
        "",
        "## Recommended actions",
        *recommendations(card, pareto, mttr),
    ]
    return "\n".join(lines) + "\n"


def recommendations(card: pd.DataFrame, pareto: pd.DataFrame, mttr: pd.DataFrame) -> list[str]:
    status = dict(zip(card["metric"], card["status"]))
    actions = []
    if status["open_critical"] != "GREEN":
        actions.append("1. Daily triage of open critical defects until zero; confirm owners and fix dates.")
    if status["defect_leakage_pct"] != "GREEN":
        actions.append("1. Review each production defect: add the missing scenario to the regression suite.")
    if status["sla_compliance_pct"] != "GREEN":
        worst = mttr.sort_values("sla_compliance_pct").iloc[0]
        actions.append(f"1. Resolution SLA is weakest for **{worst.severity}** defects "
                       f"({worst.sla_compliance_pct}%): agree capacity for fixes in sprint planning.")
    if status["reopen_rate_pct"] != "GREEN":
        actions.append("1. Reopen rate is above target: add unit tests with each fix and retest the full scenario.")
    top = pareto.iloc[0]
    actions.append(f"1. Top root cause is **{top.root_cause}** ({top.percent}%): "
                   + {"Code logic": "add peer review checklist items and unit tests for rule boundaries.",
                      "Requirements gap": "add acceptance criteria review (3 amigos) before sprint start."}
                   .get(top.root_cause, "run a focused prevention workshop."))
    return actions or ["1. All measures on target: keep the current practices."]


def write(report_md: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report_md, encoding="utf-8")
    return path
