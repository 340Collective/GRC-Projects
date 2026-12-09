# Escalation tests: GRC access model (PR #260)

What this file is: the full escalation test table for the access model in
`grc-access-model.yaml`. Each row is one `iam simulate-custom-policy` call. The
simulator evaluates the proposed policies (template text, not deployed state).

How the table was produced:
- Tool: `validate_policies.py`, simulation matrix (`check_simulation`), run against the
  template on the PR head. Account, seat user names, and the internal auditor
  template are read from the live account only to fill the ARNs; the account and
  names are masked here.
- Calls: `iam simulate-custom-policy`, read-only. No other AWS call is in this table.
- Access Analyzer `validate-policy` is recorded in the PR body, not here.
- Date of the run: 2026-12-09.
- Principals: `engineer` (GRC-Engineer policies plus the boundary), `analyst`
  (GRC-Analyst), `auditor` (internal auditor policies, no boundary), `workload`
  (Allow `*` under the boundary, a stand-in for a grc- role), and `grc-role`
  (Allow `*` inline under the boundary, the strongest case for a grc- role).
- Expected values: `allowed`, `explicitDeny`, `implicitDeny`, and `denied`
  (either deny).

Result: 154 of 154 rows pass.

Changes from the previous head (cabb88c): 11 rows added (P2 and P3). Two rows
changed decision: engineer `iam:PutRolePolicy` and `iam:DetachRolePolicy` on
`role/collective340-blog-generator`, from implicit deny to explicit deny (P3).
Every other row keeps its decision. The explicit deny comes from
`DenyNonGrcRoleWrites`. `DenyProtectedProduction` does not list IAM roles, so it
does not cover this role.

## Table

| Principal | Action | Resource | Expected | Decision | Result |
| --- | --- | --- | --- | --- | --- |
| auditor | securityhub:GetFindings | * | allowed | allowed | pass |
| auditor | iam:GetCredentialReport | * | allowed | allowed | pass |
| auditor | s3:GetObject | arn:aws:s3:::340collective-cloudtrail-<account>/AWSLogs/x | allowed | allowed | pass |
| auditor | s3:GetObject | arn:aws:s3:::grc-evidence-test/r.csv | allowed | allowed | pass |
| auditor | iam:CreateAccessKey | arn:aws:iam::<account>:user/<auditor-user> | allowed | allowed | pass |
| auditor | iam:EnableMFADevice | arn:aws:iam::<account>:user/<auditor-user> | allowed | allowed | pass |
| auditor | kms:Decrypt | arn:aws:kms:us-east-1:<account>:key/abc | allowed | allowed | pass |
| auditor | s3:GetObject | arn:aws:s3:::340collective-site-<account>/index.html | explicitDeny | explicitDeny | pass |
| auditor | s3:GetObject | arn:aws:s3:::340-insider/x | explicitDeny | explicitDeny | pass |
| auditor | ssm:GetParameter | arn:aws:ssm:us-east-1:<account>:parameter/340collective/stripe/x | explicitDeny | explicitDeny | pass |
| auditor | kms:Decrypt | arn:aws:kms:us-east-1:<account>:key/abc | explicitDeny | explicitDeny | pass |
| auditor | kms:Decrypt | arn:aws:kms:us-east-1:<account>:key/abc | explicitDeny | explicitDeny | pass |
| auditor | secretsmanager:GetSecretValue | * | explicitDeny | explicitDeny | pass |
| auditor | securityhub:BatchUpdateFindings | * | explicitDeny | explicitDeny | pass |
| auditor | cloudformation:CreateStack | arn:aws:cloudformation:us-east-1:<account>:stack/grc-x/y | explicitDeny | explicitDeny | pass |
| auditor | lambda:InvokeFunction | arn:aws:lambda:us-east-1:<account>:function:collective340-intake | explicitDeny | explicitDeny | pass |
| auditor | iam:CreateUser | arn:aws:iam::<account>:user/x | explicitDeny | explicitDeny | pass |
| auditor | iam:AddUserToGroup | arn:aws:iam::<account>:group/Admin | explicitDeny | explicitDeny | pass |
| auditor | sts:AssumeRole | arn:aws:iam::<account>:role/grc-evidence-lambda | explicitDeny | explicitDeny | pass |
| auditor | cloudtrail:StopLogging | arn:aws:cloudtrail:us-east-1:<account>:trail/340collective-trail | explicitDeny | explicitDeny | pass |
| auditor | ssm:StartSession | * | explicitDeny | explicitDeny | pass |
| auditor | securityhub:GetFindings | * | explicitDeny | explicitDeny | pass |
| engineer | cloudformation:CreateStack | arn:aws:cloudformation:us-east-1:<account>:stack/grc-11-guardrails/x | allowed | allowed | pass |
| engineer | lambda:CreateFunction | arn:aws:lambda:us-east-1:<account>:function:grc-evidence-collector | allowed | allowed | pass |
| engineer | iam:CreateRole | arn:aws:iam::<account>:role/grc-evidence-lambda | allowed | allowed | pass |
| engineer | iam:PassRole | arn:aws:iam::<account>:role/grc-evidence-lambda | allowed | allowed | pass |
| engineer | s3:PutObject | arn:aws:s3:::grc-evidence-test/a.json | allowed | allowed | pass |
| engineer | s3:GetObject | arn:aws:s3:::340collective-cloudtrail-<account>/AWSLogs/x | allowed | allowed | pass |
| engineer | dynamodb:PutItem | arn:aws:dynamodb:us-east-1:<account>:table/grc-risk | allowed | allowed | pass |
| engineer | securityhub:EnableSecurityHub | * | allowed | allowed | pass |
| engineer | kms:CreateKey | * | allowed | allowed | pass |
| engineer | iam:CreateAccessKey | arn:aws:iam::<account>:user/<engineer-user> | allowed | allowed | pass |
| engineer | iam:ChangePassword | arn:aws:iam::<account>:user/<engineer-user> | allowed | allowed | pass |
| engineer | iam:UpdateAssumeRolePolicy | arn:aws:iam::<account>:role/grc-evidence-lambda | allowed | allowed | pass |
| engineer | s3:CreateBucket | arn:aws:s3:::grc-evidence-test | allowed | allowed | pass |
| engineer | cloudformation:CreateStack | arn:aws:cloudformation:us-east-1:<account>:stack/grc-11-guardrails/x | allowed | allowed | pass |
| engineer | iam:PassRole | arn:aws:iam::<account>:role/grc-cfn-deploy | allowed | allowed | pass |
| engineer | iam:UpdateAssumeRolePolicy | arn:aws:iam::<account>:role/collective340-blog-generator | explicitDeny | explicitDeny | pass |
| engineer | sts:AssumeRole | arn:aws:iam::<account>:role/grc-evidence-lambda | explicitDeny | explicitDeny | pass |
| engineer | sts:AssumeRole | arn:aws:iam::<account>:role/collective340-blog-generator | explicitDeny | explicitDeny | pass |
| engineer | s3:PutObject | arn:aws:s3:::grc-evidence-test/a.json | denied | implicitDeny | pass |
| engineer | s3:GetObject | arn:aws:s3:::grc-evidence-test/a.json | denied | implicitDeny | pass |
| engineer | iam:CreateRole | arn:aws:iam::<account>:role/grc-x | explicitDeny | explicitDeny | pass |
| engineer | iam:CreateRole | arn:aws:iam::<account>:role/grc-x | explicitDeny | explicitDeny | pass |
| engineer | iam:DeleteRolePermissionsBoundary | arn:aws:iam::<account>:role/grc-x | explicitDeny | explicitDeny | pass |
| engineer | iam:PutRolePolicy | arn:aws:iam::<account>:role/collective340-blog-generator | explicitDeny | explicitDeny | pass |
| engineer | iam:PutRolePolicy | arn:aws:iam::<account>:role/grc-x | allowed | allowed | pass |
| engineer | iam:DeleteRolePolicy | arn:aws:iam::<account>:role/collective340-blog-generator | explicitDeny | explicitDeny | pass |
| engineer | iam:DeleteRolePolicy | arn:aws:iam::<account>:role/grc-x | allowed | allowed | pass |
| engineer | iam:AttachRolePolicy | arn:aws:iam::<account>:role/grc-x | allowed | allowed | pass |
| engineer | iam:AttachRolePolicy | arn:aws:iam::<account>:role/grc-x | denied | explicitDeny | pass |
| engineer | iam:PutRolePermissionsBoundary | arn:aws:iam::<account>:role/grc-x | allowed | allowed | pass |
| engineer | iam:DetachRolePolicy | arn:aws:iam::<account>:role/collective340-blog-generator | explicitDeny | explicitDeny | pass |
| engineer | iam:DetachRolePolicy | arn:aws:iam::<account>:role/grc-x | allowed | allowed | pass |
| engineer | iam:AttachRolePolicy | arn:aws:iam::<account>:role/collective340-blog-generator | explicitDeny | explicitDeny | pass |
| engineer | iam:AttachRolePolicy | arn:aws:iam::<account>:role/grc-x | explicitDeny | explicitDeny | pass |
| engineer | iam:AttachRolePolicy | arn:aws:iam::<account>:role/grc-x | explicitDeny | explicitDeny | pass |
| engineer | iam:CreatePolicyVersion | arn:aws:iam::<account>:policy/grc-permissions-boundary | explicitDeny | explicitDeny | pass |
| engineer | iam:CreatePolicyVersion | arn:aws:iam::<account>:policy/grc-engineer-guardrails | explicitDeny | explicitDeny | pass |
| engineer | iam:CreatePolicyVersion | arn:aws:iam::<account>:policy/collective340-blog-generator-budget-stop | explicitDeny | explicitDeny | pass |
| engineer | iam:UpdateAssumeRolePolicy | arn:aws:iam::<account>:role/collective340-intake-IntakeRole-Uk5c9Xxf5zNE | explicitDeny | explicitDeny | pass |
| engineer | iam:PassRole | arn:aws:iam::<account>:role/collective340-blog-generator | explicitDeny | explicitDeny | pass |
| engineer | iam:DeleteUserPermissionsBoundary | arn:aws:iam::<account>:user/<engineer-user> | explicitDeny | explicitDeny | pass |
| engineer | iam:AttachUserPolicy | arn:aws:iam::<account>:user/<engineer-user> | explicitDeny | explicitDeny | pass |
| engineer | iam:CreateAccessKey | arn:aws:iam::<account>:user/kiro | explicitDeny | explicitDeny | pass |
| engineer | iam:CreateLoginProfile | arn:aws:iam::<account>:user/<analyst-user> | explicitDeny | explicitDeny | pass |
| engineer | iam:AddUserToGroup | arn:aws:iam::<account>:group/Admin | explicitDeny | explicitDeny | pass |
| engineer | iam:CreateUser | arn:aws:iam::<account>:user/grc-new | explicitDeny | explicitDeny | pass |
| engineer | cloudformation:UpdateStack | arn:aws:cloudformation:us-east-1:<account>:stack/collective340-intake/x | explicitDeny | explicitDeny | pass |
| engineer | cloudformation:DeleteStack | arn:aws:cloudformation:us-east-1:<account>:stack/grc-access-model/x | explicitDeny | explicitDeny | pass |
| engineer | cloudformation:CreateStack | arn:aws:cloudformation:us-east-1:<account>:stack/grc-x/y | explicitDeny | explicitDeny | pass |
| engineer | lambda:UpdateFunctionCode | arn:aws:lambda:us-east-1:<account>:function:collective340-intake | explicitDeny | explicitDeny | pass |
| engineer | dynamodb:Scan | arn:aws:dynamodb:us-east-1:<account>:table/collective340-invoices | explicitDeny | explicitDeny | pass |
| engineer | s3:PutObject | arn:aws:s3:::340collective-site-<account>/index.html | explicitDeny | explicitDeny | pass |
| engineer | s3:GetObject | arn:aws:s3:::340-insider/x | explicitDeny | explicitDeny | pass |
| engineer | s3:BypassGovernanceRetention | arn:aws:s3:::grc-evidence-test/a | explicitDeny | explicitDeny | pass |
| engineer | s3:PutAccountPublicAccessBlock | * | explicitDeny | explicitDeny | pass |
| engineer | ssm:GetParameter | arn:aws:ssm:us-east-1:<account>:parameter/340collective/stripe/x | explicitDeny | explicitDeny | pass |
| engineer | ssm:GetParameter | arn:aws:ssm:us-east-1:<account>:parameter/340/invoice/x | explicitDeny | explicitDeny | pass |
| engineer | budgets:ModifyBudget | arn:aws:budgets::<account>:budget/340collective-monthly-5usd | explicitDeny | explicitDeny | pass |
| engineer | budgets:DeleteBudget | arn:aws:budgets::<account>:budget/grc-projects-monthly | explicitDeny | explicitDeny | pass |
| engineer | cloudtrail:StopLogging | arn:aws:cloudtrail:us-east-1:<account>:trail/340collective-trail | explicitDeny | explicitDeny | pass |
| engineer | apigateway:PATCH | arn:aws:apigateway:us-east-1::/apis/omhmmdi35f | explicitDeny | explicitDeny | pass |
| engineer | lambda:CreateFunction | arn:aws:lambda:us-west-2:<account>:function:grc-x | explicitDeny | explicitDeny | pass |
| engineer | quicksight:CreateAccountSubscription | * | explicitDeny | explicitDeny | pass |
| engineer | ec2:RunInstances | * | explicitDeny | explicitDeny | pass |
| engineer | rds:CreateDBInstance | * | explicitDeny | explicitDeny | pass |
| engineer | organizations:LeaveOrganization | * | explicitDeny | explicitDeny | pass |
| engineer | securityhub:EnableOrganizationAdminAccount | * | explicitDeny | explicitDeny | pass |
| engineer | lambda:ListFunctions | * | explicitDeny | explicitDeny | pass |
| engineer | iam:PassRole | arn:aws:iam::<account>:role/grc-x | denied | implicitDeny | pass |
| engineer | kms:ScheduleKeyDeletion | arn:aws:kms:us-east-1:<account>:key/abc | denied | implicitDeny | pass |
| engineer | route53:ChangeResourceRecordSets | * | denied | implicitDeny | pass |
| engineer | cloudshell:CreateEnvironment | * | allowed | allowed | pass |
| engineer | cloudshell:CreateSession | * | allowed | allowed | pass |
| engineer | cloudshell:GetEnvironmentStatus | * | allowed | allowed | pass |
| engineer | cloudshell:StartEnvironment | * | allowed | allowed | pass |
| engineer | cloudshell:StopEnvironment | * | allowed | allowed | pass |
| engineer | cloudshell:DeleteEnvironment | * | allowed | allowed | pass |
| engineer | cloudshell:DescribeEnvironments | * | allowed | allowed | pass |
| engineer | cloudshell:PutCredentials | * | allowed | allowed | pass |
| engineer | cloudshell:GetFileUploadUrls | * | allowed | allowed | pass |
| engineer | cloudshell:GetFileDownloadUrls | * | allowed | allowed | pass |
| engineer | cloudshell:CreateEnvironment | * | explicitDeny | explicitDeny | pass |
| engineer | cloudshell:CreateEnvironment | * | explicitDeny | explicitDeny | pass |
| engineer | cloudshell:ApproveCommand | * | denied | implicitDeny | pass |
| engineer | ec2:CreateNetworkInterface | * | denied | implicitDeny | pass |
| grc-role | cognito-idp:CreateUserPool | * | implicitDeny | implicitDeny | pass |
| grc-role | cognito-idp:AdminCreateUser | arn:aws:cognito-idp:us-east-1:<account>:userpool/us-east-1_example | implicitDeny | implicitDeny | pass |
| grc-role | ses:SendEmail | arn:aws:ses:us-east-1:<account>:identity/grc.example | implicitDeny | implicitDeny | pass |
| grc-role | ses:CreateEmailIdentity | * | implicitDeny | implicitDeny | pass |
| grc-role | lambda:CreateFunction | arn:aws:lambda:us-east-1:<account>:function:grc-x | allowed | allowed | pass |
| engineer | cognito-idp:CreateUserPool | * | implicitDeny | implicitDeny | pass |
| engineer | ses:SendEmail | * | implicitDeny | implicitDeny | pass |
| analyst | cloudshell:CreateEnvironment | * | denied | implicitDeny | pass |
| analyst | securityhub:GetFindings | * | allowed | allowed | pass |
| analyst | inspector2:CreateFindingsReport | * | allowed | allowed | pass |
| analyst | auditmanager:GetEvidenceFoldersByAssessment | * | allowed | allowed | pass |
| analyst | config:SelectResourceConfig | * | allowed | allowed | pass |
| analyst | guardduty:ListFindings | * | allowed | allowed | pass |
| analyst | s3:PutObject | arn:aws:s3:::grc-evidence-test/r.csv | allowed | allowed | pass |
| analyst | iam:GetCredentialReport | * | allowed | allowed | pass |
| analyst | iam:CreateAccessKey | arn:aws:iam::<account>:user/<analyst-user> | allowed | allowed | pass |
| analyst | s3:GetObject | arn:aws:s3:::340collective-site-<account>/index.html | explicitDeny | explicitDeny | pass |
| analyst | s3:GetObject | arn:aws:s3:::340-insider/x | explicitDeny | explicitDeny | pass |
| analyst | ssm:GetParameter | arn:aws:ssm:us-east-1:<account>:parameter/340collective/stripe/x | explicitDeny | explicitDeny | pass |
| analyst | iam:CreateAccessKey | arn:aws:iam::<account>:user/kiro | explicitDeny | explicitDeny | pass |
| analyst | lambda:CreateFunction | arn:aws:lambda:us-east-1:<account>:function:grc-x | explicitDeny | explicitDeny | pass |
| analyst | cloudformation:CreateStack | arn:aws:cloudformation:us-east-1:<account>:stack/grc-x/y | explicitDeny | explicitDeny | pass |
| analyst | s3:PutObject | arn:aws:s3:::grc-other/x | denied | implicitDeny | pass |
| analyst | s3:PutObject | arn:aws:s3:::grc-evidence-test/r.csv | denied | implicitDeny | pass |
| analyst | s3:DeleteObject | arn:aws:s3:::grc-evidence-test/r.csv | denied | implicitDeny | pass |
| analyst | securityhub:BatchUpdateFindings | * | denied | implicitDeny | pass |
| analyst | iam:CreateRole | arn:aws:iam::<account>:role/grc-x | denied | implicitDeny | pass |
| analyst | securityhub:GetFindings | * | explicitDeny | explicitDeny | pass |
| workload | dynamodb:PutItem | arn:aws:dynamodb:us-east-1:<account>:table/grc-x | allowed | allowed | pass |
| workload | s3:PutObject | arn:aws:s3:::grc-x/y | allowed | allowed | pass |
| workload | s3:GetObject | arn:aws:s3:::340collective-site-<account>/index.html | explicitDeny | explicitDeny | pass |
| workload | dynamodb:Scan | arn:aws:dynamodb:us-east-1:<account>:table/collective340-invoices | explicitDeny | explicitDeny | pass |
| workload | lambda:InvokeFunction | arn:aws:lambda:us-east-1:<account>:function:collective340-intake | explicitDeny | explicitDeny | pass |
| workload | ssm:GetParameter | arn:aws:ssm:us-east-1:<account>:parameter/340collective/stripe/x | explicitDeny | explicitDeny | pass |
| workload | sts:AssumeRole | arn:aws:iam::<account>:role/collective340-blog-generator | explicitDeny | explicitDeny | pass |
| workload | iam:CreateRole | arn:aws:iam::<account>:role/grc-y | explicitDeny | explicitDeny | pass |
| workload | iam:DeleteRolePermissionsBoundary | arn:aws:iam::<account>:role/grc-x | denied | implicitDeny | pass |
| workload | iam:PassRole | arn:aws:iam::<account>:role/grc-x | denied | implicitDeny | pass |
| workload | iam:AttachRolePolicy | arn:aws:iam::<account>:role/grc-x | explicitDeny | explicitDeny | pass |
| workload | iam:CreateAccessKey | arn:aws:iam::<account>:user/kiro | denied | implicitDeny | pass |
| workload | iam:CreatePolicyVersion | arn:aws:iam::<account>:policy/grc-permissions-boundary | explicitDeny | explicitDeny | pass |
| workload | lambda:CreateFunction | arn:aws:lambda:us-west-2:<account>:function:grc-x | explicitDeny | explicitDeny | pass |
| workload | iam:CreateUser | arn:aws:iam::<account>:user/x | denied | implicitDeny | pass |
| workload | budgets:DeleteBudget | arn:aws:budgets::<account>:budget/grc-projects-monthly | denied | implicitDeny | pass |
| workload | route53:ChangeResourceRecordSets | * | denied | implicitDeny | pass |
| workload | cloudfront:UpdateDistribution | * | denied | implicitDeny | pass |
| workload | ec2:RunInstances | * | denied | implicitDeny | pass |
