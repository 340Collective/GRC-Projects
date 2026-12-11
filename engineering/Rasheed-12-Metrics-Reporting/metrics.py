"""Offline Project 12 metrics tool. Use only synthetic source extracts."""

import argparse
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import tempfile


LABEL = "Synthetic data. Offline simulation. Not posted to Jira."
ID_PATTERN = r"[A-Z0-9][A-Z0-9.-]{0,31}"
SOURCE_KEYS = ("controls", "evidence", "risks", "findings", "attestations", "access_reviews", "vendors")
METRIC_SOURCES = {
    "M-01": "controls", "M-02": "evidence", "M-03": "risks", "M-04": "risks",
    "M-05": "findings", "M-06": "attestations", "M-07": "access_reviews", "M-08": "vendors",
}
DEFINITION_FIELDS = {
    "metric_id", "name", "type", "source", "query", "unit", "target", "direction",
    "owner", "informed", "control_ids",
}
BOUND_FIELDS = {"higher": ("green_at_least", "amber_at_least"), "lower": ("green_at_most", "amber_at_most")}
ROW_FIELDS = {"date", "metric_id", "value", "status", "numerator", "denominator", "count", "reason", "run_id"}
RECORD_FIELDS = {
    "controls": {"control_id": "id", "in_scope": "bool", "status": "control_status"},
    "evidence controls": {"control_id": "id", "window_days": "whole"},
    "evidence collections": {"control_id": "id", "collected_at": "timestamp"},
    "risks": {"risk_id": "id", "residual_rating": "rating", "review_date": "date",
              "issm_acceptance_recorded": "bool"},
    "findings": {"finding_id": "id", "due_on": "date", "remediated_on": "optional_date"},
    "attestations": {"policy_id": "id", "required": "whole", "attested": "whole"},
    "access_reviews": {"review_id": "id", "completed_on": "date"},
    "vendors": {"vendor_id": "id", "next_reassessment_on": "date"},
}


def parse_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Dates must use YYYY-MM-DD.")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("Dates must be valid calendar dates.") from None


def parse_timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("Timestamps must use YYYY-MM-DDTHH:MM:SSZ.")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise ValueError("Timestamps must be valid UTC times.") from None


def check_value(kind, value):
    if kind == "id":
        if not isinstance(value, str) or not re.fullmatch(ID_PATTERN, value):
            raise ValueError("IDs must be 1 to 32 capital letters, digits, dots or hyphens.")
    elif kind == "bool":
        if type(value) is not bool:
            raise ValueError("Must be true or false.")
    elif kind == "control_status":
        if value not in ("PASSED", "FAILED"):
            raise ValueError("Must be PASSED or FAILED.")
    elif kind == "rating":
        if value not in ("High", "Medium", "Low"):
            raise ValueError("Must be High, Medium or Low.")
    elif kind == "whole":
        if type(value) is not int or value < 0:
            raise ValueError("Must be a whole number of 0 or more.")
    elif kind == "date":
        return parse_date(value)
    elif kind == "optional_date":
        return None if value is None else parse_date(value)
    elif kind == "timestamp":
        return parse_timestamp(value)
    return value


def clean_records(label, rows, unique=True):
    if not isinstance(rows, list):
        raise ValueError(f"{label} must be a JSON array or null.")
    schema = RECORD_FIELDS[label]
    id_field = next(iter(schema))
    clean, seen = [], set()
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != set(schema):
            raise ValueError(f"{label} row {index}: must contain exactly the documented fields.")
        item = {}
        for field, kind in schema.items():
            try:
                item[field] = check_value(kind, row[field])
            except ValueError as error:
                raise ValueError(f"{label} row {index}, {field}: {error}") from None
        if unique and item[id_field] in seen:
            raise ValueError(f"{label} row {index}: duplicate ID.")
        seen.add(item[id_field])
        clean.append(item)
    return clean


def load_run(data):
    if not isinstance(data, dict) or set(data) != {"as_of", "sources"}:
        raise ValueError("Sources file must contain exactly as_of and sources.")
    as_of = parse_timestamp(data["as_of"])
    sources = data["sources"]
    if not isinstance(sources, dict) or set(sources) != set(SOURCE_KEYS):
        raise ValueError("sources must contain exactly the seven documented source keys.")
    clean = {}
    for key in SOURCE_KEYS:
        value = sources[key]
        if value is None:
            clean[key] = None
        elif key == "evidence":
            if not isinstance(value, dict) or set(value) != {"controls", "collections"}:
                raise ValueError("evidence must contain exactly controls and collections, or be null.")
            clean[key] = {"controls": clean_records("evidence controls", value["controls"]),
                          "collections": clean_records("evidence collections", value["collections"], unique=False)}
        else:
            clean[key] = clean_records(key, value)
    for key, field in (("findings", "remediated_on"), ("access_reviews", "completed_on")):
        if any(row[field] is not None and row[field] > as_of.date() for row in clean[key] or []):
            raise ValueError(f"{key}: {field} cannot be after the run date.")
    if any(row["attested"] > row["required"] for row in clean["attestations"] or []):
        raise ValueError("attestations: attested cannot exceed required.")
    return as_of, clean


def is_number(value):
    return type(value) in (int, float)


def load_definitions(data):
    if not isinstance(data, list):
        raise ValueError("Definitions must be a JSON array.")
    seen = set()
    for index, item in enumerate(data, 1):
        if not isinstance(item, dict) or item.get("direction") not in BOUND_FIELDS:
            raise ValueError(f"Definition {index}: direction must be higher or lower.")
        green_key, amber_key = BOUND_FIELDS[item["direction"]]
        if set(item) != DEFINITION_FIELDS | {green_key, amber_key}:
            raise ValueError(f"Definition {index}: fields must match the documented set for its direction.")
        metric_id = item["metric_id"]
        if metric_id not in METRIC_SOURCES or metric_id in seen:
            raise ValueError(f"Definition {index}: unknown or duplicate metric ID.")
        seen.add(metric_id)
        if item["source"] != METRIC_SOURCES[metric_id]:
            raise ValueError(f"{metric_id}: source must be {METRIC_SOURCES[metric_id]}.")
        if item["type"] not in ("KPI", "KRI") or item["unit"] not in ("percent", "count", "days"):
            raise ValueError(f"{metric_id}: type must be KPI or KRI and unit percent, count or days.")
        if any(not isinstance(item[field], str) or not item[field].strip()
               for field in ("name", "query", "owner", "informed")):
            raise ValueError(f"{metric_id}: name, query, owner and informed must be non-empty text.")
        ids = item["control_ids"]
        if not isinstance(ids, list) or not ids or not all(
                isinstance(value, str) and re.fullmatch(ID_PATTERN, value) for value in ids):
            raise ValueError(f"{metric_id}: control_ids must be a non-empty list of control IDs.")
        green, amber = item[green_key], item[amber_key]
        if not is_number(item["target"]) or not is_number(green) or not (amber is None or is_number(amber)):
            raise ValueError(f"{metric_id}: target and bounds must be numbers; amber may be null.")
        if amber is not None and (amber >= green if item["direction"] == "higher" else amber <= green):
            raise ValueError(f"{metric_id}: the amber bound must sit on the red side of green.")
    if seen != set(METRIC_SOURCES):
        raise ValueError("Definitions must cover exactly M-01 to M-08.")
    return sorted(data, key=lambda item: item["metric_id"])


def result(value=None, reason=None, numerator=None, denominator=None, count=None):
    return {"value": value, "reason": reason, "numerator": numerator, "denominator": denominator, "count": count}


def rate(numerator, denominator):
    if denominator == 0:
        return result(reason="no items to measure", numerator=numerator, denominator=0)
    return result(100 * numerator / denominator, numerator=numerator, denominator=denominator)


def tally(count):
    return result(count, count=count)


def m01(rows, as_of):
    scope = [row for row in rows if row["in_scope"]]
    return rate(sum(row["status"] == "PASSED" for row in scope), len(scope))


def m02(evidence, as_of):
    latest = {}
    for row in evidence["collections"]:
        if row["collected_at"] <= as_of:
            latest[row["control_id"]] = max(row["collected_at"], latest.get(row["control_id"], row["collected_at"]))
    fresh = sum(1 for control in evidence["controls"] if control["control_id"] in latest
                and as_of - latest[control["control_id"]] <= timedelta(days=control["window_days"]))
    return rate(fresh, len(evidence["controls"]))


def m03(rows, as_of):
    return tally(sum(row["residual_rating"] == "High" and as_of.date() > row["review_date"] for row in rows))


def m04(rows, as_of):
    return tally(sum(row["residual_rating"] == "High" and not row["issm_acceptance_recorded"] for row in rows))


def m05(rows, as_of):
    decided = [row for row in rows if row["remediated_on"] is not None or as_of.date() > row["due_on"]]
    on_time = sum(row["remediated_on"] is not None and row["remediated_on"] <= row["due_on"] for row in decided)
    return rate(on_time, len(decided))


def m06(rows, as_of):
    return rate(sum(row["attested"] for row in rows), sum(row["required"] for row in rows))


def m07(rows, as_of):
    if not rows:
        return result(reason="no completed access review on record")
    return tally((as_of.date() - max(row["completed_on"] for row in rows)).days)


def m08(rows, as_of):
    return tally(sum(as_of.date() > row["next_reassessment_on"] for row in rows))


CALCULATIONS = {"M-01": m01, "M-02": m02, "M-03": m03, "M-04": m04,
                "M-05": m05, "M-06": m06, "M-07": m07, "M-08": m08}


def status(definition, value):
    if value is None:
        return None
    green_key, amber_key = BOUND_FIELDS[definition["direction"]]
    green, amber = definition[green_key], definition[amber_key]
    if definition["direction"] == "higher":
        if value >= green:
            return "green"
        return "amber" if amber is not None and value >= amber else "red"
    if value <= green:
        return "green"
    return "amber" if amber is not None and value <= amber else "red"


def calculate(definitions, as_of, sources):
    results = []
    for definition in definitions:
        data = sources[definition["source"]]
        if data is None:
            item = result(reason="source unavailable")
        else:
            item = CALCULATIONS[definition["metric_id"]](data, as_of)
        item["status"] = status(definition, item["value"])
        item["metric_id"] = definition["metric_id"]
        results.append(item)
    return results


def load_history(data):
    if not isinstance(data, list) or any(
            not isinstance(row, dict) or set(row) != ROW_FIELDS or row["metric_id"] not in METRIC_SOURCES
            for row in data):
        raise ValueError("History must be a JSON array of documented snapshot rows.")
    for row in data:
        parse_date(row["date"])
    return data


def fmt(value):
    if value is None:
        return "none"
    return f"{value:.2f}" if isinstance(value, float) else str(value)


def word(value):
    return value.capitalize() if value else "No status"


def run(definitions, as_of, sources, history):
    day = as_of.date().isoformat()
    run_id = "run-" + as_of.strftime("%Y-%m-%dT%H-%M-%SZ")
    by_id = {definition["metric_id"]: definition for definition in definitions}
    rows, alerts = [], []
    for item in calculate(definitions, as_of, sources):
        value = round(item["value"], 2) if isinstance(item["value"], float) else item["value"]
        row = {"date": day, "metric_id": item["metric_id"], "value": value, "status": item["status"],
               "numerator": item["numerator"], "denominator": item["denominator"], "count": item["count"],
               "reason": item["reason"], "run_id": run_id}
        rows.append(row)
        if row["status"] == "red":
            definition = by_id[row["metric_id"]]
            earlier = [old for old in history if old["metric_id"] == row["metric_id"] and old["date"] < day]
            previous = max(earlier, key=lambda old: old["date"]) if earlier else None
            alerts.append({"metric_id": row["metric_id"], "type": definition["type"], "value": value,
                           "status": "red", "owner": definition["owner"], "informed": definition["informed"],
                           "turned_red": previous is None or previous["status"] != "red"})
    merged = sorted([old for old in history if old["date"] != day] + rows,
                    key=lambda row: (row["date"], row["metric_id"]))
    lines = [f"# GRC metrics daily snapshot, {day}", "", LABEL, "",
             f"Run {run_id}, as of {as_of.strftime('%Y-%m-%dT%H:%M:%SZ')}.", "",
             "| Metric | Name | Type | Value | Unit | Status | Basis | Reason |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for row in rows:
        definition = by_id[row["metric_id"]]
        basis = (f"{row['numerator']}/{row['denominator']}" if row["denominator"] is not None
                 else fmt(row["count"]) if row["count"] is not None else "none")
        lines.append(f"| {row['metric_id']} | {definition['name']} | {definition['type']} | {fmt(row['value'])} "
                     f"| {definition['unit']} | {word(row['status'])} | {basis} | {row['reason'] or 'none'} |")
    return run_id, rows, alerts, merged, "\n".join(lines) + "\n"


def trend(current, previous):
    if current is None:
        return "no current value"
    if previous is None:
        return "no earlier value"
    change = current - previous
    if abs(change) < 0.005:
        return "flat"
    size = round(abs(change), 2) if isinstance(change, float) else abs(change)
    return f"{'up' if change > 0 else 'down'} {fmt(size)}"


def build_pack(definitions, history, month):
    rows = sorted((row for row in history if row["date"].startswith(month + "-")), key=lambda row: row["date"])
    if not rows:
        raise ValueError("History has no snapshots for that month.")
    lines = [f"# GRC metrics board pack, {month}", "", LABEL, "",
             "| Metric | Name | Type | Current value | Unit | Status | Trend | Daily series |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    reds = []
    for definition in definitions:
        metric_id, name = definition["metric_id"], definition["name"]
        series = [row for row in rows if row["metric_id"] == metric_id]
        if not series:
            lines.append(f"| {metric_id} | {name} | {definition['type']} | none | {definition['unit']} "
                         "| No status | no snapshot this month | none |")
            continue
        current = series[-1]
        earlier = sorted((row for row in history if row["metric_id"] == metric_id
                          and row["date"] < current["date"] and row["value"] is not None),
                         key=lambda row: row["date"])
        daily = "; ".join(f"{row['date']} {fmt(row['value'])} {word(row['status'])}" for row in series)
        change = trend(current["value"], earlier[-1]["value"] if earlier else None)
        lines.append(f"| {metric_id} | {name} | {definition['type']} | {fmt(current['value'])} "
                     f"| {definition['unit']} | {word(current['status'])} | {change} | {daily} |")
        red_days = [row["date"] for row in series if row["status"] == "red"]
        if red_days:
            reds.append(f"- {metric_id} {name}: red on {', '.join(red_days)}.")
    lines += ["", "## Reds this month", "", *(reds or ["- None."]), "", "## Commentary (ISSO)", "",
              "- Biggest change since the last review: to be written by the ISSO.",
              "- Top action needed: to be written by the ISSO."]
    return "\n".join(lines) + "\n"


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON fields are not allowed.")
    return result


def check_path(path, suffix, must_exist=True):
    resolved = path.resolve()
    if "private-evidence" in path.parts or "private-evidence" in resolved.parts:
        raise ValueError("Paths through private-evidence are refused.")
    if suffix and path.suffix.lower() != suffix:
        raise ValueError(f"{path.name} must be a {suffix} file.")
    if must_exist and not resolved.is_file():
        raise ValueError(f"{path.name} must be an existing file.")
    return resolved


def read_json(path):
    with check_path(path, ".json").open(encoding="utf-8") as handle:
        return json.load(handle, object_pairs_hook=unique_fields)


def write_atomic(path, text):
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run", help="Calculate one daily snapshot")
    pack_parser = commands.add_parser("pack", help="Write the monthly board pack")
    for name in ("--definitions", "--history"):
        run_parser.add_argument(name, type=Path, required=True)
        pack_parser.add_argument(name, type=Path, required=True)
    run_parser.add_argument("--sources", type=Path, required=True, help="Synthetic source extracts (JSON)")
    run_parser.add_argument("--out-dir", type=Path, required=True)
    pack_parser.add_argument("--month", required=True, help="Month (YYYY-MM)")
    pack_parser.add_argument("--out", type=Path, required=True, help="Board pack path (.md)")
    args = parser.parse_args(argv)
    try:
        definitions = load_definitions(read_json(args.definitions))
        if args.command == "run":
            as_of, sources = load_run(read_json(args.sources))
            history_path = check_path(args.history, ".json", must_exist=False)
            history = load_history(read_json(args.history)) if history_path.exists() else []
            out_dir = check_path(args.out_dir, None, must_exist=False)
            run_id, rows, alerts, merged, daily = run(definitions, as_of, sources, history)
            day = as_of.date().isoformat()
            out_dir.mkdir(parents=True, exist_ok=True)
            write_atomic(history_path, json.dumps(merged, indent=2) + "\n")
            write_atomic(out_dir / f"alerts-{day}.json", json.dumps(alerts, indent=2) + "\n")
            write_atomic(out_dir / f"daily-{day}.md", daily)
            print(f"{run_id}: {len(rows)} metrics, {len(alerts)} red.")
        else:
            if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", args.month):
                raise ValueError("Month must use YYYY-MM.")
            out = check_path(args.out, ".md", must_exist=False)
            pack = build_pack(definitions, load_history(read_json(args.history)), args.month)
            write_atomic(out, pack)
            print(f"Board pack for {args.month} written.")
    except (OSError, UnicodeError):
        parser.error("Unable to read or write one of the given files.")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
