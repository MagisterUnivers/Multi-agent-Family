# Multi-agent Family — module roadmap

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

The family: **Mom** (orchestrator) → Planner → Designer → Coder → Tester → Reviewer, and the **Improver**, who turns the family's own failures into improvements of the family.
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
9. **The family improves itself only through pull requests.** The Improver proposes, Mom approves, the human allows the work, the family builds it on a branch, and the owner reviews, signs and merges. Nothing changes the installed family by itself.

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
    changes.md        ← Coder: what changed, where, deviations from the plan
    test-report.md    ← Tester: commands, results, visual comparison
    proposal.md, inbox.md ← Improver (improvement tasks only): the open inbox notes and the proposal
    review.md         ← Reviewer: file:line findings + verdict approve | changes
    status.json       ← Mom: current stage, round, who is next, permission ID
    <role>/           ← each child's drafts for this task
```

## Modules (built one at a time)

| # | Module | Deliverable | Done when |
|---|---|---|---|
| 0 ✓ | **Repo skeleton** | the repo as a plugin marketplace, plugin `family` with stub agents and a stub `/family:mom`, `.family/` templates, `scripts/check.sh`, `CLAUDE.md` | the plugin installs with two commands and `/family:mom selftest` reaches every child |
| 0b ✓ | **Permission gate** | proprietary license, signed machine-bound permission IDs, signed integrity manifest, gate in Mom and a hook on every `family:*` spawn | the family refuses to start without a valid permission or on a modified copy |
| 1 ✓ | **Mom v0** | `/family:mom` + the `family` CLI: role folders, task folders, routes, fix loops, write guard, session token in every report | a dummy run in a real session goes brief → route → children → clean-up, and children cannot write outside their paths |
| 2 ✓ | **Planner** | agent: detects the stack (`stack.md`), writes `plan.md`, read-only | a plan for a real task needs no manual rewrite |
| 3 ✓ | **Coder** | agent with write access, optionally in a worktree; writes `changes.md`. Mom starts the **family inbox**: every rejected report, fix-loop limit, guard denial and stop with a reason becomes a note there | Mom → Planner → Coder finish a small task end to end; the inbox holds a note for each failure of the run |
| 4 ✓ | **Tester** | agent: lint, type-check, tests, run in the browser; writes `test-report.md` | catches a deliberately planted bug |
| 5 ✓ | **Reviewer** | based on `fresh-code-reviewer` + plan review; verdict in `review.md` | the Reviewer → Coder fix loop works and stops |
| 5b ✓ | **Improver** | agent that reads the family inbox and role incidents, finds what in the family caused them and proposes changes; Mom approves, asks the human, then runs planner → coder → tester → reviewer on the family repo in a worktree and opens a PR | a failure seen in a real run becomes a PR that fixes its cause, and the owner merges it after review |
| 6 ✓ | **Designer** | agent using Claude in Chrome on Figma Dev Mode: `design.md`, `tokens.json` (Figma links for the Tester instead of saved screenshots) | the Coder builds a screen 1:1 with no hardcoded value where a token exists |
| 7 ✓ | **Strict pipeline** | `/family:mom auto <task>`: the same roles and output checks, one go for the whole route (a Workflow script was weighed and dropped, see the module spec) | one command runs the whole path |
| 8 ✓ | **Hooks, CI and release** | guarding writes made through Bash, CI on GitHub, pinned versions | a release installs on another machine and CI guards `main` |

**v0 (2026-12-14):** every module is built and unit-tested; the live checks run on real tasks ([the list](docs/modules/08-release.md#live-checks-on-real-data)).

This order gives a working Mom → Planner → Coder loop soonest. The Improver comes right after the Reviewer: it needs a coder, a tester and a reviewer that really work, and the inbox has been collecting since module 3.
The Designer can move earlier if it is needed sooner.

## Improver in detail (module 5b)

The family learns twice: **project lessons** stay in the project's role memory (`.family/roles/<role>/`), **family lessons** go to the Improver.

**Where failures come from**
- The CLI already records every rejected report, every stop at the fix-loop limit and every `needs-human` in `status.json`.
- The write guard records denials: a child that tried to write outside its paths was briefed badly or misread its brief.
- Mom notes what the human said when they stopped a run or rewrote a plan.
- `family note` puts all of this into the **family inbox**, `~/.claude/family/inbox/`, outside every project and outside git. Children cannot write there; Mom and the CLI do.

**The loop**
1. **Notice.** Mom sees a family-level failure during a run, or the human runs `/family:mom improve`.
2. **Propose.** The Improver reads the inbox, the role incidents it may see and the family's own code, groups repeated failures, and writes a proposal: the failure with evidence, its cause in the family (a prompt, a template, the CLI, a check), the change, and how a test will show it fixed.
3. **Approve.** Mom checks the proposal: it fixes a real, repeated cause; it stays within the module specs; it touches no protected file.
4. **Ask.** Mom asks the human for permission. Nothing runs without a yes.
5. **Build, in parallel.** The improvement runs as its own task on the family repo, in a git worktree on a branch `improve/<slug>`, beside the task the human is working on: planner → coder → tester (`scripts/check.sh`) → reviewer. It runs in its own session, because the write guard takes the project from the session's folder.
6. **PR.** Mom opens a ready pull request, linked to the inbox notes it closes. The owner reviews it, runs `scripts/sign-release.sh` and merges. The inbox notes are then marked done.

**Boundaries**
- The Improver never touches the license, the permission gate, the signers, the revocation list, `INTEGRITY*`, the write guard or the ownership checks in `check.sh`. A proposal that needs one goes to the owner as an issue, not a branch.
- No auto-merge and no signing: only the owner signs, through ssh-agent.
- Owner only: an improvement modifies the family, which the license forbids to grantees. On a grantee's machine `/family:mom improve` only drafts an issue for the owner, and the grantee decides whether to send it.
- One improvement at a time, at most one per day unless the human asks for more: the family's cost is tokens.

**To decide in the module 5b spec**
- How many repeats make a failure worth a proposal (one is a bug, three are a pattern).
- Whether Mom can start the improvement session herself (a background session on the family repo) or prints the command for the human to run.
- What a grantee's issue draft may contain: never code or paths from their projects, only the family-level failure.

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
