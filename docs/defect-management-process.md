# Defect Management Process

How defects are logged, triaged, fixed and measured on the (fictional) AP Modernization project.

## 1. Lifecycle
```mermaid
stateDiagram-v2
    [*] --> Open: tester logs defect
    Open --> InProgress: triaged, assigned
    InProgress --> ReadyForRetest: fix deployed to QA
    ReadyForRetest --> Closed: retest passed
    ReadyForRetest --> Open: retest failed (Reopened +1)
    Open --> Closed: duplicate / not a defect (with reason)
    Closed --> [*]
```

## 2. Severity definitions and resolution SLA
| Severity | Definition (AP examples) | SLA to resolve |
|---|---|---|
| Critical | Wrong payment amount, duplicate payment, payment to wrong vendor, no workaround | 2 days |
| High | Control not enforced (e.g. approval limit), major function broken, workaround is manual | 5 days |
| Medium | Function works with a reasonable workaround; report or UI error | 10 days |
| Low | Cosmetic, wording, minor usability | 20 days |

## 3. Required fields in Jira
Summary, Steps to reproduce, Expected vs Actual, Severity, Component, Sprint, **Environment Found**
(QA / UAT / PROD), attachments (screenshot, test data). **Root Cause** is required when closing.

## 4. Root cause categories
| Category | Meaning | Typical prevention |
|---|---|---|
| Code logic | Rule implemented incorrectly | Unit tests at rule boundaries, peer review checklist |
| Requirements gap | Acceptance criteria missing or unclear | "3 amigos" story review before the sprint |
| Data issue | Bad or unexpected source data | Data validation at load time |
| Configuration | Wrong setting or parameter | Config review, environment checklists |
| Integration | Interface or mapping error with another system | Contract tests, interface specs |
| Environment | Test environment problem, not product code | Environment health check before test runs |
| Test data | Test data was wrong | Seeded, version-controlled test data |

## 5. Triage
Daily 15-minute triage (QA lead, dev lead, product owner): confirm severity, assign owner, set target sprint,
link duplicates. Critical defects are raised in stand-up the same day.

## 6. Metrics (calculated by this repository)
| Metric | Formula | Target |
|---|---|---|
| Defect leakage | PROD defects ÷ all defects | ≤ 5% |
| Defect removal efficiency (DRE) | (QA + UAT defects) ÷ all defects | ≥ 95% |
| Reopen rate | defects reopened ≥ 1 time ÷ all defects | ≤ 5% |
| Resolution SLA compliance | closed within SLA ÷ closed | ≥ 90% |
| Defect density | defects ÷ story points (and per 100 executed tests) | trending down |
| Test pass rate | passed ÷ executed (latest sprint) | ≥ 95% |
| Open critical | count of open Critical defects | 0 |

Thresholds live in `qametrics/thresholds.json`, so they can be changed without touching code.
