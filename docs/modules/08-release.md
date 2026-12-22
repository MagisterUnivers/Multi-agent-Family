# Module 8 — CI and the v0 release

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built; the tag and the branch protection are the owner's** · Branch: `module/08-release`

## Goal

`main` is guarded by CI, and v0 is released: every module built, the live checks moved to real tasks.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **CI runs `scripts/check.sh`** on every pull request into `main` and every push to it (`.github/workflows/check.yml`), on Ubuntu with Python 3.12 and the pinned Claude Code CLI for `claude plugin validate` | the same checks as on the owner's machine, so CI and local never disagree |
| D2 | **Pinned versions**: every action by its commit SHA (the tag as a comment), the Claude Code CLI by its exact version, the runner by its image name | a moved tag or a new release cannot change what CI runs |
| D3 | **In CI an unsigned plugin fails** (`FAMILY_REQUIRE_SIGNED=1`, or a run whose base is `main`), not only on `main`; `check.sh` verifies the signature with `ssh-keygen -Y verify` against `allowed_signers`, so a fresh manifest with a copied or forged `.sig` fails too | a pull request into `main` is about to become what grantees install |
| D4 | CI gets `contents: read` only and no secrets | it checks; it never signs, publishes or comments |
| D5 | **The Bash hole** of the roadmap's module 8 was closed in module 3 (the command guard) | the owner's choice to close it as soon as a child had a shell |
| D6 | **No `version` in `plugin.json` yet**: v0 is a git tag (`v0.1.0`) on `main`; grantees keep installing from `main` and every signed merge is a new version for them (auto-update is off by default: module 28) | the repo rule: no version until the family is stable; the tag marks the release without freezing updates |

## Release steps (the owner)

1. Merge the module PRs in order: #8, #9, #10, #11, #12, #13, then this one. Each carries its own signature; the last merge's is the one on `main`.
2. On `main`: `scripts/check.sh` passes and CI is green.
3. Tag: `git tag -a v0.1.0 -m "v0.1.0: the whole family"` and `git push origin v0.1.0`.
4. In the repository settings, protect `main`: require the `check` job to pass before merging.

## Live checks on real data

Collected from the module specs; each is checked on a real task and ticked in its spec.

- [ ] module 1: `status` and `resume` from a new session
- [ ] module 2: a plan in a real front-end project (portfolio-production) accepted without a rewrite
- [ ] module 3: Mom → planner → go → coder → tester finishes the `family doctor` task; the inbox holds a note per failure
- [ ] module 4: the tester catches a planted bug and the fix round makes it pass
- [ ] module 5: the reviewer → coder loop works and stops after two rounds
- [ ] module 5b: a real failure becomes a PR the owner merges
- [ ] module 6: a subagent can use Claude in Chrome; a `node-id` link opens the right layer; a screen built 1:1 with tokens
- [ ] module 7: `/family:mom auto` finishes a real task with one go
- [ ] module 8: a grantee installs the release on another machine; CI blocks an unsigned pull request

## Files this module adds or changes

```
.github/workflows/check.yml             CI
scripts/check.sh                        verifies the owner's signature; FAMILY_REQUIRE_SIGNED=1 or a CI run into main makes a stale or unsigned manifest fail
CHANGELOG.md                            v0.1.0
ROADMAP.md, README.md, CLAUDE.md        v0 built, six children, CI
plugin.json, marketplace.json           the improver in the descriptions
skills/mom/SKILL.md                     the improver in the description
agents/tester.md, templates/test-report.md, design docs   design/screens dropped: Figma links instead
docs/modules/08-release.md              this file
lib/roles.py, hooks/write_guard.py, bin/family, agents, templates, SKILL.md   the release review fixes below
```

## Fixes from the release review

A fresh review of the whole stack (modules 3 to 8 together) found these; they are fixed here, in the module that releases the family, rather than in seven re-signed branches.

| Module | Fix |
|---|---|
| 3 (command guard) | What a child adds to a stack.md command may not hold globs, variables or `~` (the guard reads the text before the shell expands it), nor point outside the project or into `.git` / `.claude`; `report` rejects a coder whose change touched `.git` or `.claude`; a folder in the plan's Files covers the files in it |
| 3 (inbox) | A denial note keeps the program's name only, never a `VAR=value` in front of it; a grantee's `inbox.md` drops every path |
| 3 (coder) | After a fix loop hit its limit and the human resumed, the coder's brief still carries the tester's or reviewer's report |
| 4 (tester) | Output, coverage and cache flags (`-o`, `--output-file`, `--outputFile`, `--coverage…`) and prettier's `-w` are write flags; `-u` groups no longer catch Go's `-run`; checking roles may not pass `--reporter`, `--globalSetup`, `--root` and other loaders; `.family` is matched without case. "None, all requirements pass." is an empty Failures; a requirement's result is the word in its own segment (`- R1 — pass — how`), else the last one |
| 5 (reviewer) | A bulleted finding with a known severity counts like a numbered one |
| 5b (improver) | A proposal may not name a protected file by its bare name (`check.sh`, `../hooks/write_guard.py`); the grantee leak check matches whole words, the project's absolute path, and skips generic one-word folder names; on `needs-human` or `blocked` Mom shows the proposal or reason and closes the task |
| docs | ROADMAP status marks and module rows, README prerequisites and the grantee path of `improve`, manifest descriptions, the tester's result format, the design template's token paths |
