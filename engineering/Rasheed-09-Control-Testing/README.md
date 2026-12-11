# Control Testing and Assessment

| Field | Value |
| --- | --- |
| Project | 09 Control Testing and Assessment |
| Your role | Faris (ISSM), builder by owner takeover on 2026-12-11 (see #37). Rasheed (ISSE), backup code reviewer. |
| Your partner | Jason (Internal Auditor) |
| Reviewer or validator | Code review: Maria (takeover 2026-12-11, see #37); backup: Rasheed. Sign-off: Jason, a pass or findings record on the Final report item, not an approval. Validation: Adam, on the Final report item. Final approval: Faris, as a pull request comment. |
| Phase | Phase 3, 2 points (M) |
| Week | Week 3, Nov 2 to 8, 2026 |
| Jira epic | [GRC-10](https://340collective.atlassian.net/browse/GRC-10) |
| Mirrored folder | [non-engineering/Jason-09-Control-Testing](../../non-engineering/Jason-09-Control-Testing/README.md) |
| Lab guide | [LAB-STEPS.md](LAB-STEPS.md) for this folder, and the general guide [shared/labs/README.md](../../shared/labs/README.md) |

Your part: You build the test automation and sampling. Work with Jason (Internal Auditor): he gives you the 10-control test plan, then runs the acceptance test on your build and records it in his own folder.

<details>
<summary>Lab steps summary</summary>

Full steps: [LAB-STEPS.md](LAB-STEPS.md). Mirror: [the other track's lab steps](../../non-engineering/Jason-09-Control-Testing/LAB-STEPS.md).

- Design: 5 steps
- Deploy: 4 steps
- Test: 3 steps
- Partner test: 3 steps
- End-of-program teardown: 4 steps

</details>

<details>
<summary>Working with your partner</summary>

- Day 1 kickoff: Jason writes REQUIREMENTS.md in his own folder, and Faris accepts it. You and Jason agree on scope.
- Days 2 to 6, build and code review: talk to Jason as needed, or comment on the project item.
- Day 7 sign-off: you commit FINAL-REPORT.md to this folder. Jason commits his results to his own folder, compares them with your report, and signs off on the Final report item (pass, or findings, not an approval). Faris merges your pull request only after that sign-off. The build stays deployed and running in the shared system.

</details>

<details>
<summary>Jira</summary>

- Epic: [GRC-10](https://340collective.atlassian.net/browse/GRC-10).
- Ask your partner directly or comment on the project item. Jira is for task tracking only. The partner's sign-off and Adam's validation go on the Final report item, and the partner's results are in their own folder. Template and build pull requests merge after code review and final approval, so the stack can deploy. The pull request that finishes the project (FINAL-REPORT.md, `Closes #N`) links the project item and merges only after the sign-off.

</details>

<details>
<summary>Cost</summary>

There is no significant cost driver; Athena scans stay small with partitions.

The program cap is 10 dollars a month for the whole account, with budget alerts at 1, 5, and 10 dollars.

</details>

<details>
<summary>End-of-program teardown</summary>

- Not a Day 7 step. After sign-off the stack stays deployed and running in the shared system. Test cleanup is separate: after every test, delete the test data, restored copies, temporary users, and trial-only resources the test made. Run the steps below only in the [end-of-program teardown](../../GOVERNANCE.md#end-of-program-teardown).
- Empty every `grc-*` bucket the stack created, including all object versions and delete markers.
- Delete the `grc-control-testing` stack from clean `main` and wait for `DELETE_COMPLETE`.
- Record teardown evidence (stack deleted, buckets gone, services off, spend recorded, with no GRC charges after deletion) where the ISSM designates, outside git, and note it on the project item.

</details>

<details>
<summary>Frameworks covered</summary>

SOC 2 readiness and NIST SP 800-53A style assessment.

</details>

An AWS-native control testing workbench for an internal assessor. A library of controls and test procedures drives a Step Functions test run that pulls a population, picks a reproducible sample, records test of design and test of operating effectiveness results with their history, writes one workpaper per control, and assembles a SOC 2 readiness report or a NIST SP 800-53A style Security Assessment Report (SAR). Sampling, result recording, workpapers, report assembly, and delivery are automated; the assessor signs off every conclusion, and the control owner responds to every exception.

Status: target design, not yet deployed.

Offline build: the smaller build (sampler and recorder, workpapers by hand). No AWS resource.

## Offline build (2026-12-11)

The smaller build from REQUIREMENTS.md section 5 item 5, chosen on #95. Standard library only, no network calls. Files:
- [control_sampler.py](control_sampler.py): `sample` draws a seeded sample for one control and writes it to a new JSON file with the seed and a population hash. `redraw` draws again with the stored seed and prints `reproduced` or names what differs. `record` appends one result to a CSV register and never changes earlier rows; a retest gets the next version. `history` prints every version for a control and writes no files. A population that cannot be obtained is `input_unavailable`, and one with no eligible records is `verified_empty`; neither can be recorded as a pass.
- [test_library.json](test_library.json): the ten controls from REQUIREMENTS.md section 3 (CT-01 to CT-10), with method, steps, population source, sample rule and ASFF `SecurityControlId`.
- [WORKPAPER-TEMPLATE.md](WORKPAPER-TEMPLATE.md): the workpaper per control, filled by hand outside git.
- [tests/](tests/): unit tests for the sampler and recorder, using synthetic fixtures.
- [examples/](examples/): synthetic populations. Example data only, with fictional IDs.

Run from this folder with Python 3:
```bash
python3 -B -m unittest discover -s tests -v
python3 -B control_sampler.py sample --library test_library.json --control CT-03 --population examples/population-ct03-trail-days.json --period-start 2026-11-01 --period-end 2026-11-30 --run-id run-example --seed 20261211 --out /tmp/09-ct03.json
python3 -B control_sampler.py redraw --library test_library.json --sample /tmp/09-ct03.json --population examples/population-ct03-trail-days.json
python3 -B control_sampler.py record --register /tmp/09-register.csv --sample /tmp/09-ct03.json --item trail-day-2026-11-04 --test-type operating --result pass --evidence-ref wp-ct03-2026-11-04 --tested-by "Internal Auditor" --tested-at 2026-12-11
python3 -B control_sampler.py history --register /tmp/09-register.csv --control CT-03
rm /tmp/09-ct03.json /tmp/09-register.csv
```
No AWS resource exists for this build. The DynamoDB tables, Step Functions workflow, workpaper bucket, report builder and SES notice in the design below are target design.

![Control Testing and Assessment AWS architecture](diagram/control-testing-aws-architecture.png)

## Automation moving parts

1. A DynamoDB library holds controls and test procedures: procedure steps, population source, and a sample size rule by control frequency.
2. The assessor starts a test run through API Gateway, which starts a Step Functions test workflow.
3. A sampling Lambda pulls the population (for example from the 06 evidence lake or the 07 risk register) and picks a reproducible random sample with a recorded seed.
4. A test recorder Lambda records design and operating results (pass, exception, not tested) in a DynamoDB results table that keeps every prior result as history.
5. A workpaper Lambda writes one workpaper per control to S3: procedure, sample, evidence references, and conclusion.
6. A report builder step assembles the SOC 2 readiness or SAR style report to S3.
7. SES notifies the control owner that the report and any exceptions are ready.

## 340 Collective testbed

340 Collective's real AWS infrastructure is the environment this design is validated against. The first assessment covers 340 Collective's own controls, starting with the controls that [04 Gap Analysis](../Rasheed-04-Gap-Analysis/README.md) marks met, and samples from its real evidence lake and risk register. No client data, account identifiers, or resource names are published in this repo.

## Files

| File | What it is |
| --- | --- |
| [diagram/control-testing-aws-architecture.png](diagram/control-testing-aws-architecture.png) | Architecture diagram (PNG, 2x) |
| [diagram/control-testing-aws-architecture.svg](diagram/control-testing-aws-architecture.svg) | Same diagram as a scalable SVG |
| [diagram/build_diagram.py](diagram/build_diagram.py) | Script that regenerates the diagram and runs its layout and sensitive-text checks |
| [Control-Testing-Architecture.md](Control-Testing-Architecture.md) | Stage-by-stage breakdown: test library, test workflow, results, workpapers and report, delivery, data model, security, cost note, build order |
| [LAB-STEPS.md](LAB-STEPS.md) | Engineering lab steps: design, deploy, test, partner test, end-of-program teardown |
| [Partner lab steps](../../non-engineering/Jason-09-Control-Testing/LAB-STEPS.md) | The partner's non-engineering lab steps and records, kept current by the partner |
| [control_sampler.py](control_sampler.py) | Offline sampler and append-only result recorder (smaller build) |
| [test_library.json](test_library.json) | Test library: the ten controls, procedures, population sources and sample rules |
| [WORKPAPER-TEMPLATE.md](WORKPAPER-TEMPLATE.md) | Workpaper template, one per control, filled by hand |
| [tests/test_control_sampler.py](tests/test_control_sampler.py) | Unit tests for the sampler and recorder |
| [examples/README.md](examples/README.md) | Synthetic populations used by the tests |
| [FINAL-REPORT.md](FINAL-REPORT.md) | Final report (draft, not signed) |

## Regenerate the diagram

```bash
python3 diagram/build_diagram.py --setup          # once: venv + diagrams==0.25.1 (needs rsvg-convert from librsvg)
python3 diagram/build_diagram.py diagram/control-testing-aws-architecture
```

The script must print `crossings: 0`, `layout problems: none`, and `sensitive text: none`.

## Notes

- Approvers: the assessor signs off each workpaper conclusion before it enters the report, and the 340 Collective owner, as control owner, accepts or remediates each exception.
- The assessor API sits behind an authorizer (Cognito or IAM), so test runs cannot be started anonymously.
- The report is a readiness or internal assessment report. It is not a SOC 2 attestation, which only an independent CPA firm can issue.
- Connections show design intent. Nothing is deployed yet, so no line is verified from IaC.
- Pairs with [06 Evidence Automation](../Maria-06-Evidence-Automation/README.md) and [07 Risk Register](../Rasheed-07-Risk-Register/README.md) (sample populations), [04 Gap Analysis](../Rasheed-04-Gap-Analysis/README.md) (which controls to test), and [10 Audit Engagement Manager](../Maria-10-Audit-Engagement-Manager/README.md) (workpapers become the auditor's input).
