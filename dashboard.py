"""Interactive QA metrics dashboard.

    streamlit run dashboard.py
"""
from __future__ import annotations

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from qametrics import loader, metrics, report

ROOT = Path(__file__).resolve().parent
STATUS_COLOUR = {"GREEN": "🟢", "AMBER": "🟠", "RED": "🔴"}
SEVERITY_COLOURS = alt.Scale(domain=loader.SEVERITY_ORDER, range=["#b42318", "#e07a2e", "#4a90c2", "#9aa5b1"])

st.set_page_config(page_title="QA Defect Metrics", page_icon="🧪", layout="wide")
st.title("QA Defect Metrics: AP Modernization R1")
st.caption("Fictional demo data. Upload your own Jira CSV export in the sidebar.")


@st.cache_data
def load(defects_file, runs_file):
    return loader.load_defects(defects_file), loader.load_test_runs(runs_file)


with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Jira defect export (CSV)", type="csv")
    defects_all, runs = load(uploaded or ROOT / "data" / "jira_defects_export.csv",
                             ROOT / "data" / "test_execution.csv")
    st.header("Filters")
    sprints = st.multiselect("Sprint", sorted(defects_all["sprint"].dropna().unique()))
    components = st.multiselect("Component", sorted(defects_all["component"].dropna().unique()))
    severities = st.multiselect("Severity", loader.SEVERITY_ORDER)
    as_of = st.date_input("As of", value=pd.Timestamp("2026-11-30"))

defects = defects_all
if sprints:
    defects = defects[defects["sprint"].isin(sprints)]
if components:
    defects = defects[defects["component"].isin(components)]
if severities:
    defects = defects[defects["severity"].astype(str).isin(severities)]

if defects.empty:
    st.warning("No defects match the filters.")
    st.stop()

card = metrics.scorecard(defects, runs)
st.subheader(f"Overall status: {STATUS_COLOUR[report.overall_status(card)]} {report.overall_status(card)}")

for start in (0, 3):
    cols = st.columns(3)
    for col, row in zip(cols, card.iloc[start:start + 3].itertuples()):
        col.metric(f"{STATUS_COLOUR[row.status]} {row.label}", f"{row.value:g}", help=f"Target: {row.target:g}",
                   border=True)

left, right = st.columns(2)
with left:
    st.markdown("#### Opened vs closed per week")
    trend = metrics.weekly_trend(defects).melt(id_vars="week_ending", value_vars=["opened", "closed"],
                                               var_name="type", value_name="defects")
    st.altair_chart(alt.Chart(trend).mark_bar().encode(
        x=alt.X("yearmonthdate(week_ending):O", title="Week ending"),
        xOffset="type:N",
        y=alt.Y("defects:Q", title="Defects"),
        color=alt.Color("type:N", scale=alt.Scale(domain=["opened", "closed"], range=["#e07a2e", "#4a90c2"]),
                        title=None),
        tooltip=["week_ending:T", "type:N", "defects:Q"]), use_container_width=True)

    st.markdown("#### Defects by component and severity")
    comp = defects.groupby(["component", "severity"], observed=False).size().reset_index(name="defects")
    comp["severity"] = comp["severity"].astype(str)
    st.altair_chart(alt.Chart(comp).mark_bar().encode(
        y=alt.Y("component:N", sort="-x", title=None),
        x=alt.X("sum(defects):Q", title="Defects"),
        color=alt.Color("severity:N", scale=SEVERITY_COLOURS, sort=loader.SEVERITY_ORDER),
        order=alt.Order("severity_rank:Q"),
        tooltip=["component", "severity", "defects"]).transform_calculate(
            severity_rank="indexof(" + str(loader.SEVERITY_ORDER) + ", datum.severity)"),
        use_container_width=True)
with right:
    st.markdown("#### Root cause Pareto")
    pareto = metrics.root_cause_pareto(defects)
    base = alt.Chart(pareto).encode(x=alt.X("root_cause:N", sort=list(pareto["root_cause"]), title=None))
    bars = base.mark_bar().encode(
        y=alt.Y("count:Q", title="Defects"),
        color=alt.condition("datum.vital_few", alt.value("#1f3a5f"), alt.value("#9aa5b1")))
    line = base.mark_line(point=alt.OverlayMarkDef(color="#e07a2e"), color="#e07a2e").encode(
        y=alt.Y("cumulative_pct:Q", title="Cumulative %", scale=alt.Scale(domain=[0, 100])))
    st.altair_chart(alt.layer(bars, line).resolve_scale(y="independent"), use_container_width=True)
    st.dataframe(pareto, hide_index=True, use_container_width=True)

st.markdown("#### Resolution time vs SLA")
st.dataframe(metrics.mttr_by_severity(defects), hide_index=True, use_container_width=True)

st.markdown("#### Sprint quality")
st.dataframe(metrics.density_by_sprint(defects_all, runs), hide_index=True, use_container_width=True)

st.markdown("#### Open defects (oldest first)")
aging = metrics.open_defect_aging(defects, pd.Timestamp(as_of) + pd.Timedelta(hours=23))
st.dataframe(aging[["key", "severity", "component", "status", "age_days", "age_bucket", "summary"]],
             hide_index=True, use_container_width=True)

st.download_button("Download weekly report (Markdown)",
                   report.build_report(defects, runs, pd.Timestamp(as_of)),
                   file_name="weekly_quality_report.md")
