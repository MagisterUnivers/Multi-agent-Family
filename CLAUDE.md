# Working on multi-agent-family

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

This repo is a Claude Code plugin marketplace with one plugin, `family`: the skill `/family:mom` orchestrates six child agents (`family:planner`, `family:designer`, `family:coder`, `family:tester`, `family:reviewer`, `family:improver`).
The plan lives in `ROADMAP.md`; each module has a spec in `docs/modules/`.

## Rules

- Everything in the repo is written in English: code, prompts, templates, docs, commit messages.
- One module = one branch (`module/NN-name`) = one PR into `main`. Write or update the module spec in `docs/modules/` first, then build it.
- Commits by semantic blocks: `type(scope): summary`, with a body that says why.
- Run `scripts/check.sh` before every commit. It must pass.

## Ownership

The project is proprietary (see `LICENSE`): © 2026 Andrii Shaposhnikov, all rights reserved; use needs his written permission.
- Every new script or code file starts with the copyright header used in `scripts/check.sh`.
- Every new doc in `docs/` and every top-level `.md` carries the ownership notice under its title.
- Agent and skill files carry the one-line ownership marker right under their frontmatter (it stays in any copied prompt). Templates carry nothing: they are copied into other people's projects.
- `scripts/check.sh` enforces all of this.

## Permission gate

The family runs only with a signed permission ID (`~/.claude/family/permission.txt` + `.sig`) and, for everyone but the owner, on an unmodified copy. See `docs/modules/00b-permission-gate.md`.
- The owner's family signing key lives in `~/.family-owner/` and never enters the repo. Never print, copy or move it. It has a passphrase: the scripts sign through ssh-agent, and if the key is not loaded they stop and say to run `ssh-add --apple-use-keychain ~/.family-owner/signing_key` (the owner does that, Claude never types the passphrase).
- **Before every merge into `main`, run `scripts/sign-release.sh` and commit `plugins/family/security/INTEGRITY*` as the last commit.** Grantees install from `main`; an unsigned change stops the family for all of them. `check.sh` verifies the owner's signature: it warns on a branch and fails on `main` and in CI (`.github/workflows/check.yml`, every pull request into `main`).
- New permission IDs: `scripts/issue-permission.sh --grantee "<name>" --github <login> --machine <id> [--machine <id>] --scope use --expires <date>`; a permission works only on the machines it lists. `--email` and `--notes` go only into the owner's registry. Revoke by adding the ID to `plugins/family/security/revoked.txt`; after a leak follow `docs/runbooks/leak-response.md`.
- The license is checked in three places that share no code on purpose: `gate.check()`, `independent_check()` in the write guard, `second_look()` in the CLI. Never merge them (module 29).
- Permission files, keys and the registry never enter git: `.gitignore` covers them and `check.sh` fails if one is force-added.

## Layout

```
.claude-plugin/marketplace.json     the repo as marketplace "multi-agent-family"
plugins/family/                     the plugin that gets installed
  .claude-plugin/plugin.json
  agents/<role>.md                  child agents
  skills/mom/SKILL.md               Mom: the judgement (task, route, briefs, reports)
  skills/mom/templates/             files the CLI copies into .family/
  bin/family                        the CLI behind Mom: folders, task state, report checks
  lib/roles.py                      roles and the paths each may write (CLI + write guard)
  lib/values.py                     the Values table: sources, coverage, the tester's results (module 31)
  lib/measure.py                    measuring a page on localhost: the call, the script, the record (module 24)
  lib/leaks.py                      the project's secrets: which values, finding them, cleaning a text (module 30)
  lib/inbox.py, lib/trace.py        the family inbox and the tracer
  hooks/hooks.json, write_guard.py  the spawn gate and the write guard; trace_hook.py, the tracer's hook; measure_hook.py, what the page answered
  security/                         permission gate, signers, revocations, INTEGRITY
scripts/check.sh                    validation; runs the unit tests in scripts/test_*.py
docs/modules/NN-name.md             module specs
docs/runbooks/                      what the owner does when something goes wrong
```

## Writing agents and skills

- A child agent's `name` equals its file name; a skill's `name` equals its folder name.
- Every child agent has `disallowedTools: Agent`: only Mom hands out work.
- Never put `hooks`, `mcpServers` or `permissionMode` in an agent file: Claude Code ignores them for plugin agents. Hooks go to `plugins/family/hooks/hooks.json`, MCP servers to `plugins/family/.mcp.json`.
- `tools:` is the permission boundary. Give each role only what it needs; do not rely on the prompt to keep a role read-only.
- Refer to plugin files with `${CLAUDE_SKILL_DIR}` or `${CLAUDE_PLUGIN_ROOT}`, never with absolute paths. State that must survive updates goes to `${CLAUDE_PLUGIN_DATA}`.
- No `version` in `plugin.json` until the family is stable: for a git-sourced install every commit is then a new version. It arrives by itself only when the user turned auto-update on; otherwise Mom's version check says so (module 28).

## Testing changes

The plugin is installed on the dev machine from this folder (local-path marketplace), so edits load from here:

1. Edit files, run `scripts/check.sh`.
2. In a Claude Code session run `/reload-plugins` (or start a new session).
3. `/family:mom selftest` spawns every child and reports what each returned.

For a one-off run without the installed copy: `claude --plugin-dir plugins/family`.

A manual trial in a throwaway project writes to the owner's inbox and traces, and the improver then learns from it. Give trials a permission folder of their own: copy `permission.txt` and `permission.txt.sig` from `~/.claude/family/` to a folder outside every repo, and start `claude` with `FAMILY_PERMISSION_DIR=<that folder>`.

## GitHub

The repo belongs to the personal account `MagisterUnivers`; the machine's active `gh` account may be a different one.
A fresh clone needs this in its local git config (never global):

```bash
git config --local user.name "<personal name>"
git config --local user.email "<personal email>"
git config --local credential.helper ''
git config --local --add credential.helper '!f(){ test "$1" = get || exit 0; echo username=MagisterUnivers; echo password=$(gh auth token --user MagisterUnivers); }; f'
```

Run `gh` commands for this repo as `GH_TOKEN=$(gh auth token --user MagisterUnivers) gh …`.
