#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Write guard: a PreToolUse hook on Write, Edit, MultiEdit, NotebookEdit, Bash and the Claude in Chrome tools.

It keeps every family:<role> child inside the paths its role may write and the commands it
may run (lib/roles.py: the commands in .family/stack.md and read-only git) and,
as part of enforcing the Multi-agent Family license (LICENSE, section 4), denies every
write of a family child when the permission gate fails. The main session and agents that
are not family children are never touched.

Any error inside the guard denies the write of a family child: a bug must not open a hole.
"""
import sys

sys.dont_write_bytecode = True  # never leave caches inside the signed plugin

import json
import os
from pathlib import Path, PurePosixPath

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PLUGIN_ROOT / "security"), str(PLUGIN_ROOT / "lib")]

import gate  # noqa: E402
import inbox  # noqa: E402
import roles  # noqa: E402
import trace  # noqa: E402


class Denied(Exception):
    def __init__(self, message: str, note: str = ""):
        super().__init__(message)
        # a boundary the child hit, worth a note in the family inbox: what happened, without the command's
        # arguments (they can hold secrets)
        self.note = note


def decide(event: dict) -> None:
    """Returns when the write may go ahead; raises Denied otherwise."""
    agent = str(event.get("agent_type") or "")
    if not agent.startswith("family:"):
        return
    role = agent.split(":", 1)[1]
    if role not in roles.ROLES:
        raise Denied(f"{agent} is not a family role the write guard knows, so it may write nothing.")
    try:
        gate.check()
    except gate.GateError as err:
        raise Denied(f"{err} {gate.HOW_TO_ASK}{gate.this_machine()}")
    tool_input = event.get("tool_input") or {}
    cwd = Path(event.get("cwd") or os.getcwd())
    tool = str(event.get("tool_name") or "")
    if tool.startswith(roles.BROWSER_PREFIX):
        why = roles.may_browse(role, tool[len(roles.BROWSER_PREFIX):], tool_input)
        if why:
            raise Denied(f"family browser guard: {agent} may not use {tool}: {why}. (agent_type={agent})",
                         note=f"{agent} used {tool}: {why}")
        return
    if event.get("tool_name") == "Bash":
        stack = roles.family_root(cwd) / roles.FAMILY / "stack.md"  # a worktree's commands are its project's
        allowed = roles.stack_commands(stack.read_text(), role) if stack.is_file() else []
        why = roles.may_run(role, str(tool_input.get("command") or ""), allowed)
        if why:
            # the program only: no arguments, and no VAR=value in front of it (that is where secrets sit)
            first = next((w for w in str(tool_input.get("command") or "").split() if "=" not in w), "?")
            raise Denied(f"family command guard: {agent} may not run `{tool_input.get('command')}`: {why}. "
                         f"(agent_type={agent})", note=f"{agent} ran `{first} …`: {why}")
        return
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        raise Denied("The write names no file, so the write guard cannot allow it.")
    root = roles.project_root(cwd)
    path = Path(target) if os.path.isabs(target) else cwd / target
    real = Path(os.path.realpath(path))
    family = roles.family_root(cwd)
    if family != root and Path(os.path.realpath(family / roles.FAMILY)) in (real, *real.parents):
        root = family  # a child in a worktree writes its task files in the main copy's .family/
    try:
        rel = PurePosixPath(real.relative_to(root).as_posix())
    except ValueError:
        raise Denied(f"family write guard: {agent} may not write {real}: it is outside the project {root}.",
                     note=f"{agent} wrote outside the project")
    if not roles.may_write(role, rel):
        selftest = rel.name.startswith("selftest-from-")  # the selftest's deliberate forbidden write
        raise Denied(f"family write guard: {agent} may not write {rel}. "
                     f"It may write only: {roles.where(role)}. (agent_type={agent})",
                     note="" if selftest else f"{agent} wrote {rel}, outside {roles.where(role)}")
    if roles.is_family_repo(root) and (roles.protected(rel) or roles.protected(roles.in_part_worktree(rel) or rel)):
        raise Denied(f"family write guard: {agent} may not write {rel}: in the family's own repo the license, "
                     f"the protection and its checks are changed only by the owner, by hand. (agent_type={agent})",
                     note=f"{agent} tried to write the protected {rel}")


def main() -> int:
    try:
        event = json.load(sys.stdin)
        decide(event)
        return 0
    except Denied as err:
        reason = str(err)
        root = roles.family_root(Path(event.get("cwd") or os.getcwd()))
        role = str(event.get("agent_type") or "").split(":", 1)[-1]
        if err.note:
            inbox.add("guard-denial", err.note, project=root.name, role=role)
        try:  # the trace of a denial must never turn it into a crash that lets the write through
            tool = str(event.get("tool_name") or "")
            trace.add(root, "tool", role=role, tool=tool, target=trace.target(tool, event.get("tool_input"), root),
                      ok=False, denied=True, error=trace.error_line(err.note or reason))
        except Exception:  # noqa: BLE001
            pass
    except Exception as err:  # unreadable input, or a bug past the family:* check: deny
        reason = f"The family write guard failed ({type(err).__name__}: {err}), so the write is denied."
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
