# Multi-agent Family

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

[![check](https://github.com/MagisterUnivers/Multi-agent-Family/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/MagisterUnivers/Multi-agent-Family/actions/workflows/check.yml)
[![release](https://img.shields.io/github/v/release/MagisterUnivers/Multi-agent-Family)](https://github.com/MagisterUnivers/Multi-agent-Family/releases)
[![license: proprietary](https://img.shields.io/badge/license-proprietary-red)](LICENSE)
[![built on Claude Code](https://img.shields.io/badge/built%20on-Claude%20Code-d97757)](https://code.claude.com)

**A family of Claude Code agents that build front-end features together.** You give a task to **Mom**. She plans who does what and hands the work to her children one at a time: a planner, a designer, a coder, a tester, a reviewer and an improver. Each child has one job and its own tools, and children pass work on through files. The family checks its own work, goes back to the coder at most twice, and learns from its own failures through pull requests that you review.

It is one Claude Code plugin, built only on what Claude Code already has: subagents, skills, hooks and Claude in Chrome. There is no server, no paid MCP and no dependency beyond `python3`, `git` and `ssh-keygen`.

> **Status:** v0.1.0 is released. Every module of the [roadmap](ROADMAP.md) is built and unit-tested; live runs on real projects are under way. Changes are in the [changelog](CHANGELOG.md).

## Contents

- [The idea](#the-idea)
- [How it works](#how-it-works)
- [The family](#the-family)
- [Modes: only the children a task needs](#modes-only-the-children-a-task-needs)
- [Boundaries and protection](#boundaries-and-protection)
- [Styleguide](#styleguide)
- [Models and parallel coders](#models-and-parallel-coders)
- [Recovery](#recovery)
- [The tracer and self-improvement](#the-tracer-and-self-improvement)
- [Commands](#commands)
- [Install](#install)
- [Stay up to date](#stay-up-to-date)
- [Project layout](#project-layout)
- [Documentation](#documentation)
- [Develop](#develop)
- [License](#license)

## The idea

One agent that plans, codes, tests and reviews its own work tends to agree with itself. Its context fills with everything at once, and it marks work as done when the tests it wrote itself pass. People solve this with a team: one plans, one builds, another checks with fresh eyes, and someone decides when to stop.

The family copies that team inside Claude Code:

- **One role, one responsibility.** The planner never writes code. The reviewer never edits it. Claude Code enforces each role's tools, so the prompt does not have to.
- **One writes, a fresh one checks.** The reviewer does not know why the code was written. It reviews the change against the project's rules and the plan's scope, nothing else.
- **Files, not chat.** Children never talk to each other. Each one reads its brief and the task folder and writes its own file: `plan.md`, `changes.md`, `test-report.md`, `review.md`. The next child starts from those files, not from a long conversation.
- **The project decides.** The family reads the project's stack, commands and rules and works in them, not in the agent's taste.
- **Bounded loops.** At most two rounds back to the coder, then Mom asks you: fix on, accept what is left, or stop.
- **Fewer agents is better.** A multi-agent run costs many times the tokens of one chat. Mom runs only the children a task needs.
- **No invented values.** Every size, spacing and colour is written down before the code with a quote of where it comes from: the ticket, Figma, the code or your decision. One that no source has is a question to you. Without a design a new element looks like the nearest one the project has: the plan shows it, nobody asks.
- **It improves itself only through pull requests.** Failures and traces of real runs become proposals. A small one Mom approves, a big one you approve, and the change is always a PR the owner reviews, signs and merges.

## How it works

```mermaid
flowchart LR
    H([You]) -- task --> M{{"Mom<br/>/family:mom"}}
    M -- route and go --> H
    M --> P[Planner<br/>plan.md]
    P --> D[Designer<br/>design.md, tokens.json]
    D --> C[Coder<br/>changes.md]
    C --> T[Tester<br/>test-report.md]
    T --> R[Reviewer<br/>review.md]
    T -. fail, at most 2 rounds .-> C
    R -. changes, at most 2 rounds .-> C
    R --> M
    M -- summary, uncommitted changes --> H
    M -. failures and traces .-> I[Improver<br/>proposal.md]
    I -. PR to the family .-> O([Owner])
```

1. **Brief.** Mom writes down the task in your words and the ticket's acceptance criteria word for word (`AC1…`), or yours when there is no ticket.
2. **Route.** She picks a mode (the children this task needs), shows it to you with the acceptance criteria, and waits for a go.
3. **Children, one at a time.** For each child, the `family` CLI prints a brief with its inputs, outputs and boundaries. Mom spawns the child with that brief, saves its answer and lets the CLI check the report. A report that does not match the files on disk or in git is rejected.
   Every plan goes to a fresh **critic** before your go. The planner answers each comment, and a fresh **arbiter** settles the blocking ones it disputes, so the author never judges criticism of its own plan.
4. **Fix loops.** A failing test report or a review with changes sends the task back to the coder, at most twice.
5. **Done.** Mom tells you what each child did. The coder's changes stay in your working copy, uncommitted: you review and commit them.

Everything lives in the project you work on, in `.family/` (kept out of git automatically):

```
.family/
  stack.md              the project's stack and commands (planner)
  project/              where the rules, design system and content layer live (planner):
                        rules.md, design-system.md, content.md
  roles/<role>/         each role's long-lived memory
  tasks/<task-id>/      one task: brief.md, plan.md, design/, changes.md,
                        test-report.md, review.md, status.json, <role>/ drafts
```

The CLI behind Mom (`plugins/family/bin/family`) is deterministic and covered by tests: folders, task state, routes, briefs and report checks are the same every time. Mom decides; the CLI keeps the books.

## The family

| Child | Job | Edits code |
|---|---|---|
| **Mom** (`/family:mom`) | the main session: takes the task, picks the route, briefs the children, keeps you informed | no |
| `family:planner` | reads the repository first (its rules, the styleguide, the design system, the content layer), then writes the plan: context, requirements, out of scope, what to reuse or create, options weighed, decision, steps, files, risks. Asks the human before any shared change | no |
| `family:designer` | reads a Figma frame in Dev Mode through Claude in Chrome and writes the design and W3C DTCG tokens 1:1, mapped onto the project's own tokens | no |
| `family:coder` | implements the plan in the project's own stack and style; never commits | **yes** |
| `family:tester` | runs the project's lint, type-check, tests and build, proves every requirement, measures every visual value on your running page, and writes down the steps only you can do | no |
| `family:reviewer` | reviews the change fresh, without knowing why it was written: verified `file:line` findings and a verdict | no |
| `family:improver` | reads the family's own failures and traces and proposes one change to the family | no |

## Modes: only the children a task needs

| Mode | Children | For |
|---|---|---|
| `full` | planner coder tester reviewer | a feature or a change |
| `ui` | planner designer coder tester reviewer | UI from Figma |
| `fix` | coder tester | a small, clear fix in a known place |
| `check` | tester | does it pass? |
| `check-fix` | tester coder tester | find what fails, fix it, check again |
| `review` | reviewer | a review only |
| `review-fix` | reviewer coder reviewer | review, fix the findings, review again |
| `plan` | planner | a plan only |
| `investigate` | planner tester | find out before changing anything |
| `investigate-ui` | designer tester | compare the screen with the design |
| `review-improve` | reviewer improver | review a change and improve the family from it |

Mom picks the mode from the task's signals and says why in one line. You can change it before the go.

## Boundaries and protection

- **Write guard.** A hook keeps every child inside the paths its role may write. The coder writes project files; every other child writes only its own files in the task folder.
- **Command guard.** Children run only the commands listed in `.family/stack.md` and read-only git. Anything that chains, redirects or substitutes is refused, and the checking roles may not add output or config flags. It is a guard, not a sandbox: those commands run the project's own code.
- **Browser guard.** The designer may only read, on figma.com. The tester may open only pages of your machine (`http://localhost…`), where it reads, measures with one fixed script, and uses the page as its user does: clicks, typing and keys, alone or with Shift. No drag, no right click, no key held with Cmd, Ctrl or Alt, no other JavaScript. The guard sees the call, not the page a link leads to: there the browser extension's own permission per site stands. No other child uses the browser.
- **Secret guard.** A child may read `.env`, but not pass a secret on: a file, a command, a browser address or a final answer that holds a value from the project's `.env*` files, or anything shaped like a common key, is refused. Children never write `.env*` files, and traces show `[secret]`. It stops accidents, not a value that was split or encoded, and it does not watch Mom, who runs in your own session.
- **Spawn gate.** No `family:*` child starts without a valid, signed permission ID for this machine, and, for everyone but the owner, on an unmodified copy (a signed integrity manifest). The write guard and the CLI each check the license again with their own code, so no single edit switches it off.
- **Whose copy it is.** Every start prints `licensed to <name> (<permission ID>, <scope>)`, and every task brief carries that line. Removing it, like any other license check, breaches section 4 of the [LICENSE](LICENSE).
- **Protected files.** In the family's own repo, the license, the protection and its checks are changed only by the owner, by hand.

## Styleguide

If you keep a styleguide in `~/.claude/family/styleguide/styleguide.md` (rules with IDs such as `S-TS-01`, decided conflicts, and a Projects table of tags), it becomes the family's base. The coder writes by it, the tester runs its `git grep` checks, and every rule finding of the reviewer names its rule. Where the styleguide covers a topic, it wins over the project's instruction files; rules tagged for another project are skipped. Rules the reviewer could not cite collect in `candidates.md`. The styleguide stays on your machine: the family ships none.

## Models and parallel coders

Each child runs on the cheapest model that can do its step, and `family` names it in every next step: the tester on Haiku (on Sonnet when it uses the page), the coder on Haiku when the plan is small, the planner, designer, reviewer and improver on Sonnet. A fix round or a rejected report moves that role one model up (Haiku, Sonnet, Opus). A big plan (six files or more) goes to a **senior coder** on Sonnet first: it writes the shared code every part needs (the contracts) and cuts the plan into parts that share no file. Mom then starts one Haiku coder per part at the same time, each in a git worktree `family` cuts from your working copy's state, contracts included; `family` merges the parts into your working copy, and the senior joins them, fixing only the seams and adding what the parts need in shared files. Junior testers on Haiku then prove each part's requirements at the same time, and a **senior tester** runs the project's commands once and proves what crosses parts. The tracer prices every run at the rates of the Claude pricing page, fetched again for every task, so you see what each role and each model cost.

## Recovery

A rejected report does not stop the task. The first time it goes back to the same child (the coder of a part too), which still knows what it read, with every fault found; the second time a new child runs one model up. When every check that rejects it has rejected it before, the rule probably misfires: on the owner's machine Mom skips that one check for this report and says so (elsewhere the human decides). The skipped check, the waiver, is noted for the improver and makes an improvement due right after the task, so the rule is fixed by a pull request you merge. The family never changes itself while a task runs. Its boundaries are never skipped: the session token, the paths each child may write, the protected files.

## The tracer and self-improvement

- **Inbox.** The family notes its own failures by itself: rejected reports, fix loops at their limit, guard denials, stops with a reason. `/family:mom inbox` lists them.
- **Flow audit.** A run can pass every check and still go wrong. When a task finishes, `family` compares what the children said with what the trace shows they did: a file the plan names that the planner never opened, a command the test report lists that never ran, a review that never read the change, a fix round and why, a child far over its usual tokens. At `done` it notes every file you changed after the coder delivered it. These notes teach the improver what the checks missed.
- **Tracer.** Every run is traced in `~/.claude/family/traces/<project>/<task>/`, outside the project: each family command, what each child was asked (its brief) and what it returned (its report), its tokens and every tool call it made. The events hold no file contents and no command arguments, and the session token is removed. `/family:mom debug <task>` adds whole transcripts: everything the models wrote, every tool call with its result (the models' thinking is not in any transcript); the copies are never deleted: they grow freely while the disk is under 80% full, past that up to 2 GB, and then new ones are skipped. `/family:mom trace` shows tokens per role, the largest tool results and every failure; `family trace <id> --full` tells a debug run; `family trace --all` sums every run and shows which step fails most often.
- **Improvements that start themselves.** When enough evidence has piled up since the last improvement (inbox notes weighing at least 6, failures repeated across tasks, a role failing in its last runs), at least 2 tasks have finished and a day has passed, Mom starts an improvement herself after the task she is on (on a grantee's machine she offers it). `family improve due` shows the score.
- **Improver.** `/family:mom improve` reads the inbox and the traces, finds the cause in the family's prompts, templates or CLI, and writes one proposal. A small one (at most 4 family files, no new dependency, no new permission) Mom approves and builds as a PR; a big one waits for you. On a grantee's machine the proposal becomes an issue draft for the owner, with no project names or paths.

## Commands

Everything you can run, in one place. `<…>` is yours to fill in, `[…]` is optional.

### Give Mom a task

In a Claude Code session opened in the project the task is for:

| Command | What it does |
|---|---|
| `/family:mom <task>` | a new task: brief, route, then the children one by one. Mom waits for your go on the route and again after the plan |
| `/family:mom auto <task>` | the same with one go for the whole route. A fresh decider answers the planner's questions, except the critical ones |
| `/family:mom learn <task>` | for a learner: every open choice is your question (Why, Benefit, Cost), the roles explain theirs, and a journal keeps it all for 14 days |
| `/family:mom debug <task>` | the full trace, whole transcripts included. `debug auto <task>` works too. Debug stays on for the project until you turn it off |
| `/family:mom debug off` | turns debug off |

To choose the route yourself, name a [mode](#modes-only-the-children-a-task-needs) in the task, for example "review this branch, mode `review-fix`".

Once started, Mom stays on: each next message is about her task. She waits for your go on the route and again after the plan, and switches off when you say stop or run another command.

### Manage tasks

| Command | What it does |
|---|---|
| `/family:mom tasks` (or `status`) | every task with its id, state, next role and title |
| `/family:mom stop [<task-id>]` | pauses the task and switches Mom off. Saying "stop" works too |
| `/family:mom resume [<task-id>]` | brings Mom back to a task, also from a new session; a question nobody answered yet comes first |
| `/family:mom done <task-id>` | deletes a finished task's folder after your yes. Role memory and traces stay |

### Look into a run, improve the family

| Command | What it does |
|---|---|
| `/family:mom trace [<task-id>]` | what a run cost: tokens per role, the largest tool results, the failures |
| `/family:mom journal [<task-id>]` | a learn task's questions, answers and choices, to trace a bug to the answer it came from |
| `/family:mom inbox` | the family's own failures, collected for the improver |
| `/family:mom improve` | the improver proposes one fix from them and the traces. The owner's family builds it as a pull request; anyone else gets an issue draft for the owner |
| `/family:mom selftest` | checks that every child can write its own files and nothing else |
| `/family:mom update` | is a newer family released? Installs it on your yes |

### Ask Mom in your own words

These have no slash command. Mom runs them with the `family` CLI behind her when you ask:

| Ask for | What Mom runs |
|---|---|
| the cost of every task on this machine | `family trace --all` |
| the whole story of a debug run | `family trace <task-id> --full` |
| a bigger limit for the transcript copies | `family trace --limit <MB>` |
| whether the family is due for an improvement | `family improve due` |
| closing inbox notes | `family inbox close <note-id>…` |
| writing down a failure of the family | `family note "<text>" [<task-id>]` |
| changing what a running task is about (another default, another wording), before or after the code: just say it | `family change <task-id> "<your words>"` |
| a change that takes back an earlier decision, or comes together with your go for the plan | `family change <task-id> "<your words>" --replaces D3 --keeps none --go` (or `--keeps "<what of D3 still holds>"`) |
| a big plan whose cut into parts was rejected three times: give all of it to one coder | `family resume <task-id> --solo` |
| going on with what the tester or the reviewer still fails, right after its report or after two fix rounds | `family resume <task-id> --accept "<why>"` |

The rest of the CLI (`init`, `new`, `route`, `brief`, `report`) is Mom's own bookkeeping. Its full usage is at the top of [`plugins/family/bin/family`](plugins/family/bin/family).

### Install, update, remove

In a terminal:

| Command | What it does |
|---|---|
| `claude plugin marketplace add MagisterUnivers/Multi-agent-Family` | adds the marketplace, once |
| `claude plugin install family@multi-agent-family --scope user` | installs the family |
| `claude plugin marketplace update multi-agent-family` | update, step 1: what is released |
| `claude plugin update family@multi-agent-family` | update, step 2: the plugin |
| `claude plugin disable family@multi-agent-family` | switches it off without removing it (`enable` brings it back) |
| `claude plugin uninstall family@multi-agent-family` | removes it |

In a session: `/reload-plugins` loads what you installed or updated, and `/plugin` → **Marketplaces** turns auto-update on ([Stay up to date](#stay-up-to-date)).

### Work on the family itself

From a clone of this repository; the last two are the owner's:

| Command | What it does |
|---|---|
| `scripts/check.sh` | every check and unit test; before each commit |
| `claude --plugin-dir plugins/family` | one session with the clone's plugin instead of the installed one |
| `scripts/sign-release.sh` | signs the plugin; the last commit before a merge into `main` |
| `scripts/issue-permission.sh --grantee "<name>" --github <login> --machine <id> --scope use --expires <date> [--email <address>] [--notes "<text>"]` | issues a permission ID; email and notes go only into your private registry |

## Install

You need Claude Code, `python3` (3.9 or newer), `git` and `ssh-keygen` (it checks the signatures). The designer also needs the Claude in Chrome extension, signed in to Figma; the tester uses the extension to look at your page when you run it on localhost.

```bash
claude plugin marketplace add MagisterUnivers/Multi-agent-Family
claude plugin install family@multi-agent-family --scope user
```

Put the two files of your permission ID (`permission.txt`, `permission.txt.sig`) into `~/.claude/family/`. A permission works only on the machines it was issued for: when you ask, send your machine ID. `/family:mom` prints it in its "blocked" message. Then run `/reload-plugins` in an open session, or start a new one. Without a valid permission ID, or on a modified copy, the family refuses to start.

## Stay up to date

Each time you start Mom she compares your copy with the released one. When yours is old she shows you a short message with the update commands and asks: update now, or go on. She never updates by herself or in the middle of a task.

Claude Code can also update the plugin on its own. For a marketplace like this one that is **off by default**, so turn it on once: run `/plugin`, open the **Marketplaces** tab, choose `multi-agent-family` and turn auto-update on.

| To | Run |
|---|---|
| check for a new version, and install it on your yes | `/family:mom update` |
| update by hand, in a terminal: first the marketplace | `claude plugin marketplace update multi-agent-family` |
| then the plugin | `claude plugin update family@multi-agent-family` |
| load the new version into an open session | `/reload-plugins` |
| see what changed | [CHANGELOG.md](CHANGELOG.md) |

If you installed from a clone, update it with `git pull` in the clone's folder, then `/reload-plugins`.

**What is sent.** To compare, the permission gate downloads three public files of this repository from GitHub: the signed list of file hashes, its signature and the list of revoked permissions. The request says nothing about you, your machine or your project. Without a network Mom says the version was not checked and works as usual.

## Project layout

```
.claude-plugin/marketplace.json     the repo as marketplace "multi-agent-family"
plugins/family/                     the plugin that gets installed
  agents/<role>.md                  the children
  skills/mom/SKILL.md               Mom: the judgement (task, route, briefs, reports)
  skills/mom/templates/             files the CLI copies into .family/
  bin/family                        the CLI behind Mom: folders, task state, report checks
  lib/                              roles and their paths, the inbox, the trace
  hooks/                            the spawn gate, the write guard, the tracer's hook
  security/                         permission gate, signers, revocations, INTEGRITY
scripts/check.sh                    validation; runs the unit tests in scripts/test_*.py
docs/modules/                       one spec per module
```

## Documentation

| Document | What it covers |
|---|---|
| [ROADMAP.md](ROADMAP.md) | principles, the file contract, every module and when it counts as done |
| [CHANGELOG.md](CHANGELOG.md) | what each release changed |
| [docs/modules/](docs/modules/) | one spec per module: goal, decisions with their reasons, files, done-when, out of scope |
| [Permission gate](docs/modules/00b-permission-gate.md) | how permission IDs, machine binding and the integrity manifest work |
| [Mom](docs/modules/01-mom.md) · [Planner](docs/modules/02-planner.md) · [Coder](docs/modules/03-coder.md) · [Tester](docs/modules/04-tester.md) · [Reviewer](docs/modules/05-reviewer.md) · [Improver](docs/modules/05b-improver.md) · [Designer](docs/modules/06-designer.md) | the roles |
| [Pipeline](docs/modules/07-pipeline.md) · [Release](docs/modules/08-release.md) · [Styleguide](docs/modules/09-styleguide.md) · [Modes](docs/modules/10-modes.md) · [Trace](docs/modules/11-trace.md) · [Tracer](docs/modules/12-tracer.md) · [Models](docs/modules/13-models.md) · [Recovery](docs/modules/14-recovery.md) · [Planner context](docs/modules/15-planner-context.md) · [Acceptance](docs/modules/16-acceptance.md) · [Flow audit](docs/modules/17-flow-audit.md) · [Seniors](docs/modules/18-seniors.md) · [Critics](docs/modules/19-critics.md) · [Auto planner](docs/modules/20-auto-planner.md) · [Part worktrees](docs/modules/21-part-worktrees.md) · [Improver forgets](docs/modules/22-improver-forgets.md) · [Learn mode](docs/modules/23-learn-mode.md) · [Tester zones](docs/modules/24-tester-zones.md) · [Version check](docs/modules/28-version-check.md) · [Accountability](docs/modules/29-accountability.md) · [Secret guard](docs/modules/30-secret-guard.md) · [Values](docs/modules/31-values.md) · [Steady tester](docs/modules/32-steady-tester.md) · [Clear rules](docs/modules/33-clear-rules.md) · [Changing your mind](docs/modules/34-changing-your-mind.md) · [Proof, not wording](docs/modules/35-proof-not-wording.md) · [Nothing leaks, nothing slips](docs/modules/36-lab-9-fixes.md) · [The proof counts](docs/modules/37-lab-10-fixes.md) · [Nothing open, nothing shared](docs/modules/38-lab-11-fixes.md) · [A value, not its spelling](docs/modules/39-lab-12-fixes.md) · [A right report is taken](docs/modules/40-lab-13-fixes.md) | the features around them |
| [Leak response](docs/runbooks/leak-response.md) | the owner's steps when a permission or a copy leaks |
| [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) | how to propose a change, how to report a vulnerability |

## Develop

Clone the repo and install from the clone, so edits load from your folder (this needs the owner's permission like any other use):

```bash
claude plugin marketplace add /path/to/multi-agent-family
claude plugin install family@multi-agent-family --scope user
```

After an edit: `scripts/check.sh`, then `/reload-plugins`, then `/family:mom selftest`. One module is one branch and one pull request, with its spec written first. See [CLAUDE.md](CLAUDE.md) for the rules of the repo.

## License

Proprietary, all rights reserved. Copyright (c) 2026 Andrii Shaposhnikov.
No one may use, install, copy, modify or distribute this project, in whole or in part, without his written permission and a personal permission ID.
To ask, email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). Full terms: [LICENSE](LICENSE).
