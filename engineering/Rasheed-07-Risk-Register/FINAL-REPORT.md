# Final report: 07 Risk Register

**Builder's draft, 26 November 2026.** The merged scorer passes the offline tests. Live intake, ticket delivery and scheduled reminders are unverified. This report is ready for partner comparison; project sign-off is pending.

Engineer: Rasheed (ISSE). Partner: Adam (ISSO). Planned build week: 26 October to 1 November 2026. Jira epic: GRC-8. [Project #35](https://github.com/340Collective/GRC-Projects/issues/35) | [Final report item #87](https://github.com/340Collective/GRC-Projects/issues/87).

## 1. Summary

The [offline register](OFFLINE-PROTOTYPE.md) scores inherent and residual risk with Likelihood x Impact. It produces a heat map, the five highest inherent risks, and review dates. [#180](https://github.com/340Collective/GRC-Projects/pull/180) introduced the scorer, [#192](https://github.com/340Collective/GRC-Projects/pull/192) applied the residual rating to review dates, and [#197](https://github.com/340Collective/GRC-Projects/pull/197) corrected the synthetic loss-of-files example. All three changes are on `main`.

The [requirements](../../non-engineering/Adam-07-Risk-Register/REQUIREMENTS.md) define tests T1 to T4. The [architecture](Risk-Register-Architecture.md) maps the register to NIST CSF GV.RM and ID.RA. This scoring test does not establish that a production control or ASFF SecurityControlId passed.

## 2. Before (manual)

An analyst enters the risk factors, owner and mitigation in the [seed workbook](../../non-engineering/Adam-07-Risk-Register/07-risk-register-lab.xlsx), then reviews the calculated ratings and priorities. No manual round was timed, so there is no measured time saving.

## 3. After (automated)

On demand, the Python scorer reads synthetic records and produces a JSON or HTML report. The residual rating sets the review interval: High 30 days, Medium 90 days and Low 180 days.

| Acceptance test | What the builder verified | What remains |
| --- | --- | --- |
| T1: seed risk intake and scoring | Synthetic input through the local scorer; scores and bands match the written rules. | Authenticated intake through the deployed service. |
| T2: one Jira ticket per seed risk | No live ticket check. | Reconcile each seed risk to exactly one ticket. |
| T3: review timer | Local due-date calculation and due flag at the date boundary. | Trigger the live timer and verify notification or escalation. |
| T4: heat map | All 12 synthetic IDs appeared exactly once in the local 5 by 5 heat map. | Verify the delivered report from the running service. |

## 4. Metrics

On 26 November, 29 unit tests passed at [the tested main revision](https://github.com/340Collective/GRC-Projects/commit/1c63543e037bda058447f5efed0043a2d639fc2e). A separate calculation checked both scores and the review date for every synthetic risk, using the fixed report date `2026-11-10`.

| Example | Inherent | Residual | Next review |
| --- | --- | --- | --- |
| R-002 | 4 x 4 = 16 High | 2 x 3 = 6 Low | 2027-04-09 |
| R-004, Business | 3 x 4 = 12 Medium | 2 x 2 = 4 Low | 2027-04-18 |

R-004's category and four factors match workbook R-04 and the [ISSO's decision](https://github.com/340Collective/GRC-Projects/issues/193#issuecomment-7121700763). R-012 is now fifth by inherent score. No production finding count, remediation time or downstream delivery rate was measured.

## 5. Evidence

From this project folder, run `python3 -B -m unittest discover -s tests -v`. To reproduce the manifest, run `python3 -B risk_register.py examples/synthetic_risks.json --as-of 2026-11-10 | sha256sum`. Two fresh runs produced identical output (15,957 bytes, including the final newline).

| Artifact | SHA-256 |
| --- | --- |
| Synthetic JSON report at the revision in section 4 | `8ffd8a6d39d500a7c5ce388424ff8b86fde96abb0cfe57ec84df58a548b454ab` |

## 6. Cost

The offline checks made no AWS calls. Actual project spend for the build week was not measured. Record a dated budget reading and its scope after an authorized live run; these checks do not establish a zero AWS bill.

## 7. Test cleanup and handover

The local test run created no AWS resources or Jira tickets. Unit test temporary directories were removed when the tests finished. No running stack or schedule was verified. After the live exercise, record the stack and schedule in operation, the notification and ticket results, and cleanup of synthetic test records under the [lab steps](LAB-STEPS.md). Delivery to 09 or 12 remains unverified.

## 8. Sign-off

[Adam's independent results](../../non-engineering/Adam-07-Risk-Register/RESULTS.md) cover the earlier #180 prototype. They predate the [residual-cadence decision](https://github.com/340Collective/GRC-Projects/issues/35#issuecomment-7074577477) and the R-004 correction. They are not validation of this revision or the live workflow.

Partner sign-off and final ISSO validation: pending on [#87](https://github.com/340Collective/GRC-Projects/issues/87) as of 26 November. Link both records before merge. [Phase assessment item #122](https://github.com/340Collective/GRC-Projects/issues/122).
