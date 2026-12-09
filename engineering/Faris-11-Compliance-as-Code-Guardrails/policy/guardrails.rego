# Project 11 guardrail gate (draft, not deployed). This is the Rego layer of
# non-engineering/Adam-11-Compliance-as-Code-Guardrails/REQUIREMENTS.md,
# section 4 build requirements 1 and 5, for GR-01, GR-02, GR-04, GR-05, GR-06
# and GR-08.
#
# Input: {"deploy": {"region", "stack", "commit", optional "tags"},
# "template": <CloudFormation template with long-form intrinsics>}.
# Data: the reviewed exception file, loaded with -d exceptions.json.
#
# Gate, run from engineering/Faris-11-Compliance-as-Code-Guardrails/:
#   opa eval --fail-defined --format raw -d policy -d exceptions.json \
#     -i <input> 'data.guardrails.deny[_].msg'
# Exit 0 with no output passes. Exit 1 prints one line per failure. Each line
# starts with the guardrail ID, then the logical ID (the stack for GR-06).
package guardrails

# Guardrail metadata. control is the ASFF SecurityControlId (CCF ID) from the
# ASFF control matrix. severity is proposed from Security Hub's severity for
# the closest AWS control and is open for the ISSO. requirements follows the
# matrix RelatedRequirements format: the CCF ID first, then the references in
# REQUIREMENTS.md section 2.
meta := {
	"GR-01": {
		"title": "S3 buckets block public access",
		"control": "CCF-NET-04",
		"severity": "HIGH",
		"requirements": ["CCF-NET-04", "SOC2-CC6.1", "SOC2-CC6.6", "ISO27002-8.3"],
	},
	"GR-02": {
		"title": "S3 buckets are encrypted at rest",
		"control": "CCF-CRY-05",
		"severity": "MEDIUM",
		"requirements": ["CCF-CRY-05", "SOC2-CC6.1", "ISO27002-8.24"],
	},
	"GR-04": {
		"title": "No IAM user has an active access key; humans sign in with MFA (console or aws login)",
		"control": "CCF-IAC-10",
		"severity": "MEDIUM",
		"requirements": ["CCF-IAC-10", "SOC2-CC6.1", "ISO27002-5.17", "ISO27002-8.5"],
	},
	"GR-05": {
		"title": "Every resource carries the grc-project tag",
		"control": "CCF-AST-03",
		"severity": "LOW",
		"requirements": ["CCF-AST-03", "SOC2-CC6.1", "ISO27002-5.9"],
	},
	"GR-06": {
		"title": "Resources deploy only in approved regions",
		"control": "CCF-CLD-09",
		"severity": "MEDIUM",
		"requirements": ["CCF-CLD-09", "SOC2-CC8.1", "ISO27002-5.23"],
	},
	"GR-08": {
		"title": "Security groups do not allow SSH or RDP from anywhere",
		"control": "CCF-NET-04.1",
		"severity": "HIGH",
		"requirements": ["CCF-NET-04.1", "SOC2-CC6.6", "ISO27002-8.20"],
	},
}

# REQUIREMENTS.md section 2, GR-06: "proposed: us-east-1 only, pending ISSM
# confirmation" (section 7, open question 1). The ISSM decided on 2026-11-26
# that us-east-1 is the approved region (#207; finding F7 on #184).
approved_regions := {"us-east-1"}

# REQUIREMENTS.md section 2, GR-05: "Every resource carries a grc-project tag".
# The ISSO decided this on #184 (finding F2, 2026-12-07).
required_tag_key := "grc-project"

# REQUIREMENTS.md section 2, GR-05 ("every resource"): the 17 taggable
# resource types this repo's templates use (from the cfn-lint 1.57.2 resource
# schemas), and the two AWS Backup types, which keep their tags in a map (see
# backup_tags_property). Any other resource that has a Tags property is
# checked too.
taggable_types := {
	"AWS::Athena::WorkGroup",
	"AWS::Backup::BackupPlan",
	"AWS::Backup::BackupVault",
	"AWS::CloudWatch::Alarm",
	"AWS::DynamoDB::Table",
	"AWS::EC2::SecurityGroup",
	"AWS::Events::EventBus",
	"AWS::Events::Rule",
	"AWS::IAM::Role",
	"AWS::IAM::User",
	"AWS::KMS::Key",
	"AWS::Lambda::Function",
	"AWS::Logs::LogGroup",
	"AWS::S3::Bucket",
	"AWS::SNS::Topic",
	"AWS::SQS::Queue",
	"AWS::SSM::Document",
	"AWS::SecurityHub::Hub",
	"AWS::StepFunctions::StateMachine",
}

# AWS Backup plans and vaults keep their tags in a map property of their own,
# not in a Tags list.
backup_tags_property := {
	"AWS::Backup::BackupPlan": "BackupPlanTags",
	"AWS::Backup::BackupVault": "BackupVaultTags",
}

# REQUIREMENTS.md section 2, GR-01: the four S3 public access block flags.
public_access_flags := ["BlockPublicAcls", "BlockPublicPolicy", "IgnorePublicAcls", "RestrictPublicBuckets"]

# REQUIREMENTS.md section 2, GR-08: SSH (22) and RDP (3389) from anywhere.
# ::/0 is the IPv6 form of 0.0.0.0/0.
admin_ports := {22: "SSH (22)", 3389: "RDP (3389)"}

open_cidrs := {"0.0.0.0/0", "::/0"}

# tcp and udp, by name or protocol number.
port_protocols := {"tcp", "udp", "6", "17"}

# REQUIREMENTS.md section 3 names six fields. The gate also requires approved_on,
# because the 90-day limit counts from it. Section 3 does not name it yet.
exception_fields := ["guardrail", "resource", "reason", "owner", "approver", "approved_on", "expires_on"]

# REQUIREMENTS.md section 3: maximum exception duration, counted from approved_on.
max_exception_days := 90

# A missing stack name must not hide violations, so the gate still runs.
default stack_name := "unknown-stack"

stack_name := input.deploy.stack

# GR-06 fails closed: an input with no region is not in an approved region.
default deploy_region := "(not set)"

deploy_region := input.deploy.region

# The exception key and the finding resource ID: "<stack>/<LogicalId>".
target(id) := sprintf("%s/%s", [stack_name, id])

# GR-01: an S3 bucket without all four public access block flags set to true.
violation contains v if {
	some id, r in input.template.Resources
	r.Type == "AWS::S3::Bucket"
	not blocks_public_access(r)
	v := {
		"guardrail": "GR-01",
		"resource": id,
		"target": target(id),
		"msg": sprintf("GR-01 %s: S3 bucket does not set all four PublicAccessBlockConfiguration flags to true", [id]),
	}
}

blocks_public_access(r) if {
	every flag in public_access_flags {
		r.Properties.PublicAccessBlockConfiguration[flag] in {true, "true"}
	}
}

# GR-02: an S3 bucket with no default encryption of SSE-S3 or SSE-KMS.
violation contains v if {
	some id, r in input.template.Resources
	r.Type == "AWS::S3::Bucket"
	not encrypted_at_rest(r)
	v := {
		"guardrail": "GR-02",
		"resource": id,
		"target": target(id),
		"msg": sprintf("GR-02 %s: S3 bucket has no default encryption with AES256 (SSE-S3) or aws:kms (SSE-KMS)", [id]),
	}
}

encrypted_at_rest(r) if {
	some rule in r.Properties.BucketEncryption.ServerSideEncryptionConfiguration
	approved_sse_algorithm(rule.ServerSideEncryptionByDefault.SSEAlgorithm)
}

approved_sse_algorithm(alg) if alg == "AES256"

# aws:kms and aws:kms:dsse
approved_sse_algorithm(alg) if startswith(alg, "aws:kms")

# GR-04: any IAM access key. Only the access key part of the requirement is
# enforced; the MFA sign-in clause (finding F1 on #184) is not checked here.
violation contains v if {
	some id, r in input.template.Resources
	r.Type == "AWS::IAM::AccessKey"
	v := {
		"guardrail": "GR-04",
		"resource": id,
		"target": target(id),
		"msg": sprintf("GR-04 %s: AWS::IAM::AccessKey creates an access key for an IAM user", [id]),
	}
}

# GR-05: a taggable resource without the required tag key. Skipped when the
# stack tags (deploy.tags) carry the key, because stack tags propagate.
violation contains v if {
	not stack_tags_carry_key
	some id, r in input.template.Resources
	takes_tags(r)
	not has_tag_key(resource_tags(r), required_tag_key)
	v := {
		"guardrail": "GR-05",
		"resource": id,
		"target": target(id),
		"msg": sprintf("GR-05 %s: %s has no %s tag", [id, r.Type, required_tag_key]),
	}
}

stack_tags_carry_key if has_tag_key(input.deploy.tags, required_tag_key)

takes_tags(r) if r.Type in taggable_types

takes_tags(r) if r.Properties.Tags

# The tags of a taggable resource: the map property for the AWS Backup types,
# and the Tags property for every other type.
resource_tags(r) := object.get(r, ["Properties", backup_tags_property[r.Type]], []) if r.Type in object.keys(backup_tags_property)

resource_tags(r) := object.get(r, ["Properties", "Tags"], []) if not r.Type in object.keys(backup_tags_property)

# Tags as a list of {Key, Value}.
has_tag_key(tags, key) if {
	is_array(tags)
	some tag in tags
	tag.Key == key
}

# Tags as a map, for example AWS::SecurityHub::Hub.
has_tag_key(tags, key) if {
	is_object(tags)
	key in object.keys(tags)
}

# GR-06: the deploy region is not an approved region. The check goes through
# the region_approved rule so that a missing region fails: an inline
# "not input.deploy.region in approved_regions" is undefined, not true, when
# the region is missing.
violation contains v if {
	not region_approved
	v := {
		"guardrail": "GR-06",
		"resource": stack_name,
		"target": stack_name,
		"msg": sprintf("GR-06 %s: deploy region %v is not an approved region (%s)", [stack_name, deploy_region, concat(", ", approved_regions)]),
	}
}

region_approved if input.deploy.region in approved_regions

# GR-08: ingress from 0.0.0.0/0 or ::/0 that opens port 22 or 3389.
violation contains v if {
	some ingress in ingress_rules
	some cidr_key in ["CidrIp", "CidrIpv6"]
	ingress.rule[cidr_key] in open_cidrs
	opened := [name | some port, name in admin_ports; opens_port(ingress.rule, port)]
	count(opened) > 0
	v := {
		"guardrail": "GR-08",
		"resource": ingress.id,
		"target": target(ingress.id),
		"msg": sprintf("GR-08 %s: ingress from %s allows %s", [ingress.id, ingress.rule[cidr_key], concat(" and ", opened)]),
	}
}

# Inline rules on a security group.
ingress_rules contains {"id": id, "rule": rule} if {
	some id, r in input.template.Resources
	r.Type == "AWS::EC2::SecurityGroup"
	some rule in r.Properties.SecurityGroupIngress
}

# Standalone ingress resources.
ingress_rules contains {"id": id, "rule": r.Properties} if {
	some id, r in input.template.Resources
	r.Type == "AWS::EC2::SecurityGroupIngress"
}

protocol(rule) := lower(sprintf("%v", [rule.IpProtocol]))

# Protocol -1 opens every protocol and every port.
opens_port(rule, _) if protocol(rule) == "-1"

opens_port(rule, port) if {
	protocol(rule) in port_protocols
	port_in_range(to_number(rule.FromPort), to_number(rule.ToPort), port)
}

port_in_range(from, to, port) if {
	from <= port
	port <= to
}

# A port of -1 means every port.
port_in_range(-1, _, _)

port_in_range(_, -1, _)

# REQUIREMENTS.md section 3 and section 4, build requirement 5: exceptions come
# from the reviewed exception file. With no file loaded there are none.
default exceptions := []

exceptions := data.guardrail_exceptions

complete(e) if {
	every field in exception_fields {
		is_string(e[field])
		e[field] != ""
	}
}

expiry_start_ns(e) := time.parse_ns("2006-01-02", e.expires_on)

approved_ns(e) := time.parse_ns("2006-01-02", e.approved_on)

# The expiry date is the last valid day, in UTC.
unexpired(e) if time.now_ns() < time.add_date(expiry_start_ns(e), 0, 0, 1)

# REQUIREMENTS.md section 3: 90 days at most, counted from approved_on. The run
# date does not move the limit, so a later run cannot extend an exception.
within_max_duration(e) if expiry_start_ns(e) <= time.add_date(approved_ns(e), 0, 0, max_exception_days)

# The run date (UTC) must fall between approved_on and expires_on, inclusive.
# approved_on_started compares the run time with midnight UTC of approved_on.
approved_on_started(e) if approved_ns(e) <= time.now_ns()
expires_after_approval(e) if expiry_start_ns(e) >= approved_ns(e)

valid_exception(e) if {
	complete(e)
	approved_on_started(e)
	unexpired(e)
	expires_after_approval(e)
	within_max_duration(e)
}

# Exceptions the gate does not apply, with the reason.
ignored_exceptions contains {"exception": e, "reason": "missing field"} if {
	some e in exceptions
	not complete(e)
}

ignored_exceptions contains {"exception": e, "reason": "unparseable expires_on"} if {
	some e in exceptions
	complete(e)
	not expiry_start_ns(e)
}

ignored_exceptions contains {"exception": e, "reason": "unparseable approved_on"} if {
	some e in exceptions
	complete(e)
	not approved_ns(e)
}

ignored_exceptions contains {"exception": e, "reason": "not yet approved on the run date"} if {
	some e in exceptions
	complete(e)
	approved_ns(e)
	not approved_on_started(e)
}

ignored_exceptions contains {"exception": e, "reason": "expires before approved_on"} if {
	some e in exceptions
	complete(e)
	expiry_start_ns(e)
	approved_ns(e)
	not expires_after_approval(e)
}

# REQUIREMENTS.md section 3: an expired exception fails the build again.
ignored_exceptions contains {"exception": e, "reason": "expired"} if {
	some e in exceptions
	complete(e)
	expiry_start_ns(e)
	not unexpired(e)
}

ignored_exceptions contains {"exception": e, "reason": "expires more than 90 days out"} if {
	some e in exceptions
	complete(e)
	expiry_start_ns(e)
	approved_ns(e)
	not within_max_duration(e)
}

waived(v) if {
	some e in exceptions
	valid_exception(e)
	e.guardrail == v.guardrail
	e.resource == v.target
}

# The gate result: each violation no valid exception waives, with its control
# and proposed severity.
deny contains d if {
	some v in violation
	not waived(v)
	d := object.union(v, {
		"control": meta[v.guardrail].control,
		"severity": meta[v.guardrail].severity,
	})
}
