#!/usr/bin/env python3
"""Offline monthly gap scoring run for project 04.

Scores the 18 controls of REQUIREMENTS.md section 4 from three inputs: the
control library (a CSV in the section 5 layout), one posture JSON with one key
per source, and one questionnaire answers JSON. Each control is Met, Partial,
or Not Met (label "gap") by the section 6 rules. Every score records the input
IDs and results that produced it. Assessor overrides need a written reason.
An optional history file gets one JSON line per control per run and is only
ever appended to.

Standard library only. No network calls and no AWS calls. Every path is given
on the command line; nothing is read or written by default.

Exit codes: 0 pass, 2 misuse.
"""

import argparse
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

COLUMNS = ["Control ID", "Requirement", "Type", "Inputs", "Crosswalk",
           "Current Status", "Owner", "Action Needed"]
CONTROL_COUNT = 18
TYPES = ("technical", "process", "technical and process")
STATUSES = ("Met", "Partial", "Not Met")
POINTS = {"Met": 2, "Partial": 1, "Not Met": 0}
LABELS = {"Met": "met", "Partial": "partial", "Not Met": "gap"}
CROSSWALK_KEYS = {"SOC2": "soc2_ids", "CSF": "nist_csf_ids", "ASFF": "asff_ids"}
ANSWERS = {"Yes": "pass", "Partly": "partial", "No": "fail"}
SYNTHETIC_NOTICE = ("Offline scoring run. Results reflect only the input files "
                    "given on the command line; synthetic inputs give a synthetic score.")

# Thresholds not stated in the requirements (open question P2); CIS AWS
# Foundations values.
MAX_KEY_AGE_DAYS = 90
MIN_PASSWORD_LENGTH = 14
APPROVED_REGION = "us-east-1"
OPEN_CIDRS = ("0.0.0.0/0", "::/0")
ADMIN_PORTS = (22, 3389)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ASSESSMENT_RE = re.compile(r"^[A-Za-z0-9-]{1,64}$")

SOURCE_TYPES = {
    "credential_report": list,
    "account_summary": dict,
    "password_policy": dict,
    "iam_roles": list,
    "iam_users": list,
    "admin_principals": list,
    "access_analyzer": dict,
    "budgets": list,
    "resource_regions": list,
    "config_recorder": dict,
    "inventory": list,
    "stacks": list,
    "backup": dict,
    "cloudtrail": list,
    "securityhub": dict,
    "security_groups": list,
    "s3_buckets": list,
    "kms_keys": list,
}


def parse_date(text):
    """Return a date for a YYYY-MM-DD string, or None."""
    if not isinstance(text, str) or not DATE_RE.match(text):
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


def assessment_arg(text):
    """argparse type for the assessment ID."""
    if not ASSESSMENT_RE.match(text):
        raise argparse.ArgumentTypeError("expected 1 to 64 letters, digits, or hyphens")
    return text


def parse_crosswalk(text):
    """Split 'SOC2=...; CSF=...; ASFF=...' into ID lists. Any part may be blank."""
    crosswalk = {name: [] for name in CROSSWALK_KEYS.values()}
    for part in text.split(";"):
        if not part.strip():
            continue
        key, sep, values = part.partition("=")
        key = key.strip()
        if not sep or key not in CROSSWALK_KEYS:
            raise ValueError(f"crosswalk part {part.strip()!r} is not SOC2=, CSF= or ASFF=")
        crosswalk[CROSSWALK_KEYS[key]] = values.split()
    return crosswalk


def load_library(path):
    """Load the control library CSV. Raises ValueError naming the broken rule."""
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"library header must be: {','.join(COLUMNS)}")
        rows = list(reader)
    if len(rows) != CONTROL_COUNT:
        raise ValueError(f"library must have {CONTROL_COUNT} controls, found {len(rows)}")
    controls = []
    seen = set()
    for number, row in enumerate(rows, start=2):
        control_id = (row["Control ID"] or "").strip()
        if not control_id:
            raise ValueError(f"line {number}: Control ID is empty")
        if control_id in seen:
            raise ValueError(f"line {number}: Control ID {control_id} repeats")
        seen.add(control_id)
        control_type = (row["Type"] or "").strip()
        if control_type.lower() not in TYPES:
            raise ValueError(f"line {number}: Type {control_type!r} is not Technical, "
                             "Process or Technical and process")
        matrix_status = (row["Current Status"] or "").strip()
        if matrix_status and matrix_status not in STATUSES:
            raise ValueError(f"line {number}: Current Status {matrix_status!r} is not "
                             "blank, Met, Partial or Not Met")
        controls.append({
            "control_id": control_id,
            "requirement": (row["Requirement"] or "").strip(),
            "type": control_type,
            "inputs": (row["Inputs"] or "").split(),
            "crosswalk": parse_crosswalk(row["Crosswalk"] or ""),
            "matrix_status": matrix_status,
            "owner": (row["Owner"] or "").strip(),
            "action_needed": (row["Action Needed"] or "").strip(),
        })
    return controls


def flag(row, key):
    """Return a JSON boolean field. A non-boolean value is unreadable."""
    value = row[key]
    if not isinstance(value, bool):
        raise TypeError(f"{key} is not true or false")
    return value


def number(value):
    """Return a JSON integer. Booleans and other types are unreadable."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("expected an integer")
    return value


def result(passed, pass_detail, fail_detail):
    return ("pass", pass_detail) if passed else ("fail", fail_detail)


def check_key_age(rows, run_date):
    old = 0
    for row in rows:
        for slot in (1, 2):
            if not flag(row, f"access_key_{slot}_active"):
                continue
            rotated = row[f"access_key_{slot}_last_rotated"]
            when = parse_date(rotated) if rotated is not None else None
            if rotated is not None and when is None:
                raise ValueError("rotation date is not YYYY-MM-DD")
            if when is None or (run_date - when).days > MAX_KEY_AGE_DAYS:
                old += 1
    return result(old == 0, f"no active key older than {MAX_KEY_AGE_DAYS} days",
                  f"{old} active key(s) older than {MAX_KEY_AGE_DAYS} days or never rotated")


def check_console_mfa(rows, run_date):
    missing = sum(1 for row in rows
                  if flag(row, "password_enabled") and not flag(row, "mfa_active"))
    return result(missing == 0, "every console user has MFA",
                  f"{missing} console user(s) without MFA")


def check_root_mfa(summary, run_date):
    return result(number(summary["AccountMFAEnabled"]) == 1, "root user has MFA",
                  "root user has no MFA")


def check_root_keys(summary, run_date):
    return result(number(summary["AccountAccessKeysPresent"]) == 0,
                  "root user has no access keys", "root user has access keys")


def check_password_policy(policy, run_date):
    length = number(policy["MinimumPasswordLength"])
    return result(length >= MIN_PASSWORD_LENGTH,
                  f"minimum length {length} meets {MIN_PASSWORD_LENGTH}",
                  f"minimum length {length} is under {MIN_PASSWORD_LENGTH}")


def check_boundary(roles, run_date):
    missing = sum(1 for role in roles
                  if role["name"].startswith("grc-") and not role["permissions_boundary"])
    return result(missing == 0, "every grc-* role has a permissions boundary",
                  f"{missing} grc-* role(s) without a permissions boundary")


def check_users_in_code(users, run_date):
    outside = sum(1 for user in users if not user["stack"])
    return result(outside == 0, "every IAM user comes from a stack",
                  f"{outside} IAM user(s) outside a stack")


def check_admin_mapped(principals, run_date):
    unmapped = sum(1 for entry in principals if not entry["program_role"])
    return result(unmapped == 0, "every admin principal maps to a program role",
                  f"{unmapped} admin principal(s) without a program role")


def check_analyzer(source, run_date):
    analyzers = len(source["analyzers"])
    findings = number(source["active_external_findings"])
    return result(analyzers > 0 and findings == 0,
                  "analyzer present, no active external findings",
                  f"{analyzers} analyzer(s), {findings} active external finding(s)")


def check_budgets(budgets, run_date):
    alerted = sum(1 for budget in budgets if len(budget["alert_thresholds"]) > 0)
    return result(alerted > 0, f"{alerted} budget(s) with alerts", "no budget with an alert")


def check_regions(regions, run_date):
    outside = 0
    for region in regions:
        if not isinstance(region, str):
            raise TypeError("region is not a string")
        if region != APPROVED_REGION:
            outside += 1
    return result(outside == 0, f"every resource in {APPROVED_REGION}",
                  f"{outside} resource(s) outside {APPROVED_REGION}")


def check_recording(recorder, run_date):
    return result(flag(recorder, "recording"), "Config recorder on", "Config recorder off")


def check_in_stacks(inventory, run_date):
    loose = sum(1 for item in inventory
                if not item["stack"] or not flag(item, "stack_tagged"))
    return result(loose == 0, "every resource is in a tagged stack",
                  f"{loose} resource(s) outside a tagged stack")


def check_hand_resources(inventory, run_date):
    unrecorded = sum(1 for item in inventory
                     if not item["stack"] and not item["teardown_step"])
    return result(unrecorded == 0, "every hand-made resource has a teardown step",
                  f"{unrecorded} hand-made resource(s) without a teardown step")


def check_stacks_in_repo(stacks, run_date):
    missing = sum(1 for stack in stacks if not flag(stack, "template_in_repo"))
    return result(missing == 0, "every stack template is in the repository",
                  f"{missing} stack(s) without a template in the repository")


def check_deploy_tags(stacks, run_date):
    untagged = sum(1 for stack in stacks if not stack["deploy_tag"])
    return result(untagged == 0, "every stack has a deploy tag",
                  f"{untagged} stack(s) without a deploy tag")


def check_backup_plan(backup, run_date):
    plans = number(backup["plans"])
    return result(plans > 0, f"{plans} backup plan(s)", "no backup plan")


def check_restore_test(backup, run_date):
    done = sum(1 for test in backup["restore_tests"] if test["status"] == "COMPLETED")
    return result(done > 0, f"{done} completed restore test(s)", "no completed restore test")


def logging_trails(trails):
    return [trail for trail in trails
            if flag(trail, "is_multi_region") and flag(trail, "is_logging")]


def check_trail(trails, run_date):
    return result(len(logging_trails(trails)) > 0, "multi-region trail logging",
                  "no multi-region trail logging")


def check_trail_validation(trails, run_date):
    valid = [trail for trail in logging_trails(trails) if flag(trail, "log_file_validation")]
    return result(len(valid) > 0, "multi-region trail has log file validation",
                  "no multi-region trail with log file validation")


def securityhub_check(input_id):
    def check(source, run_date):
        if not flag(source, "enabled"):
            return ("unavailable", "Security Hub not enabled")
        value = source["results"].get(input_id)
        if value is None:
            return ("unavailable", "no Security Hub result for this input")
        if value not in ("PASSED", "FAILED"):
            raise ValueError("Security Hub result is not PASSED or FAILED")
        return result(value == "PASSED", "Security Hub result PASSED",
                      "Security Hub result FAILED")
    return check


def covers_admin_port(rule):
    if str(rule["protocol"]) == "-1":
        return True
    low, high = number(rule["from_port"]), number(rule["to_port"])
    return any(low <= port <= high for port in ADMIN_PORTS)


def check_security_groups(groups, run_date):
    open_rules = sum(1 for group in groups for rule in group["ingress"]
                     if rule["cidr"] in OPEN_CIDRS and covers_admin_port(rule))
    return result(open_rules == 0, "no admin port open to the internet",
                  f"{open_rules} rule(s) open admin ports to the internet")


def check_s3(buckets, run_date):
    plain = sum(1 for bucket in buckets if not bucket["encryption"])
    return result(plain == 0, "every bucket encrypted", f"{plain} bucket(s) not encrypted")


def check_kms(keys, run_date):
    unrotated = sum(1 for key in keys
                    if key["manager"] == "CUSTOMER" and not flag(key, "rotation_enabled"))
    return result(unrotated == 0, "every customer managed key rotates",
                  f"{unrotated} customer managed key(s) without rotation")


CHECKS = {
    "CR-KEY-AGE": ("credential_report", check_key_age),
    "CONSOLE-MFA": ("credential_report", check_console_mfa),
    "ROOT-MFA": ("account_summary", check_root_mfa),
    "ROOT-NO-KEYS": ("account_summary", check_root_keys),
    "PW-POLICY": ("password_policy", check_password_policy),
    "IAM-BOUNDARY": ("iam_roles", check_boundary),
    "IAM-USERS-IN-CODE": ("iam_users", check_users_in_code),
    "ADMIN-MAPPED": ("admin_principals", check_admin_mapped),
    "AA-EXTERNAL": ("access_analyzer", check_analyzer),
    "BUDGET-ALERTS": ("budgets", check_budgets),
    "REGION-ONLY": ("resource_regions", check_regions),
    "CONFIG-RECORDING": ("config_recorder", check_recording),
    "RES-IN-STACKS": ("inventory", check_in_stacks),
    "HAND-RESOURCES-RECORDED": ("inventory", check_hand_resources),
    "STACKS-IN-REPO": ("stacks", check_stacks_in_repo),
    "DEPLOY-TAGS": ("stacks", check_deploy_tags),
    "BACKUP-PLAN": ("backup", check_backup_plan),
    "RESTORE-TEST": ("backup", check_restore_test),
    "TRAIL-MULTI-REGION": ("cloudtrail", check_trail),
    "TRAIL-LOG-VALIDATION": ("cloudtrail", check_trail_validation),
    "SH-INSPECTOR-LAMBDA": ("securityhub", securityhub_check("SH-INSPECTOR-LAMBDA")),
    "SH-FINDINGS-ROUTED": ("securityhub", securityhub_check("SH-FINDINGS-ROUTED")),
    "SG-NO-ADMIN-OPEN": ("security_groups", check_security_groups),
    "S3-ENCRYPTED": ("s3_buckets", check_s3),
    "KMS-ROTATION": ("kms_keys", check_kms),
}


def evaluate_answer(input_id, answers):
    """Score one questionnaire item (section 6 rule 3, section 7)."""
    if answers is None:
        return ("unavailable", "no answers file")
    entry = answers.get(input_id)
    if entry is None:
        return ("unavailable", "no answer for this item")
    if not isinstance(entry, dict):
        return ("unreadable", "answer is not an object")
    answer = entry.get("answer")
    if answer not in ANSWERS:
        return ("unreadable", "answer is not Yes, Partly or No")
    if parse_date(entry.get("checked_on")) is None:
        return ("unreadable", "checked_on is not YYYY-MM-DD")
    evidence = entry.get("evidence")
    if not isinstance(evidence, str) or not evidence.strip():
        return ("fail", "no named evidence")
    return (ANSWERS[answer], f"answer {answer} with named evidence")


def evaluate_input(input_id, posture, answers, run_date):
    """Return (source, result, detail) for one input ID."""
    if input_id.startswith("Q-"):
        return ("questionnaire",) + evaluate_answer(input_id, answers)
    if input_id not in CHECKS:
        return ("none", "unavailable", "no check for this input")
    source, check = CHECKS[input_id]
    if source not in posture:
        return (source, "unavailable", "source missing from posture file")
    value = posture[source]
    if not isinstance(value, SOURCE_TYPES[source]):
        return (source, "unreadable", "source has the wrong shape")
    try:
        outcome, detail = check(value, run_date)
    except (KeyError, TypeError, ValueError, AttributeError):
        return (source, "unreadable", "source has the wrong shape")
    return (source, outcome, detail)


def control_status(results):
    if results and all(item == "pass" for item in results):
        return "Met"
    if any(item in ("pass", "partial") for item in results):
        return "Partial"
    return "Not Met"


def score_control(control, posture, answers, run_date):
    """Score one control by section 6 and record its inputs."""
    inputs = []
    for input_id in control["inputs"]:
        source, outcome, detail = evaluate_input(input_id, posture, answers, run_date)
        inputs.append({"id": input_id, "source": source, "result": outcome, "detail": detail})
    status = control_status([item["result"] for item in inputs])
    return {
        "control_id": control["control_id"],
        "type": control["type"],
        "status": status,
        "label": LABELS[status],
        "points": POINTS[status],
        "inputs": inputs,
        "crosswalk": control["crosswalk"],
        "owner": control["owner"],
        "matrix_status": control["matrix_status"],
        "override": None,
    }


def apply_overrides(scored, overrides):
    """Apply assessor overrides (section 6 rule 5). Each needs a written reason."""
    if not isinstance(overrides, dict):
        raise ValueError("overrides file must be a JSON object keyed by control ID")
    by_id = {control["control_id"]: control for control in scored}
    listed = []
    for control_id, change in overrides.items():
        if control_id not in by_id:
            raise ValueError(f"override for unknown control {control_id}")
        if not isinstance(change, dict) or change.get("status") not in STATUSES:
            raise ValueError(f"override for {control_id} needs status Met, Partial or Not Met")
        reason = change.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"override for {control_id} needs a written reason")
        control = by_id[control_id]
        control["computed_status"] = control["status"]
        control["status"] = change["status"]
        control["label"] = LABELS[change["status"]]
        control["points"] = POINTS[change["status"]]
        control["override"] = {"status": change["status"], "reason": reason.strip()}
        listed.append({"control_id": control_id, "computed_status": control["computed_status"],
                       "status": change["status"], "reason": reason.strip()})
    return listed


def run(library, posture, answers, run_date, assessment_id, overrides=None):
    """Score every control and return the report."""
    scored = [score_control(control, posture, answers, run_date) for control in library]
    listed = apply_overrides(scored, overrides) if overrides else []
    total = sum(control["points"] for control in scored)
    maximum = POINTS["Met"] * len(scored)
    return {
        "synthetic_notice": SYNTHETIC_NOTICE,
        "assessment_id": assessment_id,
        "run_date": run_date.isoformat(),
        "controls": scored,
        "total_points": total,
        "max_points": maximum,
        "score_percent": round(100.0 * total / maximum, 1) if maximum else 0.0,
        "overrides": listed,
    }


def append_history(path, report):
    """Append one JSON line per control. Earlier lines are never rewritten."""
    path = Path(path)
    runs = set()
    if path.exists():
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                entry = json.loads(line)
                if (entry.get("assessment_id") == report["assessment_id"]
                        and entry.get("run_date") == report["run_date"]):
                    runs.add(entry.get("run"))
    number_of_run = len(runs) + 1
    with open(path, "a", encoding="utf-8") as handle:
        for control in report["controls"]:
            handle.write(json.dumps({
                "assessment_id": report["assessment_id"],
                "run_date": report["run_date"],
                "run": number_of_run,
                "key": f"{report['run_date']}#{control['control_id']}",
                "control_id": control["control_id"],
                "status": control["status"],
                "points": control["points"],
                "input_results": [{"id": item["id"], "result": item["result"]}
                                  for item in control["inputs"]],
                "override": control["override"],
            }, sort_keys=True) + "\n")
    return number_of_run


def read_json(path, what):
    with open(path, encoding="utf-8") as handle:
        try:
            return json.load(handle)
        except json.JSONDecodeError as error:
            raise ValueError(f"{what} file is not valid JSON (line {error.lineno})") from None


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--matrix", required=True, help="control library CSV")
    parser.add_argument("--posture", required=True, help="posture JSON, one key per source")
    parser.add_argument("--answers", help="questionnaire answers JSON")
    parser.add_argument("--overrides", help="assessor overrides JSON")
    parser.add_argument("--run-date", required=True, type=date_arg, help="YYYY-MM-DD")
    parser.add_argument("--assessment-id", required=True, type=assessment_arg)
    parser.add_argument("--out", required=True, help="report JSON to write")
    parser.add_argument("--history", help="JSON Lines history file to append to")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        library = load_library(args.matrix)
        posture = read_json(args.posture, "posture")
        if not isinstance(posture, dict):
            raise ValueError("posture file must be a JSON object")
        answers = None
        if args.answers:
            data = read_json(args.answers, "answers")
            if not isinstance(data, dict) or not isinstance(data.get("answers"), dict):
                raise ValueError("answers file must be an object with an answers object")
            answers = data["answers"]
        overrides = read_json(args.overrides, "overrides") if args.overrides else None
        report = run(library, posture, answers, args.run_date, args.assessment_id, overrides)
        Path(args.out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        run_number = append_history(args.history, report) if args.history else None
    except (ValueError, OSError) as error:
        print(f"gap_scorer: {args.assessment_id}: {error}", file=sys.stderr)
        return 2
    summary = (f"gap_scorer: {args.assessment_id}: scored {len(report['controls'])} controls, "
               f"{report['total_points']} of {report['max_points']} points "
               f"({report['score_percent']} percent)")
    if run_number is not None:
        summary += f", history run {run_number}"
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
