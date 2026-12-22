#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""The tracer (modules 11 and 12): every run of the family, for the owner and the Improver.

The base trace is always on in a project with .family/: the CLI and the hooks append one
JSON object per event to <permission dir>/traces/<project>/<task>/trace.jsonl, outside every
project and outside git, and keep each brief and report (without the session token) next
to it; `family done` leaves them. Events hold no content: paths relative to the project, a
shell command whole only when it is one of stack.md's commands (else its program alone),
sizes instead of text. In debug mode (<project>/.family/debug) the transcripts are copied
too: freely while the disk is under 80% full, past that up to a size limit; a copy is never
deleted. Nothing here may break a run.
"""
import collections
import contextlib
import datetime
import fcntl
import json
import os
import re
import shutil
from pathlib import Path

import gate
import leaks
import roles

DEBUG = "debug"            # the switch for the full trace, in .family/
CURRENT = "trace.json"     # the task and role of the last brief, in .family/
NO_TASK = "-"
DISK_FULL = float(os.environ.get("FAMILY_DISK_FULL", "0.80"))  # copies grow freely while the disk stays under this share used (tests set it)
LIMIT_MB = 2048            # once it is fuller, the copies may use this much; past it new copies are skipped
GUARD_DENIAL = ("family write guard", "family command guard", "family browser guard", "family secret guard",
                "write guard failed")


def traces_dir() -> Path:
    return gate.permission_dir() / "traces"


def active(root: Path) -> bool:
    """The base trace: every project the family works in."""
    return (Path(root) / roles.FAMILY).is_dir()


def enabled(root: Path) -> bool:
    """The full trace: debug mode."""
    return (Path(root) / roles.FAMILY / DEBUG).is_file()


def current(root: Path) -> dict:
    try:
        found = json.loads((Path(root) / roles.FAMILY / CURRENT).read_text())
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def set_current(root: Path, task: str, role: str) -> None:
    if active(root):
        (Path(root) / roles.FAMILY / CURRENT).write_text(json.dumps({"task": task, "role": role}) + "\n")


def safe(name: str) -> str:
    return re.sub(r"[^\w.-]+", "_", name or NO_TASK).strip(".") or NO_TASK


def task_dir(project: str, task: str) -> Path:
    return traces_dir() / safe(project) / safe(task)


def trace_file(project: str, task: str) -> Path:
    return task_dir(project, task) / "trace.jsonl"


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
    """Appends one event to the project's trace. Never raises."""
    try:
        root = Path(root)
        if not active(root):
            return
        here = current(root)
        event = {"at": stamp(), "kind": kind, "task": task or here.get("task") or NO_TASK,
                 "role": role or here.get("role") or ""}
        event.update({k: leaks.clean(v, root) if isinstance(v, str) else v for k, v in fields.items() if v is not None})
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

# USD per million tokens. The table is fetched from the Claude pricing page each time the family gets
# a task (refresh_prices), kept in <permission dir>/prices.json, and read when a run is priced. Without
# a fetched table the built-in one below is used. A tier is [input, cache write (5 minutes), cache read,
# output, the largest prompt it covers or None]: Haiku has a higher rate for long prompts.
PRICES_URL = os.environ.get("FAMILY_PRICES_URL", "https://platform.claude.com/docs/en/about-claude/pricing.md")
BUILT_IN_PRICES = {"date": "2026-12-18", "source": "built-in", "models": {
    "fable-5-2": [[8.0, 10.0, 0.20, 40.0, None]],
    "opus-5-5": [[4.0, 5.0, 0.20, 20.0, None]],
    "sonnet-5-5": [[2.0, 2.50, 0.10, 10.0, None]],
    "haiku-5-5": [[0.10, 0.125, 0.01, 0.50, 100_000], [0.50, 0.625, 0.05, 2.50, None]],
}}


def prices_file() -> Path:
    return gate.permission_dir() / "prices.json"


def parse_prices(text: str) -> dict:
    """The 'Model pricing' table of the pricing page (Markdown) as {model key: [tiers]}; a key is the
    model's name without 'Claude', lower case, dots and spaces as '-' (Claude Opus 4.8 → opus-4-8)."""
    section = re.search(r"^## Model pricing\s*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    models = {}
    for row in re.findall(r"^\|\s*Claude ([^|]+?)\s*\|(.*)$", section.group(1) if section else "", re.MULTILINE):
        name, cells = row[0], [c.strip() for c in row[1].strip().strip("|").split("|")]
        name = re.sub(r"\(\[[^\]]*\]\([^)]*\)\)|<sup>.*?</sup>", "", name)
        limit = re.search(r"\(for prompts (up to|over) ([\d,]+) tokens\)", name)
        name = re.sub(r"\(.*?\)", "", name).strip()
        dollars = [re.search(r"\$([\d.]+)", c) for c in cells]
        if len(cells) < 5 or not name or not all(dollars[i] for i in (0, 1, 3, 4)):
            continue
        rate = [float(dollars[i].group(1)) for i in (0, 1, 3, 4)]
        rate.append(int(limit.group(2).replace(",", "")) if limit and limit.group(1) == "up to" else None)
        models.setdefault(re.sub(r"[\s.]+", "-", name.lower()), []).append(rate)
    for tiers in models.values():
        tiers.sort(key=lambda t: t[4] is None)  # a bounded tier first, the open one last
    return models


def refresh_prices() -> str:
    """Fetches the pricing page (a GET of a public page, nothing sent) and keeps its table. Returns
    what happened, in a few words. Never raises: a run must not wait on or fail with the network."""
    try:
        import urllib.request
        request = urllib.request.Request(PRICES_URL, headers={"User-Agent": "family-tracer"})
        with urllib.request.urlopen(request, timeout=5) as page:
            models = parse_prices(page.read(2_000_000).decode("utf-8", "replace"))
        if len(models) < 3:
            return f"prices not updated: the page's table had {len(models)} model(s)"
        prices_file().parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        table = {"date": datetime.date.today().isoformat(), "source": "the pricing page", "models": models}
        tmp = prices_file().with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(table, indent=1) + "\n")
        os.replace(tmp, prices_file())
        return f"prices updated: {len(models)} models"
    except Exception as err:  # noqa: BLE001
        return f"prices not updated ({type(err).__name__}); using those of {load_prices()['date']}"


def load_prices() -> dict:
    try:
        table = json.loads(prices_file().read_text())
        if isinstance(table.get("models"), dict) and table["models"]:
            return table
    except (OSError, ValueError, AttributeError):
        pass
    return BUILT_IN_PRICES


def rates_for(model: str, table: dict):
    """The tiers of a model id (claude-opus-4-8, claude-haiku-5-5-20261001): the longest matching key,
    else the first listed (newest) of its family, as an estimate; None for an unknown model."""
    name = re.sub(r"^claude-", "", str(model or "").lower())
    models = table.get("models") or {}
    for key in sorted(models, key=len, reverse=True):
        if name == key or name.startswith(key + "-"):
            return models[key]
    family = name.split("-")[0]
    return next((tiers for key, tiers in models.items() if key.split("-")[0] == family), None) if family else None


def price(model: str, u: dict, table: dict = None) -> float:
    """What one message cost, by its model and its prompt size."""
    tiers = rates_for(model, table or load_prices())
    if not tiers:
        return 0.0
    tokens_in = [int(u.get(key) or 0) for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")]
    rate = next((t for t in tiers if t[4] is None or sum(tokens_in) <= t[4]), tiers[-1])
    return (tokens_in[0] * rate[0] + tokens_in[1] * rate[1] + tokens_in[2] * rate[2]
            + int(u.get("output_tokens") or 0) * rate[3]) / 1_000_000


def blocks(item: dict) -> list:
    message = item.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return [c for c in content if isinstance(c, dict)] if isinstance(content, list) else []


def result_text(block: dict) -> str:
    content = block.get("content")
    if isinstance(content, list):
        return "\n".join(str(c.get("text") or "") for c in content if isinstance(c, dict))
    return str(content or "")


def read_transcript(transcript: str, root: Path = None, allowed=()) -> dict:
    """Tokens, turns, time and every tool call of a transcript, in one pass. One message is
    streamed over several lines that repeat its usage, so each message id counts once. A call's
    target follows target(); a guard's denial is left out (the guard traced it)."""
    per_message, first, last, model, pending, calls, seen = {}, None, None, "", {}, [], set()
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
                if item.get("type") == "assistant" and isinstance(message, dict):
                    key = message.get("id") or f"line-{len(per_message)}"
                    model = message.get("model") or model
                    if isinstance(message.get("usage"), dict):
                        per_message[key] = (message["usage"], model)
                    for b in blocks(item):
                        if b.get("type") == "tool_use" and b.get("id") not in seen:
                            seen.add(b.get("id"))
                            pending[b.get("id")] = {"tool": str(b.get("name") or ""), "at": when,
                                                    "target": target(str(b.get("name") or ""), b.get("input"),
                                                                     root or Path("/"), allowed) if root else ""}
                elif item.get("type") == "user":
                    for b in blocks(item):
                        call = pending.pop(b.get("tool_use_id"), None) if b.get("type") == "tool_result" else None
                        if call is None:
                            continue
                        text = result_text(b)
                        if b.get("is_error") and any(mark in text for mark in GUARD_DENIAL):
                            continue
                        call.update(ok=not b.get("is_error"), out=len(text), ms=span_ms(call.pop("at"), when))
                        if b.get("is_error"):
                            call["error"] = error_line(text)
                        calls.append(call)
    except OSError:
        return {}
    for call in pending.values():  # a call the run ended on, with no result
        call.pop("at", None)
        calls.append(dict(call, ok=False, error="no result"))
    total = {k: sum(int(u.get(k) or 0) for u, _ in per_message.values()) for k in USAGE_KEYS}
    table = load_prices()
    total.update(turns=len(per_message), tool_calls=len(calls), model=model, ms=span_ms(first, last), calls=calls,
                 cost=round(sum(price(m, u, table) for u, m in per_message.values()), 6))
    return total


def usage(transcript: str) -> dict:
    """Tokens, turns, time and the number of tool calls of a transcript."""
    found = read_transcript(transcript)
    found.pop("calls", None)
    return found


# ---------- briefs, reports and transcript copies

def redact_token(text: str, token: str) -> str:
    text = text.replace(token, "<token>") if token else text
    return re.sub(r"(?im)^(\s*token:\s*)\S+", r"\1<token>", text)


def save_text(root: Path, task: str, kind: str, role: str, text: str, token: str = "") -> None:
    """Keeps a brief (what a child was asked) or a report (what it returned), numbered in order."""
    try:
        root = Path(root)
        if not active(root):
            return
        folder = task_dir(root.name, task) / kind
        with locked():
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            n = len(list(folder.glob("*.md"))) + 1
            (folder / f"{n:02d}-{safe(role)}.md").write_text(leaks.clean(redact_token(text, token), root),
                                                              encoding="utf-8")
    except Exception:  # noqa: BLE001
        return


def limit_mb() -> int:
    try:
        return max(1, int((traces_dir() / "limit.txt").read_text().strip()))
    except (OSError, ValueError):
        return LIMIT_MB


def set_limit(mb: int) -> None:
    traces_dir().mkdir(mode=0o700, parents=True, exist_ok=True)
    (traces_dir() / "limit.txt").write_text(f"{int(mb)}\n")


def copies() -> list:
    return sorted(traces_dir().glob("*/*/transcripts/*.jsonl"), key=lambda p: p.stat().st_mtime)


def copies_mb() -> float:
    return sum(p.stat().st_size for p in copies()) / 1024 / 1024


def disk_share() -> float:
    """How full the disk that holds the traces is, from 0 to 1."""
    disk = shutil.disk_usage(existing(traces_dir()))
    return disk.used / disk.total


def existing(place: Path) -> Path:
    while not place.exists():
        place = place.parent
    return place


def no_room(extra: int) -> str:
    """Why a copy of `extra` more bytes must be skipped, or '' when it fits. The debug copies are
    the owner's data: the tracer never deletes one to make room, it stops adding."""
    disk = shutil.disk_usage(existing(traces_dir()))
    if disk.used + extra <= DISK_FULL * disk.total:
        return ""
    used = copies_mb()
    if used + extra / 1024 / 1024 <= limit_mb():
        return ""
    return (f"transcript not copied: the disk is {disk.used / disk.total:.0%} full (over {DISK_FULL:.0%}) and the "
            f"copies already use {used:.0f} of {limit_mb()} MB; free disk space or raise the limit "
            f"(family trace --limit <MB>). No copy is ever deleted.")


def whole_lines(chunk: bytes) -> bytes:
    """chunk up to its last whole line: a secret cut in two by the end of a copy would not be recognized."""
    end = chunk.rfind(b"\n") + 1
    try:
        json.loads(chunk[end:])
        return chunk
    except ValueError:
        return chunk[:end]


def copy_transcript(root: Path, src: str, name: str, task: str = "") -> None:
    """Debug mode: appends what is new in a transcript to its copy in the task's trace, when there
    is room (no_room). The marker says where the last copy ended, so a skipped part is copied with
    the next one that fits."""
    try:
        root = Path(root)
        if not enabled(root) or not src or not os.path.isfile(src):
            return
        task = task or current(root).get("task") or NO_TASK
        dest = task_dir(root.name, task) / "transcripts" / f"{safe(name)}.jsonl"
        why = ""
        with locked():
            dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            marker = dest.with_suffix(".offset")
            start = int(marker.read_text()) if marker.exists() else 0
            start = start if start <= os.path.getsize(src) else 0
            why = no_room(os.path.getsize(src) - start)
            if not why:
                with open(src, "rb") as source:
                    source.seek(start)
                    chunk = whole_lines(source.read())
                text = leaks.clean(chunk.decode("utf-8", "surrogateescape"), root)
                with open(dest, "ab") as out:
                    out.write(text.encode("utf-8", "surrogateescape"))
                marker.write_text(str(start + len(chunk)))
        if why:  # after the lock: add() takes it too
            add(root, "copy-skipped", task=task, name=safe(name), reason=why)
    except Exception:  # noqa: BLE001
        return


def story(path: Path, result_chars: int = 2000) -> str:
    """A copied transcript as text: the prompt, everything the model wrote, each tool call
    with its result, in order. Thinking blocks are kept by Claude Code without their text."""
    out = [f"### {Path(path).stem}"]
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        kind, message = item.get("type"), item.get("message")
        if kind == "user" and isinstance(message, dict) and isinstance(message.get("content"), str):
            out.append(f"\n**asked:**\n{message['content']}")
        for b in blocks(item):
            if kind == "user" and b.get("type") == "text":
                out.append(f"\n**asked:**\n{b.get('text', '')}")
            elif kind == "assistant" and b.get("type") == "text" and b.get("text", "").strip():
                out.append(f"\n**wrote:**\n{b['text']}")
            elif kind == "assistant" and b.get("type") == "tool_use":
                out.append(f"\n**{b.get('name')}** `{json.dumps(b.get('input'), ensure_ascii=False)[:500]}`")
            elif kind == "user" and b.get("type") == "tool_result":
                text = result_text(b)
                more = f"\n… {len(text) - result_chars} more chars in the transcript" if len(text) > result_chars else ""
                out.append(f"{'error' if b.get('is_error') else 'result'}:\n```\n{text[:result_chars]}\n```{more}")
    return "\n".join(out) + "\n"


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


def usd(value) -> str:
    value = float(value or 0)
    return f"${value:.2f}" if value >= 0.1 else f"${value:.3f}" if value else "$0"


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
            row["cost"] += float(e.get("cost") or 0)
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
            row["cost"] += float(e.get("cost") or 0)
        row["approx"] = 1
    return rows


def task_summary(project: str, task: str, events: list) -> str:
    if not events:
        return f"trace {task}: no events\n"
    span = span_ms(events[0].get("at"), events[-1].get("at"))
    lines = [f"trace {task} ({project}): {len(events)} events over {seconds(span)}", "",
             "| role | runs | tokens in | out | cache read | cache write | cost | tool calls | failures | time |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    rows = per_role(events)
    for role, row in rows.items():
        name = role + (" (approx.)" if row.get("approx") else "")
        lines.append(f"| {name} | {row['runs']} | {k(row['input_tokens'])} | {k(row['output_tokens'])} | "
                     f"{k(row['cache_read_input_tokens'])} | {k(row['cache_creation_input_tokens'])} | "
                     f"{usd(row['cost'])} | {row['tools']} | {row['failures']} | {seconds(row['ms'])} |")
    lines += ["", f"Cost of the run: {usd(sum(r['cost'] for r in rows.values()))} "
                  f"(prices of {load_prices()['date']}, {load_prices()['source']}; cache writes at the 5-minute rate)"]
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


def step_line(project: str, task: str, role: str) -> str:
    """One child's step, from its last brief on: tokens, tool calls, failures, the largest result, time."""
    events = read(trace_file(project, task))
    starts = [i for i, e in enumerate(events) if e.get("kind") == "brief" and e.get("role") == role]
    step = [e for e in events[starts[-1]:] if e.get("role") == role] if starts else []
    child = next((e for e in reversed(step) if e.get("kind") == "child"), None)
    if not child:
        return f"trace: {role}: no record of its run yet (the tracer reads it when the child ends)"
    calls = [e for e in step if e.get("kind") == "tool"]
    failed = [e for e in calls if e.get("ok") is False]
    heavy = max(calls, key=lambda e: e.get("out") or 0, default=None)
    line = (f"trace: {role}: {usd(child.get('cost'))}, {k(tokens(child))} tokens (in {k(child.get('input_tokens'))}, out "
            f"{k(child.get('output_tokens'))}, cache read {k(child.get('cache_read_input_tokens'))}, cache write "
            f"{k(child.get('cache_creation_input_tokens'))}), {child.get('turns', 0)} turns, {len(calls)} tool calls, "
            f"{len(failed)} failed, {seconds(child.get('ms'))}" + (f", model {child['model']}" if child.get("model") else ""))
    if heavy and heavy.get("out"):
        line += f"\n  largest result: {heavy.get('tool')} {heavy.get('target') or ''}: {k(heavy.get('out'))} chars"
    line += "".join(f"\n  failed: {failure_text(e)}" for e in failed)
    skipped = [e for e in events[starts[-1]:] if e.get("kind") == "copy-skipped"] if starts else []
    if skipped:
        line += f"\n  {skipped[-1].get('reason')}"
    return line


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
             "| role | runs | failures | rejected reports | guard denials | tokens per run | cost per run | time per run |",
             "|---|---|---|---|---|---|---|---|"]
    for role, row in totals.items():
        runs = row["runs"]
        per = k(tokens(row) / runs) if runs else (k(tokens(row)) + " in all (approx.)" if row.get("approx") else "-")
        cost = usd(row["cost"] / runs) if runs else (usd(row["cost"]) + " in all" if row.get("approx") else "-")
        lines.append(f"| {role} | {runs} | {row['failures']} | {row['rejected']} | {row['denied']} | {per} | {cost} | "
                     f"{seconds(row['ms'] / runs) if runs else '-'} |")
    lines += ["", "Most frequent failures:" if signatures else "Failures: none"]
    lines += [f"- {n}× {text}" for text, n in signatures.most_common(10)]
    return "\n".join(lines) + "\n"
