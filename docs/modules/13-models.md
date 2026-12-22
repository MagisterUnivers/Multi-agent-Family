# Module 13 — Models: the cheapest model that does the job, and coders in parallel

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/13-models`

## Goal

Every child runs on the session's model today, however simple its step. Prices differ by a factor of forty: Haiku 5.5 costs $0.10 / $0.50 per million input / output tokens while its prompt stays under 100,000 tokens, Sonnet 5.5 $2 / $10, Opus 5.5 $4 / $20 (the Claude pricing page, 2026-12-18). The family should give each child the cheapest model that can do its step, move up only when a step fails, split a big plan into parts that cheap coders build **at the same time**, and show what each run cost.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The CLI picks the model**, as it picks everything else Mom must not guess: every `next:` line that names a child says `on <model>`, and Mom passes that model to the Agent tool | deterministic and testable; the table can be changed by an improvement |
| D2 | **Base table**: tester `haiku` (it runs commands and compares results); planner, designer, coder, reviewer and improver `sonnet` (they need judgement). The coder runs on `haiku` when the plan is small (at most 3 files and 5 steps) and for each part of a split plan. `opus` only by escalation; `fable` never automatically | the expensive models where judgement is needed, the cheap one where the step is mechanical |
| D3 | **Escalation**: each fix round of the coder and each rejected report of a role moves that role one step up the ladder `haiku → sonnet → opus` | start cheap and pay more only when a cheap run failed |
| D4 | **Parts**: a plan may have a `## Parts` section, two or more parts whose files do not overlap, each listing its steps and files. `family report` for the planner checks it: at least two parts, no file in two parts, every part file in the plan's Files | the plan decides the split, and the CLI proves the parts cannot conflict before anything runs. Since module 18 the senior coder cuts the parts in `split.md`, not the planner |
| D5 | **Parts run in parallel, each coder in its own git worktree**: Mom spawns one coder per part in one message, on `haiku`, with the Agent tool's `isolation: "worktree"`. Each part brief names only its steps and files, its own `changes-<n>.md`, and tells the coder not to run the project's commands (a fresh worktree has no installed dependencies; the tester runs them on the merged result) | the owner wants cheap coders working at once; a worktree gives each its own copy, so no coder can overwrite another's files |
| D6 | **Parallel needs a clean working copy**: a worktree starts from the last commit, so uncommitted changes would be missing from every part. With uncommitted changes the parts run one after another in the main copy, still on `haiku` | the merged result must contain everything the human had |
| D7 | **Merging is the CLI's**: `family report <task> coder <token> --part <n> [--worktree <path>]` checks one part (its report, its `changes-<n>.md`, that it changed only its part's files). After the last part the CLI applies each worktree's changes to the main copy with `git apply`, removes the worktrees (and their branches when they hold no commit), joins the parts' `changes-<n>.md` into `changes.md`, and moves on to the next role. A part that is blocked or needs the human stops the run before anything is merged | the merge is mechanical and must be the same every time |
| D8 | **The write guard knows a worktree belongs to its project**: a child working in a linked worktree may write the task files and its memory under the main copy's `.family/`, and its commands are checked against the main copy's `stack.md`; any other path of the main copy stays outside its project | the part coders write their changes files where Mom and the CLI read them, and nothing else of the main copy |
| D9 | **The tracer prices every run at today's rates**: each time the family gets a task (`family new`, `family improve`) it fetches the Claude pricing page as Markdown (a GET of a public page, 5-second timeout, nothing sent), parses its Model pricing table and keeps it in `<permission dir>/prices.json` with its date. Each assistant message is priced by its exact model version (`claude-opus-4-8` at Opus 4.8's rate, not its family's newest) and its prompt size (Haiku's higher rate above 100,000 prompt tokens); an unknown version of a known family takes the family's newest rate as an estimate. When the page cannot be read, or its table has fewer than 3 models, the last table stays; with none, a built-in table. The summaries name the table's date and source. Cache writes are priced at the 5-minute rate | the owner's review (round 1): rates must be current for every task, so the costs are a reliable basis for choosing models |
| D10 | The tracer and the write guard find the project from a worktree through git's common directory, so a part's events go to the task's trace | one task, one trace, wherever its children ran |

## Files this module adds or changes

- `plugins/family/lib/roles.py`: `family_root` (the main copy from a worktree); the coder may write `changes-<n>.md`.
- `plugins/family/hooks/write_guard.py`, `plugins/family/hooks/trace_hook.py`: the main copy's `.family/` and `stack.md` from a worktree.
- `plugins/family/lib/trace.py`: prices fetched per task, the cost of each message by its model version, `$` in the summaries.
- `scripts/testkit.py`: tests never reach the network: the pricing page is a local file.
- `plugins/family/bin/family`: the model table and escalation in `next:`; `## Parts` checked; part briefs; `report --part`; the merge.
- `plugins/family/skills/mom/templates/plan.md`, `plugins/family/agents/planner.md`, `plugins/family/agents/coder.md`: Parts.
- `plugins/family/skills/mom/SKILL.md`: the model of each child, parts in parallel.
- `scripts/test_family_cli.py`, `scripts/test_write_guard.py`, `scripts/test_trace.py`; `README.md`, `ROADMAP.md`, `CHANGELOG.md`.

## Done when

- [x] every `next:` line for a child names its model; the coder of a small plan and of a part runs on `haiku`, the tester on `haiku`, the others on `sonnet`; a fix round or a rejected report moves the role one step up
- [x] a plan with overlapping parts, one part, or a part file outside Files is rejected
- [x] with a clean working copy the parts run in parallel in worktrees and merge into the main copy; with uncommitted changes they run one after another
- [x] a part that changed a file outside its part, or reported blocked, stops the run before the merge
- [x] the guard lets a coder in a worktree write its task files in the main copy's `.family/` and nothing else of the main copy
- [x] the trace shows `$` per role, with Haiku's higher rate above 100,000 prompt tokens
- [x] `scripts/check.sh` passes

## Out of scope

- Parallel testers or reviewers: they check the merged result once.
- Splitting a plan the planner did not split: the CLI never invents parts.
- Prices of the cloud platforms and the 1-hour cache: the Model pricing table's API rates and the 5-minute cache write only.
