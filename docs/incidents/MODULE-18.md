# MODULE-18 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-21 — Parallel parts ran in worktrees cut from main, not from the task's branch

- **Status:** worked around by hand in the run; the cause is open
- **Opened:** 2026-12-21 20:48 · **Worked around:** 2026-12-21 21:05
- **Branch:** `module/19-critics` working copy (the parts come from module 18, seniors)
- **Symptom:** In a live full-route run (a big plan, 29 files, cut by the senior coder into 3 parts), Mom spawned the three junior coders with `isolation: worktree` as `next:` said. Every worktree was cut from `main` (11dea29), while the task ran on `feat/new-design-theme` (a268d60), the branch that holds the code the parts edit (all of `src/components/pop/`, `src/components/paper/`, `src/content/paper/`). Parts 2 and 3 therefore saw every file they edited as missing and wrote each one in full from the main copy; `git status` in their worktrees showed 7 and 13 untracked files, and `merge_parts` (a `git apply` of each worktree's diff against its own HEAD) could not have applied them to the main copy, where those files exist. On top: the contracts (uncommitted in the main copy) were not in any worktree; no part could write its `changes-<n>.md` or its memory at the absolute paths its brief named (the harness refuses writes outside the worktree), so all three wrote them inside the worktree; no part could append its CSS to the shared stylesheet (it is a contract, and contracts are "never change"), so two parts left CSS drafts; and Part 1 could not delete the file the plan deletes (the guard refuses `rm`, and the file tools cannot delete).
- **Context:** The worktree's base is chosen by the Agent tool, not by the family. The CLI only says "isolation worktree" and later applies each worktree's `git diff --cached HEAD` to the main copy.
- **Workaround (with the owner's go):** Mom moved each worktree's git base to the task's HEAD without touching the parts' files: `git reset --mixed <task HEAD>`, then restored every path outside the part to that HEAD and removed the files only `main` has (`src/designs/paper/`). Each worktree then showed only its part's real change (2 to 9 lines per edited file, plus the new section files). Mom copied `changes-<n>.md` and the CSS drafts into the task folder unchanged, recorded the three parts, and the CLI merged 22 files cleanly. Mom deleted the old file with `git rm` on the owner's go. The CSS drafts go to the senior coder's join step.
- **Files:** none in the family (no fix yet)
- **Session:** b67be198-1d83-455e-afac-e7dcb2b10dc2

### Proposed improvements (for the owner)

1. **The CLI cuts the worktrees itself.** `family brief … --part n` (or a new `family parts start`) runs `git worktree add <path> HEAD`, copies the contracts and the uncommitted baseline into it, and prints the path; Mom then spawns the part without `isolation`, with that path as its working folder. The base is then always the task's branch with the contracts, and `merge_parts` diffs against a known commit.
2. **A guard before the merge.** `report_part` checks that the worktree's HEAD is the main copy's HEAD (or an ancestor carrying the same tree for the part's files) and stops with a clear message if not, instead of letting the merge fail later or apply the wrong diff.
3. **Writable paths for parts in worktrees.** Either let the part write `changes-<n>.md` inside its worktree and have the CLI collect it, or have the write guard allow the task folder of the main copy. The brief should not name a path the part cannot reach.
4. **Append-only shared files.** The split format needs a kind for a file several parts append to (a stylesheet, a barrel): each part writes its own block into a part-named file the CLI concatenates at merge, or the senior writes those rules in its join step by design. Today the briefs both forbid it and the split asks for it.
5. **Deletions.** A plan step that deletes a file needs a way to do it: a `Deleted:` line in `changes.md` that the CLI applies with `git rm` at merge, since children have no delete tool and the guard refuses `rm`.

## 2026-12-22 — family resume after the fix-round limit replays the senior's join and every junior tester of a split plan

- **Status:** resolved
- **Opened:** 2026-12-22 14:19 · **Resolved:** 2026-12-22 14:28
- **Branch:** `fix/first-run-bugs`
- **Symptom:** After the human resumes a task stopped at the fix-round limit, next: names the senior coder (integrate) instead of a plain coder fix round; then the junior testers and the senior tester run again. There is also no way to accept the remaining failures and go on to the reviewer.
- **Context:** Seen in the first real full-route run on 2026-12-21 (two inbox notes, 20:13). cmd_resume sets round to 0; coder_phase and tester_phase read round 0 plus parts.merged as the first build.
- **Cause:** cmd_resume set round to 0 after the limit. Round 0 is also how coder_phase and tester_phase recognise the first build of a split plan, so a resumed task was taken for one whose merged parts still had to be joined and tested. parts.integrated was written and never read.
- **Fix:** The round count goes on after a resume and round_limit grants two more rounds, so round 0 only ever means the first build. New: family resume <task> --accept "<the human's words>" records the failures left as a decision, keeps a copy of the checker's report and goes on to the next child.
- **Files:** `plugins/family/bin/family`, `plugins/family/skills/mom/SKILL.md`, `scripts/test_family_cli.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78

## 2026-12-23 — A junior tester's rejected report stops the run, and its next brief does not say what to fix

- **Status:** resolved
- **Opened:** 2026-12-23 11:48 · **Resolved:** 2026-12-23 12:00
- **Branch:** `module/24-tester-zones`
- **Symptom:** In three real auto runs on 2026-12-22 a junior tester on haiku reported done without writing test-report-<n>.md. The CLI rejected the part and put the whole task to waiting-human; after the resume the part's second brief was identical to the first (4532 characters both times), without the reason of the rejection.
- **Context:** Found while checking whether tasks finish on their own (module 24). A tester without parts is retried with the reason in its brief (module 14); parts never were. The transcripts show no Write call at all: the agent file and the brief say "Do not write a report file" next to a file named test-report-<n>.md.
- **Cause:** The child brief and the agent files said "Do not write a report file". A junior tester on haiku took that for its own output file test-report-<n>.md and only returned the report block. report_test_part then rejected the report and called wait_for_human at once, and brief_test_part had no note about the rejection, so the next brief did not say what to fix.
- **Fix:** The briefs and agent files say: write your output file first, then return the block, which Mom saves. A junior tester's rejected report goes back to that tester alone, with the reason in its next brief and one step up the model ladder; the third rejection in a row, or a wrong session token, still goes to the human.
- **Files:** `plugins/family/bin/family`, `plugins/family/agents/planner.md`, `plugins/family/agents/designer.md`, `plugins/family/agents/coder.md`, `plugins/family/agents/tester.md`, `plugins/family/agents/reviewer.md`, `plugins/family/agents/improver.md`, `plugins/family/skills/mom/templates/child-brief.md`, `plugins/family/skills/mom/SKILL.md`, `scripts/test_family_cli.py`
- **Notes:** Junior coders of a split plan still stop at the first rejected part report (report_part); left as it is.
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
