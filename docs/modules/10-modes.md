# Module 10 — Modes: only the children a task needs

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/10-modes`

## Goal

Not every task needs the whole path. Mom picks a **mode**: a named set of children for this kind of task (a pair, a trio, a role twice), so a review-and-fix or an investigation costs fewer tokens and less time. And the improver closes its own loop: after a review it proposes a fix to the family, and Mom approves a small one herself; a big one, a new package or new permissions still go to the human.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **Named modes** in `roles.MODES`; `family route <task> <mode>` expands one, `family route <task> <role>…` still takes any route. `status.json` keeps the mode; `family tasks` shows it | one word for Mom and the human; the CLI, not the prompt, knows what each mode runs |
| D2 | The modes: `full` planner coder tester reviewer · `ui` planner designer coder tester reviewer · `fix` coder tester · `check` tester · `check-fix` tester coder tester · `review` reviewer · `review-fix` reviewer coder reviewer · `plan` planner · `investigate` planner tester · `investigate-ui` designer tester · `review-improve` reviewer improver | the cases the owner named: a pair, a trio, a check around a fix, finding out before changing anything |
| D3 | **A checking role may appear twice** (tester, reviewer); planner, designer and coder at most once. The fix loop still goes back to the one coder | `review-fix` needs a reviewer before and after the coder |
| D4 | **A checker that approves before the coder finishes the task**: in `review-fix` or `check-fix`, `done` from the first checker means nothing to fix. Its `fail` or `changes` is the coder's first work, not a fix round: the coder starts on its usual model and has two fix rounds after it, as in every other mode | the coder would have no work; and a dearer model is for when a cheaper one failed (13-models D3) |
| D5 | A coder with no `plan.md` fixes exactly what the report that sent it names; its brief says so | in `review-fix` and `check-fix` the review or test report is the plan |
| D6 | Mom chooses the mode from the task's signals (the table in SKILL.md), says which and why in one line with the route, and the human can change it before the go | auto-selection with the human's veto, as for routes before |
| D7 | **`review-improve`**: the reviewer reviews; each of its findings above nit becomes an inbox note (`review`), and the improver gets them in `inbox.md` with the other open notes. Only on this route may the improver follow another role | a review is where the family's failures show; this pair turns them into a proposal |
| D8 | **Mom approves a small improvement herself.** After the proposal is accepted, the CLI sizes it. It needs the **human** when it: changes more than 4 family files (tests and docs not counted), adds a dependency (a package or a library), changes what a child may do (`tools:`, `disallowedTools`, the guard's lists), or adds a role or a skill. Otherwise `next:` tells Mom to run `family improve start` herself | the owner's rule: Mom is the last link of the automatic loop; the human only for big changes and new packages |
| D9 | `family improve start` refuses a proposal that needs the human unless `--human-ok`; it writes who approved into the worktree (`.family/improve/approval.md`) | the build session must know whether Mom may open the PR |
| D10 | In the build session, `family improve check` sizes the real change against the proposal: files outside its Files list (tests and docs aside), more than 4 family files, a dependency, a new role or skill. If Mom approved and the change is still small, Mom commits, pushes and opens the PR without asking; otherwise she asks the human first | an approval of a plan is not an approval of a different change |
| D11 | Unchanged: grantees get an issue draft; protected files stay refused; nobody but the owner merges or signs | the license and the protection do not depend on the mode |

## Files this module adds or changes

```
plugins/family/
  lib/roles.py                          + MODES, CHECK_ROLES may repeat
  lib/inbox.py                          + the `review` note kind (a protected file: changed by the owner)
  bin/family                            + route by mode, repeated checkers, approve-before-coder finishes, review → inbox notes,
                                          improvement size, improve start --human-ok, improve check, mode in tasks
  agents/coder.md                       + no plan: fix what the report names
  agents/improver.md                    + review notes; the size rules Mom applies
  skills/mom/SKILL.md                   + modes table with signals; Mom approves small improvements
scripts/test_family_cli.py              + the tests below
docs/modules/10-modes.md                this file
ROADMAP.md, README.md, CHANGELOG.md     module 10
docs/modules/05b-improver.md            D5 and D7 point to the new approval rule
```

## Done when

- [x] `family route <task> review-fix` runs reviewer → coder → reviewer; a `changes` loops back to the coder, an approve on the second review finishes
- [x] an approve from the first checker of `review-fix` / `check-fix` finishes the task
- [x] planner, designer and coder may not repeat; the improver only in `review-improve`
- [x] `review-improve` turns the review's findings into inbox notes and the improver's `inbox.md` lists them
- [x] a small proposal tells Mom to start it herself; a big one names why it needs the human; `improve start` refuses a big one without `--human-ok` and records who approved
- [x] `family improve check` reports small or the reasons it is not
- [ ] live: a `review-fix` and an `investigate` task on real work; a small improvement that Mom takes to a PR on her own

## Out of scope

- Mom starting the build session herself: she still prints the command (module 5b).
- Choosing the mode by a classifier: Mom's judgement, by the table.
