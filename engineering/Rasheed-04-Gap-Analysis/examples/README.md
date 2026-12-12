# Examples

All files here are synthetic. They exist to test `gap_scorer.py` offline. None of them is 340 Collective evidence, and none holds a real account, user, or resource name. Real questionnaire answers stay in the scoring run's answers prefix in AWS, not in this repository (REQUIREMENTS.md section 7). The repository holds only the question list below and this synthetic example.

| File | Purpose |
| --- | --- |
| synthetic-control-matrix.csv | Control library in the REQUIREMENTS.md section 5 layout: 18 controls, input IDs, and crosswalk. Stands in for the Internal Auditor's matrix CSV until it lands |
| synthetic-posture.json | One JSON object with one key per posture source. Leaves out `securityhub` and `access_analyzer`, so their inputs score `unavailable` |
| synthetic-answers.json | Questionnaire answers for the six process items, dated 2026-12-11 |

The synthetic posture and answers give 5 Met, 8 Partial, and 5 Not Met controls: 18 of 36 points, 50.0 percent. Each control's Current Status in the CSV is the status these files produce.

## Question list

Each answer states Yes, Partly, or No, the evidence location, and the date checked (YYYY-MM-DD). An answer without named evidence scores Not Met.

| Item | Control | Question |
| --- | --- | --- |
| Q-5.16 | 5.16 Identity management | Are IAM users and groups created only by CloudFormation stacks in this repository? |
| Q-5.18 | 5.18 Access rights | Did an access review run, and were its actions closed? |
| Q-5.19 | 5.19 Supplier relationships | Is the AWS shared responsibility split recorded, and were the AWS compliance reports reviewed? |
| Q-5.23 | 5.23 Cloud services | Are the account guardrails (budget alerts, approved region) agreed and recorded? |
| Q-5.24 | 5.24 Incident management planning | Does an incident response plan exist with roles, escalation, and approval points? |
| Q-5.26 | 5.26 Incident response | Has the incident response plan been exercised in a tabletop or test? |
