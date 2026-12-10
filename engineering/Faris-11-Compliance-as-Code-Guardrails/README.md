# Compliance-as-Code Guardrails

| Field | Value |
| --- | --- |
| Project | 11 Compliance-as-Code Guardrails |
| Your role | Faris (ISSM), engineer: you design, deploy, test, and hand over to operation; you also run the end-of-program teardown |
| Your partner | Adam (ISSO) |
| Reviewer or validator | Code review: Rasheed, with Maria as backup. Sign-off and validation: Adam, on the Final report item. Final approval: Faris, as a comment on the pull request, by the exception for Faris-built work in [GOVERNANCE.md, Separation of duties](../../GOVERNANCE.md#separation-of-duties). Faris merges after final approval. |
| Phase | Phase 3, 3 points (L) |
| Week | Week 3, Nov 2 to 8, 2026 |
| Jira epic | [GRC-12](https://340collective.atlassian.net/browse/GRC-12) |
| Mirrored folder | [non-engineering/Adam-11-Compliance-as-Code-Guardrails](../../non-engineering/Adam-11-Compliance-as-Code-Guardrails/README.md) |
| Lab guide | [LAB-STEPS.md](LAB-STEPS.md) for this folder, and the general guide [shared/labs/README.md](../../shared/labs/README.md) |

Your part: You turn guardrails into code: Rego rules, Config rules, and an SCP outline. Work with Adam (ISSO): he gives you the guardrail list, then accepts and validates your build on the Final report item. You give final approval on your own build, as a pull request comment (GOVERNANCE.md, Separation of duties).

<details>
<summary>Lab steps summary</summary>

Full steps: [LAB-STEPS.md](LAB-STEPS.md). Mirror: [the other track's lab steps](../../non-engineering/Adam-11-Compliance-as-Code-Guardrails/LAB-STEPS.md).

- Design: 9 steps
- Deploy: 4 steps
- Test: 5 steps
- Partner test: 3 steps
- End-of-program teardown: 5 steps

</details>

<details>
<summary>Working with your partner</summary>

- Day 1 kickoff: Adam writes REQUIREMENTS.md in his own folder, and Jason reviews it (pass or findings), since you build 11. You and Adam agree on scope.
- Days 2 to 6, build and code review: talk to Adam as needed, or comment on the project item.
- Day 7 sign-off: you commit FINAL-REPORT.md to this folder. Adam commits his results to his own folder, compares them with your report, and signs off on the Final report item ("Accepted by: <first name>", or findings). Adam validates there. Faris gives final approval as a comment on the pull request and merges after it. The build stays deployed and running in the shared system.

</details>

<details>
<summary>Jira</summary>

- Epic: [GRC-12](https://340collective.atlassian.net/browse/GRC-12).
- Ask your partner directly or comment on the project item. Jira is for task tracking only. The partner's sign-off and Adam's validation go on the Final report item, and the partner's results are in their own folder. Template and build pull requests merge after code review and final approval, so the stack can deploy. The pull request that finishes the project (FINAL-REPORT.md, `Closes #N`) links the project item and merges only after the sign-off.
- Jira path 1: findings reach Jira through the native [Security Hub to Jira Cloud integration](https://docs.aws.amazon.com/securityhub/latest/userguide/jiracloud.html).

</details>

<details>
<summary>Cost</summary>

CodeBuild build minutes and Config rule evaluations are the drivers; keep test runs few. SCPs have no charge.

Slice 1 estimate: 0 dollars until the `grc-guardrails` stack deploys; nothing deploys from a branch, and the gate runs offline. After deploy, Config bills 0.001 dollars per rule evaluation with no free tier. The three account-level daily rules (GR-03, GR-07) cost about 0.09 dollars a month, GR-08 about 0.03 dollars a month per security group, and GR-01, GR-02 and GR-05 about 0.10 dollars once for the existing resources, then one evaluation per change. The total as deployed by default is about 0.20 to 0.50 dollars a month. The GR-04 rule evaluates every IAM user daily, about 7 dollars a month while the UAR simulation users exist, so it ships off (`EnableAccessKeyRule` false). Slice 1 has no CodeBuild, Lambda, KMS key or bucket.

The program cap is 10 dollars a month for the whole account, with budget alerts at 1, 5, and 10 dollars.

</details>

<details>
<summary>End-of-program teardown</summary>

- Not a Day 7 step. After sign-off the stack stays deployed and running in the shared system. Test cleanup is separate: after every test, delete the test data, restored copies, temporary users, and trial-only resources the test made. Run the steps below only in the [end-of-program teardown](../../GOVERNANCE.md#end-of-program-teardown).
- Empty every `grc-*` bucket the stack created, including all object versions and delete markers.
- Delete the `grc-guardrails` stack from clean `main` and wait for `DELETE_COMPLETE`.
- Delete the Config rules, and stop the Config recorder if this build turned it on.
- Record teardown evidence (stack deleted, buckets gone, services off, spend recorded, with no GRC charges after deletion) where the ISSM designates, outside git, and note it on the project item.

</details>

<details>
<summary>Frameworks covered</summary>

SOC 2 CC8.1 and CC6.6, ISO 27001:2022 A.8.9 and A.8.32, NIST CSF 2.0 PR.PS.

</details>

Where [01](../Faris-01-GRC-as-Code-Platform/README.md) detects and [05](../Maria-05-Policy-Management/README.md) manages policy documents, 11 prevents. Policy-as-code checks written in OPA Rego run in the deploy pipeline and fail the build on any violation, Service Control Policies in AWS Organizations deny non-compliant actions at the account level, and AWS Config custom rules catch anything that drifts after deploy. Every guardrail violation goes to Security Hub as an ASFF finding, so it joins 01's pipeline. It supports SOC 2 CC8.1 (change management) and CC6.6, ISO 27001:2022 A.8.9 (configuration management) and A.8.32 (change management), and NIST CSF 2.0 PR.PS. The gate, the denies, the rule evaluation, and the finding hand-off are automated; the ISSM merges every guardrail change after code review and final approval (GOVERNANCE.md, Separation of duties), and the ISSO approves every exception (REQUIREMENTS.md section 3).

Status: build slice 1 in review (draft): the Rego gate, the Config rules template, and the SCP outline. Not deployed.

![Compliance-as-Code Guardrails AWS architecture](diagram/guardrails-aws-architecture.png)

## Automation moving parts

1. A developer pull request in GitHub, once merged, triggers CodePipeline.
2. A CodeBuild stage synthesizes CloudFormation and runs OPA Rego policies against the template, failing the build on any violation.
3. Passing changes deploy through CloudFormation change sets.
4. Service Control Policies in AWS Organizations deny non-compliant actions at the account level, for example disabling CloudTrail, leaving approved regions, or creating public S3 access.
5. AWS Config proactive and custom rules evaluate resources through a Config custom rule Lambda.
6. Guardrail violations from the build stage and from Config go to Security Hub as ASFF findings, joining 01's pipeline.

## Build slice 1

Slice 1 builds what [REQUIREMENTS.md](../../non-engineering/Adam-11-Compliance-as-Code-Guardrails/REQUIREMENTS.md) section 4 asks for, without the pipeline. This repo has no CodePipeline, and deploys are human steps from clean `main`, so the gate runs on the engineer's machine before deploy. Nothing in slice 1 is deployed.

| REQUIREMENTS.md section 4 | Built in |
| --- | --- |
| 1. Rego policy for each Rego guardrail, with one passing and one failing example | [policy/guardrails.rego](policy/guardrails.rego), the 14 inputs in [examples/](examples/), tests in [policy/guardrails_test.rego](policy/guardrails_test.rego) |
| 2. Config rule for each Config guardrail | [grc-guardrails.yaml](../../infrastructure/cloudformation/grc-guardrails.yaml) (stack `grc-guardrails`) |
| 3. SCP outline that denies the GR-03 and GR-06 actions | [SCP-OUTLINE.md](SCP-OUTLINE.md) |
| 4. Failed gate results become Security Hub findings | [policy/findings.rego](policy/findings.rego) (`data.guardrails.findings`), tests in [policy/findings_test.rego](policy/findings_test.rego) |
| 5. Exceptions from a reviewed file; expired entries ignored | [exceptions.json](exceptions.json) and the exception rules in [policy/guardrails.rego](policy/guardrails.rego) |

### Guardrail map

Each control ID is an ASFF `SecurityControlId` from the [ASFF control matrix](../../non-engineering/Jason-01-GRC-as-Code-Platform/ASFF-Control-Matrix-Indexed.xlsx). The gate severities are proposed for the ISSO to confirm. Config rule severities come from Security Hub.

| ID | Guardrail | Rego gate | Config rule | SCP outline | Control | Gate severity (proposed) |
| --- | --- | --- | --- | --- | --- | --- |
| GR-01 | S3 buckets block public access unless excepted | yes | `grc-guardrails-gr01-s3-public-access` (`S3_BUCKET_LEVEL_PUBLIC_ACCESS_PROHIBITED`) | no | `CCF-NET-04` | HIGH |
| GR-02 | S3 buckets are encrypted at rest (SSE-S3 or SSE-KMS) | yes | `grc-guardrails-gr02-s3-encryption` (`S3_BUCKET_SERVER_SIDE_ENCRYPTION_ENABLED`) | no | `CCF-CRY-05` | MEDIUM |
| GR-03 | CloudTrail stays on; `StopLogging` and `DeleteTrail` denied | no | `grc-guardrails-gr03-cloudtrail-enabled` (`CLOUD_TRAIL_ENABLED`) | yes | `CCF-MON-02` | not in the gate |
| GR-04 | Partial: the gate flags any declared IAM access key; the optional Config rule flags an active key older than one day. Neither confirms that no active key exists. MFA sign-in is not checked here | yes | `grc-guardrails-gr04-iam-access-keys` (`ACCESS_KEYS_ROTATED`, max age 1 day; off by default) | no | `CCF-IAC-10` | MEDIUM |
| GR-05 | Every resource carries a `grc-project` tag | yes | `grc-guardrails-gr05-required-tags` (`REQUIRED_TAGS`) | no | `CCF-AST-03` | LOW |
| GR-06 | Resources deploy only in approved regions (us-east-1) | yes | none required | yes | `CCF-CLD-09` | MEDIUM |
| GR-07 | Root user has MFA and no access keys | no | `grc-guardrails-gr07-root-mfa` (`ROOT_ACCOUNT_MFA_ENABLED`), `grc-guardrails-gr07-root-access-key` (`IAM_ROOT_ACCESS_KEY_CHECK`) | no | `CCF-IAC-16` | not in the gate |
| GR-08 | Security groups do not allow 0.0.0.0/0 or ::/0 on SSH (22) or RDP (3389) | yes | `grc-guardrails-gr08-sg-admin-ports` (`VPC_SG_PORT_RESTRICTION_CHECK`) | no | `CCF-NET-04.1` | HIGH |

Readings where the requirements are silent or open:

- GR-04 covers the access key part only. The gate flags any `AWS::IAM::AccessKey` a template declares, including an inactive one. The `grc-guardrails-gr04-iam-access-keys` rule (`ACCESS_KEYS_ROTATED`, max age 1 day) flags only an active key older than one day, so it does not show that no active key exists. Neither layer checks MFA sign-in (the F1 wording on #184). MFA sign-in is enforced by the `grc-require-mfa` policy in [shared/access-model/README.md](../../shared/access-model/README.md).
- GR-05 requires a `grc-project` tag, as ISSO decision F2 on #184 set it (2026-12-07). An `owner` tag no longer satisfies it. The key is one Rego constant and the `RequiredTagKey` template parameter, which allows only `grc-project` (`AllowedValues`), so both layers enforce the same key. In an offline dry run with the `grc-project` key, 12 of the 15 templates in `infrastructure/cloudformation/` fail GR-05, with 263 resources without the tag. `grc-foundation.yaml`, `grc-guardrails.yaml` and `grc-uar-sim-base.yaml` pass. The same dry run with the `owner` key on `main` gave 13 failing templates and 299 resources.
- GR-06 uses us-east-1, the proposed list. The ISSM decided on 2026-11-26 that us-east-1 is the approved region ([decision on #207](https://github.com/340Collective/GRC-Projects/issues/207#issuecomment-7185982772)), which answers REQUIREMENTS.md open question 1 (finding F7).

### Examples

Every file in [examples/](examples/) is synthetic and was never deployed. Each input has placeholder names only: no bucket names, ARNs, account IDs or person names. Each input is a YAML wrapper `{deploy: {region, stack, commit}, template: <CloudFormation>}`. There is one passing and one failing input for each Rego guardrail (`gr-01-pass` to `gr-08-fail`). GR-05 also has an AWS Backup pair (`gr-05-backup-pass` and `gr-05-backup-fail`). Each failing input breaks only its own guardrail. [examples/t5-expired-exception/exceptions.json](examples/t5-expired-exception/exceptions.json) holds one expired GR-01 exception for acceptance test T5.

### Exceptions

[exceptions.json](exceptions.json) is the live reviewed exception file. It changes only by pull request with the ISSO's approval, and it is empty today:

```json
{"guardrail_exceptions": [
  {"guardrail": "GR-01", "resource": "<stack>/<LogicalId>", "reason": "...", "owner": "<role>", "approver": "ISSO", "approved_on": "YYYY-MM-DD", "expires_on": "YYYY-MM-DD"}
]}
```

- All seven fields must be non-empty strings. REQUIREMENTS.md section 3 names six. `approved_on` is the seventh: the date the ISSO approved the exception, and the 90-day limit counts from it. Section 3 does not name it yet, so the gate requires it until the ISSO updates section 3.
- `resource` is the target key: `<deploy.stack>/<LogicalId>`, or `<deploy.stack>` alone for GR-06. An exception waives a violation only when `guardrail` and `resource` both match.
- `expires_on` is a UTC date and is the last valid day.
- An exception applies only when the UTC run date falls between `approved_on` and `expires_on`, inclusive.
- The gate ignores an entry that has a missing field, a date that does not parse, an `approved_on` after the run date, an `expires_on` before `approved_on`, a date that has passed, or an `expires_on` more than 90 days after `approved_on`. It lists each ignored entry in `data.guardrails.ignored_exceptions` with the reason, and the violation fails the gate again.
- Config does not read this file. An excepted resource stays NON_COMPLIANT in Config and Security Hub, and the exception file is the record that explains it.

### Run the gate

The gate needs OPA v1.22.4, which the ISSM approved on the [build issue](https://github.com/340Collective/GRC-Projects/issues/207). Install it outside the repo and check its SHA-256 before first use:

```sh
mkdir -p /tmp/grc_opa
curl -fsSL -o /tmp/grc_opa/opa https://github.com/open-policy-agent/opa/releases/download/v1.22.4/opa_darwin_arm64_static
echo "e6dfa065844e3a1553d665ccc4a2c0a25d1ca3925f6ed8fbaf0fa1ec2060d2a5  /tmp/grc_opa/opa" | shasum -a 256 -c
chmod 0755 /tmp/grc_opa/opa
/tmp/grc_opa/opa version
```

On Linux amd64, download `opa_linux_amd64_static` instead and check it against `35e3b352e715e80624ead6c89930d8585f6f7d94cdc409eb2a9fe36620dcccba` with `sha256sum -c`. OPA runs offline only: no server and no remote bundles.

From this folder:

```sh
/tmp/grc_opa/opa fmt --list --fail policy
/tmp/grc_opa/opa check --strict policy
/tmp/grc_opa/opa test policy examples -v
for f in examples/gr-*/input.yaml; do echo "== $f"; /tmp/grc_opa/opa eval --fail-defined --format raw -d policy -d exceptions.json -i "$f" 'data.guardrails.deny[_].msg'; echo "exit $?"; done
/tmp/grc_opa/opa eval --fail-defined --format raw -d policy -d examples/t5-expired-exception/exceptions.json -i examples/gr-01-fail/input.yaml 'data.guardrails.deny[_].msg'
/tmp/grc_opa/opa eval --format raw -d policy -d examples/t5-expired-exception/exceptions.json -i examples/gr-01-fail/input.yaml 'data.guardrails.ignored_exceptions'
```

Expected results:

- `fmt` and `check` print nothing.
- `opa test` reports `PASS: 34/34`.
- In the loop, each `*-pass` input exits 0 with no message, and each `*-fail` input exits 1 with one message per failing resource. Each message starts with its own guardrail ID, for example `GR-01 ExampleBucket: ...`. `gr-05-backup-fail` gives two GR-05 messages, one for the plan and one for the vault.
- With the T5 file loaded, `gr-01-fail` fails on GR-01 again, and `ignored_exceptions` lists the entry with the reason `expired`.

To gate a real template, wrap it as `{deploy: {region, stack, commit}, template: ...}` in a `/tmp` folder, never in the repo. Adding `deploy.account_id` makes `data.guardrails.findings` return one ASFF finding per failure, with the guardrail ID, resource, commit, and severity.

### Not built in slice 1

| Item | Why it waits |
| --- | --- |
| CodePipeline and CodeBuild gate stage | This repo has no pipeline; deploys are human steps from clean `main` |
| Violation reporter Lambda | The engineer imports gate findings after deploy |
| Config proactive evaluation and custom Lambda rules | Managed rules cover every Config guardrail in REQUIREMENTS.md |
| Gate-report bucket and KMS key | Gate reports stay in `/tmp`; nothing to store yet |
| DynamoDB exceptions table | The exception file in Git is the source of truth |
| CloudWatch alarms | No pipeline produces gate failures to alarm on yet |
| Deployed SCPs | This account is the organization's management account, so SCPs cannot apply to it |

## 340 Collective testbed

340 Collective's real AWS infrastructure is the environment this design is validated against. The gate runs on 340 Collective's existing GitHub to CloudFormation deploy path, and the SCP layer targets its AWS Organization. Validation uses deliberately non-compliant test templates in a sandbox account. No client data, account identifiers, or resource names are published in this repo.

## Files

| File | What it is |
| --- | --- |
| [diagram/guardrails-aws-architecture.png](diagram/guardrails-aws-architecture.png) | Architecture diagram (PNG, 2x) |
| [diagram/guardrails-aws-architecture.svg](diagram/guardrails-aws-architecture.svg) | Same diagram as a scalable SVG |
| [diagram/build_diagram.py](diagram/build_diagram.py) | Script that regenerates the diagram and runs its layout and sensitive-text checks |
| [Guardrails-Architecture.md](Guardrails-Architecture.md) | Stage-by-stage breakdown: pipeline, policy gate, deploy, organization guardrails, runtime rules, findings, data model, security, cost note, build order |
| [LAB-STEPS.md](LAB-STEPS.md) | Engineering lab steps: design, deploy, test, partner test, end-of-program teardown |
| [Partner lab steps](../../non-engineering/Adam-11-Compliance-as-Code-Guardrails/LAB-STEPS.md) | The partner's non-engineering lab steps and records, kept current by the partner |
| [policy/](policy/) | The Rego gate (`guardrails.rego`), the ASFF findings (`findings.rego`), and their unit tests |
| [examples/](examples/) | Synthetic passing and failing gate inputs for each Rego guardrail, and the T5 expired-exception sample |
| [exceptions.json](exceptions.json) | The live reviewed exception file the gate reads (empty today) |
| [SCP-OUTLINE.md](SCP-OUTLINE.md) | SCP outline for GR-03 and GR-06, not deployed |
| [../../infrastructure/cloudformation/grc-guardrails.yaml](../../infrastructure/cloudformation/grc-guardrails.yaml) | The Config rules template (stack `grc-guardrails`), not deployed |

## Regenerate the diagram

```bash
python3 diagram/build_diagram.py --setup          # once: venv + diagrams==0.25.1 (needs rsvg-convert from librsvg)
python3 diagram/build_diagram.py diagram/guardrails-aws-architecture
```

The script must print `crossings: 0`, `layout problems: none`, and `sensitive text: none`.

## Notes

- Approvers: the ISSM merges every change to the Rego policies, SCPs, and Config rules after code review by another engineer, Adam's ISSO validation, and his own final approval as a pull request comment (11 is Faris-built; GOVERNANCE.md, Separation of duties), and the ISSO approves each time-boxed exception. A developer cannot waive a failing check on their own change.
- OPA and Rego have no AWS or vendor icon in the diagram package, so the policy gate is drawn as the CodeBuild icon labelled "OPA, Rego checks".
- SCPs: this account is the organization's management account, and SCPs do not apply to it ([shared/access-model/README.md](../../shared/access-model/README.md#known-gaps), Known gaps). The SCP layer is planned only, in [SCP-OUTLINE.md](SCP-OUTLINE.md), while the gate and the Config rules work in this single account.
- The Rego rules are in [policy/](policy/), the SCP JSON is in [SCP-OUTLINE.md](SCP-OUTLINE.md), and the Config rules are in [grc-guardrails.yaml](../../infrastructure/cloudformation/grc-guardrails.yaml). The architecture doc's policy names are the target design; [Build slice 1](#build-slice-1) lists what is built.
- Connections show design intent. Nothing is deployed yet, so no line is verified from IaC.
- Pairs with [01 GRC-as-Code Platform](../Faris-01-GRC-as-Code-Platform/README.md) (findings join its Security Hub pipeline), [05 Policy Management](../Maria-05-Policy-Management/README.md) (written policy that these checks enforce), and [04 Gap Analysis](../Rasheed-04-Gap-Analysis/README.md) (preventive controls score as met).
