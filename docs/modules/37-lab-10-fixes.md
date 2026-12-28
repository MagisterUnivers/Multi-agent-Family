# Module 37 — The proof counts, not where it stands: fixes after lab-10

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/37-lab-10-fixes`

## Goal

Trial lab-10 (2026-12-28) was a new full task: a supplier's price list to check, confirm, apply, undo and send, with a human who changed their mind three times. The result was right, every planted trap was met, and none of the causes module 36 fixed came back.

The bar fixed before the run was still missed: 7 of 37 reports were refused (19%, at most 10% allowed), all seven by the family's own fault:
- five times, in four rounds, for one row whose value is a file's name: `` the classes `scroll`, `table` of `ProductTable.module.css` ``;
- once more in one of those reports, because a row that names ten places can keep only one measurement;
- once for a change of the human that came while the planner was at work on the change before it;
- once the coder was asked about a data file that the tester's clicks had rewritten.

## Decisions

### The values

| # | Decision | Why |
|---|---|---|
| D1 | **A file's name in a value is said by the code itself**: the line cites that file, or a file it cites names it (an import). | the family took file names out of the line, as places of the proof, and then missed the same name as the value. The tester had proved the row in full |
| D2 | **A name the family cannot find is refused once in a task.** When the file and the code quoted from it stand, the second time the report is accepted, the reviewer is told to look at that row, and the human hears it. Numbers, colours, a value of `none`, a quote that is not in the file, a missing proof and what the page contradicts are refused every time | a check of wording had neither a waiver nor an end. The next form nobody thought of costs one correction, not one in every round |
| D3 | **A row with several places is measured by place**: `V5a`, `V5b`, … count for `V5`, and each has to agree, and one the page did not find leaves the row unproved. The report may have a line for each place or one for the row | an id is there once in a call and the last measurement counted: 24px was measured at seven places, and the row counted as not measured |
| D4 | **An error never replaces a value** measured at the same width | "no visible …" from a wrong selector wiped a good measurement |

### The human's change and the project's data

| # | Decision | Why |
|---|---|---|
| D5 | **The planner answers for the changes its brief had.** One that came while it worked is taken in the next step, by the same planner | the plan was refused for not citing a decision made a minute before |
| D6 | **A change names what the plan still says of the old**: the planner and its critic get the lines of plan.md that hold an amount the human took back | "20%" stayed in three places beside the new "30%". The critic found them, one run later |
| D7 | **A coder answers for what changed since its brief**, not since the last delivery | a fix round's coder had to explain a file it had never touched |
| D8 | **The tester puts the project's data back**: it looks at what the app writes before the first press, and restores it with the project's own command or in the app. The family notes the files outside the plan that differ after a check, tells the human and the next tester, leaves them out of what the coder delivered, and names them at the end. It restores nothing itself: the change may be the human's | the first round's tester did it by itself, the next three left it to the human |

### Smaller

| # | Decision | Why |
|---|---|---|
| D9 | **A rare moment is no excuse.** What breaks a requirement for one second or only after an error is a failure, not a remark | a big price could change without its confirmation while a check was running. The tester saw it twice and called it small; the reviewer found it a round later |
| D10 | **After the parts are merged Mom asks for a restart of the dev server**, without waiting for an answer | the running server held the files from before the merge and answered 500 |
| D11 | A decision that replaces another starts a sentence of its own | "…, а не 30 It replaces D8" |

## Limits

- D2: a wrong name that a tester insists on reaches the reviewer and the human instead of a refusal.
- D3: the family cannot know how many places a row has. The tester names them; one place measured still confirms a row, as before.
- D6 knows amounts with a unit and colours, not words: a renamed button is found by the critic.
- D8: a file outside the plan that the human corrects by hand during a check is told as left changed, and is not noted as the human's fix.
- D8: a file git ignores and a database are not seen by the family. The tester's brief names them, nothing checks it.

## Out of scope

- Spacing asked in lists (seen again in lab-10): the planner's prompts already say otherwise, and it costs an answer, not a report.
- A round for one rule of the styleguide: module 25.

## Files

- `plugins/family/lib/values.py`: D1–D3. `plugins/family/lib/measure.py` (protected, the owner said yes on 2026-12-28): D3, D4.
- `plugins/family/bin/family`: D2, D3, D5–D11.
- `plugins/family/agents/tester.md`, `plugins/family/skills/mom/templates/test-report.md`, `README.md`, `ROADMAP.md`, `CHANGELOG.md`.
- `scripts/test_values.py`, `scripts/test_measure.py`, `scripts/test_family_cli.py`.

## Done when

- [x] the row whose value is a file's name passes in all five refused reports of lab-10 as they were written, and a wrong file or class there is still not taken
- [x] a row with several places is proved by its measurements, and one wrong place fails it
- [x] a change that comes while the planner works costs no refusal and is not lost
- [x] a coder of a fix round is not asked about a file the check before it changed
- [x] `scripts/check.sh` passes
- [ ] a real run: at most 10% of the reports refused, none by the family's own fault
