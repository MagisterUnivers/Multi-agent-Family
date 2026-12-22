# Module 22 — The improver forgets what is done: proposed and built notes leave the inbox and its memory

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/22-improver-forgets`

## Goal

Every `family improve` hands the improver every open inbox note, and nothing ever closes one. So:
- the notes a proposal already acted on come back on the next run, and the improver can propose the same thing again;
- notes about something already built stay open and keep counting toward "an improvement is due";
- the inbox file only grows;
- the improver's memory keeps lines about causes that are fixed by now.

The owner's request: the improver must drop improvements that are already done, so they are not repeated and do not take up memory.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **A note has three states: `open`, `proposed`, `done`.** When the improver's `done` report is accepted, the notes its proposal cites become `proposed` and remember the improvement's task. The notes it does not cite stay open | only the cited notes are settled by this proposal; the rest still wait for a cause |
| D2 | **`family improve` and the due score count only open notes** | a proposed note is somebody's work already; counting it again proposes it again |
| D3 | **A dropped proposal gives its notes back**: `family done` on an owner's improvement that was never started reopens its proposed notes. On a grantee's machine the issue draft went to the owner, and its notes stay proposed | when the human says no, the failures are still real |
| D4 | **A built proposal closes its notes.** `family improve start` records the improvement's branch and its notes in `improve-state.json`. `family improve` and `family improve due` first look in the family repo: a branch merged into `main` or `origin/main` (a merge, not a squash) turns its notes `done` and moves it to the list of built improvements | the change is in the family now; its evidence is spent |
| D5 | **Done notes leave the inbox file after 30 days**, and the list of built improvements keeps its last 20 entries | the inbox stays small; recent history is enough to avoid repeats |
| D6 | **The improver's memory forgets what is built.** When notes turn `done`, the CLI deletes every line of the improver's memory in this project that cites one of them. The improver's brief lists the built improvements, with the instruction to propose none of them again and to drop any other memory line they settle | the CLI removes what it can prove; the improver judges the rest, such as a cause it noted "for later" that a module has fixed since |

## Files this module adds or changes

- `plugins/family/lib/inbox.py`: `proposed`, `reopen`, `finish`, `prune`.
- `plugins/family/bin/family`: notes marked at the improver's report, reopened at `done`, finished when a branch is merged; the brief's list of built improvements; memory pruning.
- `plugins/family/agents/improver.md`.
- `scripts/test_family_cli.py`.

## Done when

- [x] the notes a proposal cites are `proposed` after its report, and the next `family improve` does not show them
- [x] `family done` on a dropped owner proposal reopens them
- [x] a merged improvement branch turns its notes `done`, removes the memory lines that cite them, and is listed in the next improver's brief
- [x] done notes older than 30 days leave the inbox file
- [x] `scripts/check.sh` passes

## Out of scope

- Squash merges: the branch is then no ancestor of `main`. The owner closes those notes with `family inbox close`.
- Traces: they are per task and leave with `family done`.
