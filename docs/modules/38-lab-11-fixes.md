# Module 38 — Nothing open, nothing shared: fixes after lab-11

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/38-lab-11-fixes`

## Goal

Trial lab-11 (2026-12-28 and 29) was a new full task: a workshop's board instead of its list of orders, with rules, two languages, live data and a supplier's feed. The computer was switched off in the middle, and a new session took the task up. The result was right after one round of the reviewer.

The bar fixed before the run was missed again: 6 of 45 reports were refused (13%, at most 10% allowed; lab-10 had 19%). Four were false and two arguable, and none was about the work itself:
- a plan's source with a remark in brackets behind it was "no source";
- a critic's minor comment had its evidence inside the sentence, not behind a last dash, and a new critic read everything again for it;
- a senior coder's contract outside the plan's Files, with its reason, was refused, though a coder may deviate with a reason;
- the same senior then took the file back as asked, and the family did not read its `- delete:` line: only the human could end it;
- a tester quoted the line that holds a class and did not write the class's name;
- a coder named two new tests under Deviations by their file names, and by their paths a section above.

Four faults cost no report and matter more to whoever relies on the result:
- two testers drove one Chrome tab for 50 seconds, and one closed it under the other;
- a row was passed after two of the three places it stands in; the reviewer found the third;
- `family resume` went on past a question nobody had answered, as far as the family could know;
- four of the five stops before the code asked how something should look, mostly what the project's own style already says.

## Decisions

### What a report is refused for

| # | Decision | Why |
|---|---|---|
| D1 | **Words behind a valid source are a remark**: `D18: "below them 24px" (the row above gives the rest)`. The source and its quote are checked as before | the family asked to put the question to the human, though the source was there |
| D2 | **A critic's comment without a last part counts.** A blocking one needs its evidence somewhere in the line. A critic, an arbiter or a decider whose report was refused corrects it itself (`--again`), as every other child does | one dash cost a second reading of the whole plan |
| D3 | **A contract or a stub outside the plan's Files counts when its line says why.** It is told to the human and stands under Deviations of the joined changes.md, where the reviewer reads it. Tokens and dependencies stay the human's | the rule for one coder and the rule for the cut disagreed |
| D4 | **A child may take back a file made in this run.** `- delete:` is read from split.md and integration.md too. A file that is not in the plan may go when git has no version of it and it was not there before the first coder; the family keeps a copy in the task's `deleted/` folder. One that holds a secret is the human's | there was no legal way out of D3's refusal. The copy, because the family cannot tell a file the human made during the run from one of the child's |
| D5 | **A file's name is enough when only one changed file has it** | the path stood a section above |
| D6 | **A name is said when the cited lines have it**, in a stylesheet with the selector they stand under | the proof was there, the word was not |

### The testers

| # | Decision | Why |
|---|---|---|
| D7 | **Only the tester of the page opens the page.** A part's tester reads the code and says what it leaves to the page. The page's tester opens a tab of its own and names it in every call | the testers of one session share a group of tabs, and a call without a tab takes the first. They also share the project's data |
| D8 | **A row names its places**: `refusal reason (card; order page; mechanic list)`. The tester's brief lists them as `V19a`, `V19b`, `V19c`, and a pass needs each one, by its line, its measurement or its name. A missing one is refused once, then the reviewer and the human hear of it. The critic looks for places the row leaves out | "measure every place" did not say which |
| D9 | A drag is `for the human`; a check that a secret is not in the code is done by its variable's name or its host | the plan asked the tester for the one, and the tester left the other out |

### The human

| # | Decision | Why |
|---|---|---|
| D10 | **`family resume` stops at an open question.** Each question of the planner needs a decision written after it was asked that names it (`- D37 (Q1): …`; `- D37 (Q1): as D36` when an earlier one answers it). The next step names every change that is still open | the state said "goes on" while a question waited; a new session has nothing but that state |
| D11 | **Without a design, the project's own look is the answer.** A new element takes the values of the nearest thing the project has, or its global style, with that file as the source; it is shown with the plan and not asked. Asked is only what departs from the project, or has nothing like it there. With a design or a style table a gap is still a question | a stop for "do links look like all links?" |
| D12 | **A go covers what the human knew when they gave it.** That stays. `family change` now says when an earlier go does not cover the new change, and Mom repeats `--go` only when the human's words mean it, and never runs `resume` on an older yes | Mom went on by the earlier yes, openly, but past the gate |

## Limits

- D4: a file the human made during the run can be named by a child; it is moved to `deleted/`, not lost.
- D6: a class that only another rule on the cited line names counts as said.
- D7 is a rule in the briefs. The guard does not refuse a call without a tab: `lib/roles.py` and the hooks are protected, the owner decides.
- D8: a place that neither the planner nor the critic names is still missed.
- D10: an answer that names no question has to be written once more with its number.

## Out of scope

- The styleguide's rules that coders break though they have it (18 places in this run): module 25.
- The guard for the tester's tab (see Limits).

## Files

- `plugins/family/lib/values.py`: D1, D6, D8. `plugins/family/bin/family`: D2–D12.
- `plugins/family/agents/planner.md`, `tester.md`, `coder.md`, `plugins/family/skills/mom/SKILL.md`, the templates `plan.md`, `questions.md`, `split.md`, `plan-review.md`, `test-report-part.md`.
- `README.md`, `ROADMAP.md`, `CHANGELOG.md`, `scripts/test_values.py`, `scripts/test_family_cli.py`.

## Done when

- [x] the five refused reports of lab-11 that were false, or false in part, pass as they were written, and a false source, quote or name is still refused
- [x] a senior coder can take back a file it made, without the human
- [x] a part's tester is told to leave the page alone, and a row's missing place is named
- [x] `family resume` names the open questions and goes on when each has its answer
- [x] `scripts/check.sh` passes
- [ ] a real run: at most 10% of the reports refused, none by the family's own fault
