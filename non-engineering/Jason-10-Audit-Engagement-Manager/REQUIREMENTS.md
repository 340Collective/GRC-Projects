# Project 10: Audit Engagement Manager Requirements

**Organization:** 340 Collective

**Document status:** Draft version 0.1. Submitted for requirements acceptance; not accepted

**Prepared by:** Jason (Internal Auditor, partner for 10)

**Engineer:** Maria (Automation Engineer)

**Requirements acceptance:** the ISSM, at kickoff; not yet recorded

**Date:** 5 December 2026

**Project item:** #38

> These requirements are late (Day 1 was 26 October 2026). They are kept short so the build can start: what the tracker must do, the SLA rules, and how the partner tests it.

## 1. Purpose

Run a mock external audit engagement for 340 Collective: every evidence request (PBC) has an owner and a due date, every finding follows one remediation path to closure, and nothing goes overdue without a reminder.

## 2. Scope

| Item | In or out | Basis |
| --- | --- | --- |
| The 340 Collective AWS account, us-east-1, as the system under audit | In | ISSM scope decision, 22 November 2026 (AWS only) |
| Evidence from the 06 evidence lake and the 09 workpapers | In | 10 LAB-STEPS |
| SOC 2 and ISO 27001:2022 audit support (clauses 9.2 and 10.2) | In | Engineering architecture |
| GitHub, Jira, Okta, Google Workspace, Stripe as audited systems | Out | ISSM scope decision, 22 November 2026 |
| Real client data | Out | Synthetic requests and findings only |

## 3. Engagement roles (by role, for the mock audit)

| Role | Played by |
| --- | --- |
| External auditor | Internal Auditor |
| Control owner | ISSO |
| Engagement owner (approves remediation plans) | ISSM |
| Stakeholder (reads status) | Business Owner |

## 4. PBC request list

Columns: Request ID, Control, Item Requested, Requested Date, Due Date, Owner (role), Status.

Status values: open, received, accepted, rejected. A rejected request returns to open with the auditor's note.

Minimum content for the test: five synthetic requests mapped to 04 controls (for example 8.5 MFA, 8.15 logging, 8.24 encryption, 8.13 backup, 5.18 access review), each answerable from 06 evidence.

## 5. Findings and remediation log

Columns: Finding ID, Description, Severity, Owner (role), Remediation Plan, SLA Due Date, Status, Date Closed.

SLA rules (days from the date the finding is raised):

| Severity | Remediation due |
| --- | --- |
| High | 30 days |
| Medium | 60 days |
| Low | 90 days |

Remediation path: open, remediation planned (owner submits a plan; engagement owner approves), remediated (owner submits proof), validated (auditor retests), closed. The auditor validates; the owner never closes their own finding.

## 6. Build requirements (Automation Engineer)

1. Store PBC requests and findings with the columns above, and keep each status change with a timestamp.
2. An upload of evidence marks its request received and records the object checksum.
3. A daily reminder lists each owner's overdue requests and findings (IDs and titles only, no evidence content).
4. A weekly status report: requests by status, findings by state, overdue counts, items closed.
5. Evidence is encrypted, temporary, and deleted at teardown; use the shared foundation key once it is deployed, instead of a new key (P1 assessment finding A6).
6. Keep within the USD 10 monthly cap. If the full portal (Cognito, API Gateway) does not fit the time left in the program, a smaller build is acceptable: the tables, the reminder and the status report, with requests and findings entered by script. Record which was built.

## 7. Acceptance test (partner)

Pass requires all of the following:

1. One synthetic PBC request goes from open to received to accepted, with the owner, due date and checksum recorded.
2. One synthetic request set past its due date appears in the next daily reminder.
3. One synthetic High finding moves through every remediation state, with the plan approved by the engagement owner role and validated by the auditor role, and its SLA due date is 30 days from creation.
4. The weekly status report counts match the tables.
5. No evidence content appears in reminder emails or logs.
6. Test cost is recorded against the USD 10 cap.

My result is a pass or findings record on the 10 Final report item, never an approval. Because I am both partner and assessor for 10, my phase assessment of 10 is marked partner assessed.

## 8. Deliverables (partner)

1. This requirements file.
2. The PBC request list and findings log templates (CSV) in this folder.
3. An evidence intake tracker: Request ID, File Name, Date Received, Complete, Auditor Comments.
4. A one page engagement status summary after a short closing meeting.
5. RESULTS.md with the acceptance test result.

## 9. Open questions

| # | For | Question |
| --- | --- | --- |
| 1 | ISSM | Full portal or the smaller build (section 6, item 6), given the December close? |
| 2 | Automation Engineer | Can the 06 evidence lake be read by the 10 tracker directly, or should requests point to 06 package manifests? |

## 10. Handling

The repository is private, but the program's data rules still apply: no account IDs, ARNs, undocumented resource names, personal emails, credentials, client data or raw evidence. People are named by role where possible.

## 11. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 5 Dec 2026 | First draft for acceptance |
