# How we work, 7-day build dates, and the final report template (GRC-Projects PR #24)

PR #24 is docs-only. It adds the team working agreement, the 7-day build rule with real dates for P1 to P5, a "where work lives" split between Jira and GitHub, and an 8-heading FINAL-REPORT template. Every project README gets a Week row and every LAB-STEPS file gets a Day 7 step. A third owner commit swaps 07 and 13 between P1 and P2, puts the Timeline and a phase-grouped project map at the top of the root README, and changes sign-off lines to first names. Spec sections 1, 2, 3, and 5 are all in. Section 4 is not touched: no real Jira keys appear, and `GRC-<NN>` placeholders remain. Watch for: the PR body says CODEOWNERS "enforces" review, which contradicts CONTRIBUTING (confirmed). The 07/13 swap puts 13 in P1 before 07's risk register exists, so 13's day-6 acceptance can't exercise that route (likely). Neither one blocks the merge.

**Verdict**: APPROVED

## High-level view

The four root docs agree. README "How we work" and CODE_OF_CONDUCT list the same three channels in the same words, including "LinkedIn messages or group chat" and the rule that no account details, findings, evidence, or credentials go there. They also share the same AI, own-folder, and resume rules. CONTRIBUTING has a shorter mirror and points back to the README. Its LinkedIn line says "nothing sensitive" instead of naming the four categories, which is the one wording gap.

Dates are consistent everywhere. The GOVERNANCE phase table, the README Timeline table, the phase-grouped README project map, engineering/README.md, and the 32 Week rows all use P1 Oct 19 to 25 through P5 Nov 16 to 22, plus a Nov 23 to 25 buffer before Thanksgiving. The 7-day rule and the day-4 at-risk rule (Faris cuts scope or grants one 3-day extension, no weekend catch-up) appear in GOVERNANCE and CODE_OF_CONDUCT. GOVERNANCE also gets the "Where work lives" table, the handoff-document rule, and the sanitized-evidence rule exactly as the spec words them.

FINAL-REPORT.md has exactly the 8 headings in spec order, each with one prompt line. It uses first names only ("Assessed by: Jason") and repeats the data rule. All 16 engineering and 16 non-engineering LAB-STEPS files have a Day 7 section with the spec line. In the engineering files the template path is a relative link, so the rendered text matches the spec.

Scope is clean. Nothing under `infrastructure/` changed, and no code, YAML, JSON, or script files changed. Besides the allowed docs, the only other edits are first-name changes in `.github/PULL_REQUEST_TEMPLATE.md`, `engineering/README.md`, and the uar-simulation README, which the owner asked for. Added lines contain no em or en dashes, emails, or phone numbers.

Two points depart from the spec, and the PR body states both. Rasheed's P3/P4 order follows the merged repo table (09 and the 04 run in P3, 12 in P4), as the spec allows. 07 and 13 are swapped at the owner's later request. The PR body gives the branch protection owner action. Because the PR was rebuilt as #24 against `main`, no retarget note is needed. #23 has a comment pointing to #24.

<details>
<summary>Issues (3)</summary>

1. **PR body overstates CODEOWNERS** - The Branch protection section says "review is enforced by CODEOWNERS", but CONTRIBUTING says the plan does not enforce code owners, and the docs say CODEOWNERS "sets who reviews". Change the PR body to "CODEOWNERS sets who reviews; the team rule enforces it" (confirmed, PR text only).
2. **13 in P1 before 07 exists** - 13 routes findings to 07's risk register, which now lands in P2. Add one line to Rasheed-13 and Jason-13 LAB-STEPS saying the 07 route is checked in P2, so 13's day-6 acceptance doesn't wait on it (likely).
3. **CONTRIBUTING LinkedIn wording** - "Nothing sensitive goes in LinkedIn messages or group chat" should name the categories like the README and CODE_OF_CONDUCT: no account details, findings, evidence, or credentials (confirmed, non-blocking).

</details>

<details>
<summary>Details</summary>

### Channel rules across the four root docs

README, CODE_OF_CONDUCT, and CONTRIBUTING all repeat the Jira, GitHub, and LinkedIn split. README and CODE_OF_CONDUCT use the spec wording almost word for word. CONTRIBUTING reorders it ("Code, templates ... go in GitHub. Handoffs ... go in Jira.") and shortens the LinkedIn rule to "Nothing sensitive goes in LinkedIn messages or group chat." A contributor who only reads CONTRIBUTING doesn't see that findings and evidence count as sensitive. That matters most for findings, which people may not think of as sensitive (confirmed). CODEOWNERS is described as "sets who reviews" in both README and CONTRIBUTING. That's more accurate than the spec's "enforces review", and the PR body explains why. The PR body's own Branch protection paragraph then says "review is enforced by CODEOWNERS", which brings back the claim the docs avoid (confirmed).

### 07/13 swap and the risk-register route

The owner moved 13 BC/DR and IR to P1 and 07 Risk Register to P2. GOVERNANCE (both tables), engineering/README.md, the README Timeline and map, and the Phase and Week rows for Rasheed-07, Rasheed-13, Adam-07, and Jason-13 all show the new order. 12 still comes after 07, 06, and 11. The PR body says 13 routes findings to 07 and that this route is tested once 07 lands, but the LAB-STEPS files don't say so. Jason accepts 13 on day 6 of week 1. Without a note, the acceptance test can fail or stall on a register that doesn't exist yet (likely; this depends on how 13's acceptance criteria refer to the 07 route, which this review did not trace step by step).

### Evidence relied on

This review did not re-run the coder's checks: check_links (839 links, 0 broken at 0cd3d9d), the Timeline vs GOVERNANCE comparison, the Week-row date comparison, the FINAL-REPORT heading check, and `git diff --check`. The coder recorded all of them as passing at the final commit. Spot-checks run here: the Day 7 line in all 32 LAB-STEPS files, the Week and Phase rows for 04, 07, 09, 12, 13, and 00, an empty `infrastructure/` and code diff, no dashes, emails, or phone numbers in added lines, no real Jira keys, and the PR #24 body (base `main`, head 0cd3d9d, OPEN).

</details>

<details>
<summary>File map</summary>

- `README.md`: Timeline table, phase-grouped project map with `GRC-<NN>` epic column, How we work (channels, rules, timeline, weekend git commands, resume use), old section 5 map removed, sections renumbered.
- `GOVERNANCE.md`: phase table with dates, Adam and Jason columns, and buffer row; 7-day build rule; Where work lives; Timeline set to the 3-month dates; 07/13 phase swap; first names in separation-of-duties steps.
- `CODE_OF_CONDUCT.md`: 7-day rule, day-4 rule, channels, AI, own folders, resume use.
- `CONTRIBUTING.md`: How we work section; first names in the review chain.
- `shared/templates/FINAL-REPORT.md`: new 8-heading template.
- `.github/PULL_REQUEST_TEMPLATE.md`, `engineering/README.md`, `engineering/Abdifatah-08-Access-Reviews/uar-simulation/README.md`: first names; phase queue swap in engineering/README.md.
- 32 `LAB-STEPS.md`: Day 7 section.
- 32 project `README.md`: Week row; Phase row for 07 and 13; first-name reviewer rows.

Full diff: `git diff origin/main...feature/how-we-work-final-report` in GRC-Projects.

</details>
