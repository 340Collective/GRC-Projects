# SCP outline: GR-03 and GR-06

Status: outline only, not deployed. This account is the organization's management account, and SCPs do not apply to it ([shared/access-model/README.md](../../shared/access-model/README.md#known-gaps), Known gaps). Per [REQUIREMENTS.md](../../non-engineering/Adam-11-Compliance-as-Code-Guardrails/REQUIREMENTS.md) section 2, the SCP layer is recorded as planned, and the Rego gate plus the Config rules carry the prevention and detection.

This outline answers build requirement 3 (REQUIREMENTS.md section 4) and acceptance test T4: an SCP that denies the actions in GR-03 and GR-06.

| Statement | Guardrail | What it denies |
| --- | --- | --- |
| `DenyCloudTrailStopAndDelete` | GR-03 (CCF-MON-02) | `cloudtrail:StopLogging` and `cloudtrail:DeleteTrail` on every trail |
| `DenyOutsideApprovedRegions` | GR-06 (CCF-CLD-09) | Every action requested outside us-east-1, except the listed global services |

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyCloudTrailStopAndDelete",
      "Effect": "Deny",
      "Action": [
        "cloudtrail:StopLogging",
        "cloudtrail:DeleteTrail"
      ],
      "Resource": "*"
    },
    {
      "Sid": "DenyOutsideApprovedRegions",
      "Effect": "Deny",
      "NotAction": [
        "iam:*",
        "sts:*",
        "budgets:*",
        "cloudfront:*",
        "route53:*",
        "s3:ListAllMyBuckets"
      ],
      "Resource": "*",
      "Condition": {
        "StringNotEquals": {
          "aws:RequestedRegion": [
            "us-east-1"
          ]
        }
      }
    }
  ]
}
```

The approved region list (us-east-1) is the proposed list in REQUIREMENTS.md GR-06. The ISSM decided on 2026-11-26 that us-east-1 is the approved region ([decision on #207](https://github.com/340Collective/GRC-Projects/issues/207#issuecomment-7185982772)), which answers REQUIREMENTS.md open question 1.

## Compensating controls today

- The permissions boundary in [grc-access-model.yaml](../../infrastructure/cloudformation/grc-access-model.yaml) already denies these actions, for GRC identities only. Its `DenyAuditTampering` statement denies `cloudtrail:Create*`, `Delete*`, `Update*`, `Put*` and `Stop*` (GR-03). Its `DenyOutsideUsEast1` statement denies every action outside us-east-1 except the same global services as above (GR-06).
- The boundary does not cover the management account's other identities. An SCP would cover every identity in a member account, but not the management account.
- The `NotAction` list is copied from the boundary. An SCP for a member account would need AWS's fuller list of global-service exemptions (for example AWS Organizations, Support and the other global services AWS documents for region-deny SCPs), or it would break those services.
