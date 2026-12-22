#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Shared setup for the family's unit tests.

SignedPluginCase runs everything from a throwaway copy of the plugin whose allowed_signers
holds a throwaway key, so the owner's real key and permission are never needed or touched.
"""
import hashlib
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


class SignedPluginCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="family-test-")).resolve()
        self.plugin = self.tmp / "family"
        shutil.copytree(PLUGIN, self.plugin, ignore=shutil.ignore_patterns("INTEGRITY", "INTEGRITY.sig", "__pycache__"))
        self.key = self.tmp / "owner_key"
        keygen(self.key)
        pub = " ".join(self.key.with_suffix(".pub").read_text().split()[:2])
        (self.plugin / "security" / "allowed_signers").write_text(
            f'owner@multi-agent-family namespaces="family-permission,family-integrity" {pub}\n')
        # The second checks pin the owner's key by the hash of allowed_signers: here, the throwaway one.
        real, mine = (hashlib.sha256((folder / "security/allowed_signers").read_bytes()).hexdigest()
                      for folder in (PLUGIN, self.plugin))
        for name in ("hooks/write_guard.py", "bin/family"):
            code = (self.plugin / name).read_text()
            assert real in code, f"{name}: OWNER_SIGNERS is not the sha256 of security/allowed_signers"
            (self.plugin / name).write_text(code.replace(real, mine))
        # The tests own their revocation list: the real one revokes real IDs.
        (self.plugin / "security" / "revoked.txt").write_text("# test revocation list\n")
        self.perm_dir = self.tmp / "perm"
        self.perm_dir.mkdir()
        self.machine = self.gate("machine-id").stdout.strip()
        self.sign_release()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def env(self):
        # offline: the pricing page is a local file that tests write when they need one
        return dict(os.environ, FAMILY_PERMISSION_DIR=str(self.perm_dir), FAMILY_MACHINE_ID="test-machine-a",
                    FAMILY_PRICES_URL=(self.tmp / "pricing.md").as_uri(),
                    FAMILY_RELEASE_URL=(self.tmp / "released").as_uri())

    def gate(self, *args, stdin=None):
        return subprocess.run(["python3", str(self.plugin / "security" / "gate.py"), *args],
                              input=stdin, capture_output=True, text=True, env=self.env())

    def sign_release(self, released="2026-12-01T10:00:00Z"):
        integrity = self.plugin / "security" / "INTEGRITY"
        integrity.write_text(f"# released {released}\n" + self.gate("manifest").stdout)
        sign(self.key, "family-integrity", integrity)

    def switch_off_gate(self):
        """What someone who edits one place does: gate.check() says yes to everything."""
        with open(self.plugin / "security" / "gate.py", "a") as code:
            code.write("\n\ndef check():\n    return {'id': 'x', 'grantee': 'x', 'scope': 'use'}\n")

    def permit(self, key=None, **fields):
        values = {"id": "FAM-2026-0001", "grantee": "Jane Doe", "github": "janedoe",
                  "scope": "use", "machines": self.machine, "issued": "2026-12-11", "expires": "2099-12-31"}
        values.update(fields)
        perm = self.perm_dir / "permission.txt"
        perm.write_text("".join(f"{k}={v}\n" for k, v in values.items()))
        sign(key or self.key, "family-permission", perm)
        return perm

    def project(self, name="project"):
        """A throwaway git repository to run the family in."""
        folder = self.tmp / name
        folder.mkdir()
        subprocess.run(["git", "init", "-q", str(folder)], check=True)
        return folder
