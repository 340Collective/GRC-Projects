# Examples

All files here are synthetic. They exist to test `policy_pipeline.py` offline. They are not 340 Collective policies and not real staff records. Email addresses, if any, use example.com only. The roster holds roles, not names.

| File | Purpose |
| --- | --- |
| synthetic-policy-approved.md | Approved, passes `check` |
| synthetic-policy-draft.md | Draft, passes `check`, cannot be published |
| synthetic-policy-missing-owner.md | No `owner` field, fails `check` |
| synthetic-policy-past-review.md | Next review date is past on 2026-11-27, fails `check` |
| synthetic-roster.txt | Roster for attestation tests |
