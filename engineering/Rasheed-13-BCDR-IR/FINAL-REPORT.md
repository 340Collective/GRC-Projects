# Final report: 13 BC/DR and Incident Response Compliance

**Builder's draft, updated 29 November 2026.** The build is merged. No live restore, incident-response exercise or project sign-off is evidenced.

Engineer: Rasheed (ISSE). Partner: Jason (Internal Auditor). Planned build week: 19 to 25 October 2026. Jira epic: GRC-14. Project: [#41](https://github.com/340Collective/GRC-Projects/issues/41). Final report item: [#111](https://github.com/340Collective/GRC-Projects/issues/111).

## 1. Summary

[Build PR #176](https://github.com/340Collective/GRC-Projects/pull/176) merged on 7 November. It adds synthetic DynamoDB and S3 backups, isolated restores, integrity and timing checks, and approval-gated incident response runbooks. The [auditor's 21 November check](https://github.com/340Collective/GRC-Projects/issues/111#issuecomment-7054633141) found no project stack in us-east-1. The [merged Phase 1 assessment](https://github.com/340Collective/GRC-Projects/pull/190) records that neither the project stack nor the shared foundation stack was present at that check. No later deployment or live test is recorded on #111.

Jason [recorded the run-or-defer decision on #111](https://github.com/340Collective/GRC-Projects/issues/111#issuecomment-7251918694): run the live component test if `grc-bcdr` is deployed by 7 December 2026; otherwise the partner records findings there and the report states that the project was not tested on AWS. His [requirements amendment, #235](https://github.com/340Collective/GRC-Projects/pull/235), is proposed. It does not approve deployment settings or establish a recovery result.

The scope is component recovery. Neither website availability nor end-to-end client-data recovery has been demonstrated. Control mappings for 06 remain [proposed](docs/CONTINUE-BUILD.md); there is no verified ASFF control result.

## 2. Before (manual)

An operator would select a recovery point, restore an isolated copy, check counts and hashes, record timings and remove the copy. No timed manual baseline was recorded, so time saved cannot be calculated.

## 3. After (automated)

The merged template defines daily backups, a quarterly restore workflow, validation, reporting and cleanup. The template is designed to route failed or late tests as findings and to require a separate approver for destructive sandbox runbook steps. Neither path is verified live.

| Decision before deployment | Engineering recommendation and trade-off |
| --- | --- |
| Component targets | Jason recommends a 2h component RTO within the 4h client-data service objective. Faris must decide whether to use 2h or the full 4h per component. The business RPO remains 24h; the separate 8h/24h website objective needs a service test. |
| Backup and monitor schedules | Prefer twice-daily backups with paired marker refresh if the ISSM approves the extra runs and cost. Even on a successful daily schedule, the recovered marker can approach 29h old; the twice-daily model gives about 18h under the same job-window assumptions. Neither is a measured RPO. The other options in #235 are daily backups with a recorded risk acceptance or a 30h component-only RPO with the 24h business objective retained. Record the decision on the 15-minute cleanup monitor too. See [timing design](docs/TIMING-DESIGN.md). |
| Original evidence retention | Set the number of days that the exact report versions must remain readable. Thirty days does not span quarterly tests. About 100 days could support comparison but increases storage; the [06 planning agreement](https://github.com/340Collective/GRC-Projects/pull/175#issuecomment-6570155183) covers its receiving prefix, not the originals. Faris selects the value for the originals. |

The [conditional foundation approval on #49](https://github.com/340Collective/GRC-Projects/issues/49#issuecomment-7243990538) does not create the key or staging bucket. For the ZIP use the deployed foundation outputs `FoundationKeyArn` and `FoundationStagingBucketName`. Jason proposes a different person for operation and IR approval; Faris must confirm the approver role.

Before creating the stack, verify the approved shared key and its permissions, the uploaded ZIP's exact object version, the working Jira connection and webhook, the independent IR approver, and the subscribed alarm topic. Record the target decision and schedule start. The optional 06/07 receivers can wait for integration. Deploy using the [change-set procedure](../../infrastructure/README.md) from clean main after any approved template changes have merged.

## 4. Metrics

| Scope | Achieved RTO | Achieved RPO | Integrity result |
| --- | --- | --- | --- |
| Synthetic DynamoDB table | Not measured | Not measured | Not tested live |
| Synthetic S3 data | Not measured | Not measured | Not tested live |
| Website / client service | Outside this test | Outside this test | No service recovery claim |

For each component, measure RTO from test start through completion of validation. For RPO, subtract the recovered marker's write-start timestamp from the simulated disruption time; this is the conservative bound. Use the restored data to establish integrity. An unavailable measurement stays unknown.

## 5. Evidence

- [Engineering re-review at fc8cedc](https://github.com/340Collective/GRC-Projects/pull/176#pullrequestreview-5763257609): cfn-lint clean, AWS template validation OK, 48,480 bytes, 122 offline tests passed.
- On 24 November the builder reproduced the [runtime package](docs/SOURCE-AND-BUILD.md) in a temporary directory. The ZIP contained all 10 source modules, byte for byte, and its digest matched the generated manifest. No upload or AWS operation was part of this check. On 29 November the staged ZIP was checked against the ten source blobs on current `main`; the ZIP is 15,313 bytes and has the digest below. There is no S3 object version yet.

| Build artifact at [the reviewed revision](https://github.com/340Collective/GRC-Projects/commit/fc8cedcd63af24bc7240f746a602e3638145e514) | SHA-256 |
| --- | --- |
| Merged CloudFormation template (48,480 bytes) | `e70e6f67e716ad5fed6fa6d1a6947acb8cfd6061f055fbbf3660d97e53ec4f4b` |
| Locally rebuilt runtime ZIP | `88a9f6a5339774acd85a8561f1b86513c7110752f29437d8aa21e60de2ac773b` |

These hashes identify build artifacts. They are not hashes of restored data or operating evidence.
After the exercise, add the sanitized results and evidence-manifest reference: recovery and validation timestamps, counts and hash comparisons, forced failure and its Jira issue, approval decisions, audit records and cleanup. Keep raw evidence and live identifiers outside git.

## 6. Cost

Actual Project 13 test spend is unmeasured. The [Phase 1 assessment](https://github.com/340Collective/GRC-Projects/pull/190) reports USD 2.12 month to date and USD 2.38 forecast on 21 November for the whole account, against the shared USD 10/month cap. The [engineering reserve](docs/REQUIREMENTS-REVIEW-RESPONSE.md) is USD 3/month before inherited scanning costs. Recheck the budget before and after testing and label account totals separately from attributable spend.

## 7. Test cleanup and handover

The local packaging check removed its temporary files and created no cloud resources. There is no live cleanup result yet. After both the successful restore and the forced failure, verify the isolated targets are absent and the protected sources remain. Record the check time and outcome. Once deployed and signed off, the stack and its schedules stay running until the [end-of-program teardown](../../GOVERNANCE.md#end-of-program-teardown).

## 8. Sign-off

The partner has [recorded the test or deferral checkpoint](https://github.com/340Collective/GRC-Projects/issues/111#issuecomment-7251918694). Partner results, sign-off or findings, ISSO validation and final approval are pending. Link the partner's own results and decisions on [#111](https://github.com/340Collective/GRC-Projects/issues/111) after independent testing. The [Phase 1 assessment](https://github.com/340Collective/GRC-Projects/pull/190) is tracked on [#121](https://github.com/340Collective/GRC-Projects/issues/121); it does not sign off this project.
