# Phase 5 assessment (Internal Auditor)

**Status:** Draft for review. Not an approval.

**Assessor:** Internal Auditor

**Phase:** P5, Nov 16 to 22, 2026

**Assessed:** Dec 7, 2026; written up the same day (late; due Nov 25, during the buffer)

**Tracking:** #125 (Assess Phase 5)

## 1. Scope and method

- **Scope:** AWS only, per the ISSM's scope decisions (Oct 21 on #41; Nov 22).
- **Projects:** 05 Policy Management (engineer: Automation Engineer; code review: ISSE) and 15 AWS Continuous Monitoring and Notifications (engineer: ISSE; code review: Automation Engineer). For both, the ISSO is partner and validator. Project items #33 and #43.
- **Independence:** I am not the partner for 05 or 15, so this assessment is independent.
- **Method:** The read only AWS console review of Dec 7 in us-east-1, recorded in the Phase 3 assessment (#257), using the Internal Auditor IAM user with MFA. The user also holds an Admin group membership that is not part of the auditor design (reported, #236); no write action was taken with it. Finding P5-03 relies on the ISSM's live drift note on #260, not on my own check.
- **Dates:** UTC, matching the GitHub record. The console displays UTC+09:00.
- **Data handling:** No account IDs, ARNs, user names or undocumented resource names. People and resources are described by role.

## 2. Summary

| Project | Deployed on AWS (Dec 7) | Result |
| --- | --- | --- |
| 05 Policy Management | No. No policy management stack among the 21 active stacks | Not assessable on AWS. Finding P5-01 |
| 15 Continuous Monitoring and Notifications | No. No monitoring or notification stack for 15 among the 21 active stacks | Not assessable on AWS. Finding P5-02 |

## 3. Findings

**P5-01 (medium). 05 is not deployed, so policies have no managed home on AWS.** No stack for 05 exists. There is no AWS based record of policy versions, owners, review dates or acknowledgements (ISO 27001 5.1, 5.37).
*Action:* the Automation Engineer confirms the 05 build status and a deployment date within the cost cap, or the ISSM records that 05 is deferred and policies are tracked by hand for the final report.

**P5-02 (high). Nothing watches the account or notifies a person.** 15 is not deployed, and its main input, Security Hub, is off (P3-03). The engineering work for 15 already treats a missing Security Hub feed as "input unavailable", which is correct, but no monitoring or notification runs on AWS (ISO 27001 8.16). Section 4 shows the effect across the program.
The ISSM decided on Dec 7 (#63, noted on #237) to enable Security Hub with Foundational Security Best Practices only, once 01 is approved and deployed, through teardown; GuardDuty stays off. Until 01 deploys, 15 still has no input.
*Action:* deploy 01 and then 15 within the cost cap, or record a risk acceptance with a revisit date for running without monitoring. With GuardDuty off by decision, threat detection beyond Security Hub controls remains a stated gap.

**P5-03 (medium). An MFA enforcement policy was removed without a record.** The ISSM's live drift note on #260 (Dec 7) states that the MFA enforcement policy for the engineer group is missing from the account, while its stack still lists it as created and no CloudFormation event records the deletion. MFA is therefore not enforced for that group. On Dec 7, 4 of 9 console users had no MFA (#257). The removal was not detected by any control, which is the gap P5-02 describes (ISO 27001 8.32, 8.5).
*Action:* restore the policy through a reviewed stack update, before or with the #260 deploy; record how it was removed. If an explanation is recorded on #260, this finding is updated.

## 4. Program integration view

How a security signal would travel through the program on Dec 7:

| Step | Project | State on Dec 7 |
| --- | --- | --- |
| Detect | Security Hub, GuardDuty (01 input) | Off. ISSM decision Dec 7 (#63): Security Hub FSBP once 01 deploys; GuardDuty stays off |
| Guard | 11 guardrails, AWS Config | Not deployed; 0 Config rules |
| Collect evidence | 06 evidence lake | Deployed (stack present since Nov 1; not reassessed in this phase) |
| Monitor and notify | 15 | Not deployed |
| Report | 12 metrics and board reporting | Not deployed |
| Respond and recover | 13 BC/DR and IR | Not deployed; live test deferred (#111) |

End to end, a security event in the account today would not be detected, would not reach a person, and would not appear in a report. P5-03 is an example: a control was removed and nothing noticed. This view adds no new finding; it shows how P3-03, P4-02, P5-02 and F-01 combine.

## 5. Findings carried from earlier phases (not raised again)

| Finding | Status on Dec 7 | Effect on Phase 5 |
| --- | --- | --- |
| F-01 foundation not deployed | Open | 13 and the shared key depend on it |
| P2-01 / P3-03 Security Hub and GuardDuty off | Decided Dec 7 (#63); still off until 01 deploys | 15 has no main input |
| P3-04 Admin group wider than the access model | Open (#236); #260 is the ISSM's change to remove the need for it | Not specific to Phase 5 |

## 6. Evidence log

The Dec 7 checks are listed in the Phase 3 assessment (#257), section 5. P5-03 cites the ISSM's note on #260. No additional console checks were needed for 05 or 15.

Screenshots are held privately by the assessor and are not committed.
