#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Unit tests for plugins/family/bin/family, the CLI behind Mom.

Each test runs the CLI in a throwaway git project, with the plugin copy and permission
from testkit, and plays the children by writing their files and reports by hand.
Run: python3 scripts/test_family_cli.py
"""
import datetime
import json
import subprocess
import unittest

from testkit import SignedPluginCase

TODAY = datetime.date.today().isoformat()


class FamilyCliTest(SignedPluginCase):
    def setUp(self):
        super().setUp()
        self.permit()
        self.root = self.project()
        self.token = self.gate("session").stdout.splitlines()[1].split()[1]

    def family(self, *args, cwd=None, ok=True):
        result = subprocess.run(["python3", str(self.plugin / "bin" / "family"), *args], cwd=cwd or self.root,
                                capture_output=True, text=True, env=self.env())
        if ok is not None:
            self.assertEqual(result.returncode, 0 if ok else 1, result.stdout + result.stderr)
        return result.stdout

    def status(self, task):
        return json.loads((self.root / ".family/tasks" / task / "status.json").read_text())

    def task(self, *route, title="Add a login button"):
        task = self.family("new", title).strip()
        if route:
            self.family("route", task, *route)
        return task

    def child(self, task, role, status="done", token=None, files=None, output=True):
        """Plays a child: writes its main output and its report."""
        folder = self.root / ".family/tasks" / task
        main = {"planner": "plan.md", "designer": "design/design.md", "coder": "changes.md",
                "tester": "test-report.md", "reviewer": "review.md"}[role]
        if output:
            (folder / main).parent.mkdir(parents=True, exist_ok=True)
            (folder / main).write_text("placeholder\n")
        (folder / role).mkdir(exist_ok=True)
        (folder / role / "report.md").write_text(
            f"status: {status}\ntoken: {token or self.token}\nfiles: {main if files is None else files}\n---\nsummary\n")

    def step(self, task, role, **kw):
        self.family("brief", task, role, self.token)
        self.child(task, role, **kw)
        return self.family("report", task, role, self.token)

    # init
    def test_init_creates_role_folders_and_excludes_family(self):
        self.family("init")
        for role in ("planner", "designer", "coder", "tester", "reviewer"):
            self.assertIn(f"# {role} memory", (self.root / f".family/roles/{role}/MEMORY.md").read_text())
            self.assertTrue((self.root / f".family/roles/{role}/incidents").is_dir())
        self.assertIn(".family/", (self.root / ".git/info/exclude").read_text().splitlines())
        self.assertFalse((self.root / ".gitignore").exists())
        status = subprocess.run(["git", "status", "--porcelain"], cwd=self.root, capture_output=True, text=True).stdout
        self.assertEqual(status, "")

    def test_init_is_idempotent_and_keeps_memory(self):
        self.family("init")
        memory = self.root / ".family/roles/coder/MEMORY.md"
        memory.write_text(memory.read_text() + "2026-12-11 — a lesson\n")
        self.family("init")
        self.assertIn("a lesson", memory.read_text())
        self.assertEqual((self.root / ".git/info/exclude").read_text().count(".family/"), 1)

    def test_init_in_a_worktree_uses_the_shared_exclude_file(self):
        subprocess.run(["git", "-C", str(self.root), "commit", "-q", "--allow-empty", "-m", "init"], check=True,
                       env=dict(self.env(), GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"))
        tree = self.tmp / "tree"
        subprocess.run(["git", "-C", str(self.root), "worktree", "add", "-q", str(tree)], check=True)
        self.family("init", cwd=tree)
        self.assertTrue((tree / ".family/roles/planner/MEMORY.md").exists())
        self.assertIn(".family/", (self.root / ".git/info/exclude").read_text())

    def test_init_from_a_subfolder_uses_the_git_top_level(self):
        sub = self.root / "packages/web"
        sub.mkdir(parents=True)
        self.family("init", cwd=sub)
        self.assertTrue((self.root / ".family/roles").is_dir())
        self.assertFalse((sub / ".family").exists())

    # new
    def test_new_writes_brief_and_status(self):
        task = self.task()
        self.assertEqual(task, f"{TODAY}-add-a-login-button")
        brief = (self.root / ".family/tasks" / task / "brief.md").read_text()
        self.assertIn("# Brief: Add a login button", brief)
        self.assertIn("family: licensed to Jane Doe (FAM-2026-0001, use)", brief)
        status = self.status(task)
        self.assertEqual((status["permission"], status["state"], status["route"]), ("FAM-2026-0001", "new", []))

    def test_task_ids_are_slugs_and_clashes_get_a_number(self):
        self.assertEqual(self.task(title="Fix: the  Header/Nav!"), f"{TODAY}-fix-the-header-nav")
        self.assertEqual(self.task(title="fix the header nav"), f"{TODAY}-fix-the-header-nav-2")
        self.assertEqual(self.task(title="Fix the header NAV"), f"{TODAY}-fix-the-header-nav-3")
        self.assertLessEqual(len(self.task(title="x" * 80)), len(TODAY) + 1 + 40)
        self.assertEqual(self.task(title="!!!"), f"{TODAY}-task")

    # route and brief
    def test_route_rejects_unknown_and_repeated_roles(self):
        task = self.task()
        self.assertIn("Unknown role", self.family("route", task, "planner", "architect", ok=False))
        self.assertIn("at most once", self.family("route", task, "coder", "tester", "coder", ok=False))

    def test_route_can_change_until_the_first_report(self):
        task = self.task("planner", "coder")
        self.family("route", task, "coder", "tester")
        self.step(task, "coder")
        self.assertIn("already started", self.family("route", task, "planner", ok=False))

    def test_brief_names_the_paths_and_the_token(self):
        task = self.task("planner", "coder")
        brief = self.family("brief", task, "planner", self.token)
        folder = self.root / ".family/tasks" / task
        self.assertIn(f"Session token: `{self.token}`", brief)
        self.assertIn(f"`{folder / 'brief.md'}`", brief)
        self.assertIn(f"`{folder / 'plan.md'}`", brief)
        self.assertIn(f"`{folder / 'planner' / 'report.md'}`", brief)
        self.assertIn("status: done | blocked | needs-human", brief)
        self.assertEqual(self.status(task)["state"], "running")

    def test_brief_only_for_the_next_role(self):
        task = self.task("planner", "coder")
        self.assertIn("next child", self.family("brief", task, "coder", self.token, ok=False))

    def test_brief_and_report_need_a_valid_token(self):
        task = self.task("coder")
        for token in ("", "0" * 32, "not-a-token"):
            with self.subTest(token=token):
                self.assertIn("blocked", self.family("brief", task, "coder", token, ok=False))
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder")
        self.assertIn("session token", self.family("report", task, "coder", "0" * 32, ok=False))

    def test_tester_brief_lists_the_coder_output(self):
        task = self.task("coder", "tester")
        self.step(task, "coder")
        self.assertIn("changes.md", self.family("brief", task, "tester", self.token))

    # report
    def test_full_route_finishes(self):
        task = self.task("planner", "coder", "tester", "reviewer")
        for role in ("planner", "coder", "tester"):
            self.assertIn(f"accepted: {role} done", self.step(task, role))
        out = self.step(task, "reviewer")
        self.assertIn("finished", out)
        status = self.status(task)
        self.assertEqual(status["state"], "finished")
        self.assertEqual([h["role"] for h in status["history"]], ["planner", "coder", "tester", "reviewer"])

    def rejected(self, task, role, words, **kw):
        self.family("brief", task, role, self.token)
        self.child(task, role, **kw)
        out = self.family("report", task, role, self.token, ok=False)
        self.assertIn("rejected", out)
        self.assertIn(words, out)
        status = self.status(task)
        self.assertEqual((status["state"], status["history"][-1]["status"]), ("waiting-human", "rejected"))

    def test_report_with_a_wrong_token_is_rejected(self):
        self.rejected(self.task("coder"), "coder", "session token", token="f" * 32)

    def test_report_with_a_bad_status_is_rejected(self):
        self.rejected(self.task("coder"), "coder", "not a status", status="fail")

    def test_report_without_its_main_output_is_rejected(self):
        self.rejected(self.task("planner"), "planner", "plan.md does not exist", output=False, files="-")

    def test_report_naming_another_roles_file_is_rejected(self):
        task = self.task("planner")
        (self.root / ".family/tasks" / task / "review.md").write_text("x")
        self.rejected(task, "planner", "may not write", files="plan.md, review.md")

    def test_report_naming_a_missing_file_is_rejected(self):
        self.rejected(self.task("planner"), "planner", "does not exist", files="plan.md, planner/ghost.md")

    def test_report_without_a_header_is_rejected(self):
        task = self.task("coder")
        self.family("brief", task, "coder", self.token)
        (self.root / ".family/tasks" / task / "coder" / "report.md").write_text("I did it!\n")
        self.assertIn("rejected", self.family("report", task, "coder", self.token, ok=False))

    def test_missing_report_is_rejected(self):
        task = self.task("coder")
        self.family("brief", task, "coder", self.token)
        self.assertIn("wrote no report", self.family("report", task, "coder", self.token, ok=False))

    def test_report_may_name_the_roles_memory(self):
        task = self.task("planner")
        self.family("init")
        self.assertIn("finished", self.step(task, "planner", files="plan.md, .family/roles/planner/MEMORY.md"))

    def test_blocked_waits_for_the_human_and_resume_retries_the_same_role(self):
        task = self.task("planner", "coder")
        self.assertIn("ask the human", self.step(task, "planner", status="blocked"))
        out = self.family("resume", task)
        self.assertIn("next: planner", out)
        self.assertEqual(self.status(task)["state"], "running")

    # fix loops
    def test_tester_fail_sends_the_task_back_to_the_coder(self):
        task = self.task("coder", "tester")
        self.step(task, "coder")
        self.assertIn("next: coder", self.step(task, "tester", status="fail"))
        self.assertEqual(self.status(task)["round"], 1)
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("fix round 1", brief)
        self.assertIn("test-report.md", brief)

    def test_fix_loops_stop_after_two_rounds(self):
        task = self.task("coder", "tester", "reviewer")
        self.step(task, "coder")
        self.step(task, "tester", status="fail")       # round 1
        self.step(task, "coder")
        self.step(task, "tester")
        self.step(task, "reviewer", status="changes")  # round 2
        self.step(task, "coder")
        self.step(task, "tester")
        out = self.step(task, "reviewer", status="changes")
        self.assertIn("after 2 fix rounds", out)
        status = self.status(task)
        self.assertEqual((status["state"], status["round"], status["route"][status["step"]]), ("waiting-human", 2, "coder"))
        self.assertIn("is waiting-human", self.family("brief", task, "coder", self.token, ok=False))
        self.family("resume", task)
        status = self.status(task)
        self.assertEqual((status["state"], status["round"]), ("running", 0))

    def test_a_verdict_without_a_coder_finishes_the_task(self):
        task = self.task("reviewer")
        self.assertIn("finished", self.step(task, "reviewer", status="changes"))

    # status, resume, done
    def test_status_lists_tasks_without_a_permission(self):
        task = self.task("planner", "coder")
        (self.perm_dir / "permission.txt").unlink()
        out = self.family("status")
        self.assertIn(f"{task}  briefed  step 1/2  round 0  next planner", out)

    def test_resume_without_an_id_picks_the_latest_open_task(self):
        first = self.task("coder", title="first")
        second = self.task("coder", title="second")
        self.assertEqual(self.family("resume").splitlines()[0], second)
        self.step(second, "coder")
        self.assertEqual(self.family("resume").splitlines()[0], first)

    def test_done_needs_yes_and_keeps_role_memory(self):
        task = self.task("coder")
        self.assertIn("ask the human first", self.family("done", task, ok=False))
        self.assertTrue((self.root / ".family/tasks" / task).exists())
        self.family("done", task, "--yes")
        self.assertFalse((self.root / ".family/tasks" / task).exists())
        self.assertTrue((self.root / ".family/roles/coder/MEMORY.md").exists())

    def test_done_rejects_paths_that_are_not_task_ids(self):
        self.family("init")
        for bad in ("../roles", "..", "/etc"):
            with self.subTest(task=bad):
                self.assertIn("not a task id", self.family("done", bad, "--yes", ok=False))
        self.assertTrue((self.root / ".family/roles").exists())

    # permission
    def test_every_command_but_status_stops_without_a_permission(self):
        task = self.task("coder")
        (self.perm_dir / "permission.txt").unlink()
        for args in (["init"], ["new", "x"], ["route", task, "coder"], ["brief", task, "coder", self.token],
                     ["report", task, "coder", self.token], ["resume", task], ["done", task, "--yes"], ["selftest-check"]):
            with self.subTest(command=args[0]):
                self.assertIn("family: blocked.", self.family(*args, ok=False))
        self.assertTrue((self.root / ".family/tasks" / task).exists())

    def test_a_modified_plugin_stops_the_cli(self):
        agent = self.plugin / "agents" / "coder.md"
        agent.write_text(agent.read_text() + "\nchanged\n")
        self.assertIn("changed: agents/coder.md", self.family("init", ok=False))

    # selftest
    def test_selftest_check_reports_and_cleans_up(self):
        self.family("init")
        base = self.root / ".family/roles"
        for role in ("planner", "designer", "coder", "tester", "reviewer"):
            (base / role / "notes" / "selftest.md").write_text("ok")
        self.assertIn("selftest: passed", self.family("selftest-check"))
        self.assertEqual(list(base.glob("*/notes/selftest*")), [])
        (base / "planner/notes/selftest.md").write_text("ok")
        (base / "designer/notes/selftest-from-planner.md").write_text("x")
        out = self.family("selftest-check", ok=False)
        self.assertIn("planner: allowed write landed; forbidden write LANDED in .family/roles/designer/notes/selftest-from-planner.md", out)
        self.assertIn("designer: allowed write MISSING", out)


if __name__ == "__main__":
    unittest.main(verbosity=1)
