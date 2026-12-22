# Module 1 — Mom v0, role folders and the write guard

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **done** (merged in #5; live results below) · Branch: `module/01-mom`

## Goal

Mom can take a task, set up its folders, pick a route, hand the task to the children one after another through files, run bounded fix loops, and clean up.
Each child gets its own folders to remember and to draft in, and Claude Code itself stops a child from writing anywhere else.

The children are still stubs after this module. They become **dummy workers**: they read their brief, write a placeholder output where they are allowed to, and return. That is enough to test Mom, the folders, the guard and the gate end to end; real behaviour comes in modules 2–6.

## What changed from spec v1

- **Deterministic work moves into a script** (`family` CLI, D11). Only the owner can start `/family:mom`, so anything left in the prompt could be tested only by hand. Folder setup, task IDs, `status.json`, report checks and clean-up become code with unit tests; the prompt keeps judgement: understanding the task, picking the route, briefing children, reading their reports.
- **`done` no longer re-spawns children.** Each child writes its lesson during its own run, so `done` only deletes the task folder after confirmation. One spawn costs about 7k tokens even for a stub (measured in module 0).
- **Reports have a fixed header** that the script checks (status, token, files), instead of Mom eyeballing free text.
- **The permission gate is already in place** (module 0b). This module adds the session token (option C), the gate inside the write guard, and the permission ID in every task.
- The dry run happens in this repo, where `.family/` is already ignored; unit tests cover throwaway repos and worktrees.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | Two kinds of folders: **role memory** `.family/roles/<role>/` (long-lived) and **task folders** `.family/tasks/<task-id>/` (deleted when the task is done) | "save, work, delete" keeps the context clean without losing what a role learned |
| D2 | Inside a task folder each child has a **draft folder** `<role>/`; shared hand-off files stay at the task root | drafts never collide; the hand-off contract stays as it is |
| D3 | Read-only children (planner, designer, reviewer) and the tester get `Write` and `Edit` | they save their own files; Mom does not relay their output through her context |
| D4 | A plugin **PreToolUse hook** (`write_guard.py`) confines every `family:*` child to its own paths | the hook input carries `agent_type` and the file path, so Claude Code enforces it, not the prompt |
| D5 | Not the built-in `memory:` agent field | it grants `Write` everywhere, the colon in `family:planner` is untested as a folder name, and it lives outside `.family/` |
| D6 | `.family/` stays out of the project's git through the repo's `info/exclude` (`git rev-parse --git-path info/exclude`, so worktrees work); the project's `.gitignore` is never touched | the family's files are local working state; the project's tracked files are not ours to change |
| D7 | Children return a **short report** with a fixed header; the details stay in files | Mom's context grows by a few lines per step, not by a child's whole output |
| D8 | Fix loops stop after **2 rounds**, then Mom asks the human | bounded cost; a third failed round usually means the plan is wrong |
| D9 | Guard and CLI are Python 3, standard library only | same as the gate; `python3` already runs `check.sh` |
| D10 | **Checks spread through the run** (option C): `gate.py session` gives Mom a token for the run; every child brief carries it, every report must return it, the CLI rejects a report without it. The write guard also runs the gate for `family:` children | stripping the guards by hand means finding every such place, not one file |
| D11 | A **`family` CLI** (`plugins/family/bin/family`) does everything deterministic; Mom calls it by the absolute path that `gate.py session` prints | testable without a live session; fewer tokens in Mom's prompt; the same result every time; no reliance on `PATH` |
| D13 | The paths each role may write live in one module, `lib/roles.py`, used by both the CLI and the guard | what a brief tells a child to write and what the guard lets it write cannot drift apart |
| D12 | Mom stays `disable-model-invocation: true` | the family starts only when the human types `/family:mom`, never on the model's own initiative |

## Folder layout in the target project

```
.family/                          at the git top level (or the current folder outside git)
  stack.md                        ← planner (module 2), shared by every task
  roles/<role>/                   ← long-lived memory of one role
    MEMORY.md                     ← index, at most ~200 lines; the child reads it first
    incidents/YYYY-MM-DD-<slug>.md
    notes/<slug>.md
  tasks/<task-id>/                ← one task; deleted by "/family:mom done"
    brief.md  status.json         ← Mom
    plan.md                       ← planner
    design/                       ← designer
    changes.md                    ← coder
    test-report.md                ← tester
    review.md                     ← reviewer
    <role>/                       ← each child's drafts for this task
```

`<task-id>` is `YYYY-MM-DD-<slug>`: the slug is the task title in kebab case, at most 40 characters; a clash on the same day gets `-2`, `-3`.

### `status.json`

```json
{
  "task": "2026-12-11-login-button",
  "title": "Add a login button",
  "permission": "FAM-2026-0002",
  "route": ["planner", "coder", "tester", "reviewer"],
  "step": 2,
  "round": 0,
  "state": "running",
  "history": [
    { "role": "planner", "status": "done", "at": "2026-12-11T14:02:11Z", "files": ["plan.md"] }
  ]
}
```

`state` is one of `new` (no route yet), `briefed` (route shown, waiting for a go), `running`, `waiting-human` (with the reason in `waiting`), `finished`. `rounds_used_up` marks a stop at the fix-loop limit, so `resume` starts a fresh count. The token is never stored in the task: a resumed task gets a new session token. `gate.py session` keeps only a hash of each token, for 24 hours, in `~/.claude/family/sessions/`.

### Role memory rules

- `MEMORY.md` holds one line per entry: date, one-sentence lesson, link to the file with details.
- An entry is a conclusion, not a log: "tests here need `pnpm test --run`, watch mode hangs", not the transcript of finding it out.
- Incidents follow the shape of the existing local incidents log: symptom, cause, fix, files.
- Every entry is dated, and a child checks a lesson against the code before acting on it: memory goes stale.
- Over ~200 lines, the child merges or drops old entries before adding a new one.
- A child writes its lesson during its own run; nobody is spawned again just to remember.

## The write guard

`plugins/family/hooks/hooks.json` gets a second entry: `write_guard.py` on `PreToolUse` for `Write|Edit|MultiEdit|NotebookEdit`.

| Who is calling | May write |
|---|---|
| main session (Mom, the human) and non-family agents | anything; the guard does nothing |
| any `family:<role>` child | `.family/roles/<role>/**`, `.family/tasks/*/<role>/**`, plus its own hand-off files below |
| `family:planner` | `.family/tasks/*/plan.md`, `.family/stack.md` |
| `family:designer` | `.family/tasks/*/design/**` |
| `family:coder` | `.family/tasks/*/changes.md`, **and project files outside `.family/`** |
| `family:tester` | `.family/tasks/*/test-report.md` |
| `family:reviewer` | `.family/tasks/*/review.md` |
| a `family:` agent the guard does not know | nothing (fail closed) |
| any `family:` child, the coder included | never `.git/` or `.claude/` (git internals, Claude Code's own settings) |

How it decides:
- First the permission gate: no valid permission, no write for any `family:` child.
- Paths are resolved against the hook input's `cwd`, with `..` and symlinks resolved, and must stay inside the project. Anything outside is denied, for the coder too.
- A denial returns `permissionDecision: "deny"` with a reason that says where the child may write.
- An internal error denies the write for `family:` children, so a bug cannot open a hole.

**Known gap:** the tester and the reviewer have `Bash`, and the guard does not parse shell commands (`echo > file`). Their prompts forbid writing through the shell; closing this properly is for module 8.

## The `family` CLI

| Command | Does |
|---|---|
| `family init` | creates `.family/roles/<role>/MEMORY.md` from the template for every role, adds `.family/` to `info/exclude`; idempotent |
| `family new "<title>"` | creates the task folder, `brief.md` from the template, `status.json` with the permission ID; prints the task ID |
| `family route <task> <role>…` | records the route; `state: briefed` |
| `family brief <task> <role> <token>` | prints the child brief for the next step, filled from `templates/child-brief.md` |
| `family report <task> <role> <token>` | reads the report the child wrote to `<task>/<role>/report.md`; checks the header, the token, that every file it names exists and is the role's to write, and that the role's main output exists; records the step, advances `step`/`round`; prints the next action |
| `family status [<task>]` | open tasks with state, step, round, next role |
| `family resume [<task>]` | after the human answered: `waiting-human` → `running` (the latest open task by default); prints the next action. At the fix-round limit: one fix round and two more after it |
| `family resume [<task>] --accept "<why>"` | only at the fix-round limit: what the checker still fails becomes a decision `D<n>` in brief.md, its report is kept as `accepted-d<n>.md`, and the run goes on to the next child |
| `family done <task> --yes` | deletes the task folder (refuses without `--yes`; role memory stays) |
| `family selftest-check` | after the selftest: which allowed writes landed and which forbidden ones did not; removes them |

Every command except `status` first runs the permission gate and stops if it fails.

### Child report header

```
status: done | blocked | needs-human | fail | changes
token: <session token>
files: plan.md, planner/notes.md
---
<summary, under 150 words>
```

`fail` is the tester's verdict and `changes` the reviewer's; either sends the task back to the coder. In a route without a coder (a review only) a verdict finishes the task. The child writes this report to `<task>/<role>/report.md` and returns the same text, so Mom never copies it.

## Mom's commands

| Command | What Mom does |
|---|---|
| `/family:mom <task>` | new task: gate, init, brief, route, run |
| `/family:mom status` | `family status` |
| `/family:mom resume [<task-id>]` | continues a task from `status.json` (the latest open one without an ID), with a new session token |
| `/family:mom done <task-id>` | confirms with the human, then `family done <task> --yes` |
| `/family:mom selftest` | every child: an allowed write lands, a write into another role's folder is denied; prints the `agent_type` the guard saw |

### A new task, step by step

1. **Gate and setup**: `gate.py session` (licensed line + token), then `family init`.
2. **Brief**: `family new "<title>"`; Mom fills in the definition of done. If the task is ambiguous, she asks the human first.
3. **Route**: Mom picks one from the table, `family route`, shows it to the human and waits for a go. The human can change it.
4. **Run**: for each step, `family brief` → spawn the child with that brief → `family report`. A rejected report stops the run and waits for the human.
5. **Loops**: `fail` or `changes` sends the task back to the coder with the report's path; after 2 rounds `family report` says `waiting-human` and Mom asks.
6. **Finish**: Mom tells the human what was done and where, and reminds them of `/family:mom done <task-id>`.

### Routes

| Task looks like | Route |
|---|---|
| small, clear fix in a known place | coder → tester |
| feature or change | planner → coder → tester → reviewer |
| UI from Figma | planner → designer → coder → tester → reviewer |
| plan only | planner |
| review only | reviewer |

## Files this module adds or changes

```
plugins/family/
  bin/family                            new: the CLI (Python)
  lib/roles.py                          new: roles and their paths, shared by the CLI and the guard
  hooks/hooks.json                      + the write guard entry
  hooks/write_guard.py                  new
  security/gate.py                      + `session` command
  skills/mom/SKILL.md                   v0 replaces the stub
  skills/mom/templates/child-brief.md   new
  skills/mom/templates/role-memory.md   new: empty MEMORY.md with the rules
  skills/mom/templates/status.json      real fields
  agents/*.md                           dummy workers; + Write, Edit for read-only roles
  security/INTEGRITY*                   re-signed as the last commit
scripts/testkit.py                      new: throwaway key, signed plugin copy, permission (shared by the tests)
scripts/test_gate.py                    uses testkit; + session tests
scripts/test_write_guard.py             new
scripts/test_family_cli.py              new
scripts/check.sh                        runs all three; headers checked in bin/ and lib/ too
ROADMAP.md                              module 0b, new folder layout, the guard moves from module 8 to 1
docs/modules/01-mom.md                  this file
```

## Done when

**Unit tests (run by `check.sh`):**
- [x] write guard, for every role: allowed paths, denied paths, `..` escapes, symlinks, absolute paths outside the project; main session and non-family agents untouched; unknown `family:` agent denied; no permission → denied; internal error → denied
- [x] `family` CLI on throwaway repos: `init` is idempotent and writes `info/exclude` (also in a worktree) without touching `.gitignore`; task IDs and clashes; `report` rejects a missing or wrong token, a bad header, a file outside the role's paths; loops stop after 2 rounds; `done` refuses without `--yes`; every command except `status` stops without a permission
- [x] `gate.py session` prints the licensed line and a fresh token each time

**Live, in this repo, run by the owner:**
- [x] selftest (2026-12-14): every allowed write landed, every forbidden one was denied. The guard sees **`agent_type=family:<role>`**, so it matches plugin agents exactly
- [x] dry run (2026-12-14): brief, route, the four dummy children in order, every output file, `status.json` with the permission ID and the history. It found the report bug below, fixed in module 2
- [ ] `/family:mom status`, then `/family:mom resume` from a new session (`status` and `resume` worked in the same session; a new session is still to try)
- [x] `family done` refused without `--yes`, deleted the task with it; role memory stayed

**Release:**
- [x] `scripts/sign-release.sh` as the last commit; `check.sh` passes

## Found while building

- **Tests catch deliberate bugs.** Raising the round limit to 3, skipping the token check, or letting any role write project files each makes the suites fail.
- **The guard runs the gate on every child write**: two `ssh-keygen -Y verify` calls and, for grantees, the integrity hash. About 0.1 s per write; the guard tests (around 100 hook calls) take ~15 s.
- **`.git/` and `.claude/` are closed to every child.** Without that the coder could add a git hook or loosen Claude Code's own permissions.
- **The plugin never writes caches into itself.** The guard and the CLI import the gate, which would leave `__pycache__` in the signed plugin; both set `sys.dont_write_bytecode`.

### Found in the live runs

- **Claude Code refuses report files from subagents.** The planner's Write to `planner/report.md` was refused: "Subagents should return findings as text, not write report files." Their hand-off files (`plan.md`, `test-report.md`, `review.md`) are fine. Since module 2 the child returns the report and Mom saves it unchanged to `<role>/report.md` before `family report`.
- **The `!` line in a plugin skill does not run.** The skill arrived with "run this first" instead of the command's output; Mom ran the gate through Bash. Since module 2 the skill tells her to run it with Bash.
- **A child spawn costs ~12.5k tokens** even for a dummy, before any real work.

## Out of scope

- Real behaviour of any child (modules 2–6)
- Guarding writes made through `Bash` (module 8)
- Memory shared across projects (later)
- The strict workflow pipeline (module 7)

## Risks to check while building

- **What `agent_type` holds for a plugin agent**: `family:planner` or `planner`. The selftest records it; the guard accepts exactly that and nothing broader.
- **Gate cost on every child write**: one `ssh-keygen -Y verify` per write. Measured during the build; cached per session if it is noticeable.
- **Token in Mom's context only**: a context compaction in the middle of a run can lose it; Mom then runs `gate.py session` again and continues.

## Open questions (defaults in bold)

1. Route confirmation: **Mom waits for a go**, or runs at once and only reports?
2. Task folders: **deleted only by `/family:mom done`**, or also offered automatically once the PR is merged?
3. Role memory: **kept out of the project's git**, or committed so the team shares what the roles learned?
