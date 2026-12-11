"""Offline checks for the Project 12 metrics tool."""
from contextlib import redirect_stderr, redirect_stdout
import copy
from datetime import datetime, timezone
from io import StringIO
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
import metrics as mt
DEFINITIONS = PROJECT / "metric_definitions.json"
EXAMPLES = PROJECT / "examples"
AS_OF = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class MetricsTests(unittest.TestCase):
    def setUp(self):
        self.raw_definitions = load(DEFINITIONS)
        self.definitions = mt.load_definitions(copy.deepcopy(self.raw_definitions))
        self.by_id = {item["metric_id"]: item for item in self.definitions}
        self.day1 = load(EXAMPLES / "sources-2026-12-01.json")

    def cli(self, *args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                mt.main([str(arg) for arg in args])
                code = 0
            except SystemExit as error:
                code = error.code
        return code, out.getvalue(), err.getvalue()

    def run_days(self, folder, days=(1, 2, 3)):
        history = Path(folder) / "history.json"
        for day in days:
            code, _, err = self.cli("run", "--definitions", DEFINITIONS, "--sources",
                                    EXAMPLES / f"sources-2026-12-0{day}.json", "--history", history,
                                    "--out-dir", folder)
            self.assertEqual(0, code, err)
        return history

    def test_every_threshold_boundary(self):
        cases = {
            "M-01": [(90, "green"), (89.99, "amber"), (75, "amber"), (74.99, "red")],
            "M-02": [(100, "green"), (99.99, "amber"), (80, "amber"), (79.99, "red")],
            "M-03": [(0, "green"), (1, "amber"), (2, "red")],
            "M-04": [(0, "green"), (1, "red")],
            "M-05": [(90, "green"), (89.99, "amber"), (75, "amber"), (74.99, "red")],
            "M-06": [(100, "green"), (99.99, "amber"), (90, "amber"), (89.99, "red")],
            "M-07": [(90, "green"), (91, "amber"), (120, "amber"), (121, "red")],
            "M-08": [(0, "green"), (1, "amber"), (2, "red")],
        }
        for metric_id, pairs in cases.items():
            for value, want in pairs:
                with self.subTest(metric=metric_id, value=value):
                    self.assertEqual(want, mt.status(self.by_id[metric_id], value))
        self.assertIsNone(mt.status(self.by_id["M-01"], None))

    def test_m02_reproduces_the_isse_trace(self):
        _, sources = mt.load_run(self.day1)
        result = mt.m02(sources["evidence"], AS_OF)
        self.assertEqual((5, 6, 83.33), (result["numerator"], result["denominator"], round(result["value"], 2)))
        self.assertEqual("amber", mt.status(self.by_id["M-02"], result["value"]))

    def test_m02_ignores_older_duplicate_future_and_other_rows(self):
        controls = [{"control_id": "E-01", "window_days": 7}]
        raw = [{"control_id": "E-01", "collected_at": value} for value in
               ("2026-11-24T11:59:59Z", "2026-11-24T11:59:59Z", "2026-11-01T00:00:00Z", "2026-12-01T12:00:01Z")]
        raw.append({"control_id": "X-01", "collected_at": "2026-12-01T00:00:00Z"})
        rows = mt.clean_records("evidence collections", raw, unique=False)
        stale = mt.m02({"controls": controls, "collections": rows}, AS_OF)
        self.assertEqual((0, 1), (stale["numerator"], stale["denominator"]))
        boundary = rows + mt.clean_records("evidence collections", [
            {"control_id": "E-01", "collected_at": "2026-11-24T12:00:00Z"}] * 2, unique=False)
        self.assertEqual(100, mt.m02({"controls": controls, "collections": boundary}, AS_OF)["value"])
        empty = mt.m02({"controls": controls, "collections": []}, AS_OF)
        self.assertEqual((0, "red"), (empty["value"], mt.status(self.by_id["M-02"], empty["value"])))

    def test_unavailable_source_has_no_value_and_empty_read_counts(self):
        data = load(EXAMPLES / "sources-2026-12-02.json")
        as_of, sources = mt.load_run(data)
        results = {item["metric_id"]: item for item in mt.calculate(self.definitions, as_of, sources)}
        self.assertEqual((None, None, "source unavailable"),
                         (results["M-07"]["value"], results["M-07"]["status"], results["M-07"]["reason"]))
        self.assertEqual((0, "green"), (results["M-08"]["value"], results["M-08"]["status"]))
        data["sources"]["evidence"] = None
        _, sources = mt.load_run(data)
        results = {item["metric_id"]: item for item in mt.calculate(self.definitions, as_of, sources)}
        self.assertEqual((None, None), (results["M-02"]["value"], results["M-02"]["status"]))

    def test_zero_denominator_and_no_review_give_no_value(self):
        for function, rows in ((mt.m01, [{"control_id": "C-01", "in_scope": False, "status": "PASSED"}]),
                               (mt.m05, []), (mt.m06, []), (mt.m07, [])):
            with self.subTest(function=function.__name__):
                result = function(rows, AS_OF)
                self.assertIsNone(result["value"])
                self.assertTrue(result["reason"])

    def test_m05_denominator_leaves_out_open_findings_not_yet_due(self):
        rows = mt.clean_records("findings", [
            {"finding_id": "F-1", "due_on": "2026-11-10", "remediated_on": "2026-11-10"},
            {"finding_id": "F-2", "due_on": "2026-11-10", "remediated_on": "2026-11-11"},
            {"finding_id": "F-3", "due_on": "2026-11-30", "remediated_on": None},
            {"finding_id": "F-4", "due_on": "2026-12-01", "remediated_on": None},
            {"finding_id": "F-5", "due_on": "2026-12-09", "remediated_on": "2026-11-20"},
        ])
        result = mt.m05(rows, AS_OF)
        self.assertEqual((2, 4, 50), (result["numerator"], result["denominator"], result["value"]))

    def test_forced_kri_breach_alerts_and_turned_red_once(self):
        with TemporaryDirectory() as folder:
            self.run_days(folder)
            day3 = load(Path(folder) / "alerts-2026-12-03.json")
            m03 = next(item for item in day3 if item["metric_id"] == "M-03")
            self.assertEqual({"metric_id": "M-03", "type": "KRI", "value": 2, "status": "red", "owner": "ISSO",
                              "informed": "ISSM", "turned_red": True}, m03)
            day1, day2 = (load(Path(folder) / f"alerts-2026-12-0{n}.json") for n in (1, 2))
            self.assertEqual([("M-04", True)], [(a["metric_id"], a["turned_red"]) for a in day1])
            self.assertEqual([("M-04", False)], [(a["metric_id"], a["turned_red"]) for a in day2])
            self.assertFalse(next(a for a in day3 if a["metric_id"] == "M-04")["turned_red"])

    def test_rerun_keeps_one_snapshot_per_metric_per_day(self):
        with TemporaryDirectory() as folder:
            history = self.run_days(folder, (1, 2, 1, 3, 3))
            rows = load(history)
            self.assertEqual(24, len(rows))
            self.assertEqual(24, len({(row["date"], row["metric_id"]) for row in rows}))
            self.assertEqual(rows, sorted(rows, key=lambda row: (row["date"], row["metric_id"])))
            self.assertEqual({"run-2026-12-01T12-00-00Z"}, {r["run_id"] for r in rows if r["date"] == "2026-12-01"})

    def test_values_match_examples_readme(self):
        with TemporaryDirectory() as folder:
            rows = load(self.run_days(folder))
        got = {(row["date"][-2:], row["metric_id"]): (row["value"], row["status"]) for row in rows}
        self.assertEqual((83.33, "amber"), got["01", "M-02"])
        self.assertEqual((81.82, "amber"), got["03", "M-05"])
        self.assertEqual((None, None), got["02", "M-07"])
        self.assertEqual((92, "amber"), got["03", "M-07"])
        self.assertEqual((0, "green"), got["02", "M-08"])

    def test_board_pack_shows_every_metric(self):
        with TemporaryDirectory() as folder:
            history = self.run_days(folder)
            out = Path(folder) / "pack.md"
            code, _, err = self.cli("pack", "--definitions", DEFINITIONS, "--history", history,
                                    "--month", "2026-12", "--out", out)
            self.assertEqual(0, code, err)
            pack = out.read_text(encoding="utf-8")
        self.assertIn(mt.LABEL, pack)
        for metric_id in mt.METRIC_SOURCES:
            row = next(line for line in pack.splitlines() if line.startswith(f"| {metric_id} |"))
            cells = [cell.strip() for cell in row.strip("|").split("|")]
            self.assertTrue(cells[3] and cells[5] and cells[6], row)
        self.assertIn("| M-03 | High risks past their review date | KRI | 2 | count | Red | up 1 |", pack)
        self.assertIn("| Amber | down 8.18 |", pack)
        trends = {line.split("|")[1].strip(): line.split("|")[7].strip()
                  for line in pack.splitlines() if line.startswith("| M-")}
        self.assertEqual("down 10.00", trends["M-01"])
        self.assertEqual("up 16.67", trends["M-02"])
        self.assertEqual("flat", trends["M-08"])
        self.assertIn("- M-03 High risks past their review date: red on 2026-12-03.", pack)
        self.assertIn("Biggest change since the last review: to be written by the ISSO.", pack)
        self.assertIn("Top action needed: to be written by the ISSO.", pack)
        self.assertEqual("no earlier value", mt.trend(5, None))
        self.assertEqual("flat", mt.trend(80.0, 80.0))

    def test_definition_rejections(self):
        def broken(change):
            data = copy.deepcopy(self.raw_definitions)
            change(data)
            return data
        cases = {
            "missing metric": lambda d: d.pop(),
            "extra metric": lambda d: d.append(dict(d[0])),
            "unknown key": lambda d: d[0].update(color="red"),
            "wrong direction keys": lambda d: d[0].update(green_at_most=d[0].pop("green_at_least")),
            "amber on wrong side": lambda d: d[0].update(amber_at_least=95),
            "wrong source": lambda d: d[0].update(source="risks"),
        }
        for name, change in cases.items():
            with self.subTest(case=name), self.assertRaises(ValueError):
                mt.load_definitions(broken(change))

    def test_changed_threshold_changes_status(self):
        data = copy.deepcopy(self.raw_definitions)
        data[1]["amber_at_least"] = 85
        changed = {item["metric_id"]: item for item in mt.load_definitions(data)}
        self.assertEqual("amber", mt.status(self.by_id["M-02"], 83.33))
        self.assertEqual("red", mt.status(changed["M-02"], 83.33))

    def test_input_rejections(self):
        def broken(change):
            data = copy.deepcopy(self.day1)
            change(data["sources"])
            return data
        cases = {
            "unknown field": lambda s: s["risks"][0].update(owner_name="R"),
            "email in ID": lambda s: s["vendors"][0].update(vendor_id="V@01"),
            "missing source": lambda s: s.pop("vendors"),
            "future completion": lambda s: s["access_reviews"][0].update(completed_on="2026-12-02"),
            "attested over required": lambda s: s["attestations"][0].update(attested=7),
            "bad status": lambda s: s["controls"][0].update(status="passed"),
        }
        for name, change in cases.items():
            with self.subTest(case=name), self.assertRaises(ValueError):
                mt.load_run(broken(change))

    def test_cli_path_and_json_rejections(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)
            dup = base / "dup.json"
            dup.write_text('{"as_of": "2026-12-01T12:00:00Z", "as_of": "x", "sources": {}}', encoding="utf-8")
            private = base / "private-evidence"
            private.mkdir()
            hidden = private / "sources.json"
            hidden.write_text(json.dumps(self.day1), encoding="utf-8")
            link = base / "link"
            link.symlink_to(private)
            text = base / "sources.txt"
            text.write_text(json.dumps(self.day1), encoding="utf-8")
            for name, path, message in (("duplicate keys", dup, "Duplicate JSON fields"),
                                        ("private evidence", hidden, "private-evidence"),
                                        ("symlink to private evidence", link / "sources.json", "private-evidence"),
                                        ("not json", text, "must be a .json file"),
                                        ("missing", base / "none.json", "existing file")):
                with self.subTest(case=name):
                    code, _, err = self.cli("run", "--definitions", DEFINITIONS, "--sources", path,
                                            "--history", base / "h.json", "--out-dir", base / "out")
                    self.assertEqual(2, code)
                    self.assertIn(message, err)
            self.assertEqual(sorted(["dup.json", "link", "private-evidence", "sources.txt"]),
                             sorted(os.listdir(base)))

    def test_outputs_hold_no_identifiers_and_stay_in_given_paths(self):
        with TemporaryDirectory() as folder, TemporaryDirectory() as other:
            history = Path(other) / "history.json"
            out_dir = Path(folder) / "out"
            for day in (1, 2, 3):
                code, _, err = self.cli("run", "--definitions", DEFINITIONS, "--sources",
                                        EXAMPLES / f"sources-2026-12-0{day}.json", "--history", history,
                                        "--out-dir", out_dir)
                self.assertEqual(0, code, err)
            pack = Path(folder) / "pack.md"
            self.cli("pack", "--definitions", DEFINITIONS, "--history", history, "--month", "2026-12", "--out", pack)
            self.assertEqual(["out", "pack.md"], sorted(os.listdir(folder)))
            self.assertEqual(["history.json"], os.listdir(other))
            names = sorted(os.listdir(out_dir))
            self.assertEqual([f"{kind}-2026-12-0{n}.{ext}" for kind, ext in (("alerts", "json"), ("daily", "md"))
                              for n in (1, 2, 3)], names)
            texts = [history.read_text(encoding="utf-8"), pack.read_text(encoding="utf-8")]
            texts += [(out_dir / name).read_text(encoding="utf-8") for name in names]
        for text in texts:
            self.assertNotIn("@", text)
            self.assertNotIn("arn:", text)
            self.assertIsNone(re.search(r"[0-9]{12}", text))
        self.assertTrue(all(mt.LABEL in text for text in texts[1:2] + texts[5:]))


if __name__ == "__main__":
    unittest.main()
