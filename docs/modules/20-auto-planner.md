# Module 20 — Auto planner: in auto mode a fresh decider answers the planner's questions, except the critical ones

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/20-auto-planner`

## Goal

`auto <task>` promises one go for the whole path, but the planner's questions (module 15) always stop it: which existing button, which token, what the empty state shows. Most of them can be decided from the ticket's acceptance criteria, the project maps and the styleguide, and the planner always recommends an option. Only a few must not be decided without the human, because they cannot be cheaply undone: the CMS schema, a new dependency, deleting something others use.

The owner's choice: **in auto mode a fresh arbiter decides the planner's questions, except the critical ones**. The run goes on, and every decision it took for the human is listed at the end.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **Every question has a kind**: `1. [kind] <question>` in `planner/questions.md`. Kinds: `token` (design tokens, theme, global styles), `component` (a shared component's API), `content` (the CMS schema, a shared query or fragment), `dependency`, `delete` (deleting a file or export others use), `value` (a value outside the design system), `scope` (what the user sees, where, how we know it is done), `other`. The CLI rejects a question without a kind (Strict), in every mode | the CLI needs the kind to tell what may be decided without the human; one format for every mode |
| D2 | **Critical kinds are `content`, `dependency` and `delete`**: they always go to the human, in auto mode too | they cannot be cheaply undone: a schema others build on, a package in the lockfile, a deleted export |
| D3 | **In auto mode the other questions go to a decider**: the `family:reviewer` agent, fresh, on `sonnet`, with a decider's brief. It sees the brief, `planner/questions.md`, `stack.md`, the maps and the styleguide, never the planner's notes. It writes `decisions.md`: `- Q1 — A — <why, with the evidence it checked>`, one line per question it was given | the owner's choice of the arbiter: a fresh reader with no stake in the plan. A name of its own (`decider`), not `arbiter`, keeps a ruling on a dispute and an answer to a question apart in the history and the trace |
| D4 | **The decider may hand a question back**: `- Q1 — human — <why>`. It picks only a named option: never `Other`, never a letter the question does not offer | an answer the human has not seen must be one the planner already laid out; when no option fits, that is the human's call |
| D5 | **The CLI writes the decisions into `brief.md`** under `## Decisions`, after the last `D<n>`: `- D3 (Q1, arbiter): A. <the option's text> — <why>`. The planner then cites them like the human's, and module 15's checks hold as before | one place for every decision: the planner, the critic and the CLI's scope checks read brief.md and need no new rule |
| D6 | **Critical and handed-back questions still wait for the human**, and only those: the wait names them, and that the decider took the others. With none left, the planner runs again at once | the run stops only where it must |
| D7 | **At most two decider rounds per task**: a planner that asks a third time asks the human | a loop of questions and answers must end |
| D8 | **The end lists the decisions taken for the human**: when the task finishes, `next:` tells Mom to list every `D<n> (Q<n>, arbiter)` in one line each | the human gave one go; they must see what was decided in their place |
| D9 | Without auto mode nothing changes: every question goes to the human | auto mode is the human's choice to delegate |

Module 19's D6 ("a critic or an arbiter can never stand in for a `D<n>` decision") still holds outside auto mode; in auto mode this module narrows it to the critical kinds, at the owner's choice.

## Files this module adds or changes

- `plugins/family/bin/family`: questions with kinds, the decider's phase (brief, report, checks), the decisions in `brief.md`, the end's list.
- `plugins/family/lib/roles.py`: the reviewer may write `decisions.md`; the question kinds.
- `plugins/family/skills/mom/templates/questions.md` (kinds), `decisions.md` (new).
- `plugins/family/agents/planner.md`, `reviewer.md`; `plugins/family/skills/mom/SKILL.md`.
- `scripts/test_family_cli.py`.

## Done when

- [x] a question without a kind is rejected
- [x] in auto mode, questions that are not critical go to a fresh decider; critical ones wait for the human
- [x] the decider's answers land in `brief.md` as `D<n> (Q<n>, arbiter)`, numbered after the last decision, and the planner runs again
- [x] a decider that skips a question, picks `Other` or a letter the question lacks is rejected; `human` hands the question back
- [x] a third round of questions goes to the human
- [x] the finished line lists the decisions taken for the human
- [x] without auto mode the questions wait for the human as before
- [x] `scripts/check.sh` passes

## Out of scope

- Letting the decider weigh options the planner did not offer: the human's `Other`.
- Auto mode for the critic's comments: module 19 already runs without a stop in auto mode.
