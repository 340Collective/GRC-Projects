# Final report: 01 GRC-as-Code Platform

Status: DRAFT. Not deployed, not tested live, not signed off, not validated. Every deploy, test, and verification result below is a placeholder to fill in after the stack is deployed and tested.

The engineer writes this report: what was built and what the builder's tests showed. It is due on day 7 of the build week. The partner's results are not in this report. They live in the partner's own folder, and section 8 links to them. Sanitized content only: no account IDs, ARNs, emails, secrets, or raw evidence (see the data rules in [CONTRIBUTING.md](../../CONTRIBUTING.md)).

Engineer: ISSM (builder). Partner: Internal Auditor. Build week: Week 1, foundation (Oct 19 to 25, 2026); Week 2, 01 platform (Oct 26 to Nov 1, 2026). Jira epic: to be added.

Project item: #29. Final report item: #63. Shared foundation final report item: #49.

## 1. Summary

Project 01 has two parts. The shared foundation is the base every later `grc-*` stack uses. The 01 platform is the GRC-as-Code pipeline that turns AWS Security Hub findings into one ASFF finding per event, routes them through EventBridge, and records them in a DynamoDB dedup table.

What is on `main` today:

- The shared foundation template, `infrastructure/cloudformation/grc-foundation.yaml`, merged in #177. Its key policy principal uses the hardcoded `aws` partition. Pull request #213 changes that line to `AWS::Partition`, and it is open with changes requested by the ISSE reviewer. It is not on `main`.
- The 01 platform template, `infrastructure/cloudformation/grc-platform.yaml`, merged in #179. This is the core slice. The Jira creator Lambda is in the template, but Jira is off by default: with `JiraSiteUrl` empty, the Lambda makes no Jira call and reads no SSM parameter.
- The 01 design documents and lab steps in this folder.

What is in flight and not on `main`:

- The deferred Jira slice, issue #219. It adds an atomic claim on the DynamoDB dedup table before any Jira call, a recorded uncertain outcome with no blind retry, and a unit test set that runs inside the folder. No pull request is open for it. The branch `feat/01-jira-slice` exists on origin only.

Deferred, not built in this build:

- The Jira approval webhook loop (API Gateway with a Step Functions wait state).
- The SLA-breach cron.
- The Jira project-event path.

Known gaps and limits:

- `grc-platform` is not deployed.
- Jira is off by default. Tickets are not created until `JiraSiteUrl` and the token parameter are set and the Jira slice is merged.
- The approval webhook and the SLA-breach cron are deferred.
- The partner's 01 requirements file, `REQUIREMENTS.md` in the Internal Auditor's folder, is missing from `main`. The foundation requirements are in `FOUNDATION-REQUIREMENTS.md` in this folder.
- Nothing live has been tested.

Status against the GOVERNANCE.md build rule: the build is not complete. This report is a draft for the partner and the ISSO to review before the stack is deployed and tested.

## 2. Before (manual)

Steps by hand: [to fill in]. Time per cycle: [to fill in after measurement]. Who did it: [to fill in].

## 3. After (automated)

What runs now, once deployed:

- Security Hub findings are normalized to ASFF and sent through EventBridge to the platform's handler.
- The handler records each finding in the DynamoDB dedup table, so a repeated finding does not create a second record.
- Jira is off. Nothing is sent to Jira until the Jira slice is merged and the Jira settings are set.

Frequency and recipients: to fill in after deploy. Jira ticket creation for HIGH and CRITICAL findings applies only after the Jira slice is merged and enabled.

## 4. Metrics

Time saved, control coverage, findings caught, and time to remediate, from the builder's tests.

- Time saved: [to fill in after deploy]
- Control coverage (ASFF `SecurityControlId` values, and SOC 2 CC1 to CC9 mapping): [to fill in after deploy]
- Findings caught in test: [to fill in after deploy]
- Time to remediate: [to fill in after deploy]

## 5. Evidence

Links to sanitized evidence (redacted screenshots, summary tables) plus the hash manifest.

- Sanitized evidence: [to fill in after deploy]
- Hash manifest: [to fill in after deploy]
- Test output: [to fill in after deploy]

## 6. Cost

Actual AWS spend during the build week: [to fill in after deploy].

The design estimate in the 01 README is about 75 to 120 dollars a month if Config, Security Hub, GuardDuty, and Inspector all stay on. The running system is kept in cheap mode, and the program cap is 10 dollars a month. The estimate is from design, not from a bill.

## 7. Test cleanup and handover

Test artifacts deleted (test data, restored copies, temporary users, trial-only resources): [to fill in after deploy].

What stays running in the shared system: the `grc-platform` stack, once deployed. Stack schedules, expected monthly cost: [to fill in after deploy]. The end-of-program teardown steps are in [LAB-STEPS.md](LAB-STEPS.md).

## 8. Sign-off

Partner results: the Internal Auditor writes the results in `non-engineering/Jason-01-GRC-as-Code-Platform/RESULTS.md`. Link: [to be added after the partner commits it].

Sign-off: the Internal Auditor's pass or findings record on #63. Link: [to be added].

Validation: the ISSO's validation comment on #63, added before merge. Link: [to be added].

Final approval: the ISSM, recorded as a comment on the pull request, by the exception in GOVERNANCE.md. Link: [to be added].

Phase assessment: the Internal Auditor's phase assessment item, when it exists. Link: [to be added].
