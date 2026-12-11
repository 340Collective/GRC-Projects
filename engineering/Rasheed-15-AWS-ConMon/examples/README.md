# Examples
All files here are synthetic. They exist to test `conmon.py` offline. They are not 340 Collective findings or CloudTrail events. They hold no email addresses, account IDs, ARNs or real resource names. Every resource is a role label, such as "the log bucket".
| File | Purpose |
| --- | --- |
| synthetic_events.json | 13 observations from Security Hub, Config and CloudTrail, in date order from 2026-11-20 to 2026-12-05. They open 8 tickets, repeat and then resolve one High finding, include one Low and one Informational finding (digest only), and one CloudTrail event outside the severity table (unmatched). |
