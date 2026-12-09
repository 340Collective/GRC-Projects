# Project 13: BC/DR and Incident Response Requirements

**Organization:** 340 Collective  
**Document status:** Version 0.3c (amendment). Version 0.2 was accepted by the ISSM on 25 October 2026 (PR #170). Version 0.3 was accepted by the ISSM on 30 November 2026, with the section 9 decisions recorded on #111  
**Prepared by:** Internal Auditor (partner for 13)
**Engineering reviewer:** ISSE
**Requirements acceptance:** ISSM. v0.2 accepted 25 October 2026; v0.3 accepted with decisions on #111, 30 November 2026  
**Date:** v0.2 20 October 2026; v0.3 29 November 2026; v0.3b 7 December 2026; v0.3c 8 December 2026 
**Repository location:** `non-engineering/Jason-13-BCDR-IR/REQUIREMENTS.md`  
**Project record:** https://github.com/340Collective/GRC-Projects/issues/41

> v0.3 keeps every v0.2 requirement unless section 9 changes it. Section 9 answers the engineering response to the v0.2 open questions (the ISSE's engineering response and timing design for 13, merged with #176 on 7 November 2026). The ISSM's decisions on section 9 (30 November 2026) are recorded on #111 and summarized in each section below.

## 1. Purpose and objectives

Provide 340 Collective with a practicable incident response (IR) plan and demonstrable business continuity/disaster recovery (BC/DR) testing for its website and client data. Establish measurable recovery objectives, exercise response procedures, and retain sanitized evidence that an independent partner can assess.

## 2. Proposed recovery objectives

| Business service/data | Proposed RTO | Proposed RPO | Status |
| --- | --- | --- | --- |
| Client data | 4 hours | 24 hours | Proposal; feasibility and acceptance pending |
| Public website | 8 hours | 24 hours | Proposal; feasibility and acceptance pending |

**Definitions:** RTO is the maximum targeted time from an interruption to restoration of the specified service or data access. RPO is the maximum targeted age of recoverable data, measured backward from the disruption. These are initial targets to validate, not promises of demonstrated capability.

**Measurement:** RTO is measured to the point the service or data is usable again, not to completion of the restore job. RPO is measured from the disruption time back to the timestamp of the latest successfully recoverable data, not from when a backup job finished. Example: disruption at 14:00, latest recoverable data from 08:00, demonstrated RPO 6 hours, which meets a 24 hour target. A completed restore job alone does not show that either RTO or RPO was achieved.

**Three levels of recovery, recorded separately:**

| Level | What it shows | Evidence |
| --- | --- | --- |
| Technical restore | The restore job completed | Restore job record and timestamps |
| Data integrity | Restored data matches the source | Record counts, checksums |
| Service recovery | The website or client data is usable again | Service check after reconnection |

**Rationale to validate:** Prioritize access to client data ahead of public website availability, while assuming a low cost, small scale design; a 24 hour RPO implies a potential loss of up to 24 hours of changes if backups/snapshots are only daily. The ISSE should flag whether the actual data classes and business impacts require tighter objectives. The ISSM should decide whether residual risks are acceptable.

**Scope clarification needed:** Identify the precise website deployment and client data stores, service dependencies, backup frequency, replication/restore approach, and starting/ending timestamps for measuring each objective.

## 3. Recovery design and first test scope

Minimum review scope:

- Website recovery approach (e.g., redeploy from version controlled source and restore required configuration/content, as applicable).
- Client data backup and restore path, including encryption, recovery point retention, access restrictions, and integrity validation.
- Dependencies that could prevent restoration (identity/permissions, keys, networking, cloud services, DNS, configuration, payment related dependencies where in scope).
- One **small synthetic data table** restored to an isolated test target in the first automated DR test, consistent with the engineering lab instructions.
- Automatic cleanup of temporary restored targets after each test; no changes to production records during validation.
- One deliberately **forced failure** to confirm expected detection/routing and creation of a Jira issue through the designed integration, without manually duplicating Jira task tracking.

Engineering to assess feasibility against the shared AWS permissions boundary and the program wide **USD 10/month AWS cap**. Any access change or budget exception goes through the project change process before implementation. Tests must not expose real client data.

## 4. Incident response plan requirements

Prepare an IR plan covering:

1. **Purpose**: objectives, applicability, and assumptions.
2. **Scope**: systems, data, incidents, and exclusions.
3. **Roles and contacts**: incident lead, engineering, business owner, escalation, and approval responsibilities (use role labels, not personal contact details, in the repository).
4. **Detection and triage**: consider GuardDuty findings, CloudTrail alerts, and Stripe dispute notices, as specified in the Project 13 lab instructions. The ISSE to confirm which detection sources are currently operational, which need implementing, and any dependencies. Also cover verification, severity, and evidence capture.
5. **Containment**: isolate affected resources/accounts while preserving evidence and requiring appropriate authorization.
6. **Eradication**: remove root cause, rotate affected credentials safely, and verify remediation.
7. **Recovery**: staged restoration, validation, monitoring, and communication; map to approved recovery objectives.
8. **Lessons learned**: root cause review, corrective actions, owners, and follow up dates.

Document escalation and communication triggers, evidence handling, and where destructive actions require human approval.

## 5. Tabletop exercise requirements

**Scenario:** A phished Google Workspace login leads to exposure of client files.  
**Duration:** 60 minutes.  
**Participants:** Relevant response, engineering, and business decision roles (to be confirmed).  
**Exercise:** Walk through detection, severity assessment, escalation, containment, eradication, recovery, communication, and lessons learned. Identify unclear decisions, gaps, and action owners.

**Outputs:** Sanitized tabletop summary; decisions and timeline; observed gaps; recommended actions, owners and due dates; completed sample incident report.

**Incident report template fields:** Incident ID, Date Detected, Reporter, Severity, Systems Affected, Timeline, Root Cause, Actions Taken, Lessons Learned, Follow-Up Owner.

## 6. Required engineering evidence and acceptance test

The ISSE to provide an accessible demonstration and sanitized evidence for the Internal Auditor to assess, including:

- Recovery runbook and covered resources (without sensitive identifiers).
- Backup/recovery point configuration and relevant retention settings.
- DR test execution timestamps sufficient to calculate **actual RTO** and **actual RPO** and compare them to the agreed targets.
- Restored test target validation: counts/checksums or comparable integrity checks, without logging record contents.
- Proof that temporary restored resources were cleaned up.
- Evidence of the **forced failure test**, resulting finding/event, and automated Jira issue creation as designed.
- Security control evidence for access separation, encryption, audit logs, and required approval points, consistent with the engineering architecture.
- Test cost and resource usage sufficient to evaluate the project wide budget limit.

**Component level results:** if the test restores only a component (for example the small synthetic table), the result is recorded as component level. It is not evidence that the full website or client data service meets its RTO. The acceptance record states what was tested, what passed, what remains untested, and any limitations or findings.

**Consultation, not authorization:** sharing this draft with the ISSE is for feasibility review. Implementation starts only after the ISSM accepts the requirements.

**Assessment outcome:** The Internal Auditor records **Pass** only when the agreed scope is demonstrated and each accepted criterion is met; otherwise records **Findings** with observed facts, impact, and remediation request. Partner sign off is an assessment, **not project approval**. The ISSO validates and the ISSM makes the final approval decision under the lab workflow.

## 7. Open questions for the ISSE

1. Do the 4h/24h client data and 8h/24h website objectives appear feasible within the current architecture and budget? If not, what alternatives and trade offs do you recommend?
2. Exactly which resources and dependencies will the first test cover, and what is excluded?
3. How will actual RTO/RPO be computed, especially for the website versus the small table DR test?
4. Can the forced failure path safely prove event routing and Jira issue creation with available permissions?
5. What logs, screenshots, sanitized reports, or walkthrough access can you provide for the independent assessment?
6. Are any access change PRs, costs, or outside team decisions blocking the build?
7. Which IR runbook steps require human authorization and who will exercise those approvals?

## 8. Decision and review record

| Item | Owner | Current state |
| --- | --- | --- |
| Draft requirements and acceptance criteria | The Internal Auditor | v0.3 submitted 29 Nov |
| Technical scope, feasibility, and budget assessment | The ISSE | Answered at design level (#176 docs, 3 Nov) |
| Alignment on recovery objectives and tabletop scenario | The Internal Auditor and the ISSE | Pending |
| Requirements acceptance and PR merge | The ISSM | v0.2 accepted 25 Oct; v0.3 accepted 30 Nov (#111) |
| Engineering build and code review | The ISSE and the Automation Engineer | Build merged 7 Nov (#176); not deployed as of 29 Nov; builder's draft report in #201 |
| Partner test results, tabletop, and BC/DR record | The Internal Auditor | After build and exercise |
| Validation / final project approval | The ISSO and the ISSM | Later project stage |

**Handling:** The GitHub repository is private, but the program's data rules still apply. Never publish account IDs, ARNs, real resource names, personal emails, credentials, client data, or raw incident evidence. Keep sensitive operational evidence in an approved restricted location and refer to sanitized summaries in the repository.

**Submission note:** Submitted by pull request within the Internal Auditor's non-engineering folder, as confirmed by the ISSM on Issue #41 (Oct 21, 2026). The ISSM accepts the requirements and merges the PR; the author does not merge their own PR. Do not update Jira manually unless directed.

## 9. Version 0.3 amendment

### 9.1 Two RTO clocks: component and service

Section 2 defines service RTO: from the interruption to the point the service or data is usable again. The build measures something narrower, and both are valid if they are kept apart.

| Measure | Clock starts | Clock stops | What it shows |
| --- | --- | --- | --- |
| Component RTO | Test start recorded by the controller (the simulated interruption) | The single validation completion instant, captured after integrity, configuration and recovered marker checks | One synthetic source can be restored and validated in time |
| Service RTO | The interruption | The website or client data is usable again (service recovery level in section 2) | The business service is back |

Requirements:

1. Component results are reported as component results. A component pass is never recorded as a service RTO pass.
2. The validation completion instant is the only stop point for component RTO. A completed restore job, an API success, or a polling guard is not a stop point.
3. The one hour polling guard and three hour workflow timeout are lab limits. Reaching either is a failed or incomplete test, recorded with its reason. It is not a measured RTO.
4. Service RTO for client data and the website stays untested in this build. The acceptance record lists it under "remains untested".

### 9.2 Component RTO and RPO thresholds

The build tests two synthetic components (a DynamoDB table and an S3 bucket). The ISSE recommends treating both as client data components against the 4 hour RTO and 24 hour RPO.

Requirement for acceptance testing: each component passes if its component RTO is at most 7,200 seconds and its marker age RPO is at most 86,400 seconds, both measured per section 9.1.

**ISSM decision (30 November 2026, #111): Option B, 7,200 seconds per component; RPO stays 86,400 seconds.** The question was whether this is enough, or whether each component gets a smaller share of the 4 hour budget because a real client data recovery would restore several components in sequence. Option A: each component tested against the full 4 hours (simple; overstates readiness). Option B: each component tested against half, 2 hours (stricter; closer to a real sequence).

**Partner recommendation (Internal Auditor): Option B, 7,200 seconds per component.** A real client data recovery restores more than one component, often one after another, so a component that uses the whole 4 hours leaves nothing for the rest. Testing against half shows margin instead of assuming it. The RPO threshold stays 86,400 seconds, because marker age does not add up across components the way restore time does.

The acceptance test still records each component RTO against both thresholds (7,200 and 14,400 seconds), so both results stay on record.

### 9.3 RPO and backup cadence

The engineering timing analysis (TIMING-DESIGN.md) shows that with one backup a day, the newest recoverable marker can be up to about 29 hours old at some interruption times (24 hour interval, plus 1 hour marker lead, plus up to 4 hours for the backup to start and complete). A 24 hour RPO is therefore not met at every interruption time with daily backups. Twice daily backups give about 18 hours in the same worst case.

Requirements:

1. Every measured marker age RPO above 86,400 seconds is a finding, whatever the cadence.
2. A scheduled test that happens to fall in a favorable window (for example a 09:00 test recovering the same day's marker) shows the test passed. It does not show the 24 hour RPO holds at any time. The acceptance record says so.

**ISSM decision (30 November 2026, #111): Option B, risk acceptance.** Daily backups stay; the 24 hour RPO can be exceeded by up to about 5 hours (synthetic data only). Revisit after the live test and no later than 31 December 2026. The options were: Option A: approve twice daily synthetic backups and marker refresh as a limited exception to GOVERNANCE's "daily or slower" rule, with the 15 minute cleanup monitor disclosed, subject to the budget check in 9.6. Option B: keep daily backups and record a risk acceptance that the 24 hour RPO can be exceeded by up to about 5 hours. Option C: change the component RPO to 30 hours for this lab. The business objective in section 2 stays 24 hours under every option.

### 9.4 Evidence retention

Requirements:

1. DR reports, baselines and IR or tabletop records stay readable at least until the end of program teardown (finishing 15 February 2027, owner decision of 8 December 2026, #267), so partner testing, integration week and the final assessments can use them.
2. EvidenceRetentionDays has no default and must be set before deployment. A value of about 100 days, as proposed in the 06 discussion, meets requirement 1 for any test run from now on.
3. Event pinned original versions stay readable for the same period, so a later consumer can verify the exact version it was sent.
4. Anything longer than GOVERNANCE's general 30 day evidence expiry is an exception and is recorded before use.

**ISSM decision (30 November 2026, #111):** retention approved at 100 days, as a recorded exception to the 30 day rule. Revisit at teardown (recorded as 18 January 2027; teardown now finishes 15 February 2027 under #267, and 100 days still covers it).

### 9.5 Detection sources

| Source | Status for this build | Requirement |
| --- | --- | --- |
| Backup, workflow and validation outcomes | Built (alarms and findings) | Live alarm receipt and Jira routing shown in the forced failure test |
| CloudTrail | Account trail exists, is multi-region and is logging (Internal Auditor console check, 21 November 2026) | Show the evidence collector reads the records it relies on |
| GuardDuty | Not enabled (Internal Auditor console check, 7 December 2026). ISSM decision of 7 December 2026 (#63): GuardDuty stays off | Recorded as deferred; the IR plan gives an interim manual check |
| Google Workspace and Stripe alerts | Outside AWS | Covered by the IR plan and tabletop as manual procedures, not automation |
| AWS Config (shared with 06) | Existing account recorder | Not counted as a 13 detection integration |

Requirement: each deferral is listed in the final report with its interim procedure. No source is reported as covered unless a test or record shows it.

### 9.6 Approver separation and cost

Requirements:

1. The IR approver is a different person from the operator who starts the runbook. Proposed: the ISSE operates; the ISSM approves. **ISSM decision (30 November 2026, #111):** confirmed. The ISSE operates; the ISSM approves and does not operate.
2. Evidence of separation is a negative test: the operator cannot approve their own quarantine or release step. Sanitized approve, reject and timeout outcomes are kept. Role labels only in the repository.
3. Before the live test, the final report records the program forecast, the 13 incremental estimate, and the headroom left under the USD 10 cap. On 21 November 2026 the account budget showed USD 2.12 spent and USD 2.38 forecast for November; 13's provisional reserve is USD 3 a month before Inspector scanning.

### 9.7 Status of the v0.2 open questions (section 7)

| # | Question | Status |
| --- | --- | --- |
| 1 | Feasibility of 4h/24h and 8h/24h | Answered for components; RPO cadence risk found (9.3) |
| 2 | Resources covered and excluded | Answered: two synthetic components; website and full service excluded |
| 3 | How RTO/RPO are computed | Answered; clocks defined in 9.1 |
| 4 | Forced failure to Jira | Designed; needs the live test |
| 5 | Evidence for the assessment | Answered at design level; live evidence after deployment |
| 6 | Blockers | Not deployed as of 7 December 2026, so the live test is deferred (9.8). The decisions in 9.2 to 9.6 were made by the ISSM on 30 November 2026 (#111) |
| 7 | Human approvals | Designed (approval step before sandbox changes); approver confirmed (9.6) |

### 9.8 Live test: run or defer

Partner decision (29 November 2026, on #228): run the live component test if the 13 BC/DR stack is deployed by 7 December 2026. Otherwise defer it: the partner records findings on #111, and 13 is reported as not tested on AWS, with the builder's local checks (#201) as the only evidence. Either way the results go in RESULTS.md in this folder.

Outcome (7 December 2026): not deployed, so the live test is deferred. Findings are on #111 and the results are in RESULTS.md (#271).

### 9.9 Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.2 | 20 Oct 2026 | Draft for feasibility review; accepted by the ISSM 25 Oct 2026 |
| 0.3 | 29 Nov 2026 | Records v0.2 acceptance; adds component and service RTO clocks, component thresholds, RPO cadence options, evidence retention, detection deferrals, approver separation, cost check, and the live test run or defer decision |
| 0.3a | 1 Dec 2026 | Records the ISSM's acceptance and decisions (#111); engineer identified in the header (replaced by a role label in 0.3b); repository visibility corrected to private (follow-up from #228) |
| 0.3b | 7 Dec 2026 | Section 9 records the ISSM's decisions from #111 with revisit dates; acceptance threshold corrected to 7,200 seconds; role labels in header and body text; folder and stack names replaced (follow-ups from #241 and #228) |
| 0.3c | 8 Dec 2026 | Teardown and retention revisit dates follow the program end of 15 February 2027 (#267); 9.5 GuardDuty status per the ISSM's 7 December decision (#63); 9.7 status updated; 9.8 outcome recorded; duplicate change log row removed (follow-ups from #228) |
