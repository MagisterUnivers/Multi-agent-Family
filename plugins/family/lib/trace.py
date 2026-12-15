#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""The family's debug trace (module 11): every step of a run, for the owner and the Improver.

Debug is on for a project while <project>/.family/debug exists. Then the CLI and the hooks
append one JSON object per event to <permission dir>/traces/<project>/<task>/trace.jsonl,
outside every project and outside git; `family done` leaves it. A trace holds no content:
paths relative to the project, a shell command whole only when it is one of stack.md's
commands (else its program alone), sizes instead of text. Nothing here may break a run.
"""
import collections
import contextlib
import datetime
import fcntl
import json
import re
from pathlib import Path

import gate
import roles

DEBUG = "debug"            # the switch, in .family/
CURRENT = "trace.json"     # the task and role of the last brief, in .family/
NO_TASK = "-"


def traces_dir() -> Path:
    return gate.permission_dir() / "traces"


def enabled(root: Path) -> bool:
    return (Path(root) / roles.FAMILY / DEBUG).is_file()


def current(root: Path) -> dict:
    try:
        found = json.loads((Path(root) / roles.FAMILY / CURRENT).read_text())
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def set_current(root: Path, task: str, role: str) -> None:
    if enabled(root):
        (Path(root) / roles.FAMILY / CURRENT).write_text(json.dumps({"task": task, "role": role}) + "\n")


def trace_file(project: str, task: str) -> Path:
    safe = lambda s: re.sub(r"[^\w.-]+", "_", s or NO_TASK).strip(".") or NO_TASK  # noqa: E731
    return traces_dir() / safe(project) / safe(task) / "trace.jsonl"


@contextlib.contextmanager
def locked():
    """One writer at a time: hooks of a child and the CLI may append together."""
    base = traces_dir()
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(base / ".lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def stamp() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def add(root: Path, kind: str, task: str = "", role: str = "", **fields) -> None:
    """Appends one event when debug is on for the project. Never raises."""
    try:
        root = Path(root)
        if not enabled(root):
            return
        here = current(root)
        event = {"at": stamp(), "kind": kind, "task": task or here.get("task") or NO_TASK,
                 "role": role or here.get("role") or ""}
        event.update({k: v for k, v in fields.items() if v is not None})
        path = trace_file(root.name, event["task"])
        with locked():
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8") as out:
                out.write(json.dumps(event, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001 - a trace must never break a run
        return


# ---------- what an event may say

def command(cmd: str, allowed=()) -> str:
    """A stack.md command whole; anything else as its program only (arguments can hold secrets)."""
    cmd = " ".join(str(cmd or "").split())
    if cmd and cmd in {" ".join(a.split()) for a in allowed}:
        return cmd
    first = next((w for w in cmd.split() if "=" not in w), "?")
    return f"{first} …" if len(cmd.split()) > 1 else first


def relative(path: str, root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except (ValueError, OSError):
        return "<outside the project>"


def target(tool: str, tool_input: dict, root: Path, allowed=()) -> str:
    """What a tool call acted on, without its content."""
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    if tool == "Bash":
        return command(tool_input.get("command"), allowed)
    for key in ("file_path", "notebook_path"):
        if tool_input.get(key):
            return relative(str(tool_input[key]), root)
    if tool in ("Grep", "Glob"):
        return relative(str(tool_input["path"]), root) if tool_input.get("path") else "."
    if tool in ("Agent", "Task"):
        return str(tool_input.get("subagent_type") or "")
    if tool.startswith(roles.BROWSER_PREFIX):
        return str(tool_input.get("action") or tool[len(roles.BROWSER_PREFIX):])
    if tool in ("WebFetch",) and tool_input.get("url"):
        return re.sub(r"^\w+://([^/]+).*", r"\1", str(tool_input["url"]))
    return ""


def error_line(text) -> str:
    """The first line of an error, without quoted commands or absolute paths."""
    line = next((l for l in str(text or "").splitlines() if l.strip()), "")
    line = re.sub(r"`[^`]*`", "`…`", line)
    line = re.sub(r"(?<![\w.])/[^\s'\"`]+", "<path>", line)
    return line[:160]


def size(value) -> int:
    try:
        return len(value) if isinstance(value, str) else len(json.dumps(value, ensure_ascii=False))
    except (TypeError, ValueError):
        return 0


# ---------- tokens from a transcript

USAGE_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def usage(transcript: str) -> dict:
    """Tokens, turns and tool calls of a transcript. One message is streamed over several lines
    that repeat its usage, so each message id counts once."""
    per_message, tools, first, last, model = {}, 0, None, None, ""
    try:
        with open(transcript, encoding="utf-8") as lines:
            for line in lines:
                try:
                    item = json.loads(line)
                except ValueError:
                    continue
                when = item.get("timestamp")
                if when:
                    first, last = first or when, when
                message = item.get("message")
                if item.get("type") != "assistant" or not isinstance(message, dict):
                    continue
                key = message.get("id") or f"line-{len(per_message)}"
                if isinstance(message.get("usage"), dict):
                    per_message[key] = message["usage"]
                model = message.get("model") or model
                content = message.get("content")
                if isinstance(content, list):
                    tools += sum(1 for c in content if isinstance(c, dict) and c.get("type") == "tool_use")
    except OSError:
        return {}
    total = {k: sum(int(u.get(k) or 0) for u in per_message.values()) for k in USAGE_KEYS}
    total.update(turns=len(per_message), tool_calls=tools, model=model, ms=span_ms(first, last))
    return total


def span_ms(first, last):
    try:
        parse = lambda s: datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))  # noqa: E731
        return int((parse(last) - parse(first)).total_seconds() * 1000)
    except (TypeError, ValueError):
        return None


# ---------- reading and summing

def read(path: Path) -> list:
    events = []
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
    except OSError:
        pass
    return events


def all_traces() -> list:
    """(project, task, events) for every trace on the machine, oldest task first."""
    found = []
    for path in sorted(traces_dir().glob("*/*/trace.jsonl")):
        found.append((path.parent.parent.name, path.parent.name, read(path)))
    return found


def is_failure(e: dict) -> bool:
    return ((e.get("kind") == "tool" and e.get("ok") is False)
            or (e.get("kind") == "report" and e.get("result") == "rejected")
            or (e.get("kind") == "cli" and e.get("exit") not in (0, None))
            or e.get("kind") == "wait")


def failure_text(e: dict) -> str:
    kind = e.get("kind")
    if kind == "tool":
        return f"{e.get('tool')} {e.get('target') or ''}".strip() + f": {e.get('error') or 'failed'}"
    if kind == "report":
        return f"report rejected: {e.get('reason', '')}"
    if kind == "cli":
        return f"family {e.get('command')} exited {e.get('exit')}: {e.get('reason', '')}"
    return f"waits for the human: {e.get('reason', '')}"


def tokens(u: dict) -> int:
    return sum(int(u.get(k) or 0) for k in USAGE_KEYS)


def k(n) -> str:
    n = int(n or 0)
    return f"{n / 1_000_000:.1f}M" if n >= 1_000_000 else f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def seconds(ms) -> str:
    s = int((ms or 0) / 1000)
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{s}s"


def per_role(events: list) -> dict:
    rows = collections.OrderedDict()
    for e in events:
        role = e.get("role") or "mom"
        row = rows.setdefault(role, collections.Counter())
        if e.get("kind") == "child":
            row["runs"] += 1
            row["ms"] += e.get("ms") or 0
            for key in USAGE_KEYS:
                row[key] += int(e.get(key) or 0)
        elif e.get("kind") == "tool":
            row["tools"] += 1
        if is_failure(e):
            row["failures"] += 1
        if e.get("kind") == "report" and e.get("result") == "rejected":
            row["rejected"] += 1
        if e.get("kind") == "tool" and e.get("denied"):
            row["denied"] += 1
    mom = [e for e in events if e.get("kind") == "mom-usage"]
    if mom:  # cumulative per session: the last of each session counts
        last = {}
        for e in mom:
            last[e.get("session")] = e
        row = rows.setdefault("mom", collections.Counter())
        for e in last.values():
            for key in USAGE_KEYS:
                row[key] += int(e.get(key) or 0)
        row["approx"] = 1
    return rows


def task_summary(project: str, task: str, events: list) -> str:
    if not events:
        return f"trace {task}: no events\n"
    span = span_ms(events[0].get("at"), events[-1].get("at"))
    lines = [f"trace {task} ({project}): {len(events)} events over {seconds(span)}", "",
             "| role | runs | tokens in | out | cache read | cache write | tool calls | failures | time |",
             "|---|---|---|---|---|---|---|---|---|"]
    for role, row in per_role(events).items():
        name = role + (" (approx.)" if row.get("approx") else "")
        lines.append(f"| {name} | {row['runs']} | {k(row['input_tokens'])} | {k(row['output_tokens'])} | "
                     f"{k(row['cache_read_input_tokens'])} | {k(row['cache_creation_input_tokens'])} | "
                     f"{row['tools']} | {row['failures']} | {seconds(row['ms'])} |")
    calls = [e for e in events if e.get("kind") == "tool"]
    heavy = sorted(calls, key=lambda e: -(e.get("out") or 0))[:5]
    if heavy:
        lines += ["", "Largest tool results (they go into the context):"]
        lines += [f"- {e.get('role') or 'mom'} {e.get('tool')} {e.get('target') or ''}: {k(e.get('out'))} chars" for e in heavy]
    slow = sorted(calls, key=lambda e: -(e.get("ms") or 0))[:3]
    if slow and (slow[0].get("ms") or 0) > 0:
        lines += ["", "Slowest tool calls:"]
        lines += [f"- {e.get('role') or 'mom'} {e.get('tool')} {e.get('target') or ''}: {seconds(e.get('ms'))}" for e in slow]
    failures = [e for e in events if is_failure(e)]
    lines += ["", "Failures, in order:" if failures else "Failures: none"]
    lines += [f"- {e.get('at', '')[11:19]} {e.get('role') or 'mom'}: {failure_text(e)}" for e in failures]
    return "\n".join(lines) + "\n"


def all_summary(traces: list, owner: bool = True) -> str:
    """Every task of every project: which role fails, how often, and what it costs."""
    if not traces:
        return "traces: none yet\n"
    totals, signatures = collections.OrderedDict(), collections.Counter()
    for project, task, events in traces:
        for role, row in per_role(events).items():
            totals.setdefault(role, collections.Counter()).update(row)
        for e in events:
            if is_failure(e):
                text = failure_text(e)
                if not owner:  # leaves this machine: no project, task or path
                    text = re.sub(r"[^\s`'\"]*/[^\s`'\"]*", "<path>", text)
                    for word in (project, task):
                        text = text.replace(word, "<project>")
                signatures[f"{e.get('role') or 'mom'}: {text}"] += 1
    projects = len({p for p, _, _ in traces})
    lines = [f"traces: {len(traces)} task(s)" + (f" in {projects} project(s)" if owner else ""), "",
             "| role | runs | failures | rejected reports | guard denials | tokens per run | time per run |",
             "|---|---|---|---|---|---|---|"]
    for role, row in totals.items():
        runs = row["runs"]
        per = k(tokens(row) / runs) if runs else (k(tokens(row)) + " in all (approx.)" if row.get("approx") else "-")
        lines.append(f"| {role} | {runs} | {row['failures']} | {row['rejected']} | {row['denied']} | {per} | "
                     f"{seconds(row['ms'] / runs) if runs else '-'} |")
    lines += ["", "Most frequent failures:" if signatures else "Failures: none"]
    lines += [f"- {n}× {text}" for text, n in signatures.most_common(10)]
    return "\n".join(lines) + "\n"
