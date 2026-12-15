#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Trace hook (module 11): PostToolUse, PostToolUseFailure, SubagentStop and Stop.

hooks.json runs it only while the session's project has .family/debug. It records every
tool call of Mom and the children, each child's tokens at its end, and Mom's session
tokens at the end of each turn (lib/trace.py says what an event may hold). It never blocks
or changes anything: whatever happens, it prints nothing and exits 0.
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

GUARD_DENIAL = ("family write guard", "family command guard", "family browser guard", "write guard failed")


def role_of(event: dict) -> str:
    agent = str(event.get("agent_type") or "")
    if not agent:
        return "mom"
    return agent.split(":", 1)[1] if agent.startswith("family:") else agent


def record(event: dict) -> None:
    root = roles.project_root(Path(event.get("cwd") or os.getcwd()))
    if not trace.enabled(root):
        return
    name = event.get("hook_event_name")
    if name in ("PostToolUse", "PostToolUseFailure"):
        tool = str(event.get("tool_name") or "")
        stack = root / roles.FAMILY / "stack.md"
        allowed = roles.stack_commands(stack.read_text()) if stack.is_file() else []
        fields = {"tool": tool, "target": trace.target(tool, event.get("tool_input"), root, allowed),
                  "ms": event.get("duration_ms")}
        if name == "PostToolUse":
            fields.update(ok=True, out=trace.size(event.get("tool_response")))
        else:
            error = str(event.get("error") or "")
            if any(mark in error for mark in GUARD_DENIAL):
                return  # the write guard recorded its own denial
            fields.update(ok=False, error=trace.error_line(error), interrupted=event.get("is_interrupt") or None)
        trace.add(root, "tool", role=role_of(event), **fields)
    elif name == "SubagentStop":
        used = trace.usage(str(event.get("agent_transcript_path") or ""))
        trace.add(root, "child", role=role_of(event), agent=str(event.get("agent_type") or ""), **used)
    elif name == "Stop":
        used = trace.usage(str(event.get("transcript_path") or ""))
        used.pop("ms", None)
        trace.add(root, "mom-usage", role="mom", session=str(event.get("session_id") or ""), **used)


def main() -> int:
    try:
        record(json.load(sys.stdin))
    except Exception:  # noqa: BLE001 - tracing must never get in the way
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
