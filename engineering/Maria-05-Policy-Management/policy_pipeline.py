#!/usr/bin/env python3
"""Offline policy checker and attestation register for project 05.

Commands:
  check    validate the header block and change log of one policy file
  publish  copy an approved policy into a versioned library
  attest   record one acknowledgment in a CSV register
  report   print review and attestation reminders (writes no files)

Standard library only. No network calls and no AWS calls. Every path is given
on the command line; nothing is read or written by default.
Exit codes: 0 pass, 1 rule failure, 2 misuse.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

POLICY_IDS = ["POL-01", "POL-02", "POL-03", "POL-04", "POL-05", "POL-06"]
REQUIRED_FIELDS = ["policy_id", "version", "owner", "approver", "status",
                   "effective_date", "next_review_date"]
STATUSES = ("draft", "approved")
CHANGE_LOG_HEADER = "| Version | Date | Author | Summary of change |"
ATTEST_HEADER = ["Team Member", "Policy ID", "Version", "Date Acknowledged", "Method"]
REVIEW_DUE_DAYS = 30
ATTEST_WINDOW_DAYS = 14
VERSION_RE = re.compile(r"^(\d+)\.(\d+)$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class RuleError(Exception):
    """An action refused by a rule. The message names the rule."""


def parse_date(text):
    """Return a date for a YYYY-MM-DD string, or None."""
    if not DATE_RE.match(text or ""):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def date_arg(text):
    """argparse type for YYYY-MM-DD options."""
    value = parse_date(text)
    if value is None:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM-DD, got {text!r}")
    return value


def version_key(version):
    match = VERSION_RE.match(version)
    return (int(match.group(1)), int(match.group(2)))


def parse_policy(text):
    """Split a policy into front matter fields and change-log rows.

    Raises ValueError when the front matter is missing or malformed.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("front matter is missing")
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise ValueError("front matter is not closed")

    fields = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"front matter line is not 'key: value': {line!r}")
        fields[key.strip()] = value.strip()

    has_change_log = False
    changes = []
    in_table = False
    for line in lines[end + 1:]:
        stripped = line.strip()
        if stripped == CHANGE_LOG_HEADER:
            has_change_log = True
            in_table = True
            continue
        if not in_table:
            continue
        if not stripped.startswith("|"):
            break
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", cell) for cell in cells):
            continue
        if len(cells) == 4:
            changes.append({"version": cells[0], "date": cells[1],
                            "author": cells[2], "summary": cells[3]})
    return {"fields": fields, "changes": changes, "has_change_log": has_change_log}


def check_policy(path, as_of):
    """Return one error string per failed rule. An empty list means pass."""
    try:
        parsed = parse_policy(Path(path).read_text(encoding="utf-8"))
    except ValueError as err:
        return [str(err)]

    fields = parsed["fields"]
    errors = []
    for name in REQUIRED_FIELDS:
        if not fields.get(name):
            errors.append(f"missing field: {name}")

    policy_id = fields.get("policy_id", "")
    if policy_id and policy_id not in POLICY_IDS:
        errors.append(f"policy_id must be POL-01 to POL-06, got {policy_id}")

    version = fields.get("version", "")
    if version and not VERSION_RE.match(version):
        errors.append(f"version must be MAJOR.MINOR, got {version}")

    approver = fields.get("approver", "")
    if approver and approver != "ISSM":
        errors.append(f"approver must be ISSM, got {approver}")

    status = fields.get("status", "")
    effective = fields.get("effective_date", "")
    if status and status not in STATUSES:
        errors.append(f"status must be draft or approved, got {status}")
    elif status == "approved" and effective and parse_date(effective) is None:
        errors.append("effective_date must be YYYY-MM-DD for an approved policy")
    elif status == "draft" and effective and effective != "pending":
        errors.append("effective_date must be pending for a draft")

    review_text = fields.get("next_review_date", "")
    if review_text:
        review = parse_date(review_text)
        if review is None:
            errors.append("next_review_date must be YYYY-MM-DD")
        elif review < as_of:
            errors.append(f"next_review_date {review} is before {as_of}")

    if not parsed["has_change_log"]:
        errors.append("missing field: change log table")
    elif version and not any(row["version"] == version for row in parsed["changes"]):
        errors.append(f"change log has no row for version {version}")
    return errors


def latest_version(library, policy_id):
    """Return the highest published version string for a policy, or None."""
    base = Path(library) / "policies" / policy_id
    found = []
    if base.is_dir():
        for child in base.iterdir():
            if VERSION_RE.match(child.name) and (child / "policy.md").is_file():
                found.append(version_key(child.name) + (child.name,))
    return max(found)[2] if found else None


def publish(policy_path, library, published_on):
    """Copy an approved policy into the library as a new version."""
    errors = check_policy(policy_path, published_on)
    if errors:
        raise RuleError("; ".join(errors))
    text = Path(policy_path).read_text(encoding="utf-8")
    fields = parse_policy(text)["fields"]
    if fields["status"] != "approved":
        raise RuleError("status is draft; only an approved policy can be published")

    policy_id = fields["policy_id"]
    version = fields["version"]
    latest = latest_version(library, policy_id)
    if latest and version_key(version) <= version_key(latest):
        raise RuleError(f"version {version} must be greater than the latest "
                        f"published version {latest}")

    target = Path(library) / "policies" / policy_id / version
    if target.exists():
        raise RuleError(f"version {version} of {policy_id} already exists")
    body = Path(policy_path).read_bytes()
    target.mkdir(parents=True)
    (target / "policy.md").write_bytes(body)
    record = {"policy_id": policy_id, "version": version,
              "published_on": published_on.isoformat(),
              "sha256": hashlib.sha256(body).hexdigest()}
    (target / "published.json").write_text(json.dumps(record, indent=2) + "\n",
                                           encoding="utf-8")
    return record


def read_roster(path):
    names = set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            names.add(stripped)
    return names


def read_register(path):
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def attest(register, roster, library, team_member, policy_id, version,
           acknowledged_on, method):
    """Append one acknowledgment row to the CSV register."""
    if team_member not in read_roster(roster):
        raise RuleError(f"{team_member} is not on the roster")
    if policy_id not in POLICY_IDS:
        raise RuleError(f"policy_id must be POL-01 to POL-06, got {policy_id}")
    latest = latest_version(library, policy_id)
    if latest is None:
        raise RuleError(f"{policy_id} has no published version")
    if version != latest:
        raise RuleError(f"version {version} is not the latest published version {latest}")
    if not method.strip():
        raise RuleError("method is empty")
    for row in read_register(register):
        if (row["Team Member"], row["Policy ID"], row["Version"]) == (
                team_member, policy_id, version):
            raise RuleError(f"{team_member} has already attested to {policy_id} {version}")

    path = Path(register)
    is_new = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if is_new:
            writer.writerow(ATTEST_HEADER)
        writer.writerow([team_member, policy_id, version,
                         acknowledged_on.isoformat(), method.strip()])


def report(library, register, roster, as_of):
    """Return the review and attestation reminders as text."""
    members = sorted(read_roster(roster))
    rows = read_register(register)
    lines = []
    for policy_id in POLICY_IDS:
        latest = latest_version(library, policy_id)
        if latest is None:
            lines.append(f"{policy_id}: not published")
            continue
        base = Path(library) / "policies" / policy_id / latest
        published = json.loads((base / "published.json").read_text(encoding="utf-8"))
        fields = parse_policy((base / "policy.md").read_text(encoding="utf-8"))["fields"]
        review = parse_date(fields.get("next_review_date", ""))
        published_on = parse_date(published["published_on"])
        if review is None or published_on is None:
            lines.append(f"{policy_id} {latest}: review date missing or invalid")
            continue

        days = (review - as_of).days
        if days < 0:
            state = f"review overdue, {-days} days past next review {review}"
        elif days <= REVIEW_DUE_DAYS:
            state = f"review due, {days} days to next review {review}"
        else:
            state = f"review ok, {days} days to next review {review}"

        attested = {row["Team Member"] for row in rows
                    if row["Policy ID"] == policy_id and row["Version"] == latest}
        pending = [member for member in members if member not in attested]
        waited = (as_of - published_on).days
        lines.append(f"{policy_id} {latest}: {state}; attested "
                     f"{len(members) - len(pending)} of {len(members)}")
        flag = "overdue" if waited > ATTEST_WINDOW_DAYS else "pending"
        for member in pending:
            lines.append(f"  attestation {flag}: {member} "
                         f"({waited} days after publication on {published_on})")
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(description="Project 05 policy checker and register (offline).")
    sub = parser.add_subparsers(dest="command", required=True)

    check_cmd = sub.add_parser("check", help="validate one policy file")
    check_cmd.add_argument("policy")
    check_cmd.add_argument("--as-of", type=date_arg, default=None,
                           help="date for the review rule (default: today)")

    publish_cmd = sub.add_parser("publish", help="publish an approved policy version")
    publish_cmd.add_argument("policy")
    publish_cmd.add_argument("--library", required=True)
    publish_cmd.add_argument("--published-on", type=date_arg, required=True)

    attest_cmd = sub.add_parser("attest", help="record one acknowledgment")
    attest_cmd.add_argument("--register", required=True)
    attest_cmd.add_argument("--roster", required=True)
    attest_cmd.add_argument("--library", required=True)
    attest_cmd.add_argument("--member", required=True)
    attest_cmd.add_argument("--policy", required=True)
    attest_cmd.add_argument("--version", required=True)
    attest_cmd.add_argument("--date", type=date_arg, required=True)
    attest_cmd.add_argument("--method", required=True)

    report_cmd = sub.add_parser("report", help="print reminders")
    report_cmd.add_argument("--library", required=True)
    report_cmd.add_argument("--register", required=True)
    report_cmd.add_argument("--roster", required=True)
    report_cmd.add_argument("--as-of", type=date_arg, default=None,
                            help="date for the reminders (default: today)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "check":
            as_of = args.as_of or date.today()
            errors = check_policy(args.policy, as_of)
            for error in errors:
                print(f"FAIL {args.policy}: {error}", file=sys.stderr)
            if errors:
                return 1
            print(f"PASS {args.policy}")
            return 0

        if args.command == "publish":
            record = publish(args.policy, args.library, args.published_on)
            print(f"published {record['policy_id']} {record['version']} "
                  f"sha256={record['sha256']}")
            return 0

        if args.command == "attest":
            attest(args.register, args.roster, args.library, args.member,
                   args.policy, args.version, args.date, args.method)
            print(f"recorded {args.member} {args.policy} {args.version}")
            return 0

        as_of = args.as_of or date.today()
        print(report(args.library, args.register, args.roster, as_of))
        return 0
    except RuleError as err:
        print(f"FAIL: {err}", file=sys.stderr)
        return 1
    except OSError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
