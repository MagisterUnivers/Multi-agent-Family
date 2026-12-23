# Module 28 — Version check: Mom knows when her copy is old or the permission is revoked

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/28-version-check`

## Goal

A grantee who installed the plugin does not learn about a new version. Claude Code leaves auto-update off for third-party marketplaces, and the integrity check only proves that a copy is the owner's, not that it is the latest: an old signed copy passes it forever. The revocation list travels inside the plugin, so a revoked grantee who never updates is never stopped.

The owner's question: should every request compare the copy with the repo 1:1? Once per start of Mom is enough: an update in the middle of a task would plan by one set of rules and review by another.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **Once per start.** `gate.py session` fetches `INTEGRITY`, `INTEGRITY.sig` and `revoked.txt` from `main` on GitHub. The spawn hook and the CLI stay local | the manifest holds the hash of every plugin file, so comparing it is the 1:1 check, at the cost of three small files |
| D2 | **What is fetched counts only with the owner's signature**, and `revoked.txt` only when its hash is the one in that manifest | a proxy or a wrong address can hide an update, never invent a version or a revocation |
| D3 | **The manifest says when it was signed**: `scripts/sign-release.sh` writes `# released <UTC time>` as its first line. A copy is old only when the released one is newer and its files differ | a hash alone has no order: a branch signed after `main`, or GitHub's five-minute cache right after an update, would look like an old copy |
| D4 | **An old copy is a question, not a stop.** The gate prints a ready message in English: both dates, the update commands, `/reload-plugins` and how to turn auto-update on. Mom shows it word for word, once in a conversation. Before a new task she then asks: update now or go on. On a yes she runs the commands, and the human reloads the plugin | the human decides when their tool changes; a running task ends on the version it began on. A family run from a folder (`git pull`) changes under a running task all the same: in 82 runs with the version swapped at every step, from two older versions, every task finished, at the cost of one rejected report at most (2026-12-23). A fixed text cannot lose a command, as a retold one can |
| D5 | **A revoked permission stops at the next start**, whatever the copy's age | this is what the revocation list is for |
| D6 | **No answer from GitHub never stops a run**: `version: not checked`, and Mom goes on, at most 5 seconds later | the family must work offline |
| D7 | **The request is disclosed and says nothing about the human**: a plain download of public files, no ID, no machine, no project | the family never makes a hidden network call (module 00b) |
| D8 | `/family:mom update` checks and updates on request; the README has the commands and how to turn auto-update on. Mom never changes that setting herself | auto-update is the human's setting |

## What it cannot do

Someone who blocks the network keeps an old copy and a revoked permission working until the permission expires. Give permissions an expiry date; an activation server (module 00b) is a different design.

## Files this module adds or changes

- `plugins/family/security/gate.py`: the fetch, the comparison, the `version:` line of `session`.
- `scripts/sign-release.sh`, `scripts/check.sh`: the `# released` line.
- `plugins/family/skills/mom/SKILL.md`: what Mom does with the `version:` line, and `update`.
- `scripts/issue-permission.sh`: tells the owner what to send with the two files.
- `README.md`, `docs/modules/00b-permission-gate.md`, `docs/modules/08-release.md`, `CLAUDE.md`: updates were described as automatic, and the gate as offline only.
- `scripts/testkit.py`, `scripts/test_gate.py`.

## Done when

- [x] an old copy prints the whole message; a clone gets `git pull` instead, without the auto-update line
- [x] an old copy, the current one and one newer than `main` are told apart
- [x] a permission revoked on `main` is refused by a copy that does not know it yet, and no token is issued
- [x] a manifest or a revocation list the owner did not sign is ignored
- [x] without an answer the session starts and says so
- [x] the spawn hook and `gate.py check` make no request
- [x] `scripts/check.sh` passes
- [ ] on a grantee's machine: Mom offers the update, installs it, and the next start says current

## Out of scope

- Updating without asking.
- Telling people who already have a copy from before this module: it has no check, so the owner writes to them once.
