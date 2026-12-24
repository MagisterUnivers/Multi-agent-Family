# MODULE-35 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-24 — A tester's right report is rejected for its wording

- **Status:** resolved
- **Opened:** 2026-12-24 00:44 · **Resolved:** 2026-12-24 00:44
- **Branch:** `module/35-lab-8-fixes`
- **Symptom:** In trial lab-8 the Values check refused correct tester reports four times in two fix rounds (13, 3, 17 and 1 faults): "does not say struck", "does not say V36", "quotes `globals.css:75`, which is not in …", a measured selector looked for in the file as code.
- **Cause:** values.proof_faults compared the tester's words with the planner's words: every word of a cell without a number was demanded, a row id in a value was read as a number, a file named by its short name or with several lines was read as a code quote, and so was a selector the tester had measured. Modules 32–34 each taught the check the forms one trial showed and kept the comparison of words.
- **Fix:** A line is held to the row's numbers, colours and the names it writes in backticks or capitals; a row named in a value is that row; a mark in backticks is a file (path, unique short name, line lists), code, or what was measured; a fault names exactly what is missing. Replay of the four saved reports: 5, 1, 0 and 0 faults, all of them things the tester really left out.
- **Files:** `plugins/family/lib/values.py`, `plugins/family/bin/family`, `plugins/family/agents/tester.md`, `scripts/test_values.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78

## 2026-12-24 — What a tester notices and cannot fail reaches nobody

- **Status:** resolved
- **Opened:** 2026-12-24 00:44 · **Resolved:** 2026-12-24 00:44
- **Branch:** `module/35-lab-8-fixes`
- **Symptom:** In trial lab-8 a junior tester saw that the keys can leave the calendar's twelve months. The senior tester copied it as "no failure", the coder's brief carried failures only, and the reviewer found the bug anew one round later. A junior that found a wrong line in a doc had to mark a passing requirement as failed to report it.
- **Cause:** Module 32 said a remark is no failure and gave it no place: no section of the test report, no line in any brief. A junior's fail needed a failed requirement.
- **Fix:** Test reports have `## Remarks`; the tester follows an odd thing to what the user gets first. The senior tester must settle every junior's remark, the coder of a fix round and the reviewer get the remarks in their briefs, and Mom tells the human each one once. A junior may fail its part without a failed requirement (`Part <n>`), and the senior carries it.
- **Files:** `plugins/family/bin/family`, `plugins/family/agents/tester.md`, `plugins/family/agents/reviewer.md`, `plugins/family/skills/mom/SKILL.md`, `plugins/family/skills/mom/templates/test-report.md`, `plugins/family/skills/mom/templates/test-report-part.md`, `plugins/family/skills/mom/templates/test-report-zone.md`, `scripts/test_family_cli.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78

## 2026-12-24 — The senior coder's cut cannot pass when a part needs another part's file

- **Status:** resolved
- **Opened:** 2026-12-24 00:44 · **Resolved:** 2026-12-24 00:44
- **Branch:** `module/35-lab-8-fixes`
- **Symptom:** In trial lab-8 the cut was rejected three times, A, B, A: "the senior changed a file Contracts does not name", then "a part names a file which is a contract", then the first again. The senior's checks are never waived, so the task could only stop.
- **Cause:** check_split knew two kinds of file: a contract (the senior's, no part may name it) and a part's file (the senior may not touch it). A file one part builds and whose exports the other parts need at once fits neither.
- **Fix:** A stub is legal: `- stub: `path` — <what it exports>` under Contracts, written by the senior and built by the one part that names it. After a rejected cut that waits for the human, `family resume <task> --solo` gives the whole plan to one coder.
- **Files:** `plugins/family/bin/family`, `plugins/family/agents/coder.md`, `plugins/family/skills/mom/SKILL.md`, `plugins/family/skills/mom/templates/split.md`, `scripts/test_family_cli.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78

## 2026-12-24 — A key in an uncommitted file counts as public inside a part's worktree

- **Status:** resolved
- **Opened:** 2026-12-24 00:44 · **Resolved:** 2026-12-24 00:44
- **Branch:** `module/35-lab-8-fixes`
- **Symptom:** In trial lab-8 an untracked doc with a (made-up) key was committed in the base of all four parts' worktrees. Reproduced on a copy before the run: the secret guard then let a child write that key, as a value the project had committed.
- **Cause:** cut_worktree (module 21) commits the human's uncommitted files as the part's base, and leaks.committed (module 30) asked `HEAD` of every top, which in a part's worktree is that commit of the family's own.
- **Fix:** "Committed" means the project's history: in a part's worktree, known by its place under .family/worktrees and by the commit's own sign, the guard asks the commit before the family's base commit. By the owner's decision of 2026-12-23 (lib/leaks.py is protected).
- **Files:** `plugins/family/lib/leaks.py`, `scripts/test_leaks.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
