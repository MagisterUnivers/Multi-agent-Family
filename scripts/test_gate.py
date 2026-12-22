#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Unit tests for plugins/family/security/gate.py.

Each test runs the gate from a throwaway copy of the plugin whose allowed_signers holds a
throwaway key, so the owner's real key is never needed or touched.
Run: python3 scripts/test_gate.py
"""
import json
import shutil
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

    # version (module 28)
    def publish(self, released, revoked="", key=None):
        """What main on GitHub serves: the plugin with one more line in Mom's skill, signed at `released`."""
        mine, served = self.plugin, self.tmp / "released"
        other = self.tmp / "main"
        shutil.copytree(mine, other)
        with open(other / "skills/mom/SKILL.md", "a") as skill:
            skill.write("a newer line\n")
        (other / "security/revoked.txt").write_text("# revoked\n" + revoked)
        self.plugin = other
        self.sign_release(released)
        if key:
            sign(key, "family-integrity", other / "security/INTEGRITY")
        self.plugin = mine
        served.mkdir()
        for name in ("INTEGRITY", "INTEGRITY.sig", "revoked.txt"):
            shutil.copy(other / "security" / name, served)
        return served

    def version(self):
        result = self.gate("session")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.splitlines()[3]

    def test_an_old_copy_is_told_with_both_dates_and_the_commands(self):
        self.permit()
        self.publish("2027-01-05T09:00:00Z")
        self.assertEqual(self.version(), "version: old")
        self.assertEqual(self.gate("session").stdout.splitlines()[4:], [
            "",
            "A new version of Multi-agent Family is out (yours: 2026-12-01, released: 2027-01-05).",
            "",
            "Update it in a terminal:",
            "  claude plugin marketplace update multi-agent-family",
            "  claude plugin update family@multi-agent-family",
            "Then run /reload-plugins in Claude Code.",
            "",
            "To get updates automatically: /plugin > Marketplaces > multi-agent-family > turn auto-update on.",
        ])

    def test_a_clone_is_updated_with_git(self):
        self.permit(scope="owner")
        self.publish("2027-01-05T09:00:00Z")
        (self.tmp / ".claude-plugin").mkdir()
        (self.tmp / ".git").mkdir()
        self.plugin = self.plugin.rename(self.tmp / "moved")
        (self.tmp / "plugins").mkdir()
        self.plugin = self.plugin.rename(self.tmp / "plugins/family")
        out = self.gate("session").stdout
        self.assertIn(f'  git -C "{self.tmp}" pull --ff-only\nThen run /reload-plugins', out)
        self.assertNotIn("claude plugin", out)
        self.assertNotIn("auto-update", out)  # Claude Code never updates a clone

    def test_the_same_files_and_a_copy_newer_than_main_are_current(self):
        self.permit()
        served = self.publish("2026-11-01T09:00:00Z")
        self.assertEqual(self.version(), "version: current (2026-12-01)")
        for name in ("INTEGRITY", "INTEGRITY.sig", "revoked.txt"):
            shutil.copy(self.plugin / "security" / name, served)
        self.assertEqual(self.version(), "version: current (2026-12-01)")

    def test_signing_the_same_files_again_is_no_new_version(self):
        self.permit()
        served = self.publish("2026-11-01T09:00:00Z")
        manifest = (self.plugin / "security/INTEGRITY").read_text().replace("2026-12-01", "2027-02-01")
        (served / "INTEGRITY").write_text(manifest)
        sign(self.key, "family-integrity", served / "INTEGRITY")
        shutil.copy(self.plugin / "security/revoked.txt", served)
        self.assertEqual(self.version(), "version: current (2026-12-01)")

    def test_a_permission_revoked_on_main_stops_an_old_copy(self):
        self.permit()
        self.publish("2027-01-05T09:00:00Z", revoked="FAM-2026-0001  # left the team\n")
        self.assertEqual(self.gate("check").returncode, 0)  # the copy itself does not know yet
        self.assertBlocked(self.gate("session"), "FAM-2026-0001 was revoked")
        self.assertFalse(list((self.perm_dir / "sessions").glob("*")) if (self.perm_dir / "sessions").exists() else [])

    def test_what_the_owner_did_not_sign_is_ignored(self):
        self.permit()
        other = self.tmp / "other_key"
        keygen(other)
        served = self.publish("2027-01-05T09:00:00Z", revoked="FAM-2026-0001\n", key=other)
        self.assertIn("version: not checked", self.version())
        shutil.rmtree(served), shutil.rmtree(self.tmp / "main")
        served = self.publish("2027-01-05T09:00:00Z")
        (served / "revoked.txt").write_text("FAM-2026-0001\n")
        self.assertIn("version: not checked", self.version())

    def test_without_an_answer_the_session_starts(self):
        self.permit()
        self.assertIn("version: not checked", self.version())
        served = self.publish("2027-01-05T09:00:00Z")
        (served / "INTEGRITY").write_bytes(b"\xff\xfe not a manifest")
        sign(self.key, "family-integrity", served / "INTEGRITY")
        self.assertIn("version: not checked", self.version())

    def test_only_the_session_asks_github(self):
        self.permit()
        self.publish("2027-01-05T09:00:00Z", revoked="FAM-2026-0001\n")
        self.assertEqual(self.gate("check").returncode, 0)
        event = json.dumps({"tool_input": {"subagent_type": "family:coder"}})
        self.assertEqual(self.gate("hook", stdin=event).stdout, "")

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
