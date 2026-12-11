# Module 0 — Repo skeleton

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built; `/family:mom` itself still to be run in the app** · Branch: `module/00-skeleton`

## Goal

Make the repo installable and testable on any machine before any role has real behaviour.
After this module, every later module only fills in files that already exist and load.

## What changed since the roadmap

Two facts from the current Claude Code docs change the plan:

1. **Subagents can spawn subagents** (up to three levels below the main session).
   The roadmap said they cannot. Mom stays the main session for a different reason: she is the one who talks to the human and holds the whole picture.
   Children get `disallowedTools: Agent`, so every hand-off still goes through Mom and costs stay predictable.
2. **A plugin can ship everything we need**: agents, skills, workflow scripts (module 7) and hooks (module 8).
   So we package as a plugin from day one instead of an `install.sh` that symlinks files into `~/.claude`.
   The repo is its own marketplace, so installing needs no extra hosting.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | Ship as a **Claude Code plugin** named `family`, from a repo that is its own marketplace (`multi-agent-family`) | one-command install anywhere; agents, skills, workflows and hooks in one package |
| D2 | Plugin lives in `plugins/family/`, not at the repo root | docs, roadmap and dev scripts stay out of the installed plugin; a root plugin (`"source": "./"`) is not confirmed by the docs |
| D3 | Names: agents `family:planner`, `family:coder`, `family:tester`, `family:reviewer`, `family:designer`; skill `/family:mom` | plugin namespacing is automatic; `family:` reads well |
| D4 | Children get `disallowedTools: Agent` | one hub (Mom), no hidden chains of agents, predictable token cost |
| D5 | Task-file templates live in `plugins/family/skills/mom/templates/`, read through `${CLAUDE_SKILL_DIR}` | Mom is the one who creates `.family/<task-id>/`; templates travel with the plugin |
| D6 | Agent files never use `hooks`, `mcpServers` or `permissionMode` | the docs say plugin agents ignore these three fields; hooks go to `hooks/hooks.json` (module 8) |
| D7 | No `version` in `plugin.json` while we iterate | a git-sourced plugin then updates on every commit; we pin versions once it is stable |
| D8 | Stubs use `model: inherit`; models per role are chosen in each role's module | picking models now would be a guess |

## Layout

```
.claude-plugin/
  marketplace.json          ← repo = marketplace "multi-agent-family"
plugins/family/
  .claude-plugin/plugin.json
  agents/
    planner.md  coder.md  tester.md  reviewer.md  designer.md   ← stubs
  skills/mom/
    SKILL.md                ← stub: says which module will implement it
    templates/
      brief.md  plan.md  design.md  tokens.json  changes.md
      test-report.md  review.md  status.json  stack.md
scripts/
  check.sh                  ← validates the plugin and the marketplace
docs/modules/00-skeleton.md ← this file
CLAUDE.md                   ← how to work on this repo
README.md                   ← what it is, install, dev loop
ROADMAP.md                  ← updated: nesting fact, plugin instead of install.sh
```

## Stub contents

Each agent stub has real frontmatter and a placeholder body:

```markdown
---
name: planner
description: (stub, module 2) Plans a task: detects the stack, writes plan.md. Read-only.
tools: Read, Grep, Glob
disallowedTools: Agent
model: inherit
---
Not implemented yet. Return "planner: not implemented (module 2)" and stop.
```

Tools in the stubs are the intended read/write split, so permissions are visible from the start:
- read-only: Planner, Reviewer, Designer (Designer also gets the Claude in Chrome tools in module 6);
- writes code: Coder;
- runs commands: Tester (`Bash` + read tools, no `Edit`/`Write`).

Templates are short skeletons with headings only; each role's module fills in its own template.

## Install and dev loop

**This machine (live editing):**
```bash
claude plugin marketplace add ~/Documents/repos_local/multi-agent-family
claude plugin install family@multi-agent-family --scope user
```
A local-path marketplace loads the plugin from the source folder: edits apply on `/reload-plugins` or in a new session.

**Any other machine:**
```bash
claude plugin marketplace add MagisterUnivers/Multi-agent-Family
claude plugin install family@multi-agent-family --scope user
```

**One-off try without installing:** `claude --plugin-dir plugins/family`.

## Done when

- [x] `scripts/check.sh` passes: `claude plugin validate` on the plugin and the marketplace, every agent has `name`/`description`/`disallowedTools: Agent`, every JSON file parses (also checked on a deliberately broken copy: it reports each problem and exits 1)
- [x] on this machine the two install commands work; `claude plugin list` shows `family@multi-agent-family` read from this folder
- [x] after `/reload-plugins` the five `family:*` agents load in a running session
- [ ] `/family:mom` runs and answers with its stub message
- [x] all five children return their stub line when the main session spawns them by namespaced name (`family:planner`…), which is what `/family:mom selftest` does
- [ ] `/family:mom selftest` run end to end from the skill
- [x] ROADMAP fixed: nesting fact, plugin instead of `install.sh`, module 8 becomes "hooks, CI and release"

## Out of scope

- Any real role behaviour (modules 1–6)
- CI on GitHub (module 8)
- How `.family/` is kept out of the target project's git (module 1, Mom)
- Personal git setup for this repo on a new machine (see `CLAUDE.md`, not part of the plugin)

## Found while building

- **The selftest needs an app session.** A plugin installed mid-session is not visible to that session's Agent tool until `/reload-plugins`, and the standalone `claude` CLI on this machine has its own login, which has expired.
- **Open for module 1: how read-only children save their file.** Planner, Reviewer and Designer have no `Write`, so they cannot write `plan.md` or `review.md` themselves. Either they return the text and Mom writes the file (permissions stay enforced by Claude Code), or they get `Write` limited to `.family/` by a hook (module 8).

## Risks to check while building

- **Plugin agent by name from a skill** (`family:planner`): not shown in the docs; the last "done when" item tests it.
- **Claude in Chrome inside a plugin subagent**: not testable until module 6; if it fails, Mom does the Designer's job through a skill.
- **`claude` is not on `PATH`** on this machine; `check.sh` falls back to the CLI that the Claude desktop app ships.
