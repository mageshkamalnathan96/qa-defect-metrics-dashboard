# QA Defect Metrics Dashboard & Weekly Quality Report

![CI](https://github.com/YOUR-GITHUB-USERNAME/qa-defect-metrics-dashboard/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-blue) ![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-FF4B4B)
![Jira](https://img.shields.io/badge/data-Jira-0052CC) ![pytest](https://img.shields.io/badge/tests-41%20passing-brightgreen)

Turns a **Jira defect export** (or a live Jira query) and sprint test results into the quality metrics a QA
lead reports every week: defect leakage, defect removal efficiency, resolution time against SLA, reopen
rate, defect density, root-cause Pareto and test pass rate. Each measure gets a **RAG status**, and the
weekly report recommends actions.

> Portfolio project. "AP Modernization R1" and all defects are fictional (`data/generate_data.py`).

![Dashboard](docs/screenshots/dashboard.png)

## What you get
| Output | Description |
|---|---|
| **Interactive dashboard** (`streamlit run dashboard.py`) | Scorecard, trend, Pareto, component/severity view, SLA table, open defect aging; filter by sprint, component, severity; upload your own Jira CSV |
| **Weekly quality report** ([sample](sample_output/weekly_quality_report.md)) | Stakeholder-ready Markdown with summary, scorecard, charts, oldest open defects and recommended actions |
| **Charts** | [Trend](sample_output/charts/trend.png), [root cause Pareto](sample_output/charts/root_cause_pareto.png), [components](sample_output/charts/components.png), [sprint quality](sample_output/charts/sprint_quality.png) |
| **Quality gate** | `--fail-on red` makes CI fail when any measure is RED |

## Metrics and targets
| Metric | How it's calculated | Target | Sample release |
|---|---|---|---|
| Defect leakage | production defects ÷ all defects | ≤ 5% | 🟠 5.9% |
| Defect removal efficiency | defects found in QA + UAT ÷ all defects | ≥ 95% | 🟠 94.1% |
| Reopen rate | defects reopened at least once ÷ all defects | ≤ 5% | 🟠 8.2% |
| Resolution SLA compliance | closed within SLA (Critical 2d, High 5d, Medium 10d, Low 20d) ÷ closed | ≥ 90% | 🟠 80.7% |
| Open critical defects | count | 0 | 🟠 1 |
| Latest sprint pass rate | passed ÷ executed tests | ≥ 95% | 🟠 94.9% |

Also calculated: mean and median time to resolve by severity, defects per story point and per 100 tests,
execution rate, weekly opened/closed/backlog, open defect age buckets (0-7, 8-14, 15-30, 30+ days).

![Root cause Pareto](sample_output/charts/root_cause_pareto.png)

## Run it
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m data.generate_data                          # sample Jira export + test runs
streamlit run dashboard.py                            # http://localhost:8501
python -m qametrics.cli --as-of 2026-11-30 --out reports
pytest
```

### Use real Jira data
**Option 1, CSV:** in Jira, filter your bugs → Export → CSV (all fields), then upload the file in the
dashboard sidebar or pass it with `--defects`. Column names are mapped in `qametrics/loader.py`.

**Option 2, Jira REST API:** set `JIRA_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN` (and your custom field IDs,
see `qametrics/jira_client.py`), then:
```python
from qametrics.jira_client import fetch_defects
fetch_defects("project = APM AND issuetype = Bug").to_csv("data/jira_defects_export.csv", index=False)
```
Credentials are read from environment variables and never stored in the repository.

## Tests (41)
| Area | Examples |
|---|---|
| Metric formulas | leakage + DRE, reopen rate, mean vs median resolution time, density, execution and pass rate |
| Boundary values | SLA at exactly 48h vs 49h (Critical), 120h vs 121h (High); age buckets 7/8, 14/15, 30/31; RAG at 95/94.9, 5/5.1 |
| Pareto | sort order, cumulative %, "vital few" flag, open defects without a root cause excluded |
| Data checks | unique keys, resolved after created, open defects have no resolved date, missing columns rejected |
| Jira mapping | custom fields, components, last sprint, timestamps from the REST API format |
| CLI and dashboard | all outputs written, quality gate exit codes, Streamlit app renders without errors (`AppTest`) |

## CI/CD
- **Jenkinsfile:** runs every Monday; optional Jira pull (credentials from the Jenkins store); tests, then
  builds and archives the report; `FAIL_ON` parameter for the quality gate.
- **GitHub Actions:** tests and report on every push.

## Project structure
```
qametrics/      loader (Jira CSV mapping), metrics, charts, weekly report, Jira REST client, CLI, thresholds.json
dashboard.py    Streamlit dashboard
data/           sample data generator, Jira export and test execution CSVs
tests/          unit, boundary and integration tests
sample_output/  example weekly report and charts
docs/           defect management process (lifecycle, severity/SLA, root causes, metric definitions)
```

## Author
**Magesh Kamalanathan** · ISTQB Certified Tester · Certified Scrum Master · Mississauga, ON
