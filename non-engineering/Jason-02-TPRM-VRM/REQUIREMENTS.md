# Project 02: Third Party and Vendor Risk Management Requirements

**Organization:** 340 Collective

**Document status:** Draft version 0.1a. Submitted for requirements acceptance; not accepted

**Prepared by:** Internal Auditor (partner for 02)

**Engineer:** Automation Engineer

**Requirements acceptance:** the ISSM, at kickoff; not yet recorded

**Date:** 7 December 2026; v0.1a 8 December 2026

**Project item:** #30

> These requirements are late (Day 1 was 9 November 2026) and kept to one page so the build can start.

## 1. Purpose

Give every vendor one path: collect documents, score risk the same way every time, assign a tier, and never let a reassessment date pass silently.

## 2. Scope

| Item | In or out | Basis |
| --- | --- | --- |
| Vendors: AWS, the payment provider, the domain registrar | In | 02 LAB-STEPS |
| Evidence: public trust center pages, SOC 2 summaries, AWS Artifact reports | In | Public or AWS provided documents only |
| Access to vendor systems | Out | ISSM scope decision, 22 November 2026 (AWS only). Vendors are scored from their documents, not assessed directly |
| SOC 2 CC9.2; ISO 27001:2022 5.19 to 5.22 | In | Engineering architecture |

## 3. Questionnaire and scoring

25 questions across: access control, encryption, incident response and breach notification, business continuity, data handling, subprocessors, compliance certifications.

| Answer | Score |
| --- | --- |
| Yes | 2 |
| Partial | 1 |
| No, or no evidence | 0 |

Weight: encryption and breach notification questions count double. Every answer records its source link.

## 4. Tier rules

Weighted score as a percentage of the maximum:

| Tier | Score | Reassessment |
| --- | --- | --- |
| Low risk | 80 percent or more | Every 24 months |
| Medium risk | 60 to 79 percent | Every 12 months |
| High risk | Below 60 percent | Every 6 months, plus follow up requests |

A vendor that holds client data or payment data is at least Medium, whatever its score.

## 5. Build requirements (Automation Engineer)

1. A vendor registry table: vendor, service, data shared, weighted score, tier, reassessment date.
2. A scorer that applies sections 3 and 4.
3. A reminder before each reassessment date.
4. Document reading (Textract, Comprehend) is optional and only within the USD 10 cap; manual entry of answers is acceptable.
5. Use the shared foundation key once deployed (P1 finding A6).

## 6. Acceptance test (partner)

Pass requires: one synthetic vendor's weighted score and tier match my sheet exactly; the client data rule in section 4 is applied; a reassessment date in the past triggers the reminder; test cost is recorded against the cap.

My result is a pass or findings record, not an approval. Because I am both partner and assessor for 02, my phase assessment of 02 is marked partner assessed.

## 7. Deliverables (partner)

The 25 question questionnaire with weights; a scorecard for the three vendors with source links; a one page vendor risk report; RESULTS.md.

## 8. Open questions

| # | For | Question |
| --- | --- | --- |
| 1 | ISSM | Confirm scoring the payment provider and registrar from public documents is within the AWS only scope (no access to their systems). |
| 2 | ISSM | Document reading services, or manual entry, given the cap? |

## 9. Handling

The repository is private, but the program's data rules still apply: no account IDs, contract terms, personal emails or confidential vendor documents; public links only. People are named by role where possible.

## 10. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 7 Dec 2026 | First draft for acceptance |
| 0.1a | 8 Dec 2026 | Header lines name roles, not people (#228). No change to scope or requirements |
