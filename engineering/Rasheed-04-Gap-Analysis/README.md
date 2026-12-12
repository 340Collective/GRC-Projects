# 340 Collective Gap Analysis

| Field | Value |
| --- | --- |
| Project | 04 340 Collective Gap Analysis |
| Your role | Faris (ISSM), builder by owner takeover on 2026-12-11 (see #32 and #282). Rasheed (ISSE), backup code reviewer. |
| Your partner | Jason (Internal Auditor) |
| Reviewer or validator | Code review: Maria (takeover 2026-12-11, see #32); backup: Rasheed. Sign-off: Jason, a pass or findings record on the Final report item, not an approval. Validation: Adam, on the Final report item. Final approval: Faris, as a pull request comment. |
| Phase | Phase 3, 1 point (S, the monthly scoring run only) |
| Week | Week 3, Nov 2 to 8, 2026 |
| Jira epic | [GRC-5](https://340collective.atlassian.net/browse/GRC-5) |
| Mirrored folder | [non-engineering/Jason-04-Gap-Analysis](../../non-engineering/Jason-04-Gap-Analysis/README.md) |
| Lab guide | [LAB-STEPS.md](LAB-STEPS.md) for this folder, and the general guide [shared/labs/README.md](../../shared/labs/README.md) |

Your part: You build only the monthly scoring run. Jason (Internal Auditor) leads 04: he owns the scope, the control matrix, the scoring rules, and the gap report, and runs the acceptance test on your run and records it in his own folder.

<details>
<summary>Lab steps summary</summary>

Full steps: [LAB-STEPS.md](LAB-STEPS.md). Mirror: [the other track's lab steps](../../non-engineering/Jason-04-Gap-Analysis/LAB-STEPS.md).

- Design: 5 steps
- Deploy: 4 steps
- Test: 3 steps
- Partner test: 3 steps
- End-of-program teardown: 5 steps

</details>

<details>
<summary>Working with your partner</summary>

- Day 1 kickoff: Jason writes REQUIREMENTS.md in his own folder, and Faris accepts it. You and Jason agree on scope.
- Days 2 to 6, build and code review: talk to Jason as needed, or comment on the project item.
- Day 7 sign-off: you commit FINAL-REPORT.md to this folder. Jason commits his results to his own folder, compares them with your report, and signs off on the Final report item (pass, or findings, not an approval). Faris merges your pull request only after that sign-off. The build stays deployed and running in the shared system.

</details>

<details>
<summary>Jira</summary>

- Epic: [GRC-5](https://340collective.atlassian.net/browse/GRC-5).
- Ask your partner directly or comment on the project item. Jira is for task tracking only. The partner's sign-off and Adam's validation go on the Final report item, and the partner's results are in their own folder. Template and build pull requests merge after code review and final approval, so the stack can deploy. The pull request that finishes the project (FINAL-REPORT.md, `Closes #N`) links the project item and merges only after the sign-off.

</details>

<details>
<summary>Cost</summary>

Config rule evaluations and Security Hub checks bill per evaluation; run the scorer by hand during the test instead of waiting a month.

The program cap is 10 dollars a month for the whole account, with budget alerts at 1, 5, and 10 dollars.

</details>

<details>
<summary>End-of-program teardown</summary>

- Not a Day 7 step. After sign-off the stack stays deployed and running in the shared system. Test cleanup is separate: after every test, delete the test data, restored copies, temporary users, and trial-only resources the test made. Run the steps below only in the [end-of-program teardown](../../GOVERNANCE.md#end-of-program-teardown).
- Empty every `grc-*` bucket the stack created, including all object versions and delete markers.
- Delete the `grc-gap-scoring` stack from clean `main` and wait for `DELETE_COMPLETE`.
- Remove any conformance pack or Security Hub standard this build turned on; leave those 01 still needs.
- Record teardown evidence (stack deleted, buckets gone, services off, spend recorded, with no GRC charges after deletion) where the ISSM designates, outside git, and note it on the project item.

</details>

<details>
<summary>Frameworks covered</summary>

SOC 2 (2017 TSC), NIST CSF 2.0, and ISO 27001:2022 Annex A, from one crosswalked library.

</details>

A repeatable gap analysis that scores an environment against SOC 2 (2017 TSC), NIST CSF 2.0, and ISO 27001:2022 Annex A from one crosswalked control library. Technical posture comes from AWS Config and Security Hub, process controls come from assessor questionnaire answers, and a monthly scoring run produces a gap report and a client-facing one-pager. Scoring, history, report generation, and delivery are automated; the assessor supplies the answers.

Status: target design, not yet deployed.

Offline build: the scoring run only, on synthetic files. No AWS resource.

![340 Collective Gap Analysis AWS architecture](diagram/gap-analysis-aws-architecture.png)

## Automation moving parts

1. Config conformance packs and Security Hub standards supply technical posture.
2. Assessor questionnaire answers (JSON) are uploaded to S3 for process controls.
3. The DynamoDB control library holds controls, crosswalk IDs, and expected evidence.
4. A monthly EventBridge Scheduler run starts the gap scoring Lambda.
5. The scorer marks each control met, partial, or gap and writes a scored history table.
6. A report builder Lambda writes the gap report and a client-facing one-pager to S3.
7. SES emails the report link to the owner.

## 340 Collective testbed

340 Collective's real AWS infrastructure is the environment this design is validated against. 340 Collective's own security posture is the first assessed "client": its Config rules, Security Hub standards, and its own questionnaire answers produce the first scored report. No client data, account identifiers, or resource names are published in this repo.

## Offline build (2026-12-11)

Standard library only, no network calls and no AWS calls. Files:

- [gap_scorer.py](gap_scorer.py): loads the control library CSV, scores each control from one posture JSON and one questionnaire answers JSON, applies assessor overrides, writes a report JSON, and appends to a history file.
- [tests/](tests/): unit tests for the scorer, using synthetic fixtures.
- [examples/](examples/): a synthetic control matrix, posture, and answers, and the question list. Example data only.

Inputs:

- `--matrix`: the control library in the REQUIREMENTS.md section 5 layout. It must have the eight section 5 columns and 18 unique Control IDs. Inputs are space-separated input IDs. Crosswalk is written `SOC2=...; CSF=...; ASFF=...`, and any part may be blank. Control IDs stay text, so 8.2 and 8.20 are separate controls.
- `--posture`: one JSON object with one key per source.
- `--answers` (optional): `{"assessment_id": ..., "answers": {"Q-5.16": {"answer", "evidence", "checked_on"}, ...}}`.

| Input ID | Source key | Passes when |
| --- | --- | --- |
| CR-KEY-AGE | `credential_report` | Every active access key was rotated within `MAX_KEY_AGE_DAYS` |
| CONSOLE-MFA | `credential_report` | Every user with a password has MFA |
| ROOT-MFA, ROOT-NO-KEYS | `account_summary` | Root user has MFA; root user has no access keys |
| PW-POLICY | `password_policy` | Minimum length is at least `MIN_PASSWORD_LENGTH` |
| IAM-BOUNDARY | `iam_roles` | Every `grc-*` role has a permissions boundary |
| IAM-USERS-IN-CODE | `iam_users` | Every IAM user comes from a stack |
| ADMIN-MAPPED | `admin_principals` | Every admin principal maps to a program role |
| AA-EXTERNAL | `access_analyzer` | An analyzer exists with no active external findings |
| BUDGET-ALERTS | `budgets` | At least one budget has an alert threshold |
| REGION-ONLY | `resource_regions` | Every resource is in us-east-1 |
| CONFIG-RECORDING | `config_recorder` | The Config recorder is on |
| RES-IN-STACKS, HAND-RESOURCES-RECORDED | `inventory` | Every resource is in a tagged stack; every resource without a stack has a teardown step |
| STACKS-IN-REPO, DEPLOY-TAGS | `stacks` | Every stack template is in the repo; every stack has a deploy tag |
| BACKUP-PLAN, RESTORE-TEST | `backup` | A backup plan exists; a restore test completed |
| TRAIL-MULTI-REGION, TRAIL-LOG-VALIDATION | `cloudtrail` | A multi-region trail is logging; it has log file validation |
| SH-INSPECTOR-LAMBDA, SH-FINDINGS-ROUTED | `securityhub` | Security Hub is enabled and the result is `PASSED` |
| SG-NO-ADMIN-OPEN | `security_groups` | No rule opens port 22 or 3389 (or all traffic) to `0.0.0.0/0` or `::/0` |
| S3-ENCRYPTED | `s3_buckets` | Every bucket is encrypted |
| KMS-ROTATION | `kms_keys` | Every customer managed key rotates |
| Q-5.16 to Q-5.26 | answers file | Yes with named evidence (Partly with named evidence counts as partial) |

Each input result is `pass`, `fail`, `partial`, `unavailable`, or `unreadable`. `unavailable` means the source key, the answer, or the answers file is missing, or the input ID has no check. `unreadable` means the source or answer has the wrong shape. Neither counts as a pass. A control is Met when every input passes, Partial when at least one input is pass or partial and at least one is not pass, and Not Met (label `gap`) otherwise. Points are 2, 1, and 0, out of 36. An answer without named evidence fails.

The thresholds `MAX_KEY_AGE_DAYS = 90` and `MIN_PASSWORD_LENGTH = 14` are constants at the top of the script, pending the Internal Auditor's confirmation. An overrides file (`--overrides`, `{"<control id>": {"status", "reason"}}`) changes a control's status only with a written reason; the report keeps the computed status and lists every override. `--history` appends one JSON line per control per run and never rewrites earlier lines. The CSV `Current Status` is shown in the report as `matrix_status` and is never used to score.

Run from this folder with Python 3:

```bash
python3 -B -m unittest discover -s tests -v
python3 -B gap_scorer.py --matrix examples/synthetic-control-matrix.csv --posture examples/synthetic-posture.json --answers examples/synthetic-answers.json --run-date 2026-12-11 --assessment-id synthetic-2026-12 --out /tmp/04-report.json --history /tmp/04-history.jsonl
```

When the Internal Auditor's matrix CSV lands in the partner folder, it replaces the synthetic matrix as `--matrix`. No AWS resource exists for this build. The tables, buckets, schedule, and report builder in the design above are target design.

## Files

| File | What it is |
| --- | --- |
| [diagram/gap-analysis-aws-architecture.png](diagram/gap-analysis-aws-architecture.png) | Architecture diagram (PNG, 2x) |
| [diagram/gap-analysis-aws-architecture.svg](diagram/gap-analysis-aws-architecture.svg) | Same diagram as a scalable SVG |
| [diagram/build_diagram.py](diagram/build_diagram.py) | Script that regenerates the diagram and runs its layout and sensitive-text checks |
| [Gap-Analysis-Architecture.md](Gap-Analysis-Architecture.md) | Stage-by-stage breakdown: posture inputs, control library, gap scoring, report generation, delivery, data model, security, cost note, build order |
| [gap_scorer.py](gap_scorer.py) | Offline scoring run (standard library only) |
| [tests/](tests/) | Unit tests for the scoring run |
| [examples/](examples/) | Synthetic control matrix, posture, answers, and the question list |
| [FINAL-REPORT.md](FINAL-REPORT.md) | Final report draft for the offline build |
| [LAB-STEPS.md](LAB-STEPS.md) | Engineering lab steps: design, deploy, test, partner test, end-of-program teardown |
| [Partner lab steps](../../non-engineering/Jason-04-Gap-Analysis/LAB-STEPS.md) | The partner's non-engineering lab steps and records, kept current by the partner |

## Regenerate the diagram

```bash
python3 diagram/build_diagram.py --setup          # once: venv + diagrams==0.25.1 (needs rsvg-convert from librsvg)
python3 diagram/build_diagram.py diagram/gap-analysis-aws-architecture
```

The script must print `crossings: 0`, `layout problems: none`, and `sensitive text: none`.

## Notes

- The one-pager follows the 340 Collective `client-onepager-style` standard. The template itself is not copied into this repo.
- Connections show design intent. Nothing is deployed yet, so no line is verified from IaC.
- Pairs with [01 GRC-as-Code Platform](../Faris-01-GRC-as-Code-Platform/README.md) (Security Hub findings) and [06 Evidence Automation](../Maria-06-Evidence-Automation/README.md) (evidence freshness per control can feed the score).
