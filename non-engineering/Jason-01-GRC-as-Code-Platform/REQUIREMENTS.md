# Project 01: GRC-as-Code Platform Requirements

**Organization:** 340 Collective

**Document status:** Draft version 0.1. Submitted for requirements acceptance; not accepted

**Prepared by:** Jason (Internal Auditor, partner for 01)

**Engineer:** Faris (ISSM, builds 01)

**Requirements acceptance:** Adam (ISSO), since Faris builds 01

**Date:** 3 December 2026

**Project item:** #29

> These requirements are late. The 01 core slice was built and merged before them (#179, merged 7 November 2026). They record what the partner needs from the platform as built and from the remaining slices, and they answer the open parameters the template leaves to the partner.

## 1. Purpose

Show, with evidence, how 340 Collective's AWS account maps to the SOC 2 Common Criteria (CC1 to CC9), using the platform's findings pipeline (Security Hub to EventBridge to Jira) as the main evidence source.

## 2. Scope

| Item | In or out | Basis |
| --- | --- | --- |
| 340 Collective AWS account, us-east-1 | In | ISSM scope decision, 22 November 2026 (AWS only) |
| SOC 2 2017 Trust Services Criteria, Common Criteria CC1 to CC9 | In | 01 LAB-STEPS |
| ASFF `SecurityControlId` from the program control matrix | In | README section 4; the matrix in this folder |
| GitHub, Jira, Okta | Out | ISSM scope decision, 22 November 2026. Jira is used only as the ticket destination, not assessed |
| Google Workspace, Stripe | Out, pending confirmation | ISSM decision, 22 November 2026 |

## 3. Decisions the template leaves to the partner

The `grc-platform` template defers three parameters to these requirements.

| Parameter | Requirement | Reason |
| --- | --- | --- |
| Security Hub standards | AWS Foundational Security Best Practices (FSBP) only. No CIS or NIST 800-53 standard | One standard keeps per check cost low under the USD 10 cap (GOVERNANCE, Running system cost). FSBP covers the CC6, CC7 and CC8 controls this mapping needs |
| Jira site and project | The program's Jira site and project key `GRC` | The project where remediation issues are tracked |
| Jira activation | Keep Jira delivery off until the partner acceptance test, then enable for the test and leave on | Lets the atomic claim follow up (deferred in #179) land before real tickets are created |

**Dependency:** as of 29 November 2026, Security Hub (both the new console and Security Hub CSPM) and GuardDuty are not enabled in us-east-1 (Internal Auditor console check). With Security Hub off, the platform has no findings and cannot be accepted. **Decision needed (ISSM):** enable Security Hub with FSBP only for the acceptance test and keep it on until teardown, or accept 01 as untested and record the gap.

## 4. Mapping requirements

1. One row per SOC 2 Common Criteria group, CC1 to CC9, with at least one AWS control each.
2. Columns: Criteria ID, Criteria Summary, AWS Control, How It Is Configured, Evidence Item, Evidence Date, Owner (role), Status (Met, Partial, Not Met, Not applicable).
3. Each AWS control also carries its ASFF `SecurityControlId` where the control matrix has one.
4. Criteria that AWS cannot evidence (mostly CC1 governance and CC2 communication) are marked "process control, evidence outside AWS" and point to the program record (GOVERNANCE.md, the 05 policies), not left blank.

Planned mapping (to be confirmed in the sheet):

| Criteria | AWS control |
| --- | --- |
| CC1 Control environment | Process: roles and separation of duties (GOVERNANCE.md) |
| CC2 Communication and information | Process: alert routing to owners (SNS, Jira) |
| CC3 Risk assessment | 07 risk register and 04 gap analysis outputs |
| CC4 Monitoring activities | Security Hub FSBP score; 06 evidence freshness alarm |
| CC5 Control activities | Config recorder; guardrails from 11 |
| CC6 Logical and physical access | IAM: MFA for console users and root, no long lived access keys, least privilege groups |
| CC7 System operations | CloudTrail multi-region with validation; Security Hub and GuardDuty findings routed to Jira |
| CC8 Change management | Resources deployed only by CloudFormation from `main`, tagged `grc-project` |
| CC9 Risk mitigation | AWS as a vendor: AWS Artifact SOC 2 and ISO 27001 reports |

## 5. Acceptance test (partner)

Pass requires all of the following:

1. Security Hub is enabled with FSBP, and its findings carry ASFF `Compliance.RelatedRequirements`.
2. One real failed control produces exactly one Jira issue in project `GRC` (no duplicate on a second run).
3. The Jira issue description and comments render correctly (ADF, fixed in #179).
4. Every CC row in the mapping sheet has evidence dated within the test week, or a stated reason.
5. The four baseline controls in the LAB-STEPS are evidenced: MFA on root and all human users; CloudTrail in all regions; default encryption on every S3 bucket; S3 access or CloudFront logging on.
6. Test cost is recorded against the USD 10 cap.

Known result before testing: MFA on all human users is not met (4 of 10 console users without MFA, 29 November 2026).

My result is a pass or findings record on the 01 Final report item, never an approval. Adam gives final approval, since Faris built 01.

## 6. Deliverables (partner)

1. This requirements file.
2. The SOC 2 mapping sheet (CSV) in this folder.
3. A half page coverage summary: criteria mapped, evidence captured, open gaps.
4. RESULTS.md with the acceptance test result.

Because I am both partner and assessor for 01, my phase assessment of 01 is marked partner assessed.

## 7. Open questions

| # | For | Question |
| --- | --- | --- |
| 1 | Faris | Security Hub and GuardDuty are off. Enable Security Hub (FSBP only) for 01, or record 01 as untested? |
| 2 | Faris | Confirm Google Workspace and Stripe are out of scope. |
| 3 | Faris | When will the Jira activation slice (with the atomic claim) be ready for the acceptance test? |

## 8. Handling

This repository is private, but the program's data rules still apply: no account IDs, ARNs, undocumented resource names, personal emails, credentials or raw evidence. Screenshots stay private; the sheet links sanitized evidence only.

## 9. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 3 Dec 2026 | First draft for acceptance |
