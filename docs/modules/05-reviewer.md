# Module 5 — Reviewer

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built; the fix loop is checked on real tasks (v0)** · Branch: `module/05-reviewer`

## Goal

The reviewer judges the change fresh, like `fresh-code-reviewer`: it does not know why the code was written. It checks the change against the project's rules and against what the task asked for (requirements, out of scope), verifies every finding, and writes `review.md` with a verdict. `changes` sends the task back to the coder, at most two rounds.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The reviewer does not get `changes.md`**, and uses only Requirements, Out of scope and Files from `plan.md` | principle 5: one writes, a fresh one checks. The coder's reasons are not evidence |
| D2 | The brief says **what to review**: after a coder, the uncommitted change (`git diff HEAD` + untracked, minus the baseline files); on a review-only route, the branch against `origin/HEAD`, else `main` or `master` if it exists, plus uncommitted changes; only the uncommitted change when there is no base or the branch is the base | the reviewer has read-only git, not `gh`; it needs a concrete diff that exists |
| D3 | Findings are numbered `1. \`file:line\` — severity — problem — evidence — fix`; the place is free text (a range, a file, `-`), any dash works, the severity may be bold; **every numbered line must parse**, or the review is rejected; severities **bug, rule, perf, leftover, docs, scope, nit** | a finding the CLI cannot read must never let an approve through |
| D4 | **Verdict follows the findings**: `approve` only with nothing above `nit`; `changes` needs at least one finding above `nit`. The CLI rejects a review that breaks this, or uses an unknown severity | a reviewer cannot approve a bug it found, nor send the coder back for nits |
| D5 | Every finding is **verified** (file, dependency source or a command) before it is reported | the fresh-code-reviewer rule: no finding without evidence |
| D6 | Every child that runs commands (coder, tester, reviewer) gets `stack.md` in its brief | they run its commands |

## Files this module adds or changes

```
plugins/family/
  agents/reviewer.md                    the real reviewer
  lib/roles.py                          + review sections, severities; the reviewer's inputs drop changes.md
  bin/family                            + review check, the reviewer's target, stack.md for checking roles
  skills/mom/templates/review.md        sections and the finding format
scripts/test_family_cli.py              + review checks and the fresh brief
docs/modules/05-reviewer.md             this file
```

## Done when

**Unit tests (run by `check.sh`):**
- [x] `report` rejects a review without a section, with a verdict that does not match the status, `changes` with only nits, `approve` with a real finding, and an unknown severity; it accepts an approve with nits
- [x] findings with a range, no line, bold severity or an en dash are read; an unreadable numbered line is rejected
- [x] the reviewer's brief does not list `changes.md` and names the diff to review: after a coder, against the remote's head, against a local `master`, and with no base at all
- [x] a reviewer's `changes` sends `review.md` to the coder; the coder, tester and reviewer get `stack.md`

**Live (v0: checked on real tasks):**
- [ ] the reviewer → coder fix loop works and stops after two rounds with a question to the human

## Out of scope

- Reviewing pull requests on GitHub through `gh` (the reviewer reviews the local diff; the human checks out the branch)
- A second, independent review pass
