"""Offline checks for the project 09 control sampler and result recorder."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from io import StringIO
import csv
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

import control_sampler as cs

LIBRARY = PROJECT / "test_library.json"
EXAMPLES = PROJECT / "examples"
REQUIREMENTS = PROJECT.parents[1] / "non-engineering" / "Jason-09-Control-Testing" / "REQUIREMENTS.md"
START = date(2026, 11, 1)
END = date(2026, 11, 30)
SEED = 20261211
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TWELVE_DIGITS = re.compile(r"(?<![0-9])[0-9]{12}(?![0-9])")


def population(name):
    return EXAMPLES / f"population-{name}.json"


def section_3_rows():
    """Return (iso, control) pairs from the requirements section 3 table."""
    rows = []
    in_section = False
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            in_section = line.startswith("## 3.")
            continue
        if in_section and re.match(r"^\| \d+ \|", line):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            rows.append((cells[1], cells[2]))
    return rows


class ControlSamplerTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.register = self.root / "register.csv"

    def draw_sample(self, control, name, out="sample.json", seed=SEED, path=None):
        out_path = self.root / out
        cs.sample(LIBRARY, control, path or population(name), START, END,
                  "run-test", seed, out_path)
        return out_path, json.loads(out_path.read_text(encoding="utf-8"))

    def write_population(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_library_matches_section_3(self):
        library = json.loads(LIBRARY.read_text(encoding="utf-8"))
        controls = library["controls"]
        self.assertEqual(10, len(controls))
        self.assertEqual(section_3_rows(), [(c["iso"], c["control"]) for c in controls])
        self.assertEqual([f"CT-{n:02d}" for n in range(1, 11)],
                         [c["control_id"] for c in controls])
        for control in controls:
            self.assertRegex(control["asff_control_id"], r"^CCF-[A-Z]{3}-\d{2}$")
            self.assertIn(control["method"], ("inquiry", "inspection", "re-performance"))
            self.assertEqual(["design", "operating"], control["test_types"])
            self.assertTrue(2 <= len(control["steps"]) <= 4, control["control_id"])

    def test_same_seed_gives_same_sample_and_redraw_reproduces(self):
        first_path, first = self.draw_sample("CT-03", "ct03-trail-days", out="a.json")
        _, second = self.draw_sample("CT-03", "ct03-trail-days", out="b.json")
        self.assertEqual(first["items"], second["items"])
        self.assertEqual(first["population_sha256"], second["population_sha256"])
        self.assertEqual([], cs.redraw(LIBRARY, first_path, population("ct03-trail-days")))
        out = StringIO()
        with redirect_stdout(out):
            code = cs.main(["redraw", "--library", str(LIBRARY), "--sample", str(first_path),
                            "--population", str(population("ct03-trail-days"))])
        self.assertEqual(0, code)
        self.assertEqual("reproduced", out.getvalue().strip())

    def test_changed_population_makes_redraw_fail(self):
        sample_path, _ = self.draw_sample("CT-03", "ct03-trail-days")
        data = json.loads(population("ct03-trail-days").read_text(encoding="utf-8"))
        data["items"][0]["logging"] = False
        changed = self.write_population("changed.json", data)
        self.assertIn("population_sha256", cs.redraw(LIBRARY, sample_path, changed))
        err = StringIO()
        with redirect_stderr(err):
            code = cs.main(["redraw", "--library", str(LIBRARY), "--sample", str(sample_path),
                            "--population", str(changed)])
        self.assertEqual(1, code)
        self.assertIn("population_sha256", err.getvalue())

    def test_ct03_takes_five_distinct_days_in_period(self):
        _, result = self.draw_sample("CT-03", "ct03-trail-days")
        days = [item["date"] for item in result["items"]]
        self.assertEqual(5, len(set(days)))
        self.assertEqual(5, len(days))
        for day in days:
            self.assertTrue(START <= date.fromisoformat(day) <= END)
        self.assertEqual(30, result["population_count"])
        self.assertEqual("sampled", result["outcome"])

    def test_ct01_takes_all_users_and_ct10_takes_one_record(self):
        _, users = self.draw_sample("CT-01", "ct01-console-users", out="ct01.json")
        self.assertEqual([f"user-{n:03d}" for n in range(1, 7)],
                         [item["id"] for item in users["items"]])
        _, records = self.draw_sample("CT-10", "ct10-ir-records", out="ct10.json")
        self.assertEqual(1, len(records["items"]))
        self.assertEqual(3, records["population_count"])

    def test_short_population_takes_every_eligible_day(self):
        data = json.loads(population("ct03-trail-days").read_text(encoding="utf-8"))
        data["items"] = data["items"][:3]
        short = self.write_population("short.json", data)
        _, result = self.draw_sample("CT-03", None, path=short)
        self.assertEqual(3, result["population_count"])
        self.assertEqual([item["id"] for item in data["items"]],
                         [item["id"] for item in result["items"]])

    def test_items_outside_period_are_not_eligible(self):
        data = json.loads(population("ct03-trail-days").read_text(encoding="utf-8"))
        data["items"].append({"id": "trail-day-2026-12-01", "date": "2026-12-01",
                              "logging": True, "log_file_validation": True})
        wider = self.write_population("wider.json", data)
        _, result = self.draw_sample("CT-03", None, path=wider)
        self.assertEqual(30, result["population_count"])

    def test_missing_or_unavailable_population_is_input_unavailable(self):
        _, missing = self.draw_sample("CT-05", None, out="missing.json",
                                      path=self.root / "no-such-file.json")
        self.assertEqual("input_unavailable", missing["outcome"])
        self.assertEqual("population file not found", missing["reason"])
        self.assertEqual([], missing["items"])
        _, off = self.draw_sample("CT-06", "ct06-security-hub", out="off.json")
        self.assertEqual("input_unavailable", off["outcome"])
        self.assertEqual("Security Hub is not enabled in this period", off["reason"])
        self.assertIn("Security Hub", off["source"])

    def test_empty_population_is_verified_empty(self):
        _, result = self.draw_sample("CT-09", "ct09-backup-jobs")
        self.assertEqual("verified_empty", result["outcome"])
        self.assertEqual(0, result["population_count"])
        self.assertEqual([], result["items"])

    def test_record_refuses_pass_on_unavailable_or_empty(self):
        for name, control, outcome in (("ct06-security-hub", "CT-06", "input_unavailable"),
                                       ("ct09-backup-jobs", "CT-09", "verified_empty")):
            sample_path, _ = self.draw_sample(control, name, out=f"{control}.json")
            with self.assertRaises(cs.RuleError):
                cs.record(self.register, sample_path, "none", "operating", "pass",
                          "ref-1", "Internal Auditor", END)
            row = cs.record(self.register, sample_path, "none", "operating", outcome,
                            "ref-1", "Internal Auditor", END)
            self.assertEqual(outcome, row["result"])

    def test_record_refuses_item_not_in_sample(self):
        sample_path, result = self.draw_sample("CT-10", "ct10-ir-records")
        chosen = result["items"][0]["id"]
        other = next(n for n in ("ir-rec-01", "ir-rec-02", "ir-rec-03") if n != chosen)
        with self.assertRaises(cs.RuleError):
            cs.record(self.register, sample_path, other, "design", "pass",
                      "ref-1", "Internal Auditor", END)
        with self.assertRaises(cs.RuleError):
            cs.record(self.register, sample_path, chosen, "design", "input_unavailable",
                      "ref-1", "Internal Auditor", END)

    def test_retest_appends_version_two_and_keeps_version_one(self):
        sample_path, result = self.draw_sample("CT-10", "ct10-ir-records")
        item = result["items"][0]["id"]
        cs.record(self.register, sample_path, item, "operating", "exception",
                  "ref-1", "Internal Auditor", END)
        before = self.register.read_bytes()
        row = cs.record(self.register, sample_path, item, "operating", "pass",
                        "ref-2", "Internal Auditor", END, "retest after fix")
        self.assertEqual("2", row["version"])
        after = self.register.read_bytes()
        self.assertTrue(after.startswith(before))
        rows = cs.history(self.register, "CT-10")
        self.assertEqual(["1", "2"], [r["version"] for r in rows])
        self.assertEqual(["exception", "pass"], [r["result"] for r in rows])

    def test_record_refuses_register_with_other_header(self):
        self.register.write_text("a,b,c\n", encoding="utf-8")
        sample_path, result = self.draw_sample("CT-10", "ct10-ir-records")
        with self.assertRaises(cs.RuleError):
            cs.record(self.register, sample_path, result["items"][0]["id"], "design",
                      "pass", "ref-1", "Internal Auditor", END)

    def test_out_is_never_overwritten(self):
        sample_path, _ = self.draw_sample("CT-03", "ct03-trail-days")
        before = sample_path.read_bytes()
        with self.assertRaises(cs.RuleError):
            self.draw_sample("CT-03", "ct03-trail-days", seed=1)
        self.assertEqual(before, sample_path.read_bytes())

    def test_seed_is_recorded_when_not_given(self):
        out = self.root / "random-seed.json"
        result = cs.sample(LIBRARY, "CT-03", population("ct03-trail-days"), START, END,
                           "run-test", None, out)
        self.assertIsInstance(result["seed"], int)
        self.assertEqual([], cs.redraw(LIBRARY, out, population("ct03-trail-days")))

    def test_ct03_end_to_end(self):
        sample_path = self.root / "ct03.json"
        argv = ["sample", "--library", str(LIBRARY), "--control", "CT-03",
                "--population", str(population("ct03-trail-days")),
                "--period-start", "2026-11-01", "--period-end", "2026-11-30",
                "--run-id", "run-e2e", "--seed", str(SEED), "--out", str(sample_path)]
        with redirect_stdout(StringIO()):
            self.assertEqual(0, cs.main(argv))
        stored = json.loads(sample_path.read_text(encoding="utf-8"))
        for item in stored["items"]:
            result = "pass" if item["log_file_validation"] else "exception"
            for test_type in ("design", "operating"):
                with redirect_stdout(StringIO()):
                    code = cs.main(["record", "--register", str(self.register),
                                    "--sample", str(sample_path), "--item", item["id"],
                                    "--test-type", test_type, "--result", result,
                                    "--evidence-ref", f"wp-ct03-{item['date']}",
                                    "--tested-by", "Internal Auditor",
                                    "--tested-at", "2026-12-11"])
                self.assertEqual(0, code)
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(0, cs.main(["history", "--register", str(self.register),
                                         "--control", "CT-03"]))
        self.assertEqual(10, len(out.getvalue().splitlines()))
        with open(self.register, newline="", encoding="utf-8") as handle:
            rows = list(csv.reader(handle))
        self.assertEqual(cs.REGISTER_HEADER, rows[0])
        self.assertTrue(all(row[10] == str(SEED) for row in rows[1:]))
        with redirect_stdout(StringIO()):
            self.assertEqual(0, cs.main(["redraw", "--library", str(LIBRARY),
                                         "--sample", str(sample_path), "--population",
                                         str(population("ct03-trail-days"))]))

    def test_examples_and_library_hold_no_identifiers(self):
        paths = [LIBRARY] + [p for p in EXAMPLES.rglob("*") if p.is_file()]
        for path in paths:
            text = path.read_text(encoding="utf-8")
            for address in EMAIL.findall(text):
                self.assertTrue(address.endswith("@example.com"), f"{path.name} has {address}")
            self.assertIsNone(TWELVE_DIGITS.search(text), path.name)
            self.assertNotIn("arn:aws", text, path.name)
            self.assertNotIn("AKIA", text, path.name)

    def test_outputs_go_only_to_given_paths(self):
        sample_path, result = self.draw_sample("CT-10", "ct10-ir-records")
        cs.record(self.register, sample_path, result["items"][0]["id"], "design", "pass",
                  "ref-1", "Internal Auditor", END)
        cs.history(self.register, "CT-10")
        written = sorted(p.relative_to(self.root).as_posix()
                         for p in self.root.rglob("*") if p.is_file())
        self.assertEqual(["register.csv", "sample.json"], written)


if __name__ == "__main__":
    unittest.main()
