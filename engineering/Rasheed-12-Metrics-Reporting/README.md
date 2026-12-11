# GRC Metrics and Board Reporting

| Field | Value |
| --- | --- |
| Project | 12 GRC Metrics and Board Reporting |
| Your role | Faris (ISSM), builder by owner takeover on 2026-12-11 (see #40). Rasheed (ISSE), code review backup. |
| Your partner | Adam (ISSO) |
| Reviewer or validator | Code review: Maria (takeover 2026-12-11, see #40); backup: Rasheed. Sign-off and validation: Adam, on the Final report item, with a link to his results. Final approval: Faris, as a pull request comment. |
| Phase | Phase 4, 2 points (M); needs data from 06, 11, and 07 |
| Week | Week 4, Nov 9 to 15, 2026 |
| Jira epic | [GRC-13](https://340collective.atlassian.net/browse/GRC-13) |
| Mirrored folder | [non-engineering/Adam-12-Metrics-Reporting](../../non-engineering/Adam-12-Metrics-Reporting/README.md) |
| Lab guide | [LAB-STEPS.md](LAB-STEPS.md) for this folder, and the general guide [shared/labs/README.md](../../shared/labs/README.md) |

Your part: You build the metrics layer: a CloudWatch trend dashboard, the GRC Metrics Jira issue, and the monthly board pack. Work with Adam (ISSO): he gives you metric definitions, targets, and thresholds, then accepts your build on the Final report item. You need data from 06, 11, and 07, so this comes in Phase 4, after 11 lands in Phase 3.

<details>
<summary>Lab steps summary</summary>

Full steps: [LAB-STEPS.md](LAB-STEPS.md). Mirror: [the other track's lab steps](../../non-engineering/Adam-12-Metrics-Reporting/LAB-STEPS.md).

- Design: 8 steps
- Deploy: 4 steps
- Test: 3 steps
- Partner test: 3 steps
- End-of-program teardown: 5 steps

</details>

<details>
<summary>Working with your partner</summary>

- Day 1 kickoff: Adam writes REQUIREMENTS.md in his own folder, and Faris accepts it. You and Adam agree on scope.
- Days 2 to 6, build and code review: talk to Adam as needed, or comment on the project item.
- Day 7 sign-off: you commit FINAL-REPORT.md to this folder. Adam commits his results to his own folder, compares them with your report, and signs off on the Final report item ("Accepted by: <first name>", or findings). Faris merges your pull request only after that sign-off. The build stays deployed and running in the shared system.

</details>

<details>
<summary>Jira</summary>

- Epic: [GRC-13](https://340collective.atlassian.net/browse/GRC-13).
- Ask your partner directly or comment on the project item. Jira is for task tracking only. The partner's sign-off and Adam's validation go on the Final report item, and the partner's results are in their own folder. Template and build pull requests merge after code review and final approval, so the stack can deploy. The pull request that finishes the project (FINAL-REPORT.md, `Closes #N`) links the project item and merges only after the sign-off.
- Jira path 3: the daily KRI and KPI job posts its results to the "GRC Metrics" Jira issue, as a comment or custom fields.

</details>

<details>
<summary>Cost</summary>

0 dollars day to day: the CloudWatch free tier, free Jira, and SES for the board pack.

The program cap is 10 dollars a month for the whole account, with budget alerts at 1, 5, and 10 dollars.

</details>

<details>
<summary>End-of-program teardown</summary>

- Not a Day 7 step. After sign-off the stack stays deployed and running in the shared system. Test cleanup is separate: after every test, delete the test data, restored copies, temporary users, and trial-only resources the test made. Run the steps below only in the [end-of-program teardown](../../GOVERNANCE.md#end-of-program-teardown).
- Empty every `grc-*` bucket the stack created, including all object versions and delete markers.
- Delete the `grc-metrics` stack from clean `main` and wait for `DELETE_COMPLETE`.
- Revoke the Jira API token and delete its `/grc/` parameter.
- Record teardown evidence (stack deleted, buckets gone, services off, spend recorded, with no GRC charges after deletion) where the ISSM designates, outside git, and note it on the project item.

</details>

<details>
<summary>Frameworks covered</summary>

ISO 27001:2022 clauses 9.1 and 9.3, NIST CSF 2.0 GV.OV, SOC 2 CC4.1.

</details>

An AWS-native metrics layer for the GRC analyst and for leadership. A daily job reads the stores of the other projects and Security Hub, computes key risk indicators (KRIs) and key performance indicators (KPIs), keeps a daily history, shows trends on a CloudWatch dashboard, posts results to a GRC Metrics issue in Jira, and builds a monthly board pack that is emailed to leadership. It supports ISO 27001:2022 clause 9.1 (monitoring, measurement, analysis, and evaluation) and clause 9.3 (management review), NIST CSF 2.0 GV.OV, and SOC 2 CC4.1. Collection, calculation, history, the dashboard, the board pack, and threshold alerts are automated; the 340 Collective owner approves each board pack before it is sent.

Status: target design, not yet deployed.
Offline build: metrics tool only. No AWS resource.

![GRC Metrics and Board Reporting AWS architecture](diagram/grc-metrics-aws-architecture.png)

## Offline build (2026-12-11)
Standard library only, no network calls. Files:
- [metrics.py](metrics.py): `run` calculates M-01 to M-08 from one synthetic source extract, merges one snapshot per metric per day into a history file, and writes a red-metric alert file and a daily Markdown table. `pack` writes the monthly board pack with current value, status, trend and daily series per metric, the month's reds, and two commentary placeholders for the ISSO.
- [metric_definitions.json](metric_definitions.json): the eight metric definitions from the requirements, with source, query, unit, target, thresholds, owner and control IDs. Thresholds are data, so a threshold change is a reviewed change.
- [tests/](tests/): unit tests for the calculations, thresholds, history, alerts, board pack and input checks.
- [examples/](examples/): three days of synthetic source extracts and the expected results.

Run from this folder with Python 3:
```bash
python3 -B -m unittest discover -s tests -v
python3 -B metrics.py run --definitions metric_definitions.json --sources examples/sources-2026-12-01.json --history /tmp/m12/history.json --out-dir /tmp/m12
python3 -B metrics.py pack --definitions metric_definitions.json --history /tmp/m12/history.json --month 2026-12 --out /tmp/m12/pack-2026-12.md
```
An unavailable source (`null`) gives no value and no status, never zero. Outputs are files only: nothing posts to Jira, sends an alert, or runs on a schedule. The scheduler, metrics tables, Parquet history, CloudWatch dashboard, Jira poster, SES delivery and alarms in the design below are target design.

Control IDs from the read-only control matrix: CCF-GOV-05 for the build, CCF-GOV-05.1 for the KPIs, CCF-GOV-05.2 for the KRIs, CCF-RSK-11 for M-03 and M-04, CCF-VPM-05.3 for M-05, and CCF-GOV-01.2 and CCF-MON-06.2 for the board pack. The mapping is a design reference.

## Example metrics

- KRIs: open high risks, overdue findings, vendors past reassessment, and unreviewed access.
- KPIs: control pass rate, mean time to remediate, policy attestation rate, and evidence freshness.

## Automation moving parts

1. A daily EventBridge Scheduler run starts the metrics builder Lambda.
2. It reads the DynamoDB stores of 02, 05, 07, 08, and 10, plus Security Hub control status.
3. It writes daily snapshots to a DynamoDB metrics table and to S3 as Parquet.
4. KRIs go to a CloudWatch trend dashboard, and a Jira poster Lambda posts the daily results to the GRC Metrics Jira issue.
5. A monthly cron builds the board pack (HTML or Markdown) to S3, and SES emails it to leadership.
6. A CloudWatch alarm fires on KRI threshold breaches and alerts the metric owner through SNS.

## 340 Collective testbed

340 Collective's real AWS infrastructure is the environment this design is validated against. The metrics are 340 Collective's real posture: its own risks, vendors, policies, access reviews, findings, and Security Hub control status. No client data, account identifiers, or resource names are published in this repo.

## Files

| File | What it is |
| --- | --- |
| [diagram/grc-metrics-aws-architecture.png](diagram/grc-metrics-aws-architecture.png) | Architecture diagram (PNG, 2x) |
| [diagram/grc-metrics-aws-architecture.svg](diagram/grc-metrics-aws-architecture.svg) | Same diagram as a scalable SVG |
| [diagram/build_diagram.py](diagram/build_diagram.py) | Script that regenerates the diagram and runs its layout and sensitive-text checks |
| [GRC-Metrics-Architecture.md](GRC-Metrics-Architecture.md) | Stage-by-stage breakdown: metric sources, aggregation, metrics store, dashboard, board pack, thresholds, data model, security, cost note, build order |
| [LAB-STEPS.md](LAB-STEPS.md) | Engineering lab steps: design, deploy, test, partner test, end-of-program teardown |
| [metrics.py](metrics.py) | Offline metrics tool: daily run, history, alerts, daily table, monthly board pack |
| [metric_definitions.json](metric_definitions.json) | Metric definitions and thresholds, as data |
| [tests/test_metrics.py](tests/test_metrics.py) | Unit tests for the metrics tool |
| [examples/README.md](examples/README.md) | Synthetic source extracts and their expected results |
| [FINAL-REPORT.md](FINAL-REPORT.md) | Final report, draft, not signed |
| [Partner lab steps](../../non-engineering/Adam-12-Metrics-Reporting/LAB-STEPS.md) | The partner's non-engineering lab steps and records, kept current by the partner |

## Regenerate the diagram

```bash
python3 diagram/build_diagram.py --setup          # once: venv + diagrams==0.25.1 (needs rsvg-convert from librsvg)
python3 diagram/build_diagram.py diagram/grc-metrics-aws-architecture
```

The script must print `crossings: 0`, `layout problems: none`, and `sensitive text: none`.

## Notes

- Approvers: the 340 Collective owner approves each monthly board pack before SES sends it, and approves every change to a KRI threshold. Each metric has a named metric owner who receives its threshold alerts.
- The single "project stores" DynamoDB icon stands for the read-only reads of the 02, 05, 07, 08, and 10 tables.
- Connections show design intent. Nothing is deployed yet, so no line is verified from IaC.
- Build this last: it reads every other project's store. Pairs with [07 Risk Register](../Rasheed-07-Risk-Register/README.md), [10 Audit Engagement Manager](../Maria-10-Audit-Engagement-Manager/README.md), and [01 GRC-as-Code Platform](../Faris-01-GRC-as-Code-Platform/README.md) (Security Hub control status).
