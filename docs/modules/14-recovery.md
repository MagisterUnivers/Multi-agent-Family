# Module 14 — Recovery: a task does not stop on a report the family can fix itself

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/14-recovery`

## Goal

Every rejected report stops the task until the human answers, and the human may not be watching. Most rejections are the child's slip (a file not named, a section missing), which the child can fix when it is told what was wrong. Some are the family's own rule misfiring, which only a change to the family fixes for good. The task should go on in both cases, without the family changing itself while it runs.

The owner asked for a "fixer" that patches the family during a run and reverts it afterwards. It is not built, for these reasons:
- a fixer rewarded for finishing tasks is pushed to loosen the check that stopped it;
- a fixer that can edit the family can edit the write guard, the gate and the checks, so a child misled by a prompt in foreign code would have a way around all of them;
- a grantee's copy must stay unmodified, so the fixer would work only on the owner's machine;
- a task run on rules that are not in `main` was checked by a family nobody merged.

This module reaches the same end, a task that finishes, with a narrow, recorded exception instead.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **Retry.** A rejected report goes back to the same child, not to the human. Its next brief quotes the rejection and says its files are still in place: fix what the rejection names. The child runs one model up (module 13's escalation) | the child that slipped is the cheapest one to fix its own output |
| D2 | **At most two retries per child in a row**; a third rejection waits for the human, as before | a child that fails three times needs a person, not more tokens |
| D3 | **Waiver.** When the same check rejects the same child twice in a row, the rule is more likely wrong than the child. `family report <task> <role> <token> --waive` then accepts the report without that one check. "The same check" means the same faults once paths and numbers are removed, as the inbox compares notes; one path or five is the same fault. A report's checks run together and one rejection lists every fault, so any other check that fails still rejects it. Only the faults behind a missing section of the same file stay unseen that time | the task finishes, and only the check that misfired twice is skipped, once |
| D4 | **Who waives.** On the owner's machine Mom runs the waiver herself and tells the human in one line. On a grantee's machine the task waits and Mom asks the human, who may waive it | the owner owns the rules; a grantee only uses them |
| D5 | **Never retried, never waived:** a report without this run's session token, a named file outside the project or outside the role's paths, a change to `.git/` or `.claude/`, a protected file of the family repo (changed, or in an improver's proposal), an issue draft that names this machine's paths or project. They wait for the human at once | these are the family's boundaries, not its rules; no retry or waiver may cross them |
| D6 | **Retried but never waived:** an unreadable report header, an unknown status, a named file that does not exist, a missing main output | without them there is no report to accept |
| D7 | **A waiver is evidence.** It is noted in the inbox (kind `waiver`, the check and the task) and in the trace. An open waiver makes an improvement due after the task, without waiting for two finished tasks or a day | the improver turns the waived rule into a proper fix; the owner merges its PR; the waiver is then no longer needed |
| D8 | Parts of a split plan (module 13) keep waiting for the human on a rejection | a retried part would need a new worktree; a later module can add it |

[Module 33](33-clear-rules.md) changed D1 and D3: the first rejection goes to the very child that wrote the report, and the waiver also opens when the rejections alternate between checks.

## Files this module adds or changes

- `plugins/family/bin/family`: rejections are graded (`Strict`, `Hard`); retry; `--waive`; the brief of a retried child; the waiver in the improve rule.
- `plugins/family/lib/inbox.py`: the `waiver` note kind.
- `plugins/family/skills/mom/SKILL.md`: retries and waivers; `plugins/family/agents/improver.md`: a waiver points at the rule to fix.
- `scripts/test_family_cli.py`, `scripts/test_trace.py`; `README.md`, `ROADMAP.md`, `CHANGELOG.md`.

## Done when

- [x] a first rejected report sends the child back with the rejection in its brief, one model up, and the task does not wait for the human
- [x] the same check rejecting twice offers a waiver: Mom runs it on the owner's machine and asks the human elsewhere; `--waive` accepts the report without that check only
- [x] a third rejection in a row waits for the human
- [x] a report with several faults is rejected once, with all of them in the message
- [x] a waiver of `changes.md`'s own checks never skips a boundary or a token or dependency change
- [x] a wrong token, a write outside the role's paths, a hidden or protected file are never retried or waived
- [x] a waiver is noted in the inbox and the trace, and makes an improvement due after the task
- [x] `scripts/check.sh` passes

## Out of scope

- Changing the family while a task runs. Fixes reach the family only as a proposal from the improver, built as a PR and merged by the owner.
- Retrying a rejected part of a split plan (D8).
