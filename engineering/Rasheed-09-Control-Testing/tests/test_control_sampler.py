import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import control_sampler as sampler


class ControlTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.fixture = sampler.ROOT / "examples/populations.json"
        self.groups = sampler.load_fixture(self.fixture)
        self.history = self.tmp / "results.jsonl"

    def draw(self, iso, groups=None):
        return sampler.draw(self.groups if groups is None else groups, iso, "2000-03", 7)

    def test_scope_matches_ten_required_rules(self):
        rules = {"8.5": "all", "8.2": "all", "8.15": "five_days", "8.24": "all",
                 "8.9": "five_days", "8.16": "five_days", "8.32": "all", "5.18": "all",
                 "8.13": "all", "5.24": "one"}
        self.assertEqual({k: v["rule"] for k, v in sampler.CONTROLS.items()}, rules)
        for key in rules:
            self.assertTrue(self.draw(key)["source"])
            self.assertRegex(sampler.CONTROLS[key]["asff"], r"^CCF-[A-Z]+-\d+$")

    def test_sample_redraws_five_distinct_days_regardless_of_input_order(self):
        sample = self.draw("8.15")
        self.assertEqual(sample["items"], ["2000-03-" + d for d in ("02", "12", "15", "19", "28")])
        self.assertEqual(sample["population_count"], 10)
        self.groups["8.15"]["items"].reverse()
        self.assertEqual(sample, self.draw("8.15"))
        other = sampler.draw(self.groups, "8.15", "2000-03", 8)
        self.assertEqual(other["population_sha256"], sample["population_sha256"])
        self.assertNotEqual(other["items"], sample["items"])
        self.groups["8.15"]["items"].append(3)
        self.assertNotEqual(sample["population_sha256"], self.draw("8.15")["population_sha256"])

    def test_all_and_one(self):
        self.assertEqual(self.draw("8.5")["items"], ["SYN-CONSOLE-A", "SYN-CONSOLE-B"])
        self.assertEqual(self.draw("5.24")["items"], ["SYN-PLAN-C"])

    def test_unavailable_empty_and_short_never_pass(self):
        cases = [(self.draw("8.16"), "input_unavailable", None, "source_off"),
                 (self.draw("8.16", {}), "input_unavailable", None, "population_not_supplied"),
                 (self.draw("8.13"), "verified_empty", 0, "source_returned_zero"),
                 (self.draw("8.15", {"8.15": {"items": [1, 1, 2]}}),
                  "insufficient_days", 2, "fewer_than_five_distinct_days")]
        for sample, status, size, reason in cases:
            with self.subTest(status=status, reason=reason):
                self.assertEqual((sample["status"], sample["population_count"], sample["reason"]),
                                 (status, size, reason))
                with self.assertRaises(ValueError):
                    sampler.record(sample, self.history, operating="pass", reference="SYN-WP-A")
                sampler.record(sample, self.history)
        history = [json.loads(line) for line in self.history.read_text().splitlines()]
        self.assertEqual(len(history), 4)
        self.assertTrue(all(x["design"] == x["operating"] == "not_tested" for x in history))
        self.assertIsNone(history[0]["population_sha256"])
        self.assertIsNotNone(history[2]["population_sha256"])

    def test_cli_retest_keeps_original_and_distinct_assessments(self):
        args = ["--input", str(self.fixture), "--control", "8.15", "--period", "2000-03", "--seed", "7"]
        out = self.tmp / "sample.json"
        sampler.main(["sample", *args, "--output", str(out)])
        item = json.loads(out.read_text())["items"][0]
        record = ["record", *args, "--history", str(self.history), "--item", item, "--design", "pass"]
        sampler.main([*record, "--operating", "exception", "--reference", "SYN-WP-A"])
        first = self.history.read_bytes()
        sampler.main([*record, "--operating", "pass", "--reference", "SYN-WP-B"])
        self.assertTrue(self.history.read_bytes().startswith(first))
        history = [json.loads(line) for line in self.history.read_text().splitlines()]
        self.assertEqual([r["operating"] for r in history], ["exception", "pass"])
        self.assertEqual([r["reference"] for r in history], ["SYN-WP-A", "SYN-WP-B"])
        self.assertEqual({r["design"] for r in history}, {"pass"})
        self.assertEqual({r["population_sha256"] for r in history}, {self.draw("8.15")["population_sha256"]})

    def test_bad_item_reference_and_partial_history_do_not_append(self):
        s = self.draw("8.5")
        with self.assertRaises(ValueError):
            sampler.record(s, self.history, "SYN-NOT-SAMPLED")
        with self.assertRaises(ValueError):
            sampler.record(s, self.history, s["items"][0], operating="pass")
        self.assertFalse(self.history.exists())
        self.history.write_bytes(b"unfinished")
        with self.assertRaises(ValueError):
            sampler.record(s, self.history, s["items"][0])
        self.assertEqual(self.history.read_bytes(), b"unfinished")

    def test_invalid_populations_fail_closed(self):
        for iso, group in [("8.15", {"items": [32]}), ("8.5", {"items": ["external-id"]}),
                           ("8.5", {"items": ["SYN-A", "SYN-A"]}), ("8.5", None),
                           ("8.5", {"items": [], "unavailable": "no_access"})]:
            with self.subTest(iso=iso, group=group), self.assertRaises(ValueError):
                self.draw(iso, {iso: group})
        with self.assertRaises(ValueError):
            sampler.draw({"8.15": {"items": [30]}}, "8.15", "2000-02", 7)
        bad = self.tmp / "bad.json"
        bad.write_text('{"format":"synthetic-relative-v1","populations":{},"populations":{}}')
        with self.assertRaises(ValueError):
            sampler.load_fixture(bad)

    def test_reject_protected_paths_and_refuse_to_overwrite_a_sample(self):
        with self.assertRaises(ValueError):
            sampler.safe_path(self.tmp / "private-evidence" / "test.json", ".json")
        out = self.tmp / "existing.json"
        out.write_text("{}")
        args = ["sample", "--input", str(self.fixture), "--control", "8.5", "--period", "2000-03",
                "--seed", "7", "--output", str(out)]
        with self.assertRaises(SystemExit) as err, contextlib.redirect_stderr(io.StringIO()):
            sampler.main(args)
        self.assertEqual(err.exception.code, 2)
        self.assertEqual(out.read_text(), "{}")
