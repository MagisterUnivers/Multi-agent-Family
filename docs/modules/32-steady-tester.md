# Module 32 — Steady tester: the family stops refusing its tester's right work

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/32-steady-tester`

## Goal

Two trials with planted faults (2026-12-23) showed that the tester tests well: nine faults of nine found, none invented on clean code. What failed was the family around it. In all recorded runs 7 of 40 tester reports were rejected, and none of the seven for a wrong finding. 166 commands were refused for a pipe that was not there, 98 of them the tester's. Each rejection costs a second run, on Opus.

A tester that does what its brief says must not be refused.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **In a git command the guard reads quotes.** `\|`, `;`, `&`, `<`, `>` inside quotes are text. Outside quotes nothing changes, and `(`, `)`, `$'…'` and `$"…"` are refused too. `$(…)` and a backtick are refused in double quotes, where the shell runs them, and allowed in single quotes. A line break is refused everywhere ([MODULE-32](../incidents/MODULE-32.md)). The git options that start a program or write a file are refused in every spelling git takes (`-nO…`, `--open=…`) | `git grep -E "a\|b"` is one plain command, and in the desktop app the children have no Grep or Glob: it is their search. Git passes its arguments to no shell, except through those options, and the guard knew only their full names |
| D2 | **For a `stack.md` command the strict rule stays**: no such character, quoted or not | package managers hand arguments to a shell, some of them with quotes of their own |
| D3 | **A final answer may be wrapped in a code block**, or have a sentence before the block: `family` reads from the `status:` line to the closing fence. The brief says to leave the fence out | the brief itself shows the block inside a fence |
| D4 | **A shortened quote is read as it is meant.** `.headline { … lg:text-3xl }` is proof when both pieces stand in that order in one block of the file. The token's own line (`--space-4: 16px`) may come from another file when the code in the cited file is quoted too | the results were right; only the form of the proof was refused |
| D5 | **A rule of the styleguide against the plan is a `conflict`, not a failure.** The tester writes `- S-GEN-02 — conflict — plan: "<the plan's words>" — <why>` (or names the decision, `D1`). `family` checks that the plan or the brief really says so, tells the human, and tells the reviewer. The verdict can be `pass` | the human approved the plan, and the coder cannot fix the rule without breaking it: a `fail` only costs a fix round |
| D6 | **A test command that ran no tests is no pass.** The tester writes how many tests ran; a report that passes with a test command that ran none is rejected, unless the project has no test files. When it prints nothing, the tester runs it once more with `--no-watchman` if it is jest | in some sessions jest with watchman finds no test, prints nothing and exits 0 |
| D7 | **The brief names what works**: `V1` and `U1` as the only row ids of `measure(…)`, `git ls-files` when Glob is missing, exact quotes from the file that is named, and that a remark is no failure | each of them was a refusal or a rejection |

| D8 | **The page answers `measure(…)` with an object**, not with a text | the browser tool cuts a text at 1,000 characters, about nine rows; the second round of trials lost three answers that way ([MODULE-24](../incidents/MODULE-24.md)) |
| D9 | **A check reads what a line means, not how it is punctuated**: a quote of the plan counts wherever it stands in the line, and a line may sum up measurements by naming their ids | the first version of D5 rejected three right reports for the words after the quote |

## Files

- `plugins/family/lib/roles.py`: `may_run`; `lib/measure.py`: the text about row ids; `lib/values.py`: quotes.
- `plugins/family/bin/family`: reading a final answer, conflicts, the test command, the briefs.
- `plugins/family/agents/tester.md`, `agents/planner.md`, `skills/mom/SKILL.md`, templates `child-brief.md`, `test-report.md`, `test-report-zone.md`.
- `scripts/test_write_guard.py`, `scripts/test_values.py`, `scripts/test_family_cli.py`.

## Done when

- [x] the refused `git grep` commands of the recorded runs pass, and a real pipe, chain, redirection or substitution is refused, in quotes too where the shell would run it
- [x] the rejected reports of the two trials are accepted as they were first written
- [x] a conflict passes only with words the plan or the brief has, and the human and the reviewer hear of it
- [x] a pass with a test command that ran no tests is rejected
- [x] `scripts/check.sh` passes
- [ ] on a real task a tester's round ends without a rejected report and without a false refusal

## Out of scope

- What a model gets wrong by itself: a false finding, a missed one.
- The coder's and reviewer's other refusals (`cat`, `find`, `cd`): their brief already says it (module 20b).
- When Dev Mode is missing, the designer must refuse approximate values: module 26.
