# Changelog

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## Unreleased

- **Nothing leaks, nothing slips** (module 36). A key stays out of the family's own commits, and what failed once has to be proved.
  - An uncommitted file that holds a secret is never copied into a part of a split plan, so git never gets it. The part's coder is told where the original is; when such a file has to change, the senior coder does it in your copy.
  - What the tester failed is `pass` with its proof or `fail` the next time, never `not checked`. What failed on the page is measured on the page again. What you accept is closed.
  - The tester measures an opened window, menu or error without a width: any other width is a fresh copy of the page, where nothing was clicked.
  - A decision may be replaced in part: `family change … --replaces D3 --keeps "<what still holds>"`, or `--keeps none`. Without `--keeps` it shows what D3 says and changes nothing.
  - A right plan or cut is no longer refused for its form: a requirement may cite your decision (`- R14 (D15) …`), a file with a quote of it is a source, a folder in a step is no change, a page's address is no contract, a note may stand beside the answers to the critic. `### Values` for `## Values` is one fault, not one for every row.
  - A rejected report is kept in the task's `rejected/` folder, without its secrets.
- **Proof, not wording** (module 35). The family stops rejecting right work for how it is worded, and what a tester notices is no longer lost.
  - The tester's line is held to the row's numbers, colours and names, not to the planner's words. `globals.css:75` is a file, a selector you measured needs no quote, `V36` is that row.
  - A tester writes what looks wrong under `## Remarks` after following it to what the user gets. The senior tester settles the juniors' remarks, the coder of a fix round and the reviewer read them, and Mom tells you each one once.
  - A tester may fail what no requirement names (a doc that now lies), without bending a requirement to do it.
  - The tester clicks, types and presses keys on pages of this machine, with made-up data. A press that pays, sends out for real or deletes for good stays yours.
  - The senior coder may leave a stub one part fills: `- stub: `path` — <what it exports>`. After three rejected cuts you can give the plan to one coder: `family resume <task> --solo`.
  - A key in a file you never committed is no longer taken for public inside a part's worktree.
  - A coder of a fix round names only what it changed in that round. A later tester and reviewer are told which files changed since the check before; a later review starts from the review before.
  - A change after the code is read by a critic too. `family change … --replaces D3` marks the decision it takes back, `--go` carries your go, and `family change` says what follows.
  - Smaller: a Cyrillic title keeps its words in the task's id; answered questions are kept as `planner/questions-<n>.md`; a conflict with the styleguide is told once.
- **Changing your mind** (module 34). You can change a running task in one sentence, and an old red test no longer blocks it.
  - Tell Mom what you want instead. Before the code the plan takes it and the critic reads the change; after the code the coder builds it in one round with whatever a check failed: `family change <task> "<your words>"`. It is no failed round and costs no dearer model.
  - The coder runs the project's checks before its first change. What was red already is told to you once, and the tester may still pass the task.
  - The child that asked you something, or that the critic answered, goes on itself instead of a new one that reads the project again.
  - A corrected report no longer makes the later runs of that role dearer.
  - A value in words is proved by its words, in any order; `unchanged (why)` is `unchanged`; one row may answer for the spacing of everything the table does not name.
  - What only a press can show is marked `for the human` in the plan, and the critic names every styleguide rule the plan's steps break before the code is written.
- **Clear rules** (module 33). A right report passes the first time, and a rejection costs a correction instead of a new run.
  - The planner's maps and the designer's Values table are no longer rejected for how a right row is written, and the planner hears every fault of its maps at once. A row may cite several sources, a decision with its words, or say in words what the CSS says. Two sources with different numbers still need `; conflict: …` ([MODULE-15](docs/incidents/MODULE-15.md), [MODULE-31](docs/incidents/MODULE-31.md)).
  - The page and the Values table are compared by meaning: `rgb(17, 136, 204)` is `#1188CC`, `align-self: stretch` is `stretch`. A distance with a border or a padding in it is no contradiction any more; it has to be proved by the property itself or by the code. One cause is one fault ([MODULE-24](docs/incidents/MODULE-24.md)).
  - The first rejection goes back to the same child, which still knows what it read: `family brief … --again`. A new child on a stronger model takes over the second time.
  - A failure you do not want fixed can be accepted right after the report: `family resume <task> --accept "<why>"`. It used to take two more fix rounds.
  - A check that misfires can be waived when rejections alternate between checks, too.
  - The family keeps the Figma links you gave in `.family/figma-links.md`. The links to the layers of one frame are all kept ([MODULE-33](docs/incidents/MODULE-33.md)). The designer does not ask for them twice and finds out by itself which frame is the desktop and which the phone.
  - A conflict may quote three words of the plan, however short ([MODULE-32](docs/incidents/MODULE-32.md)), and one you decided is no finding for the reviewer.
- **Steady tester** (module 32). The family no longer refuses its tester's right work.
  - The command guard reads quotes in git commands: `git grep -E "a|b"` runs ([MODULE-32](docs/incidents/MODULE-32.md)). It also refuses every spelling of the git options that start another program, such as `-nO` and `--open`.
  - A final answer wrapped in a code block is read, and a quote shortened with `…` is proof when its pieces stand in the file.
  - When the plan itself asks for what the styleguide forbids, the tester reports a `conflict` with the plan's words instead of a failure. Mom tells the human, and the task does not go back to the coder.
  - A test command that ran no tests is no pass when the project has tests.
  - Measuring many rows at once no longer loses the answer: the browser tool cuts a text at 1,000 characters, so the page answers with an object ([MODULE-24](docs/incidents/MODULE-24.md)).
- **Tester zones** (module 24). The tester looks at the running page and measures it.
  - `brief.md` has a **Page** section: the address on your machine where the task shows. You run the app; without an address the tester works as before.
  - The tester writes `measure({"V1": [".hero h1", "font-size"]}, 375)`. The guard puts one fixed script in its place, a hook records what the page answered, and the CLI compares that with the Values table. A value the page contradicts cannot pass, whatever the code or the tester says.
  - Measuring works in auto mode too: when it asks for the script the guard put in place, the guard lets exactly that script through ([MODULE-24](docs/incidents/MODULE-24.md)).
  - Above the size of a small plan, the page and the styleguide each get a tester of their own beside the senior tester.
  - A junior tester's rejected report goes back to that tester with the reason, instead of stopping the task ([MODULE-18](docs/incidents/MODULE-18.md)).
- **Values** (module 31). Every visual value of a task is in a table before the code, with a source that is quoted: the ticket, Figma, the code or the human's decision. A value no source has is a question, never a guess.
  - The designer writes the table in `design.md` (instead of Spacing and layout); without a designer the planner writes it in `plan.md` when the plan touches styles or markup.
  - The CLI rejects a quote the brief does not contain, a value its own quote does not say, and an element without the space above and below it.
  - The tester gives every row a result with the code that proves it.
  - When the ticket and Figma differ, Mom says so. `brief.md` has a **Style values** section for the ticket's style table.
- **`check-fix` and `review-fix`: the check before the coder is no longer a fix round.** The first fix runs on Sonnet instead of Opus, two fix rounds follow it as in the other modes, and the flow audit no longer blames the coder for that first check.
- **Secret guard** (module 30). A child may read `.env`, but a file, command, browser address or final answer with a secret in it is refused: the values of the project's `.env*` files and the shapes of common keys. The denial names the variable, never the value.
  - Children no longer write or delete `.env*` files; `.env.example` stays free.
  - Traces, saved briefs and reports, and the debug transcript copies show `[secret]`.
  - A value that is no secret passes once it is in a committed file, such as `.env.example`.
- **Accountability** (module 29).
  - The write guard and the `family` CLI each check the license again with their own code, and compare each other's files with the signed manifest. Changing `gate.check()` no longer switches all three off. Both also pin the owner's key.
  - `scripts/issue-permission.sh` takes `--email` and `--notes` for the owner's private registry. A [runbook](docs/runbooks/leak-response.md) says what to do when a permission or a copy leaks.
- **README: every command in one section.** Mom's commands, what to ask her in words, install and update, and the scripts for working on the family.
- **Version check** (module 28). Claude Code does not update third-party plugins by itself unless the user turns that on, so an old copy never knew it was old.
  - At each start Mom compares her copy with the signed manifest on `main`. On an old copy she shows a ready message (both dates, the commands, how to turn auto-update on) and asks: update now or go on. `/family:mom update` does it on request.
  - A permission revoked on `main` stops at the next start, even on an old copy.
  - The gate now makes one disclosed network call: three public files, nothing about the user. Without a network the family works as before.
  - Copies installed before this version have no check: update them once by hand (README, "Stay up to date").
- **Fixes from the first real full-route run** (F1–F3 of `docs/improvement-plan.md`):
  - **At the fix-round limit the run goes on where it stopped.** `family resume` no longer replays the senior's join and the junior testers of a split plan; it gives one plain fix round and two more after it. New: `family resume <task> --accept "<why>"` takes what the checker still fails as a decision and goes on to the next child.
  - **One rejection lists every fault.** A plan, a split, a critic's comments, a test report or a review with five faults comes back once with all five, not five times. The same check on other files now counts as the same check, so a waiver is offered.
  - **A waiver skips only its own check.** The coder's boundaries and the human's decision on tokens and dependencies are now checked whatever is waived.
  - **Fewer false alarms.** The flow audit ignores routes, branches, packages and bare names in a plan's Context. A plan may edit a token stylesheet with `no token change` in its Files row and needs no decision; the coder's report is rejected if a token then changed. The tester runs every Check line in the first round and does not blame a task for code it only moves.
- **Learn mode** (module 23): `/family:mom learn <task>` (`family route … --learn`) is for a human who is learning.
  - The planner asks about every choice the code depends on; every option says Why, Benefit and Cost. Mom asks three to five at a time.
  - The coder, tester and reviewer explain their own choices in `## Decisions I made`.
  - Everything goes into `.family/journal/<task>.md`, which survives `done` and is kept 14 days. `family journal` lists and prints the journals, so a bug can be traced back to the answer it was born from.
- **The improver forgets what is done** (module 22). An inbox note is `open`, `proposed` or `done`.
  - The notes a proposal cites leave the inbox with it, so they are not proposed again and no longer count toward "due". A dropped owner proposal gives them back.
  - When an improvement's branch is merged into the family's `main`, its notes are `done`, the improver's memory lines that cite them are deleted, and the next improver's brief lists it as built.
  - Done notes leave the inbox file after 30 days.
- **Part worktrees** (module 21), from a live run's incident (`docs/incidents/MODULE-18.md`):
  - `family brief --part n` cuts each part's worktree itself, from HEAD plus the main copy's uncommitted files, contracts included, and commits that as the part's base. Mom spawns parts without `isolation`, and parts always run in parallel.
  - `family report --part n` takes no `--worktree`. It refuses a worktree moved off its base.
  - The coder may write inside its part's worktree.
  - `split.md` gains `## Shared`: files several parts add to. Each part writes its additions to `coder/shared-<n>.md`, and the senior adds them.
  - A coder marks a planned file for deletion with `- delete: `path``, and `family` deletes it.
- **Command rules** (module 20b, the improver's proposal from a live run with about 150 guard denials): every brief of the coder, tester and reviewer, in every phase, has a `## Commands` paragraph. It says what the command guard refuses: chaining, pipes, `cd`, `cat`, `ls`, `find`, `grep`, `rm`, and git beyond `roles.GIT_READ`. It also says what to use instead. No permission changes.
- **Auto planner** (module 20): every planner question has a kind (`1. [token] …`). In auto mode a fresh **decider** (`family:reviewer`) answers the questions that are not critical, from the ticket's criteria, the maps and the styleguide, picking one of the planner's options or handing the question back. The CLI writes its answers into brief.md as `D<n> (Q<n>, arbiter)` and the planner runs again. Critical questions (`content`, `dependency`, `delete`) still wait for the human; the end lists every decision taken for the human.
- **Critics** (module 19): every plan goes to a fresh **critic** (`family:reviewer`) before the human's go. It comments in `plan-review.md` (`C1 — blocking|minor — problem — evidence`); a blocking comment needs evidence the arbiter can check. The planner answers every comment in `plan-answers.md`, accepted (and fixed) or disputed. A disputed blocking comment goes to a fresh **arbiter**, who sees only `disputes.md`, the brief, the plan and the maps, and upholds or drops it; an upheld one goes back to the planner once. The go shows the comments, answers and rulings.
- **Seniors** (module 18): a plan of six files or more starts with a **senior coder** on Sonnet. It writes the contracts (the shared code every part builds on) and cuts the plan into parts in `split.md`, or hands it to one coder. Junior coders on Haiku build the parts against the contracts and may not change them; after the merge the senior joins the parts, fixes only the seams and writes `integration.md`. Junior testers on Haiku then prove each part's requirements without running commands, and a **senior tester** runs the project's commands once and proves what crosses parts; a junior's failure cannot become a pass. The planner no longer writes Parts. The split is checked before any junior runs and never waived.
- **Flow audit** (module 17): when a task finishes, the CLI compares what the children said with what the trace shows they did, with no model: a file the plan's Context names that the planner never read, a coder that never read the plan, a command the test report lists that the tester never ran, a review that approved without reading the change. Fix rounds are noted with the checker's reason, a file read four times in one run and a child over three times its role's usual tokens too. `family done` notes every file the human changed after the coder delivered it (`human-fix`). Each finding is an inbox note the improver reads as a gap: a run that passed every check but went wrong.
- **Acceptance** (module 16): the brief carries the ticket's acceptance criteria word for word (`AC1…`); `family route` refuses a planner, coder or tester without them. Every requirement of a plan cites the criteria it covers (or says `(implied)`), and every criterion is covered. Each plan adds **Quality** (`Q1…`): the family's own criteria for the task (styleguide, project rules, Reuse), kept by the coder and judged by the reviewer, never by the tester. Without a plan the tester proves each criterion; the reviewer checks the change against the ticket's own words too.
- **Planner context** (module 15): the planner reads the repository before it plans: its rule files, the styleguide with the project's tag, the design system and the content layer (from the code, never the CMS). It keeps three maps in `.family/project/` (`rules.md`, `design-system.md`, `content.md`) that say where these live, never their values. Every plan has a Context and a Reuse table (reuse, extend, create, delete; shared or not). A shared change (a token, a shared component's API, the CMS schema, a dependency) needs the human's decision: the planner asks as many questions as it needs, with options, in `planner/questions.md`, and Mom writes the answers into the brief's Decisions. `family report` rejects a shared change without a decision, a plan or a coder change to a token file or `package.json` without a decision that names it, and a step that serves no requirement; these checks run first and are never waived.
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
