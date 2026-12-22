# Module 17 — Flow audit: the improver learns from runs that looked fine

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/17-flow-audit`

## Goal

The improver learns only from what the CLI already calls a failure: a rejected report, `blocked`, a fix loop at its limit, a guard's denial, a waiver. A run that passed every check but went wrong leaves nothing in the inbox. Example: a planner that never opened the design system plans a hard-coded red, the coder builds it and the tester passes it. The owner cannot think of every such case ahead; the family should notice them itself.

Every run is already traced (module 12): each brief and report, each child's tool calls with their targets, and each child's tokens. This module compares what the children **say** (their plan, reports and test reports) with what they **did** (the trace), and what the family delivered with what the human kept. A mismatch becomes an inbox note the improver works from.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **An audit runs when a task finishes**, once, from the trace and the task's files, with no model: plain checks, no tokens | it costs nothing, so it can run on every task |
| D2 | **Claimed but not done.** The audit notes: a file the plan's Context names that the planner never read (Read, Grep or Glob; a route, a branch, a package or a bare name is no file); a coder that never read `plan.md`; a command the test report lists that the tester never ran; a reviewer that approved without reading any changed file or running read-only git | a report is what a child says; the trace is what it did. A planner that "read the design system" without opening it is exactly the red-button case |
| D3 | **Fix rounds are attributed.** A task that needed a fix round gets a note naming the checker (tester or reviewer) and its first failure or finding, against the coder | one fix round is normal; the same reason in two tasks is a gap the improver should close |
| D4 | **The human's correction.** When the coder's report is accepted, the family keeps a hash of each file it changed. At `family done`, a file that changed since is noted: the human corrected what the family delivered. Kind `human-fix`, weight 2 | the most honest signal there is: if the human had to fix it, the flow was not right |
| D5 | **Waste.** A child that read the same file four times or more, and a child whose tokens are over three times the median of its role's last 20 runs in other tasks (with at least five of them), get a note | where to look first to make runs cheaper |
| D6 | **Notes, not verdicts.** Every finding is an inbox note of kind `audit` (weight 1) or `human-fix` (weight 2), with the task and the role. Notes from two tasks with the same signature weigh more (module 12), so a one-off does not start an improvement, a pattern does | the audit cannot know why something happened; the improver reads the trace and decides |
| D7 | **The improver reads audit notes as gaps**: the flow passed every check, so the cause is a missing rule in a prompt or a missing check in the CLI. Its proposal names which, as modules 15 and 16 did by hand | the owner: teach the improver to see that a flow was not right, not only to file reports |
| D8 | `family done` prints the audit's findings in one line each, so the human sees them before the task folder goes | the human may know the reason and can note it |

## Files this module adds or changes

- `plugins/family/bin/family`: the audit, the delivered hashes, the audit at finish and at `done`.
- `plugins/family/lib/inbox.py`: the kinds `audit` and `human-fix`.
- `plugins/family/agents/improver.md`, `plugins/family/skills/mom/SKILL.md`: what the notes mean and what to do with them.
- `scripts/test_family_cli.py`; `README.md`, `ROADMAP.md`, `CHANGELOG.md`.

## Done when

- [x] a planner whose Context names a file it never read gets an audit note; a route, a branch or a package does not
- [x] a coder that never read the plan, a tester that lists a command it never ran, a reviewer that approved without reading the change get one each
- [x] a task with a fix round gets a note naming the checker and its first failure
- [x] a file the human changed after the coder's accepted report gets a `human-fix` note at `family done`
- [x] repeated reads and a child far over its role's median tokens get a note
- [x] the audit runs once per task and never breaks a run
- [x] `scripts/check.sh` passes

## Out of scope

- A retrospective by a model over the whole trace: a later module, run only when the audit or a cost outlier flags a task.
- Proposals made from a single note: the improvement rule (module 12) decides when the evidence is enough.
