# Final report: 09 Control Testing and Assessment
Status: draft, not signed. Offline build dated 2026-12-11, by owner takeover (see build issue #283 and epic #37).
Engineer: Faris (builder by takeover, ISSM). Code review: Maria, with Rasheed as backup. Partner: Jason. Build week: Week 3, Nov 2 to 8, 2026 (this offline build ran on 2026-12-11). Jira epic: [GRC-10](https://340collective.atlassian.net/browse/GRC-10).
## 1. Summary
The offline build is the smaller build from the requirements (section 5, item 5), chosen on #95: a sampler and an append-only result recorder, [control_sampler.py](control_sampler.py), with workpapers written by hand from [WORKPAPER-TEMPLATE.md](WORKPAPER-TEMPLATE.md). It runs four commands: `sample` draws a seeded sample for one control and records the seed and a population hash, `redraw` repeats the draw from the stored seed and confirms the same sample, `record` appends one design or operating result to a CSV register without changing earlier rows, and `history` prints every version for a control. A population that cannot be obtained is recorded as `input_unavailable` with its source and reason, and a population with no eligible records as `verified_empty`. Neither can be recorded as a pass. It uses the Python standard library only, makes no network calls, and runs on synthetic fixtures in [examples/](examples/).
The test library, [test_library.json](test_library.json), holds the ten controls from the requirements section 3. Controls mapped from the read-only control matrix:

| Control | ISO 27001:2022 | ASFF `SecurityControlId` |
| --- | --- | --- |
| CT-01 MFA for console users | 8.5 | CCF-IAC-06 |
| CT-02 Privileged access limited | 8.2 | CCF-IAC-16 |
| CT-03 Trail logging and validation | 8.15 | CCF-MON-02 |
| CT-04 Encryption at rest | 8.24 | CCF-CRY-05 |
| CT-05 Configuration recording | 8.9 | CCF-CFG-02 |
| CT-06 Monitoring and findings | 8.16 | CCF-MON-01 |
| CT-07 Change management | 8.32 | CCF-CHG-02 |
| CT-08 Access review | 5.18 | CCF-IAC-17 |
| CT-09 Backup | 8.13 | CCF-BCD-11 |
| CT-10 Incident response readiness | 5.24 | CCF-IRO-04 |

The matrix's ISO column is blank for 8.5, so CT-01 uses the 06 evidence mapping of CCF-IAC-06 to A.8.5. The mapping is a design reference. This build does not show that any control operates.
## 2. Before (manual)
Not measured in this build. The manual process is in [the partner's lab steps](../../non-engineering/Jason-09-Control-Testing/LAB-STEPS.md).
## 3. After (automated)
Nothing runs on a schedule. Each command runs when the assessor calls it. Sampling, redraw and result recording are automated. Workpapers and the report are written by hand. Nobody is notified. The DynamoDB, Step Functions, S3, report builder and SES parts of the design are target design and are not built.
## 4. Metrics
From the builder's tests, run 2026-12-11:
- Unit tests: 18 run, 18 passed (`python3 -B -m unittest discover -s tests -v`). They cover the library against the requirements section 3, seeded redraw, a changed population failing redraw, each sample rule, short populations, `input_unavailable` and `verified_empty`, refusals in `record`, append-only retest history, no overwrite of a sample file, the CT-03 end-to-end run, the synthetic data scan, and output scope.
- CT-03 synthetic run: 5 distinct days drawn from 30 with seed 20261211, and `redraw` printed `reproduced`.
- Time saved, control coverage, findings caught, and time to remediate: not measured. This offline build has no live system and no partner test.
## 5. Evidence
No live evidence exists. The build has no evidence files and no hash manifest. Unit test output and the CT-03 sample and redraw output are pasted into the pull request. Filled workpapers and the live result register stay outside git, in storage that the ISSM names. Git holds synthetic examples only.
## 6. Cost
0 dollars a month against the 10 dollar cap. The build adds no AWS service, template or stack, and makes no AWS call. Test runs cost 0 dollars.
## 7. Test cleanup and handover
Test artifacts: the unit tests write only to temporary folders, and those folders are removed when the tests finish. The manual CT-03 run wrote to `/tmp` and that file was removed. No test data is kept in the repo.
What stays running in the shared system: nothing from this build. No stack, no schedule, no resource. Expected monthly cost: 0 dollars. The deploy and teardown steps in [LAB-STEPS.md](LAB-STEPS.md) are deferred.
## 8. Sign-off
Pending: Jason's RESULTS.md and sign-off on #95.
Sign-off: pending. Partner comment on the Final report item ("Accepted by: Jason", or findings).
Validation: pending. Adam's validation comment on #95, added before merge.
Phase assessment: partner assessed. Jason is both partner and assessor for 09 (requirements section 6), so the phase assessment is marked partner assessed.
