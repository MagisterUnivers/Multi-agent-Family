#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Write guard: a PreToolUse hook on Write, Edit, MultiEdit and NotebookEdit.

It keeps every family:<role> child inside the paths its role may write (lib/roles.py) and,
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
import roles  # noqa: E402


class Denied(Exception):
    pass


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
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        raise Denied("The write names no file, so the write guard cannot allow it.")
    cwd = Path(event.get("cwd") or os.getcwd())
    root = roles.project_root(cwd)
    path = Path(target) if os.path.isabs(target) else cwd / target
    real = Path(os.path.realpath(path))
    try:
        rel = PurePosixPath(real.relative_to(root).as_posix())
    except ValueError:
        raise Denied(f"family write guard: {agent} may not write {real}: it is outside the project {root}.")
    if not roles.may_write(role, rel):
        raise Denied(f"family write guard: {agent} may not write {rel}. "
                     f"It may write only: {roles.where(role)}. (agent_type={agent})")


def main() -> int:
    try:
        event = json.load(sys.stdin)
        decide(event)
        return 0
    except Denied as err:
        reason = str(err)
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
