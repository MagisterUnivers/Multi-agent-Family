# Module 12 — Tracer: every run traced, and improvements that start themselves

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/12-tracer`

## Goal

Module 11 traced a run only in debug mode. The owner wants the trace to be a base part of the family, kept by a **tracer** role: every run records what each child was asked and what it returned, and a debug run records everything the transcripts hold. On that data the family starts its own improvement when enough failures have piled up, instead of waiting for someone to type `improve`.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The tracer is a deterministic role, not an agent**: the CLI and the hooks (`lib/trace.py`, `hooks/trace_hook.py`). It spends no tokens and cannot forget a step | recording is mechanical; a model would cost tokens on every task and could miss or invent events (the owner's choice) |
| D2 | **Base trace, always on** in every project with `.family/`: every family command; each brief (what the child was asked, token removed) and each report (what it returned, token removed) as files; each child's end with its tokens, turns, time and **every tool call** (tool, target, success or error, result size, time), read from its transcript once at its end; Mom's session tokens at the end of her turns while a task is current | "what it asked and what came back" for every run, without a hook on every tool call |
| D3 | **Full trace in debug mode** (`family debug on`, as in module 11): everything of the base trace, plus a copy of each child's whole transcript and of Mom's transcript (appended turn by turn from where the last copy ended), plus Mom's own tool calls as they happen. `family trace <task> --full` prints the run as a story: each brief, every text the model wrote, every tool call with its result, each report | everything the transcripts hold |
| D3b | **Every step tracked in debug**: `family report` prints a `trace:` line for the child it accepted (tokens, turns, tool calls, failures with their error, the largest result, time, model), and Mom shows it to the human before the next child | the owner wants each child's tracking during a debug run, not only a sum at the end |
| D4 | **The model's thinking cannot be traced**: Claude Code keeps only a signature of each thinking block in the transcript, its text is empty. The full trace has everything else the model wrote | checked on real transcripts; the spec says so instead of promising it |
| D5 | **Children's tool calls come from their transcript**, not from a hook per call: the transcript has the call, its result, an error flag and both timestamps. The `PostToolUse` hooks run only in debug mode and only for Mom and agents outside the family | one read per child instead of a Python start per tool call |
| D6 | **The base trace holds no secrets but keeps local context**: the session token is removed from every brief and report; tool targets and commands follow module 11's rule (a shell command whole only when it is a `stack.md` command). Everything stays on the machine, under `~/.claude/family/traces/`; a grantee's improver gets only the redacted sums | briefs and reports are the family's own text; the token is the one secret in them |
| D7 | **Debug copies are never deleted; how much they may grow depends on the disk.** While the disk that holds `~/.claude/family/traces/` stays under 80% full (after the copy), copies grow with no limit. Once it is fuller, they may use up to 2048 MB (`family trace --limit <MB>` changes it); past that, a new copy is skipped, the skip is an event (`copy-skipped`, with the reason) and the child's `trace:` line says so. Events, briefs and reports are always written. Measured on the owner's machine: a child's transcript is 0.7 MB (median, 1.2 MB p90), Mom's session 3 MB (20 MB p90), so one debug run of five children is about 10–25 MB and 2 GB holds 80–200 runs | the owner's review (round 1): the tracer must not delete debug data, and a fixed 2 GB is too little on a large free disk and right on a full one |
| D8 | **An improvement is due** when the open inbox notes weigh at least 6 (fix loop at its limit 3, the human's note 3, rejected report 2, blocked 2, stopped 2, needs-human 1, guard denial 1, review finding 1), plus 3 for every failure seen in two or more tasks, plus 3 for a role whose last 5 traced runs failed in more than a third, **and** at least 2 tasks finished since the last improvement, **and** the last improvement started at least 24 hours ago, **and** no improvement is open. Only notes and reports newer than the last improvement count, so a proposal that went to the owner does not trigger the same improvement again | enough data that one bad run does not trigger it, a pause so it does not run every task, one at a time |
| D9 | **When it is due, Mom starts it herself** on the owner's machine: after the task that made it due is finished, `next:` says so with the reasons; Mom tells the human in one line and runs the `improve` flow. A small proposal she approves and opens as a PR, a big one waits for the human, the merge is always the human's. On a grantee's machine she only offers it | the owner's choice; the existing approval rules still guard what reaches `main` |
| D10 | `family improve due` prints whether an improvement is due, with the score and what is missing; the CLI keeps when the last one ran and which tasks finished since in `<permission dir>/improve-state.json` | the rule is the CLI's, testable, not Mom's judgement |

## Files this module adds or changes

- `plugins/family/lib/trace.py`: the base trace; one pass over a transcript for tokens and tool calls; briefs and reports as files; transcript copies, the room rule (disk share, then the limit) and the story.
- `plugins/family/hooks/trace_hook.py`: `SubagentStop` for family children and `Stop` in every mode; `PostToolUse` only in debug, only for Mom and agents outside the family; copies in debug.
- `plugins/family/hooks/hooks.json`: `SubagentStop` matches `family:` agents; each hook behind a shell test.
- `plugins/family/bin/family`: briefs and reports saved; `trace --full`, `trace --limit`; `improve due`, the score and the state; `next:` names a due improvement after a finished task.
- `plugins/family/skills/mom/SKILL.md`: the tracer, the base trace, a due improvement.
- `scripts/test_trace.py`; `README.md`, `ROADMAP.md`, `CHANGELOG.md`; `docs/modules/11-trace.md` points here.

## Done when

- [x] without debug, a run records commands, briefs, reports, each child's tokens and tool calls from its transcript, with no token anywhere
- [x] in debug, `family report` prints the accepted child's `trace:` line
- [x] in debug, the child's and Mom's transcripts are copied (Mom's appended from the last end), and `family trace <task> --full` tells the run
- [x] copies grow freely while the disk is under 80% full; past it, up to the limit; then a new copy is skipped with a `copy-skipped` event and a line in the child's step; no copy is ever deleted; events, briefs and reports stay
- [x] `family improve due` follows D8, and `next:` after a finished task names a due improvement on the owner's machine and only offers it to a grantee
- [x] a hook never blocks or fails a tool call, whatever its input
- [x] `scripts/check.sh` passes

## Out of scope

- Recovering the model's thinking (D4).
- Tuning the weights from data: they are constants in `bin/family`, and an improvement may propose new ones.
