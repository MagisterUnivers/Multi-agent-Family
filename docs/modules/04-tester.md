# Module 4 — Tester

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built; the planted-bug run is checked on real tasks (v0)** · Branch: `module/04-tester`

## Goal

The tester proves whether the coder's change works, against the plan's requirements, with the project's own tools, and writes `test-report.md` with a `pass` or `fail` verdict. A `fail` sends the task back to the coder (at most two rounds, counted by the CLI since module 1).

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | The tester runs lint, type-check, test and build **exactly as `stack.md` lists them** and records exit code and output | the planner recorded the commands for this; no guessing |
| D2 | **Every requirement of the plan gets a result** (`pass`, `fail` or `not checked`, with how), following the plan's Checks table; the CLI rejects a report that skips one | the family checks against requirements, not impressions |
| D3 | `test-report.md` has **Commands, Requirements, In the browser, Failures, Verdict**, in that order; the Verdict is one word and must match the reported status (`done` = `pass`, `fail` = `fail`) | a report that says pass while the status says fail (or the other way round) is caught by the CLI |
| D4 | A `fail` must list at least one failure for the coder (`file:line` or command output, how to reproduce) | the coder's fix round needs something concrete |
| D5 | **Write flags are refused** for the tester and the reviewer: `--fix`, `--write`, `-w`, `-u`, `--update`, snapshot updates | a check tool in write mode edits code; the checking roles only check |
| D6 | **The browser is optional in v0.** If the tester has browser tools it uses them; otherwise it writes the exact steps for the human and marks those requirements `not checked` | whether a subagent can drive a browser is checked live; the report stays honest either way |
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
- [x] `report` rejects a test report without a section, with a verdict that does not match the status or is empty, without a result for a requirement, and a `fail` without a failure
- [x] the tester and the reviewer cannot run a check tool in write mode; the coder can

**Live (v0: checked on real tasks):**
- [ ] the tester catches a deliberately planted bug and the fix round makes it pass

## Out of scope

- Writing new tests (the coder writes tests when the plan asks for them)
- Visual diffing against Figma beyond what the tester can see (module 6 gives the tester the Figma links)
