# MODULE-19 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-21 — The plan's critic can never report: `family report <task> critic` is always refused

- **Status:** resolved in the working copy (not committed)
- **Opened:** 2026-12-21 20:22 · **Resolved:** 2026-12-21 20:27
- **Branch:** `module/19-critics`
- **Symptom:** In a live full-route run (auto mode, owner's machine) the planner's report was accepted and the CLI said `next: critic on sonnet … family report <task> critic <token>`. The critic ran and returned a valid report, Mom saved it to `critic/report.md`, and `family report <task> critic <token>` answered `No report from critic is expected for <task> now`, followed by the same `next: critic …` line. The task could not leave the plan step.
- **Context:** Module 19 adds the critic and the arbiter as judges inside the planner's step: `status.json` keeps `step` on the planner and records the judge in `plan_review.phase` (`critic`, then `arbiter`).
- **Cause:** `cmd_report` checked `role != next_role(status)` before it dispatched to `report_judge`. During the critic and arbiter phases `next_role` is `planner`, so the guard refused every judge report, and `report_judge` (which has its own, correct phase check) was unreachable. The unit tests did not catch it at the time.
- **Fix:** The `PLAN_JUDGES` branch now runs before the `next_role` guard. `report_judge` still refuses a judge outside its phase. Marked with a comment at the branch in `cmd_report`. Verified in the same run: the critic's report was then read and checked (and rejected for a separate format fault in one comment, which is the critic's to fix).
- **Files:** `plugins/family/bin/family`
- **Session:** b67be198-1d83-455e-afac-e7dcb2b10dc2

### Proposed improvements (for the owner)

1. **A regression test for the guard order.** Add a test that sets `plan_review.phase = critic` on a running task and asserts `family report <task> critic` reaches `report_judge` (accepted or rejected by the judge's own checks, never `No report … is expected`). The same for `arbiter`.
2. **Report every malformed cell at once.** In the same run the planner's plan was rejected three times in a row, once per fault (the Action cell had prose, then the Shared cell had prose, then the stylesheet row), each time a new opus run. `check_plan` and `check_plan_review` could collect every fault and reject once with the full list, and the planner and critic briefs could show the exact cell format (`reuse|extend|create|delete`, `yes|no`, `- C1 — severity — problem — evidence` with all three ` — `) before the first run.
3. **A design's own scoped stylesheet is not shared tokens.** `token_files` counted `src/components/pop/pop.css` (a stylesheet scoped to one design) as design tokens, so a plan that only adds class rules needed a human decision. Either tell the planner up front that any file in `token_files` needs a Shared=yes Reuse row citing a D-id, or only treat a change that adds or edits a custom-property line as a token change.

## 2026-12-21 — The split check reads code names in a Part's description as files

- **Status:** resolved in the working copy (not committed)
- **Opened:** 2026-12-21 20:40 · **Resolved:** 2026-12-21 20:52
- **Branch:** `module/19-critics` (the check comes from module 18, seniors)
- **Symptom:** The senior coder's `split.md` was rejected three times in a row, one name per run: `Part 1 names LiveFeed`, then `base/feed-player.tsx`, then `toFrameLabel`, `which is not in the plan's Files`. Each Part's `files:` list was correct; the names came from its description. After the third rejection the task waited for the human.
- **Context:** Part lines have the form `- Part 1 (R3): <what> — files: \`a\`, \`b\``. Seniors naturally describe the work with code names in backticks (a component, a helper, a constant).
- **Cause:** `split_parts` collected every backticked token on the whole Part line as a file, so `check_split` compared component and helper names with the plan's Files. `plan_files` had the same fault on the other side: it read every backticked token of the Files table, the Change cell included, so after the first fix the split was rejected a fourth time with `no part builds 02, 03, …, FeedPlayerClassNames, toFeedLede, …`. The inflated list also feeds `big_plan` and the coder's off-plan check.
- **Fix:** New `part_files_text`: the files are read only after the line's last `files:` (the whole line when it has none, as before). `plan_files` reads only the first cell (File) of each table row; a line that is no table row counts whole, as before. Both marked with a docstring that cites this incident. On this run's plan `plan_files` now returns its 29 real paths.
- **Files:** `plugins/family/bin/family`
- **Session:** b67be198-1d83-455e-afac-e7dcb2b10dc2

### Proposed improvements (for the owner)

1. **Unit tests** for `split_parts` (a Part line with backticked code names before `files:` yields only the listed files) and for `plan_files` (a Change cell naming code yields no extra path).
2. **One rejection, every fault.** As with the plan checks, `check_split` stops at the first fault; three opus runs were spent on what one list would have fixed. Collect the faults and reject once.
3. **Stop at two, not three.** The waiver note says a check that rejects twice may be waived, but this run went straight from the third rejection to the human with no waiver offered (`waivable` stayed empty after two rejections of the same check with different names). Group rejections by check, not by message text, so `--waive` is offered after the second.
