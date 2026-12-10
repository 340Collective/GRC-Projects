# Results: 13 BC/DR and Incident Response (partner)

**Prepared by:** Internal Auditor (partner for 13)

**Status:** Findings. Not accepted. The live component test was deferred under requirements section 9.8, so 13 is reported as not tested on AWS.

**Date:** 8 December 2026

**Final report item:** #111. Requirements: v0.3b, accepted with the ISSM's section 9 decisions (#111, 30 November 2026)

## 1. Test results

The acceptance test was not run.

| Check | Date | Result |
| --- | --- | --- |
| The 13 stack in CloudFormation, us-east-1 (read only) | 7 December 2026 | Not deployed |
| Section 9.8 rule (run if deployed by 2026-12-07, otherwise defer) | 7 December 2026 | Deferred. Confirmed by the ISSM on #111, 7 December 2026 |

Not tested on AWS, so no result is claimed for:

| Requirement | Threshold | Status |
| --- | --- | --- |
| Component RTO (section 9.2) | 7,200 seconds per component | Untested |
| Component RPO, marker age (sections 9.2, 9.3) | 86,400 seconds | Untested |
| Restore integrity and cleanup | As in the acceptance test | Untested |
| Jira delivery after a forced failure | As in the acceptance test | Untested |
| IR approver separation (section 9.6) | The ISSE operates; the ISSM approves | Untested |

## 2. Operating results

None. Nothing is running on AWS for 13.

## 3. Comparison with the builder's report

The builder's draft report (#201) records 122 offline tests passing and a rebuilt runtime package, and claims no live restore or RTO and RPO measurement. That matches what I found. Offline tests show the code behaves as designed against simulated responses; they do not show recovery on AWS.

## 4. Findings

**13-F1 (medium). Recovery is not demonstrated on AWS.** None of the recovery objectives, restore integrity, cleanup, failure alerting or approver separation has been tested (ISO 27001 5.29, 5.30, 8.13, 5.24 to 5.26). Cause: the 13 stack needs the foundation key and staging bucket, and the foundation is not deployed (P1 finding F-01). The foundation change set is awaiting review on #49.
*Action:* deploy the foundation, then the 13 stack, then run the live test (see 13-F2).

**13-F2 (medium). The planned deploy cannot close 13-F1 on its own.** The ISSM's 7 December decision deploys the 13 stack with runtime resources off. That proves the stack, but leaves nothing to test, and turning runtime on is a separate recorded decision with a test plan. The program end has moved to 15 February 2027 (#267), so a January live test is still possible.
*Action:* the ISSM decides, early in January, whether runtime is turned on for a live test before teardown, or records 13 as closed not tested on AWS.

**13-F3 (low). The 9.3 risk acceptance revisit falls in the off time.** The ISSM accepted daily backups with a revisit "after the live test, and no later than 2026-12-31". The live test is deferred, and the team is off 21 December to 5 January.
*Action:* the ISSM revisits by 20 December, or records a new revisit date.

**13-F4 (low). Teardown dates in the 13 records are stale.** Section 9.4 and the ISSM's 30 November comment give the retention revisit and teardown as 18 January 2027. Teardown now ends 15 February 2027 (#267, #268). The 100 day retention still covers the new date.
*Action:* the Internal Auditor updates the 13 requirements (follow-up to #228); the ISSM or ISSE updates the #111 record if needed.

## 5. Sign-off

Not accepted. Acceptance follows a passing live test on AWS, or an ISSM decision recording 13 as closed not tested. Findings are posted on #111.

## Handling

No account IDs, ARNs, key IDs or resource names. People and resources are described by role. Screenshots are held privately by the assessor.
