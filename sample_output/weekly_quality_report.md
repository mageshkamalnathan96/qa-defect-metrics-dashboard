# Weekly Quality Report: AP Modernization R1
**Week ending November 30, 2026** · Overall status: **🟠 AMBER**

## Summary
- **219** defects logged this release; **17** open (1 critical, 3 high).
- Latest sprint (Sprint 6): pass rate **94.9%** (+3.7 pts vs Sprint 5), **1.06** defects per story point.
- **4 root causes** (Code logic, Requirements gap, Data issue, Environment) explain **81%** of resolved defects. Prevention effort should start there.
- **5.9%** of defects were found in production (target ≤ 5%).

## Scorecard
| Measure | Value | Target | Status |
|---|---:|---:|---|
| Defect leakage to production (%) | 5.9 | ≤ 5 | 🟠 AMBER |
| Defect removal efficiency (%) | 94.1 | ≥ 95 | 🟠 AMBER |
| Reopen rate (%) | 8.2 | ≤ 5 | 🟠 AMBER |
| Resolution SLA compliance (%) | 80.7 | ≥ 90 | 🟠 AMBER |
| Open critical defects | 1 | ≤ 0 | 🟠 AMBER |
| Latest sprint test pass rate (%) | 94.9 | ≥ 95 | 🟠 AMBER |

## Trend
![Defect trend](charts/trend.png)

## Resolution time vs SLA
| Severity | Closed | Mean days | Median days | SLA (days) | Within SLA |
|---|---:|---:|---:|---:|---:|
| Critical | 17 | 1.5 | 1.4 | 2 | 70.6% |
| High | 46 | 3.7 | 3.6 | 5 | 76.1% |
| Medium | 92 | 7.1 | 7.3 | 10 | 82.6% |
| Low | 47 | 12.5 | 12.8 | 20 | 85.1% |

## Root causes
![Root cause Pareto](charts/root_cause_pareto.png)

| Root cause | Defects | % | Cumulative % |
|---|---:|---:|---:|
| Code logic | 65 | 32.2 | 32.2 |
| Requirements gap | 51 | 25.2 | 57.4 |
| Data issue | 29 | 14.4 | 71.8 |
| Environment | 19 | 9.4 | 81.2 |
| Integration | 17 | 8.4 | 89.6 |
| Configuration | 15 | 7.4 | 97.0 |
| Test data | 6 | 3.0 | 100.0 |

## Where defects are
![Components](charts/components.png)

## Sprint quality
![Sprint quality](charts/sprint_quality.png)

| Sprint | Defects | Per story point | Per 100 tests | Pass rate | Execution rate |
|---|---:|---:|---:|---:|---:|
| Sprint 1 | 44 | 1.29 | 36.7 | 85.8% | 100.0% |
| Sprint 2 | 43 | 1.13 | 27.9 | 87.0% | 96.2% |
| Sprint 3 | 38 | 0.93 | 18.8 | 87.6% | 96.2% |
| Sprint 4 | 30 | 0.83 | 12.0 | 91.6% | 100.0% |
| Sprint 5 | 29 | 0.72 | 10.2 | 91.2% | 97.9% |
| Sprint 6 | 35 | 1.06 | 11.1 | 94.9% | 98.4% |

## Oldest open defects
| Key | Severity | Component | Status | Age (days) | Summary |
|---|---|---|---|---:|---|
| APM-285 | High | Vendor Master | In Progress | 20 | Bank change not audited |
| APM-305 | Medium | Payments | Open | 20 | EFT file has wrong value date |
| APM-291 | Low | Invoice Capture | Ready for Retest | 19 | Upload fails for files over 5 MB |
| APM-301 | High | Payments | In Progress | 19 | Payment run includes held invoice |
| APM-292 | Medium | Three-Way Match | Open | 19 | Price tolerance not applied to negative variance |
| APM-319 | Low | Payments | In Progress | 18 | Duplicate payment not blocked |
| APM-309 | Low | Three-Way Match | Open | 17 | Match fails when PO line has trailing spaces |
| APM-310 | Medium | Invoice Capture | In Progress | 17 | Upload fails for files over 5 MB |
| APM-306 | High | ERP Integration | Ready for Retest | 15 | GL posting fails for tax line |
| APM-303 | Low | Invoice Capture | Ready for Retest | 13 | Vendor ID not populated from PDF |

## Recommended actions
1. Daily triage of open critical defects until zero; confirm owners and fix dates.
1. Review each production defect: add the missing scenario to the regression suite.
1. Resolution SLA is weakest for **Critical** defects (70.6%): agree capacity for fixes in sprint planning.
1. Reopen rate is above target: add unit tests with each fix and retest the full scenario.
1. Top root cause is **Code logic** (32.2%): add peer review checklist items and unit tests for rule boundaries.
