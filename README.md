# Multi-agent Family

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

A family of Claude Code agents that build front-end features together.
**Mom** (the main session, through the `/family:mom` skill) takes a task and hands it to her children:

| Child | Job | Can edit code |
|---|---|---|
| `family:planner` | detects the project's stack, writes the plan | no |
| `family:designer` | reads Figma Dev Mode through Claude in Chrome, writes the design and tokens 1:1 | no |
| `family:coder` | implements the plan in the project's own stack | **yes** |
| `family:tester` | runs lint, type-check, tests and build, and writes browser steps for you | no |
| `family:reviewer` | reviews the change against the project's rules and the task's scope, without knowing why it was written | no |
| `family:improver` | reads the family's own failures and proposes one fix to the family | no |

Children never talk to each other. They hand work over through files in `.family/tasks/<task-id>/` in the target project, and each role keeps its own memory in `.family/roles/<role>/`. A hook stops a child from writing anywhere else, and lets it run only the project's own commands and read-only git (a guard, not a sandbox: those commands run the project's code).
If you keep a styleguide in `~/.claude/family/styleguide/styleguide.md` (rules with IDs such as `S-TS-01`, decided conflicts, a Projects table of tags), it is the family's base: the coder writes by it, the reviewer cites it, and where it covers a topic it wins over the project's instruction files. It stays on your machine: the family ships none.
Built only on Claude Code: subagents, skills, hooks and Claude in Chrome.

> **Status:** v0. Every module is built; the live checks run on real tasks. See [`CHANGELOG.md`](CHANGELOG.md) and [`ROADMAP.md`](ROADMAP.md).

## Use

```
/family:mom <task>               a new task: brief, route, then the children one by one
/family:mom auto <task>          the same, with one go for the whole route (no stop after the plan)
                                 Mom picks a mode: only the children the task needs (fix, review-fix,
                                 investigate, …; see skills/mom/SKILL.md), and you can change it
/family:mom tasks                task ids with their state and title
/family:mom stop                 pause the task and switch Mom off (saying "stop" works too)
/family:mom resume [<task-id>]   bring Mom back to a task, also from a new session
/family:mom debug <task>         a trial run that records every step (debug stays on until debug off)
/family:mom trace [<task-id>]    the trace of a run: tokens per role, largest tool results, failures
/family:mom inbox                the family's own failures, collected for the Improver
/family:mom improve              the Improver proposes one fix from them and the traces: the owner's family builds it as a PR
                                 on a yes; anyone else gets an issue draft to send to the owner
/family:mom done <task-id>       delete a finished task's folder (role memory stays)
/family:mom selftest             every child can write its own files and nothing else
```

Once started, Mom stays on: each next message is about her task. She waits for your go on the route and again after the plan, and switches off when you say stop or run another command.

## Install

You need Claude Code, `python3` (3.9 or newer), `git` and `ssh-keygen` (it checks the signatures). The designer also needs the Claude in Chrome extension, signed in to Figma.

```bash
claude plugin marketplace add MagisterUnivers/Multi-agent-Family
claude plugin install family@multi-agent-family --scope user
```

Put the two files of your permission ID (`permission.txt`, `permission.txt.sig`) into `~/.claude/family/`.
A permission works only on the machines it was issued for: when you ask, send your machine ID. `/family:mom` prints it in its "blocked" message.
Then run `/reload-plugins` in an open session, or start a new one.
Without a valid permission ID, or on a modified copy, the family refuses to start.

## Develop

Clone the repo and install from the clone, so edits load from your folder:

```bash
claude plugin marketplace add /path/to/multi-agent-family
claude plugin install family@multi-agent-family --scope user
```

After an edit: `scripts/check.sh`, then `/reload-plugins`, then `/family:mom selftest`.
See [`CLAUDE.md`](CLAUDE.md) for the rules of the repo.

## License

Proprietary, all rights reserved. Copyright (c) 2026 Andrii Shaposhnikov.
No one may use, install, copy, modify or distribute this project, in whole or in part, without his written permission and a personal permission ID.
To ask, email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). Full terms: [LICENSE](LICENSE).
