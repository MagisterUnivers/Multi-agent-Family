# Module 23 — Learn mode: the human decides every open choice, with Why, Benefit and Cost, and a journal keeps it

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/23-learn-mode`

## Goal

A developer who is learning sees the family's result but not the choices behind it. The owner's idea: a mode for learners. Every choice the code depends on is put to the human as a question, and each option says **Why** and what it brings (**Benefit**). The learner sees how one decision shapes the code.

The owner also wants the answers kept for a while (two weeks) in a place of their own. When a bug appears later, the learner can walk back through the questions and answers and find the answer the bug was born from.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **`learn <task>`**: Mom runs `family route … --learn`. Learn mode cannot be combined with `--auto`, and the decider (module 20) never runs in it | the point is that the human decides |
| D2 | **Questions come from Mom and the planner only.** Mom explains the route: why each role, and what it brings and costs. The planner asks about every choice that is not obvious from the code, not only shared changes (module 15): which component, which pattern, where state lives, what the empty and error states do | the other roles' unknowns depend on the plan, so asking them up front would be about decisions not taken yet |
| D3 | **Every option has `Why:`, `Benefit:` and `Cost:` lines** under it; `Other` has none. In learn mode the CLI rejects an option that lacks one (Strict). Cost is added to the owner's Why and Benefit: with benefits alone every option looks good, and there is nothing to learn | a choice is learned by its trade-off |
| D4 | **Mom asks in chunks** of three to five questions, the ones that shape the code most first. The answers go into `brief.md` as the usual `D<n>`, so every check of modules 15, 19 and 20 stays as it is | the learner is not flooded; the family needs no second answer format |
| D5 | **The coder, tester and reviewer explain after the fact.** In learn mode their main output (`changes.md`, `test-report.md`, `review.md`) gets a `## Decisions I made` section. It lists every choice the plan did not settle, each with Why, Benefit and Cost, or says `none`. The CLI rejects a report without it. The run never stops for them | the learner reads why the code came out this way without paying a stop per role |
| D6 | **The journal**: `.family/journal/<task>.md`. It lives outside the task folder, so it outlives `family done`, and like all of `.family/` it stays out of git. The CLI appends to it at each step: <br>• every round of the planner's questions with their options; <br>• the human's decisions; <br>• the plan's Decision and Files; <br>• each role's `Decisions I made` with the files it changed | one file holds everything needed to walk from a bug back to the answer behind it |
| D7 | **The journal is kept 14 days**: `family new` and `family journal` delete journals older than that. `family journal` lists the journals, and `family journal <task>` prints one. Mom reads it when the human asks why a bug appeared | the owner's two weeks; old journals do not pile up |

## Files this module adds or changes

- `plugins/family/bin/family`: `--learn`, the checks on options and on Decisions I made, the learn notes in the briefs, the journal and `family journal`.
- `plugins/family/skills/mom/SKILL.md`: `learn <task>`, chunks, and reading the journal for a bug.
- `plugins/family/agents/planner.md`, `coder.md`, `tester.md`, `reviewer.md`.
- `plugins/family/skills/mom/templates/questions.md`.
- `scripts/test_family_cli.py`.

## Done when

- [x] `--learn` and `--auto` together are refused
- [x] in learn mode an option without Why, Benefit or Cost is rejected, the questions wait for the human, and the journal has them
- [x] the human's decisions and the plan's Decision reach the journal
- [x] a coder in learn mode without `Decisions I made` is rejected; with it, the journal has its decisions and files
- [x] the journal outlives `family done`, `family journal` lists and prints it, and a journal older than 14 days is deleted
- [x] `scripts/check.sh` passes

## Out of scope

- A quiz: asking the learner afterwards what an answer caused.
- Learn mode for the designer: its choices are Figma's.
