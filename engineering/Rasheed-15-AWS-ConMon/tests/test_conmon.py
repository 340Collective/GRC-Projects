"""Offline checks for the project 15 ConMon routing, SLA, digest and report tool."""
import ast
from contextlib import redirect_stderr, redirect_stdout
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
import conmon

FIXTURE = PROJECT / "examples" / "synthetic_events.json"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_IMPORTS = {"argparse", "calendar", "collections", "datetime", "json", "os",
                   "pathlib", "re", "sys", "tempfile"}


def finding(obs, fid, severity="HIGH", day="2026-12-01", state="ACTIVE",
            finding_type="vulnerability", source="securityhub"):
    return {"observation_id": obs, "finding_id": fid, "source": source, "observed_on": day,
            "resource": "the test server", "severity": severity,
            "finding_type": finding_type, "state": state}


def trail(obs, event_name, user_type="IAMUser", mfa_used=True, log_bucket=False,
          day="2026-12-01"):
    return {"observation_id": obs, "finding_id": f"F-{obs}", "source": "cloudtrail",
            "observed_on": day, "resource": "the test account", "event_name": event_name,
            "user_type": user_type, "mfa_used": mfa_used, "log_bucket": log_bucket}


def run(argv):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = conmon.main(argv)
        except SystemExit as exit_:
            code = exit_.code
    return code, out.getvalue(), err.getvalue()


class ConMonTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state_path = self.root / "state.json"
        self.events = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def ingest(self, events, state=None):
        return conmon.ingest_events(state or conmon.new_state(), events)

    def write(self, name, data):
        path = self.root / name
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return path

    def fixture_state(self):
        return self.ingest(self.events)[0]

    def test_fixture_summary_and_notifications(self):
        state, summary = self.ingest(self.events)
        self.assertEqual({"opened": 8, "updated": 1, "reopened": 0, "closed": 1, "notified": 6,
                          "digest_only": 2, "unmatched": 1, "logged": 0}, summary)
        self.assertEqual(["CM-0001", "CM-0002", "CM-0004", "CM-0005", "CM-0007", "CM-0008"],
                         [n["ticket_id"] for n in state["notifications"]])

    def test_t1_high_finding_opens_one_ticket_due_in_30_days(self):
        state, _ = self.ingest([finding("O-1", "SH-9")])
        self.assertEqual(1, len(state["tickets"]))
        ticket = state["tickets"][0]
        self.assertEqual(("HIGH", "the test server", "SH-9", "owning engineer", "open"),
                         (ticket["severity"], ticket["resource"], ticket["finding_id"],
                          ticket["owner_role"], ticket["status"]))
        self.assertEqual(date(2026, 12, 31), date.fromisoformat(ticket["sla_due"]))

    def test_t2_repeat_updates_same_ticket_in_memory(self):
        state, _ = self.ingest([finding("O-1", "SH-9")])
        state, summary = self.ingest([finding("O-2", "SH-9", day="2026-12-04")], state)
        self.assertEqual(1, summary["updated"])
        self.assertEqual(1, len(state["tickets"]))
        ticket = state["tickets"][0]
        self.assertEqual(("CM-0001", 2, "2026-12-04", "2026-12-31"),
                         (ticket["ticket_id"], ticket["times_seen"], ticket["last_seen"],
                          ticket["sla_due"]))
        self.assertEqual(1, len(state["notifications"]))

    def test_t2_repeat_updates_same_ticket_across_runs(self):
        first = self.write("first.json", [finding("O-1", "SH-9")])
        second = self.write("second.json", [finding("O-2", "SH-9", day="2026-12-04")])
        for path in (first, second):
            self.assertEqual(0, run(["ingest", str(path), "--state", str(self.state_path)])[0])
        state = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.assertEqual(["CM-0001"], [t["ticket_id"] for t in state["tickets"]])
        self.assertEqual(2, state["tickets"][0]["times_seen"])

    def test_t3_critical_notifies_once_and_medium_does_not(self):
        state, _ = self.ingest([trail("O-1", "DeleteTrail")])
        self.assertEqual(1, len(state["notifications"]))
        self.assertEqual(["ISSO", "ISSM"], state["notifications"][0]["recipients"])
        self.assertFalse(EMAIL.search(json.dumps(state["notifications"])))
        state, _ = self.ingest([finding("O-2", "CFG-9", severity="MEDIUM")])
        self.assertEqual(1, len(state["tickets"]))
        self.assertEqual([], state["notifications"])

    def test_t4_daily_digest_counts(self):
        state = self.fixture_state()
        digest = conmon.daily_digest(state, date(2026, 12, 3))
        self.assertEqual({"CRITICAL": 1, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFORMATIONAL": 0},
                         digest["by_severity"])
        self.assertEqual((1, 0, 0), (digest["new"], digest["closed"], digest["sla_breaches"]["count"]))
        self.assertEqual({"count": 0, "ticket_ids": []},
                         conmon.daily_digest(state, date(2026, 12, 5))["sla_breaches"])
        self.assertEqual({"count": 1, "ticket_ids": ["CM-0002"]},
                         conmon.daily_digest(state, date(2026, 12, 6))["sla_breaches"])

    def test_cloudtrail_severity_table(self):
        cases = [
            (dict(event_name="ListBuckets", user_type="Root"), "CRITICAL"),
            (dict(event_name="StopLogging"), "CRITICAL"),
            (dict(event_name="DeleteTrail"), "CRITICAL"),
            (dict(event_name="PutBucketPolicy", log_bucket=True), "CRITICAL"),
            (dict(event_name="DeleteBucketPolicy", log_bucket=True), "CRITICAL"),
            (dict(event_name="StopLogging", user_type="Root"), "CRITICAL"),
            (dict(event_name="ConsoleLogin", mfa_used=False), "HIGH"),
            (dict(event_name="CreateUser"), "HIGH"),
            (dict(event_name="CreateAccessKey"), "HIGH"),
            (dict(event_name="ConsoleLogin", mfa_used=True), None),
            (dict(event_name="PutBucketPolicy", log_bucket=False), None),
            (dict(event_name="DescribeInstances"), None),
        ]
        cases += [(dict(event_name=name), "MEDIUM") for name in sorted(conmon.IAM_POLICY_EVENTS)]
        self.assertEqual(17, len(conmon.IAM_POLICY_EVENTS))
        for kwargs, want in cases:
            with self.subTest(**kwargs):
                self.assertEqual(want, conmon.classify(conmon.validate(trail("O-1", **kwargs))))

    def test_unmatched_cloudtrail_event_gets_no_ticket(self):
        state, summary = self.ingest([trail("O-1", "DescribeInstances")])
        self.assertEqual((1, [], []), (summary["unmatched"], state["tickets"], state["notifications"]))

    def test_finding_severity_is_kept_and_low_is_digest_only(self):
        state, summary = self.ingest([finding("O-1", "SH-1", severity="LOW"),
                                      finding("O-2", "SH-2", severity="INFORMATIONAL")])
        self.assertEqual((2, []), (summary["digest_only"], state["tickets"]))
        digest = conmon.daily_digest(state, date(2026, 12, 1))
        self.assertEqual((1, 1), (digest["by_severity"]["LOW"], digest["by_severity"]["INFORMATIONAL"]))
        state, _ = self.ingest([finding("O-3", "SH-3", severity="CRITICAL")])
        self.assertEqual("CRITICAL", state["tickets"][0]["severity"])

    def test_pinned_sla_due_dates(self):
        for severity, due in (("CRITICAL", "2026-12-05"), ("HIGH", "2026-12-20"),
                              ("MEDIUM", "2027-02-18")):
            with self.subTest(severity=severity):
                state, _ = self.ingest([finding("O-1", "SH-1", severity=severity, day="2026-11-20")])
                self.assertEqual(due, state["tickets"][0]["sla_due"])

    def test_owner_roles(self):
        state, _ = self.ingest([
            finding("O-1", "A", finding_type="misconfiguration", source="config"),
            finding("O-2", "B", finding_type="vulnerability"),
            finding("O-3", "C", finding_type="unclassified"),
            trail("O-4", "CreateUser"),
        ])
        self.assertEqual(["ISSM", "owning engineer", conmon.UNASSIGNED, conmon.UNASSIGNED],
                         [t["owner_role"] for t in state["tickets"]])

    def test_resolve_closes_and_later_active_reopens(self):
        state, _ = self.ingest([finding("O-1", "SH-9", day="2026-12-01"),
                                finding("O-2", "SH-9", day="2026-12-10", state="RESOLVED")])
        ticket = state["tickets"][0]
        self.assertEqual(("closed", "2026-12-10"), (ticket["status"], ticket["closed_on"]))
        state, summary = self.ingest([finding("O-3", "SH-9", day="2026-12-12")], state)
        ticket = state["tickets"][0]
        self.assertEqual((1, 1, "open", None, "CM-0001"),
                         (summary["reopened"], len(state["tickets"]), ticket["status"],
                          ticket["closed_on"], ticket["ticket_id"]))
        self.assertEqual(["opened", "reopened"], [n["event"] for n in state["notifications"]])

    def test_resolved_without_ticket_is_logged(self):
        state, summary = self.ingest([finding("O-1", "SH-9", state="RESOLVED")])
        self.assertEqual((1, []), (summary["logged"], state["tickets"]))

    def test_resolved_before_open_is_refused(self):
        with self.assertRaisesRegex(conmon.RuleError, "before the ticket opened"):
            self.ingest([finding("O-1", "SH-9", day="2026-12-10"),
                         finding("O-2", "SH-9", day="2026-12-01", state="RESOLVED")])

    def test_december_report(self):
        report = conmon.monthly_report(self.fixture_state(), 2026, 12)
        self.assertEqual({"CRITICAL": 3, "HIGH": 2, "MEDIUM": 2}, report["open_by_severity"])
        self.assertEqual((5, 1, 15.0), (report["new"], report["closed"], report["mttr_days"]["overall"]))
        self.assertEqual({"count": 3, "ticket_ids": ["CM-0002", "CM-0007", "CM-0008"]},
                         report["sla_breaches"])
        self.assertEqual(["CM-0001"], [t["ticket_id"] for t in report["top_recurring"]])
        self.assertEqual(3, report["kpis"]["sla_breaches"])
        self.assertIn("not posted", report["kpis"]["destination"])

    def test_closed_after_due_counts_as_breach_in_closing_month(self):
        state, _ = self.ingest([finding("O-1", "SH-9", severity="CRITICAL", day="2026-12-01"),
                                finding("O-2", "SH-9", severity="CRITICAL", day="2026-12-20",
                                        state="RESOLVED")])
        self.assertEqual(["CM-0001"], conmon.monthly_report(state, 2026, 12)["sla_breaches"]["ticket_ids"])
        self.assertEqual([], conmon.monthly_report(state, 2027, 1)["sla_breaches"]["ticket_ids"])

    def test_markdown_report_has_header_and_escapes_pipe(self):
        events = [finding("O-1", "SH-9"), finding("O-2", "SH-9", day="2026-12-02")]
        events[0]["resource"] = "the a|b server"
        report = conmon.monthly_report(self.ingest(events)[0], 2026, 12)
        text = conmon.render_markdown(report)
        self.assertIn("| Metric | Value |\n| --- | --- |", text)
        self.assertIn("the a\\|b server", text)

    def test_rejections_leave_state_unchanged(self):
        good = self.write("good.json", [finding("O-1", "SH-1")])
        self.assertEqual(0, run(["ingest", str(good), "--state", str(self.state_path)])[0])
        before = self.state_path.read_bytes()
        bad_records = {
            "unknown field": dict(finding("O-2", "SH-2"), extra=1),
            "missing field": {k: v for k, v in finding("O-2", "SH-2").items() if k != "state"},
            "cloudtrail severity": dict(trail("O-2", "CreateUser"), severity="LOW"),
            "bad date": finding("O-2", "SH-2", day="20261201"),
            "impossible date": finding("O-2", "SH-2", day="2026-02-30"),
            "bad severity": finding("O-2", "SH-2", severity="SEVERE"),
            "bad state": finding("O-2", "SH-2", state="OPEN"),
            "bad user type": trail("O-2", "CreateUser", user_type="Admin"),
            "bad mfa": trail("O-2", "ConsoleLogin", mfa_used="no"),
            "arn": dict(finding("O-2", "SH-2"), resource="arn" + ":aws:s3:::bucket"),
            "twelve digits": dict(finding("O-2", "SH-2"), resource="account " + "0" * 12),
            "email": dict(finding("O-2", "SH-2"), resource="owner@example.com"),
            "duplicate observation": finding("O-1", "SH-2"),
        }
        cases = {name: [finding("O-3", "SH-3"), record] for name, record in bad_records.items()}
        cases["duplicate keys"] = '[{"observation_id": "O-2", "observation_id": "O-3"}]'
        cases["empty array"] = []
        cases["not an array"] = {"observation_id": "O-2"}
        for name, data in cases.items():
            with self.subTest(name):
                path = self.write("bad.json", data if isinstance(data, str) else json.dumps(data))
                code, out, err = run(["ingest", str(path), "--state", str(self.state_path)])
                self.assertIn(code, (1, 2))
                self.assertIn("FAIL", err)
                self.assertEqual(before, self.state_path.read_bytes())
        evidence = self.root / "private-evidence"
        evidence.mkdir()
        hidden = evidence / "events.json"
        hidden.write_text(good.read_text(encoding="utf-8"), encoding="utf-8")
        text = self.write("events.txt", good.read_text(encoding="utf-8"))
        for argv in (["ingest", str(hidden), "--state", str(self.state_path)],
                     ["ingest", str(text), "--state", str(self.state_path)],
                     ["ingest", str(good), "--state", str(evidence / "state.json")],
                     ["ingest", str(good), "--state", str(self.root / "state.txt")],
                     ["ingest", str(self.root / "missing.json"), "--state", str(self.state_path)],
                     ["digest", "--state", str(self.state_path), "--date", "2026-13-01"],
                     ["report", "--state", str(self.state_path), "--month", "2026-13"]):
            with self.subTest(argv=argv[:2]):
                self.assertIn(run(argv)[0], (1, 2))
                self.assertEqual(before, self.state_path.read_bytes())
        self.assertFalse((evidence / "state.json").exists())
        self.assertFalse((self.root / "state.txt").exists())

    def test_ingest_writes_only_the_state_file(self):
        events = self.write("events.json", self.events)
        before = sorted(p.name for p in self.root.iterdir())
        self.assertEqual(0, run(["ingest", str(events), "--state", str(self.state_path)])[0])
        self.assertEqual(sorted(before + ["state.json"]), sorted(p.name for p in self.root.iterdir()))
        after = sorted(p.name for p in self.root.iterdir())
        for argv in (["digest", "--state", str(self.state_path), "--date", "2026-12-03"],
                     ["report", "--state", str(self.state_path), "--month", "2026-12"]):
            self.assertEqual(0, run(argv)[0])
        self.assertEqual(after, sorted(p.name for p in self.root.iterdir()))

    def test_no_sensitive_text_in_fixtures_or_output(self):
        pattern = re.compile(r"@|arn:|[0-9]{12}", re.IGNORECASE)
        texts = [p.read_text(encoding="utf-8") for p in (PROJECT / "examples").iterdir()]
        events = self.write("events.json", self.events)
        state = str(self.state_path)
        for argv in (["ingest", str(events), "--state", state],
                     ["digest", "--state", state, "--date", "2026-12-03", "--format", "text"],
                     ["digest", "--state", state, "--date", "2026-12-06"],
                     ["report", "--state", state, "--month", "2026-12"],
                     ["report", "--state", state, "--month", "2026-12", "--format", "markdown"]):
            code, out, err = run(argv)
            self.assertEqual(0, code, err)
            texts += [out, err]
        texts.append(self.state_path.read_text(encoding="utf-8"))
        for text in texts:
            self.assertIsNone(pattern.search(text))

    def test_imports_only_allowed_modules(self):
        tree = ast.parse((PROJECT / "conmon.py").read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                names.add(node.module.split(".")[0])
        self.assertLessEqual(names, ALLOWED_IMPORTS)


if __name__ == "__main__":
    unittest.main()
