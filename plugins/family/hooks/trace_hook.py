#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""The tracer's hook (modules 11 and 12): SubagentStop, Stop, PostToolUse, PostToolUseFailure.

Always, in a project with .family/: at a family child's end, its tokens, turns, time and every
tool call, read once from its transcript; at the end of Mom's turns while a task is current,
her session's tokens. In debug mode (.family/debug) also: a copy of each child's transcript
and of Mom's (appended from where the last copy ended), and Mom's own tool calls as they
happen (the children's come from their transcripts). lib/trace.py says what an event may
hold. It never blocks or changes anything: whatever happens, it prints nothing and exits 0.
"""
import sys

sys.dont_write_bytecode = True  # never leave caches inside the signed plugin

import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PLUGIN_ROOT / "security"), str(PLUGIN_ROOT / "lib")]

import roles  # noqa: E402
import trace  # noqa: E402


def role_of(event: dict) -> str:
    agent = str(event.get("agent_type") or "")
    if not agent:
        return "mom"
    return agent.split(":", 1)[1] if agent.startswith("family:") else agent


def allowed_commands(root: Path) -> list:
    stack = root / roles.FAMILY / "stack.md"
    return roles.stack_commands(stack.read_text()) if stack.is_file() else []


def record(event: dict) -> None:
    root = roles.family_root(Path(event.get("cwd") or os.getcwd()))  # a part coder's worktree traces to its task
    if not trace.active(root):
        return
    name = event.get("hook_event_name")
    family_child = str(event.get("agent_type") or "").startswith("family:")
    if name in ("PostToolUse", "PostToolUseFailure"):
        if not trace.enabled(root) or family_child:
            return  # debug only; a child's calls come from its transcript at its end
        tool = str(event.get("tool_name") or "")
        allowed = allowed_commands(root)
        fields = {"tool": tool, "target": trace.target(tool, event.get("tool_input"), root, allowed),
                  "ms": event.get("duration_ms")}
        if name == "PostToolUse":
            fields.update(ok=True, out=trace.size(event.get("tool_response")))
        else:
            error = str(event.get("error") or "")
            if any(mark in error for mark in trace.GUARD_DENIAL):
                return  # the write guard recorded its own denial
            fields.update(ok=False, error=trace.error_line(error), interrupted=event.get("is_interrupt") or None)
        trace.add(root, "tool", role=role_of(event), **fields)
    elif name == "SubagentStop" and family_child:
        path, role = str(event.get("agent_transcript_path") or ""), role_of(event)
        found = trace.read_transcript(path, root, allowed_commands(root))
        for call in found.pop("calls", []):
            trace.add(root, "tool", role=role, source="transcript", **call)
        trace.add(root, "child", role=role, agent=str(event.get("agent_type") or ""), **found)
        trace.copy_transcript(root, path, f"{role}-{event.get('agent_id') or 'agent'}")
    elif name == "Stop" and trace.current(root).get("task"):
        path = str(event.get("transcript_path") or "")
        used = trace.usage(path)
        used.pop("ms", None)
        trace.add(root, "mom-usage", role="mom", session=str(event.get("session_id") or ""), **used)
        trace.copy_transcript(root, path, f"mom-{event.get('session_id') or 'session'}")
        task = trace.current(root).get("task")
        try:
            state = json.loads((root / roles.FAMILY / "tasks" / task / "status.json").read_text()).get("state")
        except (OSError, ValueError, TypeError):
            state = None
        if state in (None, "finished", "paused"):  # her last turn of the task is counted: stop reading her transcript
            (root / roles.FAMILY / trace.CURRENT).unlink(missing_ok=True)


def main() -> int:
    try:
        record(json.load(sys.stdin))
    except Exception:  # noqa: BLE001 - tracing must never get in the way
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
