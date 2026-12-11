#!/usr/bin/env python3
"""Offline control sampler and result recorder for project 09.

Commands:
  sample   draw a seeded sample for one control and write it to a JSON file
  redraw   draw again with the stored seed and confirm the same sample
  record   append one test result to a CSV register (earlier rows never change)
  history  print every recorded version for one control (writes no files)

Outcomes that are never a pass:
  input_unavailable  the population cannot be obtained (recorded with source and reason)
  verified_empty     the population can be read but has no eligible records

Standard library only. No network calls and no AWS calls. Every path is given
on the command line; nothing is read or written by default.

Exit codes: 0 pass, 1 rule failure, 2 misuse.
"""

import argparse
import csv
import hashlib
import json
import random
import re
import secrets
import sys
from datetime import date
from pathlib import Path

RULE_TYPES = ("all", "random_days", "random")
TEST_TYPES = ("design", "operating")
SAMPLED = "sampled"
INPUT_UNAVAILABLE = "input_unavailable"
VERIFIED_EMPTY = "verified_empty"
TESTED_RESULTS = ("pass", "exception", "not_tested")
NO_ITEM = "none"
REGISTER_HEADER = ["run_id", "control_id", "asff_control_id", "test_type", "sample_item",
                   "version", "result", "evidence_ref", "tested_by", "tested_at", "seed",
                   "population_sha256", "notes"]
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class RuleError(Exception):
    """An action refused by a rule. The message names the rule."""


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


def load_json(path, what):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise RuleError(f"{what} is not valid JSON: {err}") from err


def load_control(library_path, control_id):
    """Return (procedure_version, control) for one control in the library."""
    library = load_json(library_path, "library")
    for control in library.get("controls", []):
        if control.get("control_id") == control_id:
            rule = control.get("sample_rule", {})
            if rule.get("type") not in RULE_TYPES:
                raise RuleError(f"{control_id} has an unknown sample rule {rule!r}")
            return library.get("procedure_version", ""), control
    raise RuleError(f"control {control_id} is not in the library")


def population_hash(eligible):
    text = json.dumps(eligible, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_population(path, control, start, end):
    """Return (source, outcome, reason, eligible items sorted by id)."""
    path = Path(path)
    if not path.is_file():
        return control["population_source"], INPUT_UNAVAILABLE, "population file not found", None
    population = load_json(path, "population file")
    source = population.get("source") or control["population_source"]
    status = population.get("status")
    if status == "unavailable":
        reason = population.get("reason")
        if not reason:
            raise RuleError("an unavailable population must give a reason")
        return source, INPUT_UNAVAILABLE, reason, None
    if status != "available":
        raise RuleError(f"population status must be available or unavailable, got {status!r}")
    eligible = []
    for item in population.get("items", []):
        if not item.get("id"):
            raise RuleError("every population item needs an id")
        if "date" in item:
            day = parse_date(item["date"])
            if day is None:
                raise RuleError(f"item {item['id']} has a date that is not YYYY-MM-DD")
            if day < start or day > end:
                continue
        eligible.append(item)
    eligible.sort(key=lambda item: item["id"])
    if not eligible:
        return source, VERIFIED_EMPTY, "the population has no eligible records in the period", eligible
    return source, SAMPLED, "", eligible


def select(eligible, rule, seed):
    """Pick the sample from eligible items with a seeded generator."""
    rng = random.Random(seed)
    if rule["type"] == "all":
        return list(eligible)
    count = int(rule["count"])
    if rule["type"] == "random_days":
        days = sorted({item["date"] for item in eligible if "date" in item})
        chosen = set(rng.sample(days, min(count, len(days))))
        return [item for item in eligible if item.get("date") in chosen]
    ids = [item["id"] for item in eligible]
    chosen = set(rng.sample(ids, min(count, len(ids))))
    return [item for item in eligible if item["id"] in chosen]


def draw(library_path, control_id, population_path, start, end, run_id, seed):
    """Return the sample record for one control. Writes nothing."""
    if start > end:
        raise RuleError("period start is after period end")
    version, control = load_control(library_path, control_id)
    source, outcome, reason, eligible = read_population(population_path, control, start, end)
    items = select(eligible, control["sample_rule"], seed) if outcome == SAMPLED else []
    return {
        "run_id": run_id,
        "control_id": control_id,
        "iso": control["iso"],
        "asff_control_id": control["asff_control_id"],
        "procedure_version": version,
        "source": source,
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "seed": seed,
        "rule": control["sample_rule"],
        "population_count": len(eligible) if eligible is not None else 0,
        "population_sha256": population_hash(eligible) if eligible is not None else "",
        "outcome": outcome,
        "reason": reason,
        "items": items,
    }


def sample(library_path, control_id, population_path, start, end, run_id, seed, out):
    """Draw a sample and write it to a new file at out. Returns the record."""
    out = Path(out)
    if out.exists():
        raise RuleError(f"{out} already exists; a sample file is never overwritten")
    if seed is None:
        seed = secrets.randbelow(2**32)
    record = draw(library_path, control_id, population_path, start, end, run_id, seed)
    with open(out, "x", encoding="utf-8") as handle:
        handle.write(json.dumps(record, indent=2) + "\n")
    return record


def redraw(library_path, sample_path, population_path):
    """Return a list of differences between the stored sample and a fresh draw."""
    stored = load_json(sample_path, "sample file")
    fresh = draw(library_path, stored["control_id"], population_path,
                 date.fromisoformat(stored["period_start"]),
                 date.fromisoformat(stored["period_end"]),
                 stored["run_id"], stored["seed"])
    return [field for field in ("outcome", "population_sha256", "items")
            if stored.get(field) != fresh[field]]


def read_register(register):
    """Return the data rows of the register, or [] when it does not exist."""
    register = Path(register)
    if not register.exists() or register.stat().st_size == 0:
        return []
    with open(register, newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    if rows[0] != REGISTER_HEADER:
        raise RuleError(f"{register} does not have the result register header")
    return [dict(zip(REGISTER_HEADER, row)) for row in rows[1:]]


def record(register, sample_path, item, test_type, result, evidence_ref, tested_by,
           tested_at, notes=""):
    """Append one result row. Returns the row as a dict."""
    stored = load_json(sample_path, "sample file")
    if test_type not in TEST_TYPES:
        raise RuleError(f"test type must be design or operating, got {test_type}")
    outcome = stored["outcome"]
    if outcome == SAMPLED:
        ids = [entry["id"] for entry in stored["items"]]
        if item not in ids:
            raise RuleError(f"item {item} is not in sample {stored['run_id']} {stored['control_id']}")
        if result not in TESTED_RESULTS:
            raise RuleError(f"result must be pass, exception or not_tested, got {result}")
    else:
        if item != NO_ITEM:
            raise RuleError(f"the sample outcome is {outcome}; the item must be {NO_ITEM}")
        if result != outcome:
            raise RuleError(f"the sample outcome is {outcome}; the result must be {outcome}, "
                            "never a pass")
    rows = read_register(register)
    version = 1 + sum(1 for row in rows
                      if row["run_id"] == stored["run_id"]
                      and row["control_id"] == stored["control_id"]
                      and row["test_type"] == test_type
                      and row["sample_item"] == item)
    row = {
        "run_id": stored["run_id"],
        "control_id": stored["control_id"],
        "asff_control_id": stored["asff_control_id"],
        "test_type": test_type,
        "sample_item": item,
        "version": str(version),
        "result": result,
        "evidence_ref": evidence_ref,
        "tested_by": tested_by,
        "tested_at": tested_at.isoformat(),
        "seed": str(stored["seed"]),
        "population_sha256": stored["population_sha256"],
        "notes": notes,
    }
    is_new = not Path(register).exists() or Path(register).stat().st_size == 0
    with open(register, "a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if is_new:
            writer.writerow(REGISTER_HEADER)
        writer.writerow([row[name] for name in REGISTER_HEADER])
    return row


def history(register, control_id):
    """Return every register row for one control, in file order."""
    return [row for row in read_register(register) if row["control_id"] == control_id]


def build_parser():
    parser = argparse.ArgumentParser(description="Project 09 control sampler and recorder (offline).")
    sub = parser.add_subparsers(dest="command", required=True)

    sample_cmd = sub.add_parser("sample", help="draw a seeded sample for one control")
    sample_cmd.add_argument("--library", required=True)
    sample_cmd.add_argument("--control", required=True)
    sample_cmd.add_argument("--population", required=True)
    sample_cmd.add_argument("--period-start", type=date_arg, required=True)
    sample_cmd.add_argument("--period-end", type=date_arg, required=True)
    sample_cmd.add_argument("--run-id", required=True)
    sample_cmd.add_argument("--seed", type=int, default=None,
                            help="seed for the draw (default: a random seed, always recorded)")
    sample_cmd.add_argument("--out", required=True)

    redraw_cmd = sub.add_parser("redraw", help="redraw with the stored seed and compare")
    redraw_cmd.add_argument("--library", required=True)
    redraw_cmd.add_argument("--sample", required=True)
    redraw_cmd.add_argument("--population", required=True)

    record_cmd = sub.add_parser("record", help="append one test result")
    record_cmd.add_argument("--register", required=True)
    record_cmd.add_argument("--sample", required=True)
    record_cmd.add_argument("--item", required=True)
    record_cmd.add_argument("--test-type", choices=TEST_TYPES, required=True)
    record_cmd.add_argument("--result", required=True)
    record_cmd.add_argument("--evidence-ref", required=True)
    record_cmd.add_argument("--tested-by", required=True, metavar="ROLE")
    record_cmd.add_argument("--tested-at", type=date_arg, required=True)
    record_cmd.add_argument("--notes", default="")

    history_cmd = sub.add_parser("history", help="print every version for one control")
    history_cmd.add_argument("--register", required=True)
    history_cmd.add_argument("--control", required=True)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "sample":
            result = sample(args.library, args.control, args.population, args.period_start,
                            args.period_end, args.run_id, args.seed, args.out)
            print(f"{result['outcome']} {result['control_id']} seed={result['seed']} "
                  f"population={result['population_count']} items={len(result['items'])}")
            if result["reason"]:
                print(f"reason: {result['reason']} (source: {result['source']})")
            return 0

        if args.command == "redraw":
            differences = redraw(args.library, args.sample, args.population)
            if differences:
                print(f"FAIL: redraw differs in {', '.join(differences)}", file=sys.stderr)
                return 1
            print("reproduced")
            return 0

        if args.command == "record":
            row = record(args.register, args.sample, args.item, args.test_type, args.result,
                         args.evidence_ref, args.tested_by, args.tested_at, args.notes)
            print(f"recorded {row['control_id']} {row['test_type']} {row['sample_item']} "
                  f"version {row['version']} {row['result']}")
            return 0

        for row in history(args.register, args.control):
            print(f"{row['run_id']} {row['control_id']} {row['test_type']} {row['sample_item']} "
                  f"version {row['version']} {row['result']} {row['tested_at']} {row['tested_by']}")
        return 0
    except RuleError as err:
        print(f"FAIL: {err}", file=sys.stderr)
        return 1
    except OSError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
