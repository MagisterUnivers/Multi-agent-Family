# Module 16 — Acceptance: the ticket's criteria reach the test, word for word

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/16-acceptance`

## Goal

A task's criteria travel through three hands: Mom retells the ticket as a definition of done, the planner turns that into requirements `R1…Rn`, and the tester proves the requirements. The CLI checks only the last link, so a criterion that Mom or the planner drops or narrows disappears silently: the tester proves every `R`, the reviewer checks scope against the `R`s, and nobody compares them with the ticket. Without a planner (`fix`, `review-fix`) no one checks the criteria were covered at all.

The family's own quality bar (reuse what exists, tokens only, the styleguide, no leftovers: modules 9 and 15) is also nowhere a task's criterion. The owner wants it checked on every task, but outside the ticket's criteria, so that it never blocks the tester.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The ticket's acceptance criteria, word for word.** `brief.md`'s **Acceptance criteria** lists them as `- AC1 …`, copied from the ticket without retelling, with the ticket's link in Links. A task without a ticket takes the human's own words, marked `(from the human)`. It replaces the definition of done; an older brief's **Definition of done** is still read | the owner: no retelling; a criterion is checked in the words the ticket's author used |
| D2 | **`family route` refuses a route with a planner, a coder or a tester while the brief has no `AC`** | without criteria there is nothing to plan, build or test against |
| D3 | **Every requirement cites its criteria**: `- R1 (AC1, AC2) …`, or `(implied)` for one the brief clearly implies but does not state. Every `AC` is covered by at least one requirement; a cited `AC` must exist. Never waived (module 15's `Strict` scope checks) | a dropped or invented criterion shows at once, before any code |
| D4 | **The family's own criteria: Quality, `Q1…Qn`.** Every plan has a **Quality** section: what this task must keep by the family's rules, from the styleguide, the project's rules, the Reuse table and the maps (`Q1 the red comes from --color-danger, no hard-coded colour`, `Q2 Hero stays a BlockRenderer block`, `Q3 nothing duplicated or left over`). They are not the ticket's criteria and never the tester's | the owner: our own logic is checked on every task, outside the criteria, without blocking the tester |
| D5 | **The coder checks itself against Quality** before it reports; a `Q` it could not keep is a Deviation in `changes.md` | the cheapest place to keep a `Q` is where the code is written |
| D6 | **The reviewer judges Quality**: `review.md` gets a **Quality** section with one line per `Q`, `- Q1 — pass\|fail — evidence`. A failed `Q` needs a finding above nit, so the verdict is `changes` and a fix round follows. The reviewer reads the brief's `AC`s word for word: a criterion the change does not meet is a `scope` finding, even when the plan's `R` missed it | an independent check of our own bar; the ticket's words catch a planner's slip |
| D7 | **The tester proves the criteria**: one result per `R` with a plan, as before (each `R` leads to its `AC`s); one result per `AC` without a plan. The tester never judges a `Q` | the tester answers "does it do what the ticket asks", nothing else |
| D8 | **Mom** copies the criteria from the ticket (through the Atlassian connector when it is there, otherwise from what the human pastes) and shows them with the route; after the plan she shows the implied requirements and the Quality list with the Decision | the human sees early what will be checked, and against what |

## Files this module adds or changes

- `plugins/family/skills/mom/templates/`: `brief.md` (Acceptance criteria), `plan.md` (`R (AC…)`, Quality), `review.md` (Quality), `proposal.md` (criteria).
- `plugins/family/lib/roles.py`: Quality in the plan's and the review's sections.
- `plugins/family/bin/family`: the criteria in the brief, the route check, the requirement and Quality checks, the tester's results per `AC` without a plan, the reviewer's Quality results.
- `plugins/family/agents/planner.md`, `coder.md`, `tester.md`, `reviewer.md`; `plugins/family/skills/mom/SKILL.md`.
- `scripts/test_family_cli.py`; `README.md`, `ROADMAP.md`, `CHANGELOG.md`.

## Done when

- [x] `family route` refuses a route with a planner, coder or tester while the brief lists no `AC`
- [x] a plan whose requirement cites no `AC` (and is not `(implied)`), cites an unknown one, or leaves an `AC` uncovered is rejected, and no waiver skips it
- [x] a plan without a `Q` is rejected
- [x] the reviewer must give every `Q` a result; a failed `Q` with an approving verdict is rejected
- [x] without a plan the tester must give every `AC` a result
- [x] the tester is never asked about a `Q`
- [x] `scripts/check.sh` passes

## Out of scope

- Reading a ticket by the CLI: Mom reads it, the CLI checks what she wrote.
- Quality without a plan (`fix`, `review-fix`): the reviewer still applies the styleguide; there is no `Q` list to check.
