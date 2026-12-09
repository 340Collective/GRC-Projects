# Final report: 13 BC/DR and Incident Response Compliance

**Builder's draft, updated 9 December 2026.** The build is merged. The live test was deferred. The Internal Auditor recorded findings and did not accept the project. It has not been tested on AWS.

Engineer: Rasheed (ISSE). Partner: Jason (Internal Auditor). Planned build week: 19 to 25 October 2026. Jira epic: GRC-14. Project: [#41](https://github.com/340Collective/GRC-Projects/issues/41). Final report item: [#111](https://github.com/340Collective/GRC-Projects/issues/111).

## 1. Summary

[Build PR #176](https://github.com/340Collective/GRC-Projects/pull/176) merged on 7 November. It adds synthetic DynamoDB and S3 backups, isolated restores, integrity and timing checks, and approval-gated incident response runbooks. The [auditor's 21 November check](https://github.com/340Collective/GRC-Projects/issues/111#issuecomment-7054633141) found no project stack in us-east-1. The [merged Phase 1 assessment](https://github.com/340Collective/GRC-Projects/pull/190) records that neither the project stack nor the shared foundation stack was present at that check. On [7 December](https://github.com/340Collective/GRC-Projects/issues/111#issuecomment-7491279424), the Internal Auditor again found no project stack. The 122 passing tests were offline; they provide no live recovery measurements.

The ISSM [accepted requirements v0.3 and recorded the decisions on 30 November](https://github.com/340Collective/GRC-Projects/issues/111#issuecomment-7270251441), after the scope review of [#235](https://github.com/340Collective/GRC-Projects/pull/235). On [7 December the ISSM confirmed deferral](https://github.com/340Collective/GRC-Projects/issues/111#issuecomment-7504313961). The planned first deployment has `EnableRuntimeResources=false`; it follows the shared foundation and does not test a restore. Enabling runtime requires a separate recorded decision and test plan. Neither decision authorizes a deployment.

The scope is component recovery. The requirements list separate service targets: 4 hours to recover client data, 8 hours to recover the website, and a 24-hour recovery point objective for both. A component test cannot establish that either service meets its targets. Control mappings for 06 remain [proposed](docs/CONTINUE-BUILD.md); there is no verified ASFF control result.

## 2. Before (manual)

An operator would select a recovery point, restore an isolated copy, check counts and hashes, record timings and remove the copy. No timed manual baseline was recorded, so time saved cannot be calculated.

## 3. After (automated)

The merged template defines daily backups, a quarterly restore workflow, validation, reporting and cleanup. The template is designed to route failed or late tests as findings and to require a separate approver for destructive sandbox runbook steps. Neither path is verified live.

| Setting | Decision and what the test must record |
| --- | --- |
| Recovery targets | Each component must recover within 7,200 seconds (2 hours). Record its measured recovery time (RTO) against both 7,200 and 14,400 seconds. The recovery point objective (RPO) stays at 86,400 seconds (24 hours). |
| Backup and marker cadence | Keep daily backups and the existing marker refresh. The ISSM accepted the synthetic lab risk that the newest recoverable marker can be about 29 hours old. Record every marker age over 86,400 seconds as a finding, even with that acceptance. The original revisit is no later than 31 December 2026. With that date in the program break, the Internal Auditor requested a revisit by 20 December or a new date recorded by the ISSM (13-F3). A favorable test time cannot prove the target holds at all interruption times. See the [timing design](docs/TIMING-DESIGN.md). |
| Original evidence | Set `EvidenceRetentionDays` to 100 in the private deployment parameters. This exception to the 30-day expiry covers the original records. Access remains limited to GRC seats. The [updated partner requirements](https://github.com/340Collective/GRC-Projects/pull/275) retain 100 days and record that the revisit is at teardown. The original decision named 18 January 2027; the [program decision](https://github.com/340Collective/GRC-Projects/issues/267) now sets teardown for 8 to 15 February 2027. Keep the original decision visible for the ISSM's revisit. |
| Incident response approval | The ISSE operates the runbook. The ISSM approves and does not operate it. Verify separation in the live test. |

The foundation change set on [#49](https://github.com/340Collective/GRC-Projects/issues/49) is a prerequisite, not evidence of a deployed foundation. The [ISSO has not reconfirmed the change in execution conditions](https://github.com/340Collective/GRC-Projects/issues/49#issuecomment-7529033367). Wait for the deployed foundation and the ISSM's private handoff before staging the verified ZIP. Keep the returned object version private.

Before deployment, verify key access, the ZIP version, the Jira connection and webhook, and the subscribed alarm topic. Confirm the schedule start and the 15-minute cleanup monitor setting separately; the recorded decision keeps the backup and marker schedules unchanged. The optional 06/07 receivers can wait for integration. Follow the [change-set procedure](../../infrastructure/README.md) from clean main after approval.

## 4. Metrics

| Scope | Achieved RTO | Achieved RPO | Integrity result |
| --- | --- | --- | --- |
| Synthetic DynamoDB table | Not measured | Not measured | Not tested live |
| Synthetic S3 data | Not measured | Not measured | Not tested live |
| Website / client service | Outside this test | Outside this test | No service recovery claim |

For each component, measure RTO from test start through completion of validation. For RPO, subtract the recovered marker's write-start timestamp from the simulated disruption time; this is the conservative bound. Use the restored data to establish integrity. An unavailable measurement stays unknown.

## 5. Evidence

- [Engineering re-review at fc8cedc](https://github.com/340Collective/GRC-Projects/pull/176#pullrequestreview-5763257609): cfn-lint clean, AWS template validation OK, 48,480 bytes, 122 offline tests passed.
- On 24 November the builder reproduced the [runtime package](docs/SOURCE-AND-BUILD.md) in a temporary directory. The ZIP contained all 10 source modules, byte for byte, and its digest matched the generated manifest. No upload or AWS operation was part of this check. On 29 November the staged ZIP was checked against the ten source blobs on current `main`; the ZIP is 15,313 bytes and has the digest below. No uploaded object version has been verified for this report.

| Build artifact at [the reviewed revision](https://github.com/340Collective/GRC-Projects/commit/fc8cedcd63af24bc7240f746a602e3638145e514) | SHA-256 |
| --- | --- |
| Merged CloudFormation template (48,480 bytes) | `e70e6f67e716ad5fed6fa6d1a6947acb8cfd6061f055fbbf3660d97e53ec4f4b` |
| Locally rebuilt runtime ZIP | `88a9f6a5339774acd85a8561f1b86513c7110752f29437d8aa21e60de2ac773b` |

These hashes identify build artifacts. They are not hashes of restored data or operating evidence.
After the exercise, add the sanitized results and evidence-manifest reference: recovery and validation timestamps, counts and hash comparisons, forced failure and its Jira issue, approval decisions, audit records and cleanup. Keep raw evidence and live identifiers outside git.

## 6. Cost

Actual Project 13 test spend is unmeasured. The [Phase 1 assessment](https://github.com/340Collective/GRC-Projects/pull/190) reports USD 2.12 month to date and USD 2.38 forecast on 21 November for the whole account, against the shared USD 10/month cap. The [engineering reserve](docs/REQUIREMENTS-REVIEW-RESPONSE.md) is USD 3/month before inherited scanning costs. The November figures are historical. Before the live test, record the current program forecast, the incremental Project 13 estimate and the resulting headroom below the USD 10 monthly cap. Subtract only costs not already in the program forecast. Current headroom has not been verified; record attributable spend separately after testing.

## 7. Test cleanup and handover

The local packaging check removed its temporary files and created no cloud resources. There is no live cleanup result yet. After both the successful restore and the forced failure, verify the isolated targets are absent and the protected sources remain. Record the check time and outcome. Once deployed and signed off, the stack and its schedules stay running until the [end-of-program teardown](../../GOVERNANCE.md#end-of-program-teardown).

## 8. Sign-off

The Internal Auditor [recorded findings on #111](https://github.com/340Collective/GRC-Projects/issues/111#issuecomment-7530787021); the independent [partner results merged in #271](https://github.com/340Collective/GRC-Projects/pull/271). The result is **not accepted; not tested on AWS**. 13-F1 and 13-F2 (medium) cover the missing live recovery evidence and the limits of a deployment with runtime off. RTO, RPO, restore integrity, cleanup, failure alerting and approver separation remain unverified. 13-F3 and 13-F4 (low) cover revisit and teardown dates; #275 updates the partner document for 13-F4. The ISSM owns the January decision to authorize a live exercise with a test plan or record closure as not tested. ISSO validation and final project approval are not recorded here. The [Phase 1 assessment](https://github.com/340Collective/GRC-Projects/pull/190) is tracked on [#121](https://github.com/340Collective/GRC-Projects/issues/121); it does not sign off this project.
