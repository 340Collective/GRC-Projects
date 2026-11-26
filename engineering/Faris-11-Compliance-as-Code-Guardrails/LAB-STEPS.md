# Compliance-as-Code Guardrails - Lab Steps (engineering)

Write 340 Collective's preventive guardrails as policy-as-code and document the control each one enforces. The rules are written for review first, then built and tested in a temporary `grc-guardrails` stack. 340 Collective is the subject organization.

Track: engineering. You: Faris (ISSM). Partner: Adam (ISSO). Mirror: [non-engineering/Adam-11-Compliance-as-Code-Guardrails/LAB-STEPS.md](../../non-engineering/Adam-11-Compliance-as-Code-Guardrails/LAB-STEPS.md). General guide: [shared/labs/README.md](../../shared/labs/README.md).

## Design

1. Read the [architecture doc](Guardrails-Architecture.md) and agree with Adam at the Day 1 kickoff on the guardrail list and the control each enforces. Adam writes them in REQUIREMENTS.md in his own folder, and Jason reviews them (pass or findings), since you build 11.
2. Draft an OPA/Rego rule for each guardrail that would fail a CloudFormation template before deploy, with a passing and a failing example template written alongside it.
3. Write the matching AWS Config rule definition for each guardrail (managed rule name or custom rule logic) to catch drift after deploy.
4. Outline a Service Control Policy that denies the highest-risk actions, such as stopping CloudTrail, leaving approved Regions, or disabling Security Hub.
5. SCPs are managed only from the management account, outside this pipeline, and the GRC-Engineer seat cannot change Organizations. The SCP stays an outline for the ISSM.
6. Jira path 1: findings reach Jira through the native [Security Hub to Jira Cloud integration](https://docs.aws.amazon.com/securityhub/latest/userguide/jiracloud.html). Guardrail violations reach Jira this way, through their ASFF findings.
7. Do not use the AWS Service Management Connector (AWS retires it after 2027-03-31). Keep any Jira API token out of git: an EventBridge connection keeps it in Secrets Manager (about 0.40 dollars a month; Secrets Manager is on the access model's deny list today, so confirm or raise an access-change PR), and a Lambda that calls Jira reads it from an SSM SecureString parameter under `/grc/`.
8. Check every service in the design against the permissions boundary and the budget-breaker deny list in [shared/access-model/README.md](../../shared/access-model/README.md). Anything outside them needs an access-change PR and a cost check before you build.
9. Plan to stay under 10 dollars a month: CodeBuild minutes and Config rule evaluations are the drivers; keep test runs few.

## Deploy

1. Build in slices, in the build order from the architecture doc. Slice 1 (as built, see [README.md, Build slice 1](README.md#build-slice-1)):
   - the Rego gate, its example inputs, the exception file, and the ASFF findings output in [policy/](policy/), [examples/](examples/) and [exceptions.json](exceptions.json)
   - the AWS managed Config rules in [infrastructure/cloudformation/grc-guardrails.yaml](../../infrastructure/cloudformation/grc-guardrails.yaml)
   - the SCP outline in [SCP-OUTLINE.md](SCP-OUTLINE.md), not deployed, because this account is the organization's management account

   Later slices, each by its own pull request: the CodeBuild gate stage before deploy, the violation reporter Lambda, Config proactive evaluation and custom rules, and CloudWatch alarms.
2. Name every resource `grc-*`, tag KMS keys and APIs `grc-project`, attach the permissions boundary to every `grc-*` role, and put no secrets, emails, or account IDs in the template.
3. Open a pull request to `main` in this repo; Rasheed does the code review (Maria as backup). Paste the `infrastructure/` checks from CONTRIBUTING.md section 4 (cfn-lint clean) in the pull request.
4. Faris gives final approval on his own builds, including 11, and records it as a comment on the pull request, by the exception in [GOVERNANCE.md, Separation of duties](../../GOVERNANCE.md#separation-of-duties). Code review by another engineer and Adam's ISSO validation are still required before merge. After final approval and the merge, deploy the `grc-guardrails` stack from this repo's clean `main` (equal to `origin/main`) with your GRC-Engineer seat, the stack tag `grc-project=11`, and the `RequiredTagKey` and `EnableAccessKeyRule` values the ISSO decided, and wait for `CREATE_COMPLETE`. Then tag that commit `live-YYYY-MM-DD` and push the tag.

## Test

1. Run the gate on the passing and failing example inputs with the commands in [README.md, Run the gate](README.md#run-the-gate): each passing input passes, and each failing input fails with its guardrail ID.
2. After deploy (a human, post-merge step): build a gate input for one failing example with the real account ID in `deploy.account_id`, in a `/tmp` folder only, never in the repo. Run the `data.guardrails.findings` query on it, import the result with `aws securityhub batch-import-findings`, and confirm the finding shows up in Security Hub with the rule ID, resource, commit, and severity, and reaches Jira through path 1.
3. After deploy: a Config rule flags a deliberately non-compliant test resource. The expired exception check is offline: the T5 commands in [README.md, Run the gate](README.md#run-the-gate) show that an expired exception fails the gate again.
4. Prove each control from the architecture doc's security section holds:
   - KMS customer managed key for pipeline artifacts and gate reports.
   - One IAM role per component: CodeBuild can read the source and write reports only; the violation reporter can only call `BatchImportFindings`; the CloudFormation deploy role has no rights to change SCPs or Config.
   - SCPs themselves are managed only from the management account, outside this pipeline.
   - CloudTrail records every SCP, Config rule, and pipeline change.
   - No secrets in templates or logs; gate reports carry rule IDs and resource logical names only.
   - Human approval points: the ISSM merges every change to Rego policies, SCPs, and Config rules after code review by another engineer, Adam's ISSO validation, and his own final approval as a pull request comment (11 is Faris-built; GOVERNANCE.md, Separation of duties), and the ISSO approves every exception with an expiry date.
5. Check the budget's actual spend and record it in FINAL-REPORT.md section 6. If an alert has fired, follow the [running system cost](../../GOVERNANCE.md#running-system-cost) rule.

## Partner test

1. Tell Adam what to test, how to reach it, the synthetic test data, and what done looks like.
2. Adam commits his test results to his own folder, then signs off and validates on the Final report item. Faris gives final approval on his own build as a comment on the pull request (GOVERNANCE.md, Separation of duties).
3. Put the build notes (what was deployed and the test results; no secrets or raw evidence) in FINAL-REPORT.md sections 3 and 7, in the Day 7 pull request.

## End-of-program teardown

1. Not a Day 7 step. After sign-off the stack stays deployed and running in the shared system. Test cleanup is separate: after every test, delete the test data, restored copies, temporary users, and trial-only resources the test made. Run these steps only in the [end-of-program teardown](../../GOVERNANCE.md#end-of-program-teardown).
2. Empty every `grc-*` bucket the stack created, including all object versions and delete markers.
3. Delete the `grc-guardrails` stack from clean `main` and wait for `DELETE_COMPLETE`.
4. Delete the Config rules, and stop the Config recorder if this build turned it on.
5. Record teardown evidence (stack deleted, buckets gone, services off, spend recorded, with no GRC charges after deletion) where the ISSM designates, outside git, and note it on the project item.

## Day 7

Day 7: copy [shared/templates/FINAL-REPORT.md](../../shared/templates/FINAL-REPORT.md), fill it in with what you built and what your tests showed, link the partner's results, and open a pull request. Faris merges it after your partner signs off on the Final report item, Adam validates there, and Faris gives final approval as a comment on the pull request.

## Working with your partner

- Day 1 kickoff: Adam writes REQUIREMENTS.md in his own folder, and Jason reviews it (pass or findings), since you build 11. You and Adam agree on scope.
- Days 2 to 6, build and code review: talk to Adam as needed, or comment on the project item.
- Day 7 sign-off: you commit FINAL-REPORT.md to this folder. Adam commits his results to his own folder, compares them with your report, and signs off on the Final report item ("Accepted by: <first name>", or findings). Adam validates there. Faris gives final approval as a comment on the pull request and merges after it. The build stays deployed and running in the shared system.

**Skills:** Policy-as-code · preventive controls · OPA/Rego · AWS Config · SCP design

**Tools:** Text editor · OPA Playground · AWS Config managed rules documentation · Excel or Google Sheets

**Deliverable:** A set of written Rego rules, Config rule definitions, an SCP outline, and a guardrail-to-control register.

**What it simulates:** A GRC engineer turning compliance requirements into preventive deploy-time controls.

Templates live in this repo's `infrastructure/` folder. The engineer deploys their own project stack from this repo's clean `main` (equal to `origin/main`) after approval, tags the deploy `live-YYYY-MM-DD`, and keeps it running after sign-off (it is removed only in the end-of-program teardown); only the ISSM deploys the shared stacks listed in `infrastructure/README.md`. Nothing deploys from a branch.
