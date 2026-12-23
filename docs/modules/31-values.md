# Module 31 — Values: every visual value has a source before the code, and a result after it

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/31-values`

## Goal

A spacing of 16px between a heading and its text looked right and was in no design: the style table did not have it, and nobody saw the gap. The designer wrote sizes as free text, where a missing value does not show, and the tester proves requirements, not values.

The owner's question: would a check of every value add hallucinations? It would, if the tester had to collect the values after the code: an empty place is easy to fill with a likely number. So the values are written down **before** the code, each with a source that can be checked, and the tester only compares.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **A Values table**: `V1 \| element \| property \| at (width) \| value \| source`. In `design.md` when the route has a designer (instead of Spacing and layout), in `plan.md` otherwise, when the plan touches a stylesheet or markup file; `none — <why>` when no visual value changes | one place, written by the child that reads the source; a backend task pays nothing |
| D2 | **Every value quotes its source**, first match wins: the brief (`AC6: "…"`, `brief: "…"`), the Figma layer (`figma 12:34: "…"`), the code today (`` `src/a.css:12` ``, only for what stays as it is: in a trial the planner took the old space under a heading for the space to a new element), the human's decision (`D2`), or another row with the same value (`V1`). The CLI looks the quote up in the brief and the file, and the value in the quote. A quote that is only the value (`"16px"`) is refused | an invented value has no quote |
| D3 | **A value the style table leaves out is not "unchanged"**: the next source is read | this is how the 16px got in |
| D4 | **No source: a question, never a guess.** The planner or designer reports `needs-human` with its proposal; the answer comes back as a decision | the value is the human's choice |
| D5 | **When two sources differ**, the first wins and the row ends with `; conflict: <the other source>`. The CLI names those rows, and Mom shows them | no silent choice |
| D6 | **Every element says its `space above` and `space below`, at every width the table uses**, or `spacing \| all \| unchanged` | an empty cell shows; a sentence that is not there does not |
| D7 | **The tester gives every row a result**: `- V1 — pass — `file:line` — `the code` = value`. The CLI checks that the quoted code is in that file and that the line states the value. A failed row fails the run | the tester's own invention is caught the same way |
| D8 | **A pass means "the code says so", not "measured on the page"** | another rule can still override the value. *Since module 24 the tester measures the page, when the brief names it* |
| D9 | Sources and quotes are `Strict` (no waiver); a missing spacing row or width may be waived | an invented value must not pass; a rule about completeness may misfire |

## What it cannot do

- The CLI cannot open Figma: a quote from the Inspect panel is checked against the value, not against Figma. A misread layer with an honest quote passes; the designer's critic (module 26) is for that.
- Modes without a planner and a designer (`fix`, `check-fix`) have no table.
- Whether a value from the code belongs to something that stays as it is, only the prompts and the plan's critic can say.
- An element nobody listed is not missed by the CLI. The plan's critic looks for those.

## Trials

Dry runs in a throwaway project on 2026-12-23, one or two per case, with a ticket whose style table has no spacing around a new subheading, and code with two wrong values:
- the planner (Sonnet) asked for the missing spacing instead of filling it. In the first run it took one of the two from the code around another element; after the rule in D2 it asked for both;
- it quoted the ticket as `"40px"`, which proves nothing about the element: such a quote is now refused;
- the tester (Haiku) found both wrong values and changed nothing in the table. The first proof rule refused its correct report, because it quoted a rule together with its token: one quote that is in one of the named files is enough now.

### The designer's first real table

A right table of 77 rows was rejected with 73 faults, nearly all about how a row was written. The check now reads:

- several sources in one cell with `; ` between them. One that proves the value is enough, but a false quote is still a fault, and so is a brief or Figma quote with another number: that is a conflict, and the row has to say so;
- a decision with its words (`D1: "…"`), and several Figma layers in one source;
- CSS in words (`column, centred`), and a quote of pasted CSS with declarations left out, as long as each piece stands in one line of the brief and in order;
- an absence, where there is no text to quote (`figma 12:34: last child, no padding`);
- `space above and below` as two properties, and no spacing for an element that is not there or that stays as it is.

Numbers and colours are as strict as before: each one has to stand in the source.

## Files this module adds or changes

- `plugins/family/lib/values.py`: the table, its sources and the tester's results.
- `plugins/family/bin/family`, `lib/roles.py`: the checks, the briefs' notes, the line about conflicts.
- `plugins/family/skills/mom/templates/`: `brief.md` (Style values), `plan.md`, `design.md`, `test-report.md` (Values).
- `plugins/family/agents/`: planner, designer, coder, tester, reviewer (the critic); `skills/mom/SKILL.md`.
- `scripts/test_values.py`, `scripts/test_family_cli.py`, `scripts/check.sh`.

## Done when

- [x] a value without a source, with a quote that is not in the brief, or that is not in its own quote is rejected
- [x] an element without its spacing above or below, or without a width the table uses, is rejected
- [x] a plan that touches a stylesheet or markup file needs the table or `none — <why>`; one with a designer, or without such a file, does not
- [x] the tester must give every row a result; a pass whose code is not in the file is rejected
- [x] a conflict is named to Mom
- [x] `scripts/check.sh` passes
- [ ] a real UI task with Figma and the designer: the table is complete, and its cost in tokens is known

## Out of scope

- Measuring the page in a browser: built in [module 24](24-tester-zones.md).
- Checking the designer against Figma (module 26).
