# Project 04: Gap Analysis Requirements

**Organization:** 340 Collective
**Document status:** Draft version 0.1c. Version 0.1a was accepted by the ISSM on 7 December 2026 (#75); 0.1b and 0.1c are submitted for the ISSM to confirm the acceptance carries over
**Prepared by:** Internal Auditor (lead for 04)
**Engineering partner:** ISSE (monthly scoring run only)
**Requirements acceptance:** ISSM. v0.1a accepted at kickoff, 7 December 2026, with answers to open questions 1, 2 and 2a (#75)
**Date:** 29 November 2026; v0.1a 6 December 2026; v0.1b 7 December 2026; v0.1c 30 December 2026
**Repository location:** `non-engineering/Jason-04-Gap-Analysis/REQUIREMENTS.md`
**Jira:** GRC-5 (epic)

> 04 was planned for Phase 3 (Nov 2 to 8, 2026). These requirements are late. The ISSE's build starts only after the ISSM accepts them.

## 1. Purpose

Measure how far 340 Collective's AWS environment is from ISO 27001:2022 Annex A, the same way every month, with evidence behind every score. I (the Internal Auditor) own the scope, the control matrix, the scoring rules and the gap report. The ISSE builds only the monthly scoring run that reads AWS posture and my questionnaire answers and scores each control.

## 2. Framework

- **Primary:** ISO 27001:2022 Annex A.
- **Crosswalk:** each control also carries its SOC 2 (2017 TSC) and NIST CSF 2.0 IDs, as the engineering architecture expects, and its program control matrix ID (ASFF `SecurityControlId`, from the 01 control matrix) where one exists.

## 3. Scope summary

### In scope

| Item | Detail |
| --- | --- |
| System | 340 Collective's AWS account, us-east-1, including the 340collective.com website, which is hosted on AWS |
| Evidence sources | AWS Config, Security Hub (if enabled; see section 8), CloudTrail, IAM, S3, KMS, CloudFormation, AWS Backup, AWS Budgets, and questionnaire answers for process controls |
| People | By role only: ISSM (account administrator), engineers, ISSO, Internal Auditor, business owner |
| Period | The account as it stands on each scoring run date |

### Excluded

| Item | Basis |
| --- | --- |
| GitHub | Excluded by ISSM decision (team chat, 22 November 2026). GitHub serves as a record repository for the program and is not an assessed system. Recorded on GRC-122. |
| Jira | Excluded by the same ISSM decision. Jira serves as a tracking repository and is not an assessed system. |
| Okta | Excluded by the same ISSM decision. Okta is no longer part of the program environment. |
| Google Workspace | Provisionally excluded. The ISSM stated on the same date that the assessment covers the AWS environment. Explicit confirmation requested (GRC-115). |
| Stripe | Provisionally excluded on the same basis as Google Workspace. Explicit confirmation requested (GRC-116). |

The 04 LAB-STEPS list Stripe, Google Workspace and GitHub as in scope. The ISSM decision above narrows that to AWS. Where an excluded system would normally provide evidence for a control (for example business sign-in through Google Workspace for 5.15 to 5.18), the gap report states that the control was scored on AWS evidence only.

## 4. Controls

18 controls, chosen for a small business that runs on AWS. Type decides the evidence source: **technical** controls are scored from AWS posture data; **process** controls are scored from questionnaire answers.

| ISO 27001:2022 | Control | Type | Evidence that decides the score |
| --- | --- | --- | --- |
| 5.15 | Access control | Technical | IAM policies and permissions boundary in the access model stack; IAM Access Analyzer external access findings |
| 5.16 | Identity management | Technical and process | IAM users and groups are created only by CloudFormation stacks in this repository; no user outside code |
| 5.17 | Authentication information | Technical | IAM credential report: active access keys, key age, password policy. An active access key older than 90 days fails; the password policy fails if its minimum length is below 14 characters (CIS AWS Foundations values) |
| 5.18 | Access rights | Process | Evidence that an access review ran and its actions were closed (link to 08 results) |
| 5.19 | Information security in supplier relationships | Process | AWS shared responsibility recorded; AWS compliance reports reviewed |
| 5.23 | Information security for use of cloud services | Technical and process | Account guardrails: budget and alerts in place; resources only in the approved region (us-east-1, pending ISSM confirmation); Config recording on |
| 5.24 | Incident management planning and preparation | Process | IR plan exists with roles, escalation and approval points (link to 13) |
| 5.26 | Response to information security incidents | Process | Tabletop or test record shows the plan was exercised (link to 13) |
| 8.2 | Privileged access rights | Technical | Root user has MFA and no access keys; every principal with AdministratorAccess is listed and maps to a named program role |
| 8.5 | Secure authentication | Technical | MFA active for every IAM user with console access |
| 8.9 | Configuration management | Technical | Config recorder on; resources created by tagged CloudFormation stacks |
| 8.8 | Management of technical vulnerabilities | Technical | Vulnerability scanning (Amazon Inspector) covers the account's Lambda functions, and findings have an owner |
| 8.13 | Information backup | Technical | Backup plan exists for in scope data; a restore test result exists (link to 13) |
| 8.15 | Logging | Technical | Multi-region trail logging, with log file validation |
| 8.16 | Monitoring activities | Technical | Alarms and findings routed to an owner (CloudWatch, Security Hub or GuardDuty where enabled) |
| 8.20 | Network security | Technical | No security group allows 0.0.0.0/0 on ports 22 or 3389 |
| 8.24 | Use of cryptography | Technical | Every S3 bucket is encrypted at rest; every customer managed key has rotation enabled |
| 8.32 | Change management | Technical | Every running stack's template is in this repository on `main`; deploy tags exist; no resources created by hand without a recorded teardown step |

Jira tracks the original 17 in four groups: GRC-113 (5.15 to 5.18), GRC-114 (5.19, 5.23, 5.24, 5.26), GRC-120 (8.2, 8.5, 8.9, 8.13) and GRC-117 (8.15, 8.16, 8.20, 8.24, 8.32). 8.8 was added in this draft and has no Jira item yet.

### Evidence access check (Internal Auditor, read only, 22 and 29 November 2026)

| Source | Result | Effect |
| --- | --- | --- |
| IAM credential report | Downloads | 5.17, 8.2 and 8.5 can be checked |
| IAM dashboard | Opens; shows root user MFA status | 8.2 can be checked |
| IAM Access Analyzer | Opens; no analyzer exists | 5.15 has no external access evidence until one is created |
| EC2 security groups | Opens; one security group (the default); inbound rule allows all traffic only from the group itself, not from the internet (29 November 2026) | 8.20 can be checked |
| AWS Config rules | Opens; no rules exist | Technical controls have no Config rule inputs today (see section 8) |
| AWS Artifact reports | Opens; 403 AWS reports listed | 5.19 can be checked against AWS's own ISO 27001 and SOC 2 reports |
| AWS Backup | Opens; no backup plans and 0 protected resources (29 November 2026) | 8.13 has no AWS Backup evidence; expect Not Met until 13 is deployed |
| Security Hub (both consoles) and GuardDuty | Not enabled (29 November 2026) | 8.8 and 8.16 have no Security Hub or GuardDuty input |

## 5. Control matrix

The matrix is committed to this folder as a CSV so the scoring run can load it as its control library. Columns:

| Column | Content |
| --- | --- |
| Control ID | ISO 27001:2022 Annex A ID |
| Requirement | Short control text in my own words (not copied from the standard) |
| Type | Technical or process |
| Inputs | The Config rules, Security Hub controls or questionnaire item IDs that decide the score |
| Crosswalk | SOC 2, NIST CSF 2.0 and program matrix IDs |
| Current Status | Met, Partial or Not Met |
| Owner | Role, not a person's name |
| Action Needed | Specific remediation, for example "Enable MFA for every console user" |

## 6. Scoring rules

1. **Status per control**
   - **Met:** every mapped input passes.
   - **Partial:** at least one mapped input passes and at least one fails.
   - **Not Met:** no mapped input passes, or no evidence exists. The scoring run calls this "gap".
2. **Points:** Met = 2, Partial = 1, Not Met = 0. The overall score is total points divided by 36 (18 controls times 2), as a percentage.
3. **Evidence source:** technical controls use the Config rule or Security Hub control result on the run date. Process controls use the questionnaire answer, which must name its evidence. An answer without named evidence scores Not Met. A Partly answer with named evidence counts as half a pass, so a process control with one Partly answer scores Partial.
4. **Traceability:** every score records the input IDs and results that produced it.
5. **Assessor override:** I may change a score only with a written reason stored with that control's result. Overrides are listed in the gap report.
6. **Empty populations:** a technical control whose source was read and returned no items to check (for example no customer managed keys, or no console users) scores Met, and the gap report labels it "Met, no population" so it is not read as a tested pass. A source that is unavailable or unreadable never scores Met.

## 7. Questionnaire

- One JSON file per assessment under the scoring run's answers prefix, one answer per process control (5.16, 5.18, 5.19, 5.23, 5.24, 5.26).
- Each answer states Yes, Partly or No, the evidence location, and the date checked.
- Answers stay in the AWS answers prefix, not in this repository. The repository holds only the question list and a synthetic example.

## 8. Build requirements for the scoring run (ISSE)

1. Load the control library from my CSV matrix, with the crosswalk.
2. Read Config and Security Hub results as they are; add no conformance pack without a cost check against the USD 10 monthly cap.
3. Score each control by section 6 and keep a history entry per control per run.
4. Run monthly, plus on demand when a new answers file is uploaded.
5. Use the shared foundation KMS key when it is deployed, instead of a new key, because each new key adds about USD 1 a month (P1 assessment, finding A6).
6. The report builder and client one-pager are out of scope; I write the gap report.

7. Where no Config rule or Security Hub control exists for a technical control, the scoring run may read the service directly (for example the IAM credential report, S3 bucket encryption, security group rules, CloudTrail trail status). Direct reads add no per evaluation cost.

**Dependencies:**

- The account has no Config rules today (checked 22 November 2026). Adding rules costs per evaluation and needs a cost check under the USD 10 cap.
- A business stack in the account describes Amazon Inspector being turned off on 29 October 2026 and a Security Hub shutdown on 13 November 2026, at the end of their trials. If either is off, controls that depend on it (8.8, 8.16) are recorded as "input unavailable", not as a pass.
- No IAM Access Analyzer exists. The external access analyzer is free (GOVERNANCE, Running system cost) and would supply 5.15 evidence.

## 9. Acceptance test (Internal Auditor)

Pass requires all of the following:

1. The control library matches my matrix for all 18 controls.
2. One manual run with a synthetic answers file produces a score for every control.
3. Each technical control's score matches my own console check of its inputs on the same day.
4. Each score shows the input IDs that produced it.
5. The architecture's security controls hold: customer managed key on reports, answers and tables; least privilege for the scorer; reads of the reports prefix logged; no names in logs.
6. Test cost recorded against the USD 10 cap.

Any difference is a finding with what I saw. My result is a pass or findings record, not an approval.

## 10. Deliverables (Internal Auditor)

1. This requirements file.
2. The control matrix CSV with gaps marked (GRC-123).
3. A one page scope summary (GRC-119), drawn from section 3.
4. The gap report with gaps prioritized and a short remediation timeline (GRC-118, GRC-124).
5. RESULTS.md with the acceptance test result.

Because I lead 04 and also assess, my phase assessment of 04 is marked partner assessed.

## 11. Open questions

| # | For | Question | Answer |
| --- | --- | --- | --- |
| 1 | The ISSM | Confirm Google Workspace and Stripe are excluded (GRC-115, GRC-116). | Excluded. ISSM, 7 December 2026 (#75) |
| 2 | The ISSM | Security Hub and GuardDuty are not enabled (checked 29 November). Should 8.8 and 8.16 be scored as input unavailable, or should Security Hub be re-enabled within the cap? | Scored from Security Hub once it is enabled for 01 (decision on #63); until then, input unavailable. ISSM, 7 December 2026 (#75) |
| 2a | The ISSM | May a free external access analyzer be created for 5.15? | Yes, as a reviewed change; not yet made. ISSM, 7 December 2026 (#75) |
| 3 | The ISSE | Can the scoring run load the matrix from CSV in this folder, or do you need another format? | CSV works; control IDs stay text, with input IDs and the section 5 crosswalk. ISSE (#75). Layout agreed on #292 (P1) |
| 4 | The ISSE | No Config rules exist (22 November). Which technical controls will you score by direct service reads, and which would need a rule (with cost)? | No new Config rule for the first pass. Direct reads: IAM for 5.17, 8.2 and 8.5; CloudTrail for 8.15; security groups for 8.20; S3 and KMS for 8.24. Inventory against approved templates and change records for 5.16, 5.23, 8.9 and 8.32. A backup plan alone does not pass 8.13. 5.15 analyzer input and 8.8 and 8.16 Security Hub inputs stay unavailable until available. Any paid rule needs a cost check. ISSE (#75) |

## 12. Handling

Whatever the repository's visibility, the program's data rules apply: no account IDs, ARNs, real resource names, personal emails, credentials, client data or raw evidence. Evidence stays in AWS or in a restricted location; the repository holds sanitized results only.

## 13. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 29 Nov 2026 | First draft for acceptance: 18 controls (ISO 8.8 added), evidence access checked |
| 0.1a | 6 Dec 2026 | Engineering partner named by first name and role; repository visibility corrected to private (#228); one version label and role labels in body text (#240). No change to scope, controls or scoring |
| 0.1b | 7 Dec 2026 | Header lines name roles, not people; 0.1a date reconciled; folder reference replaced with project number (#228). No change to scope, controls or scoring |
| 0.1c | 30 Dec 2026 | Partner answers to the builder's questions on #292: 5.17 thresholds stated (90 days, 14 characters) in section 4; scoring of Partly answers with named evidence stated in section 6 rule 3; empty populations added as section 6 rule 6. Header records the ISSM's v0.1a acceptance (#75). Section 12 visibility wording made neutral. Section 11 records the answers given on #75. No change to scope or controls |
