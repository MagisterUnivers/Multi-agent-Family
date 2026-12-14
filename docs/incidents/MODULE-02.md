# MODULE-02 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-14 — Children cannot write their report file: Claude Code refuses report files from subagents

- **Status:** resolved
- **Opened:** 2026-12-14 18:47 · **Resolved:** 2026-12-14 18:55
- **Branch:** `module/02-planner`
- **Symptom:** In the live dry run the planner's Write to .family/tasks/<id>/planner/report.md was refused by the harness: "Subagents should return findings as text, not write report files. Include this content in your final response instead." family report then finds no report and rejects the step, so no task can get past its first child.
- **Context:** Module 1 design: the child writes <task>/<role>/report.md and returns the same text; family report reads the file. Seen with family:planner in a dry run in this repo, Mom flow driven from the main session.
- **Cause:** Module 1 had each child write its own report to .family/tasks/<id>/<role>/report.md. Claude Code refuses report files written by subagents ("Subagents should return findings as text, not write report files"), while hand-off files such as plan.md and test-report.md are allowed.
- **Fix:** Children now return the report block as their final answer and never write a report file; Mom saves that answer unchanged to <role>/report.md with the Write tool, then runs family report, which still checks the header, token and files. Verified in the dry run: coder, tester and reviewer returned their reports, Mom recorded them and the CLI accepted all four steps through to finished.
- **Files:** `plugins/family/skills/mom/templates/child-brief.md`, `plugins/family/skills/mom/SKILL.md`, `plugins/family/bin/family`, `plugins/family/agents/planner.md`, `plugins/family/agents/designer.md`, `plugins/family/agents/coder.md`, `plugins/family/agents/tester.md`, `plugins/family/agents/reviewer.md`, `scripts/test_family_cli.py`, `docs/modules/01-mom.md`, `docs/modules/02-planner.md`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
