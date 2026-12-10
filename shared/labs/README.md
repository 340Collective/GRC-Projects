# GRC lab guide (all projects)

What every lab has in common. Each project folder has its own LAB-STEPS.md, one per track, with the same `Working with your partner` section in both; this page holds no per-project steps.

## 1. Account and tool setup

1. The ISSM emails you your IAM user name, a temporary password, and the sign-in URL from the 340 Collective support mailbox. None of them is ever put in the repo, GitHub, or Jira.
2. Sign in, set a new password, and enroll a virtual MFA device first. Sign out and back in with MFA; until then nothing else works.
3. Terminal, with no access key: open CloudShell from the console, or on your own machine sign in to the console with MFA and run `aws login` (AWS CLI 2.32 or later). Work in us-east-1 only.
4. Diagram kit: run `python3 engineering/<folder>/diagram/build_diagram.py --setup` once (it needs `rsvg-convert` from librsvg), then rebuild with the command in the folder's README. Every build must print `crossings: 0`, `layout problems: none`, and `sensitive text: none`.
5. Branches are `<type>/<short-topic>`, for example `docs/06-evidence-notes`. Never commit to `main`. Templates live in this repo's `infrastructure/cloudformation/` folder and go by pull request into `main` like any other change (see [infrastructure/README.md](../../infrastructure/README.md)).
6. Before every pull request, run `python3 shared/check_links.py` from the repo root: it must report 0 broken.

The access rules for each seat are in [shared/access-model/README.md](../access-model/README.md).

## 2. Phase model

- One active build per engineer at a time. A phase ends when all its builds are merged, signed off, and running in the shared system.
- Phase 1: foundation, 13, 06, 14. Phase 2: 01, 07, 10, 08. Phase 3: 11, 09 and the 04 scoring run, 03. Phase 4: 12, 02. Phase 5: 15, 05.
- Partners write REQUIREMENTS.md in their own folder and agree scope with the engineer at the Day 1 kickoff, and the ISSM accepts it (for ISSM-built work, see step 1 of the review flow), then commit their results to their own folder, sign off on the final report, operate, and report.
- The team, the points, and the per-phase queue are in [engineering/README.md](../../engineering/README.md) and [non-engineering/README.md](../../non-engineering/README.md).

## 3. Review flow

1. The partner writes REQUIREMENTS.md in their own folder by pull request; the ISSM accepts it at the Day 1 kickoff (the ISSO accepts it for ISSM-built work: foundation, 00, 01; for 11 the ISSO writes it and the Internal Auditor reviews it, pass or findings).
2. The engineer builds the template in `infrastructure/cloudformation/` in this repo, and another engineer does the code review in GitHub.
3. After approval, the engineer deploys their own project stack with their `GRC-Engineer` seat from this repo's clean `main` equal to `origin/main`, tags the deploy `live-YYYY-MM-DD`, and tells the partner the build is ready. Only the ISSM deploys the shared stacks (`grc-access-model`, `grc-internal-auditor`, `grc-engineer-users`, `compliance-evidence`, and `grc-uar-sim-*`; see [infrastructure/README.md](../../infrastructure/README.md)). Creating users and console logins is the ISSM's job, not part of any project.
4. The partner signs off on the final report as a comment on the Final report item ("Accepted by: <first name>", or findings). The partner commits test and operating results to their own folder first, and links them in the sign-off. The Internal Auditor's sign-off is a pass or findings record, not an approval.
5. The ISSO validates engineer work on the Final report item.
6. The ISSM gives final approval. For ISSM-built work (foundation, 01, 11, 00), the ISSO validates and gives final approval.
7. The Internal Auditor assesses independently once per phase, never per pull request, and commits the assessment to his own folder.
8. Template and build pull requests merge after code review and final approval, so the stack can deploy. The engineer's pull request that finishes the project (FINAL-REPORT.md, `Closes #N`) links its project item and merges only after the partner's sign-off is on the Final report item. Only the ISSM merges.
9. A partner's pull request changes only their own folder. The ISSM reviews it for scope and the data rules and merges it. The ISSO reviews the ISSM's own 00 folder. Engineers do not review or approve partner records.

Nobody validates their own build or requirements.

## 4. Cost cap

- Target under 10 dollars a month for the whole account; the alerts notify if spend goes over. The budget sends actual-spend alerts at 1, 5, and 10 dollars.
- At the 1 dollar alert, check what is running. Paid services run in cheap mode, or only for the test window.
- If the 5 dollar alert fires, scale down or pause the most expensive component (see the [running system cost](../../GOVERNANCE.md#running-system-cost) rule in GOVERNANCE.md). Do not tear the system down to save cost.
- Services on the access model's budget-breaker deny list need an access-change pull request and a cost check before anyone builds with them.
- Day-to-day reporting costs 0 dollars: Jira dashboards for partners, CloudWatch dashboards inside the free tier for engineers, and project 12's emailed board pack for leadership.

## 5. Test cleanup and end-of-program teardown

1. Test cleanup after every test: delete test data, restored copies, temporary users, and trial-only resources. The stack stays deployed after sign-off and is part of the running system.

End-of-program teardown, once, Jan 11 to 18, 2027 (see [GOVERNANCE.md](../../GOVERNANCE.md#end-of-program-teardown)):

2. Empty every `grc-*` bucket, including all object versions and delete markers.
3. Delete the `grc-*` stack from this repo's clean `main` and wait for `DELETE_COMPLETE`.
4. Turn off any per-use or trial service the build turned on (for example the Config recorder, Security Hub, GuardDuty, Inspector, Audit Manager, or a paid analyzer).
5. Record teardown evidence (stack deleted, buckets gone, services off, spend recorded, with no GRC charges after deletion) where the ISSM designates, outside git, and note it on the project item.
6. The shared foundation is deleted last.

## 6. No-lock evidence rule

Evidence is temporary project data, never kept for compliance retention, except for the exceptions below. Temporary evidence buckets follow the foundation pattern:

- versioned, private, and encrypted with SSE-KMS;
- no Object Lock and no legal hold;
- current objects expire after 30 days, noncurrent versions after 7 days, and incomplete multipart uploads after 1 day;
- `DeletionPolicy` and `UpdateReplacePolicy` set to Delete.

Integrity comes from a SHA-256 hash per object plus a manifest that lists every hash, so any change shows up on verification. The end-of-program teardown empties the bucket, including all versions, and then deletes the stack, except for the exceptions below. Raw evidence never goes into git.

The 30-day expiry is the default for ordinary temporary evidence. Two exceptions are recorded in [GOVERNANCE.md](../../GOVERNANCE.md#evidence-retention-exception) under "Evidence retention exception". Project 13's designated BC/DR evidence keeps its separately approved 100-day retention. The screenshot collector's private store keeps 06 collector originals for 455 days in governance lock mode, and that exception takes effect only when the collector is built and deployed. Until then, no new originals are captured.

## 7. AWS data into Jira

1. Findings: the native [Security Hub to Jira Cloud integration](https://docs.aws.amazon.com/securityhub/latest/userguide/jiracloud.html).
2. Project events: an EventBridge rule to the Jira REST API (an API destination) or a Jira Automation incoming webhook.
3. Metrics: project 12's daily job posts to the "GRC Metrics" Jira issue.

Do not use the AWS Service Management Connector; AWS retires it after 2027-03-31. Jira tokens live in Secrets Manager (through an EventBridge connection) or an SSM SecureString parameter under `/grc/`, never in git.

## 8. Evidence capture runbook

How to capture audit evidence from the AWS account, in every project. Screenshots are the default evidence mechanism. System exports from the AWS CLI or AWS Config are the backup. Owner decision, 2026-11-25.

Before you capture:

Do not capture any original until the screenshot collector is deployed and its private store is available (see Planned and open below).

1. Ask the auditor early which requests need screenshots and which accept exports. Track every request on the PBC (provided by client) request list in [10 Audit Engagement Manager](../../engineering/Maria-10-Audit-Engagement-Manager/README.md).
2. Use a clean browser profile, with no bookmarks and no personal tabs.

Capture:

3. Take a full-screen capture, so each screenshot shows:
   - the setting, with enough of the page around it to show what it belongs to;
   - the date and time, from the computer's clock (set it to show the date as well as the time);
   - the URL, in the address bar;
   - the AWS account and region, in the console's top bar.
4. Do not edit the original. Name it `<control>_<system>_<YYYY-MM-DD>_<what>.png`, where `<control>` is the ASFF `SecurityControlId` from the [control matrix](../../non-engineering/Jason-01-GRC-as-Code-Platform/ASFF-Control-Matrix-Indexed.xlsx). Example: `CCF-CRY-05_s3_2026-11-25_default-encryption.png`.
5. Store the original in the private evidence store, never in git or in your copy of the repo. No new originals are captured until the screenshot collector is deployed and its private store is available. Once both are true, keep originals for 455 days in governance lock mode. That is the exception to the 30-day default in GOVERNANCE.md ('Evidence retention exception'), and it applies to that store only. Ordinary temporary evidence keeps the 30-day lifecycle in section 6.
6. Record each file's SHA-256 hash in a manifest kept with the originals, for example `shasum -a 256 <file> >> manifest.sha256` on macOS (`sha256sum` on Linux). Later, `shasum -a 256 -c manifest.sha256` checks every file against it.

Redacted copies:

7. Only redacted copies go in the repo, for final reports. Redact a copy, never the original: crop or blur account IDs, ARNs, emails, names, IP addresses, and tokens, including those in the address bar and the account menu, then check the result by eye ([data rules](../../CONTRIBUTING.md#data-rules-apply-to-every-phase)).
8. Never paste screenshots into GitHub issues, comments, or pull request descriptions. GitHub hosts those images, and they stay reachable by URL even after the link is removed ([GitHub Docs, About anonymized URLs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls)). If one is pasted by mistake, follow [Incident and rollback](../../CONTRIBUTING.md#9-incident-and-rollback).

Planned and open:

- Planned: a scheduled screenshot collector, being designed as an extension of [06 Evidence Automation](../../engineering/Maria-06-Evidence-Automation/README.md). It is not built. Until it is deployed and its private store is available, no new originals are captured. Redacted copies for final reports stay allowed under step 7.
- Open: the ISSM has not named the private evidence store yet. Until it is named, teams wait: no originals are captured or kept under this runbook. Redacted copies for final reports stay allowed under step 7.
- Recorded, not yet in effect: the retention in step 5 is the exception recorded in GOVERNANCE.md ('Evidence retention exception'). It takes effect when the screenshot collector is built and deployed. Until then, no new originals are captured.
