# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Secrets of a project (module 30): the values in its .env files and the shapes of common keys.

A child may read them; the write guard and the CLI refuse to pass them on, and the tracer
replaces them. A message names the variable, never the value.
"""
import functools
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

import roles

HIDDEN = "[secret]"
MIN_LENGTH = 8
WHOLE_WORD_BELOW = 16  # a shorter value counts only as a whole word: "hunter22" is not in "hunter2284"
DEPTH = 4              # how deep .env files are looked for: apps/web/.env in a monorepo
SKIP = {"node_modules", ".git", ".family", ".next", ".nuxt", ".turbo", ".cache", ".yarn", ".venv", "venv",
        "__pycache__", "dist", "build", "out", "coverage", "vendor", "target"}
# A variable whose value is a secret whatever it looks like. TOKEN_TTL and KEY_PREFIX are not.
SECRET_NAME = re.compile(r"(SECRET|TOKEN|PASSWORD|PASSWD|PASSPHRASE|PASS|PWD|KEY|CREDENTIALS?|SALT)$", re.I)
ORDINARY = {"postgres", "postgresql", "password", "passw0rd", "administrator", "changeme", "localhost", "development",
            "production", "username", "database", "undefined", "disabled", "supersecret"}
PLACEHOLDER = re.compile(r"^(your|replace|change|insert|example|dummy|fake|xxx)|^<.*>$|^\$\{?\w+\}?$|EXAMPLE$", re.I)
WORDS = re.compile(r"(?:[A-Za-z]+|\d{1,4})(?:[-_](?:[A-Za-z]+|\d{1,4}))*")
IN_CONNECTION = re.compile(r"(?:password|pwd|accountkey|sharedaccesskey|secret)\s*=\s*([^;\s]+)", re.I)
SHAPES = (
    ("a GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{36,}|\bgithub_pat_[A-Za-z0-9_]{40,}"),
    ("an AWS access key", r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    ("a Slack token", r"\bxox[abeoprs]-[A-Za-z0-9-]{20,}"),
    ("a Slack webhook", r"hooks\.slack\.com/services/T\w+/B\w+/\w{16,}"),
    ("a Stripe key", r"\b(?:[sr]k_(?:live|test)|whsec)_[A-Za-z0-9]{16,}"),
    ("an Anthropic key", r"\bsk-ant-[A-Za-z0-9_-]{20,}"),
    ("an OpenAI key", r"\bsk-(?:proj-|svcacct-)[A-Za-z0-9_-]{20,}|\bsk-[A-Za-z0-9]{40,}"),
    ("a Google API key", r"\bAIza[A-Za-z0-9_-]{35}"),
    ("an npm token", r"\bnpm_[A-Za-z0-9]{36}"),
    # with a body: code that only looks for the header is no key; a JSON text has \\n for the line breaks
    ("a private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:\s|\\[nr])*[A-Za-z0-9+/=]{40,}(?:[A-Za-z0-9+/=\s]|\\[nr])*"),
)
SHAPES = tuple((label, re.compile(shape)) for label, shape in SHAPES)


def env_files(top: Path) -> list:
    found = []
    for folder, dirs, files in os.walk(top):
        deep = len(Path(folder).relative_to(top).parts)
        dirs[:] = [] if deep >= DEPTH else sorted(d for d in dirs if d not in SKIP)
        found += [Path(folder) / name for name in sorted(files) if roles.is_env_file(name)]
    return found


def variables(text: str) -> list:
    """(name, value) of an .env file; a quoted value may span lines."""
    found = []
    for m in re.finditer(r"""^[ \t]*(?:export[ \t]+)?([A-Za-z_][\w.-]*)[ \t]*[=:][ \t]*(?:"((?:[^"\\]|\\.)*)"|'([^']*)'|([^\r\n]*))""",
                         text, re.M):
        name, double, single, bare = m.groups()
        value = double if double is not None else single if single is not None else re.split(r"\s#", bare or "")[0]
        found += [(name, line.strip()) for line in re.split(r"\\n|\r?\n", value) if line.strip()]
    return found


def random_part(value: str) -> str:
    """The first long run in value that looks generated (letters and digits mixed), or ''."""
    for run in re.findall(r"[A-Za-z0-9_+=-]{20,}", value):
        if len(re.findall(r"\d", run)) >= 3 and len(re.findall(r"[A-Za-z]", run)) >= 3 and not WORDS.fullmatch(run):
            return run
    return ""


def is_fake(value: str) -> bool:
    return len(set(value)) <= 5 or bool(PLACEHOLDER.search(value)) or value.casefold() in ORDINARY


def secret_parts(name: str, value: str) -> list:
    """What in a variable's value is secret: the value, or the password or key inside an address."""
    parts = IN_CONNECTION.findall(value) + [random_part(value)]
    if "://" in value:
        try:
            parts.append(unquote(urlsplit(value).password or ""))
            parts.append(urlsplit(value).password or "")
        except ValueError:
            parts.append(value)
    elif SECRET_NAME.search(name) and not (name.upper().endswith("KEY") and WORDS.fullmatch(value)):
        # SORT_KEY=createdAt, STORAGE_KEY=theme-preference: a real key is never plain words
        parts.append(value)
    return [p for p in dict.fromkeys(parts) if len(p) >= MIN_LENGTH and not is_fake(p)]


@functools.lru_cache(maxsize=None)  # a hook or a command is one short process
def secrets(top: Path) -> dict:
    """The project's secret values, each with the variable it comes from; the longest first."""
    values = {}
    for path in env_files(top):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue  # what cannot be read here cannot be read by a child either
        for name, value in variables(text):
            for part in secret_parts(name, value):
                values.setdefault(part, f"{name} ({path.relative_to(top).as_posix()})")
    return dict(sorted(values.items(), key=lambda item: -len(item[0])))


def pattern(value: str) -> str:
    escaped = re.escape(value)
    return escaped if len(value) >= WHOLE_WORD_BELOW else rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"


PART_COPY = re.compile(rf"/{re.escape(roles.FAMILY)}/worktrees/[^/]+/part-\d+", re.I)


def history(top: Path) -> str:
    """The commit whose files count as committed. A part's worktree starts from a commit of the family's own, which holds
    the human's uncommitted files too (module 21): there it is the commit before it (module 35). The place tells it, and
    so does the commit's own sign; the human's git settings may change the second."""
    if PART_COPY.search(Path(top).as_posix() + "/"):
        return "HEAD^"
    try:
        last = subprocess.run(["git", "-C", str(top), "log", "-1", "--format=%ae%n%ce%n%s", "HEAD"],
                              capture_output=True, text=True, timeout=10).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        return "HEAD"
    return "HEAD^" if "family@localhost" in last[:2] and "family: part " in " ".join(last[2:]) else "HEAD"


def committed(value: str, top: Path) -> bool:
    """Whether the value is in a file the project has committed. It goes in on stdin: arguments show in `ps`."""
    try:
        return subprocess.run(["git", "-C", str(top), "grep", "-q", "-F", "-f", "-", history(top)], input=value + "\n",
                              capture_output=True, text=True, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def found(text: str, *tops, kept: str = "") -> list:
    """The names of the secrets in text, for a message. `kept` is text that was there before."""
    hits = {}
    for top in dict.fromkeys(tops):
        for value, name in secrets(top).items():
            if value in text and re.search(pattern(value), text) and value not in kept:
                hits[value] = f"the value of {name}"
    for label, shape in SHAPES:
        for m in shape.finditer(text):
            value = m.group(0)
            if value not in kept and not is_fake(value) and not any(value in known or known in value for known in hits):
                hits[value] = label
    return list(dict.fromkeys(name for value, name in hits.items()
                              if not any(committed(line, top) for top in dict.fromkeys(tops)
                                         for line in [max(value.split(), key=len)])))


def clean(text: str, top: Path) -> str:
    """text with every secret replaced, also as JSON writes it (once and twice escaped)."""
    for value in secrets(Path(top)):
        once = json.dumps(value, ensure_ascii=False)[1:-1]
        for form in dict.fromkeys((json.dumps(once, ensure_ascii=False)[1:-1], once, value)):
            if form in text:
                text = re.sub(pattern(form), lambda _: HIDDEN, text)
    for _, shape in SHAPES:
        text = shape.sub(lambda m: m.group(0) if is_fake(m.group(0)) else HIDDEN, text)
    return text
