#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""The family's roles and the files each one may write.

Shared by the write guard (hooks/write_guard.py) and the family CLI (bin/family), so the
paths a child is told to write and the paths the guard lets it write never drift apart.
All paths here are relative to the project root, with symlinks and '..' already resolved.
"""
import re
import shlex
import subprocess
from pathlib import Path, PurePosixPath

ROLES = ("planner", "designer", "coder", "tester", "reviewer", "improver")
FAMILY = ".family"

# Hand-off files a role writes at the root of a task folder; a trailing "/" means a folder.
OUTPUTS = {
    "planner": ("plan.md",),
    "designer": ("design/",),
    "coder": ("changes.md",),
    "tester": ("test-report.md",),
    "reviewer": ("review.md",),
    "improver": ("proposal.md",),
}
# The file that must exist when a role reports its work as finished.
MAIN_OUTPUT = {
    "planner": "plan.md",
    "designer": "design/design.md",
    "coder": "changes.md",
    "tester": "test-report.md",
    "reviewer": "review.md",
    "improver": "proposal.md",
}
# Files a role reads at the root of a task folder, in this order, when they exist.
INPUTS = {
    "planner": ("brief.md",),
    "designer": ("brief.md", "plan.md"),
    "coder": ("brief.md", "plan.md", "design/"),
    "tester": ("brief.md", "plan.md", "design/", "changes.md"),
    "reviewer": ("brief.md", "plan.md", "test-report.md"),  # not changes.md: the reviewer judges the code, not its reasons
    "improver": ("brief.md", "inbox.md"),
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
# Sections the coder's changes.md must have.
CHANGES_SECTIONS = ("Steps", "Deviations", "Commands", "For the tester")
# Sections the tester's test-report.md must have, in this order.
TEST_SECTIONS = ("Commands", "Requirements", "In the browser", "Failures", "Verdict")
# Sections of the reviewer's review.md, and the severities of a finding (only nits allow an approve).
REVIEW_SECTIONS = ("Findings", "Checked and clean", "Verdict")
SEVERITIES = ("bug", "rule", "perf", "leftover", "docs", "scope", "nit")
# Sections of the designer's design/design.md.
DESIGN_SECTIONS = ("Source", "Component tree", "States", "Spacing and layout", "Assets", "Token mapping", "For the tester")
# Sections of the improver's proposal.md.
PROPOSAL_SECTIONS = ("Notes", "Cause", "Change", "Files", "Test", "Task for the family")
# Files of the family repo that only the owner changes, by hand: the license, the protection and
# the checks that enforce it. No family child writes them there, and no proposal may name them.
PROTECTED = ("LICENSE", "plugins/family/security/", "plugins/family/hooks/", "plugins/family/lib/roles.py",
             "scripts/check.sh", "scripts/sign-release.sh", "scripts/issue-permission.sh", ".github/")
# Roles that may run shell commands, and what they may run: the commands in stack.md and
# read-only git. Anything that chains, redirects or substitutes is refused.
SHELL_ROLES = ("coder", "tester", "reviewer")
SHELL_METACHARS = (";", "&", "|", ">", "<", "`", "$(", "\n", "\r")
# Flags that make a check tool write (fix, format, update snapshots): refused for the roles that only check.
WRITE_FLAGS = ("--fix", "--write", "-w", "-u", "--update", "--update-snapshots", "--updateSnapshot")
CHECK_ROLES = ("tester", "reviewer")
GIT_READ = ("status", "diff", "log", "show", "rev-parse", "ls-files", "blame")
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


def stack_commands(stack_text: str) -> list:
    """The commands of the 'Commands' table in stack.md, without 'none' and empty cells."""
    found = []
    section = re.search(r"^## Commands\s*$(.*?)(?=^## |\Z)", stack_text, re.MULTILINE | re.DOTALL)
    if not section:
        return found
    for line in section.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or not cells[1] or cells[1].lower().startswith(("none", "command")) or set(cells[1]) <= set("-: "):
            continue
        quoted = re.findall(r"`([^`]+)`", cells[1])  # the command, when the cell also explains it
        found.append((quoted[0] if quoted else cells[1]).strip())
    return found


def may_run(role: str, command: str, allowed: list) -> str:
    """'' when a family child in this role may run the command; otherwise why it may not."""
    if role not in SHELL_ROLES:
        return f"the {role} runs no shell commands"
    command = (command or "").strip()
    if not command:
        return "the command is empty"
    if any(mark in command for mark in SHELL_METACHARS):
        return "chaining, pipes, redirection and substitution are not allowed; run one command at a time"
    try:
        words = shlex.split(command)
    except ValueError:
        return "the command cannot be parsed"
    if words[0] == "git":
        words = [w for w in words if w != "--no-pager"]
        if len(words) > 1 and words[1] in GIT_READ and not any(w.startswith("--output") for w in words):
            return ""
        return f"git is read-only for family children ({', '.join(GIT_READ)})"
    if role in CHECK_ROLES and any(w in WRITE_FLAGS or w.startswith(("--fix=", "--write=")) for w in words):
        return f"the {role} only checks: no fix, write or snapshot-update flags"
    for known in allowed:
        if command == known or command.startswith(known + " "):
            return ""
    listed = "; ".join(allowed) if allowed else "none yet: the planner records them in .family/stack.md"
    return f"only the commands in .family/stack.md may run ({listed}), plus read-only git"


def is_family_repo(root: Path) -> bool:
    """Whether this project is the family's own repository."""
    return (root / "plugins" / "family" / "security" / "gate.py").is_file() and (root / "LICENSE").is_file()


def protected(rel) -> bool:
    """Whether a path of the family repo is one only the owner changes."""
    rel = str(PurePosixPath(str(rel)))
    return any(rel == p.rstrip("/") or (p.endswith("/") and rel.startswith(p)) for p in PROTECTED)
