# Examples

All files here are synthetic. They exist to test `control_sampler.py` offline. They are not 340 Collective evidence. Every ID is fictional. The files hold no account IDs, ARNs, user names or emails.

| File | Purpose |
| --- | --- |
| population-ct01-console-users.json | CT-01 population: six fictional console users, two without MFA. No dates, so the sample rule takes all |
| population-ct03-trail-days.json | CT-03 population: one trail record per day for November 2026, log file validation off on one day. Used for the end-to-end run |
| population-ct06-security-hub.json | CT-06 population marked unavailable. The sampler records `input_unavailable` with this reason |
| population-ct09-backup-jobs.json | CT-09 population that is available but holds no jobs. The sampler records `verified_empty` |
| population-ct10-ir-records.json | CT-10 population: three fictional IR records. The sample rule takes one |
