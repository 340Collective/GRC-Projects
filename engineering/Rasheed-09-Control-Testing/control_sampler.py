"""Offline control testing for synthetic inputs. Python standard library only."""

import argparse
import csv
import hashlib
import json
import re
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
with (ROOT / "controls.csv").open(encoding="utf-8", newline="") as stream:
    CONTROLS = {row["iso"]: row for row in csv.DictReader(stream)}
OUTCOMES = ("not_tested", "pass", "exception")
REASONS = ("source_off", "source_not_built", "no_access", "not_received")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def safe_path(name, suffix):
    path = Path(name).absolute()
    check(path.suffix == suffix and not any(
        s in {"..", ".git", ".aws", ".ssh", "private-evidence"} or s.startswith(".env")
        for s in path.parts), "Invalid file path or extension.")
    check(not any(p.is_symlink() for p in (path, *path.parents)), "Use paths without symlinks.")
    resolved = path.resolve()
    check(any(resolved.is_relative_to(r) for r in (ROOT, Path(tempfile.gettempdir()).resolve())),
          "Use the project directory or the system temporary directory.")
    return resolved


def unique_keys(pairs):
    fields = dict(pairs)
    check(len(fields) == len(pairs), "Duplicate JSON key.")
    return fields


def load_fixture(name):
    with safe_path(name, ".json").open("rb") as src:
        raw = src.read(1_000_001)
    check(len(raw) <= 1_000_000, "Fixture too large.")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
    check(isinstance(data, dict) and data.keys() == {"format", "populations"}
          and data["format"] == "synthetic-relative-v1", "Expected a synthetic fixture.")
    groups = data["populations"]
    check(isinstance(groups, dict) and groups.keys() <= CONTROLS.keys(), "Unknown control in fixture.")
    return groups


def digest(values):
    return hashlib.sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()


def synthetic_id(value):
    return (isinstance(value, str) and re.fullmatch(r"SYN-[A-Z][A-Z0-9-]{0,36}", value)
            and not re.search(r"\d{12}", value))


def draw(groups, iso, period, seed):
    check(iso in CONTROLS, "Unknown control.")
    check(type(seed) is int and 0 <= seed <= 2**31 - 1, "Seed must be a non-negative 31-bit integer.")
    check(isinstance(period, str) and re.fullmatch(r"\d{4}-\d{2}", period), "Use a YYYY-MM period.")
    month = date.fromisoformat(period + "-01")
    row = CONTROLS[iso]
    sample = {"mode": "synthetic", "iso": iso, "asff": row["asff"], "source": row["source"],
              "rule": row["rule"], "period": period, "seed": seed, "population_count": None,
              "population_sha256": None, "items": [], "reason": None}
    group = groups.get(iso)
    if iso not in groups:
        return dict(sample, status="input_unavailable", reason="population_not_supplied")
    check(isinstance(group, dict), "Expected a population object.")
    if group.keys() == {"unavailable"}:
        check(group["unavailable"] in REASONS, "Unknown reason for unavailable input.")
        return dict(sample, status="input_unavailable", reason=group["unavailable"])
    check(group.keys() == {"items"} and isinstance(group["items"], list), "Expected items or unavailable.")
    raw = group["items"]
    if row["rule"] == "five_days":
        check(all(type(day) is int and 1 <= day <= 31 for day in raw), "Use day numbers in this period.")
        items = sorted({month.replace(day=day).isoformat() for day in raw})
    else:
        check(all(synthetic_id(v) for v in raw), "Use synthetic item IDs.")
        check(len(raw) == len(set(raw)), "Duplicate record ID.")
        items = sorted(raw)
    sample.update(population_count=len(items), population_sha256=digest([iso, period, items]))
    if not items:
        return dict(sample, status="verified_empty", reason="source_returned_zero")
    count = {"all": len(items), "one": 1, "five_days": 5}[row["rule"]]
    ranked = sorted(items, key=lambda v: (digest([seed, iso, period, v]), v))
    sample["items"] = sorted(ranked[:count])
    if len(items) < count:
        return dict(sample, status="insufficient_days", reason="fewer_than_five_distinct_days")
    return dict(sample, status="sampled")


def record(sample, history, item=None, design="not_tested", operating="not_tested", reference=None):
    check(design in OUTCOMES and operating in OUTCOMES, "Unknown result.")
    if sample["status"] == "sampled":
        check(item in sample["items"], "Record only a selected sample item.")
    else:
        check(item is None and design == operating == "not_tested" and reference is None,
              "An unavailable, empty or short population cannot produce a result.")
    if reference is not None or (design, operating) != ("not_tested", "not_tested"):
        check(synthetic_id(reference), "An assessed result needs a synthetic workpaper reference.")
    entry = dict(sample, item=item, design=design, operating=operating, reference=reference,
                 recorded_at=datetime.now(timezone.utc).isoformat())
    line = (json.dumps(entry, separators=(",", ":")) + "\n").encode()
    with safe_path(history, ".jsonl").open("a+b") as log:
        if log.tell():
            log.seek(-1, 2)
            check(log.read(1) == b"\n", "Incomplete last history entry; use a fresh history.")
        log.write(line)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("sample", "record"):
        sub = actions.add_parser(action)
        sub.add_argument("--input", required=True)
        sub.add_argument("--control", required=True, choices=CONTROLS)
        sub.add_argument("--period", required=True)
        sub.add_argument("--seed", required=True, type=int)
        if action == "sample":
            sub.add_argument("--output", required=True)
        else:
            sub.add_argument("--history", required=True)
            sub.add_argument("--item")
            sub.add_argument("--design", choices=OUTCOMES, default="not_tested")
            sub.add_argument("--operating", choices=OUTCOMES, default="not_tested")
            sub.add_argument("--reference")
    args = parser.parse_args(argv)
    try:
        result = draw(load_fixture(args.input), args.control, args.period, args.seed)
        if args.action == "sample":
            with safe_path(args.output, ".json").open("x", encoding="utf-8") as out:
                out.write(json.dumps(result, indent=2) + "\n")
        else:
            record(result, args.history, args.item, args.design, args.operating, args.reference)
    except FileExistsError:
        parser.exit(2, "Sample file already exists; choose a fresh output name.\n")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Control test could not be recorded: {exc}\n")


if __name__ == "__main__":
    main()
