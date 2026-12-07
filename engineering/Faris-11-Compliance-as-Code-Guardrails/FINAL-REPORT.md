# Final report: 11 Compliance-as-Code Guardrails

Status: DRAFT. Project 11 is built offline only. Nothing is deployed, and no AWS call was made for this report. Every live test, deploy, and Security Hub import result below is a placeholder to fill in after deploy.

Builder: ISSM. Partner: ISSO. Code reviewer: ISSE, with the Automation Engineer as backup. Build week: Phase 3, Nov 2 to 8, 2026. Jira epic: to be added. Jira task: to be added.

Merge condition: this report merges only after the partner's sign-off ("Accepted by", or findings) and the ISSO's validation are recorded on the Final report item #103. The ISSM's final approval is recorded as a comment on the pull request that carries this report.

## 1. Summary

Project 11 is built offline only. Build slice 1 is merged to `main` as pull request #216 (merge commit d62a6c1, from head d130165). It builds requirements 1 to 5 in section 4 of the ISSO's requirements. It deploys nothing. Slice 1 contains:

- A Rego gate (OPA v1.22.4) for GR-01, GR-02, GR-04, GR-05, GR-06 and GR-08. A failing input exits 1 and prints one message per violation, starting with the guardrail ID.
- An AWS Config rules template, [grc-guardrails.yaml](../../infrastructure/cloudformation/grc-guardrails.yaml). It holds eight AWS managed Config rules for GR-01, GR-02, GR-03, GR-04, GR-05, GR-07 (two rules) and GR-08. The GR-04 rule is off by default. Turned on, it adds about 7 dollars a month while the UAR simulation users exist.
- An SCP outline for GR-03 and GR-06, in [SCP-OUTLINE.md](SCP-OUTLINE.md). It is an outline only. The account is the organization's management account, and SCPs do not apply to it. The ISSM accepted the outline-only approach on 2026-11-26.
- ASFF finding output for each failed gate result, when the run supplies an account ID and a commit.
- An exception file, empty today. An exception applies only from `approved_on` through `expires_on`, inclusive, and the 90-day limit counts from `approved_on`.

Controls covered (ASFF `SecurityControlId` values from the ASFF control matrix): CCF-NET-04 (GR-01), CCF-CRY-05 (GR-02), CCF-MON-02 (GR-03), CCF-IAC-10 (GR-04), CCF-AST-03 (GR-05), CCF-CLD-09 (GR-06), CCF-IAC-16 (GR-07), CCF-NET-04.1 (GR-08).

Review record so far: the ISSE approved head d130165 on 2026-11-30, after two rounds of requested changes that the builder fixed. The ISSO validated d130165 on 2026-11-30 with conditions. The conditions are in section 8.

## 2. Before (manual)

No manual baseline was recorded. The record does not measure how long these checks took by hand, so this report states no time saving.

## 3. After (automated)

- Gate: runs offline on the engineer's machine with `opa eval --fail-defined` before deploy. The repo has no CI and no pipeline, so slice 1 has nothing that runs the gate on each change.
- Config rules: the periodic rules (GR-03, GR-04, GR-07, GR-08) run daily. The other rules evaluate when a resource changes. The rules use the account's existing Config recorder, which does not record IAM resources, so the GR-04 rule may need a recorder change before it works.
- Findings: Config results reach Security Hub through its native integration. Gate findings reach Security Hub only when the engineer imports them after deploy. Nothing imports them automatically in slice 1.
- Notifications: none in slice 1. The violation reporter is not built.

## 4. Metrics

Builder's offline checks, run on head d130165 (full output is in the pull request body of #216):

| Check | Result |
| --- | --- |
| OPA unit tests (`opa test policy examples -v`) | 34 of 34 pass |
| `opa fmt --list --fail` and `opa check --strict` | No output (pass) |
| Gate on the synthetic examples | Each failing input exits 1 with its guardrail ID. Each passing input exits 0 with no output. |
| cfn-lint 1.57.2 on all 15 templates in `infrastructure/cloudformation/` | No output (pass) |
| `validate_policies.py --skip-aws` | `RESULT: all checks passed` |
| Template size, `grc-guardrails.yaml` | 8,720 bytes, under the 51,200 byte limit |

The builder ran read-only AWS template validation on `d130165`; it exited 0. No stack was deployed. This report made no AWS call.

Offline dry run: 13 of the 15 templates would fail GR-05 today, because no current stack uses the `owner` tag. This is open finding F2 (section 7).

Live metrics, to fill after deploy:

| Metric | Result |
| --- | --- |
| Config rule evaluations after first run | To fill after deploy |
| Resources NON_COMPLIANT on first run, by guardrail | To fill after deploy |
| Gate findings imported to Security Hub | To fill after deploy |
| Time to remediate a deliberate violation | To fill after deploy |

Acceptance tests (from the ISSO's requirements, section 5):

| Test | Offline result (ISSO validation, 2026-11-30) | Live result |
| --- | --- | --- |
| T1 failing examples | Met offline | Not run (nothing deployed) |
| T2 passing examples | Met offline | Not run (nothing deployed) |
| T3 Config rules match section 2 | Met, with a condition: the GR-04 rule ships off | To fill after deploy |
| T4 SCP outline | Met, outline only | Not applicable (not deployed) |
| T5 expired exception | Met offline | Not applicable |
| T6 Config flags a deliberate violation (proposed, not yet in requirements) | Not applicable | To fill after deploy |
| T7 gate finding appears in Security Hub with rule ID, resource, commit, and severity (proposed, not yet in requirements) | Not applicable | To fill after deploy |

## 5. Evidence

- Build pull request #216, merged. Head d130165 (full SHA d130165bd113af204bf76c718624fce04cf2b423). Its "Tests run" section holds the command output for d130165.
- ISSE code review: approval on #216, 2026-11-30, head d130165.
- ISSO validation: comment on #216, 2026-11-30, head d130165, with conditions.
- ISSM final approval: comment on #216, 2026-12-05, head d130165.
- Requirements change: pull request #238 (merged 2026-12-04) adds `approved_on` to the ISSO's exception record in section 3 of the requirements.
- Live evidence: none yet. Sanitized live evidence, redacted screenshots, and the hash manifest are to be added after deploy.

## 6. Cost

- Build cost: 0 dollars. Nothing was deployed.
- Actual AWS spend during the build week: to fill in from billing after deploy. It was not checked for this draft.
- Expected after deploy, with the default rules: about 0.20 to 0.50 dollars a month, at 0.001 dollars per Config rule evaluation. With the GR-04 rule on: about 7 dollars a month more, while the UAR simulation users exist. The program cap is 10 dollars a month for the whole account.

## 7. Test cleanup and handover

Test cleanup: none yet. No live test has run. Test data, restored copies, and temporary resources are to be listed here after each live test, per CONTRIBUTING.md.

What stays running after sign-off: the Config rules from `grc-guardrails.yaml`, once deployed. Schedule: the periodic rules run daily. Expected monthly cost: see section 6. Deploy date and `live-YYYY-MM-DD` tag: to fill in after deploy. The end-of-program teardown steps are in [LAB-STEPS.md](LAB-STEPS.md), and they run only at the end of the program.

Open before deploy:

- ISSO decisions F1 and F2, recorded on #184. F1 is the GR-04 clause on IAM Identity Center. F2 is the `owner` tag key, which 13 of the 15 templates fail today. The ISSO has not decided either one.
- GR-04 rule: it ships off. The ISSO must decide whether to turn it on, turn it on after the UAR simulation users are removed, or record a deviation.
- T6 and T7 are proposed, but not yet in the requirements (finding F3).

Internal Auditor's requirements review (pass or findings, recorded on #184 on 2026-11-21): findings F1 to F8, with no pass. F7 is answered by the ISSM's decisions on 2026-11-26 (region us-east-1 and the SCP outline). F8 (trail evidence not on file) is to be recorded in the ISSO's foundation results. F1 and F2 stay open.

### Not built in slice 1

These items come from the "Not built in slice 1" section of [the project README](README.md).

| Item | Why it waits |
| --- | --- |
| CodePipeline and CodeBuild gate stage | This repo has no pipeline; deploys are human steps from clean `main` |
| Violation reporter Lambda | The engineer imports gate findings after deploy |
| Config proactive evaluation and custom Lambda rules | Managed rules cover every Config guardrail in the requirements |
| Gate-report bucket and KMS key | Gate reports stay in `/tmp`; nothing to store yet |
| DynamoDB exceptions table | The exception file in Git is the source of truth |
| CloudWatch alarms | No pipeline produces gate failures to alarm on yet |
| Deployed SCPs | This account is the organization's management account, so SCPs cannot apply to it |

## 8. Sign-off

- Partner results: to be added. The ISSO writes them in the partner's own folder. That file does not exist yet.
- Sign-off on the Final report item #103 ("Accepted by", or findings): to be added by the ISSO. Not recorded.
- Validation: the ISSO validated d130165 on 2026-11-30 with five conditions, recorded on #216. Condition 1: nothing is deployed, so live Config results and the Security Hub import are not validated. Condition 2 (validate-template not yet run) and condition 4 (test output for d130165 missing from the pull request body) were addressed by the ISSM on 2026-12-04. The ISSO has not recorded a re-validation. Condition 3: F1 and F2 are open. Condition 5 is closed by #238. The validation is to be recorded on #103 before merge.
- Code review: the ISSE approved d130165 on 2026-11-30, after the requested changes were fixed in commits d6d1004 and d130165.
- Final approval of the build: the ISSM, 2026-12-05, comment on #216, for head d130165. Final approval of this report: to be recorded as a comment on the pull request that carries it.
- Phase 3 assessment: tracked on #123; no assessment result is recorded there yet. The assessment merged as PR #257 on 2026-12-07 and refs #123. Its body records four findings (P3-01 to P3-04). The live results and this report's sign-off stay pending.
