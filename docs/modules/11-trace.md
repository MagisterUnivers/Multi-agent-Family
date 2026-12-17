# Module 11 — Trace: a debug mode that logs every step

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/11-trace`

> Module 12 ([12-tracer.md](12-tracer.md)) makes the trace a base part of the family: briefs, reports, each child's tokens and tool calls are recorded in every run, and debug mode adds whole transcripts. The decisions below about debug-only tracing and per-call hooks for the children are replaced there.

## Goal

A run shows only its result. A debug run should also show how it got there: every family command, every child, every tool call, the tokens each child spent and where the run failed. The traces stay on the machine, outside every project, after the task is deleted. Across many runs they show which step fails most often and where tokens go. Mom shows a summary after a debug task, and the improver reads the summaries as it reads the inbox, so the family can propose changes to itself from what really happened.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **Debug is per project**: `family debug on\|off\|status` creates or removes `.family/debug`. `/family:mom debug <task>` turns it on and runs the task. Without the file nothing new is written | a trial run in one project must not log every other project; one switch, visible in the folder |
| D2 | **Traces live outside the project**: `<permission dir>/traces/<project>/<task>/trace.jsonl`, one JSON object per line, appended under a lock. `family done` leaves them | the owner wants them always there for tracing, also after a task is cleaned up |
| D3 | **What the CLI records**: every family command (name, arguments without the token, exit code, time, the reason of a failure), each brief (role, size), each report (accepted or rejected and why), each wait for the human and its reason | the CLI knows the task and the role; these are the steps that fail |
| D4 | **What the hooks record** (only when `.family/debug` exists in the session's project): every tool call, by Mom or a child (role, tool, target, success or failure, size of the result, time); at a child's end its tokens (input, output, cache read, cache write), turns, tool calls and time, from the child's transcript; at the end of each of Mom's turns her session's tokens so far | tokens and tool calls show what is wasteful; the transcript is the only place the real usage is |
| D5 | **No content in a trace**: a file path relative to the project; a shell command whole only when it is one of `stack.md`'s commands, else its program alone (as the inbox does); never file contents, command output or a tool's input text. Sizes are counted, not kept | traces outlive tasks and are read by the improver; secrets and code must not end up there |
| D6 | **The task of a hook event** comes from `.family/trace.json`, which `family brief` writes (task and role) and `family report` keeps; Mom's own calls outside a child go to the same task. Without it the event goes to `-` | hooks know the agent, not the task; children run one at a time, so the last brief names the task |
| D7 | **`family trace [<task>]`** prints a summary of one task (the latest by default): per role tokens, tool calls, failures and time, the five most expensive tool calls, and every failure in order. **`family trace --all`** sums every task of every project: per role the runs, failures, rejected reports, guard denials and tokens per run, the most frequent failures first | the two questions: what happened in this run, and which step fails most often |
| D8 | **The improver reads the traces**: `family improve` adds `traces.md` (the `--all` summary) to the improvement task, next to `inbox.md`, and runs when either has something. A grantee's copy drops project and task names and paths, as `inbox.md` does | the improver proposes from the family's real behaviour, not only from its failures |
| D9 | **Mom after a debug task** runs `family trace <id>`, shows the human the tokens per role and the failures in a few lines, and offers `/family:mom improve` when it shows waste or failures | the human sees the cost of the run and decides whether the family should change |
| D10 | **The hooks are cheap when debug is off**: a shell test for `.family/debug` runs before Python, so a session that is not debugging starts no interpreter | the hooks run on every tool call of every session where the plugin is installed |
| D11 | Mom's token count is approximate: her session may hold more than one task, so it is attributed to the task named in `.family/trace.json` at the end of each turn | the hook sees her whole session, not one task |
| D12 | `lib/trace.py` is protected, as `lib/inbox.py` is: it runs inside the hooks | a proposal must not change what the family records about itself |

## Files this module adds or changes

- `plugins/family/lib/trace.py` (new): where traces live, the debug switch, the redaction, append under a lock, reading a child's transcript for tokens, the summaries.
- `plugins/family/hooks/trace_hook.py` (new): the PreToolUse, PostToolUse, PostToolUseFailure, SubagentStop and Stop hook; never blocks anything.
- `plugins/family/hooks/hooks.json`: the trace hooks, behind the `.family/debug` test.
- `plugins/family/bin/family`: `debug`, `trace`; records commands, briefs, reports and waits; `.family/trace.json`; `improve` writes `traces.md`.
- `plugins/family/lib/roles.py`: `trace.py` protected; the improver's inputs include `traces.md`.
- `plugins/family/skills/mom/SKILL.md`: `debug <task>`, `trace [<id>]`, the summary after a debug task, `improve` with traces.
- `plugins/family/agents/improver.md`: read `traces.md` as well as `inbox.md`.
- `plugins/family/skills/mom/templates/proposal.md`: Notes may name trace findings.
- `plugins/family/hooks/write_guard.py`: a denial is traced once, by the guard itself; a failing trace never weakens the denial.
- `scripts/test_trace.py` (new) and `scripts/check.sh` (runs it).
- `README.md`, `ROADMAP.md`, `CHANGELOG.md`, `CLAUDE.md` (layout).

## Done when

- [x] `family debug on` creates `.family/debug`, `off` removes it, `status` says which; without it no trace is written
- [x] with debug on, every family command adds a line with its exit code; a failed one carries its reason; the token never appears
- [x] a brief writes `.family/trace.json`; a hook event without a task in it goes to `-`
- [x] a tool call is recorded with role, tool, target and result size; a shell command outside `stack.md` is reduced to its program; file contents and outputs never appear
- [x] a child's end is recorded with tokens summed once per message from its transcript
- [x] `family trace <task>` and `family trace --all` print the summaries; `family done` leaves the trace
- [x] `family improve` writes `traces.md` and runs with an empty inbox when traces exist; a grantee's copy has no project, task or path
- [x] a hook never blocks or fails a tool call, whatever its input
- [x] `scripts/check.sh` passes

## Out of scope

- A viewer or dashboard: the summaries are text; the JSONL can be read by any tool.
- Cleaning old traces automatically: the owner deletes a folder under `traces/` when he wants.
- Prices in money: tokens only; prices change and depend on the model.
