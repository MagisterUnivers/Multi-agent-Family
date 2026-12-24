#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Unit tests for plugins/family/lib/leaks.py (module 30). Every key here is made up and put together at
run time, so no file of the repo holds anything that looks like one.

Run: python3 scripts/test_leaks.py
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "family" / "lib"))
import leaks  # noqa: E402

MADE_UP = "q7Zp" + "4Lm9Xw2Rt6Vb8Nc3"
GUID = "3f9a1c7e" + "-52bd-4e86-9d07-b6c4e1f8a235"


class LeaksTest(unittest.TestCase):
    def setUp(self):
        self.top = Path(tempfile.mkdtemp(prefix="family-leaks-")).resolve()
        subprocess.run(["git", "init", "-q", str(self.top)], check=True)
        leaks.secrets.cache_clear()

    def tearDown(self):
        shutil.rmtree(self.top)

    def env(self, text, name=".env"):
        (self.top / name).parent.mkdir(parents=True, exist_ok=True)
        (self.top / name).write_text(text)
        leaks.secrets.cache_clear()

    def commit(self, name, text):
        (self.top / name).write_text(text)
        subprocess.run(["git", "-C", str(self.top), "add", "-f", name], check=True)
        subprocess.run(["git", "-C", str(self.top), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"], check=True)

    def test_a_value_is_named_and_never_shown(self):
        self.env(f"export STRIPE_KEY='{MADE_UP}'  # live\n")
        self.assertEqual(leaks.found(f'const k = "{MADE_UP}"', self.top), ["the value of STRIPE_KEY (.env)"])
        self.assertEqual(leaks.found("const k = process.env.STRIPE_KEY", self.top), [])

    def test_every_way_to_write_a_variable(self):
        for line in (f"A_TOKEN={MADE_UP}", f'A_TOKEN="{MADE_UP}"', f"A_TOKEN = '{MADE_UP}' # note", f"A_TOKEN={MADE_UP} # note",
                     f"  export A_TOKEN={MADE_UP}\r", f"A_TOKEN: {MADE_UP}"):
            with self.subTest(line=line):
                self.env(f"FIRST=1\n{line}\nLAST=2\n")
                self.assertEqual(leaks.found(MADE_UP, self.top), ["the value of A_TOKEN (.env)"])

    def test_env_files_of_a_monorepo_but_not_of_its_packages(self):
        self.env(f"A_TOKEN={MADE_UP}\n", "apps/web/.env.local")
        self.assertEqual(leaks.found(MADE_UP, self.top), ["the value of A_TOKEN (apps/web/.env.local)"])
        self.env("", "apps/web/.env.local")
        self.env(f"B_TOKEN={MADE_UP}\n", "deploy/prod.env")
        self.assertEqual(leaks.found(MADE_UP, self.top), ["the value of B_TOKEN (deploy/prod.env)"])
        self.env("", "deploy/prod.env")
        self.env(f"A_TOKEN={MADE_UP}\n", "sample.env")
        self.env(f"A_TOKEN={MADE_UP}\n", "node_modules/x/.env")
        self.env(f"A_TOKEN={MADE_UP}\n", ".env.example")
        self.assertEqual(leaks.found(MADE_UP, self.top), [])

    def test_ordinary_values_pass(self):
        self.env("DEBUG=true\nPORT=3000\nAPI_KEY=short\nHOST=localhost\nTOKEN_TTL=864000000\nAUTH_PROVIDER=cognito-pool\n"
                 "API_URL=https://api.example.com/v2/users\nDB_PASSWORD=postgres\nAPP=my-company-app-version-2026\n"
                 "DATABASE_URL=postgres://postgres:postgres@localhost:5432/app\nNEW_KEY=your-api-key-here\nB_KEY=${A_KEY}\n"
                 "REGION=us-east-1\nSORT_KEY=createdAt\nSTORAGE_KEY=theme-preference\nFAKE_KEY=00000000-0000-4000-8000-000000000000\n")
        self.assertEqual(leaks.secrets(self.top), {})

    def test_a_password_or_key_inside_an_address(self):
        self.env("DATABASE_URL=postgres://app:Tr0ub4dor%263x@db.host/app\n"
                 f"FEED=https://jobs.host/feed/{GUID}\nMSSQL=Server=db;User=sa;Password=Tr0ub4dorX9;\n")
        for text, name in (("Tr0ub4dor&3x", "DATABASE_URL"), ("Tr0ub4dor%263x", "DATABASE_URL"), (f"id: {GUID}", "FEED"),
                           ("pwd Tr0ub4dorX9", "MSSQL")):
            with self.subTest(text=text):
                self.assertEqual(leaks.found(text, self.top), [f"the value of {name} (.env)"])
        self.assertEqual(leaks.found("https://jobs.host/feed/ and db.host/app", self.top), [])

    def test_a_short_value_counts_as_a_whole_word(self):
        self.env("ADMIN_PASSWORD=hunter22\n")
        self.assertEqual(leaks.found("hunter2284 xhunter22", self.top), [])
        self.assertTrue(leaks.found("login('hunter22')", self.top))

    def test_a_multi_line_key(self):
        body = MADE_UP * 3
        for value in (f'"-----BEGIN RSA PRIVATE KEY-----\n{body}\n-----END RSA PRIVATE KEY-----"',
                      f'"-----BEGIN RSA PRIVATE KEY-----\\n{body}\\n-----END RSA PRIVATE KEY-----"'):
            self.env(f"SIGN_KEY={value}\n")
            self.assertEqual(leaks.found(body, self.top), ["the value of SIGN_KEY (.env)"])

    def test_known_shapes_need_no_env_file(self):
        for label, key in (("a GitHub token", "gh" + "p_" + MADE_UP * 2), ("an AWS access key", "AK" + "IAQ7ZP4LM9XW2RT6VB"),
                           ("a Stripe key", "sk" + "_live_" + MADE_UP), ("an Anthropic key", "sk" + "-ant-" + MADE_UP),
                           ("a private key", "-----BEGIN " + "PRIVATE KEY-----\n" + MADE_UP * 3)):
            with self.subTest(label=label):
                self.assertEqual(leaks.found(f"x = '{key}'", self.top), [label])
        self.assertEqual(leaks.found("if '-----BEGIN PRIVATE KEY-----' in text: AKIA" + "IOSFODNN7EXAMPLE", self.top), [])

    def test_a_committed_value_passes(self):
        self.env(f"PUBLIC_KEY={MADE_UP}\n")
        self.assertTrue(leaks.found(MADE_UP, self.top))
        self.commit(".env.example", f"PUBLIC_KEY={MADE_UP}\n")
        self.assertEqual(leaks.found(MADE_UP, self.top), [])

    def test_the_familys_own_commit_is_not_the_projects_history(self):
        """Module 35: a part's worktree starts from a commit of the family's that holds the human's uncommitted files."""
        self.env(f"A_TOKEN={MADE_UP}\n")
        self.commit("README.md", "a project\n")
        (self.top / "notes.md").write_text(f"the key is {MADE_UP}\n")  # the human never committed it
        git = ["git", "-C", str(self.top), "-c", "user.name=family", "-c", "user.email=family@localhost"]
        subprocess.run([*git, "add", "-f", "notes.md"], check=True)
        subprocess.run([*git, "commit", "-qm", "family: part 2's base"], check=True)
        self.assertEqual(leaks.found(MADE_UP, self.top), ["the value of A_TOKEN (.env)"])
        self.commit(".env.example", f"A_TOKEN={MADE_UP}\n")  # the project's own commit makes it public
        self.assertEqual(leaks.found(MADE_UP, self.top), [])

    def test_a_parts_copy_is_known_by_its_place_too(self):
        """The human's git settings (GIT_AUTHOR_EMAIL, a commit hook) may change the sign of the family's commit."""
        self.env(f"A_TOKEN={MADE_UP}\n")
        self.commit("README.md", "a project\n")
        copy = self.top / ".family/worktrees/task/part-1"
        subprocess.run(["git", "-C", str(self.top), "worktree", "add", "--detach", "-q", str(copy), "HEAD"], check=True)
        (copy / "notes.md").write_text(f"the key is {MADE_UP}\n")
        git = ["git", "-C", str(copy), "-c", "user.name=someone", "-c", "user.email=someone@example.com"]
        subprocess.run([*git, "add", "-f", "notes.md"], check=True)
        subprocess.run([*git, "commit", "-qm", "[hook] family: part 1's base"], check=True)
        self.assertEqual(leaks.found(MADE_UP, self.top, copy), ["the value of A_TOKEN (.env)"])

    def test_kept_text_is_not_the_childs(self):
        self.env(f"A_TOKEN={MADE_UP}\n")
        self.assertEqual(leaks.found(f"b {MADE_UP}", self.top, kept=f"a {MADE_UP}"), [])

    def test_clean_replaces_values_shapes_and_json_forms(self):
        value = 'a"b\\c' + MADE_UP
        self.env(f"A_TOKEN='{value}'\n")
        import json
        for text in (value, json.dumps({"t": value}), json.dumps({"t": json.dumps({"u": value})}), "gh" + "p_" + MADE_UP * 2):
            with self.subTest(text=text):
                self.assertNotIn(MADE_UP, leaks.clean(text, self.top))
        self.assertEqual(json.loads(leaks.clean(json.dumps({"t": value}), self.top)), {"t": "[secret]"})
        self.assertEqual(leaks.clean("PORT=3000", self.top), "PORT=3000")


if __name__ == "__main__":
    unittest.main()
