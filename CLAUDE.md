# Working on multi-agent-family

This repo is a Claude Code plugin marketplace with one plugin, `family`: the skill `/family:mom` orchestrates five child agents (`family:planner`, `family:designer`, `family:coder`, `family:tester`, `family:reviewer`).
The plan lives in `ROADMAP.md`; each module has a spec in `docs/modules/`.

## Rules

- Everything in the repo is written in English: code, prompts, templates, docs, commit messages.
- One module = one branch (`module/NN-name`) = one PR into `main`. Write or update the module spec in `docs/modules/` first, then build it.
- Commits by semantic blocks: `type(scope): summary`, with a body that says why.
- Run `scripts/check.sh` before every commit. It must pass.

## Layout

```
.claude-plugin/marketplace.json     the repo as marketplace "multi-agent-family"
plugins/family/                     the plugin that gets installed
  .claude-plugin/plugin.json
  agents/<role>.md                  child agents
  skills/mom/SKILL.md               Mom
  skills/mom/templates/             files Mom copies into .family/<task-id>/
scripts/check.sh                    validation
docs/modules/NN-name.md             module specs
```

## Writing agents and skills

- A child agent's `name` equals its file name; a skill's `name` equals its folder name.
- Every child agent has `disallowedTools: Agent`: only Mom hands out work.
- Never put `hooks`, `mcpServers` or `permissionMode` in an agent file: Claude Code ignores them for plugin agents. Hooks go to `plugins/family/hooks/hooks.json`, MCP servers to `plugins/family/.mcp.json`.
- `tools:` is the permission boundary. Give each role only what it needs; do not rely on the prompt to keep a role read-only.
- Refer to plugin files with `${CLAUDE_SKILL_DIR}` or `${CLAUDE_PLUGIN_ROOT}`, never with absolute paths. State that must survive updates goes to `${CLAUDE_PLUGIN_DATA}`.
- No `version` in `plugin.json` until the family is stable: a git-sourced install then updates on every commit.

## Testing changes

The plugin is installed on the dev machine from this folder (local-path marketplace), so edits load from here:

1. Edit files, run `scripts/check.sh`.
2. In a Claude Code session run `/reload-plugins` (or start a new session).
3. `/family:mom selftest` spawns every child and reports what each returned.

For a one-off run without the installed copy: `claude --plugin-dir plugins/family`.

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
