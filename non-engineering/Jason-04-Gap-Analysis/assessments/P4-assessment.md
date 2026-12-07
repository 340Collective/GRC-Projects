# Phase 4 assessment (Internal Auditor)

**Status:** Draft for review. Not an approval.

**Assessor:** Internal Auditor

**Phase:** P4, Nov 9 to 15, 2026

**Assessed:** Dec 7, 2026; written up the same day (late; due Nov 22, during P5)

**Tracking:** #124 (Assess Phase 4)

## 1. Scope and method

- **Scope:** AWS only, per the ISSM's scope decisions (Oct 21 on #41; Nov 22).
- **Projects:** 02 Third Party and Vendor Risk (engineer: Automation Engineer; partner: Internal Auditor) and 12 GRC Metrics and Board Reporting (engineer: ISSE; partner and validator: ISSO; code review: Automation Engineer). Project items #30 and #40.
- **Partner assessed:** I am the partner for 02, so my assessment of 02 is partner assessed. My assessment of 12 is independent.
- **Method:** The read only AWS console review of Dec 7 in us-east-1, recorded in the Phase 3 assessment (#257), using the Internal Auditor IAM user with MFA. The user also holds an Admin group membership that is not part of the auditor design (reported, #236); no write action was taken with it.
- **Dates:** UTC, matching the GitHub record. The console displays UTC+09:00.
- **Data handling:** No account IDs, ARNs, user names or undocumented resource names. People and resources are described by role.

## 2. Summary

| Project | Deployed on AWS (Dec 7) | Result |
| --- | --- | --- |
| 02 Third Party and Vendor Risk | No. No vendor risk stack among the 21 active stacks | Not assessable on AWS. Finding P4-01 |
| 12 GRC Metrics and Board Reporting | No. No metrics or reporting stack among the 21 active stacks | Not assessable on AWS. Finding P4-02 |

## 3. Findings

**P4-01 (medium). 02 has not started; its requirements were submitted four weeks late.** Day 1 for 02 was Nov 9. The requirements were submitted for acceptance on Dec 7 (#258), so the build could not start in its phase. This is a finding against the partner (the Internal Auditor), recorded because this assessment is partner assessed. No vendor registry, scorer or reminder exists on AWS (SOC 2 CC9.2; ISO 27001 5.19 to 5.22).
*Action:* ISSM acceptance of the 02 requirements, including the two open questions; the build follows, or scope is cut to the manual scorecard in section 7 of the requirements.

**P4-02 (medium). 12 is not deployed, so no metrics or board report is produced.** No stack for 12 exists among the 21 active stacks (newest created Nov 1). The business owner has no recurring view of program posture from AWS. Several sources a metrics report would draw on are also missing: the 04 scores and 09 test results (Phase 3, not built) and Security Hub findings (P3-03).
*Action:* the ISSE confirms the 12 build status and a deployment date within the cost cap, or the ISSM records that 12 is deferred and the final report covers metrics by hand.

## 4. Findings carried from earlier phases (not raised again)

| Finding | Status on Dec 7 | Effect on Phase 4 |
| --- | --- | --- |
| F-01 foundation not deployed | Open | 02 is to use the shared foundation key (P1 finding A6); none exists |
| P2-01 / P3-03 Security Hub and GuardDuty off | Open (#237) | No effect on 02, which scores vendors from documents; removes a source for 12 |
| P3-04 Admin group wider than the access model | Open (#236) | Not specific to Phase 4 |

## 5. Evidence log

The Dec 7 checks are listed in the Phase 3 assessment (#257), section 5. No additional console checks were needed for 02 or 12.

Screenshots are held privately by the assessor and are not committed.
