#!/usr/bin/env python3
"""Offline ConMon routing, SLA, digest and report tool for project 15.

Commands:
  ingest  route synthetic observations into a local ticket register (state file)
  digest  print the daily digest for one date (writes no files)
  report  print the monthly ConMon report and its KPI block (writes no files)

Standard library only. No network calls and no AWS calls. Synthetic data only.
The ticket register stands in for Jira, and notification records stand in for
email: they name roles, hold no address, and nothing is sent. The only file
written is the state file named with --state.
Exit codes: 0 pass, 1 rule failure, 2 misuse.
"""
import argparse
import calendar
import json
import os
import re
import sys
import tempfile
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

MODE = "offline_simulation"
SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL")
TICKET_SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM")
NOTIFY_SEVERITIES = ("CRITICAL", "HIGH")
SLA_DAYS = {"CRITICAL": 15, "HIGH": 30, "MEDIUM": 90}
RECIPIENTS = ["ISSO", "ISSM"]
OWNERS = {
    "misconfiguration": "ISSM",
    "vulnerability": "owning engineer",
    "unclassified": "unassigned (ISSO assigns at daily triage)",
}
UNASSIGNED = OWNERS["unclassified"]
COMMON_FIELDS = {"observation_id", "finding_id", "source", "observed_on", "resource"}
FINDING_FIELDS = COMMON_FIELDS | {"severity", "finding_type", "state"}
CLOUDTRAIL_FIELDS = COMMON_FIELDS | {"event_name", "user_type", "mfa_used", "log_bucket"}
SOURCES = {"securityhub": FINDING_FIELDS, "config": FINDING_FIELDS,
           "cloudtrail": CLOUDTRAIL_FIELDS}
USER_TYPES = ("Root", "IAMUser", "AssumedRole", "AWSService")
STATES = ("ACTIVE", "RESOLVED")
# Requirements section 3. The IAM policy change set is the Security Hub
# CloudWatch.4 event list.
CRITICAL_EVENTS = {"StopLogging", "DeleteTrail"}
LOG_BUCKET_EVENTS = {"PutBucketPolicy", "DeleteBucketPolicy"}
HIGH_EVENTS = {"CreateUser", "CreateAccessKey"}
IAM_POLICY_EVENTS = {
    "DeleteGroupPolicy", "DeleteRolePolicy", "DeleteUserPolicy", "PutGroupPolicy",
    "PutRolePolicy", "PutUserPolicy", "CreatePolicy", "DeletePolicy",
    "CreatePolicyVersion", "DeletePolicyVersion", "SetDefaultPolicyVersion",
    "AttachRolePolicy", "DetachRolePolicy", "AttachUserPolicy", "DetachUserPolicy",
    "AttachGroupPolicy", "DetachGroupPolicy",
}
SENSITIVE = re.compile(r"arn:|[0-9]{12}|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                       re.IGNORECASE)
SUMMARY_KEYS = ("opened", "updated", "reopened", "closed", "notified", "digest_only",
                "unmatched", "logged")


class RuleError(Exception):
    """An action refused by a rule. The message names the rule."""


def parse_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise RuleError("Dates must use YYYY-MM-DD.")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise RuleError("Dates must be valid calendar dates.") from None


def parse_month(value):
    match = re.fullmatch(r"([0-9]{4})-([0-9]{2})", value or "")
    if not match or not 1 <= int(match.group(2)) <= 12:
        raise RuleError("Month must use YYYY-MM.")
    return int(match.group(1)), int(match.group(2))


def check_text(field, value):
    if not isinstance(value, str) or not value.strip():
        raise RuleError(f"{field} must be non-empty text.")
    if SENSITIVE.search(value):
        raise RuleError(f"{field} must not hold an ARN, a 12-digit number or an email address.")
    return value.strip()


def validate(record):
    """Return a clean copy of one observation, or raise RuleError."""
    if not isinstance(record, dict):
        raise RuleError("Each observation must be a JSON object.")
    source = record.get("source")
    if source not in SOURCES:
        raise RuleError("source must be securityhub, config or cloudtrail.")
    if set(record) != SOURCES[source]:
        raise RuleError(f"A {source} observation must contain exactly the documented fields.")
    clean = dict(record)
    for field in ("observation_id", "finding_id", "resource"):
        clean[field] = check_text(field, record[field])
    parse_date(record["observed_on"])
    if source == "cloudtrail":
        if not isinstance(record["event_name"], str) or not re.fullmatch(r"[A-Za-z]+", record["event_name"]):
            raise RuleError("event_name must be a CloudTrail event name.")
        if record["user_type"] not in USER_TYPES:
            raise RuleError("user_type must be Root, IAMUser, AssumedRole or AWSService.")
        for field in ("mfa_used", "log_bucket"):
            if type(record[field]) is not bool:
                raise RuleError(f"{field} must be true or false.")
    else:
        if record["severity"] not in SEVERITIES:
            raise RuleError("severity must be CRITICAL, HIGH, MEDIUM, LOW or INFORMATIONAL.")
        if record["finding_type"] not in OWNERS:
            raise RuleError("finding_type must be misconfiguration, vulnerability or unclassified.")
        if record["state"] not in STATES:
            raise RuleError("state must be ACTIVE or RESOLVED.")
    return clean


def classify(record):
    """CloudTrail severity from requirements section 3, or None when unmatched."""
    name = record["event_name"]
    if (record["user_type"] == "Root" or name in CRITICAL_EVENTS
            or (name in LOG_BUCKET_EVENTS and record["log_bucket"])):
        return "CRITICAL"
    if (name == "ConsoleLogin" and not record["mfa_used"]) or name in HIGH_EVENTS:
        return "HIGH"
    if name in IAM_POLICY_EVENTS:
        return "MEDIUM"
    return None


def new_state():
    return {"mode": MODE, "tickets": [], "notifications": [], "observations": []}


def ingest_events(state, events):
    """Route observations. Pure: returns (new_state, summary) or raises RuleError."""
    if not isinstance(events, list) or not events:
        raise RuleError("Input must be a non-empty JSON array of observations.")
    state = json.loads(json.dumps(state))
    seen = {entry["observation_id"] for entry in state["observations"]}
    tickets = {ticket["finding_id"]: ticket for ticket in state["tickets"]}
    summary = dict.fromkeys(SUMMARY_KEYS, 0)
    for index, raw in enumerate(events, 1):
        try:
            record = validate(raw)
            if record["observation_id"] in seen:
                raise RuleError(f"duplicate observation_id {record['observation_id']}.")
        except RuleError as error:
            raise RuleError(f"Observation {index}: {error}") from None
        seen.add(record["observation_id"])
        day = record["observed_on"]
        if record["source"] == "cloudtrail":
            severity, active, owner = classify(record), True, UNASSIGNED
        else:
            severity = record["severity"]
            active = record["state"] == "ACTIVE"
            owner = OWNERS[record["finding_type"]]
        ticket = tickets.get(record["finding_id"])
        notify = None
        if severity is None:
            action = "unmatched"
        elif not active:
            if ticket and ticket["status"] == "open":
                if parse_date(day) < parse_date(ticket["opened_on"]):
                    raise RuleError(f"Observation {index}: RESOLVED date is before the ticket opened.")
                ticket.update(status="closed", closed_on=day)
                action = "closed"
            else:
                action = "logged"
        elif severity not in TICKET_SEVERITIES:
            action = "digest_only"
        elif ticket:
            action = "updated" if ticket["status"] == "open" else "reopened"
            ticket.update(status="open", closed_on=None, last_seen=day, last_severity=severity,
                          times_seen=ticket["times_seen"] + 1)
            if action == "reopened":
                notify = ticket
        else:
            ticket = {
                "ticket_id": f"CM-{len(state['tickets']) + 1:04d}",
                "finding_id": record["finding_id"], "source": record["source"],
                "severity": severity, "resource": record["resource"], "opened_on": day,
                "sla_due": (parse_date(day) + timedelta(days=SLA_DAYS[severity])).isoformat(),
                "owner_role": owner, "status": "open", "times_seen": 1, "last_seen": day,
                "last_severity": severity, "closed_on": None,
            }
            state["tickets"].append(ticket)
            tickets[record["finding_id"]] = ticket
            action = "opened"
            notify = ticket
        if notify and notify["severity"] in NOTIFY_SEVERITIES:
            state["notifications"].append({
                "ticket_id": notify["ticket_id"], "severity": notify["severity"],
                "event": action, "date": day, "recipients": list(RECIPIENTS),
                "delivery": "offline record, not sent",
            })
            summary["notified"] += 1
        summary[action] += 1
        state["observations"].append({
            "observation_id": record["observation_id"], "finding_id": record["finding_id"],
            "date": day, "severity": severity, "action": action,
        })
    return state, summary


def open_on(ticket, day):
    """True when the ticket was open at the end of the given day."""
    if parse_date(ticket["opened_on"]) > day:
        return False
    return ticket["closed_on"] is None or parse_date(ticket["closed_on"]) > day


def breaches(tickets, start, end):
    """Tickets open past their due date on `end`, or closed late within start..end."""
    found = []
    for ticket in tickets:
        due = parse_date(ticket["sla_due"])
        closed = ticket["closed_on"] and parse_date(ticket["closed_on"])
        if (open_on(ticket, end) and end > due) or (closed and start <= closed <= end and closed > due):
            found.append(ticket["ticket_id"])
    return sorted(found)


def daily_digest(state, day):
    counts = Counter(entry["severity"] for entry in state["observations"]
                     if entry["date"] == day.isoformat() and entry["severity"]
                     and entry["action"] in ("opened", "updated", "reopened", "digest_only"))
    ids = breaches(state["tickets"], day, day)
    return {
        "mode": MODE, "date": day.isoformat(),
        "by_severity": {severity: counts[severity] for severity in SEVERITIES},
        "new": sum(ticket["opened_on"] == day.isoformat() for ticket in state["tickets"]),
        "closed": sum(ticket["closed_on"] == day.isoformat() for ticket in state["tickets"]),
        "sla_breaches": {"count": len(ids), "ticket_ids": ids},
    }


def mean_days(tickets):
    days = [(parse_date(t["closed_on"]) - parse_date(t["opened_on"])).days for t in tickets]
    return round(sum(days) / len(days), 1) if days else None


def monthly_report(state, year, month):
    start = date(year, month, 1)
    end = date(year, month, calendar.monthrange(year, month)[1])
    tickets = state["tickets"]
    in_month = lambda value: value is not None and start <= parse_date(value) <= end
    closed = [t for t in tickets if in_month(t["closed_on"])]
    open_now = [t for t in tickets if open_on(t, end)]
    ids = breaches(tickets, start, end)
    recurring = sorted((t for t in tickets if t["times_seen"] >= 2),
                       key=lambda t: (-t["times_seen"], t["ticket_id"]))[:5]
    report = {
        "mode": MODE, "month": f"{year:04d}-{month:02d}", "as_of": end.isoformat(),
        "open_by_severity": {s: sum(t["severity"] == s for t in open_now) for s in TICKET_SEVERITIES},
        "mttr_days": {"overall": mean_days(closed),
                      **{s: mean_days([t for t in closed if t["severity"] == s])
                         for s in TICKET_SEVERITIES}},
        "sla_breaches": {"count": len(ids), "ticket_ids": ids},
        "new": sum(in_month(t["opened_on"]) for t in tickets),
        "closed": len(closed),
        "top_recurring": [{key: t[key] for key in
                           ("ticket_id", "finding_id", "severity", "resource", "times_seen")}
                          for t in recurring],
    }
    report["kpis"] = {
        "destination": "project 12 GRC Metrics issue (built offline, not posted)",
        "open_total": len(open_now),
        "open_critical_high": report["open_by_severity"]["CRITICAL"] + report["open_by_severity"]["HIGH"],
        "mttr_days": report["mttr_days"]["overall"],
        "sla_breaches": len(ids),
        "new": report["new"],
        "closed": report["closed"],
    }
    return report


def cell(value):
    text = "none" if value is None else str(value)
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    lines += ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows]
    return lines


def render_markdown(report):
    lines = [f"# ConMon report {report['month']}",
             f"Offline simulation with synthetic data, as of {report['as_of']}.", ""]
    rows = [(f"Open {s}", n) for s, n in report["open_by_severity"].items()]
    rows += [(f"Mean time to remediate, {k} (days)", v) for k, v in report["mttr_days"].items()]
    rows += [("SLA breaches", report["sla_breaches"]["count"]),
             ("SLA breach tickets", ", ".join(report["sla_breaches"]["ticket_ids"]) or None),
             ("New", report["new"]), ("Closed", report["closed"])]
    lines += table(("Metric", "Value"), rows) + ["", "## Top recurring findings"]
    lines += table(("Ticket", "Finding", "Severity", "Resource", "Times seen"),
                   [tuple(t.values()) for t in report["top_recurring"]])
    lines += ["", "## KPIs for project 12 (not posted)"]
    lines += table(("KPI", "Value"), list(report["kpis"].items()))
    return "\n".join(lines)


def render_digest_text(digest):
    lines = [f"ConMon daily digest {digest['date']} (offline simulation)"]
    lines += [f"{severity}: {count}" for severity, count in digest["by_severity"].items()]
    breach = digest["sla_breaches"]
    lines += [f"New: {digest['new']}", f"Closed: {digest['closed']}",
              f"SLA breaches: {breach['count']} {', '.join(breach['ticket_ids'])}".rstrip()]
    return "\n".join(lines)


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON fields are not allowed.")
    return result


def check_path(path, must_exist):
    resolved = path.resolve()
    if "private-evidence" in path.parts or "private-evidence" in resolved.parts:
        raise RuleError("Paths under private-evidence are not allowed.")
    if resolved.suffix.lower() != ".json":
        raise RuleError(f"{path.name} must be a .json file.")
    if must_exist and not resolved.is_file():
        raise RuleError(f"{path.name} must be an existing file.")
    if not resolved.parent.is_dir():
        raise RuleError(f"The folder for {path.name} must exist.")
    return resolved


def load_json(path):
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle, object_pairs_hook=unique_fields)
    except ValueError as error:
        raise RuleError(f"{path.name}: {error}") from None


def load_state(path, create=False):
    resolved = check_path(path, must_exist=not create)
    if create and not resolved.exists():
        return resolved, new_state()
    state = load_json(resolved)
    if (not isinstance(state, dict) or set(state) != set(new_state()) or state["mode"] != MODE
            or not all(isinstance(state[key], list) for key in ("tickets", "notifications", "observations"))):
        raise RuleError(f"{path.name} is not a ConMon state file.")
    return resolved, state


def save_state(path, state):
    handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=".conmon-", suffix=".tmp", delete=False)
    try:
        with handle:
            json.dump(state, handle, indent=2)
            handle.write("\n")
        os.replace(handle.name, path)
    except BaseException:
        os.unlink(handle.name)
        raise


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    ingest = sub.add_parser("ingest", help="route synthetic observations into the state file")
    ingest.add_argument("events", type=Path, help="synthetic observations, a JSON array")
    ingest.add_argument("--state", type=Path, required=True, help="state file, created if missing")
    digest = sub.add_parser("digest", help="print the daily digest")
    digest.add_argument("--state", type=Path, required=True)
    digest.add_argument("--date", required=True, help="YYYY-MM-DD")
    digest.add_argument("--format", choices=("json", "text"), default="json")
    report = sub.add_parser("report", help="print the monthly ConMon report")
    report.add_argument("--state", type=Path, required=True)
    report.add_argument("--month", required=True, help="YYYY-MM")
    report.add_argument("--format", choices=("json", "markdown"), default="json")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "ingest":
            events = load_json(check_path(args.events, must_exist=True))
            path, state = load_state(args.state, create=True)
            state, summary = ingest_events(state, events)
            save_state(path, state)
            print(json.dumps(summary, indent=2))
        elif args.command == "digest":
            day = parse_date(args.date)
            digest = daily_digest(load_state(args.state)[1], day)
            print(render_digest_text(digest) if args.format == "text" else json.dumps(digest, indent=2))
        else:
            year, month = parse_month(args.month)
            report = monthly_report(load_state(args.state)[1], year, month)
            print(render_markdown(report) if args.format == "markdown" else json.dumps(report, indent=2))
        return 0
    except RuleError as err:
        print(f"FAIL: {err}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
