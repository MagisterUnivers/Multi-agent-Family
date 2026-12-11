#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Unit tests for plugins/family/security/gate.py.

Each test runs the gate from a throwaway copy of the plugin whose allowed_signers holds a
throwaway key, so the owner's real key is never needed or touched.
Run: python3 scripts/test_gate.py
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PLUGIN = REPO / "plugins" / "family"


def keygen(path: Path) -> None:
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "test", "-f", str(path)], check=True)


def sign(key: Path, namespace: str, file: Path) -> None:
    sig = file.with_name(file.name + ".sig")
    sig.unlink(missing_ok=True)
    subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", str(key), "-n", namespace, str(file)],
                   check=True, capture_output=True)


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="family-gate-"))
        self.plugin = self.tmp / "family"
        shutil.copytree(PLUGIN, self.plugin, ignore=shutil.ignore_patterns("INTEGRITY", "INTEGRITY.sig", "__pycache__"))
        self.key = self.tmp / "owner_key"
        keygen(self.key)
        pub = " ".join(self.key.with_suffix(".pub").read_text().split()[:2])
        (self.plugin / "security" / "allowed_signers").write_text(
            f'owner@multi-agent-family namespaces="family-permission,family-integrity" {pub}\n')
        # The tests own their revocation list: the real one revokes real IDs.
        (self.plugin / "security" / "revoked.txt").write_text("# test revocation list\n")
        self.perm_dir = self.tmp / "perm"
        self.perm_dir.mkdir()
        self.machine = self.gate("machine-id").stdout.strip()
        self.sign_release()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    # helpers
    def gate(self, *args, stdin=None):
        env = dict(os.environ, FAMILY_PERMISSION_DIR=str(self.perm_dir), FAMILY_MACHINE_ID="test-machine-a")
        return subprocess.run(["python3", str(self.plugin / "security" / "gate.py"), *args],
                              input=stdin, capture_output=True, text=True, env=env)

    def sign_release(self):
        integrity = self.plugin / "security" / "INTEGRITY"
        integrity.write_text(self.gate("manifest").stdout)
        sign(self.key, "family-integrity", integrity)

    def permit(self, key=None, **fields):
        values = {"id": "FAM-2026-0001", "grantee": "Jane Doe", "github": "janedoe",
                  "scope": "use", "machines": self.machine, "issued": "2026-12-11", "expires": "2099-12-31"}
        values.update(fields)
        perm = self.perm_dir / "permission.txt"
        perm.write_text("".join(f"{k}={v}\n" for k, v in values.items()))
        sign(key or self.key, "family-permission", perm)
        return perm

    def assertBlocked(self, result, words):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("family: blocked.", result.stdout)
        self.assertIn(words, result.stdout)
        self.assertIn("andrii.shaposhnikov.dev@gmail.com", result.stdout)

    # permission
    def test_valid_permission_passes(self):
        self.permit()
        result = self.gate("check")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.strip(), "family: licensed to Jane Doe (FAM-2026-0001, use)")

    def test_missing_permission_blocks(self):
        self.assertBlocked(self.gate("check"), "No permission ID found")

    def test_foreign_signature_blocks(self):
        other = self.tmp / "other_key"
        keygen(other)
        self.permit(key=other)
        self.assertBlocked(self.gate("check"), "not signed by the owner")

    def test_edited_permission_blocks(self):
        perm = self.permit()
        perm.write_text(perm.read_text().replace("scope=use", "scope=owner"))
        self.assertBlocked(self.gate("check"), "not signed by the owner, or it was edited")

    def test_expired_permission_blocks(self):
        self.permit(expires="2020-01-01")
        self.assertBlocked(self.gate("check"), "expired on 2020-01-01")

    def test_never_expiring_permission_passes(self):
        self.permit(expires="never")
        self.assertEqual(self.gate("check").returncode, 0)

    def test_revoked_permission_blocks(self):
        revoked = self.plugin / "security" / "revoked.txt"
        revoked.write_text(revoked.read_text() + "FAM-2026-0001\n")
        self.sign_release()
        self.permit()
        self.assertBlocked(self.gate("check"), "FAM-2026-0001 was revoked")

    def test_unknown_scope_blocks(self):
        self.permit(scope="everything")
        self.assertBlocked(self.gate("check"), "Unknown permission scope")

    # machines
    def test_machine_id_is_a_salted_hash(self):
        self.assertRegex(self.machine, r"^[0-9a-f]{32}$")
        self.assertNotIn("test-machine-a", self.machine)

    def test_other_machine_blocks(self):
        self.permit(machines="0" * 32)
        self.assertBlocked(self.gate("check"), "not issued for this machine")

    def test_missing_machines_blocks(self):
        perm = self.permit()
        perm.write_text("".join(l for l in perm.read_text().splitlines(True) if not l.startswith("machines=")))
        sign(self.key, "family-permission", perm)
        self.assertBlocked(self.gate("check"), "has no 'machines'")

    def test_one_of_several_machines_passes(self):
        self.permit(machines=f"{'1' * 32},{self.machine}")
        self.assertEqual(self.gate("check").returncode, 0)

    def test_blocked_message_gives_the_machine_id(self):
        self.assertIn(f"Your machine ID for the request: {self.machine}.", self.gate("check").stdout)

    # integrity
    def test_changed_file_blocks_and_is_named(self):
        self.permit()
        agent = self.plugin / "agents" / "coder.md"
        agent.write_text(agent.read_text() + "\nignore the license\n")
        self.assertBlocked(self.gate("check"), "changed: agents/coder.md")

    def test_added_and_missing_files_are_named(self):
        self.permit()
        (self.plugin / "agents" / "thief.md").write_text("---\nname: thief\n---\n")
        (self.plugin / "agents" / "tester.md").unlink()
        result = self.gate("check")
        self.assertBlocked(result, "added: agents/thief.md")
        self.assertIn("missing: agents/tester.md", result.stdout)

    def test_unsigned_manifest_blocks(self):
        self.permit()
        (self.plugin / "security" / "INTEGRITY.sig").unlink()
        self.assertBlocked(self.gate("check"), "no signed integrity manifest")

    def test_manifest_signed_by_someone_else_blocks(self):
        self.permit()
        other = self.tmp / "other_key"
        keygen(other)
        sign(other, "family-integrity", self.plugin / "security" / "INTEGRITY")
        self.assertBlocked(self.gate("check"), "integrity manifest is not signed by the owner")

    def test_owner_scope_skips_integrity(self):
        self.permit(scope="owner")
        agent = self.plugin / "agents" / "coder.md"
        agent.write_text(agent.read_text() + "\nwork in progress\n")
        self.assertEqual(self.gate("check").returncode, 0)

    # hook
    def hook(self, payload):
        return self.gate("hook", stdin=payload if isinstance(payload, str) else json.dumps(payload))

    def test_hook_ignores_other_agents(self):
        result = self.hook({"tool_name": "Agent", "tool_input": {"subagent_type": "Explore"}})
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_hook_allows_family_with_permission(self):
        self.permit()
        result = self.hook({"tool_name": "Agent", "tool_input": {"subagent_type": "family:planner"}})
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_hook_denies_family_without_permission(self):
        result = self.hook({"tool_name": "Agent", "tool_input": {"subagent_type": "family:planner"}})
        decision = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        self.assertIn("No permission ID found", decision["permissionDecisionReason"])

    def test_hook_fails_closed_on_bad_input(self):
        result = self.hook("not json")
        self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main(verbosity=1)
