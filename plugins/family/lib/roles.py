#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""The family's roles and the files each one may write.

Shared by the write guard (hooks/write_guard.py) and the family CLI (bin/family), so the
paths a child is told to write and the paths the guard lets it write never drift apart.
All paths here are relative to the project root, with symlinks and '..' already resolved.
"""
import subprocess
from pathlib import Path, PurePosixPath

ROLES = ("planner", "designer", "coder", "tester", "reviewer")
FAMILY = ".family"

# Hand-off files a role writes at the root of a task folder; a trailing "/" means a folder.
OUTPUTS = {
    "planner": ("plan.md",),
    "designer": ("design/",),
    "coder": ("changes.md",),
    "tester": ("test-report.md",),
    "reviewer": ("review.md",),
}
# The file that must exist when a role reports its work as finished.
MAIN_OUTPUT = {
    "planner": "plan.md",
    "designer": "design/design.md",
    "coder": "changes.md",
    "tester": "test-report.md",
    "reviewer": "review.md",
}
# Files a role reads at the root of a task folder, in this order, when they exist.
INPUTS = {
    "planner": ("brief.md",),
    "designer": ("brief.md", "plan.md"),
    "coder": ("brief.md", "plan.md", "design/"),
    "tester": ("brief.md", "plan.md", "design/", "changes.md"),
    "reviewer": ("brief.md", "plan.md", "changes.md", "test-report.md"),
}
STATUSES = ("done", "blocked", "needs-human")
# Verdicts that send a task back to the coder.
VERDICTS = {"tester": ("fail",), "reviewer": ("changes",)}
# Sections a planner's plan.md must have, in this order, and those of stack.md.
PLAN_SECTIONS = ("Requirements", "Out of scope", "Options", "Decision", "Steps", "Files", "Risks", "Checks")
STACK_SECTIONS = ("Runtime and package manager", "Framework", "Language", "Styling", "UI building blocks",
                  "Commands", "Conventions", "Style policy")
# Files at the project root whose change makes stack.md stale.
STACK_MANIFESTS = ("package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb",
                   "pnpm-workspace.yaml", "tsconfig.json")
STACK_CONFIGS = tuple(f"{tool}.config.{ext}" for tool in ("next", "nuxt", "vite", "astro", "svelte", "tailwind", "postcss")
                      for ext in ("js", "mjs", "cjs", "ts", "mts"))
# Folders no child ever writes, the coder included: git internals and Claude Code's own settings.
NEVER = (".git", ".claude")


def project_root(cwd) -> Path:
    """The git top level of cwd (the worktree's, in a worktree), or cwd itself outside git."""
    try:
        out = subprocess.run(["git", "-C", str(cwd), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip()).resolve()
    except (OSError, subprocess.SubprocessError):
        pass
    return Path(cwd).resolve()


def statuses(role: str) -> tuple:
    return STATUSES + VERDICTS.get(role, ())


def _in_task(role: str, parts: tuple) -> bool:
    """parts: a path inside one task folder."""
    if len(parts) > 1 and parts[0] == role:
        return True
    for out in OUTPUTS[role]:
        if out.endswith("/"):
            if len(parts) > 1 and parts[0] == out[:-1]:
                return True
        elif parts == (out,):
            return True
    return False


def may_write(role: str, rel: PurePosixPath) -> bool:
    """Whether a family child in this role may write the file at rel (relative to the project root)."""
    if role not in ROLES:
        return False
    parts = rel.parts
    if not parts or parts[0] in ("..", "/") or parts[0] in NEVER:
        return False
    if parts[0] != FAMILY:
        return role == "coder"
    rest = parts[1:]
    if role == "planner" and rest == ("stack.md",):
        return True
    if len(rest) >= 3 and rest[0] == "roles":
        return rest[1] == role
    if len(rest) >= 3 and rest[0] == "tasks":
        return _in_task(role, rest[2:])
    return False


def where(role: str) -> str:
    """Where a role may write, for denial messages and briefs."""
    places = [f"{FAMILY}/roles/{role}/", f"{FAMILY}/tasks/<task>/{role}/"]
    places += [f"{FAMILY}/tasks/<task>/{out}" for out in OUTPUTS[role]]
    if role == "planner":
        places.append(f"{FAMILY}/stack.md")
    if role == "coder":
        places.append("project files outside .family/, .git/ and .claude/")
    return ", ".join(places)
