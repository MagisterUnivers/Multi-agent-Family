# Module 36 — Nothing leaks, nothing slips: fixes after lab-9

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/36-lab-9-fixes`

## Goal

Trial lab-9 (2026-12-28) was a new full task: a form that writes, a waiting list, a clock change, a paid message, a made-up key in an untracked doc, and a human who changed their mind four times. The code came out right, and the tester's part of module 35 held: 1 of 9 tester reports was refused, and rightly.

The bar fixed before the run was still missed:
- the key landed in three commits of the family's own, and the family had no way to take it out;
- 8 of about 40 reports were refused. Seven of them came from the planner and the cut, and none of the seven found a fault in the work;
- a value that had failed on the page ended as "not checked" one round later, and the verdict `pass` was accepted.

## Decisions

### The key

| # | Decision | Why |
|---|---|---|
| D1 | **An uncommitted file that holds a secret never goes into a part's copy.** The cut of a worktree leaves it out of the base commit, whatever `.env` file and whatever file the secret guard finds a value in. The part's brief names it and says where the original is | `cut_worktree` copied every uncommitted file and committed it: git keeps such an object long after the worktree is gone |
| D2 | **No part builds such a file.** The cut is refused with the way out: under Shared, the senior changes it in the main copy. When a value gets into it after the cut, the part's brief stops and asks the human to take it out | a part that changes a file it does not have cannot be merged |

### The planner and the cut are held to content

| # | Decision | Why |
|---|---|---|
| D3 | **A requirement may cite a decision**, `- R14 (D15) …`, when brief.md lists it. A decision that is not there is refused by its name. Every criterion still needs a requirement of its own | the planner is told to write it so, and the check refused it three times. The improver found the same cause by itself |
| D4 | **A file with a quote of it is a source**: `` `src/Button.tsx:8`: "look = 'primary'" ``. The quote has to stand in the file | the stronger proof was refused, the weaker one (the file alone) was not |
| D5 | **A heading of the wrong level is one fault that names it**: `### Values` for `## Values`. Nothing else is checked until it is right | the rows of Values were read as rows of Reuse: 78 nonsense faults |
| D6 | **A line of the cut names its files before the dash.** After it stands a description: a page address or another file there is no contract and no shared file. A line with no file before its dash is read whole | `/` and `/coordinator` were taken for contracts |
| D7 | **A folder in a step is a place, not a change.** Only files count as what a step changes; the Files table is held as before | "search `src/`" was read as a change of the design tokens |
| D8 | **An extra line among the answers to the critic is allowed.** Every comment still needs its answer | a useful note about a late decision cost a planner's run |
| D9 | **"No new dependency" is no dependency** when an improvement is sized | the improver's own proposal was flagged for it |

### The tester

| # | Decision | Why |
|---|---|---|
| D10 | **What failed is proved again.** The family keeps the requirements and the rows of Values that failed. The next `pass` has to answer each: `not checked` is no answer, unless the human's decision accepts it (`accepted (D5)`). A row that failed on the page has to be measured on the page again. A failure nobody has proved yet stays open through a round that fails for something else. What the human accepts (`family resume … --accept`) is no longer open. The check can be waived like the others, so a page that no longer answers is no dead end | V2 had failed with 32px, was "not checked" one round later, and the report passed |
| D11 | **The brief says what a width does**: any width but the window's own is measured in a fresh copy of the page, where nothing has been clicked or typed. An opened window, a menu or an error is measured without a width | eleven measurements in vain, and the conclusion that "the tool does not see the window" |

### Decisions and evidence

| # | Decision | Why |
|---|---|---|
| D12 | **A decision may be replaced in part.** `family change … --replaces D16` shows what D16 says and asks for `--keeps`: `none`, or what of it still holds. The new decision carries that text, and the old one's mark points to it | D16 held a limit and a sum. Only the limit was taken back, the whole was marked as replaced, and the planner put the wrong sum back into a doc |
| D13 | **A rejected report is kept** in the task folder, `rejected/<n>-<role>/`, with its secrets cleaned. The history names the folder | the child overwrites its file, so the cause of a rejection had to be dug out of transcripts |

## Limits

- The base commits of the parts still hold the human's other uncommitted files until git prunes them. They have no branch and are never pushed.
- A secret the guard does not know (no `.env` file has it and it has no known shape) is not seen here either.
- D6: a contract named only in the description of another file is asked for by name.

## Out of scope

- An opened window at phone width: it needs `resize_window` or clicks inside the measuring copy, both protected. The owner decides.
- A critic for the answers to the planner's own questions (a `family change` has one), and spacing asked in lists: seen again in lab-9, the prompts already say otherwise.
- A failed style rule that names only some of its places: module 25.

## Files

- `plugins/family/bin/family`: D1–D3, D5–D13.
- `plugins/family/lib/values.py`: D4.
- `plugins/family/agents/tester.md`, `skills/mom/SKILL.md`, `skills/mom/templates/plan.md`, `README.md`, `ROADMAP.md`.
- `scripts/test_family_cli.py`, `scripts/test_values.py`.
- No protected file changes.

## Done when

- [x] a key in an untracked doc is in no object of git after the parts are cut and merged
- [x] each form lab-9 refused wrongly passes, and what it stood for is still refused when it is false
- [x] a failed row cannot end as "not checked", or unmeasured, in a pass
- [x] a decision replaced in part keeps the rest in brief.md and in the children's briefs
- [x] the text of a rejected report can be read after the next one
- [x] `scripts/check.sh` passes
- [ ] a real run: no report refused by the family's own fault (lab-10, 2026-12-28: none of these causes came back, others did, see [module 37](37-lab-10-fixes.md))
