#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Permission gate for the family plugin.

This file enforces the Multi-agent Family license (see LICENSE, section 4). The family is
proprietary and runs only with a permission ID signed by its owner. Removing, bypassing or
weakening these checks, or running a modified copy, breaches the license.

Usage:
  gate.py check       verify the permission and the plugin's integrity; prints one line
  gate.py hook        PreToolUse hook: reads the hook input on stdin, denies family:* spawns
  gate.py session     check, then start a run: prints the permission line, a session
                      token, the family CLI command and whether this copy is the released
                      version; Mom passes the token to every child
  gate.py manifest    print the integrity manifest of the plugin (used by sign-release.sh)
  gate.py machine-id  print this machine's ID, to send with a permission request

The permission lives in $FAMILY_PERMISSION_DIR (default ~/.claude/family/):
permission.txt and permission.txt.sig, signed by the owner's family key.
A permission works only on the machines listed in it (machines=<id>,<id>).
Session tokens are kept as hashes in <permission dir>/sessions/ for 24 hours.

One network call, in `session` only: it downloads the signed manifest and the revocation
list from the family's public repository ($FAMILY_RELEASE_URL overrides the address, for
tests). The request carries nothing about the user, the machine or the project.
"""
import datetime
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SECURITY = PLUGIN_ROOT / "security"
SIGNERS = SECURITY / "allowed_signers"
REVOKED = SECURITY / "revoked.txt"
INTEGRITY = SECURITY / "INTEGRITY"
INTEGRITY_SIG = SECURITY / "INTEGRITY.sig"
IDENTITY = "owner@multi-agent-family"
NS_PERMISSION = "family-permission"
NS_INTEGRITY = "family-integrity"
SCOPES = {"use", "team", "owner"}
SKIP_NAMES = {".DS_Store", "__pycache__"}
MACHINE_SALT = "multi-agent-family:"
SESSION_TTL = 24 * 3600
RELEASE_URL = "https://raw.githubusercontent.com/MagisterUnivers/Multi-agent-Family/main/plugins/family/security"
RELEASE_WAIT = 5  # seconds
UPDATE = ("claude plugin marketplace update multi-agent-family", "claude plugin update family@multi-agent-family")
AUTO_UPDATE = "To get updates automatically: /plugin > Marketplaces > multi-agent-family > turn auto-update on."

HOW_TO_ASK = (
    "Multi-agent Family is proprietary (© 2026 Andrii Shaposhnikov) and runs only with a permission ID. "
    "Ask by email: andrii.shaposhnikov.dev@gmail.com, or open a permission request: "
    "https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml"
)


class GateError(Exception):
    pass


def permission_dir() -> Path:
    return Path(os.environ.get("FAMILY_PERMISSION_DIR", Path.home() / ".claude" / "family"))


def raw_machine_id() -> str:
    """The hardware UUID on macOS, /etc/machine-id on Linux. FAMILY_MACHINE_ID overrides it (tests)."""
    override = os.environ.get("FAMILY_MACHINE_ID")
    if override:
        return override.strip()
    if sys.platform == "darwin":
        out = subprocess.run(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"],
                             capture_output=True, text=True, timeout=10).stdout
        for line in out.splitlines():
            if "IOPlatformUUID" in line:
                return line.split('"')[-2].strip()
    for path in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        if Path(path).exists():
            value = Path(path).read_text().strip()
            if value:
                return value
    raise GateError("This machine's ID cannot be read, so the permission cannot be checked.")


def machine_id() -> str:
    """A salted hash of the hardware ID: identifies the machine for the family only."""
    return hashlib.sha256((MACHINE_SALT + raw_machine_id()).encode()).hexdigest()[:32]


def ssh_keygen() -> str:
    found = shutil.which("ssh-keygen") or ("/usr/bin/ssh-keygen" if Path("/usr/bin/ssh-keygen").exists() else None)
    if not found:
        raise GateError("ssh-keygen is not installed, so the permission cannot be verified.")
    return found


def verify_signature(data: bytes, signature: Path, namespace: str) -> bool:
    result = subprocess.run(
        [ssh_keygen(), "-Y", "verify", "-f", str(SIGNERS), "-I", IDENTITY, "-n", namespace, "-s", str(signature)],
        input=data, capture_output=True, timeout=30,
    )
    return result.returncode == 0


def parse_permission(text: str) -> dict:
    fields = {}
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line and "=" in line:
            key, value = line.split("=", 1)
            fields[key.strip()] = value.strip()
    for key in ("id", "grantee", "scope", "expires", "machines"):
        if not fields.get(key):
            raise GateError(f"The permission file has no '{key}'.")
    if fields["scope"] not in SCOPES:
        raise GateError(f"Unknown permission scope '{fields['scope']}'.")
    return fields


def listed_ids(text: str) -> set:
    return {line.split("#", 1)[0].strip() for line in text.splitlines()} - {""}


def revoked_ids() -> set:
    return listed_ids(REVOKED.read_text()) if REVOKED.exists() else set()


def plugin_files():
    for path in sorted(PLUGIN_ROOT.rglob("*")):
        rel = path.relative_to(PLUGIN_ROOT)
        if path.is_dir() or any(part in SKIP_NAMES or part.endswith(".pyc") for part in rel.parts):
            continue
        if path in (INTEGRITY, INTEGRITY_SIG):
            continue
        yield rel.as_posix(), path


def manifest() -> str:
    return "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}\n" for rel, p in plugin_files())


def parse_manifest(text: str) -> tuple:
    """(when it was signed, {file: hash}); the first line is `# released <UTC time>`."""
    released = re.match(r"# released (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)$", text.split("\n", 1)[0])
    files = dict(reversed(line.split("  ", 1)) for line in text.splitlines() if line and not line.startswith("#"))
    return released.group(1) if released else "", files


def check_integrity() -> None:
    if not INTEGRITY.exists() or not INTEGRITY_SIG.exists():
        raise GateError("This copy of the plugin has no signed integrity manifest.")
    recorded = INTEGRITY.read_bytes()
    if not verify_signature(recorded, INTEGRITY_SIG, NS_INTEGRITY):
        raise GateError("The plugin's integrity manifest is not signed by the owner.")
    expected, actual = parse_manifest(recorded.decode())[1], parse_manifest(manifest())[1]
    changed = sorted(f for f in expected if f in actual and actual[f] != expected[f])
    added = sorted(set(actual) - set(expected))
    missing = sorted(set(expected) - set(actual))
    if changed or added or missing:
        parts = [f"{label}: {', '.join(files)}" for label, files in
                 (("changed", changed), ("added", added), ("missing", missing)) if files]
        raise GateError("This copy of the plugin was modified (" + "; ".join(parts) + ").")


def check() -> dict:
    folder = permission_dir()
    perm, sig = folder / "permission.txt", folder / "permission.txt.sig"
    if not perm.exists() or not sig.exists():
        raise GateError(f"No permission ID found in {folder}.")
    data = perm.read_bytes()
    if not verify_signature(data, sig, NS_PERMISSION):
        raise GateError("The permission ID is not signed by the owner, or it was edited.")
    fields = parse_permission(data.decode())
    if fields["expires"] != "never":
        try:
            expires = datetime.date.fromisoformat(fields["expires"])
        except ValueError:
            raise GateError(f"The permission has an unreadable expiry date '{fields['expires']}'.")
        if expires < datetime.date.today():
            raise GateError(f"Permission {fields['id']} expired on {fields['expires']}.")
    if fields["id"] in revoked_ids():
        raise GateError(f"Permission {fields['id']} was revoked.")
    allowed = {m.strip() for m in fields["machines"].split(",") if m.strip()}
    if machine_id() not in allowed:
        raise GateError(f"Permission {fields['id']} is not issued for this machine.")
    if fields["scope"] != "owner":
        check_integrity()
    return fields


def download(name: str) -> bytes:
    url = f"{os.environ.get('FAMILY_RELEASE_URL', RELEASE_URL)}/{name}"
    curl = shutil.which("curl")
    if curl:  # a hard time limit and the system's certificates, which python.org's Python on macOS lacks
        return subprocess.run([curl, "-q", "-fsSL", "--max-time", str(RELEASE_WAIT), url],
                              capture_output=True, check=True, timeout=RELEASE_WAIT + 1).stdout
    with urllib.request.urlopen(url, timeout=RELEASE_WAIT) as answer:
        return answer.read()


def released_version():
    """(when, {file: hash}, revoked IDs) of the plugin on main, or None when GitHub does not answer or the answer is
    not the owner's: its signature must hold, and the revocation list must be the one that manifest names."""
    try:
        with ThreadPoolExecutor(3) as pool:
            data, signature, revoked = pool.map(download, ("INTEGRITY", "INTEGRITY.sig", "revoked.txt"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "INTEGRITY.sig"
            path.write_bytes(signature)
            if not verify_signature(data, path, NS_INTEGRITY):
                return None
        when, files = parse_manifest(data.decode())
        if hashlib.sha256(revoked).hexdigest() != files.get("security/revoked.txt"):
            return None
        return when, files, listed_ids(revoked.decode())
    except Exception:  # whatever went wrong with the network or the answer never stops a run
        return None


def update_notice(mine: str, when: str) -> str:
    """What the human reads, word for word, when their copy is old. A clone installed as a folder is updated with
    git, an installed copy with Claude Code."""
    repo = PLUGIN_ROOT.parents[1]
    if (repo / ".git").exists() and (repo / ".claude-plugin").is_dir() and repo.parent.name != "marketplaces":
        commands, automatic = (f'git -C "{repo}" pull --ff-only',), ""
    else:
        commands, automatic = UPDATE, f"\n\n{AUTO_UPDATE}"
    return (f"A new version of Multi-agent Family is out (yours: {mine[:10] or 'unknown'}, released: {when[:10]}).\n\n"
            "Update it in a terminal:\n" + "".join(f"  {command}\n" for command in commands)
            + f"Then run /reload-plugins in Claude Code.{automatic}")


def version_line(fields: dict) -> str:
    """Whether this copy is the released one. A permission revoked on main stops here, however old the copy is."""
    released = released_version()
    if not released:
        return "version: not checked (GitHub did not answer, or not with the owner's signature)"
    when, files, revoked = released
    if fields["id"] in revoked:
        raise GateError(f"Permission {fields['id']} was revoked.")
    mine, my_files = parse_manifest(INTEGRITY.read_text() if INTEGRITY.exists() else "")
    if files != my_files and when > mine:
        return f"version: old\n\n{update_notice(mine, when)}"
    return f"version: current ({mine[:10] or 'unknown'})"


def sessions_dir() -> Path:
    return permission_dir() / "sessions"


def _session_file(token: str) -> Path:
    return sessions_dir() / hashlib.sha256(("family-session:" + token).encode()).hexdigest()[:32]


def new_session(fields: dict) -> str:
    """A token for one run, issued only after the gate passed. Only its hash is stored."""
    folder = sessions_dir()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    now = time.time()
    for old in folder.iterdir():
        try:
            if now - old.stat().st_mtime > SESSION_TTL:
                old.unlink()
        except OSError:
            pass
    token = secrets.token_hex(16)
    _session_file(token).write_text(fields["id"] + "\n")
    return token


def check_session(token: str) -> dict:
    """The gate, plus: the token was issued by `gate.py session` for this permission, under 24 hours ago."""
    fields = check()
    if not re.fullmatch(r"[0-9a-f]{32}", token or ""):
        raise GateError("No valid session token was given. Start the run with `gate.py session`.")
    record = _session_file(token)
    try:
        fresh = time.time() - record.stat().st_mtime <= SESSION_TTL
        issued_for = record.read_text().strip()
    except OSError:
        fresh, issued_for = False, ""
    if not fresh:
        raise GateError("The session token is unknown or expired. Start a new run with `gate.py session`.")
    if issued_for != fields["id"]:
        raise GateError("The session token belongs to another permission. Start a new run with `gate.py session`.")
    return fields


def fingerprint(fields: dict) -> str:
    """A short, stable handle of a permission for the owner's local logs. Not a secret: IDs are few and guessable,
    so anyone can hash them all and find the one behind it."""
    return hashlib.sha256(fields["id"].encode()).hexdigest()[:8]


def licensed_line(fields: dict) -> str:
    """Names the grantee on every start and in every brief: a leaked run shows whose permission it used."""
    return f"family: licensed to {fields['grantee']} ({fields['id']}, {fields['scope']})"


def this_machine() -> str:
    try:
        return f" Your machine ID for the request: {machine_id()}."
    except GateError:
        return ""


def run_check() -> int:
    try:
        print(licensed_line(check()))
        return 0
    except GateError as err:
        print(f"family: blocked. {err} {HOW_TO_ASK}{this_machine()}")
        return 1


def run_session() -> int:
    try:
        fields = check()
        version = version_line(fields)
        token = new_session(fields)
    except GateError as err:
        print(f"family: blocked. {err} {HOW_TO_ASK}{this_machine()}")
        return 1
    print(licensed_line(fields))
    print(f"token: {token}")
    print(f'cli: python3 "{PLUGIN_ROOT / "bin" / "family"}"')
    print(version)
    return 0


def run_hook() -> int:
    try:
        event = json.load(sys.stdin)
        tool_input = event.get("tool_input") or {}
        agent = str(tool_input.get("subagent_type") or "")
        if not agent.startswith("family:"):
            return 0
        check()
        return 0
    except GateError as err:
        reason = f"{err} {HOW_TO_ASK}{this_machine()}"
    except Exception as err:  # a broken gate must not let a family child through
        reason = f"The family permission gate failed ({type(err).__name__}: {err}). {HOW_TO_ASK}"
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))
    return 0


def main(argv) -> int:
    command = argv[1] if len(argv) > 1 else "check"
    if command == "check":
        return run_check()
    if command == "hook":
        return run_hook()
    if command == "session":
        return run_session()
    if command == "machine-id":
        try:
            print(machine_id())
            return 0
        except GateError as err:
            print(f"family: {err}")
            return 1
    if command == "manifest":
        sys.stdout.write(manifest())
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
