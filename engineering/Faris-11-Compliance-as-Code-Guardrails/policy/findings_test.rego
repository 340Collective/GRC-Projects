# Unit tests for the gate findings (policy/findings.rego).
# Run from engineering/Faris-11-Compliance-as-Code-Guardrails/:
#   opa test policy examples -v
package findings_test

import data.guardrails

# The test run date, so CreatedAt does not depend on the clock.
fixed_now := time.parse_ns("2006-01-02", "2026-11-20")

# The two fields a real run adds to the gate input at run time. The account ID
# is a placeholder; real IDs are never committed.
run_fields := {"deploy": {"account_id": "ACCOUNT_ID_PLACEHOLDER", "commit": "abc1234"}}

findings_for(case) := fs if {
	fs := guardrails.findings with input as case with time.now_ns as fixed_now
}

test_gr_01_fail_gives_one_finding if {
	fs := findings_for(object.union(data["gr-01-fail"], run_fields))
	count(fs) == 1
	some f in fs
	f.GeneratorId == "grc-guardrails/GR-01"
	f.Resources[0].Id == "grc-example-gr-01/ExampleBucket"
	f.Severity.Label == "HIGH"
	f.Compliance.SecurityControlId == "CCF-NET-04"
	f.Compliance.Status == "FAILED"
	f.ProductFields["grc/commit"] == "abc1234"
	f.CreatedAt == "2026-11-20T00:00:00Z"
	endswith(f.ProductArn, ":product/ACCOUNT_ID_PLACEHOLDER/default")
}

test_no_findings_without_account_id if {
	case := object.union(data["gr-01-fail"], {"deploy": {"commit": "abc1234"}})
	count(findings_for(case)) == 0
}

test_no_findings_for_pass_input if {
	count(findings_for(object.union(data["gr-01-pass"], run_fields))) == 0
}

# GR-08 fails once per open ingress rule, so one security group can give
# several findings. Security Hub keeps one finding per Id, so no two findings
# may share an Id.
test_gr_08_findings_do_not_share_an_id if {
	rules := [
		{"IpProtocol": "tcp", "FromPort": 22, "ToPort": 22, "CidrIp": "0.0.0.0/0"},
		{"IpProtocol": "tcp", "FromPort": 22, "ToPort": 22, "CidrIpv6": "::/0"},
		{"IpProtocol": "tcp", "FromPort": 3389, "ToPort": 3389, "CidrIp": "0.0.0.0/0"},
	]
	open_rules := {"template": {"Resources": {"ExampleSecurityGroup": {"Properties": {"SecurityGroupIngress": rules}}}}}
	fs := findings_for(object.union(object.union(data["gr-08-fail"], run_fields), open_rules))
	count(fs) == 3
	count({f.Id | some f in fs}) == count(fs)
}
