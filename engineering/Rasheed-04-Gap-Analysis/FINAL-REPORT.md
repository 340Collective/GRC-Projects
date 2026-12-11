# Final report: 04 340 Collective Gap Analysis

Status: draft, not signed. Offline build dated 2026-12-11, by owner takeover (see #282 and epic #32).

Engineer: Faris (builder by takeover, ISSM). Code review: Maria. Partner: Jason. Build week: Week 3, Nov 2 to 8, 2026 (this offline build ran on 2026-12-11). Jira epic: GRC-5.

## 1. Summary

The offline build adds the monthly scoring run as one script: [gap_scorer.py](gap_scorer.py). It loads the 18-control library from a CSV in the REQUIREMENTS.md section 5 layout, with its SOC 2, NIST CSF 2.0, and ASFF crosswalk. It scores each control Met, Partial, or Not Met (label `gap`) by the section 6 rules from one posture JSON and one questionnaire answers JSON, records the input IDs and results behind every score, applies assessor overrides only with a written reason, and appends one history line per control per run. It uses the Python standard library only, makes no network or AWS calls, and runs on synthetic files in [examples/](examples/).

Controls mapped from the read-only control matrix: CCF-IAC-01 (5.15), CCF-IAC-07 (5.16), CCF-IAC-10 (5.17), CCF-IAC-17 (5.18), CCF-TPM-01 (5.19), CCF-CLD-01 (5.23), CCF-IRO-04 (5.24), CCF-IRO-02 (5.26), CCF-IAC-16 (8.2), CCF-IAC-06 and CCF-SEA-17 (8.5), CCF-VPM-01 (8.8), CCF-CFG-01 (8.9), CCF-BCD-11 and CCF-BCD-11.1 (8.13), CCF-MON-02 and CCF-MON-03 (8.15), CCF-MON-01 (8.16), CCF-NET-01 (8.20), CCF-CRY-05 and CCF-CRY-09 (8.24), and CCF-CHG-02 (8.32). The mapping is a design reference. This build does not show that any control operates.

## 2. Before (manual)

Not measured in this build. The manual process is in [the partner's lab steps](../../non-engineering/Jason-04-Gap-Analysis/LAB-STEPS.md).

## 3. After (automated)

Nothing runs on a schedule. The scorer runs by hand when an operator calls it, and nobody is notified. The Security Hub inputs (8.8, 8.16) and the external access analyzer input (5.15) score `unavailable` until those sources exist. The DynamoDB tables, S3 prefixes, EventBridge schedule, alarms, report builder, and one-pager in the design are target design and are not built.

## 4. Metrics

From the builder's tests, run 2026-12-11:

- Unit tests: 14 run, 14 passed (`python3 -B -m unittest discover -s tests -v`). They cover the example run, all inputs passing, mixed inputs, no input passing, missing evidence, a process-only control, an unreadable source, the crosswalk, a repeat run into one history file, the library rules, overrides, an unknown input ID, the thresholds, and a synthetic data and no-network scan.
- Synthetic example result (synthetic, not 340 Collective's posture): 5 Met, 8 Partial, and 5 Not Met, 18 of 36 points, 50.0 percent. Every control's status equals the Current Status in the synthetic matrix.
- Time saved, control coverage, findings caught, and time to remediate: not measured. This offline build has no live system and no partner test.

## 5. Evidence

No live evidence exists. The build has no evidence files and no hash manifest. Unit test output and the example run output are pasted into the pull request. Real questionnaire answers stay in the scoring run's answers prefix in AWS. Git holds synthetic examples only.

## 6. Cost

AWS cost impact: 0 dollars a month against the 10 dollar cap. The build adds no AWS service, template or stack and makes no AWS call; test runs cost 0 dollars.

## 7. Test cleanup and handover

Test artifacts: the unit tests write only to temporary folders, and those folders are removed when the tests finish. No test data is kept in the repo.

What stays running in the shared system: nothing from this build. No stack, no schedule, no resource. Expected monthly cost: 0 dollars. The deploy and teardown steps in [LAB-STEPS.md](LAB-STEPS.md) are deferred.

## 8. Sign-off

Pending: Jason's RESULTS.md and sign-off on #75.

Sign-off: pending. Partner comment on the Final report item #75 ("Accepted by: Jason", or findings).

Validation: pending. Adam's validation comment on #75, added before merge.

Phase assessment: partner assessed. Jason leads 04 and also assesses it (REQUIREMENTS.md section 10).
