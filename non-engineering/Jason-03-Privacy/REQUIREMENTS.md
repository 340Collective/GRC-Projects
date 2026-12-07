# Phase 3 assessment (Internal Auditor)

**Status:** Draft for review. Not an approval.

**Assessor:** Internal Auditor

**Phase:** P3, Nov 2 to 8, 2026

**Assessed:** [DATE OF CONSOLE CHECK], written up Dec 8, 2026 (late; due during P4)

**Tracking:** #123 (Assess Phase 3)

## 1. Scope and method

- **Scope:** AWS only, per the ISSM's scope decisions (Oct 21 on #41; Nov 22).
- **Projects:** 03 Privacy Operations (engineer: Automation Engineer; partner: Internal Auditor), 09 Control Testing (engineer: ISSE; partner: Internal Auditor), 11 Compliance as Code Guardrails (engineer: ISSM; partner: ISSO), and the 04 scoring run (engineer: ISSE; lead: Internal Auditor).
- **Partner assessed:** I am the partner for 03 and 09 and the lead for 04, so my assessment of those is partner assessed. My review of the 11 requirements (findings F1 to F8 on #184) is separate from this assessment.
- **Method:** Read only AWS console review in us-east-1, using the Internal Auditor IAM user with MFA. [IF STILL TRUE: The user also held an Admin group membership that is not part of the auditor design; reported on a blocker ticket and not assessed here.] Only read actions were taken.
- **Data handling:** No account IDs, ARNs, user names or undocumented resource names. People and resources are described by role.

## 2. Summary

| Project | Deployed on AWS ([DATE]) | Result |
| --- | --- | --- |
| 03 Privacy Operations | [CONFIRM: no privacy stack; Macie enabled or not] | [Not assessable on AWS / result] |
| 09 Control Testing | [CONFIRM: no control testing stack] | [Not assessable on AWS / result] |
| 11 Guardrails | [CONFIRM: guardrail stack present or not; AWS Config rules count] | [result] |
| 04 scoring run | [CONFIRM: no scoring stack] | Requirements merged Dec 1 (#233); acceptance pending |

## 3. Findings

**P3-01 (medium). No preventive or detective guardrails are running.** [CONFIRM] AWS Config has [0] rules, and no guardrail stack is deployed, so nothing prevents or detects a noncompliant change (ISO 27001 8.9, 8.32). The 11 requirements review (#184) raised eight findings, including two high (GR-04 conflicts with the access model; GR-05 requires a tag no stack uses), which would make the first run fail if built as written.
*Action:* resolve F1 and F2 from the 11 review, then deploy the guardrails within the cost cap.

**P3-02 (medium). Phase 3 builds wait on late requirements.** 03 and 09 requirements were submitted Dec 7 and the 04 requirements merged Dec 1, after the phase ended. The builds could not start on time. This is a finding against the partner (the Internal Auditor), recorded because this assessment is partner assessed.
*Action:* ISSM acceptance of the 03, 04 and 09 requirements; builds follow, or scope is cut.

**P3-03 (carried from P2-01). The detection layer is off.** Security Hub and GuardDuty remain off (#237, ISSM decision pending as of Dec 4). 11 routes guardrail violations to Security Hub, and 04 and 09 read Security Hub results, so all three depend on it.

## 4. Earlier findings rechecked ([DATE])

| Finding | Status |
| --- | --- |
| F-01 foundation not deployed | [CONFIRM] |
| P2-01 Security Hub and GuardDuty off | [CONFIRM] |
| P2-03 console users without MFA | [CONFIRM count] |
| A5 and A7 resources and a stack outside code | [CONFIRM] |

## 5. Evidence log

| Check | Date | Result |
| --- | --- | --- |
| CloudFormation, full stack list | [DATE] | [new program stacks since Nov 29, or none] |
| AWS Config rules | [DATE] | [count] |
| Macie | [DATE] | [enabled or not] |
| Security Hub (both consoles), GuardDuty | [DATE] | [enabled or not] |
| IAM credential report | [DATE] | [X of Y console users without MFA] |

Screenshots are held privately by the assessor and are not committed.
