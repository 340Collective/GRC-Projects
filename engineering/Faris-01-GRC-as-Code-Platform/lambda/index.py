"""Jira creator and dedup Lambda for GRC Projects 01.

This file is the source of the Lambda code inline in
infrastructure/cloudformation/grc-platform.yaml. Edit it here, then run
tools/build_inline_code.py --write to regenerate the template's ZipFile block.
The unit tests and the sync check fail when the two differ.

Triggered by EventBridge on Security Hub "Security Hub Findings -
Imported" events, filtered to HIGH and CRITICAL severity by the
rule's event pattern (not by this code). For each finding: compute
a stable hash from the resource ARN and the rule or check ID, look
it up in the dedup table, and either create a new Jira ticket or
add a comment to the existing one. Writes no secrets or raw
finding bodies to logs. JIRA-CREATOR.md in the folder documents the
claim rule, the uncertain-outcome rules, and the external ID.
"""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from base64 import b64encode

import boto3
from botocore.exceptions import ClientError

TABLE_NAME = os.environ["TABLE_NAME"]
JIRA_SITE_URL = os.environ.get("JIRA_SITE_URL", "")
JIRA_PROJECT_KEY = os.environ.get("JIRA_PROJECT_KEY", "")
JIRA_USER_EMAIL = os.environ.get("JIRA_USER_EMAIL", "")
JIRA_TOKEN_PARAM = os.environ["JIRA_TOKEN_PARAM"]
HIGH_SLA_HOURS = int(os.environ.get("HIGH_SLA_HOURS", "168"))
CRITICAL_SLA_HOURS = int(os.environ.get("CRITICAL_SLA_HOURS", "72"))
# A CLAIMED record older than the lease may hide a Jira call that already ran,
# so it becomes UNCERTAIN. The lease is longer than the 30-second Lambda timeout.
# An UNCERTAIN record waits out the settle window before a reconcile search,
# because Jira's search index can lag behind a write.
LEASE_SECONDS = 120
SETTLE_SECONDS = 900
MAX_READS = 3
EXTERNAL_ID_PREFIX = "grc01-"

dynamodb = boto3.resource("dynamodb")
ssm = boto3.client("ssm")
table = dynamodb.Table(TABLE_NAME)
_token_cache = {}


class JiraRefused(Exception):
    """Jira answered 4xx. The request was refused, so no ticket was made."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class JiraUncertain(Exception):
    """Jira gave no usable answer. A ticket may or may not exist."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuses every redirect. A 3xx reply then reaches the caller as an HTTPError."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


# urllib would follow a 302 to a POST and resend the Authorization header to the new location.
_JIRA_OPENER = urllib.request.build_opener(_NoRedirect)


def now_epoch():
    return int(time.time())


def finding_hash(resource_arn, generator_id):
    digest = hashlib.sha256(f"{resource_arn}|{generator_id}".encode("utf-8"))
    return digest.hexdigest()


def external_id_for(finding, dedup_hash):
    # Carried as a Jira label and in the ticket description so a reconcile search can find the ticket.
    finding_id = finding.get("Id")
    if finding_id:
        source = f"id|{finding.get('ProductArn', '')}|{finding_id}"
    else:
        source = f"dedup|{dedup_hash}"
    return EXTERNAL_ID_PREFIX + hashlib.sha256(source.encode("utf-8")).hexdigest()


def sla_hours_for(severity_label):
    return CRITICAL_SLA_HOURS if severity_label == "CRITICAL" else HIGH_SLA_HOURS


def text_to_adf(text):
    # Jira Cloud's v3 endpoints (used below) reject a plain string
    # for description or comment body; only the deprecated v2
    # endpoints accept one. Wrap each non-empty line in its own
    # paragraph node: a valid minimal Atlassian Document Format
    # document.
    paragraphs = [
        {"type": "paragraph", "content": [{"type": "text", "text": line}]}
        for line in text.split("\n")
        if line
    ]
    return {"type": "doc", "version": 1, "content": paragraphs}


def get_jira_token():
    if "value" in _token_cache:
        return _token_cache["value"]
    response = ssm.get_parameter(Name=JIRA_TOKEN_PARAM, WithDecryption=True)
    _token_cache["value"] = response["Parameter"]["Value"]
    return _token_cache["value"]


def jira_request(method, path, payload=None):
    token = get_jira_token()
    auth = b64encode(f"{JIRA_USER_EMAIL}:{token}".encode("utf-8")).decode("ascii")
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url=f"{JIRA_SITE_URL}{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with _JIRA_OPENER.open(request, timeout=10) as resp:
            body = resp.read()
    except urllib.error.HTTPError as error:
        # The error body is never read, because it can repeat parts of the request.
        # A 3xx reply is a redirect that was not followed, so the outcome is unknown, not refused.
        code = f"HTTP-{error.code}"
        if 400 <= error.code < 500:
            raise JiraRefused(code) from None
        raise JiraUncertain(code) from None
    except Exception as error:
        raise JiraUncertain(type(error).__name__) from None
    try:
        return json.loads(body) if body else {}
    except ValueError as error:
        raise JiraUncertain(type(error).__name__) from None


def build_ticket_payload(fields, sla_deadline):
    description = (
        f"Resource: {fields['resource_arn']}\n"
        f"Source check: {fields['generator_id']}\n"
        f"Severity: {fields['severity']}\n"
        f"Frameworks: {', '.join(fields['frameworks']) if fields['frameworks'] else 'none mapped'}\n"
        f"Remediation: {fields['remediation'] or 'see the Security Hub finding'}\n"
        f"SLA deadline (epoch seconds): {sla_deadline}\n"
        f"External ID: {fields['external_id']}"
    )
    labels = [f.replace(" ", "-") for f in fields["frameworks"]]
    labels.append(fields["external_id"])
    return {
        "fields": {
            "project": {"key": JIRA_PROJECT_KEY},
            "issuetype": {"name": "Task"},
            "summary": f"[{fields['severity']}] {fields['title']}"[:255],
            "description": text_to_adf(description),
            "labels": labels,
        }
    }


def finding_fields(finding):
    resources = finding.get("Resources") or [{}]
    resource_arn = resources[0].get("Id", "unknown-resource")
    generator_id = finding.get("GeneratorId", "unknown-check")
    dedup_hash = finding_hash(resource_arn, generator_id)
    return {
        "resource_arn": resource_arn,
        "generator_id": generator_id,
        "title": finding.get("Title", "Untitled finding"),
        "severity": (finding.get("Severity") or {}).get("Label", "HIGH"),
        "frameworks": (finding.get("Compliance") or {}).get("RelatedRequirements") or [],
        "remediation": ((finding.get("Remediation") or {}).get("Recommendation") or {}).get("Text"),
        "dedup_hash": dedup_hash,
        "external_id": external_id_for(finding, dedup_hash),
    }


def write_unless_changed(write, **params):
    """Runs a conditional DynamoDB write. Returns False when the condition failed."""
    try:
        write(**params)
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise
    return True


def update_record(key, sets, expect=None, absent=()):
    """Sets attributes only if the expected values hold and the absent attributes are missing.

    Returns False when the condition failed, which means the record changed after it was read.
    """
    names, values, assignments, conditions = {}, {}, [], []
    for attribute, value in sets.items():
        names[f"#{attribute}"] = attribute
        values[f":set_{attribute}"] = value
        assignments.append(f"#{attribute} = :set_{attribute}")
    for attribute, value in (expect or {}).items():
        names[f"#{attribute}"] = attribute
        values[f":expect_{attribute}"] = value
        conditions.append(f"#{attribute} = :expect_{attribute}")
    for attribute in absent:
        names[f"#{attribute}"] = attribute
        conditions.append(f"attribute_not_exists(#{attribute})")
    params = {
        "Key": key,
        "UpdateExpression": "SET " + ", ".join(assignments),
        "ExpressionAttributeNames": names,
        "ExpressionAttributeValues": values,
    }
    if conditions:
        params["ConditionExpression"] = " AND ".join(conditions)
    return write_unless_changed(table.update_item, **params)


def count_sighting(key, now):
    table.update_item(
        Key=key,
        UpdateExpression="SET last_seen = :now, times_seen = times_seen + :one",
        ExpressionAttributeValues={":now": now, ":one": 1},
    )


def comment_on_ticket(key, ticket_id, item, now):
    # A comment creates no ticket, so it is not claimed. A failed comment is not retried.
    times_seen = int(item.get("times_seen", 1)) + 1
    try:
        jira_request(
            "POST",
            f"/rest/api/3/issue/{ticket_id}/comment",
            {"body": text_to_adf(f"Still open at {now}. Seen {times_seen} times.")},
        )
        outcome = "OK"
    except JiraRefused:
        outcome = "REFUSED"
    except JiraUncertain:
        outcome = "UNCERTAIN"
    table.update_item(
        Key=key,
        UpdateExpression="SET comment_status = :outcome",
        ExpressionAttributeValues={":outcome": outcome},
    )


def find_ticket(external_id):
    """Returns the key of the project's ticket with this label, or None when Jira lists none."""
    jql = f'project = "{JIRA_PROJECT_KEY}" AND labels = "{external_id}"'
    # Jira's search returns only issue IDs unless the request names fields, so the key is asked for by name.
    search = {"jql": jql, "maxResults": 5, "fields": ["key"]}
    found = jira_request("POST", "/rest/api/3/search/jql", search)
    issues = found.get("issues") if isinstance(found, dict) else None
    if not isinstance(issues, list):
        # Only a list, even an empty one, is an answer. Any other reply could hide a ticket.
        raise JiraUncertain("no-issue-list")
    if not issues:
        return None
    ticket_key = issues[0].get("key") if isinstance(issues[0], dict) else None
    if not isinstance(ticket_key, str) or not ticket_key:
        raise JiraUncertain("no-key")
    return ticket_key


def create_and_record(key, claimed_version, fields, sla_deadline):
    """Creates the ticket for a claimed record, then writes the outcome to the record."""
    payload = build_ticket_payload(fields, sla_deadline)
    try:
        created = jira_request("POST", "/rest/api/3/issue", payload)
        ticket_key = created.get("key") if isinstance(created, dict) else None
        if not isinstance(ticket_key, str) or not ticket_key:
            raise JiraUncertain("no-key")
    except JiraRefused as error:
        update_record(
            key,
            {"status": "REJECTED", "version": claimed_version + 1, "last_jira_error": error.code},
            expect={"status": "CLAIMED", "version": claimed_version},
        )
        return ("rejected", "none")
    except JiraUncertain as error:
        update_record(
            key,
            {"status": "UNCERTAIN", "version": claimed_version + 1,
             "uncertain_at": now_epoch(), "last_jira_error": error.code},
            expect={"status": "CLAIMED", "version": claimed_version},
        )
        return ("uncertain", "none")
    if not update_record(
        key,
        {"status": "OPEN", "jira_ticket_id": ticket_key,
         "version": claimed_version + 1, "last_jira_error": ""},
        expect={"status": "CLAIMED", "version": claimed_version},
    ):
        return ("created-unrecorded", ticket_key)
    return ("created", ticket_key)


def reconcile(key, read_status, claimed_version, fields, sla_deadline):
    """Searches Jira for the record's external ID. Creates a ticket only when the search finds none."""
    try:
        found = find_ticket(fields["external_id"])
    except (JiraRefused, JiraUncertain) as error:
        # A search creates nothing, so the record goes back to the status it had.
        update_record(
            key,
            {"status": read_status, "version": claimed_version + 1, "last_jira_error": error.code},
            expect={"status": "CLAIMED", "version": claimed_version},
        )
        return ("reconcile-failed", "none")
    if found is None:
        return create_and_record(key, claimed_version, fields, sla_deadline)
    if not update_record(
        key,
        {"status": "OPEN", "jira_ticket_id": found,
         "version": claimed_version + 1, "last_jira_error": ""},
        expect={"status": "CLAIMED", "version": claimed_version},
    ):
        return ("reconciled-unrecorded", found)
    return ("reconciled", found)


def decide_with_jira(key, item, fields):
    """Jira is on. Claims the record, then calls Jira. Returns None when a conditional write lost a race."""
    now = now_epoch()
    deadline = now + sla_hours_for(fields["severity"]) * 3600
    if item is None:
        record = {
            "finding_hash": key["finding_hash"],
            "status": "CLAIMED",
            "version": 1,
            "claimed_at": now,
            "external_id": fields["external_id"],
            "jira_ticket_id": "",
            "first_seen": now,
            "last_seen": now,
            "times_seen": 1,
            "severity": fields["severity"],
            "sla_deadline": deadline,
            "sla_breached": False,
            "frameworks": fields["frameworks"],
            "last_jira_error": "",
        }
        if not write_unless_changed(table.put_item, Item=record,
                                    ConditionExpression="attribute_not_exists(finding_hash)"):
            return None
        return create_and_record(key, 1, fields, deadline)

    status = item.get("status")
    ticket = item.get("jira_ticket_id") or ""
    version = int(item.get("version", 0))
    if status == "OPEN" and ticket:
        comment_on_ticket(key, ticket, item, now)
        return ("sighted", ticket)
    if status == "OPEN" and not ticket and "version" not in item:
        # Written before the claim rule existed, or while Jira was off.
        claimed = {"status": "CLAIMED", "version": 1, "claimed_at": now,
                   "external_id": fields["external_id"], "last_jira_error": ""}
        if not update_record(key, claimed, expect={"status": "OPEN", "jira_ticket_id": ""},
                             absent=("version",)):
            return None
        return create_and_record(key, 1, fields, deadline)
    if status == "CLAIMED":
        if now - int(item.get("claimed_at", 0)) <= LEASE_SECONDS:
            return ("skipped-in-flight", "none")
        # The claimant may already have made its Jira call, so the outcome is unknown.
        if not update_record(
            key,
            {"status": "UNCERTAIN", "version": version + 1,
             "uncertain_at": now, "last_jira_error": "lease-expired"},
            expect={"status": "CLAIMED", "version": version},
        ):
            return None
        return ("lease-expired", "none")
    if status == "UNCERTAIN" and now - int(item.get("uncertain_at", 0)) <= SETTLE_SECONDS:
        return ("uncertain-awaiting-settle", "none")
    if status in ("UNCERTAIN", "REJECTED"):
        # Claim first, then search. A create runs only after a claim and a search that finds nothing.
        if not update_record(
            key,
            {"status": "CLAIMED", "version": version + 1, "claimed_at": now},
            expect={"status": status, "version": version},
        ):
            return None
        # The search and any create use the external ID stored on the record.
        stored = dict(fields, external_id=item.get("external_id") or fields["external_id"])
        stored_deadline = int(item.get("sla_deadline") or deadline)
        return reconcile(key, status, version + 1, stored, stored_deadline)
    return ("skipped-unknown-status", "none")


def sight_without_jira(key, item, fields):
    """Jira is off. Records a new finding; an existing record only gets the counter. Returns None on a lost race."""
    if item is not None:
        return ("updated", "none")
    now = now_epoch()
    record = {
        "finding_hash": key["finding_hash"],
        "jira_ticket_id": "",
        "first_seen": now,
        "last_seen": now,
        "times_seen": 1,
        "status": "OPEN",
        "severity": fields["severity"],
        "sla_deadline": now + sla_hours_for(fields["severity"]) * 3600,
        "sla_breached": False,
        "frameworks": fields["frameworks"],
    }
    if not write_unless_changed(table.put_item, Item=record,
                                ConditionExpression="attribute_not_exists(finding_hash)"):
        return None
    return ("created", "none")


def process_finding(finding):
    fields = finding_fields(finding)
    key = {"finding_hash": fields["dedup_hash"]}
    counted = False
    for _ in range(MAX_READS):
        item = table.get_item(Key=key).get("Item")
        if item is not None and not counted:
            # Counted once per invocation, on the first read that finds the record.
            count_sighting(key, now_epoch())
            counted = True
        if JIRA_SITE_URL:
            outcome = decide_with_jira(key, item, fields)
        else:
            outcome = sight_without_jira(key, item, fields)
        if outcome is not None:
            return outcome
    return ("contended", "none")


def handler(event, context):
    results = []
    findings = event.get("detail", {}).get("findings", [])
    if JIRA_SITE_URL:
        # Read before any record change, so a parameter error is not recorded as an uncertain outcome.
        get_jira_token()
    for finding in findings:
        action, ticket = process_finding(finding)
        results.append({"action": action, "ticket": ticket or "none"})
    print(json.dumps({"processed": len(results), "results": results}))
    return {"processed": len(results)}
