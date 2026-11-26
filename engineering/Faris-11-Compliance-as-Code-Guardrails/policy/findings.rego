# Project 11 gate findings (draft, not deployed). REQUIREMENTS.md section 4,
# build requirement 4: failed gate results become Security Hub findings with
# the rule ID, resource, commit and severity.
#
# findings holds one AWS Security Finding Format (ASFF) object per deny entry.
# It is empty unless the input carries deploy.account_id and deploy.commit.
# The examples carry no account ID: a real run adds it to a copy of the gate
# input in /tmp at run time, and the output is never committed. Query, from
# engineering/Faris-11-Compliance-as-Code-Guardrails/:
#   opa eval --format raw -d policy -d exceptions.json -i <input> \
#     'data.guardrails.findings'
# --format raw prints the bare findings array that
# aws securityhub batch-import-findings --findings takes; --format json wraps
# it in a result object.
package guardrails

# Findings import into Security Hub in the GRC region, as the account's own
# product (the ProductArn the BatchImportFindings API expects for that).
partition := "aws"

findings_region := "us-east-1"

findings contains f if {
	acct := input.deploy.account_id
	commit := input.deploy.commit
	acct != ""
	commit != ""
	some d in deny
	now := time.format([time.now_ns(), "UTC", "2006-01-02T15:04:05Z07:00"])
	f := {
		"SchemaVersion": "2018-10-08",
		"Id": finding_id(d, commit),
		"ProductArn": sprintf("arn:%s:securityhub:%s:%s:product/%s/default", [partition, findings_region, acct, acct]),
		"GeneratorId": sprintf("grc-guardrails/%s", [d.guardrail]),
		"AwsAccountId": acct,
		"Types": ["Software and Configuration Checks/Industry and Regulatory Standards"],
		"CreatedAt": now,
		"UpdatedAt": now,
		"Severity": {"Label": d.severity},
		"Title": sprintf("%s %s: gate failed", [d.guardrail, meta[d.guardrail].title]),
		"Description": d.msg,
		"Resources": [object.union({"Type": "Other", "Id": d.target}, finding_resource_region)],
		"Compliance": {
			"Status": "FAILED",
			"SecurityControlId": d.control,
			"RelatedRequirements": meta[d.guardrail].requirements,
		},
		"ProductFields": {
			"grc/guardrail": d.guardrail,
			"grc/commit": commit,
			"grc/stack": stack_name,
		},
	}
}

# Security Hub keeps one finding per Id. GR-01 to GR-06 fail at most once per
# target, so "grc-guardrails/<stack>/<commit>/<GR>/<target>" is unique for
# them. GR-08 fails once per open ingress rule, so one security group can fail
# more than once: its Id adds the SHA-256 of the message, which differs for
# each of those violations.
finding_id(d, commit) := sprintf("grc-guardrails/%s/%s/%s/%s", [stack_name, commit, d.guardrail, d.target]) if d.guardrail != "GR-08"

finding_id(d, commit) := sprintf("grc-guardrails/%s/%s/%s/%s/%s", [stack_name, commit, d.guardrail, d.target, crypto.sha256(d.msg)]) if d.guardrail == "GR-08"

# The resource's Region is the deploy region. It is left out when the input
# has no region, so the GR-06 failure for that input still becomes a finding.
default finding_resource_region := {}

finding_resource_region := {"Region": input.deploy.region}
