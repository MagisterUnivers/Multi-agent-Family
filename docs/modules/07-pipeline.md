# Module 7 — One command for the whole path

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/07-pipeline`

## Goal

One command runs the whole path: `/family:mom auto <task>`. Mom asks once, for the route, then runs every child to the end without the stop after the plan, and still stops for everything only a human can decide.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **Auto mode in Mom and the CLI, not a Workflow script.** `family route … --auto` records `auto` in `status.json`; `family report` then skips the go after the plan | the CLI already enforces every output schema (plan, changes, test report, review, design, proposal) and the fix-loop limit; a second runner would duplicate them and drift. The Workflow tool also needs the human's opt-in on every run |
| D2 | **What still stops an auto run**: `blocked` and `needs-human` reports, a rejected report, a fix loop at its limit, and the dirty-tree question before the coder | these are decisions, not confirmations; the owner's rule that nothing risky runs without a yes stays |
| D3 | The default stays **interactive**: `/family:mom <task>` still waits after the plan. A re-route keeps auto only with `--auto` again (Mom passes it every time); `family tasks` marks an auto task | the owner's answer in module 2 (D13); a resumed task shows its mode |

## Files this module adds or changes

```
plugins/family/
  bin/family                            + route --auto, no wait after the plan in auto mode
  skills/mom/SKILL.md                   + auto <task>
scripts/test_family_cli.py              + auto runs through, and still stops for the human
docs/modules/07-pipeline.md             this file
ROADMAP.md, README.md                   module 7 as built; no Workflow script
```

## Done when

- [x] an auto route runs planner → coder → tester without stopping, and still stops on `needs-human`
- [ ] live: `/family:mom auto <task>` finishes a real task with one go (on real data)

## Out of scope

- A Workflow script running the children in parallel: the family runs one child at a time by design (principle: one Chrome, one working copy)
