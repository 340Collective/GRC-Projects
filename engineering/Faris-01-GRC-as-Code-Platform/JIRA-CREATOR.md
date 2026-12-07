# Jira creator: claim, uncertain outcomes, external ID

**Status:** built, not deployed. `JiraSiteUrl` stays empty in `infrastructure/cloudformation/grc-platform.yaml`. With it empty, the function makes no Jira call and reads no SSM parameter. Turning Jira on is a later change.

The source is `lambda/index.py`. The template's inline code is generated from it. See [How to run](#how-to-run).

## What the function does

The EventBridge rule passes each HIGH or CRITICAL Security Hub finding to the function. For each finding, the function computes `finding_hash` (SHA-256 of the resource ARN and `GeneratorId`) and reads the dedup record with that key in the findings state table. The record decides whether the function creates a ticket, comments on the existing ticket, or waits.

## External ID

Each finding gets an external ID. It is the key that a reconcile search uses to find a ticket.

- Value: `grc01-` followed by 64 lowercase hex characters.
- Source when the finding has a Security Hub `Id`: `id|<ProductArn>|<Id>`, hashed with SHA-256.
- Source when the finding has no `Id`: `dedup|<finding_hash>`, hashed with SHA-256. Two findings without an `Id` for the same resource and check share this value, which matches their shared dedup record.
- The record stores the value in `external_id`. The ticket carries it twice: as a Jira label, added after the framework labels in `fields.labels`, and as the description line `External ID: <value>`.

The hash keeps the value to letters, digits, and hyphens, so it works as a label and inside a JQL string. A label needs no Jira admin setup. A custom field would need a field ID that the repo cannot hold. The same finding always gives the same value.

## Reconcile search

A reconcile search runs `POST /rest/api/3/search/jql` with this body:

- `jql`: `project = "<JIRA_PROJECT_KEY>" AND labels = "<external_id>"`
- `maxResults`: 5
- `fields`: `["key"]`

Jira's enhanced search returns only issue IDs unless the request names fields. The `fields` property of this operation, in Atlassian's Jira Cloud platform OpenAPI spec (https://dac-static.atlassian.com/cloud/jira/platform/swagger-v3.v3.json), is an array of strings whose default is `id`. The spec says "By default, this resource returns IDs only." Without `fields`, a found ticket would have no key, and the function could not adopt it. The function reads the key from the first entry of `issues`. A reply with no key is an error, `no-key`.

## Record fields

| Field | Meaning |
| --- | --- |
| `finding_hash` | Partition key (SHA-256 of resource ARN and GeneratorId) |
| `status` | `CLAIMED`, `OPEN`, `UNCERTAIN`, or `REJECTED`. A record written while Jira was off, or before this change, has `OPEN`, an empty `jira_ticket_id`, and no `version`. |
| `version` | Integer. Every conditional write adds 1. |
| `claimed_at` | Epoch seconds when the record was last claimed |
| `uncertain_at` | Epoch seconds when the record became `UNCERTAIN` |
| `external_id` | The value described above |
| `jira_ticket_id` | Ticket key, or empty |
| `last_jira_error` | Why the last Jira call failed: `HTTP-<code>`, an exception class name, `no-key`, `no-issue-list`, or `lease-expired`. Empty after success. |
| `comment_status` | `OK`, `REFUSED` (Jira answered 4xx), or `UNCERTAIN` (no usable answer), for the last comment |
| `first_seen`, `last_seen`, `times_seen`, `severity`, `sla_deadline`, `sla_breached`, `frameworks` | As deployed |

## Claim rule

No search or create runs until a conditional write moves the record to `CLAIMED` and sets `version` to the next number. Each conditional write checks the status and version that the read saw. If the check fails, the record changed, so the function reads it again. It reads at most 3 times per finding. After 3 failed writes, the action is `contended` and no Jira call is made.

A comment on an existing `OPEN` ticket creates no ticket, so it is not claimed. A comment that fails is not retried.

## Transitions

`v` is the version the read saw. `c` is the version the claim wrote: `v + 1`, or 1 for a new record. Each write checks the status and version shown in the Condition column.

| Record read | Condition on the write | Write | Next step | Action |
| --- | --- | --- | --- | --- |
| no record | `attribute_not_exists(finding_hash)` | new record: `CLAIMED`, version 1 | create | `created`, `rejected`, or `uncertain` |
| `OPEN`, no ticket, no `version` (Jira-off or older record) | `status = OPEN`, `jira_ticket_id = ""`, no `version` | `CLAIMED`, version 1, `external_id` | create | as above |
| `OPEN` with a ticket | none | none | comment | `sighted` |
| `CLAIMED`, `claimed_at` within 120 s | none | none | none | `skipped-in-flight` |
| `CLAIMED`, `claimed_at` older than 120 s, or missing | `status = CLAIMED`, `version = v` | `UNCERTAIN`, `uncertain_at` now, `last_jira_error` `lease-expired` | none | `lease-expired` |
| `UNCERTAIN`, `uncertain_at` within 900 s | none | none | none | `uncertain-awaiting-settle` |
| `UNCERTAIN` past 900 s, or `REJECTED` | `status = <read status>`, `version = v` | `CLAIMED`, version `c`, `claimed_at` now | reconcile search | `reconciled`, `reconcile-failed`, or the create outcome |
| any other status | none | none | none | `skipped-unknown-status` |

Reconcile, after a claim:

| Search result | Write | Action |
| --- | --- | --- |
| a ticket with the external ID | `OPEN`, `jira_ticket_id` = its key, version `c + 1` | `reconciled` |
| an empty list | none, then create | create outcome |
| any error, or a reply with no `issues` list | `status` back to the read status, version `c + 1`, `last_jira_error` | `reconcile-failed` |

Create outcome, with a write that checks `status = CLAIMED` and version `c`:

| Create result | Write | Action |
| --- | --- | --- |
| ticket key returned | `OPEN`, `jira_ticket_id` = key, `last_jira_error` empty | `created` |
| HTTP 4xx | `REJECTED`, `last_jira_error` `HTTP-<code>` | `rejected` |
| timeout, connection error, HTTP 3xx (a redirect, which is never followed), HTTP 5xx, a 2xx reply that is not JSON, or a 2xx reply with no key | `UNCERTAIN`, `uncertain_at` now, `last_jira_error` | `uncertain` |

If the ticket was created and the write that records it is refused by its condition, the action is `created-unrecorded`, or `reconciled-unrecorded` for a ticket the search found. The record stays `CLAIMED`. After 120 s the lease rule makes it `UNCERTAIN`, and a later event finds the ticket by its label. If DynamoDB returns an error instead, the invocation fails with that error. The record also stays `CLAIMED`, with the same outcome.

Counting: the function adds 1 to `times_seen` and sets `last_seen` once per invocation, on the first read that finds the record. A re-read does not count again. This happens on every path, as in the deployed version.

## Uncertain outcomes

A create that times out, fails to connect, returns HTTP 5xx, or returns a reply that cannot be read may still have made a ticket. The record becomes `UNCERTAIN`. The same invocation does not retry, and a Jira reply never raises out of the handler.

A 4xx reply means Jira refused the request, so no ticket was made. The record becomes `REJECTED`. A later event for that finding may reconcile it at once, because a rejected record has no wait.

Windows and the reason for each:

- **120 s lease (`LEASE_SECONDS`).** A `CLAIMED` record older than this may hide a Jira call that already ran. The Lambda timeout is 30 s, so a live claimant cannot still be inside its call after 120 s.
- **900 s settle (`SETTLE_SECONDS`).** An `UNCERTAIN` record waits this long after `uncertain_at`, then a later event reconciles it. Jira's search can lag behind a recent write. Atlassian's reference for the enhanced search says recent updates "might not be immediately visible" in results. The reference gives no bound. The 900 s value is a chosen margin.
- **Jira call timeout: 10 s.** Each Jira call uses `timeout=10`.

Why reconcile before any create: an uncertain create may have succeeded. The search by external ID finds that ticket, so the function adopts it and does not create a second one. Atlassian's reference also lists a `reconcileIssues` parameter, an array of integers, for stronger read-after-write consistency. The reference does not explain those values, and an uncertain create returns none, so this build does not use it.

## Jira off

When `JIRA_SITE_URL` is empty, the function never reads the token parameter and never calls Jira. A new finding gets a record with `status` `OPEN`, an empty `jira_ticket_id`, and `times_seen` 1. The write is conditional on the key not existing, so it cannot overwrite a record. A repeat finding gets `last_seen` and `times_seen` updated. The actions are `created` for a new record and `updated` for a repeat, as deployed.

## Logging

Each invocation prints one line: `{"processed": N, "results": [{"action": ..., "ticket": ...}]}`. The ticket value is a Jira key or `none`. Nothing else is printed or logged.

Never printed, logged, or put in an exception message: the event body, finding fields (`Id`, `ProductArn`, `Title`, `Description`, `Resources`, `Remediation`), resource ARNs, the token, the `Authorization` header, the Jira account email, request payloads, and Jira response bodies. The function does not read the body of a Jira error reply.

## Operator note for UNCERTAIN and REJECTED records

1. Find the records. Scan the findings state table with a filter on `status` for `UNCERTAIN` or `REJECTED`. The table key is `finding_hash`, so a scan is the only way to list them.
2. Check Jira. Search for `project = "<JIRA_PROJECT_KEY>" AND labels = "<external_id>"`, using the record's `external_id`.
3. Do not remove the `grc01-` label from a ticket. The reconcile search depends on it.
4. Do not edit a record by hand. An edit can break the version check. Raise the case with the ISSM role.

## Known limits

- Jira's search can lag a recent write, and no bound is published. A create after a search that missed a ticket can make a second ticket. The 900 s settle window lowers that risk and does not remove it.
- The reconcile search covers only `JIRA_PROJECT_KEY`. A ticket moved to another project is not found, and a second ticket can then be created.
- Removing the label, or moving the ticket, defeats the search.
- No sweep runs on a timer. An `UNCERTAIN` or `CLAIMED` record is handled only when a later event for the same finding arrives.
- The 30 s Lambda timeout can end a batch early. Findings after that point are not processed. A record claimed just before the timeout is handled by the lease rule later.
- Comments are not retried. A comment on a deleted ticket is recorded as `REFUSED`.
- The reply to a search must include an `issues` list. Any other reply counts as an error and creates nothing.

## Not in this build

These are deferred to a later change, and none of them is built here:

- The Jira approval webhook (API Gateway with a wait state).
- The SLA-breach cron.
- The Jira project-event path.

## How to run

Run these from the repo root.

Tests, with no network and no AWS call:

```bash
python3 -B -m unittest discover -s engineering/Faris-01-GRC-as-Code-Platform/tests -v
```

Check that the template's inline code matches `lambda/index.py`. The check exits 1 when they differ:

```bash
python3 -B engineering/Faris-01-GRC-as-Code-Platform/tools/build_inline_code.py --check
```

After you edit `lambda/index.py`, regenerate the template block, then run the tests:

```bash
python3 -B engineering/Faris-01-GRC-as-Code-Platform/tools/build_inline_code.py --write
```
