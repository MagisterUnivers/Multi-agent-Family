#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""The family inbox: failures of the family itself, for the Improver (module 5b).

One JSON object per line in <permission dir>/inbox/notes.jsonl, outside every project and
outside git. The CLI adds a note when a report is rejected, a fix loop hits its limit, a
child reports blocked or needs-human, or the human stops a run with a reason; the write
guard adds one for every denial. Children never write here.
"""
import contextlib
import datetime
import fcntl
import json
import os
import secrets
from pathlib import Path

import gate

KINDS = ("rejected-report", "fix-loop-limit", "blocked", "needs-human", "stopped", "guard-denial", "human", "review", "waiver",
         "audit", "human-fix")


def notes_file() -> Path:
    return gate.permission_dir() / "inbox" / "notes.jsonl"


@contextlib.contextmanager
def locked():
    """One writer at a time: the inbox is shared by every project and session on the machine."""
    path = notes_file()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(path.with_suffix(".lock"), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            yield path
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def add(kind: str, detail: str, project: str = "", task: str = "", role: str = "") -> str:
    """Appends a note and returns its id. Never raises: a note must not break a run."""
    try:
        now = datetime.datetime.now(datetime.timezone.utc)
        note = {
            "id": f"N-{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}",
            "at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "kind": kind if kind in KINDS else "human",
            "project": project, "task": task, "role": role,
            "detail": " ".join(str(detail).split())[:1000],
            "state": "open",
        }
        with locked() as path, open(path, "a", encoding="utf-8") as out:
            out.write(json.dumps(note, ensure_ascii=False) + "\n")
        return note["id"]
    except Exception:  # noqa: BLE001 - the inbox is best effort by design
        return ""


def read() -> list:
    path = notes_file()
    if not path.exists():
        return []
    notes = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            notes.append(json.loads(line))
        except ValueError:
            continue
    return notes


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rewrite(change, keep=lambda note: True) -> list:
    """Under the lock: change(note) -> bool for every note, then drops the notes keep() refuses.
    Returns the ids changed or dropped; the file is rewritten only when there are some."""
    with locked() as path:
        notes, touched = read(), []
        for note in notes:
            if change(note):
                touched.append(note.get("id"))
        kept = [n for n in notes if keep(n)]
        touched += [n.get("id") for n in notes if not keep(n)]
        if touched:
            tmp = path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text("".join(json.dumps(n, ensure_ascii=False) + "\n" for n in kept), encoding="utf-8")
            os.replace(tmp, path)
    return touched


def close(ids) -> list:
    """Marks open notes as done; returns the ids it found."""
    wanted = set(ids)

    def change(note):
        if note.get("id") in wanted and note.get("state") == "open":
            note.update(state="done", done_at=_now())
            return True
        return False
    return _rewrite(change)


def propose(ids, task: str) -> list:
    """The open notes a proposal cites become proposed (module 22): no later improvement sees them again."""
    wanted = set(ids)

    def change(note):
        if note.get("id") in wanted and note.get("state") == "open":
            note.update(state="proposed", proposal=task)
            return True
        return False
    return _rewrite(change)


def reopen(task: str) -> list:
    """A dropped proposal gives its notes back to the inbox."""
    def change(note):
        if note.get("state") == "proposed" and note.get("proposal") == task:
            note["state"] = "open"
            note.pop("proposal", None)
            return True
        return False
    return _rewrite(change)


def finish(task: str) -> list:
    """A built proposal's notes are done."""
    def change(note):
        if note.get("state") == "proposed" and note.get("proposal") == task:
            note.update(state="done", done_at=_now())
            return True
        return False
    return _rewrite(change)


def prune(days: int = 30) -> list:
    """Drops the notes done more than `days` ago from the file."""
    cutoff = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return _rewrite(lambda note: False,
                    keep=lambda note: note.get("state") != "done" or str(note.get("done_at") or note.get("at", "")) > cutoff)
