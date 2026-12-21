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


def close(ids) -> list:
    """Marks notes as done; returns the ids it found."""
    wanted, found = set(ids), []
    with locked() as path:
        notes = read()
        for note in notes:
            if note.get("id") in wanted and note.get("state") == "open":
                note["state"] = "done"
                found.append(note["id"])
        if not found:
            return found
        tmp = path.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text("".join(json.dumps(n, ensure_ascii=False) + "\n" for n in notes), encoding="utf-8")
        os.replace(tmp, path)
    return found
