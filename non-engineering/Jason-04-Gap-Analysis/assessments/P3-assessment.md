# Phase 3 assessment (Internal Auditor)

**Status:** Draft for review. Not an approval.

**Assessor:** Internal Auditor

**Phase:** P3, Nov 2 to 8, 2026

**Assessed:** Dec 7, 2026; written up the same day (late; due during P4)

**Tracking:** #123 (Assess Phase 3)

## 1. Scope and method

- **Scope:** AWS only, per the ISSM's scope decisions (Oct 21 on #41; Nov 22).
- **Projects:** 03 Privacy Operations (engineer: Automation Engineer; partner: Internal Auditor), 09 Control Testing (engineer: ISSE; partner: Internal Auditor), 11 Compliance as Code Guardrails (engineer: ISSM; partner: ISSO), and the 04 scoring run (engineer: ISSE; lead: Internal Auditor).
- **Partner assessed:** I am the partner for 03 and 09 and the lead for 04, so my assessment of those is partner assessed. My review of the 11 requirements (findings F1 to F8 on #184) is separate from this assessment.
- **Method:** Read only AWS console review in us-east-1, using the Internal Auditor IAM user with MFA. The user also holds an Admin group membership that is not part of the auditor design (reported, #236); no write action was taken with it. Only read actions were taken.
- **Dates:** UTC, matching the GitHub record. The console displays UTC+09:00, so console screenshots from these checks show Dec 8.
- **Data handling:** No account IDs, ARNs, user names or undocumented resource names. People and resources are described by role.

## 2. Summary

| Project | Deployed on AWS (Dec 7) | Result |
| --- | --- | --- |
| 03 Privacy Operations | No. No privacy stack; Macie not enabled | Not assessable on AWS. Finding P3-02 |
| 09 Control Testing | No. No control testing stack | Not assessable on AWS. Finding P3-02 |
| 11 Guardrails | No. No guardrail stack; AWS Config has 0 rules | Not assessable on AWS. Finding P3-01 |
| 04 scoring run | No. No scoring stack | Not assessable on AWS. Requirements merged Dec 1 (#233), follow-ups #245 and #256; acceptance pending |

## 3. Findings

**P3-01 (medium). No preventive or detective guardrails are running.** AWS Config has 0 rules, and no guardrail stack is deployed, so nothing prevents or detects a noncompliant change (ISO 27001 8.9, 8.32). The 11 requirements review (#184) raised eight findings, including two high (GR-04 conflicts with the access model; GR-05 requires a tag no stack uses), which would make the first run fail if built as written.
*Action:* resolve F1 and F2 from the 11 review, then deploy the guardrails within the cost cap.

**P3-02 (medium). Phase 3 builds wait on late requirements.** 03 and 09 requirements were submitted Dec 7 and the 04 requirements merged Dec 1, after the phase ended. The builds could not start on time. This is a finding against the partner (the Internal Auditor), recorded because this assessment is partner assessed.
*Action:* ISSM acceptance of the 03, 04 and 09 requirements; builds follow, or scope is cut.

**P3-03 (carried from P2-01). The detection layer is off.** Security Hub (both consoles) and GuardDuty were still off on Dec 7 (#237). The ISSM decided on Dec 7 (#63) to enable Security Hub with Foundational Security Best Practices once 01 is approved and deployed; GuardDuty stays off. 11 routes guardrail violations to Security Hub, and 04 and 09 read Security Hub results, so all three depend on it.

**P3-04 (high). Admin group membership is wider than the access model.** The Admin group has six members: three engineers, the ISSO, the Internal Auditor (reported on #236), and one user with no recorded activity that does not map to a program role. That user has console access and no MFA, so an administrator sign in is protected by a password alone. The ISSO validates and does not make changes, and the auditor design is read only, so neither role needs administrator rights. The 04 requirements expect every principal with administrator rights to map to a named program role (ISO 27001 8.2).
*Action:* the IAM Engineer first disables console access for the unmapped user or identifies its owner and adds MFA (raised on #236, Dec 7), then confirms each membership against the access model, then removes or documents it; the unmapped user is identified or removed.

## 4. Earlier findings rechecked (Dec 7)

| Finding | Status |
| --- | --- |
| F-01 foundation not deployed | Open. No foundation stack; 21 stacks, newest created Nov 1 |
| P2-01 Security Hub and GuardDuty off | Open (carried as P3-03) |
| P2-03 console users without MFA | Open. 4 of 9 console users have no MFA (4 of 10 on Nov 29), one of them in the Admin group (P3-04). The synthetic access review users have console access disabled |
| A5 and A7 resources and a stack outside code | Open. Both still present |

## 5. Evidence log

| Check | Date | Result |
| --- | --- | --- |
| CloudFormation, full stack list | Dec 7 | 21 active stacks; none for the foundation, 03, 04, 09, 11 or 13; newest created Nov 1 |
| AWS Config rules | Dec 7 | 0 |
| Macie | Dec 7 | Not enabled |
| Security Hub (both consoles), GuardDuty | Dec 7 | Not enabled |
| IAM users, console access and MFA | Dec 7 | 231 users; 9 with console access, 4 of them without MFA |
| IAM Admin group | Dec 7 | 6 members; see P3-04 |

Screenshots are held privately by the assessor and are not committed.
