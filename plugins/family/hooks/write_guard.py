#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Write guard: a PreToolUse hook on Write, Edit, MultiEdit, NotebookEdit, Bash and the Claude in Chrome tools.

It keeps every family:<role> child inside the paths its role may write and the commands it
may run (lib/roles.py: the commands in .family/stack.md and read-only git) and,
as part of enforcing the Multi-agent Family license (LICENSE, section 4), denies every
write of a family child when the permission gate fails. The main session and agents that
are not family children are never touched.

The license is checked twice, by two pieces of code that share nothing: gate.check() and
independent_check() below (module 29).

Any error inside the guard denies the write of a family child: a bug must not open a hole.
"""
import sys

sys.dont_write_bytecode = True  # never leave caches inside the signed plugin

import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PLUGIN_ROOT / "security"), str(PLUGIN_ROOT / "lib")]

import gate  # noqa: E402
import inbox  # noqa: E402
import leaks  # noqa: E402
import measure  # noqa: E402
import roles  # noqa: E402
import trace  # noqa: E402


class Denied(Exception):
    def __init__(self, message: str, note: str = ""):
        super().__init__(message)
        # a boundary the child hit, worth a note in the family inbox: what happened, without the command's
        # arguments (they can hold secrets)
        self.note = note


# ---------- the second license check (module 29)
# It repeats security/gate.py on purpose and calls nothing in it, so changing gate.check() alone does not switch
# the guard off. bin/family has a third one, second_look(). Do not merge them into a shared helper.

OWNER_SIGNERS = "5438b9162b77c8a75ecb59f7fb5f4cccb32ee5444dc2f786bf248ed74913f9c9"  # sha256 of allowed_signers
CROSS_CHECKED = ("security/gate.py", "bin/family", "hooks/hooks.json")  # the other two checks, and what starts this one


def signed_by_owner(data: bytes, signature: Path, namespace: str) -> bool:
    signers = PLUGIN_ROOT / "security" / "allowed_signers"
    if hashlib.sha256(signers.read_bytes()).hexdigest() != OWNER_SIGNERS:
        raise Denied("Second check: the plugin's allowed_signers does not hold the owner's key.")
    tool = shutil.which("ssh-keygen") or "/usr/bin/ssh-keygen"
    return subprocess.run([tool, "-Y", "verify", "-f", str(signers), "-I", "owner@multi-agent-family", "-n", namespace,
                           "-s", str(signature)], input=data, capture_output=True, timeout=30).returncode == 0


def hardware_id() -> str:
    given = os.environ.get("FAMILY_MACHINE_ID", "").strip()
    if given:
        return given
    if sys.platform == "darwin":
        listing = subprocess.run(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"], capture_output=True, text=True,
                                 timeout=10).stdout
        return re.search(r'"IOPlatformUUID" = "([^"]+)"', listing).group(1)
    known = [p for p in (Path("/etc/machine-id"), Path("/var/lib/dbus/machine-id")) if p.exists() and p.read_text().strip()]
    return known[0].read_text().strip()


def independent_check() -> None:
    """Raises Denied unless the permission is the owner's, current, for this machine and not revoked, and the files
    that hold the other checks are the released ones (as in gate.py, not for the owner's own working copy)."""
    folder = Path(os.environ.get("FAMILY_PERMISSION_DIR") or Path.home() / ".claude" / "family")
    try:
        permission = (folder / "permission.txt").read_bytes()
        signed = signed_by_owner(permission, folder / "permission.txt.sig", "family-permission")
    except FileNotFoundError:
        signed = False
    if not signed:
        raise Denied("Second check: there is no permission ID signed by the owner.")
    lines = [line.split("#", 1)[0] for line in permission.decode().splitlines()]
    held = {k.strip(): v.strip() for k, _, v in (line.partition("=") for line in lines)}
    if held["expires"] != "never" and datetime.date.fromisoformat(held["expires"]) < datetime.date.today():
        raise Denied(f"Second check: permission {held['id']} expired on {held['expires']}.")
    me = hashlib.sha256(f"multi-agent-family:{hardware_id()}".encode()).hexdigest()[:32]
    if me not in re.split(r"\s*,\s*", held["machines"]):
        raise Denied(f"Second check: permission {held['id']} is not issued for this machine.")
    revoked = (PLUGIN_ROOT / "security" / "revoked.txt").read_text()
    if re.search(rf"^\s*{re.escape(held['id'])}\s*(#|$)", revoked, re.M):
        raise Denied(f"Second check: permission {held['id']} was revoked.")
    if held["scope"] == "owner":
        return
    manifest = PLUGIN_ROOT / "security" / "INTEGRITY"
    listed = manifest.read_bytes()
    if not signed_by_owner(listed, manifest.with_name("INTEGRITY.sig"), "family-integrity"):
        raise Denied("Second check: the plugin's integrity manifest is not signed by the owner.")
    for name in CROSS_CHECKED:
        line = f"{hashlib.sha256((PLUGIN_ROOT / name).read_bytes()).hexdigest()}  {name}"
        if line not in listed.decode().splitlines():
            raise Denied(f"Second check: {name} is not the released one.")


def texts(value, keys: tuple = (), key: str = "") -> list:
    """Every string in a tool's input, at any depth; with `keys`, only those under one of them."""
    if isinstance(value, dict):
        return [t for k, v in value.items() for t in texts(v, keys, k)]
    if isinstance(value, list):
        return [t for v in value for t in texts(v, keys, key)]
    return [value] if isinstance(value, str) and (not keys or key in keys) else []


def no_secret(agent: str, does: str, text: str, tops: tuple, kept: str = "") -> None:
    names = leaks.found(text, *tops, kept=kept)
    if names:
        raise Denied(f"family secret guard: {agent} may not {does} {', '.join(names)}. Use the variable's name, never "
                     f"its value. If it is no secret, report blocked: the human can commit it in .env.example. "
                     f"(agent_type={agent})", note=f"{agent} tried to {does} a secret's value")


def decide(event: dict):
    """Returns when the call may go ahead, with the input to use instead when it must change; raises Denied otherwise."""
    agent = str(event.get("agent_type") or "")
    if not agent.startswith("family:"):
        return
    role = agent.split(":", 1)[1]
    if role not in roles.ROLES:
        raise Denied(f"{agent} is not a family role the write guard knows, so it may write nothing.")
    try:
        gate.check()
    except gate.GateError as err:
        raise Denied(f"{err} {gate.HOW_TO_ASK}{gate.this_machine()}")
    independent_check()
    tool_input = event.get("tool_input") or {}
    cwd = Path(event.get("cwd") or os.getcwd())
    tool = str(event.get("tool_name") or "")
    tops = (roles.family_root(cwd), roles.project_root(cwd))  # a part's worktree has no .env of its own
    if tool == "Bash" or tool.startswith(roles.BROWSER_PREFIX):  # first: the denials below quote the command
        sent = " ".join(texts(tool_input))
        no_secret(agent, f"use {tool} with", f"{sent}\n{unquote(sent)}", tops)
    if tool.startswith(roles.BROWSER_PREFIX):
        why = roles.may_browse(role, tool[len(roles.BROWSER_PREFIX):], tool_input)
        if why:
            raise Denied(f"family browser guard: {agent} may not use {tool}: {why}. (agent_type={agent})",
                         note=f"{agent} used {tool}: {why}")
        if tool == roles.BROWSER_PREFIX + measure.TOOL:
            code = measure.script(str(tool_input.get("text")))
            # auto mode reviews a call before this hook: one changed here is refused, and it asks for the script itself.
            # A line break around the script changes nothing in it; any other difference is put right here (module 40)
            return None if code == str(tool_input.get("text")).strip() else {**tool_input, "text": code}
        return
    if event.get("tool_name") == "Bash":
        stack = roles.family_root(cwd) / roles.FAMILY / "stack.md"  # a worktree's commands are its project's
        allowed = roles.stack_commands(stack.read_text(), role) if stack.is_file() else []
        why = roles.may_run(role, str(tool_input.get("command") or ""), allowed)
        if why:
            # the program only: no arguments, and no VAR=value in front of it (that is where secrets sit)
            first = next((w for w in str(tool_input.get("command") or "").split() if "=" not in w), "?")
            raise Denied(f"family command guard: {agent} may not run `{tool_input.get('command')}`: {why}. "
                         f"(agent_type={agent})", note=f"{agent} ran `{first} …`: {why}")
        return
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        raise Denied("The write names no file, so the write guard cannot allow it.")
    root = roles.project_root(cwd)
    path = Path(target) if os.path.isabs(target) else cwd / target
    real = Path(os.path.realpath(path))
    family = roles.family_root(cwd)
    if family != root and Path(os.path.realpath(family / roles.FAMILY)) in (real, *real.parents):
        root = family  # a child in a worktree writes its task files in the main copy's .family/
    try:
        rel = PurePosixPath(real.relative_to(root).as_posix())
    except ValueError:
        raise Denied(f"family write guard: {agent} may not write {real}: it is outside the project {root}.",
                     note=f"{agent} wrote outside the project")
    if roles.is_env_file(rel.name) or roles.is_env_file(path.name):  # .env may be a link to another file
        raise Denied(f"family secret guard: {agent} may not write {rel}: the values there are the human's. Name the "
                     f"variable in .env.example and say in your report what the human has to set. (agent_type={agent})",
                     note=f"{agent} tried to write an .env file")
    if not roles.may_write(role, rel):
        selftest = rel.name.startswith("selftest-from-")  # the selftest's deliberate forbidden write
        raise Denied(f"family write guard: {agent} may not write {rel}. "
                     f"It may write only: {roles.where(role)}. (agent_type={agent})",
                     note="" if selftest else f"{agent} wrote {rel}, outside {roles.where(role)}")
    if roles.is_family_repo(root) and (roles.protected(rel) or roles.protected(roles.in_part_worktree(rel) or rel)):
        raise Denied(f"family write guard: {agent} may not write {rel}: in the family's own repo the license, "
                     f"the protection and its checks are changed only by the owner, by hand. (agent_type={agent})",
                     note=f"{agent} tried to write the protected {rel}")
    new = [str(rel), *texts(tool_input, ("content", "new_string", "new_source"))]
    no_secret(agent, "write", "\n".join(new), tops, kept="\n".join(texts(tool_input, ("old_string",))))


def main() -> int:
    try:
        event = json.load(sys.stdin)
        instead = decide(event)
        if instead:  # no permissionDecision: the human's own permission rules still apply to the changed call
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": instead}}))
        return 0
    except Denied as err:
        reason = str(err)
        root = roles.family_root(Path(event.get("cwd") or os.getcwd()))
        role = str(event.get("agent_type") or "").split(":", 1)[-1]
        if err.note:
            inbox.add("guard-denial", err.note, project=root.name, role=role)
        try:  # the trace of a denial must never turn it into a crash that lets the write through
            tool = str(event.get("tool_name") or "")
            trace.add(root, "tool", role=role, tool=tool, target=trace.target(tool, event.get("tool_input"), root),
                      ok=False, denied=True, error=trace.error_line(err.note or reason))
        except Exception:  # noqa: BLE001
            pass
    except Exception as err:  # unreadable input, or a bug past the family:* check: deny
        reason = f"The family write guard failed ({type(err).__name__}: {err}), so the write is denied."
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
