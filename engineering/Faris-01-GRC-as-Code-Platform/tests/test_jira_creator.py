"""Unit tests for lambda/index.py, the Jira creator. Synthetic data only.

Run from the repo root:
    python3 -B -m unittest discover -s engineering/Faris-01-GRC-as-Code-Platform/tests -v

boto3 and botocore are replaced by small fakes before the source loads, and the
opener and urlopen that the Jira calls use are replaced by a fake that answers each
Jira call from a script. The redirect tests are the exception: they run real HTTP
against two servers on 127.0.0.1, and no other host is contacted.
No AWS call is made.
"""

from base64 import b64encode
import contextlib
import copy
import hashlib
import http.server
import importlib.util
import io
import itertools
import json
import os
import pathlib
import re
import sys
import threading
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
        self.error = None

    def get_parameter(self, Name, WithDecryption):
        self.timeline.append(("get_parameter", Name))
        if self.error is not None:
            raise self.error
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


class FakeOpener:
    """Stands in for the opener that jira_request calls. Each call goes to the fake Jira."""

    def __init__(self, jira):
        self.jira = jira

    def open(self, request, timeout):
        return self.jira.urlopen(request, timeout)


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
    """Base for tests that load the handler with the fakes in place. Jira is on unless a subclass says otherwise.

    The fake transport replaces the opener that jira_request uses and also urllib.request.urlopen,
    so a Jira call that skipped the opener would still reach the fake, not the network.
    Subclasses with loopback = True keep the real transport.
    """

    site_url = SITE
    loopback = False

    def setUp(self):
        self.timeline = []
        self.table = FakeTable(self.timeline)
        self.ssm = FakeSsm(self.timeline)
        self.jira = FakeJira(self.timeline)
        STUBS["table"] = self.table
        STUBS["ssm"] = self.ssm
        self.index = load_index(self.site_url)
        patches = [mock.patch.object(self.index, "now_epoch", lambda: NOW, create=True)]
        if not self.loopback:
            patches.append(mock.patch.object(urllib.request, "urlopen", self.jira.urlopen))
            patches.append(mock.patch.object(self.index, "_JIRA_OPENER", FakeOpener(self.jira), create=True))
        for patch in patches:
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


PINNED_DEDUP_HASH = "ff6ca16eba06dc6102beebf64dbc7169179af6392025677864935be7b6a3c93f"


class FindingHashTests(JiraCreatorTestCase):
    def test_finding_hash_is_pinned(self):
        self.assertEqual(self.index.finding_hash("synthetic:resource/1", "synthetic/check-1"), PINNED_DEDUP_HASH)

    def test_hash_ignores_fields_other_than_resource_and_check(self):
        first = self.index.finding_fields(synthetic_finding())
        other = self.index.finding_fields(
            synthetic_finding(Id="f-2", Title="SYNTHETIC-OTHER-TITLE", Severity={"Label": "CRITICAL"})
        )
        self.assertEqual(first["dedup_hash"], PINNED_DEDUP_HASH)
        self.assertEqual(other["dedup_hash"], PINNED_DEDUP_HASH)

    def test_hash_changes_with_resource_or_check(self):
        other_resource = synthetic_finding(Resources=[{"Id": "synthetic:resource/2"}])
        other_check = synthetic_finding(GeneratorId="synthetic/check-2")
        self.assertNotEqual(self.index.finding_fields(other_resource)["dedup_hash"], PINNED_DEDUP_HASH)
        self.assertNotEqual(self.index.finding_fields(other_check)["dedup_hash"], PINNED_DEDUP_HASH)


class SlaTests(JiraCreatorTestCase):
    site_url = ""

    def test_sla_hours_by_severity(self):
        self.assertEqual(self.index.sla_hours_for("CRITICAL"), 72)
        self.assertEqual(self.index.sla_hours_for("HIGH"), 168)

    def test_record_deadline_follows_severity(self):
        self.run_handler(synthetic_finding(Severity={"Label": "CRITICAL"}))
        self.assertEqual(self.record()["sla_deadline"], NOW + 72 * 3600)
        self.table.items.clear()
        self.run_handler(synthetic_finding(Severity={"Label": "HIGH"}))
        self.assertEqual(self.record()["sla_deadline"], NOW + 168 * 3600)


def adf_text(document):
    """The text of an Atlassian Document Format document, one line per paragraph."""
    return "\n".join(paragraph["content"][0]["text"] for paragraph in document["content"])


class TicketPayloadTests(JiraCreatorTestCase):
    def test_create_payload_carries_control_ids_and_sla_deadline(self):
        self.jira.script(ok({"key": "GRC-50"}))
        self.run_handler(synthetic_finding(Compliance={"RelatedRequirements": ["SOC2-CC6.1", "NIST 800-53 AC-2"]}))
        self.assertEqual(len(self.creates()), 1)
        fields = self.creates()[0][2]["fields"]
        text = adf_text(fields["description"])
        self.assertIn("Frameworks: SOC2-CC6.1, NIST 800-53 AC-2", text)
        self.assertIn(f"SLA deadline (epoch seconds): {NOW + 168 * 3600}", text)
        self.assertIn("SOC2-CC6.1", fields["labels"])
        self.assertIn("NIST-800-53-AC-2", fields["labels"])


class JiraActivationTests(JiraCreatorTestCase):
    """Jira is on. Each test runs one path against the fake Jira, and the fake fails on any call outside SITE."""

    def test_create_path_makes_one_ticket_and_records_it(self):
        self.jira.script(ok({"key": "GRC-40"}))
        output = self.run_handler(synthetic_finding())
        self.assertEqual([call[:2] for call in self.jira.calls], [("POST", "/rest/api/3/issue")])
        self.assertEqual(self.record()["status"], "OPEN")
        self.assertEqual(self.record()["jira_ticket_id"], "GRC-40")
        self.assertEqual(self.results(output), [{"action": "created", "ticket": "GRC-40"}])

    def test_repeat_finding_comments_on_existing_ticket(self):
        self.seed(status="OPEN", version=1, jira_ticket_id="GRC-41", external_id=EXTERNAL_ID, last_jira_error="")
        self.jira.script(ok({}))
        output = self.run_handler(synthetic_finding())
        self.assertEqual([call[:2] for call in self.jira.calls],
                         [("POST", "/rest/api/3/issue/GRC-41/comment")])
        self.assertEqual(self.results(output), [{"action": "sighted", "ticket": "GRC-41"}])
        self.assertEqual(self.record()["comment_status"], "OK")
        self.assertEqual(self.record()["times_seen"], 2)

    def test_uncertain_create_is_not_retried_and_waits_for_settle(self):
        self.jira.script(timeout())
        output = self.run_handler(synthetic_finding())
        self.assertEqual(self.results(output), [{"action": "uncertain", "ticket": "none"}])
        self.assertEqual(self.record()["status"], "UNCERTAIN")
        self.jira.calls.clear()
        output = self.run_handler(synthetic_finding())
        self.assertEqual(self.jira.calls, [])
        self.assertEqual(self.results(output), [{"action": "uncertain-awaiting-settle", "ticket": "none"}])

    def test_reconcile_adopts_ticket_found_by_external_id(self):
        self.seed(status="UNCERTAIN", version=2, uncertain_at=NOW - 3600, external_id=EXTERNAL_ID,
                  jira_ticket_id="", last_jira_error="HTTP-503")
        self.jira.script(search_reply("GRC-42"))
        output = self.run_handler(synthetic_finding())
        self.assertEqual([call[:2] for call in self.jira.calls], [("POST", "/rest/api/3/search/jql")])
        self.assertEqual(self.record()["status"], "OPEN")
        self.assertEqual(self.record()["jira_ticket_id"], "GRC-42")
        self.assertEqual(self.results(output), [{"action": "reconciled", "ticket": "GRC-42"}])

    def test_ssm_token_is_read_once_before_the_first_jira_call(self):
        self.jira.script(ok({"key": "GRC-43"}))
        self.run_handler(synthetic_finding())
        reads = [i for i, entry in enumerate(self.timeline) if entry[0] == "get_parameter"]
        self.assertEqual(len(reads), 1)
        self.assertEqual(self.timeline[reads[0]], ("get_parameter", TOKEN_PARAM))
        self.assertLess(reads[0], self.first_index(lambda entry: entry[0] == "jira"))


class _RecordingHandler(http.server.BaseHTTPRequestHandler):
    """Records the Authorization header of each request. A server with a location answers 302 to it."""

    def log_message(self, format, *args):
        pass

    def _answer(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        self.server.seen.append(self.headers.get("Authorization"))
        if self.server.location:
            self.send_response(302)
            self.send_header("Location", self.server.location)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = json.dumps({"key": "GRC-30"}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = _answer
    do_POST = _answer


def start_server(location=None):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _RecordingHandler)
    server.location = location
    server.seen = []
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def stop_server(server):
    server.shutdown()
    server.server_close()


class JiraRedirectTests(JiraCreatorTestCase):
    """Real HTTP on 127.0.0.1. The Jira site answers 302 to a second loopback server."""

    loopback = True

    def setUp(self):
        self.elsewhere = start_server()
        self.addCleanup(stop_server, self.elsewhere)
        port = self.elsewhere.server_address[1]
        self.site_server = start_server(location=f"http://127.0.0.1:{port}/rest/api/3/issue")
        self.addCleanup(stop_server, self.site_server)
        self.site_url = f"http://127.0.0.1:{self.site_server.server_address[1]}"
        super().setUp()

    def test_302_to_a_create_does_not_send_the_credential_to_the_new_location(self):
        output = self.run_handler(synthetic_finding())
        self.assertEqual(self.elsewhere.seen, [], "a request reached the redirect target")
        self.assertEqual(len(self.site_server.seen), 1)
        self.assertTrue(self.site_server.seen[0].startswith("Basic "))
        self.assertEqual(self.record()["status"], "UNCERTAIN")
        self.assertEqual(self.record()["last_jira_error"], "HTTP-302")
        self.assertEqual(self.results(output), [{"action": "uncertain", "ticket": "none"}])


class LogTests(JiraCreatorTestCase):
    """No secret value appears in stdout or stderr, on success or on any error path."""

    def secrets(self):
        auth = b64encode(f"{EMAIL}:{TOKEN}".encode("utf-8")).decode("ascii")
        return [TOKEN, EMAIL, auth, f"Basic {auth}", ERROR_BODY.decode("ascii")]

    def run_capturing(self, *findings):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            output = self.run_handler(*findings)
        return output + errors.getvalue()

    def test_no_secret_in_output_on_any_jira_path(self):
        replies = {
            "timeout": timeout(),
            "http-400": http_error(400),
            "http-503": http_error(503),
            "http-302": http_error(302),
            "non-json-reply-with-token": ok_raw(TOKEN.encode("utf-8")),
            "reply-without-key": ok({"id": "10001"}),
        }
        for name, reply in replies.items():
            with self.subTest(name):
                self.reset_fakes()
                self.jira.script(reply)
                output = self.run_capturing(synthetic_finding())
                for secret in self.secrets():
                    self.assertNotIn(secret, output)

    def test_no_secret_in_output_when_the_token_read_fails(self):
        self.ssm.error = ClientError("AccessDeniedException")
        errors = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(errors):
            with self.assertRaises(ClientError) as raised:
                self.index.handler({"detail": {"findings": [synthetic_finding()]}}, None)
        self.assertEqual(out.getvalue(), "")
        for secret in self.secrets():
            self.assertNotIn(secret, str(raised.exception))
            self.assertNotIn(secret, errors.getvalue())


if __name__ == "__main__":
    unittest.main()
