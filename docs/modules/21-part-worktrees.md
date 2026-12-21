# Module 21 — Part worktrees: the CLI cuts each part's copy from the task's own state

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/21-part-worktrees`

## Goal

A live run of a big plan (29 files, three parts) broke at every seam of module 18's parallel parts ([incident](../incidents/MODULE-18.md)):

- The Agent tool cut every part's worktree from `main`, not from the task's branch. Parts 2 and 3 saw the files they edit as missing and wrote them from scratch, and the merge could not have applied.
- The contracts were uncommitted in the main copy, so no worktree had them.
- No part could write its `changes-<n>.md` or its memory: the harness keeps an isolated agent inside its worktree.
- Two parts had to add CSS to one shared stylesheet, which was a contract, and contracts never change.
- One part had to delete a file, and no child can delete one.

Mom fixed it by hand with the owner. This module makes the family do it itself.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The CLI cuts each part's worktree**: `family brief … --part n` runs `git worktree add --detach` at `.family/worktrees/<task>/part-<n>` from the main copy's HEAD. It copies the main copy's uncommitted files (the contracts, and changes from before the senior) into the worktree and commits them there as the part's **base**. Mom spawns the part **without** `isolation`: the brief names the worktree as the part's copy of the project | the base is always the task's own state, contracts included, whatever branch the session started on |
| D2 | **Parts always run in parallel.** Module 18's one-after-another mode existed only because a worktree started from the last commit and lacked uncommitted changes; the base commit carries them now. `--dirty-ok` stays a question for the human, not a mode | one path, no special case |
| D3 | **`family report … --part n` takes no `--worktree`**: the CLI knows the path. Before it reads a part, it checks that the worktree's HEAD is still the base it cut; the merge diffs against that base | the merge applies exactly the part's work, or stops with a clear message |
| D4 | **The write guard lets the coder write inside `.family/worktrees/<task>/part-<n>/`**, never into its `.git` or `.claude`. Protected files of the family repo stay protected there. A part is not isolated, so it writes `changes-<n>.md` and its memory at the main copy's paths, as its brief says | the brief never names a path the part cannot reach |
| D5 | **Shared files**: `split.md` gets a `## Shared` section between Contracts and Parts. It lists the files several parts add to (a stylesheet, a barrel, an index), or says `none`. No part edits a shared file. Each part writes what it needs added to `coder/shared-<n>.md`, one `## \`path\`` heading per file. The senior adds them when it joins the parts | a contract is fixed before the parts and an append is not; the senior already owns the seams |
| D6 | **Deletions**: a coder, a whole one or a part, lists a file the plan removes as `- delete: \`path\`` in its changes file. When it reports done, the CLI deletes the file in the copy the coder worked in (the main copy or the part's worktree), before its checks. The path must be in the plan's Files, and for a part in its own files | no child has a delete tool, and the guard refuses `rm`: the CLI does it, and only where the plan allows |

## Files this module adds or changes

- `plugins/family/bin/family`: worktrees per part, the base check, `## Shared`, deletions, and no one-after-another mode.
- `plugins/family/lib/roles.py`: the coder may write inside a part's worktree; `SPLIT_SECTIONS` gains Shared.
- `plugins/family/hooks/write_guard.py`: protected files stay protected inside a worktree.
- `plugins/family/skills/mom/templates/split.md`, `changes.md`.
- `plugins/family/agents/coder.md`; `plugins/family/skills/mom/SKILL.md`.
- `scripts/test_family_cli.py`, `scripts/test_write_guard.py`.

## Done when

- [x] a part's worktree is cut by the CLI from HEAD plus the main copy's uncommitted files, contracts included
- [x] a dirty working copy still runs the parts in parallel
- [x] a part reports without `--worktree`; a worktree moved off its base is refused
- [x] the coder may write in its part's worktree, never in its `.git`
- [x] a split lists shared files; no part may edit one, and the senior's join may
- [x] a `delete:` line deletes a planned file, and nothing outside the plan
- [x] `scripts/check.sh` passes

## Out of scope

- Running the project's commands inside a part's worktree (it has no installed dependencies): the tester runs them on the merged result, as before.
