# Final report: Shared foundation (part of 01 GRC-as-Code Platform)

Engineer: ISSM. Partner: ISSO, who also validates. Build week: Week 1, Oct 19 to 25, 2026 (Phase 1). Jira epic: GRC-30.

This is the foundation's report. The 01 platform's report is `FINAL-REPORT.md` in this folder (pull request #225), under its own Final report item, #63.

Status: draft. The template is merged (#177), but the foundation stack is not deployed: a read-only check on 2026-11-26 (UTC) found no stack. Every deploy, test, and verification result below is marked **[PLACEHOLDER]**, to fill in after the deploy. Nothing in this draft is a test result, a sign-off, or an approval.

## 1. Summary

What was built: one CloudFormation template, [infrastructure/cloudformation/grc-foundation.yaml](../../infrastructure/cloudformation/grc-foundation.yaml), merged into `main` by pull request #177 on 2026-11-07 (template commit 5eb491a). It defines the two things every later `grc-*` build reuses, from [FOUNDATION-REQUIREMENTS.md](FOUNDATION-REQUIREMENTS.md):

- The foundation key: one customer managed KMS key with automatic rotation on, tagged `grc-project` (value `foundation`), with an alias that starts with `alias/grc-`. Its key policy hands access control to IAM, so the access model's tag-based grants decide who can use it (FR-11 to FR-15).
- The temporary evidence bucket pattern, and one bucket made from it for the foundation test. The bucket is named `grc-evidence-*`, with versioning on, all four Block Public Access settings on, ACLs off (bucket owner enforced), and default encryption SSE-KMS with the foundation key. It has no Object Lock. Lifecycle rules expire current objects after 30 days, noncurrent versions after 7 days, and incomplete multipart uploads after 1 day (FR-19 to FR-25). S3 Bucket Key is off by default, through the one parameter, `EnableBucketKey`, as the ISSO asked at kickoff.

The template creates no IAM resource and no CloudTrail resource, and it does not change the access model (FR-16, FR-17). The key and the bucket both have DeletionPolicy and UpdateReplacePolicy `Delete` (FR-26), so the stack leaves nothing behind when it is deleted.

Controls, as mapped in FOUNDATION-REQUIREMENTS.md section 3 (ASFF `SecurityControlId`):

| Area | ASFF `SecurityControlId` | Requirements |
| --- | --- | --- |
| Key and encryption | `CCF-CRY-09`, `CCF-CRY-05` | FR-11 to FR-15, FR-22, FR-24 |
| Bucket baseline, retention, disposal | `CCF-CFG-02`, `CCF-DCH-18`, `CCF-DCH-21` | FR-9, FR-21, FR-25, FR-28 |
| Access | `CCF-IAC-21`, `CCF-IAC-06` | FR-29 to FR-31 |
| Event logs (the account trail stays as it is) | `CCF-MON-02`, `CCF-MON-08` | FR-16 to FR-18 |
| Change control and roles | `CCF-CHG-01`, `CCF-CHG-02`, `CCF-CHG-02.2`, `CCF-HRS-11`, `CCF-CPL-02`, `CCF-HRS-03`, `CCF-PRM-05`, `CCF-RSK-03` | FR-1 to FR-10, FR-34 |

Whether each control operates depends on the deploy and the tests below.

Pull request #213 is open and not merged, and it is not deployed. It takes the key policy principal from `AWS::Partition` (the fix this report's section 4 flags) and adds a versioned, private staging bucket for Lambda packages (FR-35). The ISSO validated #213 at head 321685e on 2026-11-28 ([comment](https://github.com/340Collective/GRC-Projects/pull/213#issuecomment-7233810211)). The ISSE approved head 321685e on 2026-11-30 ([review](https://github.com/340Collective/GRC-Projects/pull/213#pullrequestreview-6105583443)). The sections 4 to 6 figures describe the template on `main` at 1788670, not #213, unless they say otherwise.

## 2. Before (manual)

Before the foundation there was no shared key and no shared evidence bucket pattern. Each project's LAB-STEPS asks for its own customer managed key ([GOVERNANCE.md](../../GOVERNANCE.md#running-system-cost), Running system cost). The only existing evidence bucket template, `compliance-evidence`, is an older pattern: SSE-S3, and not named `grc-*` (FOUNDATION-REQUIREMENTS.md section 6, item 9). Doing this by hand would mean setting encryption, versioning, public access, and lifecycle on each bucket in the console, which this program does not allow (GOVERNANCE.md, Principles).

**[PLACEHOLDER]** Time for a manual setup, if the ISSM measures one. The builder did not time a manual setup.

## 3. After (automated)

- What runs: the stack has no schedule, function, or alarm. S3 applies the three lifecycle rules by itself, and KMS rotates the key yearly by default.
- How it deploys: the ISSM deploys it from clean `main` with his `GRC-Engineer` seat, through a CREATE change set ([infrastructure/README.md](../../infrastructure/README.md), Deploy sequence). **[PLACEHOLDER]** Deploy date, deployed `main` commit, change set summary, and `live-YYYY-MM-DD` tag.
- How later builds use it: they can use the foundation key instead of creating their own (GOVERNANCE.md, Running system cost), and they copy the bucket pattern into their own templates (the description of the template's bucket output).
- Who is notified: nobody, by this stack. The account budget alerts cover cost (GOVERNANCE.md, Cost guardrails).

## 4. Metrics

From the builder's checks on `main` at 1788670, 2026-11-26 (UTC):

| Metric | Result |
| --- | --- |
| Template lint | cfn-lint 1.57.2 (the version `infrastructure/README.md` pins): no output |
| Template validation | `validate-template`: no error. One parameter, `EnableBucketKey`, default `"false"`. No capabilities needed |
| Template size | 4,882 of 51,200 bytes |
| Hardcoded account ID | None. The template takes the account from `AWS::AccountId` |
| Secrets and identifier pattern (CONTRIBUTING.md section 4, check 3, run on the template file) | One hit, the key policy principal: an ARN pattern built from `AWS::AccountId`, which the `infrastructure/` exception allows. It hardcodes the `aws` partition, and CONTRIBUTING.md says new templates should take the partition from `AWS::Partition` |
| Resources | 3: one KMS key, one alias, one bucket. No IAM or CloudTrail resources |
| Stack state | Not deployed (`describe-stacks`: the stack does not exist) |
| Findings caught, time to remediate | Not applicable: the foundation raises no findings |
| Time saved | **[PLACEHOLDER]** |

Requirement status (FR numbers from FOUNDATION-REQUIREMENTS.md):

| Status | Requirements | Basis |
| --- | --- | --- |
| Met in the merged template or in #177, evidence still needed after deploy | FR-1, FR-2, FR-4, FR-11 to FR-14, FR-16, FR-17, FR-19 to FR-23, FR-25, FR-26, FR-31 | Template content and #177. FR-4: #177 pastes the four `infrastructure/` checks. FR-17: #177 changed only the foundation template and the stack map |
| Open in the review chain | FR-3, FR-5, FR-6 | FR-3: #177 has no approving code review (the only blocking review was dismissed). The ISSE's review of the current template is on #213: approved 9680232 on 2026-11-26 ([review](https://github.com/340Collective/GRC-Projects/pull/213#pullrequestreview-6079804318)), then approved head 321685e on 2026-11-30 ([review](https://github.com/340Collective/GRC-Projects/pull/213#pullrequestreview-6105583443)). #213 is not merged, so FR-3 stays open until it is. FR-5: the template holds no secrets, emails, or account IDs, but #177 says its secrets and identifier check was not run, so the output FR-5 asks for is not on the pull request. FR-6: no final approval is recorded |
| Need the deploy or the tests | FR-7 to FR-10, FR-15, FR-18, FR-24, FR-27, FR-29, FR-30, FR-32, FR-34 | **[PLACEHOLDER]** Results from the deploy, tests T-1 to T-5, and walkthrough P-1 |
| End of program | FR-28, FR-33 | The end-of-program teardown |

## 5. Evidence

Builder's checks (read-only, sanitized):

```text
$ cfn-lint infrastructure/cloudformation/grc-foundation.yaml        (cfn-lint 1.57.2)
(no output, exit 0)
$ aws cloudformation validate-template --template-body file://infrastructure/cloudformation/grc-foundation.yaml --profile 340collective --region us-east-1
(exit 0) one parameter, EnableBucketKey, default "false"; no capabilities returned
$ aws cloudformation describe-stacks --stack-name grc-foundation --profile 340collective --region us-east-1
ValidationError: Stack with id grc-foundation does not exist   (exit 254)
$ wc -c < infrastructure/cloudformation/grc-foundation.yaml
4882
```

After the deploy, each item below is a sanitized screenshot or output, with no account ID, ARN, or bucket name:

- **[PLACEHOLDER]** Change set summary and the two matching commit hashes (FR-7).
- **[PLACEHOLDER]** `CREATE_COMPLETE` (FR-8), drift `IN_SYNC` (FR-9), and the tag in the tag list (FR-10).
- **[PLACEHOLDER]** Key tags, alias, rotation, and key policy (FR-12 to FR-15).
- **[PLACEHOLDER]** The account trail logging after the deploy, the deploy events, and the KMS event for the test write (FR-16, FR-18).
- **[PLACEHOLDER]** Bucket versioning, public access, encryption, Object Lock, and lifecycle settings (FR-20 to FR-23, FR-25), and the test object's properties (FR-24).
- **[PLACEHOLDER]** The engineer seat as the deploy caller, with the permissions boundary and MFA (FR-29, FR-30), and us-east-1 (FR-32).
- **[PLACEHOLDER]** Hash manifest: the T-3 manifest entry and a fresh hash of the downloaded test object, matching (FR-27). The sanitized manifest goes on the project item. Raw evidence stays in the evidence bucket.

## 6. Cost

Actual AWS spend during the build week: no foundation resource existed then, because the template merged on 2026-11-07 and the stack is not deployed. **[PLACEHOLDER]** The budget's actual figure after the deploy (test T-5).

Expected: about 1 dollar a month for the key (1 dollar per key per month, prorated hourly, with 20,000 KMS requests a month free), plus a few cents of S3 for test objects (FOUNDATION-REQUIREMENTS.md section 4). At kickoff the ISSO accepted that the foundation adds about 1 dollar a month.

## 7. Test cleanup and handover

Test artifacts: **[PLACEHOLDER]** Delete the T-1 test object and all its versions once the evidence is captured (FOUNDATION-REQUIREMENTS.md section 5). No temporary users or trial-only resources are planned.

What stays running in the shared system:

- Stack: `grc-foundation`, in us-east-1, for the whole program. It is the last `grc-*` project stack deleted (FR-33). **[PLACEHOLDER]** Running since (the `live-YYYY-MM-DD` tag).
- Schedules: none. S3 lifecycle rules and yearly key rotation run by themselves.
- Expected monthly cost: about 1 dollar.

The end-of-program teardown steps are in [LAB-STEPS.md](LAB-STEPS.md) and in [FOUNDATION-REQUIREMENTS.md](FOUNDATION-REQUIREMENTS.md) section 5: empty the bucket (every version and delete marker), delete the stack from clean `main` after every other `grc-*` project stack, and let the key wait out its pending deletion window.

## 8. Sign-off

Requirements acceptance: the ISSO accepted FOUNDATION-REQUIREMENTS.md with conditions on the foundation project item, #27 (2026-10-19).

Partner results: [non-engineering/Adam-Foundation/RESULTS.md](../../non-engineering/Adam-Foundation/RESULTS.md). The ISSO writes it; the engineer does not. So far it holds only the template headings. **[PLACEHOLDER]**

Sign-off: **[PLACEHOLDER]** Link to the ISSO's comment on the Final report item, #49 ("Accepted by: <first name>", or findings). This comes after the deploy and the tests.

Validation: **[PLACEHOLDER]** Link to the ISSO's validation comment on #49. Add it before merge.

Final approval: **[PLACEHOLDER]** The ISSM records final approval on this pull request, as a comment, by the exception in GOVERNANCE.md. That is not given yet. FR-6 separately requires the ISSO's approval before the deploy, as a comment on #49. The ISSO's conditional approval of `grc-foundation` is on #49, dated 2026-11-28 ([comment](https://github.com/340Collective/GRC-Projects/issues/49#issuecomment-7243990538)). Its four conditions are not all met, so this report does not treat the stack as approved for creation.

Phase assessment: the Internal Auditor's [Phase 1 assessment](../../non-engineering/Jason-04-Gap-Analysis/assessments/P1-assessment.md) (PR #190, phase assessment item #121) records finding F-01: the foundation stack is not deployed.
