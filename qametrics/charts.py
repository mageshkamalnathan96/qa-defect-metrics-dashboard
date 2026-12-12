"""Static charts (PNG) for the weekly quality report and the README."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from qametrics import metrics  # noqa: E402
from qametrics.loader import SEVERITY_ORDER  # noqa: E402

NAVY, BLUE, ORANGE, GREY = "#1f3a5f", "#4a90c2", "#e07a2e", "#9aa5b1"
SEVERITY_COLOURS = {"Critical": "#b42318", "High": "#e07a2e", "Medium": "#4a90c2", "Low": "#9aa5b1"}


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#1d2433")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)


def trend_chart(defects: pd.DataFrame, path: Path) -> Path:
    t = metrics.weekly_trend(defects)
    fig, ax = plt.subplots(figsize=(9, 4))
    x = range(len(t))
    ax.bar([i - 0.2 for i in x], t["opened"], width=0.4, color=ORANGE, label="Opened")
    ax.bar([i + 0.2 for i in x], t["closed"], width=0.4, color=BLUE, label="Closed")
    ax.plot(list(x), t["backlog"], color=NAVY, marker="o", linewidth=2, label="Open backlog")
    ax.set_xticks(list(x), t["week_ending"].dt.strftime("%b %d"), rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Defects")
    ax.set_ylim(0, max(t[["opened", "closed", "backlog"]].max()) * 1.3)  # headroom for the legend
    ax.legend(frameon=False, ncol=3, loc="upper left")
    _style(ax, "Defects opened vs closed per week")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def pareto_chart(defects: pd.DataFrame, path: Path) -> Path:
    p = metrics.root_cause_pareto(defects)
    fig, ax = plt.subplots(figsize=(9, 4))
    colours = [NAVY if v else GREY for v in p["vital_few"]]
    ax.bar(p["root_cause"], p["count"], color=colours)
    ax.set_ylabel("Defects")
    ax2 = ax.twinx()
    ax2.plot(p["root_cause"], p["cumulative_pct"], color=ORANGE, marker="o", linewidth=2)
    ax2.axhline(80, color=ORANGE, linestyle="--", alpha=0.5)
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("Cumulative %")
    ax2.spines[["top"]].set_visible(False)
    ax.tick_params(axis="x", labelsize=8)
    _style(ax, "Root cause Pareto (dark bars = causes behind ~80% of defects)")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def component_chart(defects: pd.DataFrame, path: Path) -> Path:
    table = (defects.groupby(["component", "severity"], observed=False).size().unstack(fill_value=0)
             .reindex(columns=SEVERITY_ORDER, fill_value=0))
    table = table.loc[table.sum(axis=1).sort_values().index]
    fig, ax = plt.subplots(figsize=(9, 4))
    left = pd.Series(0, index=table.index)
    for sev in SEVERITY_ORDER:
        ax.barh(table.index, table[sev], left=left, color=SEVERITY_COLOURS[sev], label=sev)
        left += table[sev]
    ax.legend(frameon=False, ncol=4, loc="lower right", fontsize=8)
    ax.set_xlabel("Defects")
    _style(ax, "Defects by component and severity")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def sprint_quality_chart(defects: pd.DataFrame, runs: pd.DataFrame, path: Path) -> Path:
    d = metrics.density_by_sprint(defects, runs)
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(d["sprint"], d["defects_per_story_point"], color=BLUE, label="Defects per story point")
    ax.set_ylabel("Defects per story point")
    ax2 = ax.twinx()
    ax2.plot(d["sprint"], d["pass_rate_pct"], color=NAVY, marker="o", linewidth=2, label="Test pass rate %")
    ax2.axhline(95, color=NAVY, linestyle="--", alpha=0.4)
    ax2.set_ylim(70, 100)
    ax2.set_ylabel("Pass rate %")
    ax2.spines[["top"]].set_visible(False)
    lines = ax.get_legend_handles_labels()
    lines2 = ax2.get_legend_handles_labels()
    ax.legend(lines[0] + lines2[0], lines[1] + lines2[1], frameon=False, loc="upper right", fontsize=8)
    _style(ax, "Defect density and test pass rate by sprint")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def all_charts(defects: pd.DataFrame, runs: pd.DataFrame, out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    return {
        "trend": trend_chart(defects, out_dir / "trend.png"),
        "pareto": pareto_chart(defects, out_dir / "root_cause_pareto.png"),
        "components": component_chart(defects, out_dir / "components.png"),
        "sprints": sprint_quality_chart(defects, runs, out_dir / "sprint_quality.png"),
    }
