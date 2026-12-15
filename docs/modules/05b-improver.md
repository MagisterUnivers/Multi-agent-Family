# Module 5b — Improver

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built; the first real improvement is checked on real data (v0)** · Branch: `module/05b-improver`

## Goal

The family learns from its own failures. The family inbox (module 3) collects what went wrong in real runs; the improver reads it, finds the cause in the family and proposes one change. Mom asks the owner; on a yes the family builds the change on its own repo, in a worktree, and Mom opens a pull request that the owner reviews, signs and merges.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | `/family:mom improve` → `family improve` makes a task whose route is **the improver alone**, with the open notes copied into `inbox.md`. The improver cannot be put on any other route | the improver works on the family, not on the project's task |
| D2 | The improver is **read-only on the family**: Read, Grep, Glob, Write and Edit for its own files only; no Bash. It writes `proposal.md`: **Notes, Cause, Change, Files, Test, Task for the family** | it proposes; the planner, coder, tester and reviewer build, as for any task |
| D3 | The CLI rejects a proposal that cites no note, cites a note not in `inbox.md`, names a protected file, or has no task for the family | evidence first; the protection stays out of reach |
| D4 | **Protected files** (`LICENSE`, `plugins/family/LICENSE`, `plugins/family/security/`, `plugins/family/hooks/`, `plugins/family/lib/roles.py`, `plugins/family/lib/inbox.py`, `scripts/check.sh`, `scripts/sign-release.sh`, `scripts/issue-permission.sh`, `.github/`), compared without case: in the family's own repo the write guard denies them to every family child, `family report` rejects a coder whose change touches them (a script run by a stack command could), a proposal may not name them in any form (absolute, plugin-relative, outside backticks), and a cause there is an issue for the owner (`needs-human`) | an improvement may never weaken the license, the gate, the guard or the checks that enforce them |
| D5 | **Mom asks before anything is built.** After an accepted proposal she shows Cause, Change and Files and asks; only on a yes she runs `family improve start <id>` | the owner's rule: nothing runs without permission. **Changed in module 10:** Mom approves a small proposal herself; the human approves a big one (D8–D10 there) |
| D6 | `family improve start` (owner only) adds a **git worktree** of the family repo next to it, on `improve/<slug>` from `origin/main` (or `main` without a remote), copies the proposal into `.family/improve/`, and prints the command for a **new session** there. Mom does not start the session herself | the write guard takes the project from the session's folder, so the build needs its own session; the human keeps working here in parallel |
| D7 | In the build session the task is a normal one (planner coder tester reviewer). When it is finished Mom asks, and only on a yes commits, pushes, opens a ready PR into `main` that links the notes, and closes them in the inbox. **No merge, no signing** | the owner reviews, signs through ssh-agent and merges. **Changed in module 10:** when Mom approved and `family improve check` says the change stayed small, she opens the PR without asking |
| D8 | **Grantees** get an issue draft instead: their `inbox.md` drops project and task names and paths, the improver writes the family's failure in general words, the CLI rejects a draft that names the home folder or the project; `improve start` refuses; the human decides whether to send it | the license forbids grantees to modify the family; their data stays theirs |
| D9 | **One improvement at a time** per project: `family improve` refuses while a proposal is open and not yet started. The inbox is shared by all projects, so two projects could still propose from the same notes; the owner sees both | the family's cost is tokens |
| D10 | A single note can be enough when the cause is plain; otherwise the improver picks the most repeated or most costly group | the module 5b question "how many repeats": decided by the improver's judgement, with evidence cited |

## Files this module adds or changes

```
plugins/family/
  agents/improver.md                    the improver
  lib/roles.py                          + improver role, proposal sections, protected files
  hooks/write_guard.py                  + protected files of the family repo
  bin/family                            + improve, improve start, the proposal check, the improver's brief notes
  skills/mom/SKILL.md                   + improve, building an improvement, selftest with the improver
  skills/mom/templates/proposal.md      the proposal
scripts/test_family_cli.py              + improve tests
scripts/test_write_guard.py             + protected files
docs/modules/05b-improver.md            this file
```

## Done when

**Unit tests (run by `check.sh`):**
- [x] `improve` with an empty inbox does nothing; otherwise it makes an improver-only task with the notes; a second one waits
- [x] the improver cannot be routed; a proposal without notes, with unknown notes or with protected files is rejected; an accepted one asks the owner
- [x] `improve start` makes a worktree on `improve/<slug>` with the proposal, once; it refuses grantees and plugins that do not run from the family repo
- [x] family children cannot write the protected files in the family repo, and can in other projects

**Live (v0: checked on real data):**
- [ ] a failure seen in a real run becomes a PR that fixes its cause, and the owner merges it after review
