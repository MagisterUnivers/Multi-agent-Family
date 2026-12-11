# Multi-agent Family — module roadmap

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

The family: **Mom** (orchestrator) → Planner → Designer → Coder → Tester → Reviewer.
Built only on Claude Code: subagents, skills, workflows, hooks and Claude in Chrome, shipped as one plugin (`family`). No Cursor, no paid MCP servers.
There is no Architect yet; the Coder covers that role.

## Principles (from Anthropic's and the community's practice)

1. **Mom is the main session, not an agent.** She is the one who talks to the human and holds the whole picture. Subagents could spawn subagents of their own, but children get `disallowedTools: Agent`, so every exchange goes through Mom. Children never talk to each other.
2. **Children communicate only through files.** A child sees nothing but its own brief. Whatever the next child needs lives in the task folder `.family/tasks/<task-id>/`.
3. **A child's brief = goal + output format + tools + boundaries** ("that is not your job, that is the Tester's"). At Anthropic, short and vague briefs were the main cause of subagent failures.
4. **One role, one responsibility, its own tool set.** The Reviewer and the Designer never edit code. Claude Code enforces the permissions; the prompt does not.
5. **One writes, a fresh one checks.** The Reviewer does not know why the code was written (like the existing `fresh-code-reviewer`).
6. **Fewer agents is better.** A multi-agent setup spends about 15× the tokens of a plain chat. Mom calls only the children a task needs: a small fix needs just the Coder and the Tester.
7. **Bounded fix rounds:** at most 2 returns to the Coder, then Mom asks the human.
8. **The project decides, the family adapts.** The stack is read from the project's code, not chosen by the agent's taste.

## Contract: family files

Mom creates these files in the target project from the templates in `plugins/family/skills/mom/templates/`.

```
.family/
  stack.md            ← Planner: the project's stack (cached per repo, refreshed when package.json changes)
  roles/<role>/       ← each role's long-lived memory: MEMORY.md index, incidents/, notes/
  tasks/<task-id>/    ← one task, deleted when it is done
    brief.md          ← Mom: the task in the user's words, definition of done, permission line
    plan.md           ← Planner: steps, files touched, risks, what we do NOT do
    design/
      design.md       ← Designer: screens → components, states, spacing, assets
      tokens.json     ← Designer: tokens in W3C DTCG format ($value/$type)
      screens/*.png   ← Designer: reference screenshots from Figma (for the Tester)
    changes.md        ← Coder: what changed, where, deviations from the plan
    test-report.md    ← Tester: commands, results, visual comparison
    review.md         ← Reviewer: file:line findings + verdict approve | changes
    status.json       ← Mom: current stage, round, who is next, permission ID
    <role>/           ← each child's drafts for this task
```

## Modules (built one at a time)

| # | Module | Deliverable | Done when |
|---|---|---|---|
| 0 ✓ | **Repo skeleton** | the repo as a plugin marketplace, plugin `family` with stub agents and a stub `/family:mom`, `.family/` templates, `scripts/check.sh`, `CLAUDE.md` | the plugin installs with two commands and `/family:mom selftest` reaches every child |
| 0b ✓ | **Permission gate** | proprietary license, signed machine-bound permission IDs, signed integrity manifest, gate in Mom and a hook on every `family:*` spawn | the family refuses to start without a valid permission or on a modified copy |
| 1 | **Mom v0** | `/family:mom` + the `family` CLI: role folders, task folders, routes, fix loops, write guard, session token in every report | a dummy run in a real session goes brief → route → children → clean-up, and children cannot write outside their paths |
| 2 | **Planner** | agent: detects the stack (`stack.md`), writes `plan.md`, read-only | a plan for a real task needs no manual rewrite |
| 3 | **Coder** | agent with write access, optionally in a worktree; writes `changes.md` | Mom → Planner → Coder finish a small task end to end |
| 4 | **Tester** | agent: lint, type-check, tests, run in the browser; writes `test-report.md` | catches a deliberately planted bug |
| 5 | **Reviewer** | based on `fresh-code-reviewer` + plan review; verdict in `review.md` | the Reviewer → Coder fix loop works and stops |
| 6 | **Designer** | agent using Claude in Chrome on Figma Dev Mode: `design.md`, `tokens.json`, screenshots | the Coder builds a screen 1:1 with no hardcoded value where a token exists |
| 7 | **Strict pipeline** | workflow script with the same roles and output schemas | one command runs the whole path |
| 8 | **Hooks, CI and release** | guarding writes made through Bash, CI on GitHub, pinned versions | a release installs on another machine and CI guards `main` |

This order gives a working Mom → Planner → Coder loop soonest.
The Designer can move earlier if it is needed sooner.

## Stack and styles

**Stack detection** (Planner, once per repo → `.family/stack.md`):
- framework and bundler: dependencies in `package.json` (react, vue, svelte, next, vite…);
- Tailwind and its version: v4 — `@import "tailwindcss"` and `@theme` in CSS; v3 — `tailwind.config.*`;
- how styles are written: Tailwind, plain CSS, CSS Modules, SCSS, CSS-in-JS;
- where tokens already live: `@theme`, `:root` CSS variables, a TS theme;
- existing UI components (`components/ui` and similar) for the Coder to reuse.

**Style rules for the Coder** (in order of preference):
1. Tailwind utilities.
2. Tokens as CSS variables: via `@theme` in Tailwind v4, via `:root` without Tailwind.
3. Plain CSS for what Tailwind cannot express.
4. A TS theme only if the project is already built that way.

The Coder never adds Tailwind to a project that does not use it without asking the human.

## Designer in detail (Claude in Chrome + Figma Dev Mode)

We do not use the Figma MCP server: it is paid and rate-limited. The Designer reads Figma in your Chrome through the Claude in Chrome extension, so the only cost is Claude's tokens.

- **Input:** a link to a frame or layer with a `node-id`. Opened in Dev Mode, it selects that layer.
- **How it reads:** the Figma canvas is drawn on a `<canvas>` and cannot be read as text. The Dev Mode Inspect panel is ordinary HTML, though: sizes, spacing, colors, fonts, variable names and the CSS snippet read as text (`get_page_text`, `read_page`, `find`). Layers are selected through `node-id` links or the layers panel.
- **Screenshots** cost many tokens: only as a reference for the Tester, or when the text is not enough (`zoom` into the area).
- **Output:** `design.md` (component tree, states, spacing, assets), `tokens.json` (Figma variable names → values) and a mapping onto the project's tokens from `stack.md`.
- **Boundaries:** read-only. It changes nothing in Figma, never signs in (the Figma session is yours) and downloads no files without your yes.
- **One Chrome for everyone:** the Designer works alone, with no browser agents in parallel.

To verify in module 6:
- whether a subagent can use the Claude in Chrome tools (if not, Mom does the Designer's job through a skill);
- whether a `node-id` link opens Dev Mode on the right layer directly;
- how to get icons and images (SVG from the panel, or an export with your confirmation).
