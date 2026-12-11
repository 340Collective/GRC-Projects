# Final report: 12 GRC Metrics and Board Reporting
Status: draft, not signed. Offline build dated 2026-12-11, by owner takeover (see build issue #284 and epic #40).
Engineer: Faris (builder by takeover, ISSM). Code review: Maria, backup Rasheed. Partner: Adam. Build week: Week 4, Nov 9 to 15, 2026 (this offline build ran on 2026-12-11). Jira epic: GRC-13.
Requirements acceptance for 12 is not recorded on the Final report item (#107). The builder does not accept the requirements for his own build.
## 1. Summary
The offline build adds a metrics tool: [metrics.py](metrics.py). `run` calculates the eight metrics in the requirements (M-01 to M-08) from one synthetic source extract, keeps one snapshot per metric per day in a history file, and writes a red-metric alert file and a daily Markdown table. `pack` writes the monthly board pack with current value, status, trend and daily series for each metric. Definitions and thresholds are data in [metric_definitions.json](metric_definitions.json). The tool uses the Python standard library only, makes no network calls, and runs on synthetic fixtures in [examples/](examples/). Controls mapped from the read-only control matrix: CCF-GOV-05 (the build), CCF-GOV-05.1 (KPIs), CCF-GOV-05.2 (KRIs), CCF-RSK-11 (M-03 and M-04), CCF-VPM-05.3 (M-05), and CCF-GOV-01.2 and CCF-MON-06.2 (board pack). The mapping is a design reference. This build does not show that any control operates.
## 2. Before (manual)
Not measured in this build. The manual process is in [the partner's lab steps](../../non-engineering/Adam-12-Metrics-Reporting/LAB-STEPS.md).
## 3. After (automated)
Nothing runs on a schedule. Each command runs when an operator calls it. A red metric writes a record naming the owner (ISSO) and the informed role (ISSM), with `turned_red` set when the previous snapshot was not red. Nothing is posted to Jira and no alert is sent. The daily table is the text that could be posted to the GRC Metrics Jira issue later. The scheduler, metrics tables, Parquet history, CloudWatch dashboard, Jira poster, SES delivery and alarms are target design and are not built.
## 4. Metrics
From the builder's tests, run 2026-12-11:
- Unit tests: 15 run, 15 passed (`python3 -B -m unittest discover -s tests -v`). They cover every threshold boundary, the M-02 trace (5/6 = 83.33, amber), unavailable and empty sources, zero denominators, the M-05 denominator rule, the forced KRI breach and its alert (T3), one snapshot per day after re-runs, the board pack (T4), definition and input rejections, an output scan for emails, ARNs and 12-digit numbers, and write scope.
- Three synthetic days give 24 history rows. The values match the table in [examples/README.md](examples/README.md).
- Time saved, control coverage, findings caught, and time to remediate: not measured. This offline build has no live system and no partner test.
## 5. Evidence
No live evidence exists. The build has no evidence files and no hash manifest. Unit test output and the three-day run output are pasted into the pull request. Git holds synthetic examples only.
## 6. Cost
0 dollars. No AWS calls in this run.
## 7. Test cleanup and handover
Test artifacts: the unit tests write only to temporary folders, and those folders are removed when the tests finish. No test data is kept in the repo.
What stays running in the shared system: nothing from this build. No stack, no schedule, no resource. Expected monthly cost: 0 dollars. The deploy and teardown steps in [LAB-STEPS.md](LAB-STEPS.md) are deferred.
## 8. Sign-off
Pending: Adam's results in non-engineering/Adam-12-Metrics-Reporting/RESULTS.md (not written yet) and sign-off on #107.
Sign-off: pending. Partner comment on the Final report item ("Accepted by: Adam", or findings).
Validation: pending. Adam's validation comment on the Final report item, added before merge.
Phase assessment: not yet. The assessor's phase assessment item does not exist yet.
