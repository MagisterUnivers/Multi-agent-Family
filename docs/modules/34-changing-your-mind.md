# Module 34 — Changing your mind: the human's change, old failures and proofs in plain words

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/34-lab-7-fixes`

## Goal

A second full route (trial lab-7, 2026-12-23) was a request in words: no ticket, no design, a test that failed before the task, and a human who changed their mind twice. The result was right and every planted trap was passed. 3 of 19 reports were rejected, but two of those were the tester's only two full reports: 9 faults, none about the work.

The family also had no rule for two ordinary things, and Mom had to improvise: the human changes an accepted plan, and the project has a test that was red before.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **A description is proven by its words**, in any order and with any marks, in the line and the code it quotes. The fault names the words that are missing | `= OUTLINE, DEFAULT` was refused for `` `OUTLINE`, size `DEFAULT` ``, and `body text-secondary, left` for the same words in backticks: a mark became a space before the comma |
| D2 | **`unchanged (section padding)` is `unchanged`** wherever the table is read | the planner's check accepted it, the tester's brief said to leave it out, the tester's check asked for it. Two rejections |
| D3 | **The class `cursor-pointer` agrees with a measured `cursor: pointer`** | the page had answered, the check did not hear it |
| D4 | **One row may answer for the spacing of everything else**: `everything else \| spacing \| all \| none beyond the rows above`, and a missing space is one fault with all its elements | 8 faults had one cause; the seven rows that settled them cost the tester seven proofs |
| D5 | **Two quotes of one source joined by a word are two quotes** | `D4: "…" and "…"` was read as one quote that stands nowhere |
| D6 | **What failed before the task is found before the first change.** The coder (the senior one of a big plan) runs the project's checks first and lists what is red under `## Old failures`. The human hears it once; the tester confirms that the change did not touch it, names it in the command's row and may still report `pass` | nobody could know that "`yarn test` passes" was impossible, and with "do not touch it" the tester could never have passed the task |
| D7 | **`family change <task> "<the human's words>"`** records the words as a decision. Before the code: the planner takes them into the plan, the critic reads the change, the human gives the go. After the code: the check that is running ends first, then the planner takes the change into the plan and the coder builds it with whatever failed, in one round. A route without a plan gives the change to the coder; one that neither plans nor builds refuses it | Mom read the CLI's source, found no way, and started a second task: a new planner and a new critic from zero, the old task left open |
| D8 | **A change of the human is no failed round**: it adds a round to the limit and does not move the coder up the models | "homes" instead of "stays" ran on Opus |
| D9 | **A corrected rejection no longer counts for the model**: only the rejections since the role's last accepted report do | one corrected refusal made every later run of the planner dearer |
| D10 | **The child that asked goes on** (`family brief … --again`): after the human's answers, and when the planner answers the critic or takes a change. A new one only when it cannot be reached. Checkers of a change stay fresh | three planners read the whole project to add one row each |
| D11 | **What needs a press is the human's from the start**: the plan's Checks say `for the human: <steps>`, the critic looks for a check the tester cannot do and names every rule the plan's own steps break | the plan promised a look at the pressed button that the guard refuses; the rule the plan broke came up only after the code |
| D12 | **A corrected report's summary says what the report says** | the audit booked "fixed the six faults" on the coder as the reason of a fix round |

## Files

- `plugins/family/lib/values.py`: D1–D5.
- `plugins/family/bin/family`: `change`, old failures, the models, `--again`, the briefs.
- `plugins/family/agents/planner.md`, `agents/coder.md`, `agents/tester.md`, `skills/mom/SKILL.md`, templates `plan.md`, `design.md`, `changes.md`, `split.md`, `test-report.md`.
- `scripts/test_values.py`, `scripts/test_family_cli.py`.

## Replay of the saved reports

| Report of trial lab-7 | Faults before | Faults now |
|---|---|---|
| planner, the rejected table | 11 | 2: a row without a source, and one for all missing spaces |
| planner, the accepted table | 0 | 0 |
| senior tester, the rejected report | 6 | 1: a row that really does not say its variant |
| tester, the two accepted reports | 0 | 0 |

## What a fresh review of the diff changed

- A change made before the coder's first brief on a route without a plan (`tester coder tester`) was closed without a word to the coder.
- A stylesheet the first plan listed as `no token change` stayed locked after a change that needs a token: the check now asks the current plan.
- Old failures were lost when the coder asked something first; a planner's rejected answer hid the change that followed it.
- The wider reading of values let four wrong rows through: a bare number beside a joined quote, `horizontally` for `vertically`, `unchanged, 24px on the phone`, and `everything else` for a property that is no spacing.

## Done when

- [x] the replay above
- [x] a wrong value, a missing word and a false quote are refused as before
- [x] a change before the code goes through the planner, the critic and the human's go
- [x] a change after the code, or during the last child, is one round, with a failure too, and moves no model
- [x] a test that was red before the task blocks no pass, and is told once
- [x] a corrected rejection costs no dearer model
- [x] `scripts/check.sh` passes
- [ ] a real run: the human changes a task before and after the code
- [ ] a real run: the planner goes on after the critic through SendMessage

## Out of scope

- A press in the tester's browser: the guard refuses it (protected, the owner decides).
- Whether an old failure is really old is the tester's judgement by git, not a check of the CLI: the family never stashes the human's code to run it as it was.
- A change of an improvement: its proposal is changed instead.
- A change of a visual value in a route with a designer goes into the plan, not back to the designer, once the code is written.
