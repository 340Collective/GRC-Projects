# Final report: 15 AWS Continuous Monitoring and Notifications
Status: draft, not signed. Offline build dated 2026-12-11, by owner takeover (see build issue #285 and epic #43).
Engineer: Faris (builder by takeover, ISSM). Code review: Maria; backup: Rasheed. Partner: Adam. Build week: Week 5, Nov 16 to 22, 2026 (this offline build ran on 2026-12-11). Jira epic: GRC-31.
Acceptance of the 15 requirements is not recorded on the Final report item (#120) or on epic #43.
## 1. Summary
The offline build adds a ConMon routing and reporting tool: [conmon.py](conmon.py). It runs three commands. `ingest` routes synthetic Security Hub, Config and CloudTrail observations into a local ticket register that stands in for Jira. `digest` prints the daily digest, and `report` prints the monthly ConMon report. It uses the Python standard library only, makes no network or AWS calls, and runs on synthetic fixtures in [examples/](examples/).
What it does, against the requirements:
- CloudTrail events get their severity from the requirements section 3 table. Security Hub and Config findings keep the severity they arrive with. CloudTrail events outside the table are counted as unmatched.
- Critical, High and Medium open one ticket per finding ID, with severity, resource, SLA due date (15, 30 and 90 days) and owner. A repeat updates the same ticket. A resolved finding closes it, and a later active one reopens it.
- A notification record naming the roles ISSO and ISSM is written when a Critical or High ticket opens or reopens. It holds no address, and nothing is sent.
- The daily digest gives counts by severity, new and closed, and SLA breaches. The monthly report gives open findings by severity, mean time to remediate, SLA breaches, new and closed, the top recurring findings, and a KPI block for the project 12 GRC Metrics issue.
Controls mapped from the read-only control matrix: CCF-CPL-02 (CA-7), CCF-MON-01 and CCF-MON-01.4 (SI-4), CCF-VPM-06 (RA-5), CCF-VPM-01 (SI-2), CCF-IRO-02 (IR-4) and CCF-IAO-05 (CA-5). The mapping is a design reference. This build does not show that any control operates.
Not built: EventBridge rules, SNS, the dead-letter queue and its alarm, the dashboard, Jira and email (requirements section 6 items 4 and 5 stay target design). Risk acceptance as a POA&M item is not built, and the KPI block is not posted anywhere.
## 2. Before (manual)
Not measured in this build. The manual process is in [the partner's lab steps](../../non-engineering/Adam-15-AWS-ConMon/LAB-STEPS.md).
## 3. After (automated)
Nothing runs on a schedule and nothing is sent. Each command runs when an operator calls it. `ingest` writes only the state file it is given. `digest` and `report` print to standard output and write no files.
## 4. Metrics
From the builder's tests, run 2026-12-11:
- Unit tests: 21 run, 21 passed (`python3 -B -m unittest discover -s tests -v`).
- T1 passed offline: a HIGH finding opens one ticket due 30 days after it opened.
- T2 passed offline: a repeat updates the same ticket, in memory and across two separate `ingest` runs.
- T3 passed offline: a CRITICAL event writes one notification record for the ISSO and the ISSM, and a MEDIUM event writes none.
- T4 passed offline: the digest counts by severity, new, closed and SLA breaches match the synthetic events.
- T5 (dashboard) is not covered. This build has no dashboard.
- Synthetic fixture run: 8 tickets opened, 1 updated, 1 closed, 6 notification records, 2 digest only, 1 unmatched. The December 2026 report shows 3 Critical, 2 High and 2 Medium open, 5 new, 1 closed, a mean time to remediate of 15.0 days, and 3 SLA breaches.
- Time saved, control coverage, findings caught on live data, and time to remediate on live data: not measured. This offline build has no live system and no partner test.
## 5. Evidence
No live evidence exists. The build has no evidence files and no hash manifest. Unit test output and the fixture run output are pasted into the pull request.
## 6. Cost
0 dollars. No AWS calls.
## 7. Test cleanup and handover
Test artifacts: the unit tests write only to temporary folders, and those folders are removed when the tests finish. No test data is kept in the repo.
What stays running in the shared system: nothing from this build. No stack, no schedule, no resource. Expected monthly cost: 0 dollars. The deploy and teardown steps in [LAB-STEPS.md](LAB-STEPS.md) are deferred.
## 8. Sign-off
Pending: Adam's RESULTS.md and sign-off on #120.
Sign-off: pending. Partner comment on the Final report item ("Accepted by: Adam", or findings).
Validation: pending. Adam's validation comment on the Final report item, added before merge.
Phase assessment: not yet. The assessor's phase assessment item does not exist yet.
