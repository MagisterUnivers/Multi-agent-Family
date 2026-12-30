# Module 40 — A right report is taken, a blind test says so: fixes after lab-13

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/40-lab-13-fixes`

## Goal

Trial lab-13 (2026-12-29 and 30) was the biggest task so far: a theatre sells seats, with a hall plan, holds, orders, tickets and a page for the door. The result was right: seats, sums at the old and the new price, numbers, codes, the race of two windows, the lock of the door.

5 of 48 reports were refused (10.4%; the bar is 10%, lab-12 had 11%). Three were wholly false, two mostly:
- the planner's plan, twice: a row with three values and a source for each was asked to have all three in every source; a row that cites a row that cites a row had "no source"; `none` with a reason in words had none either;
- a coder's part: "`HallPlan.tsx` and `.module.css` (new)" did not name the stylesheet. The part's report then went straight to the human, though its coder could have added four words;
- the senior tester failed exactly what the junior had failed, by its row and its file, and the label `Part 2` was missing;
- a tester named the files of every page, and the pages counted as not named.

In that last round the tester could measure nothing. In auto mode a child has to send the family's own measuring script by hand; it doubled the backslashes in it, and the guard refused the copy. The tester then wrote `fail` for three rows it had seen fixed in the code, because the brief said "never `not checked`". One more round followed from that.

What nobody in the family found, or only the reviewer at the end:
- a second press of "Paid, let in" told the guest just let in to go away;
- after "this seat is taken" the hall was not renewed, and nobody said which seat was lost;
- on a phone the answer to a press opened below the screen. The testers had written that they did not see it, and nobody took that up;
- without a connection one of the buttons killed the page, while the owner had asked about another one.

Two stops for the owner had no reason: 8px between a sample and its word, which no row named and which was plainly right; and the start of the coder on top of an uncommitted file. The owner had said yes, but Claude Code's auto mode read `--dirty-ok` as switching off a check.

## Decisions

### The page

| # | Decision | Why |
|---|---|---|
| D1 | **The measuring script has no backslash**, and a copy of it with one level of escaping too much is still understood. What runs is always the family's own text, never the copy's | a model that copies code doubles its backslashes |
| D2 | **A tester that uses the page runs on sonnet**, in a fix round too. The testers that only read stay on haiku | the one that could not copy the script ran on haiku. The improver proposed the same by itself |
| D3 | **What could not be measured is `not checked — not measured: <why>`**, also when it failed on the page before, and only when the page answered nothing in the whole check. The family tells the human which rows to look at | a `fail` that nobody saw cost a round |

### Reports

| # | Decision | Why |
|---|---|---|
| D4 | **The sources of a row prove it together**: each has to be true and to give a part of the value, all of them the whole. A row may cite a row that cites a row, as long as a real source stands at the end. `none` may have its reason in words, two or more | the planner wrote it as a person would |
| D5 | `` `HallPlan.tsx` and `.module.css` `` names two files | the same |
| D6 | **A junior's failure outside its requirements counts as reported when the senior's Failures name its file**, for each of the junior's failures. The label `Part 2` still counts too | the fault was there, better proved than before |
| D7 | **A place is named by the file of its page or component too**, or by a cited component that this page uses: `checkout` by `CheckoutForm.tsx`, and by `Field.module.css`, which `CheckoutForm` uses. A line for several rows (`V19, V21 — pass — …`) counts for each | twelve of thirteen faults |
| D8 | **A part's refused report goes back to its coder first** (`--part n --again`), then to a new one on a stronger model, and to the human after three | what every other role has |

### What a tester looks for

| # | Decision | Why |
|---|---|---|
| D9 | **Four habits on the page**: press twice what writes; after a refusal, see that the page shows what is true now and names what was lost; on a phone, see that the answer to a press is on the screen; when the brief names a lost connection once, think of every action | each was a real fault of lab-13 |
| D10 | **What a junior did not check is handed on by name**: the senior tester's brief lists those lines, and each one ends as seen, or as a step for the human | "I did not see it" was said and lost |
| D11 | **Spacing that no row gives and that no source forbids is a remark**, not a failure of `everything else: none`. With a design it stays a failure | a question to the owner about 8px |

### Words and small things

| # | Decision | Why |
|---|---|---|
| D12 | **`--dirty-ok` is gone.** The human's yes to start on top of uncommitted files is a decision in `brief.md` that names them: `- D3: start on top of `docs/tickets.md``. The family reads it there | a yes that everybody can read later, and no switch that turns off a check |
| D13 | The fix-round limit says how many of the rounds built a change of the human's | "after 4 fix rounds" sounded like four failures |
| D14 | An old failure that a decision already names is not told again | told three times |
| D15 | **Data that git ignores counts as the project's data**: the family compares it before and after a check, and says what stayed changed | two trial holds stayed |

## Limits

- D1: only one level. Any other change to the script is refused as before.
- D3: a page that answered once in the check answers for all: then every row that failed there has to be measured.
- D4: a number may stand elsewhere in a cited file, as before; a quote narrows it.
- D6: the file may be named for another fault. The reviewer reads the junior's report too.
- D7: a component that the page uses says that the place has it, not that nothing on that page overrides it. A measured value still contradicts.
- D9 is text for the tester. No check can tell whether it pressed twice.
- D12: the decision has to say `start on top of`, so that a file named for another reason, or a no, does not count.
- D15: files up to 5 MB with a data ending (`.json`, `.db`, `.sqlite`, `.csv` and the like), outside folders that git ignores whole.

## Out of scope

- Clicks and other widths inside the measuring copy, and `resize_window` for the tester: the owner decides.
- Reviewer zones and a judge: module 25, after a trial within the bar.
- The faults left in the lab's own code.

## Files

- `plugins/family/lib/measure.py`, `plugins/family/hooks/write_guard.py`: D1. Both are protected; the owner said yes on 2026-12-30.
- `plugins/family/lib/values.py`: D4, D7. `plugins/family/bin/family`: D2, D3, D5–D8, D10–D15.
- `plugins/family/agents/tester.md`, `plugins/family/skills/mom/SKILL.md`, `plugins/family/skills/mom/templates/`: D3, D4, D7–D12.
- `README.md`, `ROADMAP.md`, `CHANGELOG.md`, `scripts/test_measure.py`, `scripts/test_write_guard.py`, `scripts/test_values.py`, `scripts/test_trace.py`, `scripts/test_family_cli.py`.

## Done when

- [x] the refused reports of lab-13 pass in every point that was wrong, and keep the points that were right
- [x] no plan or report that an earlier lab accepted is refused by the new checks
- [x] a false source, an unnamed place, a changed script and an unnamed dirty file are still refused
- [x] `scripts/check.sh` passes
- [ ] a real run: at most 10% of the reports refused, none by the family's own fault
