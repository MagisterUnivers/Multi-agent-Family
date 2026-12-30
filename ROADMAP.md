# Multi-agent Family — module roadmap

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

The family: **Mom** (orchestrator) → Planner → Designer → Coder → Tester → Reviewer, and the **Improver**, who turns the family's own failures into improvements of the family.
Built only on Claude Code: subagents, skills, hooks and Claude in Chrome, shipped as one plugin (`family`). No Cursor, no paid MCP servers.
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
    test-report.md    ← Tester: commands, a result per requirement, browser steps, failures, verdict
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
| 3 ✓ | **Coder** | agent with write access in the working copy (the human commits); writes `changes.md`. Mom starts the **family inbox**: every rejected report, fix-loop limit, guard denial and stop with a reason becomes a note there | Mom → Planner → Coder finish a small task end to end; the inbox holds a note for each failure of the run |
| 4 ✓ | **Tester** | agent: lint, type-check, tests and build, a result per requirement, browser steps for the human; writes `test-report.md` | catches a deliberately planted bug |
| 5 ✓ | **Reviewer** | based on `fresh-code-reviewer`, checked against the plan's requirements and scope; verdict in `review.md` | the Reviewer → Coder fix loop works and stops |
| 5b ✓ | **Improver** | agent that reads the family inbox, finds what in the family caused the failures and proposes one change; Mom approves, asks the human, then runs planner → coder → tester → reviewer on the family repo in a worktree and opens a PR | a failure seen in a real run becomes a PR that fixes its cause, and the owner merges it after review |
| 6 ✓ | **Designer** | agent using Claude in Chrome on Figma Dev Mode, read-only: `design.md`, `tokens.json` (Figma links for the Tester instead of saved screenshots) | the Coder builds a screen 1:1 with no hardcoded value where a token exists |
| 7 ✓ | **Strict pipeline** | `/family:mom auto <task>`: the same roles and output checks, one go for the whole route (a Workflow script was weighed and dropped, see the module spec) | one command runs the whole path |
| 8 ✓ | **CI and the v0 release** | CI on GitHub that verifies the owner's signature, pinned versions, changelog (the Bash guard came in module 3) | a release installs on another machine and CI guards `main` |
| 9 ✓ | **Styleguide** | a personal styleguide outside every repo: the coder writes by it, the reviewer cites its rule IDs, the tester runs its greps; uncited rules become candidates | the reviewer's rule findings name a rule the coder can look up, and new rules collect in `candidates.md` |
| 10 ✓ | **Modes** | named sets of children (`fix`, `review-fix`, `investigate`, `review-improve`, …) so a task runs only the roles it needs; Mom approves a small family improvement herself, the human a big one | a review-and-fix and an investigation run without the whole path |
| 11 ✓ | **Trace** | a debug mode per project: every family command, child, tool call and the tokens of each child go to a trace outside the project; `family trace` sums a run or every run; the improver reads the sums | a trial run shows where tokens go and which step fails most often |
| 12 ✓ | **Tracer** | the trace becomes a base part of every run (briefs, reports, each child's tokens and tool calls from its transcript); debug adds whole transcripts under a size cap; an improvement starts itself when enough evidence and tasks have piled up | the family learns from every run without being asked |
| 13 ✓ | **Models** | the CLI names the cheapest model for each child and moves a failed role one model up; a big plan splits into parts that Haiku coders build at once, each in its own git worktree, merged by the CLI; the tracer prices every run | the same work for a fraction of the tokens' price |
| 14 ✓ | **Recovery** | a rejected report goes back to its child, one model up; a check that rejects the same child twice is waived once (by Mom on the owner's machine, by the human elsewhere), noted, and makes an improvement due; the family's boundaries are never retried or waived | a task finishes without the human watching, and a misfiring rule gets fixed by a PR |
| 15 ✓ | **Planner context** | the planner reads the repository's rules, the styleguide, the design system and the content layer before it plans; maps in `.family/project/` say where they live; a Reuse table in every plan; the human decides every shared change (a token, a shared component, the CMS schema, a dependency) through the planner's questions | [15-planner-context](docs/modules/15-planner-context.md) |
| 16 ✓ | **Acceptance** | the ticket's acceptance criteria reach the brief word for word; every requirement cites them and every one is covered; a Quality list of the family's own criteria per task, judged by the reviewer, never blocking the tester | [16-acceptance](docs/modules/16-acceptance.md) |
| 17 ✓ | **Flow audit** | the trace against the children's reports at the end of every task, and the human's own fixes at `done`: inbox notes for runs that passed every check but went wrong | [17-flow-audit](docs/modules/17-flow-audit.md) |
| 18 ✓ | **Seniors** | a senior coder writes the contracts, cuts a big plan and joins the parts; junior coders and testers on Haiku work the parts; a senior tester runs the commands once | [18-seniors](docs/modules/18-seniors.md) |
| 19 ✓ | **Critics** | a fresh critic comments on every plan, the planner answers each comment, a fresh arbiter settles the blocking ones it disputes | [19-critics](docs/modules/19-critics.md) |
| 20 ✓ | **Auto planner** | in auto mode a fresh decider answers the planner's questions, except the critical ones; the end lists what it decided | [20-auto-planner](docs/modules/20-auto-planner.md) |
| 20b ✓ | **Command rules** | every brief of a child with Bash says what the command guard refuses and what to use instead (the improver's proposal) | [20b-command-rules](docs/modules/20b-command-rules.md) |
| 21 ✓ | **Part worktrees** | the CLI cuts each part's worktree from the task's state; shared files go through the senior; planned deletions | [21-part-worktrees](docs/modules/21-part-worktrees.md) |
| 22 ✓ | **The improver forgets what is done** | proposed notes leave the inbox, merged improvements close them and leave the improver's memory, old done notes are pruned | [22-improver-forgets](docs/modules/22-improver-forgets.md) |
| 23 ✓ | **Learn mode** | the human decides every open choice (Why, Benefit, Cost), the roles explain theirs, a 14-day journal walks a bug back to its answer | [23-learn-mode](docs/modules/23-learn-mode.md) |
| 24 ✓ | **Tester zones** | the tester measures the page on localhost, and the family compares the page's own answers with the Values table; on a bigger change the page and the styleguide each get a tester of their own | [24-tester-zones](docs/modules/24-tester-zones.md) |
| 28 ✓ | **Version check** | at each start Mom compares her copy with the signed manifest on `main`, offers the update, and stops a permission revoked there | [28-version-check](docs/modules/28-version-check.md) |
| 29 ✓ | **Accountability** | the registry ties every permission to a person, a runbook says what to do after a leak; the write guard and the CLI check the license again with their own code and watch each other's files | [29-accountability](docs/modules/29-accountability.md) |
| 30 ✓ | **Secret guard** | a child may read a secret, never pass it on: values from `.env*` and common key shapes are refused in files, commands, addresses and final answers, and cleaned out of traces | [30-secret-guard](docs/modules/30-secret-guard.md) |
| 31 ✓ | **Values** | every visual value has a quoted source before the code and a result with proof after it; a value no source has is a question | [31-values](docs/modules/31-values.md) |
| 32 ✓ | **Steady tester** | the guard reads quotes, the CLI reads an answer in a code block and a shortened quote, a rule the plan breaks is a conflict for the human, tests that did not run are no pass | [32-steady-tester](docs/modules/32-steady-tester.md) |
| 33 ✓ | **Clear rules** | a right report is not refused for its form, a rejected one goes back to the child that wrote it, the human's word settles a failure at once, Figma links are remembered | [33-clear-rules](docs/modules/33-clear-rules.md) |
| 34 ✓ | **Changing your mind** | the human changes a running task in one sentence, before or after the code; what failed before the task blocks no pass; a value in words is proved by its words; the child that asked goes on | [34-changing-your-mind](docs/modules/34-changing-your-mind.md) |
| 35 ✓ | **Proof, not wording** | the tester is held to numbers and names, not to the planner's words; its remarks reach the coder, the reviewer and the human; it clicks and types on localhost; a stub is legal in the cut and a failed cut can go to one coder; a fix round answers for its own files; a late change is read by the critic | [35-proof-not-wording](docs/modules/35-proof-not-wording.md) |
| 36 ✓ | **Nothing leaks, nothing slips** | a file with a secret stays out of the parts' commits; the planner and the cut are held to content, not form; what failed is proved again; a decision may be replaced in part; a rejected report is kept | [36-lab-9-fixes](docs/modules/36-lab-9-fixes.md) |
| 37 ✓ | **The proof counts** | a file's name in a value is said by the code; a name the family cannot find is refused once, not in every round; a row with several places is measured by place; a change that comes while the planner works costs no refusal; the tester leaves the project's data as it was | [37-lab-10-fixes](docs/modules/37-lab-10-fixes.md) |
| 38 ✓ | **Nothing open, nothing shared** | a remark, a missing dash or a short file name refuses no report; a child takes back a file it made; only the page's tester opens the page, and a row names its places; `resume` stops at an open question; without a design the project's own look is not asked about | [38-lab-11-fixes](docs/modules/38-lab-11-fixes.md) |
| 39 ✓ | **A value is compared, not its spelling** | `everything else: none` needs no source; a source in the project's code is looked up by its numbers and names; a token counts as its value; a place is named by its code or a word of its own; in a fix round an untouched pass stands; what the senior left reaches every tester; a restart is asked for only when the page does not answer | [39-lab-12-fixes](docs/modules/39-lab-12-fixes.md) |
| 40 ✓ | **A right report is taken, a blind test says so** | the sources of a value prove it together; a part's refused report goes back to its coder; a tester that could not measure says so and fails nothing; what a junior did not see reaches the senior; four habits on the page; the yes to start on uncommitted files is a decision | [40-lab-13-fixes](docs/modules/40-lab-13-fixes.md) |

**v0 (2026-12-14):** every module is built and unit-tested; the live checks run on real tasks ([the list](docs/modules/08-release.md#live-checks-on-real-data)).

**What is next:** [the improvement plan](docs/improvement-plan.md).

This order gives a working Mom → Planner → Coder loop soonest. The Improver comes right after the Reviewer: it needs a coder, a tester and a reviewer that really work, and the inbox has been collecting since module 3.

## Improver in detail (module 5b)

The family learns twice: **project lessons** stay in the project's role memory (`.family/roles/<role>/`), **family lessons** go to the Improver.

**Where failures come from**
- The CLI already records every rejected report, every stop at the fix-loop limit and every `needs-human` in `status.json`.
- The write guard records denials: a child that tried to write outside its paths was briefed badly or misread its brief.
- Mom notes what the human said when they stopped a run or rewrote a plan.
- All of this lands in the **family inbox**, `~/.claude/family/inbox/`, outside every project and outside git: the CLI and the guard write their notes themselves, Mom adds hers with `family note`. Children cannot write there.

**The loop**
1. **Notice.** Mom sees a family-level failure during a run, or the human runs `/family:mom improve`.
2. **Propose.** The Improver reads the inbox and the family's own code, groups repeated failures, and writes a proposal: the failure with evidence, its cause in the family (a prompt, a template, the CLI, a check), the change, and how a test will show it fixed.
3. **Approve.** The CLI rejects a proposal without evidence from the inbox or one that names a protected file; Mom checks that it fixes a real cause and stays within the module specs.
4. **Ask.** Mom asks the human for permission. Nothing runs without a yes.
5. **Build, in parallel.** The improvement runs as its own task on the family repo, in a git worktree on a branch `improve/<slug>`, beside the task the human is working on: planner → coder → tester (`scripts/check.sh`) → reviewer. It runs in its own session, because the write guard takes the project from the session's folder.
6. **PR.** Mom opens a ready pull request, linked to the inbox notes it closes. The inbox notes it answers are closed when the PR is opened. The owner reviews it, runs `scripts/sign-release.sh` and merges.

**Boundaries**
- The Improver never touches the license, the permission gate, the signers, the revocation list, `INTEGRITY*`, the write guard or the ownership checks in `check.sh`. A proposal that needs one goes to the owner as an issue, not a branch.
- No auto-merge and no signing: only the owner signs, through ssh-agent.
- Owner only: an improvement modifies the family, which the license forbids to grantees. On a grantee's machine `/family:mom improve` only drafts an issue for the owner, and the grantee decides whether to send it.
- One improvement at a time: the family's cost is tokens.

**Decided in the module 5b spec:** the improver judges how many repeats are enough and cites them; Mom prints the command for the build session instead of starting it; a grantee's issue draft carries no project, task or path.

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
- **How it reads:** the Figma canvas is drawn on a `<canvas>` and cannot be read as text. The Dev Mode Inspect panel is ordinary HTML, though: sizes, spacing, colors, fonts, variable names and the CSS snippet read as text (`get_page_text`, `read_page`, `find`). Layers are selected through `node-id` links (the guard refuses clicks).
- **Screenshots** cost many tokens: only when the text is not enough (`zoom` into the area). The Tester gets Figma links, not saved images.
- **Output:** `design.md` (component tree, states, spacing, assets), `tokens.json` (Figma variable names → values) and a mapping onto the project's tokens from `stack.md`.
- **Boundaries:** read-only. It changes nothing in Figma, never signs in (the Figma session is yours) and downloads no files without your yes.
- **One Chrome for everyone:** the Designer works alone, with no browser agents in parallel. Of the testers only one, the page's, uses it.

Still to verify live (module 6 spec): whether a subagent can use the Claude in Chrome tools (if not, the designer reports `blocked` and the human pastes the Inspect panel); whether a `node-id` link opens Dev Mode on the right layer; how to get icons and images.
