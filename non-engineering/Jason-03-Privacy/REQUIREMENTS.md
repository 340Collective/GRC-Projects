# Project 03: Privacy Operations Requirements

**Organization:** 340 Collective

**Document status:** Draft version 0.1a. Submitted for requirements acceptance; not accepted

**Prepared by:** Internal Auditor (partner for 03)

**Engineer:** Automation Engineer

**Requirements acceptance:** the ISSM, at kickoff; not yet recorded

**Date:** 7 December 2026; v0.1a 8 December 2026

**Project item:** #31

> These requirements are late (Day 1 was 2 November 2026) and kept to one page so the build can start.

## 1. Purpose

Know where personal data is held and why, and answer data subject requests (DSARs) on time, with a human approval before anything leaves the account.

## 2. Scope

| Item | In or out | Basis |
| --- | --- | --- |
| Personal data stored in the AWS account, us-east-1 | In | ISSM scope decision, 22 November 2026 (AWS only) |
| Records of processing for the contact form, newsletter, checkout and invoicing, and client file delivery | In, as records only | 03 LAB-STEPS. Third party services (for example the payment provider) are listed as recipients; they are not assessed |
| GDPR Art. 15, 17, 30; CCPA right to know and delete | In | Engineering architecture |
| Real personal data in tests | Out | Synthetic test subjects only |

## 3. Records of processing (RoPA)

Columns: Processing Activity, Purpose, Data Categories, Data Subjects, Lawful Basis, Source, Storage Location (generic, for example "AWS account, S3"), Recipients, Retention Period, Owner (role).

One row each: contact form, newsletter sign ups, checkout and invoicing, client file delivery. A PII inventory tab lists each personal data field (name, email, phone, billing details) with its sensitivity and where it is stored or shared.

## 4. DSAR requirements

| Item | Requirement |
| --- | --- |
| Request types | Access and deletion (rectification and objection logged, handled manually) |
| Identity check | The requester confirms control of the email address on record before any search runs |
| Approval point | The ISSM approves every response package before it is delivered. The ISSO does not approve responses, so the ISSO can validate the build independently |
| Deadline | 30 days from receipt (inside both the GDPR one month and CCPA 45 day clocks); an alert at day 20 |
| Record | Every request, approval and delivery is logged with timestamps |

## 5. Build requirements (Automation Engineer)

1. Store the RoPA, the consent and opt out ledger, and DSAR requests in tables, with timestamps on every change.
2. A DSAR workflow: intake, identity check, locate records across the RoPA systems, wait for approval, deliver.
3. Macie is optional and only as a sampled, scoped job on buckets that can hold personal data, within the USD 10 cap. If not used, the PII inventory is maintained by hand.
4. Use the shared foundation key once deployed, instead of a new key (P1 finding A6).
5. If time is short, a smaller build is acceptable: the tables and the DSAR workflow with approval, without the public API. Record which was built.

## 6. Acceptance test (partner)

Pass requires: one synthetic access request and one synthetic deletion request each complete every step in section 4; neither is delivered without the ISSM's approval; the deletion removes the synthetic subject's records and the log shows it; a request past day 20 raises the alert; test cost is recorded against the cap.

My result is a pass or findings record, not an approval. Because I am both partner and assessor for 03, my phase assessment of 03 is marked partner assessed.

## 7. Deliverables (partner)

RoPA and PII inventory workbook; a DSAR runbook with one synthetic walkthrough; a consent and opt out register (pseudonymous subject IDs); RESULTS.md.

## 8. Open questions

| # | For | Question |
| --- | --- | --- |
| 1 | ISSM | Macie on a sampled job, or a manual PII inventory, given the cap? |
| 2 | ISSM | Full build or the smaller build (section 5, item 5)? |

## 9. Handling

The repository is private, but the program's data rules still apply: no real personal data, account IDs, ARNs, undocumented resource names, emails or raw evidence. People are named by role where possible.

## 10. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 7 Dec 2026 | First draft for acceptance |
| 0.1a | 8 Dec 2026 | Header lines name roles, not people; DSAR approver changed from the ISSO to the ISSM, so the ISSO validates independently (#228). No change to scope |
