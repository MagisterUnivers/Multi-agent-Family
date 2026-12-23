# Module 33 — Clear rules: a right report passes the first time

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/33-clear-rules`

## Goal

The first full route with a real design (trial lab-1, 2026-12-23) ended well: both planted decisions were asked before the code, every value matched, no false failure in the last verdict. The way there was bad. 9 of 23 reports were rejected, and most of those rejections were about the form of right work: the designer's table came back with 73, 12, 6 and 3 faults, the senior tester's report with 78. The roles got confused because the family's own rules contradicted each other or were written nowhere.

A right report passes the first time. A wrong one costs a correction, not a new run.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The designer's table is read as a person reads it**: the forms of [module 31](31-values.md#the-designers-first-real-table), a CSS declaration is never "only the value", another table under `## Values` is a note, `spacing \| all \| none` is one row for both sides | "stretches" was refused, then `align-self: stretch` was refused too. To please the check the table grew from 77 to 104 rows, many of them `none` with a quote about something else |
| D2 | **The designer's instructions say the rules**: the property's name stays out of the value and is the same at every width, one value per row, no row for a value that never shows | each rule was learned from a rejection |
| D3 | **The page and the table are compared by meaning**: `rgb(17, 136, 204)` is `#1188CC`, `align-self: stretch` measured as `stretch` agrees, what draws nothing is `none`. The same shape with another number or colour (`2px solid` for `1px solid`), or a border where the table says `none`, is a contradiction now | eight rows measured in full were not recognised |
| D4 | **A distance is no contradiction for the border in it.** A `gap` or `inset` that is up to 2px more than the table, or more than nothing where the table says `none`, says neither yes nor no: the code or the property itself has to prove the row. Any other difference still fails | six right rows were called wrong. A tester that listens would have reported six false failures |
| D5 | **One cause is one fault**, with the rows it concerns. `measured` with the code beside it is judged by the code | 36 rows were counted twice |
| D6 | **The tester's brief says when `measured` is enough**, how many rows fit in one call, that a space is measured on the element that has it, and that a desktop scrollbar takes 15px of a phone's width | Mom read the family's source and wrote these rules into the brief herself |
| D7 | **The first rejection goes back to the same child** (`family brief … --again`, sent with SendMessage): it hears only what is wrong and still knows what it read. When it cannot be reached, a new one runs as before. The second rejection takes a new child on a stronger model | every rejection for form cost a fresh run on Opus that read everything again |
| D8 | **The waiver opens when rejections alternate**: when every check of the last rejection has already rejected the child in this streak | four rejections went back and forth between two checks, and the way out never opened |
| D9 | **The human's word settles a failure at once.** After a failed test or review, `family resume <task> --accept "<why>"` goes on without a fix round. For some of the failures the human's decision goes into `brief.md`, and the tester writes `not checked — accepted (D1)` | accepting a value nobody sees was possible only after two more fix rounds |
| D10 | **A quote of the plan counts from three words or twelve characters**, and the message says so | "title as `h2`" has eleven characters |
| D11 | **Figma links are remembered** in `.family/figma-links.md`, with what each one shows; a layer's link is told from its frame's by `sublayer-id` ([MODULE-33](../incidents/MODULE-33.md)). The designer looks there before it asks, and finds out by the frame's width which is the desktop and which the phone | the owner's wish: the links had been given before |
| D12 | **The planner's maps**: how people write a path, and all faults at once ([module 15](15-planner-context.md#what-a-trial-changed)) | two false rejections |
| D13 | **Fewer false notes**: the audit leaves out the task's own files, `node_modules`, the instruction files Claude Code reads by itself and paths it cannot tell apart; a child that went on is one run; a settled conflict is no finding for the reviewer; the brief shows where `--untracked` stands in `git grep` | they fill the inbox the improver learns from. The missing order cost seven failed commands |

## Files

- `plugins/family/lib/values.py`: sources, coverage, what the page says.
- `plugins/family/bin/family`: maps, tables, `--again`, `--accept`, the waiver, the links, the audit, the briefs.
- `plugins/family/agents/designer.md`, `agents/tester.md`, `skills/mom/SKILL.md`, templates `design.md`, `test-report.md`.
- `scripts/test_values.py`, `scripts/test_family_cli.py`.

## Replay of the saved reports

| Report | Faults before | Faults now |
|---|---|---|
| designer, first table | 73 | 24 |
| designer, its other tables | 13, 12, 6, 3 | 1, 0, 4, 0 |
| designer, the accepted table | 0 | 0 |
| senior tester, 103 rows | 78 | 1, for 28 rows that were measured only in part |

The first table's 24 are mostly spaces it does not name; the 4 are one property under two names, which the instructions now rule out.

## Done when

- [x] the replay above
- [x] a wrong value, a false quote and a value the page contradicts are refused as before
- [x] the same child gets only its rejection, and a new one can still take over
- [x] a failure can be accepted right after the report, and not once the coder works on it
- [x] `scripts/check.sh` passes
- [ ] a full route on a real design: the designer and the testers pass without a rejection for form
- [ ] a rejected child is reached with SendMessage in a real run

## Out of scope

- The guard refuses the designer `wait` and clicks in the Layers list: `lib/roles.py` is protected, the owner decides.
- Measuring a phone's width without the scrollbar: `lib/measure.py` is protected too. Until then the tester names the width the page got.
- The tracer (protected) adds up a continued child's tokens from its whole transcript each time, so such a run looks dearer than it was.
- When Dev Mode is missing, the designer must refuse approximate values: module 26.
