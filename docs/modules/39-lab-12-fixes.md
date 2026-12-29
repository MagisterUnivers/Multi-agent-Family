# Module 39 — A value is compared, not its spelling: fixes after lab-12

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/39-lab-12-fixes`

## Goal

Trial lab-12 (2026-12-29) was a new full task: a music school's week plan with moves and make-up lessons, a page for each student, bills and their sending by mail. The owner changed the task twice before the code and once in a fix round, and the run began in a second session. The result was right: every sum, the numbers of the bills, what parents may see.

5 of 46 reports were refused (11%; the bar is 10%, lab-11 had 13%). Four of them were wrong in whole or in part, and all four about the Values table:
- the planner's sources: `.main` of the very file the row cites was "not in it", two quotes side by side were read as one, a value in words was looked for word by word;
- the row `everything else: none` had to have a source, so the planner gave it one that proves nothing. Then a tester failed a padding that the coder had rightly copied from the project's own links, the coder took it out, and in the next round the tester's right pass was refused because the page still had that padding elsewhere. The run stopped at the owner with a question about 8px;
- a place was named by its code inside the row's line (`V5a 16px; V5b not checked`), or in shorter words, and counted as left out;
- a right measurement never confirmed a row whose value is a token's name, and the message gave another reason;
- a quote that ends in `…` was "not in the file" though what stands before the `…` is there;
- in a fix round the brief lets a line stay when its files did not change, and the check refused that line because its measurement was older than the coder's change.

The fifth was a senior coder that left two planned test files out of its contracts.

Four faults cost no report:
- the integration's "Left for the tester" reached no junior tester; the reviewer found one of its three faults again, two rounds later;
- `family change` in a fix round promised to follow the coder's report, and a test comes first;
- the human was asked to restart the dev server while nine testers already used it, though it served the new code;
- a new grid was measured at the one width the owner had named. On a phone its columns are too narrow to read, and nobody said so.

## Decisions

### The Values table

| # | Decision | Why |
|---|---|---|
| D1 | **`everything else: none` needs no source**, and the page never contradicts it: it is the planner's own word, and what the tester measured for it is some element of its choice. Spacing that comes with a project's component the change copies or reuses is no breach of it | a made-up source turned a right style into a failure |
| D2 | **With a file of the project as the source, the numbers, colours and names of the value are looked for, not its words.** A value in words alone needs a quote. A name may be the cited file itself. Every one of several quotes has to be there | the project's own files became the source of looks in module 38, the check was made for tickets |
| D3 | **A row may cite a row that has its value among others** (`--space-3` of `--space-3 --space-4`). `brief (AC11: "…")` is `AC11: "…"` | the value was there |
| D4 | **A token is its value.** The family reads `--space-6: 24px` in the project's stylesheets, and 24px on the page confirms the row. It never contradicts it: then the code has to show the token, as before. A token with two values (a theme) says nothing | nine right measurements in one report proved nothing. Checked against the reports of labs 9 to 12: a contradiction would have refused right ones, where the tester had measured another element |
| D5 | **A place is named by its code anywhere in the row's lines, or by a word only it has**: `(send page)` for `send page left out list` | the proof was there |
| D6 | **A quote may end in `…`.** When a shortened quote is not in the file, the message says that it is shortened | the same row was refused twice for the same reason, which the message hid |
| D7 | **In a fix round a pass stands when the row, the files in its proof and, for a measurement, every file that can change a look are as they were.** The brief lists the rows to prove again | the brief and the check disagreed |

### The run

| # | Decision | Why |
|---|---|---|
| D8 | **A planned file that the senior coder wrote and no part names is a contract.** The family adds it and says so. One that a part names is still refused | one forgotten line, told as two faults |
| D9 | **"Left for the tester" goes into the briefs**: to a part's tester the lines that name its requirements or files, to the tester of the page all of them as scenarios, to the senior tester all of them to settle | a file nobody was told to open |
| D10 | `family change` says the order that follows: the coder's report, a test, then the change | a promise to the human that had to be taken back |
| D11 | **The family asks the page itself after the parts are merged.** It answers: no word to the human. It does not, or with an error: Mom asks for the restart and waits with the testers | the restart would have pulled the page from under the testers |
| D12 | **A new layout is looked at on a phone.** The plan says what it does at 375px, the tester measures a column there | a grid that scrolls inside itself hides its fault from the page's width |
| D13 | **What the human answered is a decision**, also an order inside a question of theirs; a contradiction they settled is written down as one, and the tester does not report it again | "leave that file to me" was lost for a round; one settled contradiction came back three times |
| D14 | The critic looks for two records that would look the same on the screen | two students of one name at one time were never named |

## Limits

- D2: the number may stand elsewhere in the cited file, as before; a quote narrows it.
- D4: `rem` is not turned into pixels; the row then needs its code, as before. A token of a script file (a TypeScript theme) is not read.
- D5: a word such as `page` or `list` names no place.
- D7: a line that stands was proved before a change elsewhere. The tester is told to prove it again when the fix can change it, and the page still contradicts it when it was measured.
- D11: one request to the page's address in brief.md, on this machine only. A page that answers with old code is still found by its tester.

## Out of scope

- The key in the lab's docs stood in two session transcripts, because Mom and the planner read that file. The family wrote it nowhere. The secret guard is protected: the owner decides.
- Reviewer zones and a judge: module 25. One reviewer read this change well.

## Files

- `plugins/family/lib/values.py`: D1–D7. `plugins/family/bin/family`: D1, D4, D7–D11.
- `plugins/family/agents/planner.md`, `tester.md`, `reviewer.md`, `plugins/family/skills/mom/SKILL.md`, the templates `plan.md`, `integration.md`.
- `README.md`, `ROADMAP.md`, `CHANGELOG.md`, `scripts/test_values.py`, `scripts/test_family_cli.py`.

## Done when

- [x] the refused reports of lab-12 pass in every point that was wrong, and keep the points that were right
- [x] no plan or report that an earlier lab accepted is refused by the new checks
- [x] a false source, quote, place or measurement is still refused
- [x] `scripts/check.sh` passes
- [ ] a real run: at most 10% of the reports refused, none by the family's own fault
