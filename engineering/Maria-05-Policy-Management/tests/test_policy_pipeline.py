"""Offline checks for the project 05 policy checker and attestation register."""
from datetime import date
from contextlib import redirect_stderr
from io import StringIO
import csv
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

import policy_pipeline as pp

AS_OF = date(2026, 11, 27)
EXAMPLES = PROJECT / "examples"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def approved_text():
    return (EXAMPLES / "synthetic-policy-approved.md").read_text(encoding="utf-8")


def with_version(text, version):
    """Return the approved example at another version, with a matching change-log row."""
    text = text.replace("version: 1.0", f"version: {version}")
    return text + f"| {version} | 2026-11-27 | Example owner | Synthetic change |\n"


class PolicyPipelineTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.library = self.root / "library"
        self.register = self.root / "register.csv"
        self.roster = EXAMPLES / "synthetic-roster.txt"

    def write_policy(self, name, text):
        path = self.root / "incoming" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def publish_approved(self, text=None, published_on=AS_OF):
        path = self.write_policy("POL-03-1.0.md", text or approved_text())
        return pp.publish(path, self.library, published_on)

    def read_rows(self):
        with open(self.register, newline="", encoding="utf-8") as handle:
            return list(csv.reader(handle))

    def test_t1_missing_owner_fails_and_names_owner(self):
        path = EXAMPLES / "synthetic-policy-missing-owner.md"
        errors = pp.check_policy(path, AS_OF)
        self.assertTrue(any("owner" in error for error in errors), errors)
        err = StringIO()
        with redirect_stderr(err):
            code = pp.main(["check", str(path), "--as-of", "2026-11-27"])
        self.assertEqual(1, code)
        self.assertIn("owner", err.getvalue())

    def test_fixtures_pass_or_fail_as_expected(self):
        self.assertEqual([], pp.check_policy(EXAMPLES / "synthetic-policy-approved.md", AS_OF))
        self.assertEqual([], pp.check_policy(EXAMPLES / "synthetic-policy-draft.md", AS_OF))
        self.assertTrue(pp.check_policy(EXAMPLES / "synthetic-policy-past-review.md", AS_OF))

    def test_missing_front_matter_raises_value_error(self):
        with self.assertRaises(ValueError):
            pp.parse_policy("# No front matter here\n")

    def test_t2_publish_keeps_old_version_and_refuses_repeat_or_lower(self):
        self.publish_approved(with_version(approved_text(), "1.0"))
        old_bytes = (self.library / "policies" / "POL-03" / "1.0" / "policy.md").read_bytes()
        self.publish_approved(with_version(approved_text(), "1.1"))

        self.assertEqual(old_bytes, (self.library / "policies" / "POL-03" / "1.0"
                                     / "policy.md").read_bytes())
        self.assertTrue((self.library / "policies" / "POL-03" / "1.1" / "policy.md").is_file())
        self.assertEqual("1.1", pp.latest_version(self.library, "POL-03"))
        with self.assertRaises(pp.RuleError):
            self.publish_approved(with_version(approved_text(), "1.1"))
        with self.assertRaises(pp.RuleError):
            self.publish_approved(with_version(approved_text(), "0.9"))

    def test_t2_draft_cannot_be_published(self):
        path = EXAMPLES / "synthetic-policy-draft.md"
        with self.assertRaisesRegex(pp.RuleError, "draft"):
            pp.publish(path, self.library, AS_OF)

    def test_t3_attest_writes_one_row_and_refuses_duplicate_and_old_version(self):
        self.publish_approved(with_version(approved_text(), "1.0"))
        pp.attest(self.register, self.roster, self.library, "Collaborator 1", "POL-03",
                  "1.0", AS_OF, "Synthetic click-through")
        self.assertEqual([
            ["Team Member", "Policy ID", "Version", "Date Acknowledged", "Method"],
            ["Collaborator 1", "POL-03", "1.0", "2026-11-27", "Synthetic click-through"],
        ], self.read_rows())

        with self.assertRaisesRegex(pp.RuleError, "already attested"):
            pp.attest(self.register, self.roster, self.library, "Collaborator 1", "POL-03",
                      "1.0", AS_OF, "Synthetic click-through")

        self.publish_approved(with_version(approved_text(), "1.1"))
        with self.assertRaisesRegex(pp.RuleError, "not the latest"):
            pp.attest(self.register, self.roster, self.library, "Collaborator 2", "POL-03",
                      "1.0", AS_OF, "Synthetic click-through")

    def test_attest_refuses_name_not_on_roster(self):
        self.publish_approved()
        with self.assertRaisesRegex(pp.RuleError, "not on the roster"):
            pp.attest(self.register, self.roster, self.library, "Unknown Person", "POL-03",
                      "1.0", AS_OF, "Synthetic click-through")
        self.assertFalse(self.register.exists())

    def test_t4_past_review_fails_check_and_report_flags_overdue(self):
        path = EXAMPLES / "synthetic-policy-past-review.md"
        self.assertTrue(pp.check_policy(path, AS_OF))
        pp.publish(path, self.library, date(2026, 1, 1))
        text = pp.report(self.library, self.register, self.roster, AS_OF)
        self.assertIn("POL-04 1.0: review overdue", text)

    def test_review_due_within_30_days_is_flagged(self):
        text = approved_text().replace("next_review_date: 2027-11-22",
                                       "next_review_date: 2026-12-17")
        self.publish_approved(text)
        report = pp.report(self.library, self.register, self.roster, AS_OF)
        self.assertIn("POL-03 1.0: review due, 20 days", report)

    def test_roster_member_without_attestation_is_overdue_after_14_days(self):
        text = approved_text().replace("effective_date: 2026-11-22",
                                       "effective_date: 2026-11-01")
        self.publish_approved(text, published_on=date(2026, 11, 1))
        report = pp.report(self.library, self.register, self.roster, date(2026, 11, 16))
        self.assertIn("attestation overdue: Collaborator 1", report)

    def test_fixtures_use_example_com_addresses_only(self):
        for path in EXAMPLES.rglob("*"):
            if path.is_file():
                for address in EMAIL.findall(path.read_text(encoding="utf-8")):
                    self.assertTrue(address.endswith("@example.com"),
                                    f"{path.name} has {address}")

    def test_publish_and_attest_write_only_under_given_paths(self):
        self.publish_approved()
        pp.attest(self.register, self.roster, self.library, "Collaborator 1", "POL-03",
                  "1.0", AS_OF, "Synthetic click-through")
        written = sorted(path.relative_to(self.root).as_posix()
                         for path in self.root.rglob("*") if path.is_file())
        self.assertEqual([
            "incoming/POL-03-1.0.md",
            "library/policies/POL-03/1.0/policy.md",
            "library/policies/POL-03/1.0/published.json",
            "register.csv",
        ], written)


if __name__ == "__main__":
    unittest.main()
