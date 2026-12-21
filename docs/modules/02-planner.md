# Module 2 — Planner

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built; the real-project check is the owner's** · Branch: `module/02-planner`

## Goal

The planner is the first real child. For a task it:
1. knows the project's stack, from `.family/stack.md`, which it writes once and refreshes only when the project's manifests change;
2. writes `plan.md`: what is asked, what we do not do, which ways there are to do it, which one it picks and why, then the steps, files, risks and how each criterion of done gets checked.

Everything after it (coder, tester, reviewer) works from that plan, so a plan that needs a manual rewrite costs the whole run.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | `plan.md` follows a fixed order: **Requirements → Out of scope → Options → Decision → Steps → Files → Risks → Checks** | the owner's structure: scope is declared up front, the choice is made in the open before any step |
| D2 | **Options are compared on performance, readability and maintainability**, plus fit with the stack and the style policy; the planner picks one and says why the others lost | the choice is the planner's job, and a reviewer can check the reasoning, not only the result |
| D3 | A trivial task may have **one option**, with one line on why there is no real alternative | forcing fake alternatives wastes tokens and hides the real decision |
| D4 | Every step names its files and the **requirement IDs it covers** (R1, R2…); **Checks** maps each requirement to a step and to how the tester proves it | the tester and the reviewer check against requirements, not against impressions |
| D5 | `stack.md` carries a **fingerprint**: a hash of the project's manifest files (package.json, lock files, tsconfig, framework, Tailwind and PostCSS configs). The CLI tells the planner whether it is current; only a stale or missing one is rewritten | the stack is detected once per project, not once per task |
| D6 | `stack.md` records the **exact commands** (install, dev, lint, type-check, test, build) | the tester (module 4) runs them as written, with no guessing |
| D7 | `stack.md` ends with the **style policy**: follow the project's own styling; where it leaves a choice, Tailwind utilities and plain CSS first, a TypeScript theme object only as a last resort | the owner's preference, stated once for the coder |
| D8 | The planner has **no Bash**: Read, Grep, Glob, Write, Edit | it plans from the files; the write guard already keeps its writes in its own paths |
| D9 | The CLI **checks the plan's shape** when the planner reports `done`: every section present, at least one option, a decision, at least one step and one requirement; `stack.md` present with the current fingerprint | a broken plan is caught before the coder spends tokens on it |
| D10 | An unclear brief makes the planner return **`needs-human`** with concrete questions, instead of guessing (module 15 D9 lifted the limit of three: every question, in `planner/questions.md`) | Mom asks the human, then `resume` runs the planner again |
| D11 | The planner keeps **project facts that the code does not show** in its memory (e.g. "deploys from `release/*`, not `main`") | a lesson the next task needs, not a log |
| D12 | Children **return** their report and **Mom saves it** to `<role>/report.md` before `family report` | Claude Code refuses report files written by subagents (found in module 1's dry run) |
| D13 | After the planner, **the run waits for the human's go**: `family report` puts the task in `waiting-human` with "show the Decision and Out of scope", unless the route ends with the planner | the owner approves the decision before the coder spends tokens on it |
| D14 | **Mom stays on until the human stops her.** `stop` (or another slash command) runs `family stop`, which pauses the task (`paused`, remembering the state it had); `family resume` restores that state; `family tasks` lists ids, states and titles | the human can leave a task and come back to it, also from a new session, without losing where it was |

## `plan.md`

```
# Plan: <title>

## Requirements
- R1 <one checkable requirement, from the brief's definition of done>
- R2 …

## Out of scope
- <what this task does not do, said before anything else is planned>

## Options
### A. <name>
<how, in two or three lines>
- Performance: …
- Readability: …
- Maintainability: …
- Fit with the stack and the style policy: …
### B. <name>
…

## Decision
<the option, why it wins, why the others lose>

## Steps
1. <what> — files: `path`, `path` — covers R1
   Done when: <what is true after this step>
2. …

## Files
| File | Change | Step |
|---|---|---|

## Risks
- <risk> → <how the plan limits it>

## Checks
| Requirement | Step | How the tester proves it |
|---|---|---|
```

## `stack.md`

```
# Stack

fingerprint: <the value the brief gives>
detected: YYYY-MM-DD

## Runtime and package manager
## Framework
## Language
## Styling
## UI building blocks
## Commands
| Purpose | Command |
|---|---|
| install | |
| dev | |
| lint | |
| type-check | |
| test | |
| build | |
## Conventions
## Style policy
```

A missing tool is written as `none` (for example `test | none`), never guessed. Only the root of the project is read in this module; monorepo packages are named under Conventions.

## The fingerprint

`family brief` for the planner hashes, in this order, the files of this list that exist at the project root: `package.json`, `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `bun.lock`, `bun.lockb`, `pnpm-workspace.yaml`, `tsconfig.json`, and the `next`, `nuxt`, `vite`, `astro`, `svelte`, `tailwind` and `postcss` configs (`*.config.js|mjs|cjs|ts|mts`). The brief then says either "stack.md is current: read it, do not rewrite it" or "stack.md is missing or stale: detect the stack and write it with `fingerprint: <value>`". `family report` checks the same value.

## Files this module adds or changes

```
plugins/family/
  agents/planner.md                     the real planner
  lib/roles.py                          + required sections, stack manifests
  bin/family                            + fingerprint in the planner's brief; plan and stack checks in report; the go after the plan; stop, tasks
  skills/mom/templates/plan.md          the structure above
  skills/mom/templates/stack.md         the structure above
  skills/mom/templates/child-brief.md   + a role-specific section; the report is returned, not written
  skills/mom/SKILL.md                   session started through Bash (the `!` line never ran); Mom saves each report; stays on until stop; tasks, stop
  agents/{designer,coder,tester,reviewer}.md   dummies return their report instead of writing it
  security/INTEGRITY*                   re-signed as the last commit
scripts/test_family_cli.py              + planner brief and report checks
docs/modules/01-mom.md                  live results of module 1
docs/modules/02-planner.md              this file
```

## Done when

**Unit tests (run by `check.sh`):**
- [x] the planner's brief says current or stale correctly: no stack, a matching fingerprint, a changed `package.json`, no manifests at all
- [x] `report` rejects a plan without a section, without an option, without a decision, without steps or requirements, and a `stack.md` with a wrong fingerprint; it accepts a complete plan
- [x] `needs-human` from the planner waits for the human; `resume` briefs the planner again
- [x] the run waits for a go after the plan (not on a plan-only route); `stop` pauses from any open state and `resume` restores it, the question after the plan included; `tasks` lists ids and titles

**Live:**
- [x] in this repo (2026-12-14): Mom → planner on a real task (a `family doctor` command). The plan passed every check: 4 requirements, 5 out-of-scope items, 3 options weighed on all four criteria, a decision that says why B and C lose, 4 steps with files and `Done when`, risks, and a check per requirement. `stack.md` was written with `fingerprint: none`; the next task's brief called it current
- [ ] in a real front-end project (portfolio-production: Next.js, pnpm), from a session opened there: `stack.md` names the right tools and commands, and the owner accepts the plan without rewriting it

**Release:**
- [ ] `scripts/sign-release.sh` as the last commit; `check.sh` passes

## Found while building

- **The planner reads deeply.** The live plan took 34 tool calls, ~91k tokens and ~3.5 minutes. The steps are detailed enough for the coder to follow without rereading the code (exact check names, fakes for tests, a hand check for each requirement).
- **It kept to the brief.** What the brief left open (how users reach the command) went to "Out of scope, for the human", not into the plan.
- **The `doctor` task stays as the first real task for the coder** (module 3).

## Out of scope

- Running commands to detect the stack (the planner has no Bash; the tester runs the commands in module 4)
- Monorepo packages beyond naming them

## Risks

- **Mom must run in a session opened in the target project.** The write guard takes the project from the session's folder; a planner started from another folder cannot write the target's `.family/`. Mom says so when `family init` runs outside a git repo she did not expect.
- **Plans grow long.** Options are two or three lines each, and the report stays under 150 words; the coder reads the plan, Mom does not.

## Answered by the owner

1. **Mom stops after the plan** and waits for a go before the coder (D13).
2. **Mom stays on until told to stop** (D14): every next message is about her task; "stop" (or any other slash command) pauses the task and switches her off; `/family:mom resume <id>` brings her back and `/family:mom tasks` lists the ids.
