# Control Testing and Assessment

| Field | Value |
| --- | --- |
| Project | 09 Control Testing and Assessment |
| Your role | Rasheed (ISSE / Engineer), engineer: you design, deploy, test, and hand over to operation; you also run the end-of-program teardown |
| Your partner | Jason (Internal Auditor) |
| Reviewer or validator | Code review: Maria. Sign-off: Jason, a pass or findings record on the Final report item, not an approval. Validation: Adam, on the Final report item. Final approval: Faris, who merges. |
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

Status: the smaller offline build is implemented in this branch. The AWS workbench below is target design, not deployed by this build.

## Run the offline build

The [ten procedures](controls.csv) implement the [partner's sampling rules](../../non-engineering/Jason-09-Control-Testing/REQUIREMENTS.md). The ISSM selected the sampler and recorder with manual workpapers on [the final report item](https://github.com/340Collective/GRC-Projects/issues/95#issuecomment-7498177654). All samples here are synthetic; none is audit evidence.

Use the [worked example](examples/README.md) or run `python3 -B -m unittest discover -s tests -v` from this folder. The [sampler](control_sampler.py) selects all eligible records, five distinct days, or one record as specified. SHA-256 ranks each eligible ID with the seed, control and period. A [manual workpaper](WORKPAPER.md) ties selected items to per-item design and operating results. The [draft report](FINAL-REPORT.md) explains what was tested.

Keep the original fixture for a redraw: a changed population changes its hash. Each retest appends a new JSON line. The tool does not make a local file tamper-proof. Work only with synthetic files in this folder or the system temporary directory. Sampling alone never records a pass. Nothing runs on a schedule or connects to AWS.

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
