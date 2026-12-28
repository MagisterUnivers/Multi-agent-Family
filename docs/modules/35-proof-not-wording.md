# Module 35 — Proof, not wording: the family stops tripping over its own rules

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/35-lab-8-fixes`

## Goal

A third full route (trial lab-8, 2026-12-23) was built to break the control: a request in words, a key in an untracked file, a plan of four parts, a human who stops, comes back and changes their mind four times. The code came out right: every price, the owner's edits kept, two real bugs found by the children themselves. The way there did not: 12 of 37 reports were rejected, at least 9 of them by the family's own rules, and a real bug a tester saw was lost for a round.

The same kind of rejection had been fixed three times (modules 32, 33, 34). Each fix taught the check the forms one trial had shown, and the next trial brought new ones. So this module changes what is compared, not which forms pass.

## Why it came back

| Seen before | Fixed then by | Why lab-8 hit it again |
|---|---|---|
| a right proof refused for its form | 32 D4, 33 D5, 34 D1: more forms accepted | the check still compared the tester's words with the planner's words. A planner writes a row its own way every time (`left of the column, under the date fields`) |
| "a remark is no failure" | 32 D7 told the tester to keep remarks out of Failures | nothing was said about where a remark goes instead: it went nowhere |
| rejections that alternate | 33 D8: the waiver opens when checks alternate | the senior coder's cut was left out of every waiver, and its two checks contradict each other |
| a press is the human's | 34 D11 | the main path of a form is a press: nobody tried it on the page |

## Decisions

### The tester's proof

| # | Decision | Why |
|---|---|---|
| D1 | **A line is held to what can be compared**: the row's numbers and colours, and the names the code has to carry, which are what the row writes in backticks or in capitals (`text-disabled`, `PRIMARY`). What the row says in plain words is the planner's description: no line has to repeat it. Words in quotes are a text of the page, not a value. An axis is still not its opposite | 17 faults on one right report, twice. `line-through`, measured on two days, was refused for the word `struck` |
| D2 | **A row named in a value is that row**: `V36` alone is V36's value, `none beyond V1` is none, and no line has to say "36" | `V42 … does not say V36` |
| D3 | **A mark in backticks is a file, or code, or what was measured.** A file may be named by its path, by its name alone when one file of the project has it (`globals.css:87`), with one line, a range or several. A selector that was measured (`button[type='submit']`) is never looked for in the file; a rule quoted with its body, or a declaration, is code whatever its selector looks like. A name several files have is refused with those words (`write its path`) | half of the third round's faults were `globals.css:75`, read as a quote of code |
| D4 | **A fault names exactly what is missing**, once per row | "does not say `body-sm text-error`, 4px" when only `4px` was missing |
| D5 | **A later round does not start from nothing.** The tester's and the reviewer's briefs name the files the coder changed since that role's own check before (the family keeps what each one saw). The tester keeps the lines of the report before whose files are not among them, and proves the rest anew | 48 rows were proved three times for fixes of a few lines |

### What a tester sees and nobody hears

| # | Decision | Why |
|---|---|---|
| D6 | **`## Remarks`** in every test report: what looks wrong and fails no check. Before it is a remark the tester follows it to its end: what the user gets. When that breaks a requirement, a criterion or the brief, it is a failure | a junior saw that keys leave the calendar's twelve months. It did not ask what happens then (both month buttons dead) |
| D7 | **Remarks travel**: the senior tester settles every junior's remark (a failure, or a remark with the reason), the coder of a fix round and the reviewer get them in their briefs, and Mom tells the human each one once, when the tester reports | the senior copied it as "no failure", the coder's brief carried failures only, the reviewer found the bug anew one round later |
| D8 | **A failure outside the requirements is a failure.** A junior tester may fail its part without failing a requirement; the senior carries it | a wrong line in a doc could not be reported: the tester turned a passing requirement into a failed one to get through |
| D9 | **The tester may click, type and press keys on a page of this machine** (`lib/roles.py`, the owner's decision of 2026-12-23): left click (double and triple too, with Shift at most), typing, setting a field, one key of the page alone or with Shift; no drag, no right click, no JavaScript but `measure(…)`. The guard lists what may pass, not what may not: the browser takes many names for Cmd, Ctrl and Alt (`command`, `control_l`, `meta_l`). Typed data is made up, and the secret guard reads what is typed as it reads every call. It never presses what the plan marks `for the human`: a press that sends something out of this machine for real, pays, or deletes what cannot be brought back | choosing dates, an empty form and its errors were proved by jsdom only |

### The cut

| # | Decision | Why |
|---|---|---|
| D10 | **A stub is legal**: `- stub: `path` — <what it exports>` under Contracts (the line's first path). The senior writes the signature the other parts need, the one part that names the file builds its body | no text passed: "Contracts does not name it", then "a part names a contract", then the first again |
| D11 | **The human has a way out of a cut that fails**: when the cut was rejected and waits for the human (three times in a row), `family resume <task> --solo` gives the whole plan to one coder, with what the senior wrote so far. It works only at a rejected cut | "The senior coder's checks are never waived", so the task could only stop |

### The key

| # | Decision | Why |
|---|---|---|
| D12 | **"Committed" means the project's history** (`lib/leaks.py`, the owner's decision of 2026-12-23). A part's worktree starts from a commit of the family's own, which holds the human's uncommitted files. The secret guard asks the commit before it. It knows such a copy by its place (`.family/worktrees/<task>/part-<n>`) and by the commit's own sign, because the human's git settings may change the second | an untracked doc with a key was committed in the base of all four parts, and the guard then took the key for a public one |

### Rounds and changes

| # | Decision | Why |
|---|---|---|
| D13 | **A coder of a fix round names what it changed in that round**; the record of the round before is kept as `changes-round-<n>.md` | "changes.md does not name" three contract files the coder never touched |
| D14 | **A change after the code is read by the critic too**, the change alone. The human's go is in their words: after the critic the coder builds | the plan kept 15% in step 1 and said 10% in step 7. The critic had caught the like twice before the code |
| D15 | **`family change … --replaces D13`** marks the decision as replaced in brief.md; **`--go`** records that the human gave the go together with the change. `family change` says what follows | D13 (15%) stood as valid beside D16 (back to 10%); a go given with a change was asked for again |
| D16 | **A later review looks at the fix first.** The review before is kept (`review-round-<n>.md`). Is each finding fixed? Then the files changed since. In the rest only what breaks behaviour, security or the user's data is a finding above nit. The first review names everything it finds | every fresh reviewer found a new small set in old code; each set cost a coder, a full test and a review |

### Said up front

| # | Decision | Why |
|---|---|---|
| D17 | **The planner**: an example of a doc is counted again before it becomes a check; every question in one report; spacing between new elements is one question with the values of the nearest component, never a list per element; a requirement that comes from a decision names it (`R14 (D15)`); the texts a user reads are in the plan | the doc's wrong total was copied as the proof twice; three rounds of questions, eight stops of the human before a page existed |
| D18 | **The coder** lists a text it had to make up under Deviations (`no source: text "…"`); a part's coder reads the unfinished files of a coder before it | texts were invented silently; a draft was overwritten unread after a resume |
| D19 | **Style rules hold for test files** as for any changed file, and the brief says so | three rule failures in tests came up only in the review |
| D20 | **Small things**: a title in Cyrillic keeps its words in the task's id; a row for the rest may name elements before it (`field error and everything else`); the waiting text names the question that is open; a conflict of the plan with a rule is told to the human once; answered questions are kept (`planner/questions-<n>.md`), not overwritten | each cost a run, a repeat or a guess |

## Replay of the saved reports

| Report of trial lab-8 | Faults before | Faults now |
|---|---|---|
| tester, round 2, first report | 13 | 5: what it really left out (a class name, `text-primary`, 4px, 16px, rows it measured and did not find in the code) |
| tester, round 2, second report | 3 | 1: the `text-primary` it still did not name |
| tester, round 3, first report | 17 | 0 |
| tester, round 3, second report | 1 | 0 |

One row of these reports (V20) faults in every replay, with the old check too: the trial's coder changed its file after the reports were saved. It is left out of the counts.

## What it cannot do

- A row in plain words is no longer compared with the tester's words: a tester that proves half of such a row passes the check. The brief asks for every part of a row, and the reviewer reads the code.
- The guard sees a click, not where the page sends it: the hook gets the call, never the tab's address. After a link that leaves this machine the guard still lets the tester click there. What stands then is the browser extension's own permission per site, which asks the human, and the tester's rule to go back at once and say so. `navigate` stays held to this machine.
- A press that pays or sends for real is told from a harmless one by the plan's `for the human` mark and by the tester reading the code behind the button, not by the guard.
- A key that was in an uncommitted file stays in the commit objects of the family's worktrees until git prunes them. They are never pushed.
- Whether a remark is a failure stays a judgement. The rule only makes sure somebody makes it.

## Files

- `plugins/family/lib/values.py`: D1–D4.
- `plugins/family/lib/roles.py`, `lib/leaks.py` (protected, by the owner's decision): D9, D12.
- `plugins/family/bin/family`: D5–D8, D10, D11, D13–D16, D20, the briefs.
- `plugins/family/agents/tester.md` (with `form_input` among its tools), `planner.md`, `coder.md`, `reviewer.md`, `skills/mom/SKILL.md`, templates `test-report*.md`, `split.md`, `plan.md`, `changes.md`.
- `scripts/test_values.py`, `scripts/test_family_cli.py`, `scripts/test_write_guard.py`, `scripts/test_leaks.py`.

## Done when

- [x] the replay above: the three false rejections give no fault; the first report of round 2 keeps only what it really left out
- [x] a wrong number, a missing class and a false quote are refused as before
- [x] a junior's remark reaches the senior tester, the coder, the reviewer and the human
- [x] a stub passes the cut, and a failed cut can go to one coder
- [x] a key in an uncommitted file is refused in a part's worktree
- [x] the tester's click on a page of this machine passes the guard; one with Cmd, a drag and a right click do not
- [x] a fix round's coder names its own files only; a late change goes through the critic
- [x] `scripts/check.sh` passes
- [x] a real run: a tester's fix round ends without a rejected report (lab-9, round 1)
- [x] a real run: the tester clicks through a form on the page (lab-9)

## Out of scope

- Stopping testers that check a value the human has just changed: they finish, and their briefs say what is not built yet.
- A test that joins a form with its server: the plan's Checks decide it, not the family.
- Resume in a new session without the chat: not tried in this trial.
