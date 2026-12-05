# Phase 2 assessment (Internal Auditor)

**Status:** Draft for review. Not an approval.

**Assessor:** Internal Auditor

**Phase:** P2, Oct 26 to Nov 1, 2026

**Assessed:** Nov 29, 2026, with this write-up on Dec 5, 2026 (late; due during P3)

**Tracking:** #122 (Assess Phase 2)

## 1. Scope and method

- **Scope:** AWS only, per the ISSM's scope decisions (Oct 21 on #41; Nov 22, AWS only, with GitHub, Jira and Okta out).
- **Projects:** 01 GRC-as-Code Platform (engineer: ISSM; partner: Internal Auditor), 07 Risk Register (engineer: ISSE; partner: ISSO), 08 User Access Reviews (engineer: IAM Engineer; partner: ISSO), 10 Audit Engagement Manager (engineer: Automation Engineer; partner: Internal Auditor).
- **Partner assessed:** I am the partner for 01 and 10, so my assessment of those two is partner assessed. Readers should weigh it with that in mind.
- **Method:** Read only AWS console review in us-east-1 on Nov 29, 2026, using the Internal Auditor IAM user with MFA. During the review that user also held an Admin group membership that is not part of the auditor design. It is reported (blocker ticket, IAM Engineer to remove; ISSO to validate) and not assessed here, because the assessor does not review his own access. Only read actions were taken. Services checked: CloudFormation, IAM, AWS Config, Security Hub (both consoles), GuardDuty, CloudTrail, S3, KMS, AWS Backup, EC2 security groups.
- **Data handling:** No account IDs, ARNs, user names or undocumented resource names appear in this file. People and resources are described by role.

## 2. Summary

| Project | Deployed on AWS (Nov 29) | Result |
| --- | --- | --- |
| 01 GRC-as-Code Platform | No. No platform stack. Security Hub and GuardDuty are not enabled, so the platform would have no input | Not assessable on AWS. Findings P2-01, P2-02 |
| 07 Risk Register | No AWS stack. The build is an offline scoring and reporting tool by design | Not assessable on AWS |
| 08 User Access Reviews | Only the synthetic access review population (pre-program simulation stacks, plus one not in the repository, P1 finding A7). No review build | Not assessable on AWS. Finding P2-03 |
| 10 Audit Engagement Manager | No. Requirements submitted Dec 5 | Not assessable on AWS |

None of the four Phase 2 builds is running on AWS. Phase 2 therefore has no working control to assess; the findings below are about what is missing and about account level controls the phase depends on.

## 3. Findings

**P2-01 (high). The detection layer is off.** Security Hub (both the new console and Security Hub CSPM) and GuardDuty are not enabled in us-east-1. AWS Config has 0 rules as a result. 01 (findings pipeline), 06 (CCF-MON-01 evidence), 11 and 15 all depend on Security Hub. The Platform Engineer found no recorded cost decision for this pause and asked the ISSM to decide (#237, pending as of Dec 4). Maps to ISO 27001 8.16 (Not Met).
*Action:* the ISSM records the decision: either a documented cost pause, or re-enable Security Hub with one standard (FSBP) within the cap.

**P2-02 (medium). 01 was built before its requirements and is not deployed.** The 01 core slice merged on Nov 7; its requirements were merged on Dec 1 (#234) and are not yet accepted by the ISSO. No platform stack is running. With P2-01 open, 01 cannot pass its acceptance test.
*Action:* ISSO acceptance of the 01 requirements; the ISSM decides on Security Hub; deploy, then partner test.

**P2-03 (medium). No access review has run, and human console users lack MFA.** 08 has no build on AWS, so no review campaign has run (ISO 27001 5.18). Separately, 4 of 10 console users have no MFA (6 of 10 on Nov 11, per the 06 evidence report); root has MFA (ISO 27001 8.5, Not Met). No IAM Access Analyzer exists, so there is no external access evidence (5.15).
*Action:* the IAM Engineer enforces MFA for all console users or records exceptions; create the free external access analyzer; run one review campaign on the synthetic population.

**P2-04 (low). No backups exist.** AWS Backup has no plans and 0 protected resources (ISO 27001 8.13, Not Met). Expected until 13 deploys; 13 is blocked on the foundation stack (P1 finding F-01; ISSM note on #111, Nov 30).
*Action:* none separate from F-01 and 13.

## 4. Positive observations

- 06 Evidence Automation (a Phase 1 project) completed: its final report merged on Nov 25 with the ISSO's sign-off and validation. P1 noted it as missing.
- The account trail is multi-region, logging, with log file validation (8.15 Met). The only customer managed key rotates (8.24 Met). The default security group allows traffic only from itself (8.20 Met).
- The Platform Engineer treated the missing Security Hub feed as "unavailable, not zero findings" in 15, which is the correct handling.

## 5. Phase 1 findings rechecked (Nov 29)

F-01 (foundation not deployed), A4 (Config cost and retention), A5 (untagged buckets outside code) and A7 (a stack not in the repository) are unchanged. F-01 now also blocks 13 (#111).

## 6. Recommended priorities

1. P2-01: an ISSM decision on Security Hub and GuardDuty, since four projects depend on it.
2. F-01 (from P1): deploy the foundation stack, since 13 and the shared key depend on it.
3. P2-03: MFA for all console users.

## 7. Evidence log

| Check | Date | Result |
| --- | --- | --- |
| CloudFormation, full stack list | Nov 29 | No platform, 07, 08 build, 10, foundation or 13 stack; no new program stacks since Nov 1 |
| Security Hub (both consoles), GuardDuty | Nov 29 | Not enabled |
| AWS Config rules | Nov 29 | 0 rules |
| IAM credential report | Nov 29 | 4 of 10 console users without MFA; root MFA on (counts only) |
| IAM Access Analyzer | Nov 22 | No analyzer |
| AWS Backup | Nov 29 | No plans; 0 protected resources |
| CloudTrail trail | Nov 29 | Multi-region, logging, log file validation on; data event coverage 0% |
| KMS | Nov 29 | 1 customer managed key, rotation on |
| EC2 default security group | Nov 29 | Inbound from itself only |

Screenshots are held privately by the assessor and are not committed.
