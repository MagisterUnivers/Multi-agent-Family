# Module 19 — Critics: a fresh critic reads every plan, a fresh arbiter settles disputes

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/19-critics`

## Goal

The CLI checks a plan's mechanics: every criterion covered, every shared change decided, Reuse rows, sections. It cannot see meaning: an option that is a straw man, a step that breaks server rendering, a Quality criterion nobody can check in a diff. The human sees the plan at the go, but often not closely. A second planner would not help: two authors of one plan produce two plans that contradict each other, and someone must merge them.

The owner's idea: **one author, one critic**. A fresh critic reads the plan and comments; the author answers each comment. The author must not judge criticism of its own plan, so a **fresh arbiter** settles every blocking comment the author disputes. That is how journals review papers: reviewer, author's reply, editor.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **Every plan gets a critic.** When the planner's plan is accepted, the planner's step goes on: a critic runs before the human's go (or before the next child in auto mode). It is the `family:reviewer` agent with a critic's brief, on `sonnet`, fresh: it sees the brief, the plan, `stack.md`, the maps and the styleguide, never the planner's notes | the red-button case was a small plan: a size threshold would skip exactly it |
| D2 | **`plan-review.md`**: one line per comment, `- C1 — blocking|minor — <problem> — <evidence>`, or `- none`. Blocking means the plan misses or breaks an acceptance criterion, a decision, a rule or the code; its evidence must be something the arbiter can check (a plan section, a `path`, an AC, R, Q or D id, a styleguide rule id). The CLI rejects a blocking comment without one | a critic is paid to find something: severities and evidence keep it honest |
| D3 | **The author answers every comment** in `plan-answers.md`, `- C1 — accepted|disputed — <what changed or why not>`, and fixes the accepted ones in `plan.md`. The CLI checks the answers and the plan again | silence is not an answer: the table makes it impossible to skip an awkward comment |
| D4 | **A disputed blocking comment goes to the arbiter**: `family:reviewer` again, fresh, on `sonnet`. The CLI writes `disputes.md` with each dispute (the comment, its evidence, the author's reason); the arbiter sees that, the brief, the plan, the maps and the styleguide, not the rest of the exchange. It writes `arbitration.md`, `- C1 — uphold|drop — <why, with the evidence it checked>`, one line per dispute. A disputed minor comment needs no arbiter | the author is an interested party; the arbiter has no view of its own to defend and judges one narrow question |
| D5 | **Upheld comments go back to the author once**: it fixes them in `plan.md` and says how under `## Upheld` in `plan-answers.md`. No second critic round: then the step ends as before (the human's go, or the next child in auto mode) | one round keeps the cost bounded; the human still sees the plan |
| D6 | Shared changes stay the human's (module 15): a critic or an arbiter can never stand in for a `D<n>` decision | the arbiter decides what the plan says, not what the project may change |
| D7 | The human's go shows the critic's comments in one line each, with the answers and the arbiter's rulings | the human sees where the plan was argued |

## Files this module adds or changes

- `plugins/family/bin/family`: the plan's phases (critic, answer, arbiter, fix), their briefs and checks, `disputes.md`.
- `plugins/family/lib/roles.py`: the reviewer may write `plan-review.md` and `arbitration.md`, the planner `plan-answers.md`.
- `plugins/family/skills/mom/templates/plan-review.md`, `plan-answers.md`, `arbitration.md` (new).
- `plugins/family/agents/planner.md`, `reviewer.md`; `plugins/family/skills/mom/SKILL.md`.
- `scripts/test_family_cli.py`; `README.md`, `ROADMAP.md`, `CHANGELOG.md`.

## Done when

- [x] an accepted plan goes to a fresh critic before the human's go
- [x] a blocking comment without evidence, or a comment line that does not parse, is rejected
- [x] the author must answer every comment; a plan without comments skips the answer
- [x] a disputed blocking comment goes to the arbiter with `disputes.md` only; a disputed minor one does not
- [x] upheld comments go back to the author once, then the step ends
- [x] `scripts/check.sh` passes

## Out of scope

- Reviewers in parts (finders on `haiku`, a senior that verifies their findings): later, from the flow audit's numbers.
- The planner's questions in auto mode: module 20 gives them to the arbiter.
