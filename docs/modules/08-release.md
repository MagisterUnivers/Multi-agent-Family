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
| D6 | **No `version` in `plugin.json` yet**: v0 is a git tag (`v0.1.0`) on `main`; grantees keep installing from `main` and update on every signed merge | the repo rule: no version until the family is stable; the tag marks the release without freezing updates |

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
```
