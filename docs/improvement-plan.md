# Improvement plan — what is left after module 23

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **F1–F3 built** (2026-12-22), the rest is a plan · Written: 2026-12-22, on `main` at `315dd7a`

Sources: the owner's requests, the family inbox after the first real full-route run (241 open notes, 2026-12-21), the proposals in `docs/incidents/`, and the live checks in [08-release](modules/08-release.md). Each inbox problem below was compared with the code of `main`: what modules 19–21 already fixed is listed at the end, not in the plan.

## Order

| # | What | Size | Why here |
|---|---|---|---|
| F1 | Resume after the fix limit | **built** | a live bug: it replays finished work and spends tokens |
| F2 | One rejection lists every fault | **built** | each fault costs a whole run of an expensive model today |
| F3 | Quieter checks: false alarms | **built** | noise hides real failures from the improver |
| 24 | Tester zones | module | asked for by the owner |
| 25 | Reviewer zones and a judge for the coder's disputes | module | asked for by the owner |
| 26 | Designer: a critic, zones and states | module | asked for by the owner; a real design failed on it |
| 27 | Violation telemetry (Grafana) | module | drafted; waits for the owner's answers |
| L | Live checks | runs, no code | v0 is unit-tested, few parts are proven on real tasks |

## Fixes (built)

What was wrong and what was asked for; how it works now is in the specs of modules 01, 14, 15, 17 and 18.

### F1 — Resume after the fix limit
- **Bug.** `family resume` sets `round` to 0 after the fix limit. For a split plan, `coder_phase` and `tester_phase` read round 0 plus `parts.merged` as the first round, so the senior joins the parts again and every junior tester runs again. `parts.integrated` is written and never read.
- **Missing path.** When the human accepts the remaining failures, the coder and the tester still have to run again. Add `family resume <task> --accept`: it records the acceptance as a decision and goes on to the reviewer.
- **Done when:** a test resumes a split task at the limit and gets a plain coder round; another accepts and gets the reviewer.

### F2 — One rejection lists every fault
- `check_reuse`, `check_plan_scope`, `check_split` and the critic's line check stop at the first fault. In the first real run one plan and one split were each rejected three times or more, one fault at a time.
- Collect the faults and reject once with the full list. Put the exact cell and line formats in the planner's, critic's and senior coder's briefs.
- Repeats of one check with different names in the message count as different checks, so a waiver is not offered. Give each check a fixed name.
- **Done when:** a plan with three malformed cells gets one rejection that names all three.

### F3 — Quieter checks
- **Flow audit.** "Context names a file the planner never read" fires on branch names, routes (`/about`), packages (`next/image`) and bare file names: 32 of the open notes are audit notes on the planner. Count only paths that exist in the project, and match a bare name to a read file with that name.
- **Scoped stylesheets.** A stylesheet of one design counts as shared design tokens even when the plan adds only class rules. Treat it as a token change only when a custom property changes.
- **Moved code.** The tester's prompt does not say whether code a task only moves counts as its change, nor that the first test runs every Check line. Say both, so one round finds everything.
- **Test noise.** 12 notes in the owner's inbox come from manual test projects, not real work. Give manual trials their own permission folder.
- **Done when:** the same run would leave no audit note about a route, a branch or a package.

## Modules

### 24 — Tester zones
A senior tester splits the check by zone, and each zone gets its own fresh tester: **code** (commands, requirements), **UX** (states, keyboard, contrast, responsive), **styleguide** (the Check lines). The senior merges their reports into one verdict.
- Small tasks keep one tester: zones start only when the task needs more than one.
- The UX zone needs an answer first: the tester has no browser tools, so browser requirements stay unchecked today. Either it gets read-only Claude in Chrome on localhost, or the human gets a short checklist.
- **Done when:** three planted faults, one per zone, are each found by their own tester in one round.

### 25 — Reviewer zones and a judge for disputes
- On a big change a senior reviewer splits the review: requirements and scope, correctness, project rules.
- The coder may dispute a finding with evidence. A fresh arbiter settles it, as module 19 does for plans, so a wrong finding no longer costs a fix round.
- **Done when:** a wrong finding is dropped by the arbiter without a coder round, and a right one stands.

### 26 — Designer: a critic, zones and states
- A fresh critic compares `design.md` and `tokens.json` with the Figma frame before the coder starts.
- Several screens are split between designers, one after another: they share one Chrome.
- Every interactive element lists its hover, focus and disabled states with contrast, and names the existing UI pattern it reuses. In the first real run a hover state was nearly unreadable and an accordion was built anew beside the shared one.
- **Done when:** a planted low-contrast hover and a duplicated pattern are both stopped before the coder.

### 27 — Violation telemetry (Grafana)
Each broken rule becomes one event with its trace, where Grafana can show it. Off by default. The draft is on the local branch `plan/violation-telemetry`, numbered 22 there; it becomes 27.
The owner decides first: pull or push; employer projects (exclude, hash or allow); what alerts at once; events only or full briefs; who else may use it; whether the improver reads the same events.

## Live checks
Unit tests prove the CLI, not the children's behaviour. The nine open checks are in [08-release](modules/08-release.md#live-checks-on-real-data). Add:
- [ ] modules 18 and 21: a big plan is split, built in the CLI's worktrees and joined
- [ ] module 19: the critic and the arbiter run on a real plan
- [ ] module 20: an auto run in which the decider answers
- [ ] module 22: a merged improvement closes its notes
- [ ] module 23: a `learn` run, and a bug walked back through its journal
- [ ] F1: a real task resumed, and one accepted, at the fix-round limit
- [ ] F3: a token stylesheet planned with `no token change`

## Already fixed, so not in the plan
- Guard denials for chained commands, `find`, `ls` and `grep` (168 notes): the briefs now state the rules (20b). The next real run shows whether that is enough.
- The critic's report that was always refused (19); code names read as files in a split (fix of 2026-12-21).
- Worktrees cut from `main`, files shared by parts, planned deletions (21).

Close these notes before the next `family improve`, otherwise the improver proposes them again: they are older than module 22, which closes notes by itself only for improvements it started.
