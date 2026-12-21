# Changelog

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## Unreleased

- **Planner context** (module 15): the planner reads the repository before it plans: its rule files, the styleguide with the project's tag, the design system and the content layer (from the code, never the CMS). It keeps three maps in `.family/project/` (`rules.md`, `design-system.md`, `content.md`) that say where these live, never their values. Every plan has a Context and a Reuse table (reuse, extend, create, delete; shared or not). A shared change (a token, a shared component's API, the CMS schema, a dependency) needs the human's decision: the planner asks as many questions as it needs, with options, in `planner/questions.md`, and Mom writes the answers into the brief's Decisions. `family report` rejects a shared change without a decision, a plan that edits a token file or `package.json` without one, and a step that serves no requirement; that rejection is never waived.
- **Recovery** (module 14): a rejected report goes back to the same child with the rejection in its brief, one model up, instead of stopping the task; two retries in a row at most. When the same check rejects a child twice, `family report … --waive` accepts the report without that check: Mom runs it on the owner's machine, the human decides elsewhere. A waiver is an inbox note that makes an improvement due after the task. A wrong session token, a write outside a child's paths and a protected file are never retried or waived.
- **Models** (module 13): every next step names the child's model, the cheapest that can do it (tester and the coder of a small plan on Haiku, the rest on Sonnet), one model up after a fix round or a rejected report. A plan may be split into `## Parts` that share no file; Haiku coders build them at once, each in its own git worktree, and `family report --part` checks each part and merges them into the working copy. The trace shows the cost of each role and run in dollars, at the rates of the Claude pricing page fetched for every task and priced by each model's exact version.
- **Tracer** (module 12): every run is traced, not only debug runs: each command, each brief and report (token removed), each child's tokens and tool calls read from its transcript. Debug mode adds copies of the whole transcripts (never deleted: free growth while the disk is under 80% full, then up to 2 GB, `family trace --limit`, then new copies are skipped) and `family trace <id> --full` tells the run. An improvement of the family starts itself when the evidence since the last one weighs enough, two tasks have finished and a day has passed (`family improve due`); Mom starts it on the owner's machine and offers it elsewhere.
- **Trace** (module 11): `/family:mom debug <task>` records every family command, child, tool call and each child's tokens in `~/.claude/family/traces/<project>/<task>/`, outside every project, with no file contents or command arguments; `family trace [<task>|--all]` sums one run or every run; Mom shows the sum after a debug task, and `family improve` gives the improver `traces.md` next to the inbox.

- **Repository**: the README explains the idea, how a run works, the family, modes, boundaries, styleguide and trace, with a documentation index; `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, a pull request template and a bug report template.

## v0.1.0 — the whole family (2026-12-15)

The first complete family. Every module of the roadmap is built and unit-tested; the live checks run on real tasks from here on ([the list](docs/modules/08-release.md#live-checks-on-real-data)).

- **Mom** (`/family:mom`): task, route, briefs, bounded fix loops; stays on until stopped; `tasks`, `stop`, `resume`, `done`, `auto`, `inbox`, `improve`, `selftest`.
- **Planner**: `stack.md` with a fingerprint, `plan.md` with requirements, out of scope, options, decision, steps, files, risks and checks; the run waits for a go after it.
- **Designer**: Figma Dev Mode through Claude in Chrome, `design.md` and DTCG `tokens.json`, every token mapped.
- **Coder**: builds the plan in the project's style, never commits; `changes.md` is checked against git.
- **Tester**: the project's commands, a result for every requirement, `test-report.md` with a verdict.
- **Reviewer**: fresh review with verified `file:line` findings; the verdict must follow them.
- **Improver**: proposals from the family inbox; on the owner's yes, a worktree and a PR.
- **Protection**: signed, machine-bound permissions; a signed integrity manifest; the write guard and the command guard; protected files in the family's own repo.
- **Styleguide** (module 9): your own `~/.claude/family/styleguide/styleguide.md`, outside every repo; the coder writes by it, a reviewer's rule finding names its rule, the tester runs its `git grep` checks, and uncited rules collect in `candidates.md`.
- **Modes** (module 10): `family route <task> <mode>`: `full`, `ui`, `fix`, `check`, `check-fix`, `review`, `review-fix`, `plan`, `investigate`, `investigate-ui`, `review-improve`; a tester or reviewer may run twice; Mom approves a small family improvement herself and opens its PR, the human approves a big one.
- **CI**: `scripts/check.sh` on every pull request into `main` and every push to it, with pinned actions and a signed plugin required.
