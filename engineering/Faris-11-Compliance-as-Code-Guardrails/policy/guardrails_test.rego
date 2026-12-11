# Unit tests for the project 11 guardrail gate (policy/guardrails.rego).
# Run from engineering/Faris-11-Compliance-as-Code-Guardrails/:
#   opa test policy examples -v
# Each examples/ folder loads as data under its folder name, for example
# examples/gr-01-pass/input.yaml as data["gr-01-pass"], so acceptance tests
# T1, T2 and T5 run against the committed example files.
package guardrails_test

import data.guardrails

# The test run date, so the exception expiry checks do not depend on the clock.
fixed_now := time.parse_ns("2006-01-02", "2026-11-20")

# Guardrail IDs the gate denies for an input, with no exception file loaded.
denied(case) := ids if {
	ids := {d.guardrail | some d in guardrails.deny} with input as case
}

# Guardrail IDs the gate denies for an input with an exception list, on the
# test run date.
denied_with(case, exception_list) := ids if {
	ids := {d.guardrail | some d in guardrails.deny} with input as case
		with data.guardrail_exceptions as exception_list
		with time.now_ns as fixed_now
}

# Reasons the gate gives for the exceptions it ignores, on the test run date.
ignored(exception_list) := reasons if {
	reasons := {i.reason | some i in guardrails.ignored_exceptions} with data.guardrail_exceptions as exception_list
		with time.now_ns as fixed_now
}

# Guardrail IDs the gate denies for an input with an exception list, on a run
# date given as YYYY-MM-DD.
denied_on(case, exception_list, date) := ids if {
	now := time.parse_ns("2006-01-02", date)
	ids := {d.guardrail | some d in guardrails.deny} with input as case
		with data.guardrail_exceptions as exception_list
		with time.now_ns as now
}

# Guardrail IDs the gate denies for an input with an exception list, on a UTC
# run time given as RFC 3339.
denied_at(case, exception_list, timestamp) := ids if {
	now := time.parse_rfc3339_ns(timestamp)
	ids := {d.guardrail | some d in guardrails.deny} with input as case
		with data.guardrail_exceptions as exception_list
		with time.now_ns as now
}

# Reasons the gate gives for the exceptions it ignores, on a run date given as
# YYYY-MM-DD.
ignored_on(exception_list, date) := reasons if {
	now := time.parse_ns("2006-01-02", date)
	reasons := {i.reason | some i in guardrails.ignored_exceptions} with data.guardrail_exceptions as exception_list
		with time.now_ns as now
}

# A valid exception for gr-01-fail: all seven fields, expiring within 90 days of
# its approval date.
approved_exception := {
	"guardrail": "GR-01",
	"resource": "grc-example-gr-01/ExampleBucket",
	"reason": "Synthetic exception for the unit tests",
	"owner": "ISSM",
	"approver": "ISSO",
	"approved_on": "2026-11-20",
	"expires_on": "2026-12-31",
}

# T2: each passing example passes the gate.
test_gr_01_pass if denied(data["gr-01-pass"]) == set()

test_gr_02_pass if denied(data["gr-02-pass"]) == set()

test_gr_04_pass if denied(data["gr-04-pass"]) == set()

test_gr_05_pass if denied(data["gr-05-pass"]) == set()

test_gr_06_pass if denied(data["gr-06-pass"]) == set()

test_gr_08_pass if denied(data["gr-08-pass"]) == set()

# T1: each failing example fails on its own guardrail only.
test_gr_01_fail if denied(data["gr-01-fail"]) == {"GR-01"}

test_gr_02_fail if denied(data["gr-02-fail"]) == {"GR-02"}

test_gr_04_fail if denied(data["gr-04-fail"]) == {"GR-04"}

test_gr_05_fail if denied(data["gr-05-fail"]) == {"GR-05"}

test_gr_06_fail if denied(data["gr-06-fail"]) == {"GR-06"}

test_gr_08_fail if denied(data["gr-08-fail"]) == {"GR-08"}

# A valid exception waives the GR-01 failure and is not listed as ignored.
test_valid_exception_waives_gr_01 if {
	denied_with(data["gr-01-fail"], [approved_exception]) == set()
	ignored([approved_exception]) == set()
}

# T5: the committed expired exception no longer waives GR-01.
test_t5_expired_exception_fails_again if {
	t5 := data["t5-expired-exception"].guardrail_exceptions
	denied_with(data["gr-01-fail"], t5) == {"GR-01"}
	ignored(t5) == {"expired"}
}

# REQUIREMENTS.md section 3: 90 days at most, counted from approved_on.
test_exception_over_90_days_ignored if {
	e := object.union(approved_exception, {"expires_on": "2027-03-31"})
	denied_with(data["gr-01-fail"], [e]) == {"GR-01"}
	ignored([e]) == {"expires more than 90 days out"}
}

# REQUIREMENTS.md section 3: the 90 days count from approved_on, not from the run
# date. A 120-day exception is ignored on its approval date and on a later run,
# so a later run cannot accept it without a renewal.
test_exception_120_days_stays_ignored_on_later_run if {
	e := object.union(approved_exception, {"approved_on": "2026-11-20", "expires_on": "2027-03-20"})
	denied_on(data["gr-01-fail"], [e], "2026-11-20") == {"GR-01"}
	ignored_on([e], "2026-11-20") == {"expires more than 90 days out"}
	denied_on(data["gr-01-fail"], [e], "2026-12-20") == {"GR-01"}
	ignored_on([e], "2026-12-20") == {"expires more than 90 days out"}
}

# REQUIREMENTS.md section 3: the approver is a required field.
test_exception_missing_approver_ignored if {
	e := object.remove(approved_exception, ["approver"])
	denied_with(data["gr-01-fail"], [e]) == {"GR-01"}
	ignored([e]) == {"missing field"}
}

test_exception_unparseable_date_ignored if {
	e := object.union(approved_exception, {"expires_on": "2026/12/31"})
	denied_with(data["gr-01-fail"], [e]) == {"GR-01"}
	ignored([e]) == {"unparseable expires_on"}
}

# REQUIREMENTS.md section 3 with approved_on: the 90-day limit needs a valid
# approval date, so an entry without one is ignored.
test_exception_missing_approved_on_ignored if {
	e := object.remove(approved_exception, ["approved_on"])
	denied_with(data["gr-01-fail"], [e]) == {"GR-01"}
	ignored([e]) == {"missing field"}
}

test_exception_unparseable_approved_on_ignored if {
	e := object.union(approved_exception, {"approved_on": "2026/11/20"})
	denied_with(data["gr-01-fail"], [e]) == {"GR-01"}
	ignored([e]) == {"unparseable approved_on"}
}

# An exception applies only from approved_on, inclusive. An exception approved
# after the run date does not waive the failure on that run.
test_exception_approved_after_run_date_not_applied if {
	e := object.union(approved_exception, {"approved_on": "2026-11-28"})
	denied_on(data["gr-01-fail"], [e], "2026-11-27") == {"GR-01"}
	ignored_on([e], "2026-11-27") == {"not yet approved on the run date"}
}

# An exception applies on its expires_on date, inclusive, and not the day after.
test_exception_applied_on_approved_on_and_expires_on if {
	e := object.union(approved_exception, {"approved_on": "2026-11-20", "expires_on": "2026-12-31"})
	denied_on(data["gr-01-fail"], [e], "2026-11-20") == set()
	ignored_on([e], "2026-11-20") == set()
	denied_on(data["gr-01-fail"], [e], "2026-12-31") == set()
	ignored_on([e], "2026-12-31") == set()
	denied_on(data["gr-01-fail"], [e], "2027-01-01") == {"GR-01"}
}

# The run date is UTC, so a run late on expires_on still applies the exception.
test_exception_applied_late_on_expires_on_utc if {
	e := object.union(approved_exception, {"approved_on": "2026-11-20", "expires_on": "2026-12-31"})
	denied_at(data["gr-01-fail"], [e], "2026-12-31T23:59:59Z") == set()
}

# An expires_on earlier than approved_on never applies.
test_exception_expires_before_approved_not_applied if {
	e := object.union(approved_exception, {"approved_on": "2026-11-20", "expires_on": "2026-11-19"})
	denied_on(data["gr-01-fail"], [e], "2026-11-10") == {"GR-01"}
	"expires before approved_on" in ignored_on([e], "2026-11-10")
	denied_on(data["gr-01-fail"], [e], "2026-11-20") == {"GR-01"}
	"expires before approved_on" in ignored_on([e], "2026-11-20")
}

# GR-06 fails closed when the input has no region.
test_gr_06_missing_region_fails if {
	case := {
		"deploy": object.remove(data["gr-06-pass"].deploy, ["region"]),
		"template": data["gr-06-pass"].template,
	}
	denied(case) == {"GR-06"}
}

# GR-08: RDP from ::/0 on a standalone AWS::EC2::SecurityGroupIngress resource.
test_gr_08_rdp_ipv6_standalone_ingress if {
	case := object.union(data["gr-08-pass"], {"template": {"Resources": {"ExampleIngress": {
		"Type": "AWS::EC2::SecurityGroupIngress",
		"Properties": {
			"GroupId": {"Ref": "ExampleSecurityGroup"},
			"IpProtocol": "tcp",
			"FromPort": 3389,
			"ToPort": 3389,
			"CidrIpv6": "::/0",
		},
	}}}})
	denied(case) == {"GR-08"}
}

# GR-08: protocol -1 opens every port, including 22 and 3389.
test_gr_08_all_protocols if {
	case := object.union(data["gr-08-pass"], {"template": {"Resources": {"ExampleSecurityGroup": {"Properties": {"SecurityGroupIngress": [{"IpProtocol": -1, "CidrIp": "0.0.0.0/0"}]}}}}})
	denied(case) == {"GR-08"}
}

# GR-05: stack tags propagate, so a grc-project stack tag satisfies the rule.
test_gr_05_stack_tag_grc_project_passes if {
	case := object.union(data["gr-05-fail"], {"deploy": {"tags": {"grc-project": "11"}}})
	denied(case) == set()
}

# GR-05: AWS Backup plans and vaults keep their tags in BackupPlanTags and
# BackupVaultTags (maps). The gate checks both for the grc-project tag.
test_gr_05_backup_pass if denied(data["gr-05-backup-pass"]) == set()

test_gr_05_backup_fail if {
	denied(data["gr-05-backup-fail"]) == {"GR-05"}
	flagged := {d.resource | some d in guardrails.deny} with input as data["gr-05-backup-fail"]
	flagged == {"ExampleBackupPlan", "ExampleBackupVault"}
}
