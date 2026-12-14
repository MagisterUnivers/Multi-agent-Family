# Module 3 — Coder and the family inbox

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built; the live run is checked on real tasks (v0)** · Branch: `module/03-coder`

## Goal

1. **The coder** builds what `plan.md` says, in the project's own stack and style, and writes `changes.md`. It is the only child that edits project code.
2. **The family inbox** starts collecting the family's own failures, so the Improver (module 5b) has real data when it arrives.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | The coder follows the plan's steps in order; a file outside the plan's **Files** is a deviation and needs a reason in `changes.md` | the plan was approved by the human; silent scope growth is what the go after the plan exists to stop |
| D2 | **The human commits, not the coder.** The coder never commits, stashes or switches branches; its changes stay in the working copy | the owner's default: the human reviews the diff and owns the history |
| D3 | Before the coder's first brief the CLI checks the working copy. With uncommitted changes it refuses and Mom asks the human: commit or stash, or start on top (`--dirty-ok`). The files already changed become the task's **baseline** | the coder's diff must be its own, so `changes.md` can be checked against git |
| D4 | `family report` for a `done` coder checks `changes.md`: the four sections in order (**Steps, Deviations, Commands, For the tester**); every file changed since the baseline is named; every changed file outside the plan's Files is named under Deviations; at least one file changed | a report that hides a change is caught before the tester and the reviewer trust it |
| D5 | **Command guard.** The write guard now also sees `Bash`. A family child may run only the commands in `stack.md`'s Commands table (a command, or that command with more arguments) and read-only git (`status, diff, log, show, rev-parse, ls-files, blame`). Chaining, pipes, redirection and substitution are refused. The checking roles may not add arguments that point into `.family/` or load another config (`--config`, `-c`, `--require`…). The planner and the designer run nothing | the owner's default: no free shell for a child. **It is not a sandbox:** an allowed command runs the project's own code, which the coder may change (a `package.json` script, a config). The coder is told never to change scripts or configs unless the plan says so, and the reviewer and the human see that diff |
| D6 | The planner writes each command **in backticks**, a note may follow; the guard reads the first backticked command of each row | real stack files explain their commands; the guard needs the exact one |
| D7 | `family route` warns when the route has a child that runs commands, no planner, and a missing or stale `stack.md` | without a stack the guard allows only git reads |
| D8 | **The family inbox** is `notes.jsonl` in the permission folder (`~/.claude/family/inbox/`), outside projects and git, written under a lock. The CLI adds a note on a rejected report, a `blocked` or `needs-human` report, a fix loop at its limit and `family stop --reason`; the guard adds one when a child hits a boundary (a path or a command; not the selftest's deliberate write, not a gate failure), with the command's first word only, never its arguments; Mom adds one with `family note` for what only she sees | the failures are already detected; writing them down costs nothing and feeds the Improver. Arguments can hold secrets |
| D9 | A note never breaks a run: writing it is best effort | the inbox is for learning, not a gate |
| D10 | `family inbox` lists the open notes, `family inbox close <id>…` marks them done | the Improver and the owner read and close them |

## `changes.md`

```
# Changes: <title>

## Steps
1. <step from the plan> — done | partly | skipped
   - `<path>`: <what changed>

## Deviations
- none

## Commands
| Command | Result |
|---|---|

## For the tester
```

## Files this module adds or changes

```
plugins/family/
  agents/coder.md                       the real coder
  agents/planner.md                     commands in backticks; children run only these
  lib/inbox.py                          the family inbox
  lib/roles.py                          + changes.md sections, shell roles, stack commands, may_run
  hooks/write_guard.py, hooks.json      + the command guard on Bash; denials go to the inbox
  bin/family                            + clean-tree check and baseline, changes.md check, note, inbox, stop --reason, route warning
  skills/mom/SKILL.md                   + the dirty-tree question, the inbox, note, the coder's hand-off
  skills/mom/templates/changes.md       the structure above
  skills/mom/templates/stack.md         commands in backticks
scripts/test_family_cli.py              + coder and inbox tests
scripts/test_write_guard.py             + command guard tests
docs/modules/03-coder.md                this file
```

## Done when

**Unit tests (run by `check.sh`):**
- [x] the coder's brief refuses a dirty tree and records the baseline with `--dirty-ok`
- [x] `report` rejects `changes.md` without a section, with an unnamed changed file, with an off-plan file not under Deviations, and a `done` with no change at all
- [x] each child that runs commands may run the stack's commands and read-only git, and nothing else; chaining and redirection are refused; the planner and the designer run nothing
- [x] rejected reports, blocked reports, the fix-loop limit, stops with a reason and guard denials land in the inbox; `note`, `inbox` and `inbox close` work

**Live (v0: checked on real tasks):**
- [ ] Mom → planner → go → coder → tester finishes the `family doctor` task in this repo, and the inbox holds a note for each failure of the run

## Out of scope

- Worktrees for the coder (the human's working copy is used; worktrees come with the Improver, module 5b)
- Commands the stack does not list (a child asks through `blocked`, and Mom asks the human)

## Risks

- **A command the coder really needs is not in `stack.md`.** It reports `blocked` with the command; the human adds it to `stack.md` or runs it.
- **Arguments and project scripts can still do harm** (`pnpm test --outputFile=../x`, a changed `lint` script). The guard stops chaining, git writes and config injection by the checking roles; a subprocess's own writes are not seen by any hook. The coder's prompt, the reviewer and the human's review of the diff are the backstop.
- **A file the human had already changed** (the baseline) is not re-checked when the coder edits it again.
