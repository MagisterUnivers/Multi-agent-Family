#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""PostToolUse of the browser's JavaScript tool (module 24): records what the page answered to the tester's
measure(…), so the CLI never takes a measured number on the tester's word. It blocks nothing and prints nothing."""
import sys

sys.dont_write_bytecode = True  # never leave caches inside the signed plugin

import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PLUGIN_ROOT / "security"), str(PLUGIN_ROOT / "lib")]

import measure  # noqa: E402
import roles  # noqa: E402
import trace  # noqa: E402


def main() -> int:
    try:
        event = json.load(sys.stdin)
        if event.get("agent_type") == "family:tester":
            root = roles.family_root(Path(event.get("cwd") or os.getcwd()))
            folder = root / roles.FAMILY / "tasks" / str(trace.current(root).get("task") or "")
            found = measure.answer(event.get("tool_response"))
            if found and (folder / "status.json").is_file():
                measure.record(folder, found)
    except Exception:  # noqa: BLE001 - without a record the CLI says "not measured": nothing passes by accident
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
