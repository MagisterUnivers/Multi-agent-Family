# Module 18 — Seniors: one child sees the whole, cheap children build the pieces

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/18-seniors`

## Goal

On a big task, one child carries too much. One coder or one tester holds the whole change in its context: it costs more, and by the fifteenth file it "knows" everything works (bias). Module 13 let cheap coders build parts at the same time, but the planner cut the parts, and nobody owned the seams between them. Two parts could declare the same hook or name a token two ways, and only the reviewer might notice.

The owner's split of the work: the **planner says what** (requirements, Reuse, decisions). A **Senior Coder says how to cut and where the seams are**, because seams show only to someone who reads the code at the level of the implementation. It writes the shared code first, cheap juniors build the parts against it, and it integrates them. A **Senior Tester** runs the project's commands once and proves what crosses parts, while cheap juniors prove each part's requirements.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **A big plan starts with the Senior Coder.** A plan whose Files name 6 or more files sends the coder's first round through three phases: split, build, integrate. Smaller plans keep one coder | at that size two parts of three files each pay for the extra reads; below it one coder is cheaper |
| D2 | **Split** (the coder agent on `sonnet`, its brief says senior). It reads the plan and the code, writes the **contracts** itself (the shared code every part builds on: types, interfaces, token names, hook and component signatures, shared helpers) and writes `split.md`: `## Contracts` names each contract file and what it declares; `## Parts` has one line per part, `- Part 1 (R1, R3): <what> — files: `a`, `b``, naming the plan's requirements the part serves. Or `## Parts` says `none — <why>` and writes no contract: one coder then builds the plan | the contracts exist before any junior starts, so "two parts declared the same hook" cannot happen |
| D3 | **The CLI checks the split** (Strict: retried, never waived): every file the senior changed is a contract named in Contracts and is in the plan's Files; two or more parts, numbered 1, 2, …; each names files; no file in two parts or in a part and the contracts; every part file is in Files; every plan file (not a folder) is in a part or the contracts; a cited requirement exists | nothing is built twice and nothing is left out, before any junior runs |
| D4 | **Build**: module 13's parts, now cut by the senior. One junior coder per part on `haiku`, in parallel worktrees when the copy was clean before the senior, otherwise one after another. A junior reads the contracts (in the main copy: a worktree starts from the last commit and does not have them) and never changes them: a contract file in a part's change is outside its part. *Module 21: the CLI cuts each part's worktree from HEAD plus the main copy's uncommitted files, so parts always run in parallel and have the contracts in their own copy.* | the seams are fixed before the cheap children start |
| D5 | **Integrate** (the senior again, on `sonnet`), after the merge. It checks the seams: duplicate declarations, names that differ between parts, imports between parts and contracts, a contract used differently than it declares. It may run the project's commands from `stack.md`, fixes only seams and writes `integration.md`: `## Seams checked`, `## Fixed` (each file it changed, with why), `## Left for the tester`. The CLI checks that every file it changed since the merge is in the plan's Files and named in Fixed | the one child that cut the work is the one that joins it |
| D6 | **Senior Tester.** When the split's parts cite requirements, the tester's first round runs in two phases. **Juniors**: one tester per part that cites requirements, on `haiku`, all at once in the same copy (they only read), each proving its part's requirements from the plan's Checks and the code, in `test-report-<n>.md` (`## Requirements`, `## Failures`, `## Verdict`). They never run the project's commands. **Senior**: one tester on `sonnet` runs the project's commands once, reads every junior report, proves the requirements no part cites and the scenarios that cross parts, and writes `test-report.md` as today | commands run once, not once per junior (they would fight over the build); each junior sees only its piece, so it does not tire or assume |
| D7 | **A junior's failure stands.** A requirement a junior failed cannot be `pass` in the senior's report: the senior reports it as failed or says how it re-proved it and `fail` stays the verdict | the senior aggregates; it does not smooth over a failure it did not see |
| D7a | A junior tester's rejected report goes back to that tester, up to three times ([module 24](24-tester-zones.md), D9) | it used to stop the whole run at the first one |
| D8 | Fix rounds use one coder and one tester, as before: they fix and re-check what failed, not the whole split. That holds after `family resume` at the fix-round limit too: the round count goes on, because round 0 means the first build | a fix touches few files |
| D9 | **The planner no longer writes Parts.** Module 13's `## Parts` in plan.md is gone; the planner says what, the senior says how to cut | the owner's split of the work |

## Files this module adds or changes

- `plugins/family/bin/family`: the coder's and the tester's phases, `split.md` and `integration.md` checks, junior tester briefs and reports; Parts read from `split.md`.
- `plugins/family/lib/roles.py`: the coder may write `split.md` and `integration.md`, the tester `test-report-<n>.md`.
- `plugins/family/skills/mom/templates/split.md`, `integration.md`, `test-report-part.md` (new); `plan.md` loses Parts.
- `plugins/family/agents/coder.md`, `tester.md`, `planner.md`; `plugins/family/skills/mom/SKILL.md`.
- `scripts/test_family_cli.py`; `README.md`, `ROADMAP.md`, `CHANGELOG.md`; `docs/modules/13-models.md` points D4 here.

## Done when

- [x] a plan of 6 or more files starts the coder as a senior on `sonnet` that writes contracts and `split.md`
- [x] a split with a change outside its contracts, overlapping parts, a part file outside Files, a plan file nobody builds or an unknown requirement is rejected and never waived
- [x] `Parts: none` hands the plan to one coder
- [x] juniors build the parts on `haiku` against the contracts and may not change them; after the merge the senior integrates and writes `integration.md`
- [x] junior testers prove their parts' requirements on `haiku`; the senior tester runs the commands once and writes `test-report.md`; a junior's failure cannot become a pass
- [x] fix rounds use one coder and one tester
- [x] `scripts/check.sh` passes

## Out of scope

- Reviewers in parts (finders on `haiku`, a senior that verifies their findings): module 19 with the plan's critic and arbiter.
- Batches of tickets (`family batch`): one task per ticket, later.
