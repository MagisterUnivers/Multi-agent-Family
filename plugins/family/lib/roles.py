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

import measure

ROLES = ("planner", "designer", "coder", "tester", "reviewer", "improver")
FAMILY = ".family"

# Hand-off files a role writes at the root of a task folder; a trailing "/" means a folder.
OUTPUTS = {
    "planner": ("plan.md", "plan-answers.md"),  # its answers to the critic (module 19)
    "designer": ("design/",),
    "coder": ("changes.md", "split.md", "integration.md"),  # the senior coder's split and integration (module 18)
    "tester": ("test-report.md",),
    # also the plan's critic and arbiter (module 19), and the decider of the planner's questions (module 20)
    "reviewer": ("review.md", "plan-review.md", "arbitration.md", "decisions.md"),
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
    "coder": ("brief.md", "plan.md", "design/", "split.md"),
    "tester": ("brief.md", "plan.md", "design/", "changes.md", "split.md", "integration.md"),
    "reviewer": ("brief.md", "plan.md", "test-report.md"),  # not changes.md: the reviewer judges the code, not its reasons
    "improver": ("brief.md", "inbox.md", "traces.md"),
}
STATUSES = ("done", "blocked", "needs-human")
# Verdicts that send a task back to the coder.
VERDICTS = {"tester": ("fail",), "reviewer": ("changes",)}
# Sections a planner's plan.md must have, in this order, and those of stack.md.
PLAN_SECTIONS = ("Context", "Requirements", "Out of scope", "Reuse", "Options", "Decision", "Steps", "Files", "Risks",
                 "Checks", "Quality")
STACK_SECTIONS = ("Runtime and package manager", "Framework", "Language", "Styling", "UI building blocks",
                  "Commands", "Conventions", "Style policy")
# The planner's project maps in .family/project/ (module 15): where the rules, the design system and the
# content layer live, never their values. Each map and the sections it must have.
PROJECT = "project"
MAPS = {
    "rules.md": ("Rule files",),
    "design-system.md": ("Tokens", "Theme and global styles", "Shared components", "Icons and fonts"),
    "content.md": ("Source", "Schema", "Queries and fragments", "Composition"),
}
# Files that change the project's dependencies: a plan or a coder changes one only with the human's decision.
DEPENDENCY_MANIFESTS = ("package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb")
# Files at the project root whose change makes stack.md stale.
STACK_MANIFESTS = ("package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb",
                   "pnpm-workspace.yaml", "tsconfig.json")
STACK_CONFIGS = tuple(f"{tool}.config.{ext}" for tool in ("next", "nuxt", "vite", "astro", "svelte", "tailwind", "postcss")
                      for ext in ("js", "mjs", "cjs", "ts", "mts"))
# Sections the coder's changes.md must have.
CHANGES_SECTIONS = ("Steps", "Deviations", "Commands", "For the tester")
# Sections the tester's test-report.md must have, in this order.
TEST_SECTIONS = ("Commands", "Requirements", "In the browser", "Failures", "Verdict")
# The senior coder's split.md and integration.md, and a junior tester's test-report-<n>.md (module 18).
SPLIT_SECTIONS = ("Contracts", "Shared", "Parts")  # Shared: files several parts add to (module 21)
INTEGRATION_SECTIONS = ("Seams checked", "Fixed", "Left for the tester")
# The plan's critic, the planner's answers and the arbiter's rulings (module 19).
PLAN_REVIEW_SECTIONS = ("Comments",)
ANSWER_SECTIONS = ("Answers", "Upheld")
ARBITRATION_SECTIONS = ("Rulings",)
# The planner's questions have a kind; in auto mode a decider answers all but the critical ones (module 20).
QUESTION_KINDS = ("token", "component", "content", "dependency", "delete", "value", "scope", "other")
CRITICAL_KINDS = ("content", "dependency", "delete")
DECISION_SECTIONS = ("Decisions",)
TEST_PART_SECTIONS = ("Requirements", "Failures", "Verdict")
# The testers of one zone (module 24): their test-report-<zone>.md and its sections.
TEST_ZONES = ("ux", "style")
TEST_ZONE_SECTIONS = ("Checks", "Failures", "Verdict")
# Sections of the reviewer's review.md, and the severities of a finding (only nits allow an approve).
REVIEW_SECTIONS = ("Findings", "Quality", "Checked and clean", "Verdict")
SEVERITIES = ("bug", "rule", "perf", "leftover", "docs", "scope", "nit")
# Sections of the designer's design/design.md.
DESIGN_SECTIONS = ("Source", "Component tree", "States", "Values", "Assets", "Token mapping", "For the tester")
# Sections of the improver's proposal.md.
PROPOSAL_SECTIONS = ("Notes", "Cause", "Change", "Files", "Test", "Task for the family")
# Files of the family repo that only the owner changes, by hand: the license, the protection and
# the checks that enforce it. No family child writes them there, and no proposal may name them.
PROTECTED = ("LICENSE", "plugins/family/LICENSE", "plugins/family/security/", "plugins/family/hooks/",
             "plugins/family/lib/roles.py", "plugins/family/lib/inbox.py",  # they run inside the guard
             "plugins/family/lib/leaks.py", "plugins/family/lib/measure.py",
             "plugins/family/lib/trace.py",  # and in the trace hook: what the family records about itself
             "scripts/check.sh", "scripts/sign-release.sh", "scripts/issue-permission.sh", ".github/")
# The plugin's own folders, as a proposal may name them relative to the plugin.
PLUGIN_PREFIX = "plugins/family/"
PLUGIN_TOP = ("LICENSE", "security/", "hooks/", "lib/", "bin/", "agents/", "skills/", ".claude-plugin/")
# Roles that may run shell commands, and what they may run: the commands in stack.md and
# read-only git. Anything that chains, redirects or substitutes is refused.
SHELL_ROLES = ("coder", "tester", "reviewer")
CHECK_ROLES = ("tester", "reviewer")  # the roles that only check: stricter about what they add to a command
SHELL_METACHARS = (";", "&", "|", ">", "<", "`", "$(", "\n", "\r")
# Outside quotes also a subshell or a glob qualifier that runs code (zsh), and quotes with rules of their own.
UNQUOTED_METACHARS = SHELL_METACHARS + ("(", ")", "$'", '$"')
# Flags that make a check tool write (fix, format, update snapshots): refused for the roles that only check.
# Long options checked by name (also as --name=value); among short options, any group containing "u"
# (-u, -uw) updates snapshots in jest and vitest. Only arguments added to a stack.md command are checked.
WRITE_FLAGS = ("--fix", "--write", "--update", "--update-snapshot", "--update-snapshots", "--updateSnapshot",
               "--apply", "--apply-unsafe", "--output", "--output-file", "--outputFile", "--outputDir", "--outfile",
               "--out-file", "--outDir", "--out-dir", "--coverage", "--coverageDirectory", "--cache-location",
               "--cacheLocation", "--junit", "--json-file")
SHORT_WRITE_FLAGS = ("-o", "-w")  # eslint -o / prettier -w; -u is handled with its groups below
# Characters the shell expands in an argument (globs, variables, home): a guard that reads the text
# before the shell expands it cannot know where such an argument points, so they are refused.
SHELL_EXPANSIONS = ("$", "*", "?", "[", "~", "{")
# stack.md rows the checking roles may not run: an install rewrites the lock file, a dev server never ends.
NOT_FOR_CHECKS = ("install", "dev")
# Arguments that make a check tool load code of the checker's choosing: refused for the checking roles,
# like any argument that points into .family/, where they can write.
CONFIG_FLAGS = ("--config", "-c", "--require", "-r", "--plugin", "--loader", "--import", "--setupFiles",
                "--setupFilesAfterEnv", "--globalSetup", "--globalTeardown", "--reporter", "--reporters",
                "--resolver", "--testRunner", "--transform", "--environment", "--testEnvironment", "--root",
                "--rootDir", "--dir", "--rule", "--rulesdir", "--resolve-plugins-relative-to", "--parser")
GIT_READ = ("status", "diff", "log", "show", "rev-parse", "ls-files", "blame", "grep")
GIT_RUNS_A_PROGRAM = ("-O", "--open-files-in-pager", "--ext-diff", "--textconv")  # these start another program
# Folders no child ever writes, the coder included: git internals and Claude Code's own settings.
NEVER = (".git", ".claude")
ENV_EXAMPLES = ("example", "sample", "template", "dist")  # .env files without real values: .env.example, sample.env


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


def family_root(cwd) -> Path:
    """The project the family works in: the git top level, or, from a linked worktree (a part
    coder's own copy), the main copy whose .family/ holds the task."""
    top = project_root(cwd)
    if (top / FAMILY).is_dir():
        return top
    try:
        out = subprocess.run(["git", "-C", str(cwd), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                             capture_output=True, text=True, timeout=10)
        common = Path(out.stdout.strip()) if out.returncode == 0 and out.stdout.strip() else None
    except (OSError, subprocess.SubprocessError):
        common = None
    if common is not None and common.name == ".git" and (common.parent / FAMILY).is_dir():
        return common.parent.resolve()
    return top


def statuses(role: str) -> tuple:
    return STATUSES + VERDICTS.get(role, ())


def in_part_worktree(rel: PurePosixPath):
    """The path inside a part's worktree (.family/worktrees/<task>/part-<n>/<path>), or None (module 21): never its
    .git or .claude, nor a .family inside it."""
    parts = rel.parts
    if len(parts) < 5 or parts[0].casefold() != FAMILY or parts[1] != "worktrees" or not re.fullmatch(r"part-\d+", parts[3]):
        return None
    if parts[4].casefold() in NEVER or parts[4].casefold() == FAMILY or ".." in parts:
        return None
    return PurePosixPath(*parts[4:])


def _in_task(role: str, parts: tuple) -> bool:
    """parts: a path inside one task folder."""
    if len(parts) > 1 and parts[0] == role:
        return True
    if role == "coder" and len(parts) == 1 and re.fullmatch(r"changes-\d+\.md", parts[0]):
        return True  # a part's changes (module 13)
    if role == "tester" and len(parts) == 1 and re.fullmatch(rf"test-report-(\d+|{'|'.join(TEST_ZONES)})\.md", parts[0]):
        return True  # a junior tester's part (module 18) or zone (module 24)
    for out in OUTPUTS[role]:
        if out.endswith("/"):
            if len(parts) > 1 and parts[0] == out[:-1]:
                return True
        elif parts == (out,):
            return True
    return False


def is_env_file(name: str) -> bool:
    """Whether a file name is an .env file with the human's own values (module 30)."""
    name = name.casefold()
    return (name == ".envrc" or name.startswith(".env.") or name.endswith(".env")) \
        and not any(part in ENV_EXAMPLES for part in name.split("."))


def may_write(role: str, rel: PurePosixPath) -> bool:
    """Whether a family child in this role may write the file at rel (relative to the project root)."""
    if role not in ROLES:
        return False
    parts = rel.parts
    # macOS and Windows file systems ignore case: .GIT/ is .git/, .FAMILY/ is .family/
    first = parts[0].casefold() if parts else ""
    if not parts or first in ("..", "/") or first in NEVER or is_env_file(parts[-1]):
        return False
    if first != FAMILY:
        return role == "coder"
    rest = parts[1:]
    if role == "coder" and in_part_worktree(rel) is not None:
        return True
    if role == "planner" and (rest == ("stack.md",) or (len(rest) == 2 and rest[0] == PROJECT and rest[1] in MAPS)):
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
        places += [f"{FAMILY}/{PROJECT}/{name}" for name in MAPS]
    if role == "coder":
        places.append("project files outside .family/, .git/ and .claude/")
    return ", ".join(places)


def stack_commands(stack_text: str, role: str = "") -> list:
    """The commands of the 'Commands' table in stack.md that this role may run, without 'none' and empty cells."""
    return [command for _, command in stack_rows(stack_text, role)]


def stack_rows(stack_text: str, role: str = "") -> list:
    """(purpose, command) for each of them."""
    found = []
    section = re.search(r"^## Commands\s*$(.*?)(?=^## |\Z)", stack_text, re.MULTILINE | re.DOTALL)
    if not section:
        return found
    for line in section.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        bare = cells[1].strip("` ").lower() if len(cells) > 1 else ""
        if not bare or bare.startswith(("none", "command")) or set(bare) <= set("-: "):
            continue
        purpose = cells[0].strip("`* ").lower()
        if role in CHECK_ROLES and purpose in NOT_FOR_CHECKS:
            continue
        quoted = re.findall(r"`([^`]+)`", cells[1])  # the command, when the cell also explains it
        found.append((purpose, (quoted[0] if quoted else cells[1]).strip()))
    return found


def writes(words: list) -> bool:
    """Whether these arguments ask a check tool to fix, write or update snapshots."""
    for word in words:
        name = word.split("=", 1)[0]
        if name.startswith("--"):
            if name in WRITE_FLAGS or name.startswith(("--coverage.", "--output", "--outputFile.")):
                return True
        elif name in SHORT_WRITE_FLAGS or re.fullmatch(r"-u[wic]?|-[wic]u", name):
            return True  # -u, -uw, -wu: jest and vitest update snapshots; Go's -run and -count are not
    return False


def points_outside(word: str) -> bool:
    """Whether an argument (or its =value) names a path outside the project or in a folder no child writes."""
    value = word.split("=", 1)[1] if word.startswith("-") and "=" in word else word
    parts = [p.casefold() for p in PurePosixPath(value).parts]
    return value.startswith("/") or ".." in parts or any(p in NEVER for p in parts)


def shell_acts(command: str) -> bool:
    """Whether the shell would do more with the command than split it into words: a pipe, a chain, a redirection, a
    substitution. Inside quotes a | is text (module 32); in double quotes the shell still substitutes."""
    quote, n = "", 0
    while n < len(command):
        char = command[n]
        if quote == "'":
            acts = char in "\n\r"
        else:
            marks = ("`", "$(", "\n", "\r") if quote else UNQUOTED_METACHARS
            # an escaped mark counts as well: refusing too much here is safe
            acts = command.startswith(marks, n) or (char == "\\" and command.startswith(marks, n + 1))
        if acts:
            return True
        if char == "\\" and quote != "'":
            n += 1  # whatever it escapes neither opens nor closes a quote
        elif char == quote:
            quote = ""
        elif not quote and char in "'\"":
            quote = char
        n += 1
    return False


def git_runs_a_program(words: list) -> bool:
    """Whether a git command's options start another program or write a file. Git takes a long option by its first
    letters (--open for --open-files-in-pager) and short ones in a group (-nO for -n -O)."""
    for word in words:
        name = word.split("=", 1)[0]
        if name in ("--output", *GIT_RUNS_A_PROGRAM) or word.startswith(GIT_RUNS_A_PROGRAM):
            return True
        if len(name) > 3 and name != "--text" and any(o.startswith(name) for o in GIT_RUNS_A_PROGRAM if o.startswith("--")):
            return True
        # the rest of a group after one of these letters is that option's value: -eOpen looks for "Open"
        if words[1] == "grep" and re.match(r"-[^-efABCm]*O", word):
            return True
    return False


def may_run(role: str, command: str, allowed: list) -> str:
    """'' when a family child in this role may run the command; otherwise why it may not."""
    if role not in SHELL_ROLES:
        return f"the {role} runs no shell commands"
    command = (command or "").strip()
    if not command:
        return "the command is empty"
    is_git = re.match(r"git\s", command) is not None
    # quotes count for git only: a package manager hands its arguments to a shell once more
    if shell_acts(command) if is_git else any(mark in command for mark in SHELL_METACHARS):
        return ("chaining, pipes, redirection and substitution are not allowed; run one command at a time"
                + ("; a pattern or a path with such a character goes in single quotes" if is_git else ""))
    try:
        words = shlex.split(command)
    except ValueError:
        return "the command cannot be parsed"
    if words[0] == "git":
        words = [w for w in words if w not in ("--no-pager", "-P")]
        if len(words) > 1 and words[1] in GIT_READ and not git_runs_a_program(words):
            return ""
        if len(words) > 1 and words[1] == "-C":
            return "leave out -C: the command already runs in the project"
        return f"git is read-only for family children ({', '.join(GIT_READ)})"
    for known in allowed:
        if command == known or command.startswith(known + " "):
            added = command[len(known):]
            if any(mark in added for mark in SHELL_EXPANSIONS):
                return "no globs, variables or ~ in what is added to a stack.md command; name the files"
            extra = shlex.split(added)
            if any(points_outside(w) for w in extra):
                return "a command may not point outside the project or into .git or .claude"
            if role in CHECK_ROLES and writes(extra):
                return f"the {role} only checks: no fix, write, output or snapshot-update flags"
            if role in CHECK_ROLES and any(FAMILY in w.casefold() or w.split("=", 1)[0] in CONFIG_FLAGS
                                           or w.startswith(tuple(f + "=" for f in CONFIG_FLAGS)) for w in extra):
                return f"the {role} may not point a command at its own files or another config"
            return ""
    listed = "; ".join(allowed) if allowed else "none yet: the planner records them in .family/stack.md"
    return f"only the commands in .family/stack.md may run ({listed}), plus read-only git"


def is_family_repo(root: Path) -> bool:
    """Whether this project is the family's own repository."""
    return (root / "plugins" / "family" / "security" / "gate.py").is_file() and (root / "LICENSE").is_file()


def protected(rel) -> bool:
    """Whether a path of the family repo is one only the owner changes (case ignored: macOS ignores it too)."""
    rel = str(PurePosixPath(str(rel))).casefold()
    return any(rel == p.rstrip("/").casefold() or (p.endswith("/") and rel.startswith(p.casefold())) for p in PROTECTED)


def repo_path(name: str, plugin_root: str = "") -> str:
    """A family path as a proposal may write it (absolute, plugin-relative, ./), as a path of the repo."""
    name = name.strip().strip("`'\"")
    if plugin_root and name.startswith(plugin_root.rstrip("/") + "/"):
        name = PLUGIN_PREFIX + name[len(plugin_root.rstrip("/")) + 1:]
    elif "/" + PLUGIN_PREFIX in name:
        name = PLUGIN_PREFIX + name.split("/" + PLUGIN_PREFIX, 1)[1]
    name = name[2:] if name.startswith("./") else name
    if not name.casefold().startswith(PLUGIN_PREFIX) and name.casefold().startswith(tuple(t.casefold() for t in PLUGIN_TOP)) \
            and name.casefold() != "license":
        name = PLUGIN_PREFIX + name
    return name


# Claude in Chrome: the designer reads Figma in it, the tester looks at pages of this machine (module 24).
BROWSER_PREFIX = "mcp__claude-in-chrome__"
BROWSER_READ = ("tabs_context_mcp", "tabs_create_mcp", "tabs_close_mcp", "get_page_text", "read_page", "find")
COMPUTER_READ = ("screenshot", "zoom", "scroll", "scroll_to", "hover")  # no click, no typing, no keys
# The tester uses a page of this machine as its user does (module 35, the owner's decision): no drag, no right click.
COMPUTER_USE = ("left_click", "double_click", "triple_click", "type")
# One key of the page, alone or with Shift. Any other key held with it (Cmd, Ctrl, Alt, however the browser spells them)
# speaks to the browser, so the list says what may pass, not what may not.
PAGE_KEY = re.compile(r"(?:shift\+)*(?:[a-z0-9_]+|[^\s\w+])")
MODIFIER = re.compile(r"(cmd|command|meta|ctrl|control|alt|option|win|windows|super)(_[lr])?")
# After the host only a port, a path, a query or nothing: http://localhost@elsewhere.com is elsewhere.
LOCAL_PAGE = re.compile(r"https?://(?:localhost|127\.0\.0\.1|\[::1\]|(?:[\w-]+\.)+localhost)(?::\d{1,5})?(?=[/?#\s]|$)[^\s`<>\\]*",
                        re.IGNORECASE)


def _may_test_in_browser(tool: str, tool_input: dict) -> str:
    if tool == "navigate":
        url = str(tool_input.get("url") or "")
        return "" if LOCAL_PAGE.fullmatch(url) or url in ("back", "forward") else \
            "the tester opens only pages of this machine (http://localhost…)"
    if tool == "computer":
        action = str(tool_input.get("action") or "")
        if action in COMPUTER_READ + ("wait",):
            return ""
        held, keys = tool_input.get("modifiers") or "", str(tool_input.get("text") or "").casefold().split()
        if action in COMPUTER_USE + ("key",) and (not isinstance(held, str) or held.casefold() not in ("", "shift")):
            return f"the tester clicks with Shift at most, not with {str(held)[:20]}: that one speaks to the browser"
        if action == "key":
            wrong = [k for k in keys if not PAGE_KEY.fullmatch(k) or MODIFIER.fullmatch(k.rsplit("+", 1)[-1])]
            if wrong:
                return (f"the tester presses keys of the page, alone or with Shift, not {wrong[0][:20]}: a key held with "
                        f"another speaks to the browser")
        if action in COMPUTER_USE or (action == "key" and keys):
            return ""
        return f"the tester looks, clicks, types and presses keys on a page of this machine, nothing else: no {action or 'action'}"
    if tool == "form_input":  # a select or a checkbox of the page
        return ""
    if tool == measure.TOOL:
        try:
            measure.parse(str(tool_input.get("text") or ""))
            return ""
        except ValueError as err:
            return str(err)
    return "the tester uses tabs, navigate, page text, zoom, hover, clicks, typing, keys and measure(…)"


def may_browse(role: str, tool: str, tool_input: dict) -> str:
    """'' when a family child may use this Claude in Chrome tool with this input; otherwise why not."""
    if role not in ("designer", "tester"):
        return f"the {role} does not use the browser"
    if tool in BROWSER_READ:
        return ""
    if role == "tester":
        return _may_test_in_browser(tool, tool_input)
    if tool == "navigate":
        url = str(tool_input.get("url") or "")
        if re.match(r"^(https://)?(www\.)?figma\.com/", url) or url in ("back", "forward"):
            return ""
        return "the designer opens only figma.com links"
    if tool == "computer":
        action = str(tool_input.get("action") or "")
        return "" if action in COMPUTER_READ else f"the designer only reads Figma: no {action or 'action'}"
    return "the designer reads Figma only through tabs, navigate, page text and zoom"


# Named sets of children (module 10): Mom picks one by the task's signals, the human can change it.
MODES = {
    "full": ("planner", "coder", "tester", "reviewer"),
    "ui": ("planner", "designer", "coder", "tester", "reviewer"),
    "fix": ("coder", "tester"),
    "check": ("tester",),
    "check-fix": ("tester", "coder", "tester"),
    "review": ("reviewer",),
    "review-fix": ("reviewer", "coder", "reviewer"),
    "plan": ("planner",),
    "investigate": ("planner", "tester"),
    "investigate-ui": ("designer", "tester"),
    "review-improve": ("reviewer", "improver"),
}
