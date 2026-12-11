#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Unit tests for plugins/family/security/gate.py.

Each test runs the gate from a throwaway copy of the plugin whose allowed_signers holds a
throwaway key, so the owner's real key is never needed or touched.
Run: python3 scripts/test_gate.py
"""
import json
import unittest

from testkit import SignedPluginCase, keygen, sign


class GateTest(SignedPluginCase):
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

    # session
    def test_session_prints_permission_token_and_cli(self):
        self.permit()
        result = self.gate("session")
        self.assertEqual(result.returncode, 0, result.stdout)
        lines = result.stdout.splitlines()
        self.assertEqual(lines[0], "family: licensed to Jane Doe (FAM-2026-0001, use)")
        self.assertRegex(lines[1], r"^token: [0-9a-f]{32}$")
        self.assertEqual(lines[2], f'cli: python3 "{self.plugin / "bin" / "family"}"')
        token = lines[1].split()[1]
        stored = [p.name for p in (self.perm_dir / "sessions").iterdir()]
        self.assertEqual(len(stored), 1)
        self.assertNotIn(token, stored[0])  # only a hash is kept

    def test_each_session_gets_a_new_token(self):
        self.permit()
        self.assertNotEqual(self.gate("session").stdout.splitlines()[1], self.gate("session").stdout.splitlines()[1])

    def test_session_without_permission_blocks_and_issues_nothing(self):
        self.assertBlocked(self.gate("session"), "No permission ID found")
        self.assertFalse((self.perm_dir / "sessions").exists())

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
