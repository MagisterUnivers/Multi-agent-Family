# Module 4 — Tester

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built; the planted-bug run is to be checked on a real task (v0)** · Branch: `module/04-tester`

## Goal

The tester proves whether the coder's change works, against the plan's requirements, with the project's own tools, and writes `test-report.md` with a `pass` or `fail` verdict. A `fail` sends the task back to the coder (at most two rounds, counted by the CLI since module 1).

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | The tester runs lint, type-check, test and build **exactly as `stack.md` lists them** and records exit code and output | the planner recorded the commands for this; no guessing |
| D2 | **Every requirement of the plan gets a result** on its own line (`- R1 — pass — how`), following the plan's Checks table; the CLI rejects a report where one has no `pass`, `fail` or `not checked`, or still has the template's `<placeholder>` | the family checks against requirements, not impressions |
| D3 | `test-report.md` has **Commands, Requirements, In the browser, Failures, Verdict**, in that order; the Verdict's first word must match the reported status (`done` = `pass`, `fail` = `fail`); a `pass` may not mark a requirement `fail` or list failures | a report that says pass while something failed (or the other way round) is caught by the CLI |
| D4 | A `fail` must list at least one concrete failure for the coder (`file:line`, a command in backticks, or a sentence; not `none`, `n/a` or `nothing`) | the coder's fix round needs something concrete |
| D5 | **Write flags are refused** for the tester and the reviewer, in the arguments they add to a `stack.md` command: `--fix`, `--write`, `--update`, `--update-snapshot(s)`, `--updateSnapshot`, `--apply(-unsafe)` (also as `--name=value`), and any short group with `u` (`-u`, `-uw`). They may not run the `install` and `dev` rows either | a check tool in write mode edits code, an install rewrites the lock file, a dev server never ends. A plain jest or vitest run can still create new snapshots: the tester reports them instead of keeping them |
| D6 | **No browser in v0** (*since module 24 it looks at pages of this machine*). The tester has no browser tools: for a requirement that needs the running app it writes the exact steps for the human and marks it `not checked` | whether a subagent can drive a browser is checked with the designer (module 6) first; the report stays honest |
| D7 | A failing check is a failure even when it may predate the change; the tester says when the error is in code the change did not touch | the human decides what to do with an old failure, not the tester |

## Files this module adds or changes

```
plugins/family/
  agents/tester.md                       the real tester
  lib/roles.py                           + test-report sections, write flags refused for checking roles
  bin/family                             + the test-report check, the tester's brief notes
  skills/mom/templates/test-report.md    the structure above
scripts/test_family_cli.py               + test-report checks
scripts/test_write_guard.py              + write flags
docs/modules/04-tester.md                this file
```

## Done when

**Unit tests (run by `check.sh`):**
- [x] `report` rejects a test report without a section, with a verdict that does not match the status or is empty, without a result for a requirement (also a placeholder or a mention in another line), a `pass` with a failed requirement or listed failures, and a `fail` without a concrete failure; it reads `**Pass**.`, `Verdict: pass` and `- **R2**`
- [x] the tester and the reviewer cannot add write flags (`-u`, `-uw`, `--fix=true`, `--update-snapshots=all`) to a stack command or run the install and dev rows; the coder can; a listed command like `pnpm -w run lint` still runs

**Live (v0: checked on real tasks):**
- [ ] the tester catches a deliberately planted bug and the fix round makes it pass

## Out of scope

- Writing new tests (the coder writes tests when the plan asks for them)
- Visual diffing against Figma beyond what the tester can see (module 6 gives the tester the Figma links)
