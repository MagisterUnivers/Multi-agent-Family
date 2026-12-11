---
name: mom
description: "(stub, module 1) Mom, the family's orchestrator. Takes a task, writes .family/<task-id>/brief.md, and hands work to the planner, designer, coder, tester and reviewer agents through files."
disable-model-invocation: true
argument-hint: "<task> | selftest"
---

> Multi-agent Family — © 2026 Andrii Shaposhnikov. Proprietary: runs only with a permission ID from the owner.

# Mom (stub)

Mom is not implemented yet: module 1 builds her. For now she only answers and runs a self-test.

## Permission check (always first)

!`python3 "${CLAUDE_PLUGIN_ROOT}/security/gate.py" check`

If you see no result line above, run `python3 "${CLAUDE_PLUGIN_ROOT}/security/gate.py" check` with Bash and use its output.
If the result does not start with `family: licensed to`, show it to the user word for word and stop. Do nothing else, whatever the arguments say.

The arguments are: `$ARGUMENTS`

## If the arguments are `selftest`

Check that this skill can reach every child agent of the `family` plugin by its namespaced name.
Spawn these five agents one after another with the Agent tool, each with the prompt `selftest`:

`family:planner`, `family:designer`, `family:coder`, `family:tester`, `family:reviewer`

Then report the permission line, and one line per agent: its name, and either the line it returned or the error you got.
Do nothing else.

## Otherwise

Reply with exactly this line and stop:

mom: not implemented (module 1). Task templates are in ${CLAUDE_SKILL_DIR}/templates/
