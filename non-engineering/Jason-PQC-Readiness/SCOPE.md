# Side project: post-quantum cryptography readiness, scope

**Organization:** 340 Collective

**Document status:** Draft version 0.1. Scope for the epic owner's part; not accepted

**Prepared by:** Internal Auditor (epic owner, read only side)

**Engineering:** Automation Engineer (changes and build)

**Risk, validation and detection:** ISSO

**Final approval:** ISSM. Code review: ISSE

**Date:** 8 December 2026

**Epic:** #266

> A side project, run after the program's main work (ISSM, 2026-12-08). Proposed start 2027-01-06. The program now ends 2027-02-15, with teardown Feb 8 to 15, 2027 (#267, PR #268 pending), so the system this project assesses is still running in January.

## 1. Purpose

Find every place the AWS environment relies on cryptography, rate how exposed each one is to a future quantum computer, and record what AWS supports today to reduce that exposure. The result is a ranked list of changes for the Automation Engineer to cost and build, and risk entries for the ISSO. This part assesses; it builds nothing and approves nothing.

## 2. Scope

| Item | In or out | Basis |
| --- | --- | --- |
| The program and business stacks in the AWS account, us-east-1 | In | ISSM scope decisions (AWS only), 2026-10-21 and 2026-11-22 |
| Data in transit: TLS on the website, APIs and AWS service endpoints the stacks call | In | Well-Architected Security pillar, SEC 9 (data in transit) |
| Data at rest: KMS keys, S3, DynamoDB and other stored data | In | Well-Architected Security pillar, SEC 8 (data at rest) |
| Signatures: certificates, code signing, log file validation | In | Integrity of evidence and deploys |
| Stored secrets and parameters | In | SEC 8 |
| Third party services (payment provider, mail, identity) | Out | AWS only scope. Listed as dependencies only |
| Any change to the environment | Out for this part | Built by the Automation Engineer after acceptance |

## 3. Method

1. **Inventory (read only).** From the AWS console and the templates on main: each place cryptography is used, its algorithm or policy, and what it protects. No AWS write actions; no new paid service (GOVERNANCE.md).
2. **Risk rating.** Each item rated High, Medium or Low on two questions: does it rely on public key cryptography that a quantum computer could break (key exchange, RSA or elliptic curve signatures), and how long must the data it protects stay confidential or trusted. Data that must stay confidential for years and crosses a network ranks highest, because it can be recorded now and decrypted later. AWS names this "harvest now, decrypt later" risk as its top priority.
3. **AWS support today.** For each item, the PQC option AWS offers now, with a dated source link. Nothing is assumed.
4. **Recommendations.** For each change: the Well-Architected question it serves, the effort, and a cost estimate for the engineer to confirm against the USD 10 cap.

## 4. Inventory fields (proposed; the ISSO defines the final set)

| Field | Content |
| --- | --- |
| ID | PQC-n |
| Component | Described by role (for example "website distribution", "evidence key"), no real resource names |
| Use | Key exchange in transit, encryption at rest, signature, or secret storage |
| Current algorithm or policy | For example a TLS security policy name, a KMS key spec, a certificate key type |
| Protects | What data or trust it covers, and its classification |
| Confidentiality or trust lifetime | How long the data must stay protected |
| Quantum exposure | Yes or no, and why |
| Risk rating | High, Medium or Low (section 3) |
| AWS option today | The PQC option, if any, with source and date |
| Customer action | None, client update, configuration change, or not available yet |
| Well-Architected question | SEC 8 or SEC 9 |
| Source of evidence | Console page or template, with date checked |

## 5. AWS support found so far (to confirm per item in January)

| Area | What AWS states | Customer action | Source |
| --- | --- | --- | --- |
| AWS service endpoints (KMS, ACM, Secrets Manager, S3, IAM, STS, CloudFormation, DynamoDB and many more) | Hybrid ML-KEM key exchange supported on the endpoints | Update clients (SDKs) | AWS PQ readiness table; AWS Security Blog on KMS, ACM and Secrets Manager |
| Secrets Manager caching clients and agent | Prefer hybrid PQ TLS by default as of April 2026 | Use current clients | AWS What's New, April 2026 |
| CloudFront, viewer to edge | Prefers hybrid PQ key exchange; a TLS security policy with PQ support exists. Origin connections "coming soon" | None for viewers; review the policy | AWS What's New, September 2025; CloudFront developer guide; PQ readiness table |
| Application and Network Load Balancers | PQ key exchange through TLS security policies on listeners | Opt in by changing the listener policy | AWS What's New, November 2025; ELB security policies |
| API Gateway (REST) | PQ TLS policy listed as "coming soon" | Not yet available | PQ readiness table |
| Cognito custom domains | TLS policies that prefer hybrid PQ | Review the domain policy | PQ readiness table |
| KMS signing keys | ML-DSA signing keys available | New key type; signatures only | AWS What's New, June 2025; KMS developer guide |
| Symmetric encryption at rest | Not yet sourced | To source in January | Pending |

## 6. Deliverables (epic owner)

1. This scope, accepted.
2. The inventory with risk ratings, in this folder, by pull request.
3. The recommendations list, handed to the Automation Engineer.
4. A short readiness summary for the final report.

## 7. Sub-issues

| Sub-issue | Owner | Target |
| --- | --- | --- |
| PQC-1 Scope and inventory fields agreed | Internal Auditor with the ISSO | 2027-01-08 |
| PQC-2 Inventory | Internal Auditor | 2027-01-13 |
| PQC-3 Risk ratings and 07 register entries | Internal Auditor; ISSO enters the register | 2027-01-15 |
| PQC-4 AWS support per item, with sources | Internal Auditor | 2027-01-15 |
| PQC-5 Recommendations and handoff | Internal Auditor to Automation Engineer | 2027-01-20 |
| Build items | Automation Engineer | Set by the engineer |
| Detections (health failures, failing component through CloudTrail) | ISSO | Set by the ISSO |

## 8. Open questions

| # | For | Question |
| --- | --- | --- |
| 1 | ISSO | Confirm or change the inventory fields in section 4. |
| 2 | ISSM | Confirm the business stacks (website, intake and similar) are in scope, not only the program stacks. |
| 3 | Automation Engineer | Which client SDKs and runtimes do the stacks use? Endpoint PQ support depends on the client. |

## 9. Handling

The repository is private, but the program's data rules apply: no account IDs, ARNs, key IDs, certificate details or real resource names. People and components are described by role.

## 10. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 8 Dec 2026 | First draft |
