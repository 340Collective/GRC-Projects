"""Offline checks for the project 04 gap scoring run."""

from contextlib import redirect_stderr, redirect_stdout
import copy
import csv
from datetime import date
from io import StringIO
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

import gap_scorer as gs

RUN_DATE = date(2026, 12, 11)
EXAMPLES = PROJECT / "examples"
MATRIX = EXAMPLES / "synthetic-control-matrix.csv"
POSTURE = EXAMPLES / "synthetic-posture.json"
ANSWERS = EXAMPLES / "synthetic-answers.json"
AID = "synthetic-2026-12"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class GapScorerTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.library = gs.load_library(MATRIX)
        self.posture = copy.deepcopy(load(POSTURE))
        self.answers = copy.deepcopy(load(ANSWERS)["answers"])

    def score(self, posture=None, answers="default", overrides=None):
        answers = self.answers if answers == "default" else answers
        report = gs.run(self.library, self.posture if posture is None else posture,
                        answers, RUN_DATE, AID, overrides)
        return {control["control_id"]: control for control in report["controls"]}, report

    def results(self, control):
        return {item["id"]: item["result"] for item in control["inputs"]}

    def write_csv(self, rows, header=gs.COLUMNS):
        path = self.root / "matrix.csv"
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(rows)
        return path

    def matrix_rows(self):
        with open(MATRIX, newline="", encoding="utf-8") as handle:
            return list(csv.reader(handle))[1:]

    def call_main(self, *extra, matrix=MATRIX, out=None):
        out = out or self.root / "report.json"
        argv = ["--matrix", str(matrix), "--posture", str(POSTURE), "--answers", str(ANSWERS),
                "--run-date", "2026-12-11", "--assessment-id", AID, "--out", str(out), *extra]
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = gs.main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_example_run_scores_every_control(self):
        controls, report = self.score()
        self.assertEqual(18, len(controls))
        self.assertEqual((18, 36, 50.0),
                         (report["total_points"], report["max_points"], report["score_percent"]))
        for control in controls.values():
            with self.subTest(control=control["control_id"]):
                self.assertEqual(control["matrix_status"], control["status"])
                self.assertTrue(control["inputs"])
                self.assertTrue(all(item["id"] for item in control["inputs"]))

    def test_all_inputs_pass_is_met(self):
        control = self.score()[0]["8.15"]
        self.assertEqual(("Met", "met", 2), (control["status"], control["label"], control["points"]))
        self.assertEqual({"TRAIL-MULTI-REGION": "pass", "TRAIL-LOG-VALIDATION": "pass"},
                         self.results(control))

    def test_mixed_inputs_are_partial(self):
        control = self.score()[0]["8.13"]
        self.assertEqual("Partial", control["status"])
        self.assertEqual({"BACKUP-PLAN": "pass", "RESTORE-TEST": "fail"}, self.results(control))

    def test_no_input_passes_is_gap(self):
        for bucket in self.posture["s3_buckets"]:
            bucket["encryption"] = ""
        for key in self.posture["kms_keys"]:
            if key["manager"] == "CUSTOMER":
                key["rotation_enabled"] = False
        control = self.score()[0]["8.24"]
        self.assertEqual(("Not Met", "gap", 0), (control["status"], control["label"], control["points"]))
        self.assertEqual({"S3-ENCRYPTED": "fail", "KMS-ROTATION": "fail"}, self.results(control))

    def test_missing_evidence_is_unavailable_not_pass(self):
        controls = self.score()[0]
        for control_id, input_id in (("8.8", "SH-INSPECTOR-LAMBDA"), ("8.16", "SH-FINDINGS-ROUTED")):
            with self.subTest(control=control_id):
                self.assertEqual("Not Met", controls[control_id]["status"])
                self.assertEqual({input_id: "unavailable"}, self.results(controls[control_id]))
        self.assertEqual("Partial", controls["5.15"]["status"])
        self.assertEqual("unavailable", self.results(controls["5.15"])["AA-EXTERNAL"])

        self.posture["securityhub"] = {"enabled": True, "results": {
            "SH-INSPECTOR-LAMBDA": "PASSED", "SH-FINDINGS-ROUTED": "PASSED"}}
        controls = self.score()[0]
        self.assertEqual(("Met", "Met"), (controls["8.8"]["status"], controls["8.16"]["status"]))

        self.posture["securityhub"]["enabled"] = False
        self.assertEqual("unavailable", self.results(self.score()[0]["8.8"])["SH-INSPECTOR-LAMBDA"])

    def test_process_only_control(self):
        control = self.score()[0]["5.24"]
        self.assertEqual("Not Met", control["status"])
        self.assertEqual("no named evidence", control["inputs"][0]["detail"])

        self.answers["Q-5.24"]["evidence"] = "synthetic: IR plan in restricted storage"
        self.assertEqual("Met", self.score()[0]["5.24"]["status"])
        self.answers["Q-5.24"]["answer"] = "Partly"
        self.assertEqual("Partial", self.score()[0]["5.24"]["status"])

        for bad in ({"checked_on": "11 Dec 2026"}, {"answer": "Maybe"}):
            with self.subTest(bad=bad):
                answers = copy.deepcopy(self.answers)
                answers["Q-5.24"].update(bad)
                self.assertEqual("unreadable", self.results(self.score(answers=answers)[0]["5.24"])["Q-5.24"])

        controls = self.score(answers=None)[0]
        for control in controls.values():
            for item in control["inputs"]:
                if item["id"].startswith("Q-"):
                    with self.subTest(item=item["id"]):
                        self.assertEqual("unavailable", item["result"])

    def test_unreadable_source_does_not_stop_the_run(self):
        self.posture["cloudtrail"] = "not a list"
        controls = self.score()[0]
        self.assertEqual(18, len(controls))
        self.assertEqual("Not Met", controls["8.15"]["status"])
        self.assertEqual({"unreadable"}, set(self.results(controls["8.15"]).values()))

        self.posture["cloudtrail"] = [{"is_multi_region": "yes"}]
        self.assertEqual("unreadable", self.results(self.score()[0]["8.15"])["TRAIL-MULTI-REGION"])

    def test_crosswalk_and_text_ids(self):
        controls = self.score()[0]
        self.assertEqual({"soc2_ids": ["CC6.1", "CC6.6"], "nist_csf_ids": ["PR.AA-05"],
                          "asff_ids": ["CCF-IAC-01"]}, controls["5.15"]["crosswalk"])
        self.assertIn("8.2", controls)
        self.assertIn("8.20", controls)
        self.assertNotEqual(controls["8.2"]["inputs"], controls["8.20"]["inputs"])

    def test_repeat_run_appends_history(self):
        history = self.root / "history.jsonl"
        self.assertEqual(0, self.call_main("--history", str(history))[0])
        first = history.read_bytes()
        self.assertEqual(0, self.call_main("--history", str(history))[0])
        lines = history.read_bytes().splitlines(keepends=True)
        self.assertEqual(36, len(lines))
        self.assertEqual(first, b"".join(lines[:18]))
        entries = [json.loads(line) for line in lines]
        self.assertEqual({1, 2}, {entry["run"] for entry in entries})
        self.assertEqual("2026-12-11#5.15", entries[0]["key"])

    def test_library_rules(self):
        rows = self.matrix_rows()
        duplicate = rows[:17] + [rows[0]]
        bad_type = copy.deepcopy(rows)
        bad_type[0][2] = "Manual"
        cases = {
            "17 rows": (rows[:17], gs.COLUMNS),
            "duplicate ID": (duplicate, gs.COLUMNS),
            "bad Type": (bad_type, gs.COLUMNS),
            "wrong header": (rows, gs.COLUMNS[:-1] + ["Action"]),
        }
        for name, (case_rows, header) in cases.items():
            with self.subTest(case=name):
                path = self.write_csv(case_rows, header)
                with self.assertRaises(ValueError):
                    gs.load_library(path)
                code, _, stderr = self.call_main(matrix=path)
                self.assertEqual(2, code)
                self.assertIn(f"gap_scorer: {AID}:", stderr)

    def test_overrides(self):
        overrides = {"8.5": {"status": "Partial", "reason": "synthetic: MFA enrolled after the run"}}
        controls, report = self.score(overrides=overrides)
        self.assertEqual(("Partial", 1, "Not Met"), (controls["8.5"]["status"],
                                                    controls["8.5"]["points"],
                                                    controls["8.5"]["computed_status"]))
        self.assertEqual(19, report["total_points"])
        self.assertEqual([{"control_id": "8.5", "computed_status": "Not Met", "status": "Partial",
                           "reason": "synthetic: MFA enrolled after the run"}], report["overrides"])

        path = self.root / "overrides.json"
        path.write_text(json.dumps({"8.5": {"status": "Met", "reason": " "}}), encoding="utf-8")
        code, _, stderr = self.call_main("--overrides", str(path))
        self.assertEqual(2, code)
        self.assertIn("reason", stderr)

    def test_unknown_input_is_unavailable(self):
        self.library[0]["inputs"].append("NO-SUCH-CHECK")
        control = self.score()[0]["5.15"]
        self.assertEqual("unavailable", self.results(control)["NO-SUCH-CHECK"])
        self.assertEqual("no check for this input", control["inputs"][-1]["detail"])

    def test_thresholds(self):
        self.posture["credential_report"][0]["access_key_1_last_rotated"] = "2026-09-01"
        self.assertEqual("fail", self.results(self.score()[0]["5.17"])["CR-KEY-AGE"])

        rules = {
            "port range covers 22": {"protocol": "tcp", "from_port": 0, "to_port": 1024, "cidr": "0.0.0.0/0"},
            "all protocols": {"protocol": "-1", "cidr": "0.0.0.0/0"},
            "ipv6 on 3389": {"protocol": "tcp", "from_port": 3389, "to_port": 3389, "cidr": "::/0"},
        }
        for name, rule in rules.items():
            with self.subTest(rule=name):
                posture = copy.deepcopy(self.posture)
                posture["security_groups"][0]["ingress"].append(rule)
                self.assertEqual("fail", self.results(self.score(posture)[0]["8.20"])["SG-NO-ADMIN-OPEN"])

    def test_safety(self):
        source = (PROJECT / "gap_scorer.py").read_text(encoding="utf-8")
        for word in ("socket", "urllib", "http.client", "boto", "subprocess"):
            with self.subTest(word=word):
                self.assertNotIn(word, source)
        for path in EXAMPLES.iterdir():
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertTrue(all(addr.endswith("@example.com") for addr in EMAIL.findall(text)))
                self.assertIsNone(re.search(r"(?<!\d)\d{12}(?!\d)", text))
                self.assertNotIn("arn" + ":aws", text)
        out = self.root / "report.json"
        self.assertEqual(0, self.call_main(out=out)[0])
        self.assertEqual(gs.SYNTHETIC_NOTICE, load(out)["synthetic_notice"])


if __name__ == "__main__":
    unittest.main()
