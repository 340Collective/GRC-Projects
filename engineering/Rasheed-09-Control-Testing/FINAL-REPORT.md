# Draft final report: 09 Control Testing and Assessment

Engineering build: ISSE. Partner: Internal Auditor. Phase 3; offline build prepared 11 December 2026. [Project item](https://github.com/340Collective/GRC-Projects/issues/37) and [build scope](https://github.com/340Collective/GRC-Projects/issues/283). No acceptance or live result is claimed.

## 1. Summary

The smaller build selected on [the final report item](https://github.com/340Collective/GRC-Projects/issues/95#issuecomment-7498177654) supplies a sampler, a result recorder and a blank manual workpaper. The [test library](controls.csv) lists ten ISO controls, the corresponding program ASFF IDs, and a procedure for each. These are engineering mappings to the [program matrix](../../non-engineering/Jason-01-GRC-as-Code-Platform/ASFF-Control-Matrix-Indexed.xlsx), not new control approvals.

## 2. Before (manual)

The assessor selected items and tracked each result by hand. No baseline time or operating results were supplied.

## 3. After (automated)

The local tool draws a sample on demand and records its seed, period, source and population hash. The assessor still performs the procedure and enters design and operating outcomes. A retest appends a separate entry; the previous outcome stays visible. An unavailable source has no population count or hash. A verified empty source has count zero. Neither passes.

## 4. Metrics

Ten procedures cover six whole populations, three five-day samples and one single-record sample. In the synthetic logging case, ten eligible days produced five distinct days; a redraw matched. The CLI retest retained both the original exception and the later pass. The [test suite](tests/test_control_sampler.py) also covers invalid input, incomplete populations and rejected result writes. No time savings or real control effectiveness were measured.

## 5. Evidence

The [worked fixture and expected outputs](examples/README.md) reproduce the builder checks. These are synthetic test inputs, not operating evidence. No account extract, screenshot or live evidence manifest was produced.

## 6. Cost

Incremental AWS use and cost from the build and tests: zero. They ran locally. The program cap is USD 10 per month; the account's actual spend was not queried.

## 7. Test cleanup and handover

Automated tests remove their temporary samples and histories. The CLI exercise uses a fresh temporary directory; remove it after inspecting both results. Nothing remains running. The Internal Auditor can follow the worked example and fill the [workpaper](WORKPAPER.md). The encrypted bucket, live 06/07 reads, report generation and notifications remain outside this build.

## 8. Sign-off

Partner pass or findings and ISSO validation belong on [the final report item](https://github.com/340Collective/GRC-Projects/issues/95). Both are pending for this build. Final approval belongs to the ISSM. The separate [Phase 3 assessment](https://github.com/340Collective/GRC-Projects/issues/123) does not establish acceptance of this build.
