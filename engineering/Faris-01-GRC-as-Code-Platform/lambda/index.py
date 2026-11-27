"""Jira creator and dedup Lambda for GRC Projects 01.

Triggered by EventBridge on Security Hub "Security Hub Findings -
Imported" events, filtered to HIGH and CRITICAL severity by the
rule's event pattern (not by this code). For each finding: compute
a stable hash from the resource ARN and the rule or check ID, look
it up in the dedup table, and either create a new Jira ticket or
add a comment to the existing one. Writes no secrets or raw
finding bodies to logs.
"""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from base64 import b64encode

import boto3

TABLE_NAME = os.environ["TABLE_NAME"]
JIRA_SITE_URL = os.environ.get("JIRA_SITE_URL", "")
JIRA_PROJECT_KEY = os.environ.get("JIRA_PROJECT_KEY", "")
JIRA_USER_EMAIL = os.environ.get("JIRA_USER_EMAIL", "")
JIRA_TOKEN_PARAM = os.environ["JIRA_TOKEN_PARAM"]
HIGH_SLA_HOURS = int(os.environ.get("HIGH_SLA_HOURS", "168"))
CRITICAL_SLA_HOURS = int(os.environ.get("CRITICAL_SLA_HOURS", "72"))

dynamodb = boto3.resource("dynamodb")
ssm = boto3.client("ssm")
table = dynamodb.Table(TABLE_NAME)
_token_cache = {}


def finding_hash(resource_arn, generator_id):
    digest = hashlib.sha256(f"{resource_arn}|{generator_id}".encode("utf-8"))
    return digest.hexdigest()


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
    if not JIRA_SITE_URL:
        raise RuntimeError("JIRA_SITE_URL is not configured; set it and redeploy before going live")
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
        with urllib.request.urlopen(request, timeout=10) as resp:
            body = resp.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"Jira {method} {path} failed: HTTP {error.code}") from None


def build_ticket_payload(resource_arn, generator_id, title, severity_label, frameworks, remediation_text):
    sla_deadline = int(time.time()) + sla_hours_for(severity_label) * 3600
    description = (
        f"Resource: {resource_arn}\n"
        f"Source check: {generator_id}\n"
        f"Severity: {severity_label}\n"
        f"Frameworks: {', '.join(frameworks) if frameworks else 'none mapped'}\n"
        f"Remediation: {remediation_text or 'see the Security Hub finding'}\n"
        f"SLA deadline (epoch seconds): {sla_deadline}"
    )
    return {
        "fields": {
            "project": {"key": JIRA_PROJECT_KEY},
            "issuetype": {"name": "Task"},
            "summary": f"[{severity_label}] {title}"[:255],
            "description": text_to_adf(description),
            "labels": [f.replace(" ", "-") for f in frameworks] if frameworks else [],
        }
    }, sla_deadline


def upsert_ticket(resource_arn, generator_id, title, severity_label, frameworks, remediation_text):
    # Dedup is keyed on whether this hash has a record at all, not on
    # whether it already has a Jira ticket id: with no Jira configured
    # (JIRA_SITE_URL empty) the stored jira_ticket_id is "", and "" is
    # falsy in Python, so checking existing.get("jira_ticket_id") here
    # would treat every repeat of an un-ticketed finding as brand new
    # and reset times_seen to 1 instead of incrementing it.
    key = {"finding_hash": finding_hash(resource_arn, generator_id)}
    existing = table.get_item(Key=key).get("Item")
    now = int(time.time())
    if existing is not None:
        ticket_id = existing.get("jira_ticket_id") or ""
        table.update_item(
            Key=key,
            UpdateExpression="SET last_seen = :now, times_seen = times_seen + :one",
            ExpressionAttributeValues={":now": now, ":one": 1},
        )
        if JIRA_SITE_URL and ticket_id:
            jira_request(
                "POST",
                f"/rest/api/3/issue/{ticket_id}/comment",
                {"body": text_to_adf(f"Still open at {now}. Seen {existing.get('times_seen', 1) + 1} times.")},
            )
        elif JIRA_SITE_URL and not ticket_id:
            # Jira was not configured when this finding was first seen;
            # create the ticket now and attach it to the existing record.
            payload, _ = build_ticket_payload(
                resource_arn, generator_id, title, severity_label, frameworks, remediation_text
            )
            created = jira_request("POST", "/rest/api/3/issue", payload)
            ticket_id = created.get("key", "")
            table.update_item(
                Key=key,
                UpdateExpression="SET jira_ticket_id = :tid",
                ExpressionAttributeValues={":tid": ticket_id},
            )
        return ticket_id or "not-created-no-jira-config", "updated"
    payload, sla_deadline = build_ticket_payload(
        resource_arn, generator_id, title, severity_label, frameworks, remediation_text
    )
    ticket_id = ""
    if JIRA_SITE_URL:
        created = jira_request("POST", "/rest/api/3/issue", payload)
        ticket_id = created.get("key", "")
    table.put_item(
        Item={
            "finding_hash": key["finding_hash"],
            "jira_ticket_id": ticket_id,
            "first_seen": now,
            "last_seen": now,
            "times_seen": 1,
            "status": "OPEN",
            "severity": severity_label,
            "sla_deadline": sla_deadline,
            "sla_breached": False,
            "frameworks": frameworks or [],
        }
    )
    return ticket_id or "not-created-no-jira-config", "created"


def handler(event, context):
    results = []
    findings = event.get("detail", {}).get("findings", [])
    for finding in findings:
        resources = finding.get("Resources") or [{}]
        resource_arn = resources[0].get("Id", "unknown-resource")
        generator_id = finding.get("GeneratorId", "unknown-check")
        severity_label = (finding.get("Severity") or {}).get("Label", "HIGH")
        frameworks = (finding.get("Compliance") or {}).get("RelatedRequirements", [])
        remediation_text = ((finding.get("Remediation") or {}).get("Recommendation") or {}).get("Text")
        ticket_id, action = upsert_ticket(
            resource_arn, generator_id, finding.get("Title", "Untitled finding"),
            severity_label, frameworks, remediation_text,
        )
        results.append({"action": action, "ticket": ticket_id or "not-created-no-jira-config"})
    print(json.dumps({"processed": len(results), "results": results}))
    return {"processed": len(results)}
