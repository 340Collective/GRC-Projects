# Project 09: Control Testing and Assessment Requirements

**Organization:** 340 Collective

**Document status:** Draft version 0.1a. Submitted for requirements acceptance; not accepted

**Prepared by:** Internal Auditor (partner for 09)

**Engineer:** ISSE

**Requirements acceptance:** the ISSM, at kickoff; not yet recorded

**Date:** 7 December 2026; v0.1a 8 December 2026

**Project item:** #37

> These requirements are late (Day 1 was 2 November 2026) and kept to one page so the build can start.

## 1. Purpose

Test ten controls the same way every time: a written procedure, a sample anyone can reproduce, a recorded result for design and operating effectiveness, and a workpaper per control.

## 2. Scope

AWS only (ISSM scope decision, 22 November 2026). Controls come from the 04 control matrix (#233). Populations come from the 06 evidence lake and the 07 risk register.

## 3. Controls to test

| # | ISO 27001:2022 | Control | Population source | Sample rule |
| --- | --- | --- | --- | --- |
| 1 | 8.5 | MFA for console users | IAM credential report (06 evidence) | All console users (population is small) |
| 2 | 8.2 | Privileged access limited | IAM principals with administrator rights | All |
| 3 | 8.15 | Trail logging and validation | Daily trail evidence (06, CCF-MON-02) | 5 random days in the period |
| 4 | 8.24 | Encryption at rest | S3 encryption evidence (06, CCF-CRY-05) | All buckets |
| 5 | 8.9 | Configuration recording | Config recorder evidence (06, CCF-CFG-02) | 5 random days |
| 6 | 8.16 | Monitoring and findings | Security Hub evidence (06, CCF-MON-01) | 5 random days; "input unavailable" if Security Hub is off |
| 7 | 8.32 | Change management | Running stacks compared with templates on main | All program stacks |
| 8 | 5.18 | Access review | 08 review campaign results | All review actions |
| 9 | 8.13 | Backup | AWS Backup jobs | All jobs in the period |
| 10 | 5.24 | Incident response readiness | 07 risk register entry and 13 IR records | 1 record |

Samples are drawn with a recorded seed so the same sample can be redrawn.

## 4. Checklist columns

Control, Test Procedure (inquiry, inspection or re-performance), Evidence Reviewed, Finding, Severity (High, Medium, Low), Action Plan, Owner (role), Due Date.

## 5. Build requirements (ISSE)

1. A test library holding the ten procedures above.
2. A sampler that draws from each population with a recorded seed.
3. A recorder that keeps every result, including earlier ones.
4. One workpaper per control, in an encrypted bucket, using the shared foundation key once deployed (P1 finding A6).
5. If time is short, a smaller build is acceptable: the sampler and the recorder, with workpapers written by hand. Record which was built.

## 6. Acceptance test (partner)

Pass requires: one control runs end to end; rerunning with the same seed reproduces the same sample; the workpaper matches the procedure; a missing population is recorded as "input unavailable", not as a pass; test cost is recorded against the USD 10 cap.

My result is a pass or findings record, not an approval. Because I am both partner and assessor for 09, my phase assessment of 09 is marked partner assessed.

## 7. Deliverables (partner)

The completed ten control checklist and a two page internal audit report (scope, approach, results, findings with severity and action plans, conclusion); RESULTS.md.

## 8. Open questions

| # | For | Question |
| --- | --- | --- |
| 1 | ISSM | Full build or the smaller build (section 5, item 5)? |
| 2 | ISSE | Several populations do not exist yet (08 review, 13 backups, Security Hub). Test them as "input unavailable" this period? |

## 9. Handling

The repository is private, but the program's data rules still apply: no account IDs, ARNs, user names, undocumented resource names, emails or raw evidence. People are named by role where possible.

## 10. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 7 Dec 2026 | First draft for acceptance |
| 0.1a | 8 Dec 2026 | Header lines name roles, not people (#228). No change to scope or requirements |
