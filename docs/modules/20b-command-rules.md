# Module 20b — Command rules: every brief of a child with Bash says how the command guard works

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `fix/command-rules-in-briefs`

## Goal

The family's improver ran on a real project and found about 150 `guard-denial` notes from two tasks. The guard denied the tester 84 times, the coder 58 and the reviewer 26. The children:
- chained or piped commands (`cd x && git diff`, `git log | head`, `2>&1`, `; echo $?`);
- reached for `cat`, `ls`, `find`, `grep` or `rm`;
- ran git commands that are not read-only.

Their briefs said only "run only the commands in stack.md and read-only git", which never told them what the guard checks. Every denial costs a call. The owner approved the improver's proposal: say it up front.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **One shared paragraph, `## Commands`**, written once in `bin/family` (`command_rules`) and added to every brief of the coder, the tester and the reviewer, in every phase: the role's own brief, the senior coder's split and join, the parts, the junior and senior testers, and the plan's critic, arbiter and decider | one text cannot drift between roles or phases |
| D2 | It says: one plain command per call, with no `cd`, `&&`, `;`, `|`, redirection, `$(…)`, backticks or `echo $?`. Read files with Read, Glob and Grep (`git grep` when Grep is missing), never `cat`, `ls`, `find`, `grep` or `rm`. Git only with the verbs of `roles.GIT_READ`, and a refused command is not retried in variants | that is exactly what the guard refuses, and what to use instead |
| D3 | **The git verbs are built from `roles.GIT_READ`** in the f-string | the brief and the guard cannot disagree |
| D4 | **Nothing else changes**: no `tools:` line, no guard list, no hook, no `lib/roles.py`. The planner, designer and improver have no Bash and do not get the paragraph | the paragraph only states what the guard already enforces; no child's permissions change |

Since [module 32](32-steady-tester.md) such a character is allowed inside quotes in a git command, and the paragraph names `git ls-files` for an app without Glob.

## Done when

- [x] every brief of the coder, the tester and the reviewer has the paragraph, in every phase
- [x] the planner's, designer's and improver's briefs do not
- [x] the paragraph's git verbs equal `roles.GIT_READ`
- [x] `scripts/check.sh` passes

## Out of scope

The improver's other findings from the same runs: a plan check that rejects one fault per run, `resume` after the fix-round limit, and a path to accept exceptions and go on.
