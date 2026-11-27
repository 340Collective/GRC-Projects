"""Unit tests for lambda/index.py, the Jira creator. Synthetic data only.

Run from the repo root:
    python3 -B -m unittest discover -s engineering/Faris-01-GRC-as-Code-Platform/tests -v

boto3 and botocore are replaced by small fakes before the source loads, and
urllib.request.urlopen is replaced by a fake that answers each Jira call from a script.
No network and no AWS call is made.
"""

import contextlib
import copy
import hashlib
import importlib.util
import io
import itertools
import json
import os
import pathlib
import re
import sys
import types
import unittest
import urllib.error
import urllib.request
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
SOURCE = REPO_ROOT / "engineering" / "Faris-01-GRC-as-Code-Platform" / "lambda" / "index.py"

NOW = 1800000000
TABLE_NAME = "synthetic-findings-state"
TOKEN_PARAM = "/synthetic/jira-token"
TOKEN = "synthetic-token-value"
SITE = "https://synthetic-jira.example.com"
PROJECT = "GRC"
EMAIL = "jira-bot@example.com"
DEDUP_HASH = hashlib.sha256(b"synthetic:resource/1|synthetic/check-1").hexdigest()
EXTERNAL_ID = "grc01-" + hashlib.sha256(b"id|synthetic-product|f-1").hexdigest()
ERROR_BODY = b"SYNTHETIC-JIRA-ERROR-BODY"
MISSING = object()

STUBS = {}


class ClientError(Exception):
    """Stands in for botocore.exceptions.ClientError. Only .response is used."""

    def __init__(self, code):
        super().__init__(code)
        self.response = {"Error": {"Code": code}}


class _DynamoResource:
    def Table(self, name):
        assert name == TABLE_NAME, name
        return STUBS["table"]


def _install_stubs():
    boto3 = types.ModuleType("boto3")
    boto3.resource = lambda service: _DynamoResource()
    boto3.client = lambda service: STUBS["ssm"]
    botocore = types.ModuleType("botocore")
    exceptions = types.ModuleType("botocore.exceptions")
    exceptions.ClientError = ClientError
    botocore.exceptions = exceptions
    sys.modules["boto3"] = boto3
    sys.modules["botocore"] = botocore
    sys.modules["botocore.exceptions"] = exceptions


_install_stubs()


def _resolve(token, names):
    return names[token] if token.startswith("#") else token


def _clause_holds(clause, item, names, values):
    match = re.fullmatch(r"attribute_not_exists\((#?\w+)\)", clause)
    if match:
        return item is None or _resolve(match.group(1), names) not in item
    match = re.fullmatch(r"(#?\w+) = (:\w+)", clause)
    assert match, f"unsupported condition clause: {clause}"
    if item is None:
        return False
    return item.get(_resolve(match.group(1), names), MISSING) == values[match.group(2)]


class FakeTable:
    """The DynamoDB calls the handler makes, with the conditions it relies on.

    get_item can hide the next read (hide_next_reads), which models a read that
    misses a record another invocation has just written.
    """

    def __init__(self, timeline):
        self.items = {}
        self.timeline = timeline
        self.hide_next_reads = 0

    def seed(self, item):
        self.items[item["finding_hash"]] = copy.deepcopy(item)

    def get_item(self, Key):
        self.timeline.append(("get_item", Key["finding_hash"]))
        if self.hide_next_reads:
            self.hide_next_reads -= 1
            return {}
        item = self.items.get(Key["finding_hash"])
        return {"Item": copy.deepcopy(item)} if item is not None else {}

    def put_item(self, Item, ConditionExpression=None):
        self.timeline.append(("put_item", ConditionExpression))
        key = Item["finding_hash"]
        if ConditionExpression is not None:
            match = re.fullmatch(r"attribute_not_exists\((\w+)\)", ConditionExpression)
            assert match, f"unsupported put condition: {ConditionExpression}"
            if match.group(1) in self.items.get(key, {}):
                raise ClientError("ConditionalCheckFailedException")
        self.items[key] = copy.deepcopy(Item)
        return {}

    def update_item(self, Key, UpdateExpression, ExpressionAttributeValues,
                    ExpressionAttributeNames=None, ConditionExpression=None):
        self.timeline.append(("update_item", UpdateExpression, ConditionExpression))
        names = ExpressionAttributeNames or {}
        values = ExpressionAttributeValues or {}
        key = Key["finding_hash"]
        item = self.items.get(key)
        if ConditionExpression is not None:
            clauses = ConditionExpression.split(" AND ")
            if not all(_clause_holds(c, item, names, values) for c in clauses):
                raise ClientError("ConditionalCheckFailedException")
        record = self.items.setdefault(key, {"finding_hash": key})
        assert UpdateExpression.startswith("SET "), UpdateExpression
        for assignment in UpdateExpression[len("SET "):].split(", "):
            left, right = [part.strip() for part in assignment.split(" = ", 1)]
            attribute = _resolve(left, names)
            if " + " in right:
                source, operand = [part.strip() for part in right.split(" + ", 1)]
                assert _resolve(source, names) == attribute, "only name = name + :value is supported"
                record[attribute] = record.get(attribute, 0) + values[operand]
            else:
                assert right.startswith(":"), right
                record[attribute] = values[right]
        return {}


class FakeSsm:
    def __init__(self, timeline):
        self.timeline = timeline

    def get_parameter(self, Name, WithDecryption):
        self.timeline.append(("get_parameter", Name))
        assert Name == TOKEN_PARAM, Name
        assert WithDecryption is True
        return {"Parameter": {"Name": Name, "Value": TOKEN}}


class FakeResponse:
    def __init__(self, body):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def ok(body):
    """A 2xx reply whose body is the JSON document `body`."""
    raw = json.dumps(body).encode("utf-8")
    return lambda request: FakeResponse(raw)


def ok_raw(raw):
    """A 2xx reply whose body is the bytes `raw`."""
    return lambda request: FakeResponse(raw)


def search_reply(*keys):
    """A search reply with one issue per key. As in Jira, an issue has a key only when the request names the key field."""

    def reply(request):
        wanted = json.loads(request.data).get("fields", ["id"])
        issues = []
        for number, key in enumerate(keys):
            issue = {"id": str(10000 + number)}
            if "key" in wanted:
                issue["key"] = key
            issues.append(issue)
        return FakeResponse(json.dumps({"issues": issues}).encode("utf-8"))

    return reply


def http_error(code):
    def reply(request):
        raise urllib.error.HTTPError(request.full_url, code, "synthetic", {}, io.BytesIO(ERROR_BODY))
    return reply


def timeout():
    def reply(request):
        raise TimeoutError("synthetic timeout")
    return reply


class FakeJira:
    """Answers each Jira call with the next scripted reply.

    A call with no reply left fails the test. on_first_post runs once, before
    the first POST is answered, which lets a test start a second invocation
    while the first is inside a Jira call.
    """

    def __init__(self, timeline):
        self.timeline = timeline
        self.replies = []
        self.calls = []
        self.on_first_post = None

    def script(self, *replies):
        self.replies.extend(replies)

    def urlopen(self, request, timeout):
        assert timeout == 10, f"urlopen must use timeout=10, got {timeout}"
        assert request.full_url.startswith(SITE + "/"), request.full_url
        method = request.get_method()
        path = request.full_url[len(SITE):]
        body = json.loads(request.data) if request.data else None
        self.calls.append((method, path, body))
        self.timeline.append(("jira", method, path))
        if method == "POST" and self.on_first_post is not None:
            hook, self.on_first_post = self.on_first_post, None
            hook()
        if not self.replies:
            raise AssertionError(f"unscripted Jira call: {method} {path}")
        return self.replies.pop(0)(request)


_load_counter = itertools.count()


def load_index(site_url):
    """Loads lambda/index.py as a fresh module, so each test starts with empty module state."""
    env = {
        "TABLE_NAME": TABLE_NAME,
        "JIRA_SITE_URL": site_url,
        "JIRA_PROJECT_KEY": PROJECT,
        "JIRA_USER_EMAIL": EMAIL,
        "JIRA_TOKEN_PARAM": TOKEN_PARAM,
    }
    spec = importlib.util.spec_from_file_location(f"index_under_test_{next(_load_counter)}", SOURCE)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(os.environ, env):
        spec.loader.exec_module(module)
    return module


def synthetic_finding(**overrides):
    finding = {
        "Id": "f-1",
        "ProductArn": "synthetic-product",
        "Resources": [{"Id": "synthetic:resource/1"}],
        "GeneratorId": "synthetic/check-1",
        "Title": "SYNTHETIC-TITLE-MARKER",
        "Compliance": {"RelatedRequirements": ["SOC2-CC6.1"]},
        "Severity": {"Label": "HIGH"},
    }
    finding.update(overrides)
    return finding


class JiraCreatorTestCase(unittest.TestCase):
    """Base for tests that load the handler with the fakes in place. Jira is on unless a subclass says otherwise."""

    site_url = SITE

    def setUp(self):
        self.timeline = []
        self.table = FakeTable(self.timeline)
        self.ssm = FakeSsm(self.timeline)
        self.jira = FakeJira(self.timeline)
        STUBS["table"] = self.table
        STUBS["ssm"] = self.ssm
        self.index = load_index(self.site_url)
        for patch in (
            mock.patch.object(self.index, "now_epoch", lambda: NOW, create=True),
            mock.patch.object(urllib.request, "urlopen", self.jira.urlopen),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def run_handler(self, *findings):
        """Runs the handler on the findings and returns the text it printed."""
        output = io.StringIO()
        try:
            with contextlib.redirect_stdout(output):
                self.index.handler({"detail": {"findings": list(findings)}}, None)
        except Exception as error:
            self.fail(f"handler raised {type(error).__name__}: {error}")
        return output.getvalue()

    def results(self, output):
        """The results list from the printed line, or None when the output is not that line."""
        try:
            return json.loads(output)["results"]
        except (ValueError, KeyError, TypeError):
            return None

    def record(self):
        return self.table.items.get(DEDUP_HASH, {})

    def reset_fakes(self):
        self.table.items.clear()
        self.timeline.clear()
        self.jira.replies.clear()
        self.jira.calls.clear()

    def first_index(self, predicate):
        return next((i for i, entry in enumerate(self.timeline) if predicate(entry)), None)

    def creates(self):
        return [call for call in self.jira.calls if call[1] == "/rest/api/3/issue"]

    def searches(self):
        return [call for call in self.jira.calls if call[1] == "/rest/api/3/search/jql"]

    def seed(self, **fields):
        item = {
            "finding_hash": DEDUP_HASH,
            "first_seen": NOW - 3600,
            "last_seen": NOW - 3600,
            "times_seen": 1,
            "severity": "HIGH",
            "sla_deadline": NOW + 3600,
            "sla_breached": False,
            "frameworks": ["SOC2-CC6.1"],
        }
        item.update(fields)
        self.table.seed(item)


class JiraOffTests(JiraCreatorTestCase):
    site_url = ""

    def test_jira_off_makes_no_jira_call_and_no_ssm_read(self):
        self.run_handler(synthetic_finding())
        self.run_handler(synthetic_finding())
        self.assertEqual(self.jira.calls, [])
        self.assertEqual([entry for entry in self.timeline if entry[0] == "get_parameter"], [])

    def test_jira_off_counts_repeat_findings(self):
        self.run_handler(synthetic_finding())
        self.run_handler(synthetic_finding())
        self.assertEqual(len(self.table.items), 1)
        item = self.table.items[DEDUP_HASH]
        self.assertEqual(item["times_seen"], 2)
        self.assertEqual(item["status"], "OPEN")
        self.assertEqual(item["jira_ticket_id"], "")


class JiraOffWriteTests(JiraCreatorTestCase):
    site_url = ""

    def test_jira_off_new_record_write_is_conditional(self):
        self.run_handler(synthetic_finding())
        puts = [entry for entry in self.timeline if entry[0] == "put_item"]
        self.assertEqual(puts, [("put_item", "attribute_not_exists(finding_hash)")])


class ClaimTests(JiraCreatorTestCase):
    def test_new_finding_is_claimed_before_create(self):
        self.jira.script(ok({"key": "GRC-10"}))
        self.run_handler(synthetic_finding())
        claim = self.first_index(lambda e: e == ("put_item", "attribute_not_exists(finding_hash)"))
        create = self.first_index(lambda e: e == ("jira", "POST", "/rest/api/3/issue"))
        self.assertIsNotNone(claim, "the new record was not written with a conditional put")
        self.assertIsNotNone(create, "no create call was made")
        self.assertLess(claim, create)
        self.assertEqual(self.record().get("status"), "OPEN")
        self.assertEqual(self.record().get("jira_ticket_id"), "GRC-10")

    def test_overlapping_invocation_during_create_creates_no_second_ticket(self):
        self.jira.on_first_post = lambda: self.run_handler(synthetic_finding())
        self.jira.script(ok({"key": "GRC-10"}), ok({"key": "GRC-11"}))
        self.run_handler(synthetic_finding())
        self.assertEqual(len(self.creates()), 1)

    def test_fresh_claim_blocks_second_invocation_without_jira_call(self):
        self.seed(status="CLAIMED", version=1, claimed_at=NOW - 10, external_id=EXTERNAL_ID,
                  jira_ticket_id="", last_jira_error="")
        self.jira.script(ok({"key": "GRC-10"}))
        output = self.run_handler(synthetic_finding())
        self.assertEqual(self.jira.calls, [])
        self.assertEqual(self.results(output), [{"action": "skipped-in-flight", "ticket": "none"}])

    def test_failed_conditional_write_rereads_and_never_creates(self):
        self.seed(status="OPEN", version=1, jira_ticket_id="GRC-5", external_id=EXTERNAL_ID, last_jira_error="")
        self.table.hide_next_reads = 1
        self.jira.script(ok({"key": "GRC-10"}), ok({}))
        self.run_handler(synthetic_finding())
        self.assertEqual(self.creates(), [])
        comments = [c for c in self.jira.calls if c[1] == "/rest/api/3/issue/GRC-5/comment"]
        self.assertEqual(len(comments), 1)

    def test_claim_past_lease_becomes_uncertain_and_waits_for_settle(self):
        self.seed(status="CLAIMED", version=1, claimed_at=NOW - 600, external_id=EXTERNAL_ID,
                  jira_ticket_id="", last_jira_error="")
        self.jira.script(ok({"key": "GRC-10"}))
        first = self.run_handler(synthetic_finding())
        self.assertEqual(self.jira.calls, [])
        self.assertEqual(self.record().get("status"), "UNCERTAIN")
        self.assertEqual(self.record().get("version"), 2)
        self.assertEqual(self.results(first), [{"action": "lease-expired", "ticket": "none"}])
        with mock.patch.object(self.index, "now_epoch", lambda: NOW + 60):
            second = self.run_handler(synthetic_finding())
        self.assertEqual(self.jira.calls, [])
        self.assertEqual(self.results(second), [{"action": "uncertain-awaiting-settle", "ticket": "none"}])

    def test_legacy_open_record_without_version_is_claimed_before_create(self):
        # A record written while Jira was off has no version. Turning Jira on claims it before the create.
        self.seed(status="OPEN", jira_ticket_id="", last_jira_error="")
        self.jira.script(ok({"key": "GRC-18"}))
        self.run_handler(synthetic_finding())
        claim = self.first_index(lambda e: e[0] == "update_item" and e[2] is not None)
        create = self.first_index(lambda e: e == ("jira", "POST", "/rest/api/3/issue"))
        self.assertIsNotNone(claim, "no conditional claim was written")
        self.assertIsNotNone(create, "no create call was made")
        self.assertLess(claim, create)
        self.assertEqual(self.record().get("status"), "OPEN")
        self.assertEqual(self.record().get("jira_ticket_id"), "GRC-18")


class UncertainTests(JiraCreatorTestCase):
    def test_create_timeout_is_recorded_uncertain_without_retry_or_exception(self):
        self.jira.script(timeout(), ok({"key": "GRC-11"}), ok({}))
        output = self.run_handler(synthetic_finding())
        self.assertEqual([c[:2] for c in self.jira.calls], [("POST", "/rest/api/3/issue")])
        self.assertEqual(self.record().get("status"), "UNCERTAIN")
        self.assertIn("uncertain_at", self.record())
        self.assertEqual(self.record().get("last_jira_error"), "TimeoutError")
        self.assertEqual(self.results(output), [{"action": "uncertain", "ticket": "none"}])
        self.assertEqual(len(output.strip().splitlines()), 1)
        for marker in ("SYNTHETIC-TITLE-MARKER", TOKEN, EMAIL, "synthetic:resource/1", "SYNTHETIC-JIRA-ERROR-BODY"):
            self.assertNotIn(marker, output)

    def test_unknown_create_response_is_uncertain(self):
        cases = {
            "http-503": (http_error(503), "HTTP-503"),
            "2xx-not-json": (ok_raw(b"SYNTHETIC-NON-JSON-BODY"), "JSONDecodeError"),
            "2xx-without-key": (ok({"id": "10001"}), "no-key"),
        }
        for name, (reply, code) in cases.items():
            with self.subTest(name):
                self.reset_fakes()
                self.jira.script(reply, ok({"key": "GRC-12"}))
                self.run_handler(synthetic_finding())
                self.assertEqual(len(self.creates()), 1)
                self.assertEqual(self.record().get("status"), "UNCERTAIN")
                self.assertIn("uncertain_at", self.record())
                self.assertEqual(self.record().get("last_jira_error"), code)

    def test_refused_create_is_rejected(self):
        self.jira.script(http_error(400), ok({"key": "GRC-13"}))
        output = self.run_handler(synthetic_finding())
        self.assertEqual(len(self.creates()), 1)
        self.assertEqual(self.record().get("status"), "REJECTED")
        self.assertEqual(self.record().get("last_jira_error"), "HTTP-400")
        self.assertEqual(self.results(output), [{"action": "rejected", "ticket": "none"}])

    def test_uncertain_record_untouched_before_settle_window(self):
        self.seed(status="UNCERTAIN", version=2, uncertain_at=NOW - 60, external_id=EXTERNAL_ID,
                  jira_ticket_id="", last_jira_error="HTTP-503")
        self.jira.script(ok({"key": "GRC-14"}))
        output = self.run_handler(synthetic_finding())
        self.assertEqual(self.jira.calls, [])
        self.assertEqual(self.record().get("status"), "UNCERTAIN")
        self.assertEqual(self.record().get("version"), 2)
        self.assertEqual(self.results(output), [{"action": "uncertain-awaiting-settle", "ticket": "none"}])

    def test_reconcile_claims_then_searches_and_adopts_existing_ticket(self):
        self.seed(status="UNCERTAIN", version=2, uncertain_at=NOW - 3600, external_id=EXTERNAL_ID,
                  jira_ticket_id="", last_jira_error="HTTP-503")
        self.jira.script(search_reply("GRC-9"), ok({"key": "GRC-99"}))
        self.run_handler(synthetic_finding())
        claim = self.first_index(lambda e: e[0] == "update_item" and e[2] is not None)
        search = self.first_index(lambda e: e == ("jira", "POST", "/rest/api/3/search/jql"))
        self.assertIsNotNone(claim, "no conditional claim was written")
        self.assertIsNotNone(search, "no reconcile search was made")
        self.assertLess(claim, search)
        self.assertEqual(self.searches()[0][2].get("fields"), ["key"])
        self.assertEqual(self.creates(), [])
        self.assertEqual(self.record().get("status"), "OPEN")
        self.assertEqual(self.record().get("jira_ticket_id"), "GRC-9")

    def test_reconcile_finds_nothing_after_settle_and_creates_one_labelled_ticket(self):
        self.seed(status="UNCERTAIN", version=2, uncertain_at=NOW - 3600, external_id=EXTERNAL_ID,
                  jira_ticket_id="", last_jira_error="HTTP-503")
        self.jira.script(ok({"issues": []}), ok({"key": "GRC-10"}))
        self.run_handler(synthetic_finding())
        self.assertEqual([c[1] for c in self.jira.calls], ["/rest/api/3/search/jql", "/rest/api/3/issue"])
        self.assertIn(EXTERNAL_ID, self.jira.calls[0][2]["jql"])
        fields = self.jira.calls[1][2]["fields"]
        self.assertIn(EXTERNAL_ID, fields["labels"])
        self.assertIn(f"External ID: {EXTERNAL_ID}", json.dumps(fields["description"]))
        self.assertEqual(self.record().get("status"), "OPEN")
        self.assertEqual(self.record().get("jira_ticket_id"), "GRC-10")

    def test_failed_reconcile_search_creates_nothing_and_restores_status(self):
        for status in ("UNCERTAIN", "REJECTED"):
            with self.subTest(status=status):
                self.reset_fakes()
                fields = {"status": status, "version": 2, "external_id": EXTERNAL_ID,
                          "jira_ticket_id": "", "last_jira_error": "HTTP-503"}
                if status == "UNCERTAIN":
                    fields["uncertain_at"] = NOW - 3600
                self.seed(**fields)
                self.jira.script(http_error(503), ok({"key": "GRC-15"}))
                output = self.run_handler(synthetic_finding())
                self.assertEqual(self.creates(), [])
                self.assertEqual(self.record().get("status"), status)
                self.assertEqual(self.results(output), [{"action": "reconcile-failed", "ticket": "none"}])

    def test_two_invocations_reconciling_one_record_create_one_ticket(self):
        self.seed(status="UNCERTAIN", version=2, uncertain_at=NOW - 3600, external_id=EXTERNAL_ID,
                  jira_ticket_id="", last_jira_error="HTTP-503")
        second = {}
        self.jira.on_first_post = lambda: second.update(output=self.run_handler(synthetic_finding()))
        self.jira.script(ok({"issues": []}), ok({"key": "GRC-16"}), ok({"key": "GRC-17"}))
        self.run_handler(synthetic_finding())
        self.assertEqual(len(self.creates()), 1)
        self.assertEqual(self.results(second.get("output", "")), [{"action": "skipped-in-flight", "ticket": "none"}])

    def test_comment_failure_is_recorded_without_retry(self):
        self.seed(status="OPEN", version=1, jira_ticket_id="GRC-5", external_id=EXTERNAL_ID, last_jira_error="")
        self.jira.script(timeout(), ok({}), ok({}))
        output = self.run_handler(synthetic_finding())
        comments = [c for c in self.jira.calls if c[1] == "/rest/api/3/issue/GRC-5/comment"]
        self.assertEqual(len(comments), 1)
        self.assertEqual(self.creates(), [])
        self.assertEqual(self.record().get("comment_status"), "UNCERTAIN")
        self.assertEqual(self.results(output), [{"action": "sighted", "ticket": "GRC-5"}])


class ExternalIdTests(JiraCreatorTestCase):
    def test_external_id_follows_documented_scheme(self):
        self.jira.script(ok({"key": "GRC-20"}), ok({"key": "GRC-21"}))
        self.run_handler(synthetic_finding())
        fields = self.creates()[0][2]["fields"]
        self.assertIn(EXTERNAL_ID, fields["labels"])
        self.assertIn(f"External ID: {EXTERNAL_ID}", json.dumps(fields["description"]))
        self.assertEqual(self.record().get("external_id"), EXTERNAL_ID)
        self.table.items.clear()
        self.run_handler(synthetic_finding())
        self.assertIn(EXTERNAL_ID, self.creates()[1][2]["fields"]["labels"])

        no_id = synthetic_finding()
        del no_id["Id"]
        self.reset_fakes()
        self.jira.script(ok({"key": "GRC-22"}))
        self.run_handler(no_id)
        expected = "grc01-" + hashlib.sha256(("dedup|" + DEDUP_HASH).encode("utf-8")).hexdigest()
        self.assertIn(expected, self.creates()[0][2]["fields"]["labels"])


if __name__ == "__main__":
    unittest.main()
