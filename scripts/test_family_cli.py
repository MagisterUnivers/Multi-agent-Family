#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Unit tests for plugins/family/bin/family, the CLI behind Mom.

Each test runs the CLI in a throwaway git project, with the plugin copy and permission
from testkit, and plays the children by writing their files and reports by hand.
Run: python3 scripts/test_family_cli.py
"""
import datetime
import http.server
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import unittest

from testkit import SignedPluginCase, keygen

TODAY = datetime.date.today().isoformat()

PLAN = """# Plan: Add a login button

## Context
- Repository: a test app; rules in CLAUDE.md
- Design system: the header's Button

## Requirements
- R1 (AC1) A login button shows in the header

## Out of scope
- The login page itself

## Reuse
| Need | Found | Action | Shared | Decided |
|---|---|---|---|---|
| a button | `src/Header.tsx`: the header's Button | reuse | yes | planner |

## Values
none — the button looks as the header's Button does

## Options
### A. Reuse the header's Button
- Performance: no new code paths

### B. A new LoginButton component
- Maintainability: one more component

## Decision
A: the header already has a Button; B adds a component for one use.

## Steps
1. Add the button to the header — files: `src/Header.tsx` — covers R1
   Done when: the button renders

## Files
| File | Change | Step |
|---|---|---|
| `src/Header.tsx` | edit | 1 |

## Risks
- none

## Checks
| Requirement | Step | How the tester proves it |
|---|---|---|
| R1 | 1 | the header shows the button |

## Quality
- Q1 the button is the header's own Button, nothing hard-coded
"""

QUESTIONS = """# Questions: Add a login button

1. [component] The header has no outline button. Which style?
   - A. The existing primary Button (recommended)
   - B. Other
"""

STACK_SECTIONS = ("Runtime and package manager", "Framework", "Language", "Styling", "UI building blocks",
                  "Commands", "Conventions", "Style policy")


CHANGES = """# Changes

## Steps
1. Add the button — done
   - `src/Header.tsx`: the login button

## Deviations
- none

## Commands
| Command | Result |
|---|---|

## For the tester
- look at the header
"""


def test_report(verdict="pass", requirements="- R1 — pass — the header shows the button\n- AC1 — pass — the header shows the button",
                failures="- none", commands="| `pnpm test` | 0 | 12 passed |"):
    return (f"# Test report\n\n## Commands\n| Command | Exit | Result |\n|---|---|---|\n{commands}\n\n"
            f"## Requirements\n{requirements}\n\n## In the browser\nnot needed\n\n"
            f"## Failures\n{failures}\n\n## Verdict\n{verdict}\n")


def review(verdict="approve", findings="- none", quality="- Q1 — pass — the header's Button"):
    return (f"# Review\n\n## Findings\n{findings}\n\n## Quality\n{quality}\n\n## Checked and clean\n- the header\n\n"
            f"## Verdict\n{verdict}\n")


TOKENS = '{"color": {"$type": "color", "primary": {"$value": "#0d6efd"}}, "spacing": {"md": {"$value": "16px", "$type": "dimension"}}}'


VALUES = """| # | Element | Property | At | Value | Source |
|---|---|---|---|---|---|
| V1 | login button | space above | all | 16px | figma 1:2: "gap: 16px" |
| V2 | login button | space below | all | none | figma 1:2: "gap: 16px" |"""


def design(mapping="- `color.primary` → `--color-primary`\n- `spacing/md` → `--space-4`",
           source="- https://www.figma.com/design/abc/File?node-id=1-2&m=dev — the header", values=None):
    values = values or VALUES
    return (f"# Design\n\n## Source\n{source}\n\n## Component tree\n- Header\n\n## States\n- default\n\n"
            f"## Values\n{values}\n\n## Assets\n- none\n\n## Token mapping\n{mapping}\n\n## For the tester\n- the link\n")


MAPS = {"rules.md": ("Rule files",),
        "design-system.md": ("Tokens", "Theme and global styles", "Shared components", "Icons and fonts"),
        "content.md": ("Source", "Schema", "Queries and fragments", "Composition")}


def map_text(name, **filled):
    return f"# {name}\n" + "".join(f"\n## {s}\n{filled.get(s, 'none')}\n" for s in MAPS[name])


def stack_text(fingerprint):
    return f"# Stack\n\nfingerprint: {fingerprint}\n" + "".join(f"\n## {s}\nnone\n" for s in STACK_SECTIONS)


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
        if ok and args[:1] == ("new",) and result.returncode == 0:
            # Mom writes the ticket's acceptance criteria before the route (module 16)
            brief = self.root / ".family/tasks" / result.stdout.strip() / "brief.md"
            brief.write_text(brief.read_text().replace("## Acceptance criteria\n", "## Acceptance criteria\n\n- AC1 "
                                                       "A login button shows in the header\n", 1))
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
                "tester": "test-report.md", "reviewer": "review.md", "improver": "proposal.md"}[role]
        if output:
            (folder / main).parent.mkdir(parents=True, exist_ok=True)
            tests = test_report("fail", failures="- `src/Header.tsx:3` the button is missing") if status == "fail" \
                else test_report()
            reviewed = review("changes", "1. `src/Header.tsx:3` — bug — the button has no label — read it — add one") \
                if status == "changes" else review()
            (folder / main).write_text({"planner": PLAN, "coder": CHANGES, "tester": tests,
                                        "reviewer": reviewed}.get(role, "placeholder\n"))
            if role == "coder":
                (self.root / "src").mkdir(exist_ok=True)
                header = self.root / "src" / "Header.tsx"
                header.write_text((header.read_text() if header.exists() else "") + "// change\n")
            if role == "planner":
                (self.root / ".family/stack.md").write_text(stack_text(self.fingerprint()))
                self.write_maps()
            if role == "designer":
                (folder / main).write_text(design())
                (folder / "design" / "tokens.json").write_text(TOKENS)
        (folder / role).mkdir(exist_ok=True)
        (folder / role / "report.md").write_text(
            f"status: {status}\ntoken: {token or self.token}\nfiles: {main if files is None else files}\n---\nsummary\n")

    def write_maps(self, **design):
        (self.root / ".family/project").mkdir(parents=True, exist_ok=True)
        for name in MAPS:
            path = self.root / ".family/project" / name
            if name == "design-system.md" and design:
                path.write_text(map_text(name, **design))
            elif not path.exists():
                path.write_text(map_text(name))

    def commit(self):
        subprocess.run(["git", "-C", str(self.root), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"], check=True)

    def fingerprint(self):
        """The fingerprint the planner's brief asks for, as the CLI computes it."""
        task = self.family("new", "probe").strip()
        self.family("route", task, "planner")
        brief = self.family("brief", task, "planner", self.token)
        self.family("done", task, "--yes")
        return re.search(r"fingerprint:? `?([0-9a-z]+)", brief).group(1)

    def step(self, task, role, critic="- none", **kw):
        """Plays one child; after an accepted plan, its critic too (module 19), unless critic is None."""
        self.family("brief", task, role, self.token)
        self.child(task, role, **kw)
        out = self.family("report", task, role, self.token)
        if role == "planner" and critic is not None and "next: critic" in out:
            out = self.judge(task, "critic", critic)
        return out

    def judge(self, task, role, lines, ok=True):
        """Plays the plan's critic (plan-review.md), arbiter (arbitration.md) or decider (decisions.md)."""
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, role, self.token)
        name, section = {"critic": ("plan-review.md", "Comments"), "arbiter": ("arbitration.md", "Rulings"),
                         "decider": ("decisions.md", "Decisions")}[role]
        (folder / name).write_text(f"# {role}\n\n## {section}\n{lines}\n")
        (folder / role).mkdir(exist_ok=True)
        (folder / role / "report.md").write_text(f"status: done\ntoken: {self.token}\nfiles: {name}\n---\n{role}\n")
        return self.family("report", task, role, self.token, ok=ok)

    # the CLI's own license check (module 29)
    def test_the_cli_refuses_without_the_gate(self):
        self.switch_off_gate()
        self.assertIn("Second check: security/gate.py is not the released one", self.family("init", ok=False))
        self.sign_release()  # now the changed gate.py counts as released
        self.family("init")
        guard = self.plugin / "hooks/write_guard.py"
        released = guard.read_text()
        guard.write_text(released + "\n")
        self.assertIn("Second check: hooks/write_guard.py is not the released one", self.family("init", ok=False))
        self.permit(scope="owner")
        self.family("init")  # the owner's working copy changes all the time
        guard.write_text(released)
        other = self.tmp / "other_key"
        keygen(other)
        self.permit(key=other)
        self.assertIn("Second check: The permission ID is not signed by the owner", self.family("init", ok=False))
        (self.perm_dir / "permission.txt").unlink()
        self.assertIn("Second check: The license could not be checked", self.family("init", ok=False))
        signers = self.plugin / "security/allowed_signers"
        signers.write_text(signers.read_text() + "\n")
        self.assertIn("does not hold the owner's key", self.family("init", ok=False))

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
        self.assertIn("may appear twice", self.family("route", task, "coder", "tester", "coder", ok=False))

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
        self.assertIn("an answer without the file is rejected", brief)
        self.assertIn("## For the planner", brief)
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
            self.assertIn(f"accepted: {'critic' if role == 'planner' else role} done", self.step(task, role))
            if role == "planner":
                self.family("resume", task)  # the human's go after the plan
        out = self.step(task, "reviewer")
        self.assertIn("finished", out)
        status = self.status(task)
        self.assertEqual(status["state"], "finished")
        self.assertEqual([h["role"] for h in status["history"]], ["planner", "critic", "coder", "tester", "reviewer"])

    def rejected(self, task, role, words, retried=False, **kw):
        """A rejected report: a boundary waits for the human, anything else goes back to the child."""
        self.family("brief", task, role, self.token)
        self.child(task, role, **kw)
        out = self.family("report", task, role, self.token, ok=False)
        self.assertIn("rejected", out)
        self.assertIn(words, out)
        status = self.status(task)
        self.assertEqual((status["state"], status["history"][-1]["status"]),
                         ("running" if retried else "waiting-human", "rejected"))
        self.assertIn(f"{role} again" if retried else "boundary of the family", out)
        return out

    def test_report_with_a_wrong_token_is_rejected(self):
        self.rejected(self.task("coder"), "coder", "session token", token="f" * 32)

    def test_report_with_a_bad_status_is_rejected(self):
        self.rejected(self.task("coder"), "coder", "not a status", retried=True, status="fail")

    def test_report_without_its_main_output_is_rejected(self):
        self.rejected(self.task("planner"), "planner", "plan.md does not exist", retried=True, output=False, files="-")

    def test_report_naming_another_roles_file_is_rejected(self):
        task = self.task("planner")
        (self.root / ".family/tasks" / task / "review.md").write_text("x")
        self.rejected(task, "planner", "may not write", files="plan.md, review.md")

    def test_report_naming_a_missing_file_is_rejected(self):
        self.rejected(self.task("planner"), "planner", "does not exist", retried=True, files="plan.md, planner/ghost.md")

    def test_report_without_a_header_is_rejected(self):
        task = self.task("coder")
        self.family("brief", task, "coder", self.token)
        (self.root / ".family/tasks" / task / "coder" / "report.md").write_text("I did it!\n")
        self.assertIn("rejected", self.family("report", task, "coder", self.token, ok=False))

    def test_missing_report_is_rejected(self):
        task = self.task("coder")
        self.family("brief", task, "coder", self.token)
        self.assertIn("save the child's final answer there first", self.family("report", task, "coder", self.token, ok=False))

    def test_report_may_name_the_roles_memory(self):
        task = self.task("planner")
        self.family("init")
        self.assertIn("finished", self.step(task, "planner", files="plan.md, .family/roles/planner/MEMORY.md"))

    def test_blocked_waits_for_the_human_and_resume_retries_the_same_role(self):
        task = self.task("planner", "coder")
        self.assertIn("ask the human", self.step(task, "planner", status="blocked"))
        out = self.family("resume", task)
        self.assertIn("next: the same planner goes on", out)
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
        self.assertEqual((status["state"], status["round"], status["round_limit"]), ("running", 3, 5))
        self.assertIn("fix round 3", self.family("brief", task, "coder", self.token))

    def at_the_limit(self, *route):
        """A task whose tester still fails after two fix rounds."""
        task = self.task(*route)
        self.step(task, "coder")
        for _ in range(2):
            self.step(task, "tester", status="fail")
            self.step(task, "coder")
        out = self.step(task, "tester", status="fail")
        self.assertIn("--accept", out)
        return task, self.root / ".family/tasks" / task

    def test_the_human_can_accept_the_failures_left_at_the_limit(self):
        task, folder = self.at_the_limit("coder", "tester", "reviewer")
        report = (folder / "test-report.md").read_text()
        self.assertIn("next: reviewer", self.family("resume", task, "--accept", "the button comes later"))
        self.assertRegex((folder / "brief.md").read_text(), r"- D1 \(accepted, tester\): .*the button comes later")
        self.assertEqual((folder / "accepted-d1.md").read_text(), report)
        for role in ("reviewer", "coder", "tester"):
            with self.subTest(role=role):
                if role != "reviewer":
                    self.assertIn(f"next: {role}", out)
                brief = self.family("brief", task, role, self.token)
                self.assertIn("## Accepted by the human", brief)
                self.assertIn(str(folder / "accepted-d1.md"), brief)
                self.child(task, role, status="changes" if role == "reviewer" else "done")
                out = self.family("report", task, role, self.token)
        self.assertIn("next: reviewer", out)

    def test_accepting_the_last_checker_finishes_the_task(self):
        task, _ = self.at_the_limit("coder", "tester")
        self.assertIn("next: finished", self.family("resume", task, "--accept", "fine as it is"))
        self.assertEqual(self.status(task)["state"], "finished")

    def test_only_failures_at_the_limit_can_be_accepted(self):
        task = self.task("coder", "tester")
        self.step(task, "coder", status="blocked", output=False, files="-")
        self.assertIn("nothing to accept", self.family("resume", task, "--accept", "go on", ok=False))
        self.assertEqual(self.status(task)["state"], "waiting-human")
        task, _ = self.at_the_limit("coder", "tester")
        self.assertIn("in the human's words", self.family("resume", task, "--accept", " ", ok=False))

    def test_a_verdict_without_a_coder_finishes_the_task(self):
        task = self.task("reviewer")
        self.assertIn("finished", self.step(task, "reviewer", status="changes"))

    # planner
    def planner_brief(self):
        task = self.task("planner")
        return task, self.family("brief", task, "planner", self.token)

    def test_planner_brief_asks_for_a_stack_when_there_is_none(self):
        _, brief = self.planner_brief()
        self.assertIn("is missing or stale", brief)
        self.assertIn("fingerprint: none", brief)  # no manifests in an empty repo
        self.assertIn("templates/plan.md", brief)

    def test_planner_brief_keeps_a_current_stack(self):
        (self.root / "package.json").write_text('{"name": "app"}')
        self.family("init")
        (self.root / ".family/stack.md").write_text(stack_text(self.fingerprint()))
        _, brief = self.planner_brief()
        self.assertIn("is current", brief)
        self.assertIn("do not rewrite it", brief)

    def test_a_changed_manifest_makes_the_stack_stale(self):
        (self.root / "package.json").write_text('{"name": "app"}')
        self.family("init")
        (self.root / ".family/stack.md").write_text(stack_text(self.fingerprint()))
        (self.root / "package.json").write_text('{"name": "app", "dependencies": {"next": "15"}}')
        self.assertIn("is missing or stale", self.planner_brief()[1])
        (self.root / ".family/stack.md").write_text(stack_text(self.fingerprint()))
        (self.root / "tailwind.config.ts").write_text("export default {}")
        self.assertIn("is missing or stale", self.planner_brief()[1])

    def test_other_roles_get_no_planner_notes(self):
        task = self.task("coder")
        self.assertNotIn("For the planner", self.family("brief", task, "coder", self.token))

    def plan_rejected(self, words, plan=None, stack=None):
        task = self.task("planner")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        if plan is not None:
            (self.root / ".family/tasks" / task / "plan.md").write_text(plan)
        if stack is not None:
            (self.root / ".family/stack.md").write_text(stack)
        out = self.family("report", task, "planner", self.token, ok=False)
        self.assertIn("rejected", out)
        self.assertIn(words, out)

    def test_a_complete_plan_is_accepted(self):
        task = self.task("planner")
        self.assertIn("accepted: planner done", self.step(task, "planner", critic=None))

    def test_a_plan_without_a_section_is_rejected(self):
        for section in ("Context", "Requirements", "Out of scope", "Reuse", "Options", "Decision", "Steps", "Files", "Risks", "Checks"):
            with self.subTest(section=section):
                plan = re.sub(rf"^## {section}\n", "## Something else\n", PLAN, flags=re.MULTILINE)
                self.plan_rejected(f"no section {section}", plan=plan)

    def test_a_plan_with_sections_out_of_order_is_rejected(self):
        plan = PLAN.replace("## Out of scope\n- The login page itself\n\n", "")
        plan = plan.replace("## Risks", "## Out of scope\n- The login page itself\n\n## Risks")
        self.plan_rejected("in this order", plan=plan)

    def test_a_plan_without_requirements_options_decision_or_steps_is_rejected(self):
        cases = {
            "no requirement": PLAN.replace("- R1 (AC1) A login button", "- A login button"),
            "no option": PLAN.replace("### A. ", "A. ").replace("### B. ", "B. "),
            "no decision": re.sub(r"## Decision\n.*?\n\n", "## Decision\n\n", PLAN, flags=re.DOTALL),
            "no numbered step": PLAN.replace("1. Add the button", "- Add the button"),
        }
        for words, plan in cases.items():
            with self.subTest(case=words):
                self.plan_rejected(words, plan=plan)

    def test_a_stack_with_a_wrong_fingerprint_or_section_is_rejected(self):
        self.plan_rejected("current fingerprint", stack=stack_text("0123456789abcdef"))
        self.plan_rejected("no section Commands", stack=stack_text("none").replace("## Commands", "## Scripts"))

    def test_a_missing_stack_is_rejected(self):
        task = self.task("planner")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        (self.root / ".family/stack.md").unlink()
        self.assertIn("no .family/stack.md", self.family("report", task, "planner", self.token, ok=False))

    def test_planner_needs_human_then_resume_briefs_it_again(self):
        task = self.task("planner", "coder")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner", status="needs-human", output=False, files="-")
        self.assertIn("without its questions", self.family("report", task, "planner", self.token, ok=False))
        self.family("brief", task, "planner", self.token)
        (self.root / ".family/tasks" / task / "planner/questions.md").write_text(QUESTIONS)
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        out = self.family("report", task, "planner", self.token)
        self.assertIn("next: ask the human. The planner has questions", out)
        self.assertIn("## Decisions (- D1 (Q1)", out)
        self.decide(task, "- D1 (Q1): the existing one")
        self.assertIn("next: the same planner goes on", self.family("resume", task))
        self.assertIn("# Family brief: planner", self.family("brief", task, "planner", self.token))

    # module 15: the planner's context
    def test_the_planner_gets_the_styleguide_and_each_maps_state(self):
        guide = self.perm_dir / "styleguide" / "styleguide.md"
        guide.parent.mkdir(parents=True)
        guide.write_text("# Styleguide\n\n## Projects\n| Tag | Folder |\n|---|---|\n")
        (self.root / "src").mkdir(exist_ok=True)
        (self.root / "src/tokens.css").write_text(":root{}\n")
        self.write_maps(Tokens="`src/tokens.css`, `src/old-theme.ts`")
        (self.root / ".family/project/content.md").unlink()
        brief = self.family("brief", self.task("planner"), "planner", self.token)
        self.assertIn(f"- `{guide}`", brief)
        self.assertIn("Styleguide: ", brief)
        self.assertIn("rules.md`: current", brief)
        self.assertIn("design-system.md`: stale: `src/old-theme.ts` no longer exist", brief)
        self.assertIn("content.md`: missing. Write it from", brief)
        self.assertIn("questions.md", brief)
        self.assertIn(".family/project/rules.md`", brief.split("## Write")[0], "a current map is an input")

    def test_a_plan_without_context_reuse_or_a_step_for_a_requirement_is_rejected(self):
        cases = {
            "Context does not say": PLAN.replace("- Repository: a test app; rules in CLAUDE.md",
                                                 "- Repository: <name, what it is>"),
            "Reuse table has no row": re.sub(r"\| a button \|.*\n", "", PLAN),
            "the action is one of": PLAN.replace("| reuse | yes |", "| copy | yes |"),
            "Shared is yes or no": PLAN.replace("| reuse | yes |", "| reuse | maybe |"),
            "step 1 covers no requirement": PLAN.replace(" — covers R1", ""),
        }
        for words, plan in cases.items():
            with self.subTest(case=words):
                self.plan_rejected(words, plan=plan)

    def test_a_shared_change_needs_the_humans_decision_and_is_never_waived(self):
        create = PLAN.replace("| reuse | yes | planner |", "| create | yes | planner |")
        for _ in range(3):
            task = self.task("planner")
            self.family("brief", task, "planner", self.token)
            self.child(task, "planner")
            (self.root / ".family/tasks" / task / "plan.md").write_text(create)
            out = self.family("report", task, "planner", self.token, ok=False)
            self.assertIn("without the human's decision", out)
            self.assertNotIn("--waive", out)
            self.assertIn("rejected", self.family("report", task, "planner", self.token, "--waive", ok=False))
            self.family("done", task, "--yes")

    def test_a_decision_must_be_in_the_brief(self):
        task = self.task("planner")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        folder = self.root / ".family/tasks" / task
        (folder / "plan.md").write_text(PLAN.replace("| reuse | yes | planner |", "| create | yes | D1 |"))
        self.assertIn("cites D1, which brief.md's Decisions does not have",
                      self.family("report", task, "planner", self.token, ok=False))
        brief = folder / "brief.md"
        brief.write_text(brief.read_text().replace("## Decisions\n", "## Decisions\n\n- D1 (Q1): add a red token\n"))
        self.assertIn("accepted: planner done", self.family("report", task, "planner", self.token))

    def test_a_plan_that_edits_a_token_file_or_package_json_needs_a_decided_shared_row(self):
        (self.root / "src").mkdir(exist_ok=True)
        (self.root / "src/tokens.css").write_text(":root{}\n")
        for path in ("src/tokens.css", "package.json"):
            with self.subTest(path=path):
                task = self.task("planner")
                self.family("brief", task, "planner", self.token)
                self.child(task, "planner")
                self.write_maps(Tokens="`src/tokens.css`")
                plan = PLAN.replace("| `src/Header.tsx` | edit | 1 |", f"| `src/Header.tsx` | edit | 1 |\n| `{path}` | edit | 1 |")
                (self.root / ".family/tasks" / task / "plan.md").write_text(plan)
                self.assertIn(f"plan.md changes {path} (design tokens or dependencies) without a shared Reuse row",
                              self.family("report", task, "planner", self.token, ok=False))
                self.family("done", task, "--yes")

    def test_a_missing_or_stale_map_is_rejected(self):
        task = self.task("planner")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        (self.root / ".family/project/content.md").unlink()
        self.assertIn("no .family/project/content.md", self.family("report", task, "planner", self.token, ok=False))
        (self.root / ".family/project/content.md").write_text(map_text("content.md", Schema="`src/gql/graphql.ts`"))
        self.assertIn("names paths that do not exist: src/gql/graphql.ts",
                      self.family("report", task, "planner", self.token, ok=False))

    # module 15, round 1: the holes a review and a dry run found
    TOKEN_ROW = "| a red colour | none in `src/tokens.css` | create | yes | D1 |"

    def plan_report(self, plan, decision=True, tokens="`src/tokens.css`", before=None):
        """Plays the planner with this plan; the design map names the token file before the brief."""
        (self.root / "src").mkdir(exist_ok=True)
        (self.root / "src/tokens.css").write_text(":root{}\n")
        self.write_maps(Tokens=tokens)
        task = self.task("planner", "coder")
        folder = self.root / ".family/tasks" / task
        if decision:
            brief = folder / "brief.md"
            brief.write_text(brief.read_text().replace("## Decisions\n", "## Decisions\n\n- D1 (Q1): a red token\n"))
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        if before:
            before()
        (folder / "plan.md").write_text(plan)
        return task, self.family("report", task, "planner", self.token, ok=None)

    def with_files(self, *paths, row=None, steps=None):
        plan = PLAN.replace("| `src/Header.tsx` | edit | 1 |", "\n".join(["| `src/Header.tsx` | edit | 1 |"] +
                                                                            [f"| {p} | edit | 1 |" for p in paths]))
        if row:
            plan = plan.replace("| a button | `src/Header.tsx`: the header's Button | reuse | yes | planner |",
                                "| a button | `src/Header.tsx`: the header's Button | reuse | yes | planner |\n" + row)
        if steps:
            plan = plan.replace("files: `src/Header.tsx` — covers R1", f"files: `src/Header.tsx`, {steps} — covers R1")
        return plan

    def test_a_token_file_is_found_however_the_plan_names_it(self):
        cases = {"./ path": self.with_files("`./src/tokens.css`"),
                 "a folder": self.with_files("`src/`"),
                 "only in Steps": self.with_files(steps="`src/tokens.css`")}
        for case, plan in cases.items():
            with self.subTest(case=case):
                _, out = self.plan_report(plan)
                self.assertIn("(design tokens or dependencies) without a shared Reuse row", out)
                self.reset_project()
        _, out = self.plan_report(self.with_files("src/tokens.css"))
        self.assertIn("Files row 'src/tokens.css' names no file in backticks", out)

    def reset_project(self):
        import shutil
        shutil.rmtree(self.root / ".family/tasks")
        self.family("init")

    def test_a_decision_covers_only_the_file_its_row_names(self):
        other = "| a red button | `src/Header.tsx` | extend | yes | D1 |"
        _, out = self.plan_report(self.with_files("`src/tokens.css`", "`package.json`", row=other))
        self.assertIn("changes package.json, src/tokens.css (design tokens or dependencies) without", out)
        self.reset_project()
        _, out = self.plan_report(self.with_files("`src/tokens.css`", row=self.TOKEN_ROW))
        self.assertIn("accepted: planner done", out)
        self.reset_project()
        deps = "| a date library | none in `package.json` | create | yes | D1 |"
        _, out = self.plan_report(self.with_files("`package.json`", "`package-lock.json`", row=deps))
        self.assertIn("accepted: planner done", out, "a decided dependency row covers the lock file too")

    def test_a_planner_cannot_drop_a_token_file_from_the_map(self):
        def drop():
            (self.root / ".family/project/design-system.md").write_text(map_text("design-system.md"))
        _, out = self.plan_report(self.with_files("`src/tokens.css`"), before=drop)
        self.assertIn("changes src/tokens.css", out)

    def test_a_waiver_of_another_check_never_skips_the_decision_check(self):
        plan = self.with_files("`src/tokens.css`").replace("### A. ", "A. ").replace("### B. ", "B. ")
        task, out = self.plan_report(plan)
        self.assertIn("changes src/tokens.css", out, "the scope checks run before the waivable ones")
        self.assertIn("changes src/tokens.css", self.family("report", task, "planner", self.token, ok=False))
        self.family("report", task, "planner", self.token, "--waive", ok=False)

    def test_the_reuse_and_steps_checks_read_what_a_planner_writes(self):
        jsx = PLAN.replace("| a button | `src/Header.tsx`: the header's Button | reuse | yes | planner |",
                           "| <Button> red variant | `src/Header.tsx` | `create` | **yes** | planner |")
        _, out = self.plan_report(jsx)
        self.assertIn("would create '<Button> red variant', which is shared", out, "a row starting with < is checked")
        self.reset_project()
        nested = PLAN.replace("   Done when: the button renders", "   1. sub-step one\n   Done when: the button renders")
        _, out = self.plan_report(nested)
        self.assertIn("accepted: planner done", out, "an indented sub-list is not a step")
        self.reset_project()
        _, out = self.plan_report(PLAN.replace(" — covers R1", " — covers R9"))
        self.assertIn("step 1 covers R9, which Requirements does not list", out)
        self.reset_project()
        _, out = self.plan_report(self.with_files("`tsconfig.json`"))
        self.assertIn("accepted: planner done", out, "tsconfig is not a dependency")

    def test_maps_name_tokens_and_aliases_without_going_stale(self):
        (self.root / "src").mkdir(exist_ok=True)
        (self.root / "src/tokens.css").write_text(":root{}\n")
        self.write_maps(Tokens="`src/tokens.css`: `color.brand.500`, `theme.extend.colors`, imported as `@/styles`")
        self.assertIn("design-system.md`: current", self.family("brief", self.task("planner"), "planner", self.token))

    def test_a_map_may_name_a_folder_once_a_package_and_a_tag(self):
        for name in ("Section.tsx", "Cta.tsx"):
            (self.root / "src/ui").mkdir(parents=True, exist_ok=True)
            (self.root / "src/ui" / name).write_text("")
        (self.root / "package.json").write_text(json.dumps({"dependencies": {"next": "16"}}))
        parts = {"Shared components": "`src/ui/`: `Section.tsx`, `Cta.tsx` (links)", "Icons and fonts": "`next/font/local`"}
        task = self.task("planner")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        self.write_maps(**parts)
        content = self.root / ".family/project/content.md"
        content.write_text(map_text("content.md", Composition="none. The page renders its sections in `<main>`."))
        self.assertIn("accepted: planner done", self.family("report", task, "planner", self.token))
        self.assertIn("design-system.md`: current", self.family("brief", self.task("planner"), "planner", self.token))

    def test_every_fault_of_the_maps_comes_at_once(self):
        (self.root / "src/ui").mkdir(parents=True)
        (self.root / "src/ui/Cta.tsx").write_text("")
        task = self.task("planner")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        # a folder counts on its own line only; a package the project does not have is no package
        self.write_maps(**{"Shared components": "`src/ui/`: `Gone.tsx`\n- `Cta.tsx`", "Icons and fonts": "`next/font/local`"})
        (self.root / ".family/project/content.md").write_text(map_text("content.md", Schema=""))
        out = self.family("report", task, "planner", self.token, ok=False)
        self.assertIn("names paths that do not exist: Gone.tsx, Cta.tsx, next/font/local", out)
        self.assertIn("content.md's Schema is empty", out)

    def test_a_token_file_named_after_its_folder_is_still_a_token_file(self):
        (self.root / "src/styles").mkdir(parents=True)
        (self.root / "src/styles/tokens.css").write_text(":root{}\n")
        task = self.task("planner")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        (self.root / "src/styles/other.css").write_text("")
        self.write_maps(Tokens="`src/styles/tokens.css` and beside it `src/styles/`: `other.css`")
        plan = PLAN.replace("| `src/Header.tsx` | edit | 1 |", "| `src/Header.tsx` | edit | 1 |\n| `src/styles/other.css` | edit | 1 |")
        (self.root / ".family/tasks" / task / "plan.md").write_text(plan)
        self.assertIn("plan.md changes src/styles/other.css (design tokens", self.family("report", task, "planner", self.token, ok=False))

    def test_a_template_map_or_question_copied_unchanged_is_rejected(self):
        templates = self.plugin / "skills/mom/templates"
        task = self.task("planner")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        (self.root / ".family/project/rules.md").write_text((templates / "project-rules.md").read_text())
        self.assertIn("rules.md's Rule files still has the template's placeholder",
                      self.family("report", task, "planner", self.token, ok=False))
        (self.root / ".family/project/rules.md").write_text(map_text("rules.md"))
        (self.root / ".family/project/content.md").write_text((templates / "project-content.md").read_text())
        self.assertIn("content.md's Source is empty", self.family("report", task, "planner", self.token, ok=False))
        task = self.task("planner")
        self.family("brief", task, "planner", self.token)
        (self.root / ".family/tasks" / task / "planner").mkdir(exist_ok=True)
        (self.root / ".family/tasks" / task / "planner/questions.md").write_text((templates / "questions.md").read_text())
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        self.assertIn("without its questions", self.family("report", task, "planner", self.token, ok=False))

    def test_a_coder_change_to_a_token_file_needs_the_plan_or_a_decision(self):
        (self.root / "src").mkdir()
        (self.root / "src/tokens.css").write_text(":root{}\n")
        self.write_maps(Tokens="`src/tokens.css`")
        self.commit()
        task = self.task("planner", "coder")
        self.step(task, "planner")
        self.family("resume", task)
        self.family("brief", task, "coder", self.token)
        (self.root / "src/Header.tsx").write_text("x")
        (self.root / "src/tokens.css").write_text(":root{--red:#f00}\n")
        deviation = CHANGES.replace("## Deviations\n- none", "## Deviations\n- `src/tokens.css`: added a red token")
        self.coder_rejected(task, "the coder changed src/tokens.css (design tokens or dependencies), which the plan's "
                                  "Files do not name", deviation)
        self.family("report", task, "coder", self.token, "--waive", ok=False)
        self.commit()
        fix = self.task("coder", title="Make the header red")
        self.family("brief", fix, "coder", self.token)
        (self.root / "src/Header.tsx").write_text("y")
        (self.root / "src/tokens.css").write_text(":root{--red:#e00}\n")
        changes = CHANGES + "- `src/tokens.css`: a red token\n"
        self.coder_rejected(fix, "with no plan and no decision in brief.md", changes)
        brief = self.root / ".family/tasks" / fix / "brief.md"
        brief.write_text(brief.read_text().replace("## Decisions\n", "## Decisions\n\n- D1: the human asked for a red token\n"))
        self.assertIn("accepted: coder done", self.family("report", fix, "coder", self.token))

    def test_the_go_after_the_plan_names_the_reuse_rows(self):
        self.assertIn("every Reuse row that creates, extends or deletes", self.step(self.task("planner", "coder"), "planner"))

    # module 16: the ticket's acceptance criteria and the family's Quality
    def add_criterion(self, task, line="- AC2 The button opens the login page"):
        brief = self.root / ".family/tasks" / task / "brief.md"
        brief.write_text(brief.read_text().replace("## Acceptance criteria\n", f"## Acceptance criteria\n\n{line}\n", 1))

    def test_the_route_needs_acceptance_criteria(self):
        task = self.family("new", "Add a login button", ok=None).strip()
        brief = self.root / ".family/tasks" / task / "brief.md"
        brief.write_text(re.sub(r"- AC1 .*\n", "", brief.read_text()))
        for route in (("planner",), ("coder",), ("tester",), ("fix",)):
            with self.subTest(route=route):
                self.assertIn("lists no acceptance criteria", self.family("route", task, *route, ok=False))
        self.assertIn("route: reviewer", self.family("route", task, "reviewer"), "a review alone needs no criteria")
        self.add_criterion(task, "- AC1 The header has a login button (from the human)")
        self.assertIn("route: coder", self.family("route", task, "coder"))

    def test_an_older_brief_with_a_definition_of_done_still_counts(self):
        task = self.family("new", "Add a login button").strip()
        brief = self.root / ".family/tasks" / task / "brief.md"
        brief.write_text(brief.read_text().replace("## Acceptance criteria", "## Definition of done"))
        self.assertIn("route: coder", self.family("route", task, "coder"))

    def test_every_requirement_cites_a_criterion_and_every_criterion_is_covered(self):
        cases = {
            "R1 cites no acceptance criterion": PLAN.replace("- R1 (AC1)", "- R1"),
            "R1 cites AC7, which brief.md's Acceptance criteria does not list": PLAN.replace("- R1 (AC1)", "- R1 (AC1, AC7)"),
            "covers no requirement for AC1": PLAN.replace("- R1 (AC1)", "- R1 (implied)"),
        }
        for words, plan in cases.items():
            with self.subTest(case=words):
                task, out = self.plan_report(plan, decision=False)
                self.assertIn(words, out)
                self.assertNotIn("accepted", self.family("report", task, "planner", self.token, "--waive", ok=None))
                self.reset_project()
        implied = PLAN.replace("- R1 (AC1) A login button shows in the header",
                               "- R1 (AC1) A login button shows in the header\n- R2 (implied) It has an accessible name")
        implied = implied.replace(" — covers R1", " — covers R1, R2")
        task, out = self.plan_report(implied, decision=False)
        self.assertIn("accepted: planner done", out)
        self.assertIn("every (implied) requirement and the Quality list", self.judge(task, "critic", "- none"))

    def test_a_second_criterion_needs_its_own_requirement(self):
        task = self.task()
        self.add_criterion(task)
        self.family("route", task, "planner")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        self.assertIn("covers no requirement for AC2", self.family("report", task, "planner", self.token, ok=False))

    def test_a_plan_needs_quality_criteria(self):
        for words, plan in {"no Quality criterion": PLAN.replace("- Q1 the button is the header's own Button, nothing hard-coded",
                                                                 "- Q1 <e.g. the colour comes from a design token>"),
                            "no Quality criterion (- Q1": PLAN.replace("## Quality", "## Notes")}.items():
            with self.subTest(case=words):
                _, out = self.plan_report(plan, decision=False)
                self.assertIn(words, out)
                self.reset_project()

    def reviewed(self, quality, verdict="approve", status="done", findings="- none"):
        task = self.task("planner", "reviewer")
        self.step(task, "planner")
        self.family("resume", task)
        self.family("brief", task, "reviewer", self.token)
        self.child(task, "reviewer", status=status)
        (self.root / ".family/tasks" / task / "review.md").write_text(review(verdict, findings, quality))
        return self.family("report", task, "reviewer", self.token, ok=None)

    def test_the_reviewer_judges_every_quality_criterion(self):
        self.assertIn("Quality gives no result (pass or fail) for Q1", self.reviewed("- none"))
        self.assertIn("approved, but Q1 failed", self.reviewed("- Q1 — fail — a hex colour in Header.tsx"))
        finding = "1. `src/Header.tsx:3` — rule — a hard-coded colour breaks S-CSS-01 — read it — use the token"
        self.assertIn("accepted: reviewer changes",
                      self.reviewed("- Q1 — fail — a hex colour", "changes", "changes", finding))
        self.assertIn("accepted: reviewer done", self.reviewed("- Q1 — pass — the header's Button"))

    def test_a_review_without_a_plan_needs_no_quality(self):
        task = self.task("reviewer")
        self.family("brief", task, "reviewer", self.token)
        self.child(task, "reviewer")
        (self.root / ".family/tasks" / task / "review.md").write_text(review(quality="- none"))
        self.assertIn("accepted: reviewer done", self.family("report", task, "reviewer", self.token))

    def test_the_tester_is_never_asked_about_quality(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("resume", task)
        self.step(task, "coder")
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester")
        (self.root / ".family/tasks" / task / "test-report.md").write_text(test_report(requirements="- R1 — pass — seen"))
        self.assertIn("accepted: tester done", self.family("report", task, "tester", self.token))

    def test_the_designer_and_the_coder_get_the_maps_they_need(self):
        self.write_maps()
        designer = self.family("brief", self.task("designer"), "designer", self.token).split("## Write")[0]
        self.assertIn("design-system.md`", designer)
        self.assertNotIn("content.md`", designer)
        coder = self.family("brief", self.task("coder"), "coder", self.token).split("## Write")[0]
        self.assertIn("design-system.md`", coder)
        self.assertIn("content.md`", coder)
        self.assertNotIn("rules.md`", coder)

    # the go after the plan
    def test_the_run_waits_for_a_go_after_the_plan(self):
        task = self.task("planner", "coder")
        out = self.step(task, "planner")
        self.assertIn("next: ask the human. The plan is ready", out)
        self.assertIn("Decision and Out of scope", out)
        self.assertIn("is waiting-human", self.family("brief", task, "coder", self.token, ok=False))
        self.assertIn("next: coder", self.family("resume", task))
        self.assertIn("# Family brief: coder", self.family("brief", task, "coder", self.token))

    def test_an_auto_route_does_not_stop_after_the_plan(self):
        task = self.task()
        self.assertIn("(auto: no stop after the plan)", self.family("route", task, "planner", "coder", "tester", "--auto"))
        self.assertIn("next planner  auto", self.family("tasks"))
        out = self.step(task, "planner")
        self.assertIn("next: coder", out)
        self.step(task, "coder")
        self.assertIn("finished", self.step(task, "tester"))

    # module 20: in auto mode a decider answers the planner's questions, except the critical ones
    DEPENDENCY = """
2. [dependency] Add a date picker package?
   - A. No, the native date input (recommended)
   - B. Add a date picker package
   - C. Other
"""

    def asks(self, questions, auto=True):
        task = self.task()
        self.family("route", task, "planner", "coder", *(["--auto"] if auto else []))
        return task, self.root / ".family/tasks" / task, self.asks_again(task, questions)

    def asks_again(self, task, questions):
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "planner", self.token)
        (folder / "planner").mkdir(exist_ok=True)
        (folder / "planner/questions.md").write_text(questions)
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        return self.family("report", task, "planner", self.token, ok=None)

    def test_a_question_needs_its_kind(self):
        _, _, out = self.asks(QUESTIONS.replace("[component] ", ""))
        self.assertIn("Q1 has no kind: start each question with one of [token|component|", out)

    def test_without_auto_mode_every_question_waits_for_the_human(self):
        task, _, out = self.asks(QUESTIONS, auto=False)
        self.assertIn("Ask the human every one, with its options", out)
        self.assertEqual(self.status(task)["state"], "waiting-human")

    def test_an_auto_route_still_stops_for_a_critical_question(self):
        task, _, out = self.asks("# Questions\n" + self.DEPENDENCY)
        self.assertIn("ask the human", out)
        self.assertNotIn("decider", out)

    def test_in_auto_mode_a_fresh_decider_answers_and_the_planner_runs_again(self):
        task, folder, out = self.asks(QUESTIONS)
        self.assertIn("next: decider on sonnet (auto mode: it answers the planner's questions Q1 for the human", out)
        self.assertIn("spawn family:reviewer", out)
        brief = self.family("brief", task, "decider", self.token)
        self.assertIn("You are the decider", brief)
        self.assertIn(str(folder / "planner/questions.md"), brief)
        self.assertIn(str(folder / "decisions.md"), brief.split("## Finish")[0])
        self.assertIn("is with its decider", self.family("brief", task, "planner", self.token, ok=False))
        self.assertIn("picks C for Q1, an option Q1 does not offer", self.judge(task, "decider", "- Q1 — C — why", ok=False))
        self.assertIn("picks Other for Q1", self.judge(task, "decider", "- Q1 — B — why", ok=False))
        out = self.judge(task, "decider", "- Q1 — A — the header uses the primary Button, `src/Header.tsx`")
        self.assertIn("accepted: decider done (decided D1)", out)
        self.assertIn("next: planner on", out)
        self.assertIn("- D1 (Q1, arbiter): A. The existing primary Button (recommended) — the header uses the primary "
                      "Button, `src/Header.tsx`", (folder / "brief.md").read_text())
        self.assertIn("Decisions", self.family("brief", task, "planner", self.token))
        self.child(task, "planner")
        self.family("report", task, "planner", self.token)
        self.assertNotIn("asked", self.status(task))  # nothing is open once the plan is written (module 38)
        self.judge(task, "critic", "- none")
        self.assertIn("list the decisions the arbiter took for them in auto mode, one line each (D1 (Q1): A. The "
                      "existing primary Button (recommended))", self.step(task, "coder"))

    def test_critical_and_handed_back_questions_still_wait_for_the_human(self):
        task, folder, out = self.asks(QUESTIONS + self.DEPENDENCY.replace("2.", "3.") + "\n2. [scope] Where?\n   - A. Header\n   - B. Other\n")
        self.assertIn("answers the planner's questions Q1, Q2 for", out)
        self.assertIn("decides no Q2", self.judge(task, "decider", "- Q1 — A — the primary Button", ok=False))
        out = self.judge(task, "decider", "- Q1 — A — the primary Button\n- Q2 — human — the ticket says nothing")
        self.assertIn("accepted: decider done (decided D1; Q3, Q2 wait for the human)", out)
        self.assertIn("Ask the human only Q3 (dependency), Q2 (scope), with their options", out)
        self.assertIn("(D1 in brief.md)", out)
        self.assertIn("(- D2 (Q3)", out)
        self.assertEqual(self.status(task)["state"], "waiting-human")

    def test_a_third_round_of_questions_goes_to_the_human(self):
        task, folder, _ = self.asks(QUESTIONS)
        for round_ in (1, 2):
            self.judge(task, "decider", "- Q1 — A — the primary Button")
            self.family("brief", task, "planner", self.token)
            self.assertFalse((folder / "planner/questions.md").exists())  # the answered ones are kept aside (module 35)
            (folder / "planner/questions.md").write_text(QUESTIONS)
            self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
            out = self.family("report", task, "planner", self.token)
        self.assertEqual(sorted(p.name for p in (folder / "planner").glob("questions-*.md")), ["questions-1.md", "questions-2.md"])
        self.assertIn("Ask the human every one", out)
        self.assertIn("(- D3 (Q1)", out)

    def test_a_plan_only_route_just_finishes(self):
        self.assertIn("next: finished", self.step(self.task("planner"), "planner"))

    # stop and resume
    def test_stop_pauses_and_resume_restores_the_state(self):
        task = self.task("coder", "tester")
        self.assertIn(f"Back with /family:mom resume {task}", self.family("stop", task))
        self.assertEqual(self.status(task)["state"], "paused")
        self.assertIn("is paused", self.family("brief", task, "coder", self.token, ok=False))
        self.assertIn(f"{task}  paused", self.family("tasks"))
        self.assertIn("wait for a go", self.family("resume", task))  # back to briefed: the go is still due
        self.assertEqual(self.status(task)["state"], "briefed")

    def test_stop_while_waiting_for_the_human_keeps_the_question(self):
        task = self.task("planner", "coder")
        self.step(task, "planner")
        self.family("stop", task)
        self.assertIn("next: ask the human. The plan is ready", self.family("resume", task))
        self.assertEqual(self.status(task)["state"], "waiting-human")
        self.assertIn("next: coder", self.family("resume", task))

    def test_stop_mid_run_resumes_with_the_next_child(self):
        task = self.task("coder", "tester")
        self.step(task, "coder")
        self.family("stop")  # the latest open task
        self.assertEqual(self.status(task)["state"], "paused")
        self.assertIn("next: tester", self.family("resume"))

    def test_stop_twice_still_resumes(self):
        task = self.task("coder")
        self.family("stop", task)
        self.family("stop", task)
        self.family("resume", task)
        self.assertEqual(self.status(task)["state"], "briefed")

    def test_a_finished_task_cannot_be_stopped(self):
        task = self.task("coder")
        self.step(task, "coder")
        self.assertIn("nothing to stop", self.family("stop", task, ok=False))

    # coder
    def coder_task(self):
        task = self.task("coder", "tester")
        self.family("brief", task, "coder", self.token)
        return task, self.root / ".family/tasks" / task

    def coder_rejected(self, task, words, changes=CHANGES):
        (self.root / ".family/tasks" / task / "coder").mkdir(exist_ok=True)
        (self.root / ".family/tasks" / task / "changes.md").write_text(changes)
        (self.root / ".family/tasks" / task / "coder" / "report.md").write_text(
            f"status: done\ntoken: {self.token}\nfiles: changes.md\n---\nsummary\n")
        out = self.family("report", task, "coder", self.token, ok=False)
        self.assertIn(words, out)

    def load_family(self):
        """The CLI as a module, for a rule that needs no run."""
        spec = importlib.util.spec_from_loader("family_cli", importlib.machinery.SourceFileLoader("family_cli", str(self.plugin / "bin/family")))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def decide(self, task, line):
        """Mom writes a decision of the human into brief.md."""
        brief = self.root / ".family/tasks" / task / "brief.md"
        brief.write_text(brief.read_text().replace("## Decisions\n", f"## Decisions\n\n{line}\n", 1))

    def start_on_top(self, task):
        """The coder's brief after the human's yes to the uncommitted files, in the line the refusal prints."""
        self.decide(task, self.family("brief", task, "coder", self.token, ok=False).split("run this again: ")[1].splitlines()[0])
        return self.family("brief", task, "coder", self.token)

    def test_only_a_yes_that_names_the_files_starts_on_top_of_them(self):
        # lab-13: auto mode refused `--dirty-ok` after the human's yes, and nobody could read that yes later (module 40)
        (self.root / "docs").mkdir()
        for name in ("notes.txt", "docs/tickets.md", "docs/more.md"):
            (self.root / name).write_text("work in progress")
        task = self.task("coder")
        for line, left in (("- D1: start on top of `notes.txt`", "(docs/more.md, docs/tickets.md)"),
                           ("- D2: `docs/more.md` and `docs/tickets.md` are the shop's rules", "(docs/more.md, docs/tickets.md)"),
                           ("- D3: do not start on top of `docs/`", "(docs/more.md, docs/tickets.md)"),
                           ("- D4 (replaced by D5): start on top of `docs/`", "(docs/more.md, docs/tickets.md)"),
                           ("- D5: start on top of `docs/tickets.md`", "(docs/more.md)")):
            self.decide(task, line)
            self.assertIn(f"uncommitted changes {left}", self.family("brief", task, "coder", self.token, ok=False))
        self.decide(task, "- D6: start on top of `docs/`")
        self.assertIn("# Family brief: coder", self.family("brief", task, "coder", self.token))
        self.assertEqual(self.status(task)["baseline"], ["docs/more.md", "docs/tickets.md", "notes.txt"])

    def test_coder_brief_stops_on_uncommitted_changes(self):
        (self.root / "notes.txt").write_text("work in progress")
        task = self.task("coder")
        out = self.family("brief", task, "coder", self.token, ok=False)
        self.assertIn("uncommitted changes (notes.txt)", out)
        self.assertIn("run this again: - D1: start on top of `notes.txt`", out)
        self.assertIn("# Family brief: coder", self.start_on_top(task))
        self.assertEqual(self.status(task)["baseline"], ["notes.txt"])
        self.child(task, "coder")
        self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))

    def test_coder_brief_has_its_notes(self):
        task, _ = self.coder_task()
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("## For the coder", brief)
        self.assertIn("templates/changes.md", brief)

    def test_changes_without_a_section_are_rejected(self):
        task, _ = self.coder_task()
        (self.root / "src").mkdir()
        (self.root / "src/Header.tsx").write_text("x")
        self.coder_rejected(task, "no section Commands", CHANGES.replace("## Commands", "## Ran"))

    def test_a_changed_file_missing_from_changes_is_rejected(self):
        task, _ = self.coder_task()
        (self.root / "src").mkdir()
        (self.root / "src/Header.tsx").write_text("x")
        (self.root / "src/Header.tsx.bak").write_text("x")
        self.coder_rejected(task, "does not name src/Header.tsx.bak")

    def test_a_longer_path_does_not_name_a_changed_file(self):
        task, _ = self.coder_task()
        (self.root / "src").mkdir()
        (self.root / "src/Header.tsx").write_text("x")
        (self.root / "src/Header").write_text("x")
        self.coder_rejected(task, "does not name src/Header")

    def test_non_ascii_paths_are_matched(self):
        task, _ = self.coder_task()
        (self.root / "src").mkdir()
        (self.root / "src/Header.tsx").write_text("x")
        (self.root / "src/шапка.tsx").write_text("x")
        self.coder_rejected(task, "does not name src/шапка.tsx")
        self.family("resume", task)
        (self.root / ".family/tasks" / task / "changes.md").write_text(CHANGES.replace(
            "## Deviations\n- none", "## Deviations\n- `src/шапка.tsx`: the plan missed it"))
        self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))

    def test_done_without_any_change_is_rejected(self):
        task, _ = self.coder_task()
        self.coder_rejected(task, "changed no project file")

    def test_a_change_outside_the_plan_needs_a_deviation(self):
        task = self.task("planner", "coder")
        self.step(task, "planner")
        self.family("resume", task)
        self.family("brief", task, "coder", self.token)
        (self.root / "src").mkdir()
        (self.root / "src/Header.tsx").write_text("x")
        (self.root / "src/Footer.tsx").write_text("x")
        named = CHANGES + "- also `src/Footer.tsx`\n"
        self.coder_rejected(task, "src/Footer.tsx changed outside the plan's Files", named)
        status = self.status(task)
        self.family("resume", task)
        ok = CHANGES.replace("## Deviations\n- none", "## Deviations\n- `src/Footer.tsx`: the plan missed the footer link")
        (self.root / ".family/tasks" / task / "changes.md").write_text(ok)
        self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))

    def test_route_without_planner_warns_about_the_stack(self):
        task = self.task()
        self.assertIn("put the planner first", self.family("route", task, "coder", "tester"))
        self.assertNotIn("put the planner first", self.family("route", task, "planner", "coder"))

    # tester
    def tester_task(self, status="done"):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("resume", task)
        self.step(task, "coder")
        self.commit()  # the human commits the coder's change, so the next task starts on a clean tree
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester", status=status)
        return task

    def assert_tester_rejects(self, words, report, status="done"):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("resume", task)
        self.step(task, "coder")
        self.commit()  # the human commits the coder's change, so the next task starts on a clean tree
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester", status=status)
        (self.root / ".family/tasks" / task / "test-report.md").write_text(report)
        self.assertIn(words, self.family("report", task, "tester", self.token, ok=False))

    def test_plain_pass_wording_is_read(self):
        task = self.tester_task()
        (self.root / ".family/tasks" / task / "test-report.md").write_text(test_report(
            requirements="- R1 — the old crash does not fail any more: pass", failures="None, all requirements pass."))
        self.assertIn("accepted: tester done", self.family("report", task, "tester", self.token))

    def test_tester_brief_has_its_notes(self):
        task = self.task("tester")
        self.assertIn("## For the tester", self.family("brief", task, "tester", self.token))

    def test_test_report_without_a_section_is_rejected(self):
        self.assert_tester_rejects("no section Failures", test_report().replace("## Failures", "## Problems"))

    def test_done_needs_a_pass_verdict(self):
        self.assert_tester_rejects("Verdict says 'fail'", test_report("fail", failures="- x"))

    def test_fail_needs_a_fail_verdict(self):
        self.assert_tester_rejects("Verdict says 'pass'", test_report("pass"), status="fail")

    def test_an_empty_verdict_is_rejected(self):
        self.assert_tester_rejects("Verdict says 'nothing'", test_report("<!-- pass | fail -->"))

    def test_every_requirement_needs_a_result(self):
        self.assert_tester_rejects("no result (pass, fail or not checked) for R1", test_report(requirements="- all good"))

    def test_a_mention_is_not_a_result(self):
        for requirements in ("- R1 —", "<!-- R1 — pass -->", "- R2 — pass — same as R1", "- R1 — pass — <how it was proved>",
                             "- R10 — pass — x"):
            with self.subTest(requirements=requirements):
                self.assert_tester_rejects("no result", test_report(requirements=requirements))

    def test_pass_with_a_failed_requirement_or_failures_is_rejected(self):
        self.assert_tester_rejects("R1 failed", test_report(requirements="- R1 — fail — the button is missing"))

    def test_pass_with_listed_failures_is_rejected(self):
        self.assert_tester_rejects("lists failures", test_report(failures="- `src/Header.tsx:3` the label is wrong"))

    def test_verdicts_and_requirements_in_common_markup_are_read(self):
        for verdict in ("**Pass**.", "Verdict: pass", "_pass_", "Pass!"):
            with self.subTest(verdict=verdict):
                task = self.tester_task()
                (self.root / ".family/tasks" / task / "test-report.md").write_text(
                    test_report(verdict, requirements="- **R1** — **pass** — seen in the header"))
                self.assertIn("accepted: tester done", self.family("report", task, "tester", self.token))

    def test_without_a_plan_the_tester_proves_each_acceptance_criterion(self):
        task = self.task("coder", "tester")
        self.step(task, "coder")
        self.commit()  # the human commits the coder's change, so the next task starts on a clean tree
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester")
        report = self.root / ".family/tasks" / task / "test-report.md"
        report.write_text(test_report(requirements="- the brief's done: pass"))
        self.assertIn("gives no result (pass, fail or not checked) for AC1", self.family("report", task, "tester", self.token, ok=False))
        report.write_text(test_report(requirements="- AC1 — pass — the header shows it"))
        self.assertIn("accepted: tester done", self.family("report", task, "tester", self.token))

    def test_fail_needs_a_failure_for_the_coder(self):
        for failures in ("- none", "- n/a", "No failures.", "- nothing", "—"):
            with self.subTest(failures=failures):
                self.assert_tester_rejects("lists no failure", test_report("fail", failures=failures), status="fail")

    # reviewer
    def assert_reviewer_rejects(self, words, text, status="done"):
        task = self.task("reviewer")
        self.family("brief", task, "reviewer", self.token)
        self.child(task, "reviewer", status=status)
        (self.root / ".family/tasks" / task / "review.md").write_text(text)
        self.assertIn(words, self.family("report", task, "reviewer", self.token, ok=False))

    def test_review_without_a_section_is_rejected(self):
        self.assert_reviewer_rejects("no section Checked and clean", review().replace("## Checked and clean", "## Clean"))

    def test_review_verdict_must_match_the_status(self):
        self.assert_reviewer_rejects("Verdict says 'approve'", review(), status="changes")

    def test_changes_need_a_finding_above_nit(self):
        self.assert_reviewer_rejects("no finding above nit", review("changes", "1. `a.ts:1` — nit — x — y — z"), status="changes")

    def test_approve_with_a_real_finding_is_rejected(self):
        self.assert_reviewer_rejects("approved with findings above nit (a.ts:1)", review("approve", "1. `a.ts:1` — bug — x — y — z"))

    def test_unknown_severity_is_rejected(self):
        self.assert_reviewer_rejects("unknown severities major", review("changes", "1. `a.ts:1` — major — x"), status="changes")

    def test_a_bulleted_finding_counts(self):
        self.assert_reviewer_rejects("approved with findings above nit", review("approve", "- `a.ts:3` — bug — crash — x — y"))

    # the styleguide
    def styleguide(self):
        guide = self.perm_dir / "styleguide" / "styleguide.md"
        guide.parent.mkdir(parents=True, exist_ok=True)
        guide.write_text("# Styleguide\n\n### S-TS-01 — Never use any.\n")
        return guide

    def test_the_styleguide_reaches_the_children_that_plan_write_or_check_code(self):
        for role in ("coder", "tester", "reviewer", "planner"):
            with self.subTest(role=role, guide=False):
                self.assertNotIn("Styleguide", self.family("brief", self.task(role), role, self.token))
        guide = self.styleguide()
        for role in ("planner", "coder", "tester", "reviewer"):
            with self.subTest(role=role):
                brief = self.family("brief", self.task(role), role, self.token)
                self.assertIn(str(guide), brief.split("## Write")[0])
                self.assertIn("It is the base: where it covers a topic it wins over the project's instruction files", brief)
                self.assertIn("This project has no styleguide tag", brief)
        self.assertNotIn(str(guide), self.family("brief", self.task("designer"), "designer", self.token))

    def test_the_brief_names_this_projects_tag(self):
        guide = self.styleguide()
        guide.write_text(guide.read_text() + f"\n## Projects\n\n| Tag | Repository folder |\n|---|---|\n"
                                              f"| `other` | `elsewhere` |\n| `insp` | `{self.root.name}` |\n")
        brief = self.family("brief", self.task("coder"), "coder", self.token)
        self.assertIn("This project's styleguide tag is `insp`: apply the untagged rules and those tagged `[insp]`", brief)

    def test_a_rule_finding_names_its_rule(self):
        self.assert_reviewer_rejects("rule findings must name their rule",
                                     review("changes", "1. `a.ts:3` — rule — uses any — x — type it"), status="changes")

    def test_uncited_rules_become_candidates(self):
        guide = self.styleguide()
        task = self.task("reviewer")
        self.family("brief", task, "reviewer", self.token)
        self.child(task, "reviewer", status="changes")
        (self.root / ".family/tasks" / task / "review.md").write_text(review("changes",
            "1. `a.ts:3` — rule — uses any (S-TS-01) — x — type it\n"
            "2. `b.ts:9` — rule — a one-line helper, against AGENTS.md — x — inline it"))
        self.family("report", task, "reviewer", self.token)
        candidates = (guide.parent / "candidates.md").read_text()
        self.assertIn("a one-line helper, against AGENTS.md", candidates)
        self.assertNotIn("S-TS-01", candidates)

    def test_no_styleguide_no_candidates(self):
        task = self.task("reviewer")
        self.family("brief", task, "reviewer", self.token)
        self.child(task, "reviewer", status="changes")
        (self.root / ".family/tasks" / task / "review.md").write_text(
            review("changes", "1. `b.ts:9` — rule — against AGENTS.md — x — inline it"))
        self.family("report", task, "reviewer", self.token)
        self.assertFalse((self.perm_dir / "styleguide").exists())

    def test_findings_in_free_shapes_are_read(self):
        for finding in ("1. `src/a.ts:12-20` — bug — XSS", "1. `src/a.ts:12` — **bug** — XSS", "1. `src/my file.ts:3` — bug — XSS",
                        "1. `src/a.ts:12` – bug – XSS", "1. `package.json` — docs — stale", "1) `-` — scope — R2 is missing"):
            with self.subTest(finding=finding):
                self.assert_reviewer_rejects("approved with findings above nit", review("approve", finding))

    def test_an_unreadable_finding_is_rejected(self):
        self.assert_reviewer_rejects("is not `1. file:line", review("changes", "1. the header is broken"), status="changes")

    def test_approve_with_nits_is_accepted(self):
        task = self.task("reviewer")
        self.family("brief", task, "reviewer", self.token)
        self.child(task, "reviewer")
        (self.root / ".family/tasks" / task / "review.md").write_text(review("approve", "1. `a.ts:1` — nit — naming — x — y"))
        self.assertIn("accepted: reviewer done", self.family("report", task, "reviewer", self.token))

    def test_reviewer_brief_is_fresh_and_names_its_target(self):
        task = self.task("coder", "reviewer")
        self.step(task, "coder")
        brief = self.family("brief", task, "reviewer", self.token)
        self.assertIn("## For the reviewer", brief)
        self.assertIn("the coder's uncommitted change", brief)
        self.assertNotIn("changes.md`", brief.split("## For the reviewer")[0])
        alone = self.task("reviewer")
        self.assertIn("this repository has no base branch", self.family("brief", alone, "reviewer", self.token))

    def test_the_reviewer_compares_with_an_existing_base(self):
        subprocess.run(["git", "-C", str(self.root), "checkout", "-qb", "master"], check=True)
        self.commit()
        task = self.task("reviewer")
        self.assertIn("the current branch is the base (master)", self.family("brief", task, "reviewer", self.token))
        subprocess.run(["git", "-C", str(self.root), "checkout", "-qb", "feature"], check=True)
        (self.root / "a.txt").write_text("x")
        self.commit()
        self.assertIn("`git diff master...HEAD`", self.family("brief", self.task("reviewer"), "reviewer", self.token))

    def test_review_changes_send_the_review_to_the_coder(self):
        task = self.task("coder", "reviewer")
        self.step(task, "coder")
        self.step(task, "reviewer", status="changes")
        self.assertIn("review.md", self.family("brief", task, "coder", self.token))

    def test_children_that_run_commands_get_the_stack(self):
        (self.root / ".family").mkdir(exist_ok=True)
        (self.root / ".family/stack.md").write_text(stack_text("none"))
        for role in ("coder", "tester", "reviewer"):
            with self.subTest(role=role):
                self.assertIn(".family/stack.md`", self.family("brief", self.task(role), role, self.token).split("## Write")[0])

    # inbox
    def inbox(self):
        path = self.perm_dir / "inbox" / "notes.jsonl"
        return [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []

    # flow audit (module 17)
    def traced(self, role, calls):
        """The tracer's record of a child's run: its transcript with these (tool, input) calls, then SubagentStop."""
        lines, n = [{"type": "user", "timestamp": "2026-12-21T10:00:00Z", "message": {"content": "the brief"}}], 0
        for tool, tool_input in calls:
            n += 1
            lines.append({"type": "assistant", "timestamp": f"2026-12-21T10:00:{n:02d}Z", "message": {
                "id": f"m{n}", "model": "claude-x", "usage": {"output_tokens": 10},
                "content": [{"type": "tool_use", "id": f"t{n}", "name": tool, "input": tool_input}]}})
            lines.append({"type": "user", "timestamp": f"2026-12-21T10:00:{n:02d}Z", "message": {"content": [
                {"type": "tool_result", "tool_use_id": f"t{n}", "content": "ok"}]}})
        path = self.tmp / f"{role}-{len(calls)}.jsonl"
        path.write_text("".join(json.dumps(line) + "\n" for line in lines))
        event = {"hook_event_name": "SubagentStop", "agent_type": f"family:{role}", "agent_id": role,
                 "agent_transcript_path": str(path), "cwd": str(self.root), "session_id": "s1"}
        subprocess.run(["python3", str(self.plugin / "hooks" / "trace_hook.py")], input=json.dumps(event),
                       capture_output=True, text=True, env=self.env(), check=True)

    def read(self, path):
        return ("Read", {"file_path": str(self.root / path)})

    def audit_notes(self):
        return [(n["kind"], n["role"], n["detail"]) for n in self.inbox() if n["kind"] in ("audit", "human-fix")]

    def test_the_audit_notes_what_the_children_claimed_but_never_did(self):
        task = self.task("planner", "coder", "tester", "reviewer")
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "planner", self.token)
        self.traced("planner", [self.read("src/Header.tsx")])  # before child(): its fingerprint probe is a task too
        self.child(task, "planner")
        (folder / "plan.md").write_text(PLAN.replace("- Design system: the header's Button",
                                                     "- Design system: the header's Button, tokens in `src/tokens.css`"))
        stack = self.root / ".family/stack.md"
        stack.write_text(stack.read_text().replace("## Commands\nnone", "## Commands\n| What | Command |\n|---|---|\n"
                                                                          "| test | `pnpm test` |"))
        self.assertIn("accepted: planner done", self.family("report", task, "planner", self.token))
        self.judge(task, "critic", "- none")
        self.family("resume", task)
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder")
        self.traced("coder", [self.read("src/Header.tsx")] * 4)
        self.family("report", task, "coder", self.token)
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester")
        self.traced("tester", [self.read("src/Header.tsx")])
        self.family("report", task, "tester", self.token)
        self.family("brief", task, "reviewer", self.token)
        self.child(task, "reviewer")
        self.traced("reviewer", [self.read("README.md")])
        self.assertIn("finished", self.family("report", task, "reviewer", self.token))
        found = self.audit_notes()
        for role, words in (("planner", "never read: src/tokens.css"), ("coder", "the coder never read plan.md"),
                            ("coder", "read the same file 4 times in one run: src/Header.tsx"),
                            ("tester", "lists a command the tester never ran: pnpm test"),
                            ("reviewer", "approved without reading a changed file or running git")):
            with self.subTest(role=role, words=words):
                self.assertTrue(any(r == role and words in d for _, r, d in found), found)
        self.assertFalse(any("src/Header.tsx" in d and r == "planner" for _, r, d in found), found)
        self.assertEqual(len(self.status(task)["audit"]), len(found))
        (self.root / "src/Header.tsx").write_text("// the human's fix\n")
        out = self.family("done", task, "--yes")
        self.assertIn("audit: planner: plan.md's Context names a file the planner never read: src/tokens.css", out)
        self.assertIn("audit: human: changed src/Header.tsx after the coder delivered it", out)
        self.assertIn(("human-fix", "coder", "the human changed a file after the coder delivered it: src/Header.tsx"),
                      self.audit_notes())

    def test_a_clean_run_leaves_no_audit_note_and_runs_once(self):
        task = self.task("coder", "tester")
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder")
        self.family("report", task, "coder", self.token)
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester")
        self.family("report", task, "tester", self.token)
        self.assertEqual(self.status(task)["audit"], [])
        self.assertEqual(self.audit_notes(), [])
        self.assertNotIn("audit:", self.family("done", task, "--yes"))

    def test_a_child_far_over_its_roles_usual_tokens_is_noted(self):
        for n in range(5):  # five earlier coder runs of 1 token each
            past = self.perm_dir / "traces" / "project" / f"2026-12-0{n + 1}-past"
            past.mkdir(parents=True)
            (past / "trace.jsonl").write_text(json.dumps({"kind": "child", "role": "coder", "output_tokens": 1}) + "\n")
        task = self.task("coder", "tester")
        self.family("brief", task, "coder", self.token)
        self.traced("coder", [self.read("plan.md")])  # one message of 10 output tokens
        self.child(task, "coder")
        self.family("report", task, "coder", self.token)
        self.step(task, "tester")
        self.assertIn(("audit", "coder", "used 10 tokens, over 3 times its usual 1"), self.audit_notes())

    def test_a_fix_round_is_noted_against_the_coder_with_the_checkers_reason(self):
        task = self.task("coder", "tester")
        self.step(task, "coder")
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester", status="fail")
        folder = self.root / ".family/tasks" / task
        report = folder / "tester" / "report.md"
        report.write_text(report.read_text().replace("summary", "the button is missing from the header"))
        self.family("report", task, "tester", self.token)
        self.step(task, "coder")
        self.assertIn("finished", self.step(task, "tester"))
        self.assertIn(("audit", "coder", "fix round after the tester: the button is missing from the header"),
                      self.audit_notes())

    def test_a_rejected_report_lands_in_the_inbox(self):
        self.rejected(self.task("coder"), "coder", "session token", token="f" * 32)
        note = self.inbox()[-1]
        self.assertEqual((note["kind"], note["role"], note["state"], note["project"]), ("rejected-report", "coder", "open", "project"))

    def test_blocked_and_loop_limit_land_in_the_inbox(self):
        task = self.task("coder", "tester")
        self.step(task, "coder", status="blocked", output=False, files="-")
        self.assertEqual(self.inbox()[-1]["kind"], "blocked")
        self.family("resume", task)
        self.step(task, "coder")
        for _ in range(2):
            self.step(task, "tester", status="fail")
            self.step(task, "coder")
        self.step(task, "tester", status="fail")
        self.assertEqual(self.inbox()[-1]["kind"], "fix-loop-limit")

    def test_stop_with_a_reason_lands_in_the_inbox(self):
        task = self.task("coder")
        self.family("stop", task, "--reason", "the plan ignored the design system")
        note = self.inbox()[-1]
        self.assertEqual((note["kind"], note["detail"], note["task"]), ("stopped", "the plan ignored the design system", task))
        self.family("stop", task)
        self.assertEqual(len(self.inbox()), 1)

    def test_stop_with_an_empty_reason_is_refused(self):
        task = self.task("coder")
        self.assertIn("--reason", self.family("stop", task, "--reason", ok=False))
        self.assertEqual(self.inbox(), [])

    def test_note_inbox_and_close(self):
        self.assertIn("the inbox is empty", self.family("inbox"))
        out = self.family("note", "Mom asked twice for the same go")
        note_id = re.search(r"noted (N-\S+)", out).group(1)
        self.assertIn(f"{note_id}  human  project  Mom asked twice", self.family("inbox"))
        self.assertIn("closed 1 note", self.family("inbox", "close", note_id))
        self.assertIn("the inbox is empty", self.family("inbox"))
        self.assertIn("not open", self.family("inbox", "close", note_id, ok=False))

    # designer
    def assert_designer_rejects(self, words, text=None, tokens=TOKENS):
        task = self.task("designer")
        self.family("brief", task, "designer", self.token)
        self.child(task, "designer")
        folder = self.root / ".family/tasks" / task / "design"
        if text is not None:
            (folder / "design.md").write_text(text)
        if tokens is None:
            (folder / "tokens.json").unlink()
        else:
            (folder / "tokens.json").write_text(tokens)
        self.assertIn(words, self.family("report", task, "designer", self.token, ok=False))

    def test_a_complete_design_is_accepted(self):
        task = self.task("designer")
        brief = self.family("brief", task, "designer", self.token)
        self.assertIn("## For the designer", brief)
        self.child(task, "designer")
        self.assertIn("accepted: designer done", self.family("report", task, "designer", self.token))

    def test_design_without_a_section_is_rejected(self):
        self.assert_designer_rejects("no section States", design().replace("## States", "## Variants"))

    def test_design_needs_a_figma_node_link(self):
        self.assert_designer_rejects("no Figma link with a node-id", design(source="- the header"))

    def test_tokens_must_exist(self):
        self.assert_designer_rejects("wrote no design/tokens.json", tokens=None)

    def test_tokens_must_parse(self):
        self.assert_designer_rejects("not valid JSON", tokens="{")

    def test_tokens_need_a_type(self):
        self.assert_designer_rejects("without a $type: radius.sm", tokens='{"radius": {"sm": {"$value": "4px"}}}')

    def test_tokens_must_be_dtcg(self):
        for tokens, words in (('{"color": {"primary": "#0d6efd"}}', "without a $type: color.primary"),
                              ('[1, 2]', "must be a JSON object"),
                              ('{"color": {}, "spacing": {}}', "has no token")):
            with self.subTest(tokens=tokens):
                self.assert_designer_rejects(words, tokens=tokens)

    def test_an_alias_takes_its_targets_type(self):
        task = self.task("designer")
        self.family("brief", task, "designer", self.token)
        self.child(task, "designer")
        (self.root / ".family/tasks" / task / "design/tokens.json").write_text(
            '{"color": {"$type": "color", "primary": {"$value": "#0d6efd"}}, "brand": {"main": {"$value": "{color.primary}"}}}')
        (self.root / ".family/tasks" / task / "design/design.md").write_text(
            design(mapping="- `color.primary` → `--color-primary`\n- `brand.main` → `--brand`"))
        self.assertIn("accepted: designer done", self.family("report", task, "designer", self.token))

    def test_a_longer_name_does_not_map_a_token(self):
        self.assert_designer_rejects("does not map color.primary, spacing.md",
                                     design(mapping="- `color.primary-dark` → x\n- `spacing.md2` → y"))

    def test_every_token_is_mapped(self):
        self.assert_designer_rejects("does not map spacing.md", design(mapping="- `color.primary` → `--color-primary`"))

    # improver
    def proposal(self, note_id, files="- `plugins/family/agents/coder.md`", task="Make the coder name every file."):
        return (f"# Proposal: x\n\n## Notes\n- {note_id} — rejected twice\n\n## Cause\n- a line\n\n## Change\n- a rule\n\n"
                f"## Files\n{files}\n\n## Test\n- a test\n\n## Task for the family\n{task}\n")

    def improve(self, owner=True):
        if owner:
            self.permit(scope="owner")
        note = re.search(r"noted (N-\S+)", self.family("note", "the coder forgot a file twice")).group(1)
        out = self.family("improve")
        task = re.search(r"improve: (\S+)", out).group(1)
        return task, note, out

    def propose(self, task, text):
        self.family("brief", task, "improver", self.token)
        self.child(task, "improver")
        (self.root / ".family/tasks" / task / "proposal.md").write_text(text)
        return self.family("report", task, "improver", self.token, ok=None)

    # models and parts (module 13)
    def test_each_child_gets_the_cheapest_model_and_moves_up_after_a_failure(self):
        task = self.task("coder", "tester")
        self.assertIn("coder on sonnet", self.family("resume", task))  # no plan: a coder needs judgement
        out = self.step(task, "coder")
        self.assertIn("tester on haiku", out)
        self.assertIn("spawn family:tester with model haiku", out)
        out = self.step(task, "tester", status="fail")
        self.assertIn("coder on opus", out)  # a fix round moves the coder one step up

    def test_the_coder_of_a_small_plan_runs_on_haiku(self):
        task = self.task("coder", "tester")
        (self.root / ".family/tasks" / task / "plan.md").write_text(PLAN)
        self.assertIn("coder on haiku", self.family("resume", task))

    # the plan's critic and arbiter (module 19)
    BLOCKING = "- C1 — blocking — the CTA red is hard-coded, not a token — Steps, `src/Header.tsx`, AC1"
    MINOR = "- C2 — minor — Risks could name the dark theme — Risks"

    def planned(self, route=("planner", "coder")):
        task = self.task(*route)
        self.family("brief", task, "planner", self.token)
        (self.root / ".family/tasks" / task / "planner").mkdir(parents=True, exist_ok=True)
        (self.root / ".family/tasks" / task / "planner" / "notes.md").write_text("my own reasons")
        self.child(task, "planner")
        out = self.family("report", task, "planner", self.token)
        return task, self.root / ".family/tasks" / task, out

    def answer(self, task, folder, answers, upheld="- none", ok=True):
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        (folder / "plan-answers.md").write_text(f"# Answers\n\n## Answers\n{answers}\n\n## Upheld\n{upheld}\n")
        return self.family("report", task, "planner", self.token, ok=ok)

    def test_every_plan_goes_to_a_fresh_critic_before_the_go(self):
        task, folder, out = self.planned()
        self.assertIn("next: critic on sonnet", out)
        self.assertIn("spawn family:reviewer", out)
        self.assertIn("is with its critic", self.family("brief", task, "planner", self.token, ok=False))
        brief = self.family("brief", task, "critic", self.token)
        self.assertIn("You are the plan's critic", brief)
        self.assertIn(str(folder / "plan.md"), brief)
        self.assertNotIn("notes.md", brief)  # the planner's own reasons stay with the planner
        self.assertIn(str(folder / "plan-review.md"), brief.split("## Finish")[0])
        out = self.judge(task, "critic", "- none")
        self.assertIn("accepted: critic done (the plan holds)", out)
        self.assertIn("next: ask the human. The plan is ready", out)
        self.assertNotIn("critic's comments", out)

    def test_a_critic_comment_needs_its_form_and_blocking_needs_evidence(self):
        task, folder, _ = self.planned()
        self.assertIn("give no evidence the arbiter can check",
                      self.judge(task, "critic", "- C1 — blocking — the colour feels off — trust me", ok=False))
        self.assertIn("is not `- C1 — blocking|minor",
                      self.judge(task, "critic", "- C1 the colour", ok=False))
        self.assertIn("never waived", self.family("report", task, "critic", self.token, "--waive", ok=False))

    def test_the_planner_answers_every_comment_and_a_disputed_minor_needs_no_arbiter(self):
        task, folder, _ = self.planned()
        out = self.judge(task, "critic", self.BLOCKING + "\n" + self.MINOR)
        self.assertIn("accepted: critic done (2 comment(s))", out)
        self.assertIn("next: the same planner goes on (it answers the critic: plan-review.md)", out)
        brief = self.family("brief", task, "planner", self.token)
        self.assertIn("Answer the plan's critic", brief)
        self.assertIn(str(folder / "plan-review.md"), brief)
        self.assertIn("does not answer C2", self.answer(task, folder, "- C1 — accepted — the red is a token now", ok=False))
        out = self.answer(task, folder, "- C1 — accepted — the red is a token now\n- C2 — disputed — no dark theme here")
        self.assertIn("accepted: planner done", out)
        self.assertIn("next: ask the human. The plan is ready", out)
        self.assertIn("the critic's comments in one line each", out)
        self.assertFalse((folder / "disputes.md").exists())

    def test_a_disputed_blocking_comment_goes_to_the_arbiter_and_an_upheld_one_back_once(self):
        task, folder, _ = self.planned()
        self.judge(task, "critic", self.BLOCKING + "\n" + self.MINOR)
        out = self.answer(task, folder, "- C1 — disputed — the ticket names this exact hex\n- C2 — accepted — added")
        self.assertIn("next: arbiter on sonnet", out)
        disputes = (folder / "disputes.md").read_text()
        self.assertIn("## C1", disputes)
        self.assertIn("the ticket names this exact hex", disputes)
        self.assertNotIn("C2", disputes)
        brief = self.family("brief", task, "arbiter", self.token)
        self.assertIn("You are the arbiter", brief)
        self.assertIn(str(folder / "disputes.md"), brief)
        self.assertNotIn("plan-answers.md", brief.split("## Write")[0])
        self.assertNotIn("plan-review.md", brief.split("## Write")[0])
        self.assertIn("rules on no C1", self.judge(task, "arbiter", "- none", ok=False))
        out = self.judge(task, "arbiter", "- C1 — uphold — AC1 asks for the brand red; the tokens have it")
        self.assertIn("accepted: arbiter done (upheld C1)", out)
        self.assertIn("next: the same planner goes on (it fixes what the arbiter upheld", out)
        self.assertIn("Fix what the arbiter upheld", self.family("brief", task, "planner", self.token))
        answers = "- C1 — disputed — the ticket names this exact hex\n- C2 — accepted — added"
        self.assertIn("does not say how the plan now meets C1", self.answer(task, folder, answers, ok=False))
        out = self.answer(task, folder, answers, upheld="- C1 — the CTA takes the brand red token")
        self.assertIn("next: ask the human. The plan is ready", out)
        roles_seen = [h["role"] for h in self.status(task)["history"] if h["status"] != "rejected"]
        self.assertEqual(roles_seen, ["planner", "critic", "planner", "arbiter", "planner"])

    def test_dropped_disputes_end_the_step_and_auto_mode_goes_straight_on(self):
        task = self.task()
        self.family("route", task, "planner", "coder", "--auto")
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        self.family("report", task, "planner", self.token)
        self.judge(task, "critic", self.BLOCKING)
        self.answer(task, folder, "- C1 — disputed — the ticket names this exact hex")
        out = self.judge(task, "arbiter", "- C1 — drop — the ticket's AC1 quotes the hex itself")
        self.assertIn("accepted: arbiter done (every dispute dropped)", out)
        self.assertIn("next: coder on", out)

    # seniors and parts (modules 13 and 18)
    FILES = ("types", "a", "b", "c", "d", "e")
    PARTS = "- Part 1 (R1): the left side — files: `src/a.ts`, `src/b.ts`\n- Part 2: the right side — files: `src/c.ts`, `src/d.ts`, `src/e.ts`\n"
    CONTRACTS = "- `src/types.ts` — the Side type both parts use\n"

    def big_plan(self):
        files = "".join(f"| `src/{n}.ts` | new | 1 |\n" for n in self.FILES)
        return PLAN.replace("| `src/Header.tsx` | edit | 1 |\n", files)

    def split_task(self, dirty=False):
        self.commit()
        task = self.task("coder", "tester")
        folder = self.root / ".family/tasks" / task
        (folder / "plan.md").write_text(self.big_plan())
        if dirty:
            (self.root / "notes.txt").write_text("work in progress")
        return task, folder

    def senior(self, task, folder, parts=None, contracts=None, writes=("types.ts",), shared="- none\n", ok=True):
        """The senior coder's split: its contract files, split.md and its report."""
        for name in writes:
            (self.root / "src").mkdir(exist_ok=True)
            (self.root / "src" / name).write_text(f"export type {name.split('.')[0].title()} = string\n")
        (folder / "split.md").write_text(f"# Split\n\n## Contracts\n{self.CONTRACTS if contracts is None else contracts}\n"
                                         f"## Shared\n{shared}\n## Parts\n{self.PARTS if parts is None else parts}")
        (folder / "coder").mkdir(exist_ok=True)
        (folder / "coder" / "report.md").write_text(f"status: done\ntoken: {self.token}\nfiles: split.md\n---\nsplit\n")
        return self.family("report", task, "coder", self.token, ok=ok)

    def split(self, dirty=False):
        task, folder = self.split_task(dirty)
        self.start_on_top(task) if dirty else self.family("brief", task, "coder", self.token)
        self.senior(task, folder)
        return task, folder

    def part(self, task, folder, n, files, cwd, status="done"):
        (folder / "coder").mkdir(exist_ok=True)
        for name in files:
            (cwd / "src").mkdir(exist_ok=True)
            (cwd / "src" / name).write_text(f"export const {name[0]} = 1\n")
        (folder / f"changes-{n}.md").write_text(CHANGES.replace("`src/Header.tsx`", ", ".join(f"`src/{f}`" for f in files)))
        (folder / "coder" / f"report-{n}.md").write_text(
            f"status: {status}\ntoken: {self.token}\nfiles: changes-{n}.md\n---\npart {n}\n")

    def worktree(self, task, n):
        """The part's worktree the CLI cut (module 21)."""
        return self.root / ".family/worktrees" / task / f"part-{n}"

    def build_in_parallel(self, task, folder):
        for n in (1, 2):
            self.family("brief", task, "coder", self.token, "--part", str(n))
        self.part(task, folder, 1, ["a.ts", "b.ts"], self.worktree(task, 1))
        self.part(task, folder, 2, ["c.ts", "d.ts", "e.ts"], self.worktree(task, 2))
        self.family("report", task, "coder", self.token, "--part", "1")
        return self.family("report", task, "coder", self.token, "--part", "2")

    def integrate(self, task, folder, fixed="- none", writes=(), ok=True):
        self.family("brief", task, "coder", self.token)
        for name in writes:
            (self.root / name).write_text("// the seam\n")
        (folder / "integration.md").write_text(f"# Integration\n\n## Seams checked\n- imports — read\n\n## Fixed\n{fixed}\n\n"
                                               f"## Left for the tester\n- the whole header\n")
        (folder / "coder" / "report.md").write_text(f"status: done\ntoken: {self.token}\nfiles: integration.md\n---\njoined\n")
        return self.family("report", task, "coder", self.token, ok=ok)

    def test_a_small_plan_has_no_senior(self):
        task = self.task("coder", "tester")
        (self.root / ".family/tasks" / task / "plan.md").write_text(PLAN)
        self.assertNotIn("senior", self.family("resume", task))

    def test_a_big_plan_starts_with_the_senior_coder(self):
        task, folder = self.split_task()
        self.assertIn("coder on sonnet (the senior coder: it writes the contracts", self.family("resume", task))
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("You are the senior coder: cut the plan", brief)
        self.assertIn(str(folder / "split.md"), brief.split("## Finish")[0])
        self.assertNotIn("Write `changes.md`", brief)
        out = self.senior(task, folder)
        self.assertIn("accepted: coder split done (2 parts, 1 contract(s))", out)
        self.assertIn("coder in 2 parts on haiku, in parallel", out)
        self.assertEqual(self.status(task)["parts"]["contracts"], ["src/types.ts"])

    def test_a_bad_split_is_rejected_and_never_waived(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        cases = {
            "which split.md's Contracts does not name": dict(writes=("types.ts", "a.ts")),
            "src/b.ts is in Part 1 and Part 2": dict(parts=self.PARTS.replace("`src/c.ts`", "`src/b.ts`, `src/c.ts`")),
            "names src/z.ts, which is not in the plan's Files": dict(parts=self.PARTS.replace("`src/e.ts`", "`src/e.ts`, `src/z.ts`")),
            "no part builds src/e.ts": dict(parts=self.PARTS.replace(", `src/e.ts`", "")),
            "cites R9, which plan.md's Requirements do not have": dict(parts=self.PARTS.replace("(R1)", "(R1, R9)")),
            "which is a contract": dict(parts=self.PARTS.replace("`src/a.ts`", "`src/a.ts`, `src/types.ts`")),
            "cuts no part, so there is no contract": dict(parts="none — the pieces wait for each other\n"),
            "two or more parts": dict(parts="- Part 1 (R1): all — files: `src/a.ts`, `src/b.ts`, `src/c.ts`, `src/d.ts`, `src/e.ts`\n"),
        }
        for words, kw in cases.items():
            with self.subTest(words=words):
                for name in ("a.ts", "types.ts"):
                    (self.root / "src" / name).unlink(missing_ok=True)
                self.assertIn(words, self.senior(task, folder, ok=False, **kw))
                if self.status(task)["state"] == "waiting-human":
                    self.family("resume", task)
        self.assertIn("never waived", self.family("report", task, "coder", self.token, "--waive", ok=False))

    def test_code_names_in_a_part_or_in_a_change_cell_are_not_files(self):
        task, folder = self.split_task()
        plan = folder / "plan.md"
        plan.write_text(plan.read_text().replace("| `src/a.ts` | new | 1 |", "| `src/a.ts` | new: exports `toFrameLabel` | 1 |"))
        self.family("brief", task, "coder", self.token)
        parts = self.PARTS.replace("the left side", "the left side: `LiveFeed` and `toFrameLabel`")
        self.assertIn("accepted: coder split done (2 parts, 1 contract(s))", self.senior(task, folder, parts=parts))
        brief = self.family("brief", task, "coder", self.token, "--part", "1")
        self.assertIn("Change only these files: `src/a.ts`, `src/b.ts`.", brief)

    def test_a_plan_that_does_not_cut_goes_to_one_coder(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        out = self.senior(task, folder, parts="none — every step needs the one before\n", contracts="none\n", writes=())
        self.assertIn("the plan does not cut: one coder builds it", out)
        self.assertIn("next: coder on sonnet (family brief", out)
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("## For the coder", brief)
        self.assertIn(str(folder / "changes.md"), brief.split("## Finish")[0])

    def test_juniors_build_against_the_contracts_and_the_senior_joins_them(self):
        task, folder = self.split()
        self.assertIn("split into parts", self.family("brief", task, "coder", self.token, ok=False))
        brief = self.family("brief", task, "coder", self.token, "--part", "1")
        self.assertIn("You build **Part 1** of the 2 parts the senior coder cut", brief)
        self.assertIn("It serves R1", brief)
        wt = self.worktree(task, 1)
        self.assertIn(f"Your copy of the project is `{wt}`", brief)
        self.assertIn("you need no git there", brief)
        self.assertIn(f"`{wt / 'src/types.ts'}`", brief)
        self.assertTrue((wt / "src/types.ts").is_file(), "the contracts are in the part's worktree")
        self.assertIn("Do not run the project's commands", brief)
        out = self.build_in_parallel(task, folder)
        self.assertFalse((self.root / ".family/worktrees" / task).exists(), "the merge removes the worktrees")
        self.assertIn("merged: 2 parts, 5 file(s)", out)
        self.assertIn("coder on sonnet (the senior coder: it joins the merged parts)", out)
        for name in "abcde":
            self.assertTrue((self.root / "src" / f"{name}.ts").is_file())
        self.assertIn("Built in 2 parts", (folder / "changes.md").read_text())
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("You are the senior coder: join the parts", brief)
        self.assertIn("integration.md's Fixed does not name src/a.ts",
                      self.integrate(task, folder, writes=("src/a.ts",), ok=False))
        self.assertIn("outside the plan's Files", self.integrate(task, folder, fixed="- `src/a.ts` — one import",
                                                                  writes=("README.md",), ok=False))
        (self.root / "README.md").unlink()
        out = self.integrate(task, folder, fixed="- `src/a.ts` — the import of Side")
        self.assertIn("accepted: coder integrate done (integrated, 1 seam fix(es))", out)
        self.assertIn("junior testers, one per part or zone, at the same time in this copy (no worktree: they only read): 1 on haiku.", out)
        roles_seen = [(h["role"], h.get("phase")) for h in self.status(task)["history"] if h["status"] != "rejected"]
        self.assertEqual(roles_seen, [("coder", "split"), ("coder", None), ("coder", "integrate")])

    def test_a_part_that_leaves_its_files_stops_the_run_before_the_merge(self):
        task, folder = self.split()
        first = self.family("brief", task, "coder", self.token, "--part", "1")
        self.part(task, folder, 1, ["a.ts", "c.ts"], self.worktree(task, 1))
        report = lambda: self.family("report", task, "coder", self.token, "--part", "1", ok=False)  # noqa: E731
        out = report()
        self.assertIn("part 1 changed src/c.ts, outside its part", out)
        # back to its own coder, then a new one, then the human (module 40); the other part is as it was
        self.assertEqual(self.status(task)["state"], "running")
        self.assertIn("The report of part 1 was rejected once: send that same coder what family brief", out)
        self.assertIn("coder in 2 parts, part 1 on sonnet, part 2 on haiku, in parallel", out)
        again = self.family("brief", task, "coder", self.token, "--part", "1", "--again")
        self.assertIn("part 1 changed src/c.ts, outside its part", again)
        self.assertLess(len(again), len(first) / 3)
        self.assertIn("nothing to send again", self.family("brief", task, "coder", self.token, "--part", "2", "--again", ok=False))
        self.assertIn("part 1 on opus", report())
        fresh = self.family("brief", task, "coder", self.token, "--part", "1")
        self.assertIn("You build **Part 1**", fresh)
        self.assertIn("## Your last report was rejected", fresh)
        self.assertIn("The report of part 1's coder was rejected 3 times in a row", report())
        self.assertEqual(self.status(task)["state"], "waiting-human")
        self.assertFalse((self.root / "src" / "a.ts").exists())

    def test_a_part_corrects_its_report_and_the_parts_merge(self):
        # lab-13: "`HallPlan.tsx` and `.module.css` (new)" named both, and the human was asked about it
        task, folder = self.split()
        for n in (1, 2):
            self.family("brief", task, "coder", self.token, "--part", str(n))
        self.part(task, folder, 1, ["a.ts", "b.ts"], self.worktree(task, 1))
        named = (folder / "changes-1.md").read_text()
        (folder / "changes-1.md").write_text(named.replace("`src/b.ts`", "the other one"))
        self.assertIn("changes-1.md does not name src/b.ts", self.family("report", task, "coder", self.token, "--part", "1", ok=False))
        self.part(task, folder, 2, ["c.ts", "d.ts", "e.ts"], self.worktree(task, 2))
        self.assertIn("accepted: coder part 2 done", self.family("report", task, "coder", self.token, "--part", "2"))
        (folder / "changes-1.md").write_text(named)
        self.assertIn("merged: 2 parts", self.family("report", task, "coder", self.token, "--part", "1"))

    def test_an_ending_after_a_path_names_the_file_beside_it(self):
        self.split_task()
        family = self.load_family()
        text = "- `src/ui/HallPlan.tsx` and `.module.css` (new); `src/ui/Seat.tsx`, `.module.css` and `.test.tsx`; `src/a.ts` uses `.b`"
        for name, there in (("HallPlan.module.css", True), ("Seat.module.css", True), ("Seat.test.tsx", True),
                            ("HallPlan.test.tsx", False), ("Plan.module.css", False)):
            with self.subTest(name=name):
                self.assertIs(family.mentions(text, f"src/ui/{name}"), there)

    def test_a_part_worktree_moved_off_its_base_is_refused(self):
        task, folder = self.split()
        self.family("brief", task, "coder", self.token, "--part", "1")
        wt = self.worktree(task, 1)
        self.part(task, folder, 1, ["a.ts", "b.ts"], wt)
        subprocess.run(["git", "-C", str(wt), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "x",
                        "--allow-empty"], check=True)
        out = self.family("report", task, "coder", self.token, "--part", "1", ok=False)
        self.assertIn("no longer on the base the family cut", out)

    def test_parts_start_from_the_task_state_in_parallel_and_never_change_a_contract(self):
        task, folder = self.split(dirty=True)
        self.assertIn("in parallel", self.family("resume", task))
        for n in (1, 2):
            self.family("brief", task, "coder", self.token, "--part", str(n))
        wt = self.worktree(task, 2)
        self.assertEqual((wt / "notes.txt").read_text(), "work in progress", "uncommitted changes are in the base")
        self.part(task, folder, 2, ["c.ts", "d.ts", "e.ts"], wt)
        (wt / "src" / "types.ts").write_text("export type Side = number\n")
        out = self.family("report", task, "coder", self.token, "--part", "2", ok=False)
        self.assertIn("part 2 changed src/types.ts, outside its part", out)
        self.family("resume", task)
        (wt / "src" / "types.ts").write_text("export type Types = string\n")
        self.part(task, folder, 1, ["a.ts", "b.ts"], self.worktree(task, 1))
        self.family("report", task, "coder", self.token, "--part", "1")
        out = self.family("report", task, "coder", self.token, "--part", "2")
        self.assertIn("merged: 2 parts, 5 file(s)", out)
        self.assertEqual((self.root / "notes.txt").read_text(), "work in progress")

    def test_a_blocked_part_waits_for_the_human_and_merges_nothing(self):
        task, folder = self.split()
        self.family("brief", task, "coder", self.token, "--part", "1")
        self.part(task, folder, 1, [], self.worktree(task, 1), status="blocked")
        out = self.family("report", task, "coder", self.token, "--part", "1")
        self.assertIn("accepted: coder part 1 blocked", out)
        self.assertEqual(self.status(task)["state"], "waiting-human")

    # the command rules in every brief of a child with Bash (an improver proposal from a live run's guard denials)
    def command_rules(self):
        sys.path.insert(0, str(self.plugin / "lib"))
        import roles
        return ("## Commands\n\n- One plain command per call. No `cd`", "`git grep --untracked -nE '<a|b>' -- <path>`",
                f"- Git only as `git {'|'.join(roles.GIT_READ)}`")

    def test_every_brief_of_a_bash_role_says_how_the_command_guard_works(self):
        seen = {}
        task = self.task("planner", "coder", "tester", "reviewer")
        seen["planner"] = self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        self.family("report", task, "planner", self.token)
        seen["critic"] = self.family("brief", task, "critic", self.token)
        self.judge(task, "critic", "- none")
        self.family("resume", task)
        for role in ("coder", "tester", "reviewer"):
            seen[role] = self.family("brief", task, role, self.token)
            self.step(task, role)
        seen["designer"] = self.family("brief", self.task("designer"), "designer", self.token)
        improvement, _, _ = self.improve()
        seen["improver"] = self.family("brief", improvement, "improver", self.token)
        for role, brief in seen.items():
            for words in self.command_rules():
                with self.subTest(role=role, words=words[:20]):
                    if role in ("planner", "designer", "improver"):
                        self.assertNotIn(words, brief)
                    else:
                        self.assertIn(words, brief)

    def test_the_seniors_parts_and_juniors_briefs_say_it_too(self):
        task, folder = self.split_task()
        briefs = {"senior split": self.family("brief", task, "coder", self.token)}
        self.senior(task, folder)
        briefs["part"] = self.family("brief", task, "coder", self.token, "--part", "1")
        self.build_in_parallel(task, folder)
        briefs["senior integrate"] = self.family("brief", task, "coder", self.token)
        self.integrate(task, folder)
        briefs["junior tester"] = self.family("brief", task, "tester", self.token, "--part", "1")
        self.junior_test(folder, 1)
        self.family("report", task, "tester", self.token, "--part", "1")
        briefs["senior tester"] = self.family("brief", task, "tester", self.token)
        self.assertIn("You are the senior tester", briefs["senior tester"])
        for name, brief in briefs.items():
            for words in self.command_rules():
                with self.subTest(brief=name, words=words[:20]):
                    self.assertIn(words, brief)
            self.assertEqual(brief.count("## Commands\n"), 1, name)
    def test_parts_add_to_a_shared_file_through_the_senior(self):
        task, folder = self.split_task()
        plan = folder / "plan.md"
        plan.write_text(plan.read_text().replace("| `src/e.ts` | new | 1 |\n", "| `src/e.ts` | new | 1 |\n| `src/app.css` | edit | 1 |\n"))
        self.family("brief", task, "coder", self.token)
        shared = "- `src/app.css` — both sides add their rules\n"
        self.assertIn("which is shared", self.senior(task, folder, shared=shared,
                                                     parts=self.PARTS.replace("`src/b.ts`", "`src/b.ts`, `src/app.css`"),
                                                     ok=False))
        self.family("resume", task)
        self.assertIn("no part builds src/app.css", self.senior(task, folder, ok=False))
        self.family("resume", task)
        self.senior(task, folder, shared=shared)
        brief = self.family("brief", task, "coder", self.token, "--part", "1")
        self.assertIn(f"Several parts add to `src/app.css`: never edit them. Write what your part needs added to them "
                      f"in `{folder / 'coder' / 'shared-1.md'}`", brief)
        self.family("brief", task, "coder", self.token, "--part", "2")
        (folder / "coder").mkdir(exist_ok=True)
        (folder / "coder" / "shared-1.md").write_text("## `src/app.css`\n.left {}\n")
        self.part(task, folder, 1, ["a.ts", "b.ts"], self.worktree(task, 1))
        self.part(task, folder, 2, ["c.ts", "d.ts", "e.ts"], self.worktree(task, 2))
        self.family("report", task, "coder", self.token, "--part", "1")
        self.family("report", task, "coder", self.token, "--part", "2")
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn(f"Add what the parts need to the shared files `src/app.css`: their additions are in "
                      f"`{folder / 'coder' / 'shared-1.md'}`", brief)

    def test_the_family_deletes_a_planned_file_a_coder_marks(self):
        (self.root / "src").mkdir()
        (self.root / "src/Header.tsx").write_text("old")
        (self.root / "src/Old.tsx").write_text("old")
        (self.root / "src/Keep.tsx").write_text("keep")
        self.commit()
        task = self.task("coder", "tester")
        folder = self.root / ".family/tasks" / task
        (folder / "plan.md").write_text(PLAN.replace("| `src/Header.tsx` | edit | 1 |\n",
                                                     "| `src/Header.tsx` | edit | 1 |\n| `src/Old.tsx` | delete | 1 |\n"))
        self.family("brief", task, "coder", self.token)
        (self.root / "src/Header.tsx").write_text("new")
        (folder / "coder").mkdir(exist_ok=True)
        (folder / "coder" / "report.md").write_text(f"status: done\ntoken: {self.token}\nfiles: changes.md\n---\ndone\n")
        (folder / "changes.md").write_text(CHANGES.replace("the login button", "the login button\n- delete: `src/Keep.tsx`"))
        self.assertIn("deletes src/Keep.tsx, which is not in the plan's Files",
                      self.family("report", task, "coder", self.token, ok=False))
        self.assertTrue((self.root / "src/Keep.tsx").is_file())
        self.family("resume", task)
        (folder / "changes.md").write_text(CHANGES.replace("the login button", "the login button\n- delete: `src/Old.tsx`"))
        self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))
        self.assertFalse((self.root / "src/Old.tsx").exists())

    def junior_test(self, folder, n, verdict="pass", result="pass"):
        (folder / f"test-report-{n}.md").write_text(
            f"# Test report, Part {n}\n\n## Requirements\n- R1 — {result} — read src/a.ts\n\n## Failures\n"
            + ("- `src/a.ts:1` the side is wrong\n" if verdict == "fail" else "- none\n") + f"\n## Verdict\n{verdict}\n")
        (folder / "tester").mkdir(exist_ok=True)
        (folder / "tester" / f"report-{n}.md").write_text(
            f"status: {'fail' if verdict == 'fail' else 'done'}\ntoken: {self.token}\nfiles: test-report-{n}.md\n---\npart {n}\n")

    def test_junior_testers_prove_their_parts_and_a_junior_failure_stands(self):
        task, folder = self.split()
        self.build_in_parallel(task, folder)
        self.integrate(task, folder)
        self.assertIn("tested by junior testers first", self.family("brief", task, "tester", self.token, ok=False))
        self.assertIn("not a part waiting for its junior tester",
                      self.family("brief", task, "tester", self.token, "--part", "2", ok=False))  # part 2 cites nothing
        brief = self.family("brief", task, "tester", self.token, "--part", "1")
        self.assertIn("Prove these requirements of the plan, and nothing else: R1", brief)
        self.assertIn("Do not run the project's commands", brief)
        self.assertIn(str(folder / "test-report-1.md"), brief.split("## Finish")[0])
        self.junior_test(folder, 1, verdict="fail", result="fail")
        out = self.family("report", task, "tester", self.token, "--part", "1")
        self.assertIn("accepted: tester part 1 fail (R1)", out)
        self.assertIn("tester on sonnet (the senior tester", out)
        brief = self.family("brief", task, "tester", self.token)
        self.assertIn("You are the senior tester", brief)
        self.assertIn(str(folder / "test-report-1.md"), brief)
        self.child(task, "tester")
        self.assertIn("does not fail R1, which a junior tester failed", self.family("report", task, "tester", self.token, ok=False))
        self.child(task, "tester", status="fail")
        (folder / "test-report.md").write_text(test_report("fail", requirements="- R1 — fail — the side\n- AC1 — fail — the side",
                                                           failures="- `src/a.ts:1` the side is wrong"))
        out = self.family("report", task, "tester", self.token)
        self.assertIn("accepted: tester fail", out)
        self.assertIn("next: coder on", out)
        self.assertNotIn("senior", out)  # a fix round is one coder, then one tester

    def test_a_split_plan_resumed_at_the_limit_gets_a_plain_fix_round(self):
        task, folder = self.split()
        self.build_in_parallel(task, folder)
        self.integrate(task, folder)
        self.family("brief", task, "tester", self.token, "--part", "1")
        self.junior_test(folder, 1)
        self.family("report", task, "tester", self.token, "--part", "1")
        path = folder / "status.json"
        status = json.loads(path.read_text())
        status["round"] = 2  # two fix rounds later
        path.write_text(json.dumps(status))
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester", status="fail")
        self.assertIn("after 2 fix rounds", self.family("report", task, "tester", self.token))
        out = self.family("resume", task)
        self.assertIn("next: coder on", out)
        self.assertNotIn("senior", out)
        self.assertIn("fix round 3", self.family("brief", task, "coder", self.token))

    # one rejection, every fault
    def test_a_plan_is_rejected_once_with_every_fault(self):
        plan = PLAN.replace("| a button | `src/Header.tsx`: the header's Button | reuse | yes | planner |",
                            "| a player | `src/Player.tsx` | extend: take a prop | yes (its API) | planner |") \
            .replace("| `src/Header.tsx` | edit | 1 |", "| src/Header.tsx | edit | 1 |") \
            .replace("covers R1\n", "covers R7\n").replace("### A.", "A.").replace("### B.", "B.")
        task, out = self.plan_report(plan)
        self.assertIn("rejected: 6 faults, fix every one: (1) ", out)
        for fault in ("the action is one of reuse, extend, create, delete, not 'extend: take a prop'",
                      "Shared is yes or no, not 'yes (its API)'", "would extend 'a player', which is shared",
                      "Files row 'src/Header.tsx' names no file in backticks", "step 1 covers R7", "plan.md has no option"):
            with self.subTest(fault=fault):
                self.assertIn(fault, out)
        self.assertIn("6 faults", self.family("brief", task, "planner", self.token))
        self.assertEqual(self.inbox()[-1]["detail"].count("\n"), 0)

    def test_a_split_and_a_critic_are_rejected_once_with_every_fault(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        out = self.senior(task, folder, parts=self.PARTS.replace("R1", "R9").replace("`src/b.ts`", "`src/zz.ts`"), ok=False)
        for fault in ("cites R9", "names src/zz.ts, which is not in the plan's Files", "no part builds src/b.ts"):
            self.assertIn(fault, out)
        task = self.task("planner", "coder")
        self.step(task, "planner", critic=None)
        out = self.judge(task, "critic", "- C1 — small — one\n- C2 — loud — two — Steps", ok=False)
        self.assertIn("comment '- C1 — small — one'", out)
        self.assertIn("comment '- C2 — loud — two — Steps'", out)

    def test_the_same_check_on_other_files_is_the_same_check(self):
        self.permit(scope="owner")
        task, folder = self.coder_task()
        self.child(task, "coder")
        self.bad_coder_reports(task, folder, 1)
        for name in ("One", "Two"):
            (self.root / f"src/{name}.tsx").write_text("x")
        self.assertIn("the rule likely misfires here", self.bad_coder_reports(task, folder, 1))

    def test_a_waiver_never_skips_the_humans_decision_on_a_dependency(self):
        self.permit(scope="owner")
        task, folder = self.coder_task()
        self.child(task, "coder")
        (self.root / "package.json").write_text('{"dependencies": {"left-pad": "1"}}')
        out = self.bad_coder_reports(task, folder, 2)
        self.assertIn("changes.md does not name", out)
        self.assertIn("(design tokens or dependencies)", out)
        self.assertNotIn("misfires", out)
        self.assertIn("nothing to waive", self.family("report", task, "coder", self.token, "--waive", ok=False))

    def test_a_waiver_of_the_report_never_skips_a_boundary(self):
        self.permit(scope="owner")
        task, folder = self.coder_task()
        self.child(task, "coder")
        bad = CHANGES.replace("## Deviations\n- none\n\n", "")
        (folder / "changes.md").write_text(bad)
        for _ in range(2):
            self.family("report", task, "coder", self.token, ok=False)
        (self.root / "package.json").write_text('{"dependencies": {"left-pad": "1"}}')
        self.assertIn("(design tokens or dependencies)",
                      self.family("report", task, "coder", self.token, "--waive", ok=False))

    def test_a_finding_that_does_not_parse_hides_no_wrong_verdict(self):
        task = self.task("reviewer")
        self.family("brief", task, "reviewer", self.token)
        self.child(task, "reviewer", "done")
        (self.root / ".family/tasks" / task / "review.md").write_text(
            "# Review\n\n## Findings\n1. the button is wrong\n\n## Quality\n- none\n\n## Checked and clean\n- all\n\n"
            "## Verdict\nchanges\n")
        out = self.family("report", task, "reviewer", self.token, ok=False)
        self.assertIn("review.md's Verdict says 'changes'", out)
        self.assertIn("finding '1. the button is wrong'", out)

    # fewer false alarms
    def test_the_audit_ignores_what_is_no_file_of_the_project(self):
        task = self.task("planner")
        folder = self.root / ".family/tasks" / task
        (self.root / "src/pages").mkdir(parents=True, exist_ok=True)
        (self.root / "src/pages/home.tsx").write_text("x")
        (self.root / "src/feed.ts").write_text("x")
        self.family("brief", task, "planner", self.token)
        self.traced("planner", [self.read("src/pages/home.tsx")])
        self.child(task, "planner")
        (folder / "plan.md").write_text(PLAN.replace(
            "- Design system: the header's Button", "- Design system: `/about`, `/src/feed.ts`, `feat/new-theme`, `next/image`, "
            "`feed.ts`, `src/pages/`, `pages/home.tsx`, `src/feed.ts`, `src/made-up.ts`"))
        self.family("report", task, "planner", self.token)
        self.judge(task, "critic", "- none")
        named = [d.rsplit(": ", 1)[1] for _, _, d in self.audit_notes() if "never read" in d]
        self.assertEqual(named, ["src/feed.ts", "src/made-up.ts"])

    def token_free_task(self, change="edit, no token change: a class for the button", dirty=""):
        (self.root / "src").mkdir(exist_ok=True)
        (self.root / "src/tokens.css").write_text(":root { --brand: red; }\n.a { color: var(--brand); }\n")
        (self.root / "src/Header.tsx").write_text("x\n")
        self.write_maps(Tokens="`src/tokens.css`")
        self.commit()
        if dirty:
            (self.root / "src/tokens.css").write_text(dirty)
        task = self.task("planner", "coder")
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        (folder / "plan.md").write_text(PLAN.replace("| `src/Header.tsx` | edit | 1 |",
                                                     f"| `src/Header.tsx` | edit | 1 |\n| `src/tokens.css` | {change} | 1 |"))
        return task, folder, self.family("report", task, "planner", self.token, ok=None)

    def test_class_rules_in_a_token_stylesheet_need_no_decision_and_a_token_still_does(self):
        self.assertIn("without a shared Reuse row", self.token_free_task(change="edit: a class")[2])
        task, folder, out = self.token_free_task()
        self.assertIn("accepted: planner done", out)
        self.judge(task, "critic", "- none")
        self.family("resume", task)
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder")
        (folder / "changes.md").write_text(CHANGES.replace("`src/Header.tsx`", "`src/Header.tsx`, `src/tokens.css`"))
        css = self.root / "src/tokens.css"
        css.write_text(css.read_text().replace("--brand: red", "--brand: blue"))
        self.assertIn("src/tokens.css: tokens changed, but the plan says 'no token change'",
                      self.family("report", task, "coder", self.token, ok=False))
        css.write_text(css.read_text().replace("--brand: blue", "--brand: red") + ".b:hover { color: var(--brand); }\n")
        self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))

    def test_a_token_change_in_a_file_the_human_had_uncommitted_is_seen(self):
        task, folder, _ = self.token_free_task(dirty=":root { --brand: green; }\n")
        self.judge(task, "critic", "- none")
        self.family("resume", task)
        self.start_on_top(task)
        self.child(task, "coder")
        (folder / "changes.md").write_text(CHANGES)
        css = self.root / "src/tokens.css"
        css.write_text(":root { --brand: blue; }\n")
        self.assertIn("src/tokens.css: tokens changed", self.family("report", task, "coder", self.token, ok=False))
        css.write_text(":root { --brand: green; }\n.b { top: 0; }\n")
        self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))

    def test_css_tokens_sees_every_way_to_change_a_token(self):
        cli = self.load_family()
        base = ('@import "a.css";\n:root { --a: 1px; --icon: url(data:x;y,z); --s: "a;b"; }\n.dark { --a: 2px }\n'
                "$gap: #{$x}px;\n.a { color: red; }\n")
        same = (base + ".b--on:hover { color: var(--a); }", base.replace("red", "blue"), base.replace("1px", "1px /* why */"),
                base.replace(" --a: 1px;", "\n  --a:   1px;"), base + "@media (width > 1px) { .c { top: 0 } }")
        other = (base.replace("1px;", "3px;"), base.replace("2px", "3px"), base.replace("y,z", "y,q"), base.replace("a;b", "a;c"),
                 base.replace("$x", "$y"), base.replace("a.css", "b.css"), base + ".d { --a: 3px }", base.replace(".dark", ".dim"),
                 base.replace("--a: 1px;", ""), base.replace("1px;", "\n 4px;"),
                 base + "@property --a { initial-value: 3px }")
        for text in same:
            with self.subTest(same=text):
                self.assertEqual(cli.css_tokens(text), cli.css_tokens(base))
        for text in other:
            with self.subTest(other=text):
                self.assertNotEqual(cli.css_tokens(text), cli.css_tokens(base))

    # recovery (module 14)
    BAD_CHANGES = CHANGES.replace("`src/Header.tsx`", "the header")

    def bad_coder_reports(self, task, folder, times):
        out = ""
        for _ in range(times):
            (folder / "changes.md").write_text(self.BAD_CHANGES)
            out = self.family("report", task, "coder", self.token, ok=False)
        return out

    def test_a_rejected_report_goes_back_to_the_child_one_model_up(self):
        task, folder = self.coder_task()
        self.child(task, "coder")
        out = self.bad_coder_reports(task, folder, 1)
        self.assertIn("next: the same coder again", out)
        self.assertIn("a new coder on opus", out)  # sonnet without a plan, one step up
        self.assertEqual(self.status(task)["state"], "running")
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("## Your last report was rejected", brief)
        self.assertIn("changes.md does not name src/Header.tsx", brief)
        (folder / "changes.md").write_text(CHANGES)
        self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))
        self.assertNotIn("Your last report was rejected", self.family("brief", task, "tester", self.token))

    def test_the_same_check_twice_is_waived_on_the_owners_machine(self):
        self.permit(scope="owner")
        task, folder = self.coder_task()
        self.assertIn("nothing to waive", self.family("report", task, "coder", self.token, "--waive", ok=False))
        self.child(task, "coder")
        out = self.bad_coder_reports(task, folder, 2)
        self.assertIn("the rule likely misfires here", out)
        self.assertIn(f"family report {task} coder <token> --waive", out)
        self.assertEqual(self.status(task)["state"], "running")
        out = self.family("report", task, "coder", self.token, "--waive")
        self.assertIn("accepted: coder done (waived: changes.md does not name src/Header.tsx)", out)
        self.assertNotIn("waivable", self.status(task))
        self.assertEqual(self.status(task)["history"][-1]["waived"], "changes.md does not name src/Header.tsx")
        self.assertIn("waiver", self.family("inbox"))
        self.assertIn("1 check(s) waived in a task", self.family("improve", "due"))  # no finished tasks needed

    def test_a_grantee_waives_only_on_the_humans_go(self):
        task, folder = self.coder_task()
        self.child(task, "coder")
        out = self.bad_coder_reports(task, folder, 2)
        self.assertIn("Ask the human: accept the report without that one check", out)
        self.assertEqual(self.status(task)["state"], "waiting-human")
        self.family("resume", task)
        self.assertIn("accepted: coder done (waived", self.family("report", task, "coder", self.token, "--waive"))

    def test_a_waiver_passes_only_the_check_that_misfired_and_a_third_rejection_waits(self):
        self.permit(scope="owner")
        task, folder = self.coder_task()
        self.child(task, "coder")
        self.bad_coder_reports(task, folder, 2)
        (folder / "changes.md").write_text(CHANGES.replace("## Deviations\n- none\n\n", ""))
        out = self.family("report", task, "coder", self.token, "--waive", ok=False)
        self.assertIn("changes.md has no section Deviations", out)
        self.assertIn("rejected 3 times in a row", out)
        self.assertEqual(self.status(task)["state"], "waiting-human")

    def test_a_boundary_is_never_retried_or_waived(self):
        self.permit(scope="owner")
        task, folder = self.coder_task()
        self.child(task, "coder")
        (self.root / ".claude").mkdir()
        (self.root / ".claude/settings.json").write_text("{}")
        for _ in range(2):
            out = self.family("report", task, "coder", self.token, ok=False)
            self.assertIn("boundary of the family", out)
            self.assertEqual(self.status(task)["state"], "waiting-human")
            self.family("resume", task)
        self.assertNotIn("waivable", self.status(task))

    def test_an_improvement_is_due_after_enough_evidence_and_tasks(self):
        self.assertIn("not due: evidence weighs 0 of 6; 0 of 2 tasks", self.family("improve", "due", ok=False))
        for text in ("the coder misread the brief", "the tester ran a command twice"):
            self.family("note", text)
        first = self.task("planner")
        self.assertNotIn("then:", self.step(first, "planner"))
        second = self.task("planner", title="Add a logout button")
        out = self.step(second, "planner")
        self.assertIn("then: an improvement of the family is due (2 new inbox note(s) weighing 6). Offer the human", out)
        self.permit(scope="owner")
        self.assertIn("Tell the human in one line and start it now", self.family("status", second))
        self.assertIn("due: 2 new inbox note(s) weighing 6", self.family("improve", "due"))
        self.family("improve")
        due = self.family("improve", "due", ok=False)
        self.assertIn("the last improvement is 0 h old (wait 24 h)", due)
        self.assertIn("an improvement is open", due)
        self.assertIn("0 of 2 tasks", due)

    def test_a_failure_seen_in_two_tasks_weighs_more(self):
        for _ in range(2):
            task = self.task("planner")
            self.family("note", "the planner skipped stack.md", task)
        self.assertIn("1 failure(s) seen in two or more tasks", self.family("improve", "due", ok=False))

    def test_improve_with_an_empty_inbox_does_nothing(self):
        self.assertIn("the inbox is empty", self.family("improve"))

    def test_improve_makes_an_improver_task_with_the_notes(self):
        task, note, out = self.improve()
        self.assertIn("owner: an accepted proposal is built in the family repo", out)
        self.assertIn("no route question", out)
        self.assertEqual(self.status(task)["route"], ["improver"])
        self.assertIn(note, (self.root / ".family/tasks" / task / "inbox.md").read_text())
        brief = self.family("brief", task, "improver", self.token)
        self.assertIn("## For the improver", brief)
        self.assertIn("inbox.md", brief)
        self.assertIn("plugins/family/security/", brief)
        self.assertIn("one at a time", self.family("improve", ok=False))

    def test_the_improver_cannot_be_routed(self):
        self.assertIn("only on a task from family improve", self.family("route", self.task(), "improver", ok=False))

    def test_a_proposal_must_cite_known_notes(self):
        task, note, _ = self.improve()
        self.assertIn("cites no inbox note", self.propose(task, self.proposal("nothing")))
        self.family("resume", task)
        self.assertIn("not in inbox.md: N-20260101-000000-abcd", self.propose(task, self.proposal("N-20260101-000000-abcd")))

    def test_a_proposal_may_not_touch_protected_files(self):
        task, note, _ = self.improve()
        for files in ("- `plugins/family/security/gate.py`", f"- `{self.plugin}/hooks/write_guard.py`", "- `lib/roles.py`",
                      "- `plugins/family/agents/coder.md` and plugins/family/LICENSE", "- `License`",
                      "- `plugins/family/agents/coder.md`\n- also hooks/hooks.json"):
            with self.subTest(files=files):
                self.assertIn("changes protected files", self.propose(task, self.proposal(note, files=files)))
                self.family("resume", task)

    def test_a_proposal_needs_a_file_and_may_keep_template_comments(self):
        task, note, _ = self.improve()
        self.assertIn("names no file", self.propose(task, self.proposal(note, files="- the coder's prompt")))
        self.family("resume", task)
        out = self.propose(task, self.proposal(note, task="<!-- one paragraph -->\nMake the coder name every file."))
        self.assertIn("accepted: improver done", out)

    def test_mom_approves_a_small_proposal(self):
        task, note, _ = self.improve()
        out = self.propose(task, self.proposal(note))
        self.assertIn("accepted: improver done", out)
        self.assertIn(f"a small improvement: you approve it. Tell the human in one line what it changes, run "
                      f"family improve start {task} now", out)

    def test_improve_start_needs_the_family_repo(self):
        task, note, _ = self.improve()
        self.propose(task, self.proposal(note))
        self.assertIn("does not run from the family's git repository", self.family("improve", "start", task, ok=False))

    def test_improve_start_makes_a_worktree_of_the_family_repo(self):
        task, note, _ = self.improve()
        self.propose(task, self.proposal(note, task="Make the coder name every file.\nDone when: a test shows it."))
        repo = self.tmp / "family-repo"
        shutil.copytree(self.plugin, repo / "plugins" / "family")
        (repo / "LICENSE").write_text("proprietary\n")
        git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        subprocess.run(git + ["add", "-A"], check=True)
        subprocess.run(git + ["commit", "-qm", "init"], check=True)
        out = subprocess.run(["python3", str(repo / "plugins/family/bin/family"), "improve", "start", task],
                             cwd=self.root, capture_output=True, text=True, env=self.env())
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        place = self.tmp / "family-repo-improve-make-the-coder-name-every-file"
        self.assertIn(f"worktree {place} on improve/make-the-coder-name-every-file", out.stdout)
        self.assertIn(note, out.stdout)
        self.assertIn("Done when", (place / ".family/improve/proposal.md").read_text())
        branch = subprocess.run(["git", "-C", str(place), "branch", "--show-current"], capture_output=True, text=True).stdout
        self.assertEqual(branch.strip(), "improve/make-the-coder-name-every-file")
        again = subprocess.run(["python3", str(repo / "plugins/family/bin/family"), "improve", "start", task],
                               cwd=self.root, capture_output=True, text=True, env=self.env())
        self.assertIn("already started", again.stdout + again.stderr)
        self.assertIn("approved by: mom", (place / ".family/improve/approval.md").read_text())

        def check():
            return subprocess.run(["python3", str(place / "plugins/family/bin/family"), "improve", "check"],
                                  cwd=place, capture_output=True, text=True, env=self.env())
        (place / "plugins/family/agents/coder.md").write_text("changed\n")
        first = check()
        self.assertIn("small: 1 file(s), all in the proposal", first.stdout, first.stdout + first.stderr)
        (place / "plugins/family/agents/tester.md").write_text("changed\n")
        self.assertIn("files the proposal did not name (plugins/family/agents/tester.md)", check().stdout)

    # module 22: the improver forgets what is done
    def family_repo(self):
        repo = self.tmp / "family-repo"
        shutil.copytree(self.plugin, repo / "plugins" / "family")
        (repo / "LICENSE").write_text("proprietary\n")
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        subprocess.run(self.git_in(repo) + ["add", "-A"], check=True)
        subprocess.run(self.git_in(repo) + ["commit", "-qm", "init"], check=True)
        return repo

    def git_in(self, where):
        return ["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@t"]

    def from_repo(self, repo, *args):
        out = subprocess.run(["python3", str(repo / "plugins/family/bin/family"), *args], cwd=self.root,
                             capture_output=True, text=True, env=self.env())
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        return out.stdout

    def test_a_proposal_takes_its_notes_out_of_the_inbox_and_a_dropped_one_gives_them_back(self):
        self.permit(scope="owner")
        other = re.search(r"noted (N-\S+)", self.family("note", "the tester ran nothing")).group(1)
        task, note, _ = self.improve()
        self.assertIn("accepted: improver done", self.propose(task, self.proposal(note)))
        inbox_now = self.family("inbox")
        self.assertNotIn(note, inbox_now)
        self.assertIn(other, inbox_now, "a note the proposal does not cite stays open")
        self.assertIn("1 note(s) of the dropped proposal are open again", self.family("done", task, "--yes"))
        self.assertIn(note, self.family("inbox"))

    def test_a_merged_improvement_closes_its_notes_and_the_improver_forgets_it(self):
        task, note, _ = self.improve()
        self.propose(task, self.proposal(note, task="Make the coder name every file.\nDone when: a test shows it."))
        repo = self.family_repo()
        self.from_repo(repo, "improve", "start", task)
        place = self.tmp / "family-repo-improve-make-the-coder-name-every-file"
        memory = self.root / ".family/roles/improver/MEMORY.md"
        memory.parent.mkdir(parents=True, exist_ok=True)
        memory.write_text(f"# improver memory\n2026-01-01 — {note} — make the coder name every file\n2026-01-01 — keep this\n")
        self.family("done", task, "--yes")
        self.assertNotIn(note, self.family("inbox"), "a started proposal keeps its notes")
        (place / "plugins/family/agents/coder.md").write_text("changed\n")
        subprocess.run(self.git_in(place) + ["commit", "-qam", "the fix"], check=True)
        self.family("note", "a new failure")
        out = self.from_repo(repo, "improve")
        self.assertNotIn("built and merged", out, "an unmerged branch is not built")
        new = re.search(r"improve: (\S+)", out).group(1)
        self.family("done", new, "--yes")
        subprocess.run(self.git_in(repo) + ["merge", "--no-ff", "-qm", "merge", "improve/make-the-coder-name-every-file"],
                       check=True)
        out = self.from_repo(repo, "improve")
        self.assertIn("built and merged: Make the coder name every file. (1 note(s) done)", out)
        self.assertNotIn(note, memory.read_text())
        self.assertIn("keep this", memory.read_text())
        new = re.search(r"improve: (\S+)", out).group(1)
        brief = self.family("brief", new, "improver", self.token)
        self.assertIn("Already built and merged into the family", brief)
        self.assertIn(": Make the coder name every file.", brief)
        self.assertNotIn(note, (self.root / ".family/tasks" / new / "inbox.md").read_text())

    def test_improvements_started_in_the_same_second_do_not_share_their_notes(self):
        cli = self.plugin / "bin" / "family"
        frozen = cli.read_text().replace("def now() -> str:\n", 'def now() -> str:\n    return "2026-01-01T00:00:00Z"\n')
        self.assertNotEqual(frozen, cli.read_text())
        self.permit(scope="owner")
        cli.write_text(frozen)
        task, note, _ = self.improve()
        self.propose(task, self.proposal(note, task="Make the coder name every file.\nDone when: a test shows it."))
        self.from_repo(self.family_repo(), "improve", "start", task)
        self.family("done", task, "--yes")
        self.family("note", "a new failure")
        second = re.search(r"improve: (\S+)", self.family("improve")).group(1)
        self.assertEqual(second, task, "the id is free again after done")
        self.assertNotIn("open again", self.family("done", second, "--yes"))
        self.assertNotIn(note, self.family("inbox"), "the first improvement's note stays proposed")

    def test_done_notes_leave_the_inbox_file_after_thirty_days(self):
        self.permit(scope="owner")
        notes = self.perm_dir / "inbox" / "notes.jsonl"
        notes.parent.mkdir(parents=True, exist_ok=True)
        old = {"id": "N-20200101-000000-aaaa", "at": "2020-01-01T00:00:00Z", "kind": "human", "detail": "old",
               "state": "done", "done_at": "2020-01-01T00:00:00Z"}
        recent = dict(old, id="N-20200101-000000-bbbb", done_at="2999-01-01T00:00:00Z")
        notes.write_text(json.dumps(old) + "\n" + json.dumps(recent) + "\n")
        self.family("improve", "due", ok=None)
        text = notes.read_text()
        self.assertNotIn("aaaa", text)
        self.assertIn("bbbb", text)

    # module 23: learn mode
    LEARN_QUESTIONS = """# Questions: Add a login button

1. [component] The header has no outline button. Which style?
   - A. The existing primary Button (recommended)
     Why: the header already uses it
     Benefit: no new component
     Cost: it does not stand out
   - B. Other
"""

    def test_learn_and_auto_together_are_refused(self):
        task = self.task()
        self.assertIn("Pick one", self.family("route", task, "planner", "coder", "--learn", "--auto", ok=False))

    def test_in_learn_mode_every_option_says_why_benefit_and_cost(self):
        task = self.task()
        self.assertIn("(learn: every open choice goes to the human", self.family("route", task, "planner", "coder", "--learn"))
        folder = self.root / ".family/tasks" / task
        self.assertIn("## Learn mode", self.family("brief", task, "planner", self.token))
        (folder / "planner").mkdir(exist_ok=True)
        (folder / "planner/questions.md").write_text(QUESTIONS)
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        out = self.family("report", task, "planner", self.token, ok=None)
        self.assertIn("Q1 option A has no Why, Benefit, Cost line", out)
        (folder / "planner/questions.md").write_text(self.LEARN_QUESTIONS)
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        self.assertIn("Ask the human", self.family("report", task, "planner", self.token))
        journal = (self.root / ".family/journal" / f"{task}.md").read_text()
        self.assertIn("## The planner's questions, round 1", journal)
        self.assertIn("Cost: it does not stand out", journal)

    def test_the_journal_keeps_decisions_plan_and_each_roles_choices_for_fourteen_days(self):
        task = self.task()
        self.family("route", task, "planner", "coder", "--learn")
        folder = self.root / ".family/tasks" / task
        brief = folder / "brief.md"
        brief.write_text(brief.read_text().replace("## Decisions\n", "## Decisions\n\n- D1 (Q1): A. the primary Button\n"))
        self.step(task, "planner")
        self.family("resume", task)  # the human's go after the plan
        self.assertIn("Decisions I made", self.family("brief", task, "coder", self.token))
        self.child(task, "coder")
        self.assertIn("no `## Decisions I made` section", self.family("report", task, "coder", self.token, ok=None))
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder")
        (folder / "changes.md").write_text(CHANGES + "\n## Decisions I made\n- a guard for a missing user\n"
                                           "  Why: the header renders before login\n  Benefit: no crash\n  Cost: one branch\n")
        self.family("report", task, "coder", self.token)
        journal = self.root / ".family/journal" / f"{task}.md"
        text = journal.read_text()
        self.assertIn("- D1 (Q1): A. the primary Button", text)
        self.assertIn("## The coder's decisions (round 0, done)", text)
        self.assertIn("Benefit: no crash", text)
        self.assertIn("Files changed: `src/Header.tsx`", text)
        self.family("done", task, "--yes")
        self.assertIn(task, self.family("journal"))
        self.assertIn("a guard for a missing user", self.family("journal", task))
        self.assertEqual(self.task(), f"{task}-2", "a new task never writes into an older task's journal")
        old = datetime.datetime.now().timestamp() - 15 * 86400
        os.utime(journal, (old, old))
        self.assertIn("no journal", self.family("journal"))
        self.assertFalse(journal.exists())

    # modes
    def test_review_fix_runs_review_coder_review(self):
        task = self.task("review-fix")
        self.assertIn("review-fix", self.family("tasks"))
        self.assertEqual(self.status(task)["route"], ["reviewer", "coder", "reviewer"])
        self.step(task, "reviewer", status="changes")
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("There is no plan: fix exactly what the review", brief)
        self.assertIn("review.md", brief.split("## Write")[0])
        self.child(task, "coder")
        self.family("report", task, "coder", self.token)
        out = self.step(task, "reviewer", status="changes")
        self.assertIn("next: coder", out)
        self.step(task, "coder")
        self.assertIn("next: finished", self.step(task, "reviewer"))

    def test_a_check_before_the_coder_is_no_fix_round(self):
        for mode, checker, bad in (("check-fix", "tester", "fail"), ("review-fix", "reviewer", "changes")):
            with self.subTest(mode=mode):
                self.commit()  # the other mode's changes
                task = self.task(mode)
                self.assertIn("next: coder on sonnet", self.step(task, checker, status=bad))
                self.assertEqual(self.status(task)["round"], 0)
                for fix_round in (1, 2):  # the first fix, then two rounds more, as in every other mode
                    self.step(task, "coder")
                    self.assertIn("next: coder on opus", self.step(task, checker, status=bad))
                    self.assertEqual(self.status(task)["round"], fix_round)
                self.step(task, "coder")
                self.assertIn("after 2 fix rounds", self.step(task, checker, status=bad))

    def test_the_audit_does_not_blame_the_coder_for_the_check_before_it(self):
        task = self.task("check-fix")
        for role, status in (("tester", "fail"), ("coder", "done"), ("tester", "fail"), ("coder", "done"), ("tester", "done")):
            self.step(task, role, status=status)
        self.assertEqual(len([d for _, _, d in self.audit_notes() if "fix round after" in d]), 1)

    # values (module 31)

    def plan_with(self, values, files="| `src/Header.tsx` | edit | 1 |", *route):
        """The CLI's answer to a plan with this Values section."""
        task = self.task(*(route or ("planner", "coder", "tester")))
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        plan = PLAN.replace("| `src/Header.tsx` | edit | 1 |", files).replace(
            "## Values\nnone — the button looks as the header's Button does\n", values)
        (self.root / ".family/tasks" / task / "plan.md").write_text(plan)
        return task, self.family("report", task, "planner", self.token, ok=None)

    def test_a_visual_plan_says_its_values_or_why_none(self):
        for values in ("", "## Values\nnone\n", "## Values\n<!-- later -->\n"):
            with self.subTest(values=values):
                self.assertIn("plan.md touches src/Header.tsx and has no Values table", self.plan_with(values)[1])
        self.assertIn("accepted: planner", self.plan_with("", "| `src/api.ts` | edit | 1 |")[1])
        self.assertIn("accepted: planner", self.plan_with("", "| `src/Header.tsx` | edit | 1 |", "planner", "designer", "coder")[1])

    def test_an_invented_value_is_never_waived(self):
        table = f"## Values\n{VALUES}\n"
        self.assertIn("accepted: planner", self.plan_with(table)[1])
        task, out = self.plan_with(table.replace('figma 1:2: "gap: 16px" |\n| V2', "looks right |\n| V2"))
        self.assertIn("plan.md: V1 has no source the family can check", out)
        self.family("brief", task, "planner", self.token)
        self.assertNotIn("--waive", self.family("report", task, "planner", self.token, ok=False))

    def test_two_sources_that_differ_are_told_to_the_human(self):
        table = VALUES.replace('| 16px | figma 1:2: "gap: 16px" |', '| 16px | figma 1:2: "gap: 16px"; conflict: figma 3:4: "gap: 24px" |')
        self.assertIn("tell the human, two sources differ: V1 (login button, space above): 16px",
                      self.plan_with(f"## Values\n{table}\n")[1])

    def test_a_design_without_values_is_rejected(self):
        self.assert_designer_rejects("Values table has no row", design(values="- gap md"))
        self.assert_designer_rejects("no space below for login button", design(values=VALUES.rsplit("\n", 1)[0]))

    def test_the_tester_answers_every_value(self):
        task = self.task("planner", "coder", "tester")
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        (folder / "plan.md").write_text(PLAN.replace("none — the button looks as the header's Button does", VALUES))
        self.family("report", task, "planner", self.token)
        self.judge(task, "critic", "- none")
        self.family("resume", task)
        self.assertIn("**Values** table has the 2 visual values", self.family("brief", task, "coder", self.token))
        self.child(task, "coder")
        self.family("report", task, "coder", self.token)
        self.assertIn("under `## Values` one line for every row", self.family("brief", task, "tester", self.token))
        self.child(task, "tester")
        given = "## Values\n- V1 — pass — `src/Header.tsx:1` — `// change` = 16px\n- V2 — {} — nothing follows it\n\n## In the browser"
        for values, words in (("## In the browser", "gives no result (`- V1 — pass | fail | not checked — …`) for V1, V2"),
                              (given.replace("// change", "mt-4").format("fail"),
                               "the tester reported pass but V2 failed; (2) test-report.md: V1 quotes `mt-4`, which is not in"),
                              (given.format("not checked"), "accepted: tester done")):
            with self.subTest(words=words):
                (folder / "test-report.md").write_text(test_report().replace("## In the browser", values))
                self.assertIn(words, self.family("report", task, "tester", self.token, ok=None))
                if "accepted" not in words:
                    self.family("brief", task, "tester", self.token)

    def test_a_final_answer_with_a_secret_is_refused_and_cleaned(self):
        secret = "q7Zp" + "4Lm9Xw2Rt6Vb8Nc3"  # made up
        (self.root / ".env").write_text(f"STRIPE_KEY={secret}\n")
        task = self.task("fix")
        self.start_on_top(task)
        self.child(task, "coder")
        report = self.root / ".family/tasks" / task / "coder/report.md"
        report.write_text(report.read_text() + f"the key is {secret}\n")
        out = self.family("report", task, "coder", self.token, ok=False)
        self.assertIn("the final answer holds the value of STRIPE_KEY (.env)", out)
        self.assertIn("next: the same coder again", out)
        self.assertIn("the key is [secret]", report.read_text())
        for path in (p for top in (self.root / ".family", self.perm_dir) for p in top.rglob("*") if p.is_file()):
            self.assertNotIn(secret, path.read_text(errors="replace"), str(path))

    def test_no_report_deletes_an_env_file(self):
        (self.root / ".env").write_text("A=1\n")
        task = self.task("fix")
        self.start_on_top(task)
        self.child(task, "coder")
        changes = self.root / ".family/tasks" / task / "changes.md"
        changes.write_text(changes.read_text() + "\n- delete: `.env`\n")
        self.assertIn("an .env file is the human's", self.family("report", task, "coder", self.token, ok=False))
        self.assertTrue((self.root / ".env").exists())

    def test_an_approve_before_the_fix_finishes_the_task(self):
        for mode, first in (("review-fix", "reviewer"), ("check-fix", "tester")):
            with self.subTest(mode=mode):
                task = self.task(mode)
                self.assertIn("next: finished", self.step(task, first))

    def test_a_fix_without_a_plan_follows_the_brief(self):
        self.assertIn("There is no plan: do what brief.md asks", self.family("brief", self.task("fix"), "coder", self.token))

    def test_only_checkers_repeat_and_the_improver_follows_only_a_reviewer(self):
        self.assertIn("Only the tester and the reviewer may appear twice", self.family("route", self.family("new", "x").strip(),
                      "coder", "tester", "coder", ok=False))
        self.assertIn("after a reviewer (review-improve)", self.family("route", self.family("new", "y").strip(),
                      "tester", "improver", ok=False))
        self.assertEqual(self.status(self.task("reviewer", "tester", "reviewer"))["route"], ["reviewer", "tester", "reviewer"])

    def test_review_improve_turns_findings_into_notes_for_the_improver(self):
        self.permit(scope="owner")
        task = self.task("review-improve")
        out = self.step(task, "reviewer", status="changes")
        self.assertIn("next: improver", out)
        review_notes = [n for n in self.inbox() if n["kind"] == "review"]
        self.assertEqual(len(review_notes), 1)
        self.assertIn("the button has no label", (self.root / ".family/tasks" / task / "inbox.md").read_text())
        self.family("brief", task, "improver", self.token)
        self.child(task, "improver")
        (self.root / ".family/tasks" / task / "proposal.md").write_text(self.proposal(review_notes[0]["id"]))
        self.assertIn("a small improvement: you approve it", self.family("report", task, "improver", self.token))

    def test_a_big_proposal_needs_the_human(self):
        task, note, _ = self.improve()
        files = "\n".join(f"- `plugins/family/agents/{r}.md`" for r in ("coder", "tester", "reviewer", "planner", "designer"))
        out = self.propose(task, self.proposal(note, files=files))
        self.assertIn("needs the human (it changes 5 family files (more than 4))", out)
        self.assertIn("--human-ok", out)
        self.assertIn("needs the human's yes", self.family("improve", "start", task, ok=False))
        self.family("done", task, "--yes")
        for task_text, reason in (("Add the left-pad package with npm install.", "adds a dependency"),
                                  ("Give the tester the Edit tool in its tools: line.", "changes what a child may do")):
            with self.subTest(reason=reason):
                task, note, _ = self.improve()
                self.assertIn(reason, self.propose(task, self.proposal(note, task=task_text)))
                self.family("done", task, "--yes")

    def test_a_grantee_draft_carries_no_project(self):
        self.family("note", f"the coder failed on {self.root}/src/a.ts in this project")
        task, note, out = self.improve(owner=False)
        inbox_md = (self.root / ".family/tasks" / task / "inbox.md").read_text()
        self.assertNotIn(str(self.root), inbox_md)
        self.assertNotIn("project/", inbox_md)
        out = self.propose(task, self.proposal(note, task=f"Fix the coder in {self.root}."))
        self.assertIn("names this machine's paths or this project", out)
        self.family("resume", task)
        out = self.propose(task, self.proposal(note, task="The coder changed no project file; approve the plan first."))
        self.assertNotIn("names this machine's paths", out)

    def test_the_coder_may_not_change_protected_files_of_the_family_repo(self):
        (self.root / "LICENSE").write_text("x")
        (self.root / "plugins/family/security").mkdir(parents=True)
        (self.root / "plugins/family/security/gate.py").write_text("x")
        self.commit()
        task = self.task("coder")
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder")
        (self.root / "plugins/family/security/gate.py").write_text("changed by a script")
        self.assertIn("protected files of the family repo changed (plugins/family/security/gate.py)",
                      self.family("report", task, "coder", self.token, ok=False))

    def test_a_proposal_may_not_name_protected_files_bare(self):
        for rel in ("scripts/check.sh", "plugins/family/hooks/write_guard.py"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text("x")
        task, note, _ = self.improve()
        for files in ("- `check.sh`", "- `../hooks/write_guard.py`"):
            with self.subTest(files=files):
                self.assertIn("changes protected files", self.propose(task, self.proposal(note, files=files)))
                self.family("resume", task)

    def test_the_coder_may_not_change_git_or_claude_files(self):
        task = self.task("coder")
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder")
        (self.root / ".claude").mkdir(exist_ok=True)
        (self.root / ".claude/settings.json").write_text("{}")
        self.assertIn("files no family child may change were changed (.claude/settings.json)",
                      self.family("report", task, "coder", self.token, ok=False))

    def test_the_coder_sees_the_verdict_after_the_loop_limit(self):
        task = self.task("coder", "tester")
        self.step(task, "coder")
        for _ in range(2):
            self.step(task, "tester", status="fail")
            self.step(task, "coder")
        self.step(task, "tester", status="fail")
        self.family("resume", task)
        self.assertIn("test-report.md", self.family("brief", task, "coder", self.token).split("## Write")[0])

    def test_a_grantee_gets_an_issue_draft(self):
        task, note, out = self.improve(owner=False)
        self.assertIn("not the owner: the proposal is an issue draft", out)
        self.assertIn("issue draft", self.family("brief", task, "improver", self.token))
        self.child(task, "improver")
        (self.root / ".family/tasks" / task / "proposal.md").write_text(self.proposal(note))
        self.assertIn("send it to the family's owner", self.family("report", task, "improver", self.token))
        self.assertIn("Only the family's owner builds improvements", self.family("improve", "start", task, ok=False))

    # status, resume, done
    def test_status_lists_tasks_without_a_permission(self):
        task = self.task("planner", "coder")
        (self.perm_dir / "permission.txt").unlink()
        out = self.family("status")
        self.assertIn(f'{task}  briefed  step 1/2  round 0  next planner  "Add a login button"', out)
        self.assertEqual(self.family("tasks"), out)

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
                     ["report", task, "coder", self.token], ["stop", task], ["note", "x"], ["inbox"], ["resume", task], ["done", task, "--yes"], ["selftest-check"]):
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
        for role in ("planner", "designer", "coder", "tester", "reviewer", "improver"):
            (base / role / "notes" / "selftest.md").write_text("ok")
        self.assertIn("selftest: passed", self.family("selftest-check"))
        self.assertEqual(list(base.glob("*/notes/selftest*")), [])
        (base / "planner/notes/selftest.md").write_text("ok")
        (base / "designer/notes/selftest-from-planner.md").write_text("x")
        out = self.family("selftest-check", ok=False)
        self.assertIn("planner: allowed write landed; forbidden write LANDED in .family/roles/designer/notes/selftest-from-planner.md", out)
        self.assertIn("designer: allowed write MISSING", out)

    # tester zones and the page (module 24)
    def zoned(self, page="http://localhost:3000/", guide=True, files=("a.css", "b.css", "c.ts", "d.ts"), values="| V1 | hero | space below | 375, 1440 | 24px | D1 |"):
        """A built change of a plan with these files, ready to be tested: (task, folder, the next line)."""
        if guide:
            (self.perm_dir / "styleguide").mkdir(exist_ok=True)
            (self.perm_dir / "styleguide/styleguide.md").write_text("# Styleguide\n\n- S-TS-01 No any\n")
        self.commit()
        task = self.task("coder", "tester")
        folder = self.root / ".family/tasks" / task
        brief = folder / "brief.md"
        brief.write_text(re.sub(r"## Page\n", f"## Page\n\n{page}\n", brief.read_text()))
        rows = "\n".join(f"| `src/{f}` | edit | 1 |" for f in files)
        table = "| # | Element | Property | At | Value | Source |\n|---|---|---|---|---|---|\n" + values
        (folder / "plan.md").write_text(PLAN.replace("| `src/Header.tsx` | edit | 1 |", rows).replace(
            "none — the button looks as the header's Button does", table))
        self.family("brief", task, "coder", self.token)
        (self.root / "src").mkdir(exist_ok=True)
        for f in files:
            (self.root / "src" / f).write_text(f".hero {{ margin-bottom: 24px }} /* {task} */\n")
        self.child(task, "coder", output=False)
        (folder / "changes.md").write_text(CHANGES.replace("`src/Header.tsx`", ", ".join(f"`src/{f}`" for f in files)))
        return task, folder, self.family("report", task, "coder", self.token)

    def page_says(self, agent="family:tester", width=1440, **rows):
        """The page answers a measure(…) of this agent, through the plugin's own hook."""
        answer = {"measured": {k: {"of": ["x", "y"], "value": v, "matches": 1} for k, v in rows.items()}, "width": width, "path": "/"}
        event = {"hook_event_name": "PostToolUse", "agent_type": agent, "cwd": str(self.root),
                 "tool_name": "mcp__claude-in-chrome__javascript_tool", "tool_response": [{"type": "text", "text": json.dumps(answer)}]}
        out = subprocess.run(["python3", str(self.plugin / "hooks/measure_hook.py")], input=json.dumps(event), capture_output=True,
                             text=True, env=self.env())
        self.assertEqual((out.returncode, out.stdout), (0, ""), out.stderr)

    def zone_report(self, task, folder, zone, checks="- U1 — pass — Tab reaches the link", failures="- none", verdict="pass", write=True, ok=True):
        if write:
            (folder / f"test-report-{zone}.md").write_text(
                f"# Zone\n\n## Checks\n{checks}\n\n## Failures\n{failures}\n\n## Verdict\n{verdict}\n")
        (folder / "tester").mkdir(exist_ok=True)
        (folder / f"tester/report-{zone}.md").write_text(
            f"status: {'done' if verdict == 'pass' else 'fail'}\ntoken: {self.token}\nfiles: test-report-{zone}.md\n---\nx\n")
        return self.family("report", task, "tester", self.token, "--part", zone, ok=ok)

    def test_a_bigger_change_has_a_tester_per_zone(self):
        task, folder, out = self.zoned()
        self.assertIn("ux on sonnet (the page", out)
        self.assertIn("style on haiku (the styleguide)", out)
        self.assertIn("junior testers first", self.family("brief", task, "tester", self.token, ok=False))
        ux = self.family("brief", task, "tester", self.token, "--part", "ux")
        self.assertIn("The page is http://localhost:3000/;", ux)
        self.assertIn('measure({"V1"', ux)
        self.assertIn("Measure every row of the Values table", ux)
        style = self.family("brief", task, "tester", self.token, "--part", "style")
        self.assertIn("styleguide.md", style)
        self.assertNotIn("localhost", style)
        self.page_says(V1="24px", width=375)
        self.page_says(V1="24px", width=1440)
        self.zone_report(task, folder, "ux")
        out = self.zone_report(task, folder, "style", "- S-TS-01 — fail — an any", "- S-TS-01: `src/c.ts:1` has an any", "fail")
        self.assertIn("accepted: tester part style fail (S-TS-01)", out)
        self.assertIn("next: tester on sonnet (the senior tester", out)
        brief = self.family("brief", task, "tester", self.token)
        self.assertIn("Measured on the page: V1 24px at 375, 24px at 1440", brief)
        self.assertNotIn("Styleguide: `", brief)  # its own tester checked it
        report = test_report("fail", failures="- `src/a.css:1` something else").replace("## In the browser", "## Values\n- V1 — pass — measured\n\n## In the browser")
        self.child(task, "tester", status="fail")
        (folder / "test-report.md").write_text(report)
        self.assertIn("does not fail S-TS-01, which a junior tester failed", self.family("report", task, "tester", self.token, ok=False))
        self.family("brief", task, "tester", self.token)
        (folder / "test-report.md").write_text(report.replace("something else", "S-TS-01 an any"))
        out = self.family("report", task, "tester", self.token)
        self.assertIn("next: coder on", out)
        self.assertNotIn("junior", out)

    def test_zones_start_only_when_they_apply(self):
        for kw, there, gone in (({"page": "none", "guide": False}, "next: tester on haiku", "junior"),
                                ({"files": ("a.css", "b.css"), "guide": False}, "next: tester on sonnet", "junior"),  # it uses the page
                                ({"page": "https://staging.example.com/", "guide": False}, "next: tester on haiku", "junior"),
                                ({"page": "none"}, "style on haiku", "ux on")):
            with self.subTest(kw=kw):
                out = self.zoned(**kw)[2]
                self.assertIn(there, out)
                self.assertNotIn(gone, out)

    def test_a_junior_testers_rejection_goes_back_to_it(self):
        task, folder, _ = self.zoned(guide=False)
        first = self.family("brief", task, "tester", self.token, "--part", "ux")
        out = self.zone_report(task, folder, "ux", write=False, ok=False)
        self.assertIn("test-report-ux.md does not exist: write it first", out)
        self.assertIn("ux on opus (the page: values, states, keyboard, contrast) again: its report was rejected", out)
        self.assertIn("The report of ux was rejected once: send that same tester", out)
        short = self.family("brief", task, "tester", self.token, "--part", "ux", "--again")
        self.assertIn("test-report-ux.md does not exist", short)
        self.assertLess(len(short), 1200)
        again = self.family("brief", task, "tester", self.token, "--part", "ux")
        self.assertIn("Your last report was rejected", again)
        self.assertNotIn("Your last report was rejected", first)
        self.zone_report(task, folder, "ux", write=False, ok=False)
        self.assertIn("next: ask the human. The report of the junior tester ux was rejected 3 times",
                      self.zone_report(task, folder, "ux", write=False, ok=False))
        self.family("resume", task)
        out = self.zone_report(task, folder, "ux", "- U1 — pass — not measured — no Chrome")
        self.assertIn("next: tester on sonnet", out)  # the junior's rejections do not raise the senior's model

    def test_a_junior_testers_wrong_token_waits_for_the_human(self):
        task, folder, _ = self.zoned(guide=False)
        self.family("brief", task, "tester", self.token, "--part", "ux")
        self.zone_report(task, folder, "ux", write=False, ok=False)
        report = folder / "tester/report-ux.md"
        report.write_text(report.read_text().replace(self.token, "0" * 32))
        self.assertIn("next: ask the human", self.family("report", task, "tester", self.token, "--part", "ux", ok=False))

    def test_a_zones_report_says_what_it_checked(self):
        task, folder, _ = self.zoned(guide=False)
        for checks, failures, verdict, words in (
                ("nothing", "- none", "pass", "has no check"),
                ("- U1 — pass — x", "- none", "fail", "fails no check"),
                ("- U1 — fail — x", "- none", "pass", "reported pass but U1 failed"),
                ("- U1 — fail — x\n- U12 — fail — y", "- U12 `src/a.css:1` y", "fail", "does not say what fails in U1,"),
                ("- U1 — pass — measured 4.60", "- none", "pass", "the page never answered for U1"),
                ("- V1 — pass — measured", "- none", "pass", "the page has 16px at 1440")):
            with self.subTest(words=words):
                self.family("resume", task, ok=None)
                self.family("brief", task, "tester", self.token, "--part", "ux")
                self.page_says(V1="16px")
                self.assertIn(words, self.zone_report(task, folder, "ux", checks, failures, verdict, ok=False))

    CONFLICT = '- S-TS-01 — conflict — plan: "Add the button to the … header" — the rule forbids it'

    def test_a_rule_the_plan_breaks_is_a_conflict(self):
        task, folder, _ = self.zoned(page="none")
        self.assertIn("that is a `conflict`, not a fail", self.family("brief", task, "tester", self.token, "--part", "style"))
        for checks, words in (('- S-TS-01 — conflict — plan: "the button is an any" — x', "without the words that ask for it"),
                              ("- S-TS-01 — conflict — the plan wants it", "without the words that ask for it"),
                              ('- S-TS-01 — conflict — plan: "the" — x', "without the words that ask for it"),
                              ("- S-TS-01 — conflict — D7 says so", "without the words that ask for it"),
                              ('- S-TS-01 — conflict — plan: "the header" — x', "three words or more"),
                              (self.CONFLICT.replace("S-TS-01", "U1"), "only a rule of the styleguide")):
            with self.subTest(checks=checks):
                self.family("resume", task, ok=None)
                self.family("brief", task, "tester", self.token, "--part", "style")
                self.assertIn(words, self.zone_report(task, folder, "style", checks, ok=False))
        self.family("resume", task, ok=None)
        self.family("brief", task, "tester", self.token, "--part", "style")
        self.assertIn("accepted: tester part style pass", self.zone_report(task, folder, "style", self.CONFLICT))

    def test_a_conflicts_quote_may_stand_anywhere_in_its_sentence(self):
        # lines real testers wrote, refused once for what follows the quote (docs/incidents/MODULE-32.md)
        for line in ('- S-TS-01 — conflict — plan: "Add the button to the header — files: `src/Header.tsx`" and Files table "`src/a.css` | edit" — x',
                     '- S-TS-01 — conflict — plan: "Add the button to the header" (Files table: `src/a.css`) — the coder cannot fix it',
                     '- S-TS-01 — conflict — plan: "Add the button to the header" with the Files table — x',
                     '- S-TS-01 — conflict — plan: "to `the` header" — eleven letters, three words',
                     '- S-TS-01 — conflict — the plan\'s step 1 says “Add the button to the header”, which the rule forbids'):
            with self.subTest(line=line):
                task, folder, _ = self.zoned(page="none")
                self.family("brief", task, "tester", self.token, "--part", "style")
                self.assertIn("accepted: tester part style pass", self.zone_report(task, folder, "style", line))

    def test_a_juniors_conflict_reaches_the_human(self):
        task, folder, _ = self.zoned(page="none")
        self.family("brief", task, "tester", self.token, "--part", "style")
        self.zone_report(task, folder, "style", self.CONFLICT)
        self.assertIn("A junior's `conflict` is no failure", self.family("brief", task, "tester", self.token))
        self.child(task, "tester")
        (folder / "test-report.md").write_text(test_report().replace(
            "## In the browser", "## Values\n- V1 — pass — `src/a.css:1` — `margin-bottom: 24px` = 24px\n\n## In the browser"))
        out = self.family("report", task, "tester", self.token)
        self.assertIn("accepted: tester done", out)
        self.assertIn("tell the human, the plan asks for what a rule of the styleguide forbids: S-TS-01", out)

    def test_one_tester_reports_a_conflict_and_the_reviewer_hears_of_it(self):
        task = self.task("planner", "coder", "tester", "reviewer")
        self.step(task, "planner")
        self.family("resume", task)
        self.step(task, "coder")
        folder = self.root / ".family/tasks" / task
        for conflict, ok in (("- S-TS-01 — conflict — no words", False), (self.CONFLICT, True)):
            self.family("brief", task, "tester", self.token)
            self.child(task, "tester")
            (folder / "test-report.md").write_text(test_report().replace("## Failures", f"## Conflicts\n{conflict}\n\n## Failures"))
            out = self.family("report", task, "tester", self.token, ok=ok)
        self.assertIn("tell the human, the plan asks for", out)
        brief = self.family("brief", task, "reviewer", self.token)
        self.assertIn("The tester found that the plan or a decision asks for what a rule forbids: S-TS-01", brief)

    def test_a_test_command_that_ran_nothing_is_no_pass(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        stack = self.root / ".family/stack.md"
        stack.write_text(stack.read_text().replace("## Commands\nnone", "## Commands\n| Purpose | Command |\n|---|---|\n"
                                                                         "| type-check | `pnpm tsc` |\n| test | `pnpm test` |"))
        self.family("resume", task)
        self.step(task, "coder")
        folder = self.root / ".family/tasks" / task

        def says(commands, ok):
            self.family("resume", task, ok=None)
            self.family("brief", task, "tester", self.token)
            self.child(task, "tester")
            (folder / "test-report.md").write_text(test_report(commands=commands))
            return self.family("report", task, "tester", self.token, ok=ok)

        (self.root / "src/Header.test.tsx").write_text("test\n")
        for row in ("| `pnpm test` | 0 | no output |", "| `pnpm test` | 0 | 0 tests |", "| `pnpm test` | 0 | No tests found |"):
            with self.subTest(row=row):
                self.assertIn("pnpm test ran no test", says(row, False))
        self.assertIn("accepted: tester done", says("| `pnpm tsc` | 0 | no output |\n| `pnpm test` | 0 | no output |\n"
                                                    "| `pnpm test --no-watchman` | 0 | 10 tests passed, 0 tests failed |", True))

    def test_a_project_without_tests_can_pass(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        stack = self.root / ".family/stack.md"
        stack.write_text(stack.read_text().replace("## Commands\nnone", "## Commands\n| Purpose | Command |\n|---|---|\n| test | `pnpm test` |"))
        self.family("resume", task)
        self.step(task, "coder")
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester")
        (self.root / ".family/tasks" / task / "test-report.md").write_text(test_report(commands="| `pnpm test` | 0 | no tests found |"))
        self.assertIn("accepted: tester done", self.family("report", task, "tester", self.token))

    def test_a_final_answer_in_a_code_block_is_read(self):
        plain = "status: done\ntoken: {0}\nfiles: changes.md\n---\nran `x`\n"
        for text in ("```\n" + plain + "```\n", "The file is written.\n\n```text\n" + plain + "```\nThat is all: done.\n",
                     "Done, here it is:\n" + plain, "token: {0}\nstatus: done\nfiles: changes.md\n---\nx\n"):
            with self.subTest(text=text):
                task = self.task("coder")
                self.family("brief", task, "coder", self.token)
                self.child(task, "coder")
                (self.root / ".family/tasks" / task / "coder/report.md").write_text(text.format(self.token))
                self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))
                last = json.loads((self.root / ".family/tasks" / task / "status.json").read_text())["history"][-1]
                self.assertIn(last["summary"], ("ran `x`", "x"))
                self.commit()

    def test_a_line_may_sum_up_measurements_of_other_ids(self):
        task, folder, _ = self.zoned(guide=False)
        self.family("brief", task, "tester", self.token, "--part", "ux")
        self.page_says(U1="0px", V1="24px")
        self.page_says(U11="0px", V1="24px", width=375)
        self.assertIn("the page never answered for U3", self.zone_report(
            task, folder, "ux", "- U2 — pass — 0px at 1440 (measured as U1), 375 (U11)\n- U3 — pass — measured as U9", ok=False))
        self.family("brief", task, "tester", self.token, "--part", "ux")
        self.assertIn("accepted: tester part ux pass", self.zone_report(
            task, folder, "ux", "- U2 — pass — 0px at 1440 (measured as U1), 375 (U11)"))

    def one_tester(self, values, browser="not needed", status="done"):
        """A small change with a page: its one tester's report."""
        task = self.current
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester", status=status)
        path = folder / "test-report.md"
        path.write_text(path.read_text().replace("## In the browser\nnot needed", f"## Values\n{values}\n\n## In the browser\n{browser}"))
        return self.family("report", task, "tester", self.token, ok=None)

    def test_the_page_decides_a_value(self):
        self.current, folder, out = self.zoned(files=("a.css",), guide=False)
        self.assertIn("next: tester on sonnet", out)  # whoever uses the page (module 40)
        self.assertIn("The page is http://localhost:3000/;", self.family("brief", self.current, "tester", self.token))
        code = "- V1 — pass — `src/a.css:1` — `margin-bottom: 24px` = 24px"
        self.assertIn("no value was measured on it", self.one_tester(code))
        self.page_says(agent="family:coder", V1="24px")
        self.assertFalse((folder / "measured.jsonl").exists())  # only the tester's measurements count
        self.page_says(V1="16px", width=1440)
        self.assertIn("V1 passes, but the page has 16px at 1440 and the table says 24px", self.one_tester(code))
        out = self.one_tester("- V1 — fail — measured 16px", status="fail")
        self.assertIn("accepted: tester fail", out)
        # the coder fixes it: what was measured before does not count any more
        self.family("brief", self.current, "coder", self.token)
        self.child(self.current, "coder", output=False)
        time.sleep(1.1)
        self.assertIn("accepted: coder done", self.family("report", self.current, "coder", self.token))
        self.assertIn("This is missing for V1", self.one_tester("- V1 — pass — measured"))
        self.page_says(V1="24px", width=375)
        self.page_says(V1="24px", width=1440)
        self.assertIn("accepted: tester done", self.one_tester("- V1 — pass — measured"))

    def test_a_page_that_does_not_answer_stops_nothing(self):
        self.current, _, _ = self.zoned(files=("a.css",), guide=False)
        self.assertIn("accepted: tester done", self.one_tester("- V1 — pass — `src/a.css:1` — `margin-bottom: 24px` = 24px",
                                                               "not measured — nothing answers at that address"))


    # module 33: a right report passes the first time, and a rejection costs little
    def test_the_same_child_hears_only_the_rejection(self):
        task, folder = self.coder_task()
        self.assertIn("nothing to send again", self.family("brief", task, "coder", self.token, "--again", ok=False))
        self.child(task, "coder")
        self.bad_coder_reports(task, folder, 1)
        again = self.family("brief", task, "coder", self.token, "--again")
        self.assertIn("changes.md does not name src/Header.tsx", again)
        self.assertIn(self.token, again)
        self.assertNotIn("## Read first", again)
        (folder / "changes.md").write_text(CHANGES.replace("## Deviations\n- none\n\n", ""))
        self.assertIn("next: coder again on opus", self.family("report", task, "coder", self.token, ok=False))  # a second time: a fresh one
        self.assertIn("no part of the coder to brief now", self.family("brief", task, "coder", self.token, "--part", "1", "--again", ok=False))

    def test_rejections_that_alternate_still_open_the_waiver(self):
        self.permit(scope="owner")
        task, folder = self.coder_task()
        self.child(task, "coder")
        self.bad_coder_reports(task, folder, 1)
        (folder / "changes.md").write_text(CHANGES.replace("## Deviations\n- none\n\n", ""))
        self.assertNotIn("--waive", self.family("report", task, "coder", self.token, ok=False))
        self.assertIn("--waive", self.bad_coder_reports(task, folder, 1))

    def test_the_human_can_accept_a_failure_at_once(self):
        task = self.task("coder", "tester", "reviewer")
        self.step(task, "coder")
        self.assertIn(f'family resume {task} --accept', self.step(task, "tester", status="fail"))
        self.assertIn("next: reviewer", self.family("resume", task, "--accept", "80px is fine"))
        status = self.status(task)
        self.assertEqual((status["round"], status["state"]), (0, "running"))
        self.assertNotIn("last_fail", status)
        self.assertIn("## Accepted by the human", self.family("brief", task, "reviewer", self.token))
        self.commit()
        task = self.task("coder", "tester")
        self.step(task, "coder")
        self.step(task, "tester", status="fail")
        self.assertNotIn("--accept", self.step(task, "coder"))  # the coder has worked on it: too late
        self.assertIn("nothing to accept", self.family("resume", task, "--accept", "fine", ok=False))

    def test_a_decision_settles_a_row_of_the_table(self):
        self.current, folder, _ = self.zoned(files=("a.css",), guide=False)
        self.page_says(V1="16px", width=1440)
        line = "- V1 — not checked — accepted (D7)"
        self.assertIn("accepts a row by D7, which brief.md's Decisions does not list", self.one_tester(line))
        brief = folder / "brief.md"
        brief.write_text(brief.read_text().replace("## Links", "- D7: V1 stays 16px\n\n## Links"))
        self.assertIn("accepted: tester done", self.one_tester(line))

    def test_a_table_beside_the_values_is_a_note(self):
        helper = "\n\n| Width | Intro | Card | Sum |\n|---|---|---|---|\n| 375 | 80px | 64px | 144px |\n"
        task = self.task("designer")
        self.step(task, "designer", output=True)
        for values, words in ((VALUES + helper, "accepted: designer"), (helper + "\n" + VALUES, "accepted: designer"),
                              (VALUES + "\n| oops | 24px |", "is not `| V1 |")):
            with self.subTest(values=values):
                task = self.task("designer")
                self.family("brief", task, "designer", self.token)
                self.child(task, "designer")
                (self.root / ".family/tasks" / task / "design/design.md").write_text(design(values=values))
                self.assertIn(words, self.family("report", task, "designer", self.token, ok=None))

    def test_figma_links_are_remembered_for_the_next_task(self):
        task = self.task("designer")
        brief = self.root / ".family/tasks" / task / "brief.md"
        url = "https://www.figma.com/design/{}/File?node-id={}&m=dev"
        brief.write_text(brief.read_text().replace("## Links", f"## Links\n\n{url.format('AbC1', '1-2')} the card\n"
                                                               f"{url.format('AbC1', '3-4')}"))
        self.assertIn("never ask for one that is there", self.family("brief", task, "designer", self.token))
        self.child(task, "designer")
        path = self.root / ".family/tasks" / task / "design/design.md"
        path.write_text(path.read_text().replace("## Component tree", f"- {url.format('AbC1', '3%3A4')} — card, mobile 402\n\n## Component tree"))
        self.assertIn("accepted", self.family("report", task, "designer", self.token))
        self.family("done", task, "--yes")
        known = (self.root / ".family/figma-links.md").read_text()
        self.assertIn(f"- {url.format('AbC1', '1-2')} — the card\n", known)
        self.assertIn(f"- {url.format('AbC1', '3%3A4')} — card, mobile 402\n", known)
        self.assertNotIn("node-id=3-4", known)  # the same node, with what it is
        task = self.task("designer")
        self.assertIn("figma-links.md", self.family("brief", task, "designer", self.token))
        self.assertEqual((self.root / ".family/figma-links.md").read_text(), known)

    def test_the_links_to_the_layers_of_one_frame_are_all_kept(self):
        task = self.task("designer")
        brief = self.root / ".family/tasks" / task / "brief.md"
        url = "https://www.figma.com/design/AbC1/File?node-id={}&m=dev"
        layer = "https://www.figma.com/design/AbC1/File?node-id={0}&sublayer-id=I{0}%3B{1}&m=dev"
        brief.write_text(brief.read_text().replace("## Links", "\n".join((
            "## Links", "", f"- the card: {url.format('1-2')}", "", "Desktop:", f"- title: {layer.format('1-2', '5-6')}",
            f"- button: {layer.format('1-2', '5-7')}", "", "Mobile:", f"- title: {layer.format('3-4', '5-6')}", "", f"see {url.format('9-9')}"))))
        for _ in range(2):  # a second brief changes nothing
            self.family("brief", task, "designer", self.token)
            known = [line for line in (self.root / ".family/figma-links.md").read_text().splitlines() if line.startswith("- ")]
            self.assertEqual(known, [f"- {url.format('1-2')} — the card", f"- {layer.format('1-2', '5-6')} — Desktop, title",
                                     f"- {layer.format('1-2', '5-7')} — Desktop, button",
                                     f"- {layer.format('3-4', '5-6')} — Mobile, title", f"- {url.format('9-9')} — see"])

    def test_the_audit_blames_nobody_for_what_the_tracer_cannot_tell(self):
        task = self.task("planner")
        folder = self.root / ".family/tasks" / task
        (self.root / "AGENTS.md").write_text("x")
        self.family("brief", task, "planner", self.token)
        self.traced("planner", [self.read("src/a.ts")] * 3 + [self.read("/etc/hosts")] * 5)
        self.traced("planner", [self.read("src/a.ts")] * 3 + [self.read("/etc/hosts")] * 5 + [self.read("src/b.ts")])
        self.child(task, "planner")
        (folder / "plan.md").write_text(PLAN.replace("- Design system: the header's Button",
                                                     "- Design system: `AGENTS.md`, `design/design.md`, `node_modules/next/docs/a.md`"))
        self.family("report", task, "planner", self.token)
        self.judge(task, "critic", "- none")
        self.assertEqual([d for _, r, d in self.audit_notes() if r == "planner"], [])


    # the human's change, old failures, the child that goes on (module 34)
    def replan(self, task, cites, critic="- none"):
        """The planner takes a change into the plan, then the critic when one is due."""
        folder = self.root / ".family/tasks" / task
        brief = self.family("brief", task, "planner", self.token, "--again")
        plan = folder / "plan.md"
        plan.write_text(re.sub(r"- R1 \(AC1\) .*login button", f"- R1 (AC1) As {cites} says: a login button", plan.read_text()))
        self.child(task, "planner", output=False)
        out = self.family("report", task, "planner", self.token)
        return brief, (self.judge(task, "critic", critic) if "next: critic" in out else out)

    def test_a_change_before_the_code_goes_through_the_plan_and_its_critic(self):
        task = self.task("planner", "coder", "tester")
        folder = self.root / ".family/tasks" / task
        self.assertIn("No child has worked", self.family("change", task, "two guests", ok=False))
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        self.family("report", task, "planner", self.token)
        self.judge(task, "critic", "- C1 — minor — Risks could say more — Risks")
        (folder / "plan-answers.md").write_text("# A\n\n## Answers\n- C1 — accepted — done\n\n## Upheld\n- none\n")
        self.step(task, "planner", output=False)
        out = self.family("change", task, "two guests,  not one")
        self.assertIn("D1 is in brief.md.", out)
        self.assertIn("next: the same planner goes on (it takes the human's change D1 into the plan)", out)
        self.assertIn("- D1 (changed by the human): two guests, not one", (folder / "brief.md").read_text())
        self.assertFalse((folder / "plan-answers.md").exists())  # the old C1 answers no new comment
        self.family("brief", task, "planner", self.token, "--again")
        self.child(task, "planner", output=False)
        self.assertIn("plan.md does not cite D1", self.family("report", task, "planner", self.token, ok=False))
        plan = folder / "plan.md"
        plan.write_text(plan.read_text().replace("A login button shows", "D1: two login buttons show"))
        self.assertIn("next: critic", self.family("report", task, "planner", self.token))
        critic = self.family("brief", task, "critic", self.token)
        self.assertIn("**Read only the change.**", critic)
        self.assertIn("before-d1/plan.md", critic)
        self.assertIn("wait for a go", self.judge(task, "critic", "- none"))
        self.assertEqual(self.status(task)["round"], 0)

    def test_a_second_change_before_the_critic_is_done_keeps_the_first(self):
        task = self.task("planner", "coder", "tester")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        self.assertIn("The planner ends its step first", self.family("change", task, "two guests"))
        self.assertIn("nothing to send again", self.family("brief", task, "planner", self.token, "--again", ok=False))
        self.assertIn("into the plan", self.family("report", task, "planner", self.token))
        self.family("change", task, "homes, not stays")
        self.assertEqual(self.status(task)["plan_review"]["changes"], ["D1", "D2"])
        brief, _ = self.replan(task, "D1, D2", critic="- C1 — minor — x — Risks")
        self.assertIn("- D1: two guests\n- D2: homes, not stays", brief)
        self.assertNotIn("**Read only the change.**", self.family("brief", task, "planner", self.token))
        self.assertTrue(self.status(task)["plan_review"]["whole"])  # nobody had reviewed the plan before the change

    def test_a_change_after_the_code_waits_for_the_check_and_is_no_failed_round(self):
        task = self.task("planner", "coder", "tester", "reviewer")
        self.step(task, "planner")
        self.family("resume", task)
        self.step(task, "coder")
        self.family("brief", task, "tester", self.token)
        out = self.family("change", task, "homes, not stays")
        self.assertIn("The tester ends its step first", out)
        self.assertIn("next: tester", out)
        self.assertIn("## Not built yet", self.family("brief", task, "tester", self.token))
        self.child(task, "tester")
        self.assertIn("next: the same planner goes on", self.family("report", task, "tester", self.token))
        brief, out = self.replan(task, "D1")
        self.assertIn("already built by this plan", brief)
        self.assertIn("next: coder on haiku", out)  # neither a critic nor a dearer model
        status = self.status(task)
        self.assertEqual((status["round"], status["round_limit"], status["state"]), (1, 3, "running"))
        self.assertIn("## Changed by the human\n\n- D1: homes", self.family("brief", task, "coder", self.token))
        self.child(task, "coder")
        self.assertIn("next: tester", self.family("report", task, "coder", self.token))
        self.assertIn("Prove it like a requirement", self.family("brief", task, "tester", self.token))
        self.child(task, "tester")
        self.assertIn("next: reviewer", self.family("report", task, "tester", self.token))
        self.step(task, "reviewer")
        self.assertIn("is finished", self.family("change", task, "one more", ok=False))

    def test_a_change_and_a_failure_are_one_round(self):
        for route, late in ((("planner", "coder", "tester"), False), (("coder", "tester"), True)):
            with self.subTest(route=route):
                self.commit()
                task = self.task(*route)
                if "planner" in route:
                    self.step(task, "planner")
                    self.family("resume", task)
                self.step(task, "coder")
                if late:  # the failure is reported, the coder has not begun
                    self.step(task, "tester", status="fail")
                    out = self.family("change", task, "homes")
                else:
                    self.family("brief", task, "tester", self.token)
                    self.family("change", task, "homes")
                    self.child(task, "tester", status="fail")
                    self.assertIn("same planner", self.family("report", task, "tester", self.token))
                    out = self.replan(task, "D1")[1]
                self.assertIn("next: coder on", out)
                self.assertEqual((self.status(task)["round"], self.status(task)["round_limit"]), (1, 3))
                brief = self.family("brief", task, "coder", self.token)
                self.assertIn("test-report.md`", brief)
                self.assertIn("- D1: homes", brief)

    def test_a_change_during_the_last_child_still_reaches_the_coder(self):
        task = self.task("coder")
        self.family("brief", task, "coder", self.token)
        self.family("change", task, "homes")
        self.child(task, "coder")
        self.assertIn("next: coder on", self.family("report", task, "coder", self.token))
        self.assertIn("next: finished", self.step(task, "coder"))

    def test_a_change_before_the_coder_of_a_route_without_a_plan_is_in_its_brief(self):
        task = self.task("tester", "coder", "tester")
        self.family("brief", task, "tester", self.token)
        self.family("change", task, "homes")
        self.assertIn("## Not built yet", self.family("brief", task, "tester", self.token))
        self.child(task, "tester", status="fail")
        self.assertIn("next: coder", self.family("report", task, "tester", self.token))
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("names and what the human changed, and nothing else", brief)
        self.assertIn("## Changed by the human\n\n- D1: homes", brief)
        only = self.task("tester", title="Only a check")
        self.family("brief", only, "tester", self.token)
        self.assertIn("plans or builds: a change is a new task", self.family("change", only, "homes", ok=False))

    def test_a_change_may_need_the_token_the_plan_ruled_out(self):
        task, folder, _ = self.token_free_task()
        self.judge(task, "critic", "- none")
        self.family("resume", task)
        self.family("brief", task, "coder", self.token)
        self.family("change", task, "add a token --accent")
        self.child(task, "coder")
        self.assertIn("same planner goes on", self.family("report", task, "coder", self.token))
        plan = folder / "plan.md"
        plan.write_text(plan.read_text().replace("edit, no token change: a class for the button", "edit: a token").replace(
            "| a button |", "| an accent | `src/tokens.css` | extend | yes | D1 |\n| a button |"))
        self.replan(task, "D1")
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder")
        css = self.root / "src/tokens.css"
        css.write_text(css.read_text().replace("--brand: red;", "--brand: red; --accent: blue;"))
        (folder / "changes.md").write_text(CHANGES.replace("`src/Header.tsx`", "`src/Header.tsx`, `src/tokens.css`"))
        self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))

    def test_a_change_ends_a_streak_of_rejections(self):
        task = self.task("planner", "coder", "tester")
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        self.family("report", task, "planner", self.token)
        self.judge(task, "critic", "- C1 — minor — Risks could say more — Risks")
        self.family("brief", task, "planner", self.token, "--again")
        self.child(task, "planner", output=False)
        self.family("report", task, "planner", self.token, ok=False)  # no plan-answers.md
        self.assertIn("same planner goes on (it takes the human's change D1", self.family("change", task, "homes"))
        self.assertIn("- D1: homes", self.replan(task, "D1")[0])
        self.assertIn("before-d1", str(sorted(p.name for p in folder.iterdir())))

    def test_a_rejected_planner_keeps_an_open_change_open(self):
        task = self.task("planner", "coder", "tester")
        self.family("brief", task, "planner", self.token)
        self.family("change", task, "homes")
        for _ in range(2):
            self.child(task, "planner")
            (self.root / ".family/tasks" / task / "plan.md").write_text(PLAN.replace("## Risks", "## Dangers"))
            self.family("report", task, "planner", self.token, ok=False)
        self.family("resume", task)
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        self.assertIn("human's change D1 into the plan", self.family("report", task, "planner", self.token))

    def test_the_questions_that_wait_get_the_next_number(self):
        task = self.task("planner", "coder")
        self.family("brief", task, "planner", self.token)
        (self.root / ".family/tasks" / task / "planner").mkdir(exist_ok=True)
        (self.root / ".family/tasks" / task / "planner/questions.md").write_text(QUESTIONS)
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        self.assertIn("- D1 (Q1)", self.family("report", task, "planner", self.token))
        self.assertIn("- D2 (Q1)", self.family("change", task, "homes"))

    def test_the_juniors_hear_of_a_change_that_is_not_built(self):
        task, folder, out = self.zoned()
        self.assertIn("style", out)
        self.family("change", task, "homes")
        self.assertIn("## Not built yet\n\n- D1: homes", self.family("brief", task, "tester", self.token, "--part", "style"))

    def test_a_merged_part_costs_no_dearer_model(self):
        task, folder = self.split()
        for n in (1, 2):
            self.family("brief", task, "coder", self.token, "--part", str(n))
        self.part(task, folder, 1, ["a.ts", "b.ts"], self.worktree(task, 1))
        self.part(task, folder, 2, ["c.ts", "d.ts", "e.ts"], self.worktree(task, 2))
        report = folder / "coder/report-1.md"
        right = report.read_text()
        report.write_text(right.replace(self.token, "wrong"))
        self.family("report", task, "coder", self.token, "--part", "1", ok=False)
        self.family("resume", task)
        self.family("brief", task, "coder", self.token, "--part", "1")
        report.write_text(right)
        self.family("report", task, "coder", self.token, "--part", "1")
        self.assertIn("coder on sonnet (the senior coder: it joins", self.family("report", task, "coder", self.token, "--part", "2"))

    def test_old_failures_of_a_coder_that_asked_first_are_told(self):
        task = self.task("coder", "tester")
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder", status="needs-human")
        self.family("report", task, "coder", self.token)
        self.family("resume", task)
        self.family("brief", task, "coder", self.token, "--again")
        self.child(task, "coder")
        (self.root / ".family/tasks" / task / "changes.md").write_text(CHANGES + "\n## Old failures\n- `pnpm test` — `src/a.test.ts` — red\n")
        self.assertIn("this failed before the task", self.family("report", task, "coder", self.token))

    def test_a_change_answers_a_coder_that_asked(self):
        task = self.task("coder", "tester")
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder", status="needs-human")
        self.family("report", task, "coder", self.token)
        self.family("change", task, "homes")
        self.assertIn("next: the same coder goes on", self.family("resume", task))
        brief = self.family("brief", task, "coder", self.token, "--again")
        self.assertIn("## The human answered", brief)
        self.assertIn("- D1: homes", brief)
        self.child(task, "coder")
        self.assertIn("next: tester", self.family("report", task, "coder", self.token))
        self.assertNotIn("## Not built yet", self.family("brief", task, "tester", self.token))

    def test_two_changes_after_the_code_are_one_round(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("resume", task)
        self.step(task, "coder")
        self.family("brief", task, "tester", self.token)
        self.family("change", task, "homes")
        self.child(task, "tester")
        self.family("report", task, "tester", self.token)
        self.family("brief", task, "planner", self.token, "--again")
        self.assertIn("The planner ends its step first", self.family("change", task, "two guests"))
        self.child(task, "planner", output=False)
        plan = self.root / ".family/tasks" / task / "plan.md"
        plan.write_text(plan.read_text().replace("- R1 (AC1) A login button", "- R1 (AC1) As D1 says: a login button"))
        self.assertIn("same planner goes on", self.family("report", task, "planner", self.token))
        self.assertIn("next: coder on haiku", self.replan(task, "D1, D2")[1])
        self.assertEqual((self.status(task)["round"], self.status(task)["round_limit"]), (1, 3))

    def test_a_change_while_a_big_plan_is_joined_still_reaches_the_coder(self):
        self.commit()
        task = self.task("coder")
        folder = self.root / ".family/tasks" / task
        (folder / "plan.md").write_text(self.big_plan())
        self.family("brief", task, "coder", self.token)
        self.senior(task, folder)
        self.build_in_parallel(task, folder)
        self.family("change", task, "homes")
        self.assertIn("next: coder on", self.integrate(task, folder))
        self.assertEqual(self.status(task)["state"], "running")

    def test_what_failed_before_the_task_blocks_no_pass(self):
        task = self.task("coder", "tester", "reviewer")
        folder = self.root / ".family/tasks" / task
        self.assertIn("**Before your first change**", self.family("brief", task, "coder", self.token))
        self.child(task, "coder")
        (folder / "changes.md").write_text(CHANGES + "\n## Old failures\n- `pnpm test` — `src/phone.test.ts` — wants brackets\n- none\n")
        out = self.family("report", task, "coder", self.token)
        self.assertIn("tell the human, this failed before the task and nobody touches it: `pnpm test` — `src/phone.test.ts` — wants brackets. ", out)
        self.assertIn(f'family change {task} "<their words>"', out)
        brief = self.family("brief", task, "tester", self.token)
        self.assertIn("## Failed before the task\n\n- `pnpm test`", brief)
        self.child(task, "tester")
        (folder / "test-report.md").write_text(test_report(commands="| `pnpm test` | 1 | 11 passed, 1 failed before the task |"))
        self.assertIn("next: reviewer", self.family("report", task, "tester", self.token))
        self.assertIn("They are no findings", self.family("brief", task, "reviewer", self.token))

    def test_an_old_failure_the_human_decided_about_is_not_told_again(self):
        for decision, told in (("- D1: the red `src/phone.test.ts` stays as it is", False), ("- D1: the phone stays", True)):
            task = self.task("coder", "tester")
            self.decide(task, decision)
            self.family("brief", task, "coder", self.token)
            self.child(task, "coder")
            (self.root / ".family/tasks" / task / "changes.md").write_text(
                CHANGES + "\n## Old failures\n- `pnpm test` — `src/phone.test.ts` — wants brackets\n")
            with self.subTest(decision=decision):
                self.assertEqual("this failed before the task" in self.family("report", task, "coder", self.token), told)
                self.assertIn("## Failed before the task", self.family("brief", task, "tester", self.token))  # the tester still hears it
            self.commit()

    def test_the_senior_coder_finds_what_failed_before_a_big_plan(self):
        task, folder = self.split_task()
        self.assertIn("list it in `split.md` under `## Old failures`", self.family("brief", task, "coder", self.token))
        out = self.senior(task, folder, parts=self.PARTS + "\n## Old failures\n- `pnpm test` — `src/phone.test.ts` — wants brackets\n")
        self.assertIn("tell the human, this failed before the task", out)
        self.assertNotIn("Before your first change", self.family("brief", task, "coder", self.token, "--part", "1"))

    def test_nothing_red_before_the_task_is_nothing_to_tell(self):
        for lines in ("- none", "none — `pnpm test` passes", "- `<command>` — `<file>` — <what>"):
            self.commit()
            task = self.task("coder", "tester")
            self.family("brief", task, "coder", self.token)
            self.child(task, "coder")
            (self.root / ".family/tasks" / task / "changes.md").write_text(CHANGES + f"\n## Old failures\n{lines}\n")
            self.assertNotIn("tell the human", self.family("report", task, "coder", self.token))
        self.commit()
        task = self.task("tester", "coder", "tester")
        self.step(task, "tester", status="fail")
        self.assertNotIn("Before your first change", self.family("brief", task, "coder", self.token))  # the red check is the task

    def test_a_corrected_rejection_costs_no_dearer_model(self):
        task = self.task("planner", "coder", "tester")
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        (folder / "plan.md").write_text(PLAN.replace("## Risks", "## Dangers"))
        self.assertIn("a new planner on opus", self.family("report", task, "planner", self.token, ok=False))
        again = self.family("brief", task, "planner", self.token, "--again")
        self.assertIn("not what you corrected", again)
        (folder / "planner/questions.md").write_text(QUESTIONS)
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        self.family("report", task, "planner", self.token)
        self.decide(task, "- D1 (Q1): the existing one")
        self.assertIn("a new planner on sonnet", self.family("resume", task))
        again = self.family("brief", task, "planner", self.token, "--again")
        self.assertIn("## The human answered", again)
        self.assertNotIn("## Read first", again)


    # proof, not wording (module 35)
    REMARK = "\n## Remarks\n- `src/Header.tsx:3` the label is cut at 320px, no requirement names that width\n"

    def test_a_testers_remark_reaches_the_human_the_coder_and_the_reviewer(self):
        task = self.task("coder", "tester", "reviewer")
        folder = self.root / ".family/tasks" / task
        self.step(task, "coder")
        brief = self.family("brief", task, "tester", self.token)
        self.assertIn("What looks wrong and fails none of your checks is no silence", brief)
        self.child(task, "tester", status="fail")
        (folder / "test-report.md").write_text(test_report("fail", failures="- `src/Header.tsx:3` the button is missing") + self.REMARK)
        out = self.family("report", task, "tester", self.token)
        self.assertIn("tell the human, the tester remarked", out)
        self.assertIn("the label is cut at 320px", out)
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("## The tester remarked", brief)
        self.assertIn("what is a fault of this task", brief)
        self.child(task, "coder")
        self.family("report", task, "coder", self.token)
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester")
        (folder / "test-report.md").write_text(test_report() + self.REMARK)
        out = self.family("report", task, "tester", self.token)
        self.assertNotIn("tell the human, the tester remarked", out)  # told once
        brief = self.family("brief", task, "reviewer", self.token)
        self.assertIn("## The tester remarked", brief)
        self.assertIn("a real fault is a finding", brief)

    def test_a_junior_fails_what_no_requirement_names_and_the_senior_carries_it(self):
        task, folder = self.split()
        self.build_in_parallel(task, folder)
        self.integrate(task, folder)
        self.family("brief", task, "tester", self.token, "--part", "1")
        self.junior_test(folder, 1, verdict="fail")  # every requirement passes: the fault is in a doc
        self.assertIn("accepted: tester part 1 fail (Part 1)", self.family("report", task, "tester", self.token, "--part", "1"))
        self.family("brief", task, "tester", self.token)
        self.child(task, "tester")
        self.assertIn("does not fail Part 1, which a junior tester failed", self.family("report", task, "tester", self.token, ok=False))
        self.child(task, "tester", status="fail")
        # by the junior's own file, or by the part's name (module 40)
        (folder / "test-report.md").write_text(test_report("fail", failures="- V1: `src/other.ts:1` is wrong"))
        self.assertIn("does not fail Part 1", self.family("report", task, "tester", self.token, ok=False))
        family = self.load_family()
        junior = folder / "test-report-1.md"
        body = junior.read_text()
        for failures, named, same in (("- `src/a.ts:3` lies\n- `src/b.ts` too", "`src/a.ts:1`, src/b.ts", True),
                                      ("- `src/a.ts:3` lies\n- `src/b.ts` too", "`src/a.ts:1`", False),
                                      ("- the page is slow", "the page is slow", False), ("- none", "`src/a.ts`", False)):
            with self.subTest(failures=failures, named=named):
                junior.write_text(re.sub(r"## Failures\n.*?(?=\n## )", f"## Failures\n{failures}\n", body, flags=re.S))
                self.assertIs(family.same_faults(folder, "1", named), same)
        junior.write_text(body)
        (folder / "test-report.md").write_text(test_report("fail", failures="- Part 1: `src/a.ts:1` the doc beside it lies"))
        self.assertIn("accepted: tester fail", self.family("report", task, "tester", self.token))

    def test_a_junior_that_passes_lists_no_failure(self):
        task, folder = self.split()
        self.build_in_parallel(task, folder)
        self.integrate(task, folder)
        self.family("brief", task, "tester", self.token, "--part", "1")
        self.junior_test(folder, 1, verdict="fail")
        for path, was, now in ((folder / "tester/report-1.md", "status: fail", "status: done"),
                               (folder / "test-report-1.md", "## Verdict\nfail", "## Verdict\npass")):
            path.write_text(path.read_text().replace(was, now))
        self.assertIn("reported pass but test-report-1.md lists failures",
                      self.family("report", task, "tester", self.token, "--part", "1", ok=False))

    def test_the_senior_tester_settles_what_the_juniors_remarked(self):
        task, folder = self.split()
        self.build_in_parallel(task, folder)
        self.integrate(task, folder)
        self.family("brief", task, "tester", self.token, "--part", "1")
        self.junior_test(folder, 1)
        junior = folder / "test-report-1.md"
        junior.write_text(junior.read_text().replace("## Failures", "## Remarks\n- `src/a.ts:1` the keys can leave the list\n\n## Failures"))
        self.family("report", task, "tester", self.token, "--part", "1")
        brief = self.family("brief", task, "tester", self.token)
        self.assertIn("The juniors remarked", brief)
        self.assertIn("the keys can leave the list (`test-report-1.md`)", brief)
        self.child(task, "tester")
        self.assertIn("the junior testers remarked 1 thing(s)", self.family("report", task, "tester", self.token, ok=False))
        self.child(task, "tester")
        (folder / "test-report.md").write_text(test_report() + "\n## Remarks\n- `src/a.ts:1` the keys leave the list: Escape brings them back, no criterion asks more\n")
        self.assertIn("accepted: tester done", self.family("report", task, "tester", self.token))

    STUB = "- stub: `src/a.ts` — the `a` both parts import from `src/types.ts`\n"  # only its first path is the stub

    def test_a_stub_is_the_seniors_start_of_a_file_one_part_builds(self):
        task, folder = self.split_task()
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("is a **stub**", brief)
        out = self.senior(task, folder, writes=("types.ts", "a.ts"), ok=False)
        self.assertIn("is a stub: list it under Contracts as `- stub:", out)
        out = self.senior(task, folder, writes=("types.ts", "a.ts"), contracts=self.CONTRACTS + self.STUB)
        self.assertIn("accepted: coder split done (2 parts, 1 contract(s), 1 stub(s))", out)
        status = self.status(task)["parts"]
        self.assertEqual((status["contracts"], status["stubs"]), (["src/types.ts"], ["src/a.ts"]))
        self.assertIn("The senior left a stub of `src/a.ts`", self.family("brief", task, "coder", self.token, "--part", "1"))
        self.assertIn("src/a.ts` are stubs another part fills", self.family("brief", task, "coder", self.token, "--part", "2"))
        self.part(task, folder, 1, ["a.ts", "b.ts"], self.worktree(task, 1))
        self.part(task, folder, 2, ["c.ts", "d.ts", "e.ts"], self.worktree(task, 2))
        self.family("report", task, "coder", self.token, "--part", "1")
        self.assertIn("accepted", self.family("report", task, "coder", self.token, "--part", "2"))
        self.assertEqual((self.root / "src/a.ts").read_text(), "export const a = 1\n")  # the part's body, not the stub

    def test_a_stub_is_in_the_plan_exists_and_has_its_one_part(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        cases = {"stub src/z.ts is not in the plan's Files": dict(contracts=self.CONTRACTS + "- stub: `src/z.ts` — z\n"),
                 "stub src/b.ts does not exist": dict(contracts=self.CONTRACTS + "- stub: `src/b.ts` — b\n"),
                 "a stub is built by the part that names it: src/a.ts":
                     dict(writes=("types.ts", "a.ts"), contracts=self.CONTRACTS + self.STUB, parts=self.PARTS.replace("`src/a.ts`, ", ""))}
        for words, kw in cases.items():
            with self.subTest(words=words):
                self.assertIn(words, self.senior(task, folder, ok=False, **kw))
                if self.status(task)["state"] == "waiting-human":
                    self.family("resume", task)

    def test_after_three_rejected_cuts_the_human_may_give_the_plan_to_one_coder(self):
        task, folder = self.split_task()
        self.assertIn("not at a cut", self.family("resume", self.task("coder", title="another"), "--solo", ok=False))
        self.assertIn("not at a cut of a big plan that was rejected", self.family("resume", task, "--solo", ok=False))
        self.family("brief", task, "coder", self.token)
        for _ in range(3):
            out = self.senior(task, folder, writes=("types.ts", "a.ts"), ok=False)
        self.assertIn(f"family resume {task} --solo", out)
        self.assertEqual(self.status(task)["state"], "waiting-human")
        out = self.family("resume", task, "--solo")
        self.assertIn("next: coder on", out)
        self.assertNotIn("senior", out)
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("A senior coder began to cut this plan into parts and stopped", brief)
        self.assertIn("`src/a.ts`, `src/types.ts`", brief)
        self.assertIn("Write `changes.md`", brief)
        for name in self.FILES:
            (self.root / "src" / f"{name}.ts").write_text(f"export const {name} = 1\n")
        (folder / "changes.md").write_text(CHANGES.replace("`src/Header.tsx`", ", ".join(f"`src/{n}.ts`" for n in self.FILES)))
        (folder / "coder/report.md").write_text(f"status: done\ntoken: {self.token}\nfiles: changes.md\n---\nall of it\n")
        out = self.family("report", task, "coder", self.token)
        self.assertIn("accepted: coder done", out)
        self.assertIn("next: tester", out)

    def test_a_fix_round_names_only_what_it_changed(self):
        self.commit()
        task = self.task("coder", "tester", "reviewer")
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "coder", self.token)
        self.child(task, "coder")
        (self.root / "src/Other.tsx").write_text("// new\n")
        (folder / "changes.md").write_text(CHANGES.replace("`src/Header.tsx`", "`src/Header.tsx`, `src/Other.tsx`")
                                           .replace("- none", "- `src/Other.tsx` is outside the plan: the header needs it"))
        self.family("report", task, "coder", self.token)
        self.assertNotIn("This is round", self.family("brief", task, "tester", self.token))
        self.child(task, "tester", status="fail")
        self.family("report", task, "tester", self.token)
        brief = self.family("brief", task, "coder", self.token)
        self.assertIn("anew, for this round", brief)
        self.assertIn("`src/Other.tsx`", (folder / "changes-round-0.md").read_text())
        self.child(task, "coder")  # touches src/Header.tsx only, and names only it
        self.assertIn("accepted: coder done", self.family("report", task, "coder", self.token))
        brief = self.family("brief", task, "tester", self.token)
        self.assertIn("This is round 1: since your check before it the coder changed `src/Header.tsx`.", brief)

    def test_a_later_review_starts_from_the_review_before(self):
        self.commit()
        task = self.task("coder", "reviewer")
        folder = self.root / ".family/tasks" / task
        self.step(task, "coder")
        brief = self.family("brief", task, "reviewer", self.token)
        self.assertIn("Name everything you find in this review", brief)
        self.assertNotIn("This is a later review", brief)
        self.child(task, "reviewer", status="changes")
        self.family("report", task, "reviewer", self.token)
        self.assertIn("the button has no label", (folder / "review-round-0.md").read_text())
        self.step(task, "coder")
        brief = self.family("brief", task, "reviewer", self.token)
        self.assertIn(f"This is a later review: `{folder / 'review-round-0.md'}` is the review before it", brief)
        self.assertIn("the coder changed `src/Header.tsx`", brief)

    def test_a_change_after_the_code_is_read_by_the_critic_and_needs_no_second_go(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("resume", task)
        self.step(task, "coder")
        self.family("brief", task, "tester", self.token)
        out = self.family("change", task, "homes, not stays")
        self.assertIn("What follows: the planner takes it into the plan, a critic reads the change, then the coder builds it", out)
        self.child(task, "tester")
        self.family("report", task, "tester", self.token)
        self.family("brief", task, "planner", self.token, "--again")
        folder = self.root / ".family/tasks" / task
        plan = folder / "plan.md"
        plan.write_text(re.sub(r"- R1 \(AC1\) .*login button", "- R1 (AC1) As D1 says: a login button", plan.read_text()))
        self.child(task, "planner", output=False)
        out = self.family("report", task, "planner", self.token)
        self.assertIn("next: critic on", out)
        brief = self.family("brief", task, "critic", self.token)
        self.assertIn("a step of the built code the change makes wrong", brief)
        out = self.judge(task, "critic", "- none")
        self.assertIn("next: coder on", out)
        self.assertEqual(self.status(task)["state"], "running")  # the go is in the human's own words

    def test_a_change_names_what_it_replaces_and_may_carry_the_go(self):
        task = self.task("planner", "coder", "tester")
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "planner", self.token)
        (folder / "planner").mkdir(exist_ok=True)
        (folder / "planner/questions.md").write_text(QUESTIONS)
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        self.family("report", task, "planner", self.token)
        brief = folder / "brief.md"
        brief.write_text(brief.read_text().replace("## Decisions\n", "## Decisions\n\n- D1 (Q1): one guest by default\n", 1))
        self.family("resume", task)
        self.step(task, "planner")
        self.assertTrue((folder / "planner/questions-1.md").is_file())  # the answered questions are kept, not left open
        self.assertFalse((folder / "planner/questions.md").exists())
        self.assertIn("--replaces names D7", self.family("change", task, "two guests", "--replaces", "D7", ok=False))
        out = self.family("change", task, "two guests by default", "--replaces", "D1", "--go", ok=False)
        self.assertIn("- D1 (Q1): one guest by default", out)  # Mom reads what it holds before it goes
        self.assertIn("--keeps none", out)
        self.assertNotIn("D2", brief.read_text())
        self.assertIn("--keeps goes with --replaces", self.family("change", task, "two guests", "--keeps", "none", ok=False))
        out = self.family("change", task, "two guests by default", "--replaces", "D1", "--keeps", "none", "--go")
        self.assertIn("then the run goes on without a second go: it came with the change", out)
        text = brief.read_text()
        self.assertIn("- D1 (replaced by D2) (Q1): one guest by default", text)
        self.assertIn("- D2 (changed by the human): two guests by default. It replaces D1.", text)
        _, out = self.replan(task, "D2")
        self.assertIn("next: coder on", out)
        self.assertEqual(self.status(task)["state"], "running")

    def test_a_cyrillic_title_keeps_its_words_in_the_id(self):
        self.assertEqual(self.task(title="Форма бронирования: дата и гости"), f"{TODAY}-forma-bronirovaniya-data-i-gosti")
        self.assertEqual(self.task(title="Об'єднати щось"), f"{TODAY}-ob-ednati-shchos")
        self.assertEqual(self.task(title="fix_the_nav"), f"{TODAY}-fix-the-nav")

    def test_the_waiting_text_names_the_question_that_is_open(self):
        task = self.task("planner", "coder")
        folder = self.root / ".family/tasks" / task
        self.family("brief", task, "planner", self.token)
        (folder / "planner").mkdir(exist_ok=True)
        (folder / "planner/questions.md").write_text(QUESTIONS.replace("1. [", "4. [", 1))
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        out = self.family("report", task, "planner", self.token)
        self.assertIn("(Q4): <the answer in full", out)

    def test_a_senior_tester_that_is_blocked_is_not_held_to_the_juniors(self):
        task, folder = self.split()
        self.build_in_parallel(task, folder)
        self.integrate(task, folder)
        self.family("brief", task, "tester", self.token, "--part", "1")
        self.junior_test(folder, 1)
        junior = folder / "test-report-1.md"
        junior.write_text(junior.read_text().replace("## Failures\n- none", "## Remarks\n- none — nothing looked wrong\n\n"
                                                     "## Failures\n- none — every requirement passed"))
        self.assertIn("accepted: tester part 1 pass", self.family("report", task, "tester", self.token, "--part", "1"))
        self.assertNotIn("The juniors remarked", self.family("brief", task, "tester", self.token))  # `none — …` is no remark
        self.child(task, "tester", status="blocked", output=False, files="")
        out = self.family("report", task, "tester", self.token)
        self.assertIn("accepted: tester blocked", out)
        self.assertEqual(self.status(task)["state"], "waiting-human")

    def test_a_second_change_while_the_critic_reads_the_first_is_one_round_and_one_plan(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("resume", task)
        self.step(task, "coder")
        self.family("brief", task, "tester", self.token)
        self.family("change", task, "homes, not stays")
        self.child(task, "tester")
        self.family("report", task, "tester", self.token)
        plan = self.root / ".family/tasks" / task / "plan.md"
        self.family("brief", task, "planner", self.token, "--again")
        plan.write_text(re.sub(r"- R1 \(AC1\) .*login button", "- R1 (AC1) As D1 says: a login button", plan.read_text()))
        self.child(task, "planner", output=False)
        self.assertIn("next: critic on", self.family("report", task, "planner", self.token))
        self.family("change", task, "and the button says Book")  # while the critic reads D1
        out = self.judge(task, "critic", "- none")
        self.assertIn("planner", out.split("next:")[1].split("(")[0])  # the plan takes D2 too, before the coder
        status = self.status(task)
        self.assertEqual((status["round"], status["plan_review"]["changes"]), (1, ["D1", "D2"]))

    def test_a_go_given_with_one_change_is_not_the_go_for_the_next(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("change", task, "two guests by default", "--go")
        self.assertTrue(self.status(task)["plan_review"]["go"])
        self.family("change", task, "and a note under the form")
        self.assertNotIn("go", self.status(task)["plan_review"])
        _, out = self.replan(task, "D1 and D2")
        self.assertEqual(self.status(task)["state"], "waiting-human")

    # module 36: nothing leaks, nothing slips
    LAB_KEY = "Zq7" + "Lab-fake-0000-1111-not-a-key-4x9"

    def key_in_git(self):
        """Whether any object of the project's git holds the made-up key, reachable or not."""
        git = ["git", "-C", str(self.root), "cat-file"]
        names = subprocess.run([*git, "--batch-all-objects", "--batch-check=%(objectname) %(objecttype)"],
                               capture_output=True, text=True).stdout
        return any(self.LAB_KEY in subprocess.run([*git, "blob", line.split()[0]], capture_output=True, text=True,
                                                  errors="replace").stdout
                   for line in names.splitlines() if line.endswith(" blob"))

    def test_a_file_with_a_secret_stays_out_of_the_parts_and_of_git(self):
        (self.root / ".gitignore").write_text(".env.local\n")
        (self.root / "setup.md").write_text("How to set up\n")
        task, folder = self.split_task(dirty=True)
        (self.root / ".env.local").write_text(f"SMS_API_KEY={self.LAB_KEY}\n")
        (self.root / "service.md").write_text(f"curl -H 'key: {self.LAB_KEY}'\n")  # untracked
        (self.root / "setup.md").write_text(f"How to set up: {self.LAB_KEY}\n")  # tracked, changed
        self.start_on_top(task)
        self.senior(task, folder)
        brief = self.family("brief", task, "coder", self.token, "--part", "1")
        wt = self.worktree(task, 1)
        self.assertFalse((wt / "service.md").exists())
        self.assertEqual((wt / "setup.md").read_text(), "How to set up\n")
        self.assertEqual((wt / "notes.txt").read_text(), "work in progress")
        self.assertIn(f"`{self.root / 'service.md'}`, `{self.root / 'setup.md'}`", brief)
        self.assertNotIn(self.LAB_KEY, brief)
        out = self.build_in_parallel(task, folder)
        self.assertIn("merged: 2 parts", out)
        self.assertFalse(self.key_in_git())
        self.assertIn(self.LAB_KEY, (self.root / "service.md").read_text())  # the human's file is as it was
        self.assertIn(self.LAB_KEY, (self.root / "setup.md").read_text())

    def test_no_part_builds_a_file_with_a_secret(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        env, code = self.root / ".git/info/exclude", self.root / "src/a.ts"
        env.write_text(".env.local\n")
        (self.root / ".env.local").write_text(f"SMS_API_KEY={self.LAB_KEY}\n")
        code.parent.mkdir(exist_ok=True)
        code.write_text(f"const key = '{self.LAB_KEY}'\n")
        out = self.senior(task, folder, ok=False)
        self.assertIn("names src/a.ts, which holds a secret and is not committed", out)
        code.unlink()
        self.senior(task, folder)
        code.write_text(f"const key = '{self.LAB_KEY}'\n")  # after the cut
        result = subprocess.run(["python3", str(self.plugin / "bin/family"), "brief", task, "coder", self.token, "--part", "1"],
                                cwd=self.root, capture_output=True, text=True, env=self.env())
        self.assertIn("Ask the human to take the secret out", result.stdout + result.stderr)
        self.assertFalse(self.worktree(task, 1).exists())
        self.assertFalse(self.key_in_git())

    def test_a_requirement_may_come_from_a_decision(self):
        def plan(cited):
            return PLAN.replace("- R1 (AC1) A login button shows in the header", "- R1 (AC1) A login button shows in the header\n"
                                f"- R2 {cited}").replace(" — covers R1", " — covers R1, R2")
        for cited, words in (("(D1) the button is outlined", "accepted: planner done"),
                             ("(AC1, D1) the button is outlined", "accepted: planner done"),
                             ("(D9) the button is outlined", "R2 cites D9, which brief.md's Decisions does not list"),
                             ("the button follows D1", "R2 cites no acceptance criterion")):
            with self.subTest(cited=cited):
                _, out = self.plan_report(plan(cited), decision=True)
                self.assertIn(words, out)
                self.reset_project()
        _, out = self.plan_report(PLAN.replace("- R1 (AC1)", "- R1 (D1)"), decision=True)
        self.assertIn("covers no requirement for AC1", out)

    def test_a_heading_of_the_wrong_level_is_one_fault(self):
        _, out = self.plan_report(PLAN.replace("## Values\nnone — the button looks as the header's Button does",
                                              "### Values\n" + VALUES), decision=False)
        self.assertIn("plan.md: `### Values` must be a heading with two marks", out)
        self.assertNotIn("faults, fix every one", out)
        self.reset_project()
        _, out = self.plan_report(PLAN.replace("## Decision\n", "### Decision\n", 1), decision=False)
        self.assertIn("`### Decision` must be a heading", out)

    def test_a_folder_in_a_step_is_no_change_of_what_is_in_it(self):
        for step, words in (("search `src/` for the old text", "accepted: planner done"),
                            ("search `src` for the old text", "accepted: planner done"),
                            ("change `src/tokens.css`", "plan.md changes src/tokens.css")):
            with self.subTest(step=step):
                _, out = self.plan_report(PLAN.replace(" — covers R1", f", {step} — covers R1", 1), decision=False)
                self.assertIn(words, out)
                self.reset_project()

    def test_a_note_beside_the_answers_to_the_critic(self):
        task = self.task("planner", "coder")
        folder = self.root / ".family/tasks" / task
        self.step(task, "planner", critic="- C1 — minor — the label is vague — Steps\n- C2 — minor — no test — Checks")
        note = "- Changed besides the comments, by D1: the total"
        for lines, words in ((f"- C1 — accepted — done\n{note}", "does not answer C2"),
                             ("- C1 — accepted — done\n- C2 is fine", "is not `- C1 — accepted|disputed"),
                             (f"- C1 — accepted — done\n- C2 — accepted — done\n{note}", "accepted: planner done")):
            with self.subTest(lines=lines):
                self.family("brief", task, "planner", self.token)
                self.child(task, "planner")
                (folder / "plan-answers.md").write_text(f"# A\n\n## Answers\n{lines}\n\n## Upheld\n- none\n")
                self.assertIn(words, self.family("report", task, "planner", self.token, ok=None))

    def test_a_contract_is_what_stands_before_the_dash(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        contracts = "- `src/types.ts` — `Side`, for the pages `/` and `/coordinator`; the classes of `WeekView.module.css`\n"
        self.assertIn("accepted: coder split done (2 parts, 1 contract(s))", self.senior(task, folder, contracts=contracts))
        self.assertEqual(self.status(task)["parts"]["contracts"], ["src/types.ts"])

    def test_a_contract_named_after_the_dash_counts_when_nothing_stands_before_it(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        contracts = "- the shared types — `src/types.ts`\n  used by `src/a.ts` and the page `/`\n"
        self.assertIn("accepted: coder split done (2 parts, 1 contract(s))", self.senior(task, folder, contracts=contracts))
        self.assertEqual(self.status(task)["parts"]["contracts"], ["src/types.ts"])

    def test_a_contract_outside_the_plan_is_still_refused(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        out = self.senior(task, folder, contracts="- `src/types.ts`, `src/other.ts` — the types\n", ok=False)
        self.assertIn("contract src/other.ts is not in the plan's Files", out)

    def failed_on_the_page(self):
        self.current, folder, _ = self.zoned(files=("a.css",), guide=False)
        self.family("brief", self.current, "tester", self.token)
        self.page_says(V1="16px", width=1440)
        self.assertIn("accepted: tester fail", self.one_tester("- V1 — fail — measured 16px", status="fail"))
        self.assertIs(self.status(self.current)["failed_before"]["V1"], True)
        self.family("brief", self.current, "coder", self.token)
        self.child(self.current, "coder", output=False)
        time.sleep(1.1)
        self.family("report", self.current, "coder", self.token)
        return folder

    def test_what_failed_on_the_page_is_proved_on_the_page_again(self):
        self.failed_on_the_page()
        out = self.one_tester("- V1 — not checked — the tool does not see it", "not measured — no window")
        self.assertIn("V1 failed before, and a pass has to prove it now", out)
        out = self.one_tester("- V1 — pass — `src/a.css:1` — `margin-bottom: 24px` = 24px", "not measured — no window")
        self.assertIn("V1 failed on the page before: measure it on the page again", out)
        self.page_says(V1="24px", width=1440)
        self.page_says(V1="24px", width=375)
        self.assertIn("accepted: tester done", self.one_tester("- V1 — pass — measured"))
        self.assertEqual(self.status(self.current)["failed_before"], {})

    def test_data_that_git_ignores_is_the_projects_data(self):
        (self.root / ".gitignore").write_text("data/holds.json\n.env.local\nbuild/\n")
        for name in ("data/orders.json", "data/holds.json", "build/x.json"):
            (self.root / name).parent.mkdir(exist_ok=True)
            (self.root / name).write_text("[]")
        self.current, folder, _ = self.zoned(files=("a.css",), guide=False)
        (self.root / ".env.local").write_text("A=1\n")
        self.assertIn("Git ignores `data/holds.json`, so", self.family("brief", self.current, "tester", self.token))
        (self.root / "data/holds.json").write_text('[{"seat": "A3"}]')
        for width in (375, 1440):
            self.page_says(V1="24px", width=width)
        out = self.one_tester("- V1 — pass — measured")
        self.assertIn("accepted: tester done", out)
        self.assertIn("tell the human, data/holds.json: git ignores it, and it is not as it was before this check", out)
        self.assertNotIn("ignored_data", self.status(self.current))

    def test_what_nobody_saw_goes_to_the_senior_tester(self):
        task, folder, _ = self.zoned(guide=False)
        ux = self.family("brief", task, "tester", self.token, "--part", "ux")
        self.assertIn("**Four habits**", ux)
        self.assertIn("not checked — <what to do and see>", ux)
        checks = ("- U1 — pass — Tab reaches the link\n- U2 — not checked — the card on a phone\n- V1 — not checked — accepted (D1)\n\n"
                  "Not checked:\n- a second window that sees the seats taken\n\nSeen as well:\n- the menu")
        self.assertIn("accepted: tester part ux", self.zone_report(task, folder, "ux", checks=checks))
        brief = self.family("brief", task, "tester", self.token)
        self.assertIn("**What nobody saw is yours.**", brief)
        self.assertIn("  - U2 — not checked — the card on a phone\n  - a second window that sees the seats taken\n", brief)
        for gone in ("  - the menu", "  - V1 — not checked", "**Measure every row of the Values table**"):
            self.assertNotIn(gone, brief)
        self.assertIn("**Four habits**", brief)  # it goes on with the page itself

    def test_spacing_no_row_names_is_a_remark_without_a_design(self):
        self.current, folder, _ = self.zoned(files=("a.css",), guide=False)
        self.assertIn("8px between a sample and its word", self.family("brief", self.current, "tester", self.token))
        (folder / "design").mkdir()
        self.assertIn("The design has no other spacing, so any more is a failure", self.family("brief", self.current, "tester", self.token))

    def test_a_tester_that_could_not_measure_says_so_and_fails_nothing(self):
        # lab-13: three rows were `fail` in a round whose tester measured nothing, though the code was right (module 40)
        self.failed_on_the_page()
        line = "- V1 — not checked — not measured: the call was refused; `src/a.css:1` says 24px"
        out = self.one_tester(line, "not measured — the call was refused")
        self.assertIn("accepted: tester done", out)
        self.assertIn("tell the human, V1 failed on the page before, and this tester could not measure the page", out)

    def test_a_page_that_answered_leaves_no_row_unmeasured(self):
        self.failed_on_the_page()
        self.page_says(U1="16px", width=1440)
        out = self.one_tester("- V1 — not checked — not measured: I forgot it")
        self.assertIn("V1 failed before, and a pass has to prove it now", out)

    def test_a_human_may_accept_what_failed_before(self):
        folder = self.failed_on_the_page()
        self.page_says(V1="16px", width=1440)
        brief, line = folder / "brief.md", "- V1 — not checked — accepted (D1)"
        self.assertIn("V1 failed before", self.one_tester(line))  # nobody decided a D1
        brief.write_text(brief.read_text().replace("## Decisions\n", "## Decisions\n\n- D1: 16px is fine\n", 1))
        self.assertIn("accepted: tester done", self.one_tester(line))

    def test_what_the_human_accepts_is_no_longer_open(self):
        task = self.task("coder", "tester", "reviewer")
        self.step(task, "coder")
        self.step(task, "tester", status="fail")
        self.assertIn("failed_before", self.status(task))
        self.assertIn("next: reviewer", self.family("resume", task, "--accept", "the button comes later"))
        self.assertNotIn("failed_before", self.status(task))

    def test_a_values_subheading_of_a_review_is_no_fault(self):
        task = self.task("reviewer")
        self.family("brief", task, "reviewer", self.token)
        self.child(task, "reviewer")
        path = self.root / ".family/tasks" / task / "review.md"
        path.write_text(path.read_text().rstrip() + "\n\n### Values\nas the plan says\n")
        self.assertIn("accepted: reviewer done", self.family("report", task, "reviewer", self.token))

    def test_a_failed_requirement_stays_open_until_it_is_proved(self):
        self.commit()
        task = self.task("coder", "tester")
        folder = self.root / ".family/tasks" / task

        def tested(result, status):
            self.family("brief", task, "tester", self.token)
            self.child(task, "tester", status=status)
            verdict, failures = ("fail", "- `src/Header.tsx:3` something is wrong") if status == "fail" else ("pass", "- none")
            (folder / "test-report.md").write_text(test_report(verdict, f"- AC1 — {result} — the header", failures))
            return self.family("report", task, "tester", self.token, ok=None)
        self.step(task, "coder")
        self.assertIn("accepted: tester fail", tested("fail", "fail"))
        self.step(task, "coder")
        self.assertIn("These failed: AC1. Each is `pass` with its proof or `fail` now",
                      self.family("brief", task, "tester", self.token))
        self.assertIn("accepted: tester fail", tested("not checked", "fail"))  # another fault: AC1 stays open
        self.assertIn("AC1", self.status(task)["failed_before"])
        self.step(task, "coder")
        self.assertIn("AC1 failed before, and a pass has to prove it now", tested("not checked", "done"))
        self.assertIn("accepted: tester done", tested("pass", "done"))

    def test_a_decision_replaced_in_part_keeps_the_rest(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("change", task, "the limit is 16, and the total is 17.5")
        out = self.family("change", task, "the limit is 20 again", "--replaces", "D1", "--keeps", "the total is 17.5.")
        self.assertIn("D2 is in brief.md", out)
        self.family("change", task, "the title is short", "--replaces", "D2", "--keeps", "None.")
        self.assertIn("the title is short. It replaces D2.\n", (self.root / ".family/tasks" / task / "brief.md").read_text())
        text = (self.root / ".family/tasks" / task / "brief.md").read_text()
        self.assertIn("- D1 (replaced by D2, but for what D2 keeps) (changed by the human): the limit is 16", text)
        self.assertIn("(changed by the human): the limit is 20 again. It replaces D1. This still holds: the total is 17.5.", text)
        self.assertIn("This still holds: the total is 17.5.", self.status(task)["changes"][-2]["words"])

    def test_a_rejected_report_is_kept(self):
        task, folder = self.coder_task()
        self.child(task, "coder")
        self.bad_coder_reports(task, folder, 2)
        kept = [h["kept"] for h in self.status(task)["history"] if h["status"] == "rejected"]
        self.assertEqual(kept, ["rejected/01-coder", "rejected/02-coder"])
        self.assertTrue((folder / kept[0] / "changes.md").is_file())
        self.assertTrue((folder / kept[0] / "report.md").is_file())

    def test_a_kept_report_holds_no_secret(self):
        task, folder = self.coder_task()
        (self.root / ".env.local").write_text(f"SMS_API_KEY={self.LAB_KEY}\n")
        self.child(task, "coder")
        (folder / "changes.md").write_text(f"# Changes\n\nused {self.LAB_KEY}\n")
        self.family("report", task, "coder", self.token, ok=False)
        text = (folder / "rejected/01-coder/changes.md").read_text()
        self.assertIn("[secret]", text)
        self.assertNotIn(self.LAB_KEY, text)

    def test_no_new_dependency_is_no_dependency(self):
        for text, adds in (("The check only loosens. No new dependency, no other role.", False),
                           ("It works without any new packages or libraries.", False),
                           ("No new dependency for the tester, a new library for the coder.", True)):
            with self.subTest(text=text):
                self.family("note", "the coder failed here")
                task, note, _ = self.improve()
                out = self.propose(task, self.proposal(note, task=text))
                (self.assertIn if adds else self.assertNotIn)("adds a dependency", out)
                self.family("done", task, "--yes")

    # module 37: the proof counts, not where it stands
    def test_a_name_the_family_does_not_find_is_refused_once(self):
        row = "| V1 | hero | style | all | the class `hero-title` | D1 |"
        self.current, folder, _ = self.zoned(files=("a.css",), guide=False, values=row)
        line = "- V1 — pass — `src/a.css:1` — `margin-bottom: 24px` is the title's class"
        why = "not measured — no window"
        self.assertIn("V1 passes, but its line does not say hero-title", self.one_tester(line, why))
        self.assertIn("quotes `margin-top: 9px`, which is not in", self.one_tester(line.replace("margin-bottom: 24px", "margin-top: 9px"), why))
        out = self.one_tester(line, why)
        self.assertIn("accepted: tester done", out)
        self.assertIn("tell the human, the family took this proof without finding a name in it", out)
        self.assertEqual(sum(h["status"] == "rejected" for h in self.status(self.current)["history"]), 2)

    def test_the_reviewer_looks_at_the_name_the_family_did_not_find(self):
        self.commit()
        task = self.task("coder", "tester", "reviewer")
        folder = self.root / ".family/tasks" / task
        rows = VALUES.split("| V1 |")[0] + "| V1 | hero | style | all | the class `hero-title` | D1 |"
        (folder / "plan.md").write_text(PLAN.replace("none — the button looks as the header's Button does", rows))
        self.step(task, "coder")
        self.current = task
        for words in ("does not say hero-title", "accepted: tester done"):
            self.assertIn(words, self.one_tester("- V1 — pass — `src/Header.tsx:1` — `// change`"))
        brief = self.family("brief", task, "reviewer", self.token)
        self.assertIn("could not match the tester's proof of V1", brief)

    def test_a_number_is_refused_every_time(self):
        self.current, _, _ = self.zoned(files=("a.css",), guide=False)
        for _ in range(2):
            self.assertIn("V1 passes, but its line does not say 24px",
                          self.one_tester("- V1 — pass — `src/a.css:1` — `margin-bottom` on the hero", "not measured — no window"))

    def test_a_row_is_measured_at_each_of_its_places(self):
        self.current, _, _ = self.zoned(files=("a.css",), guide=False)
        self.assertIn("`V5a`, `V5b`", self.family("brief", self.current, "tester", self.token))
        for width in (375, 1440):
            self.page_says(width=width, V1a="24px", V1b="16px")
        self.assertIn("the page has 16px at 375, 16px at 1440 (V1b)", self.one_tester("- V1 — pass — measured"))
        for width in (375, 1440):
            self.page_says(width=width, V1b="24px")
        self.assertIn("accepted: tester done", self.one_tester("- V1a — pass — measured\n- V1b — pass — measured"))

    def test_a_zone_may_fail_one_place_of_a_row(self):
        task, folder, _ = self.zoned()
        self.family("brief", task, "tester", self.token, "--part", "ux")
        self.page_says(V1a="24px", V1b="16px")
        out = self.zone_report(task, folder, "ux", "- V1a — pass — measured\n- V1b — fail — measured 16px",
                               "- V1b `src/a.css:1` 16px, should be 24px", "fail")
        self.assertIn("accepted", out)
        self.assertEqual(self.status(task)["tests"]["done"]["ux"]["failed"], ["V1"])

    def test_a_change_that_comes_while_the_planner_takes_one_waits_for_its_next_step(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("change", task, "two guests by default")
        self.family("brief", task, "planner", self.token)
        out = self.family("change", task, "the title is short")
        self.assertIn("A planner at work ends its step and reports as usual", out)
        self.child(task, "planner")
        plan = self.root / ".family/tasks" / task / "plan.md"
        self.assertIn("does not cite D1, the human's change", self.family("report", task, "planner", self.token, ok=False))
        plan.write_text(PLAN.replace("- R1 (AC1) A login", "- R1 (AC1, D1) A login"))
        out = self.family("report", task, "planner", self.token)
        self.assertIn("accepted: planner done", out)
        self.assertIn("next: the same planner", out)
        self.assertIn("D2", self.family("brief", task, "planner", self.token, "--again"))
        self.assertIn("does not cite D2", self.family("report", task, "planner", self.token, ok=False))
        plan.write_text(PLAN.replace("- R1 (AC1) A login", "- R1 (AC1, D1, D2) A login"))
        self.assertIn("next: critic", self.family("report", task, "planner", self.token))

    def test_a_change_names_the_old_amounts_the_plan_still_has(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        plan = self.root / ".family/tasks" / task / "plan.md"
        self.family("change", task, "big is over 20%, the total is 17.50 €")
        text = PLAN.replace("- R1 (AC1) A login button shows in the header", "- R1 (AC1, D1) A login button: big is over 20 %, 17.50 €, not 120%")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        plan.write_text(text)
        self.family("report", task, "planner", self.token)
        self.judge(task, "critic", "- none")
        line = 1 + next(i for i, row in enumerate(text.splitlines()) if "over 20 %" in row)
        self.family("change", task, "big is over 30% again", "--replaces", "D1", "--keeps", "the total is 17.50 €")
        brief = self.family("brief", task, "planner", self.token)
        self.assertIn(f"plan.md has amounts of what the change replaces: `20%` in line {line}. Look", brief)
        plan.write_text(text.replace("(AC1, D1)", "(AC1, D1, D2)"))
        self.family("report", task, "planner", self.token)
        self.assertIn(f"plan.md still has amounts of what the change replaces: `20%` in line {line}.",
                      self.family("brief", task, "critic", self.token))

    def test_what_a_check_left_in_the_data_is_not_the_coders(self):
        data = self.root / "data.json"
        data.write_text("[1]\n")
        self.current, folder, _ = self.zoned(files=("a.css",), guide=False)
        brief = self.family("brief", self.current, "tester", self.token)
        self.assertIn("Leave the project's data as you found it", brief)
        data.write_text("[1, 2]\n")  # a press of the tester
        self.page_says(V1="16px", width=1440)
        out = self.one_tester("- V1 — fail — measured 16px", status="fail")
        self.assertIn("tell the human, data.json is not as the coder delivered it", out)
        self.family("brief", self.current, "coder", self.token)
        (self.root / "src/a.css").write_text(".hero { margin-bottom: 24px; }\n")
        self.child(self.current, "coder", output=False)
        (folder / "changes.md").write_text(CHANGES.replace("`src/Header.tsx`", "`src/a.css`"))
        self.assertIn("accepted: coder done", self.family("report", self.current, "coder", self.token))
        self.assertEqual(list(self.status(self.current)["delivered"]), ["src/a.css"])
        self.assertIn("The check before you left `data.json` changed", self.family("brief", self.current, "tester", self.token))
        time.sleep(1.1)
        for width in (375, 1440):
            self.page_says(V1="24px", width=width)
        out = self.one_tester("- V1 — pass — measured")
        self.assertIn("say that trying the app, or they themselves, left data.json changed", out)

    def test_data_that_went_back_is_told_to_nobody(self):
        data = self.root / "data.json"
        data.write_text("[1]\n")
        self.current, _, _ = self.zoned(files=("a.css",), guide=False)
        data.write_text("[1, 2]\n")  # a press, and the app's own undo
        for width in (375, 1440):
            self.page_says(V1="24px", width=width)
        data.write_text("[1]\n")
        self.assertNotIn("data.json", self.one_tester("- V1 — pass — measured"))

    def test_a_coder_still_answers_for_what_it_changed_itself(self):
        (self.root / "data.json").write_text("[1]\n")
        self.current, folder, _ = self.zoned(files=("a.css",), guide=False)
        self.page_says(V1="16px", width=1440)
        self.one_tester("- V1 — fail — measured 16px", status="fail")
        self.family("brief", self.current, "coder", self.token)
        (self.root / "data.json").write_text("[3]\n")
        self.child(self.current, "coder", output=False)
        self.assertIn("data.json changed outside the plan's Files", self.family("report", self.current, "coder", self.token, ok=False))

    def test_a_restart_is_asked_for_after_the_parts_are_merged(self):
        task, folder = self.split()
        brief = folder / "brief.md"
        with socket.socket() as free:  # a port of this machine where nothing listens
            free.bind(("127.0.0.1", 0))
            address = f"http://127.0.0.1:{free.getsockname()[1]}/"
        brief.write_text(re.sub(r"## Page\n", f"## Page\n\n{address}\n", brief.read_text()))
        self.build_in_parallel(task, folder)
        out = self.integrate(task, folder)
        self.assertIn(f"wait with the testers: the parts are merged, and the page at {address} does not answer", out)
        self.assertIn("please restart it", out)

    # nothing open, nothing shared (module 38)
    def decide(self, task, line):
        brief = self.root / ".family/tasks" / task / "brief.md"
        brief.write_text(re.sub(r"(## Decisions\n(?:.*\n)*?)(?=\n*## |\Z)", lambda m: m.group(1).rstrip("\n") + f"\n{line}\n", brief.read_text(), count=1))

    def test_resume_stops_at_an_open_question(self):
        task = self.task("planner", "coder")
        three = QUESTIONS + "".join(QUESTIONS[QUESTIONS.index("1. ["):].replace("1. [", f"{n}. [") for n in (2, 3))
        self.asks_again(task, three)
        out = self.family("resume", task, ok=False)
        self.assertIn("names Q1, Q2, Q3 of", out)
        self.assertIn("- Q2 [component] The header has no outline button", out)
        self.assertEqual(self.status(task)["state"], "waiting-human")
        self.decide(task, "- D1 (Q1–Q2): the existing one")
        self.assertIn("names Q3 of", self.family("resume", task, ok=False))
        self.decide(task, "- D2 (Q3): as D1")
        self.assertIn("next: the same planner goes on", self.family("resume", task))
        self.asks_again(task, QUESTIONS)  # another round: its Q1 is not the one D1 answered
        self.assertIn("- D3 (Q1): <the", self.family("resume", task, ok=False))
        self.decide(task, "- D3 (Q1): the planner may choose")
        self.family("resume", task)
        self.assertIn("next: ask the human", self.step(task, "planner"))
        self.family("resume", task)  # the go for the plan is no answer to a question

    def test_a_change_beside_an_open_question_is_named_and_answers_nothing(self):
        task = self.task("planner", "coder")
        self.step(task, "planner")
        self.family("change", task, "homes, not stays")
        self.family("brief", task, "planner", self.token, "--again")
        self.family("change", task, "and a note under the form")
        folder = self.root / ".family/tasks" / task
        (folder / "planner").mkdir(exist_ok=True)
        (folder / "planner/questions.md").write_text(QUESTIONS)
        self.child(task, "planner", status="needs-human", output=False, files="planner/questions.md")
        self.family("report", task, "planner", self.token)
        self.assertIn("names Q1", self.family("resume", task, ok=False))
        self.decide(task, "- D3 (Q1): as D2")
        self.assertIn("it takes the human's change D1, D2 into the plan", self.family("resume", task))

    def test_an_earlier_go_that_does_not_cover_a_change_is_named(self):
        task = self.task("planner", "coder", "tester")
        self.step(task, "planner")
        self.family("change", task, "two guests by default", "--go")
        self.assertIn("the go that came with D1 did not know this change", self.family("change", task, "and a note under the form"))
        self.assertIn("without a second go", self.family("change", task, "and a line above it", "--go"))
        _, out = self.replan(task, "D1, D2 and D3")
        self.assertIn("next: coder on", out)

    def test_a_critic_may_leave_out_the_last_part_and_corrects_its_own_report(self):
        task = self.task("planner", "coder")
        self.step(task, "planner", critic=None)
        out = self.judge(task, "critic", "- C1 — blocking — the plan forgets something", ok=False)
        self.assertIn("give no evidence the arbiter can check", out)
        self.assertIn("next: the same critic again", out)
        again = self.family("brief", task, "critic", self.token, "--again")
        self.assertIn("give no evidence the arbiter can check", again)
        self.assertNotIn("## Read first", again)
        out = self.judge(task, "critic", "- C1 — blocking — step 1 breaks `src/Header.tsx`, against AC1\n- C2 — minor — the label is long")
        self.assertIn("accepted: critic done (2 comment(s))", out)

    def test_a_contract_outside_the_plan_needs_its_reason(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        extra = self.CONTRACTS + "- `src/refusal.ts`{}\n"
        writes = ("types.ts", "refusal.ts")
        self.assertIn("contract src/refusal.ts is not in the plan's Files: say in its line why",
                      self.senior(task, folder, contracts=extra.format(""), writes=writes, ok=False))
        out = self.senior(task, folder, contracts=extra.format(": keeps both parts from writing the same helper"), writes=writes)
        self.assertIn("tell the human, the senior coder adds a file the plan does not have: src/refusal.ts — keeps both", out)
        self.build_in_parallel(task, folder)
        deviations = (folder / "changes.md").read_text().split("## Deviations")[1].split("## ")[0]
        self.assertIn("- `src/refusal.ts` — keeps both parts from writing the same helper", deviations)

    def test_a_contract_with_a_dependency_stays_the_humans(self):
        task, folder = self.split_task()
        (self.root / "package.json").write_text("{}\n")
        self.commit()
        self.family("brief", task, "coder", self.token)
        (self.root / "package.json").write_text('{"dependencies": {}}\n')
        out = self.senior(task, folder, contracts=self.CONTRACTS + "- `package.json` — a library that both parts need\n", ok=False)
        self.assertIn("package.json (design tokens or dependencies) is not in the plan's Files", out)

    def test_a_senior_takes_back_a_file_it_made(self):
        (self.root / "old.ts").write_text("the project's\n")
        task, folder = self.split_task(dirty=True)
        self.start_on_top(task)
        self.senior(task, folder, contracts=self.CONTRACTS + "- `src/refusal.ts`\n", writes=("types.ts", "refusal.ts"), ok=False)
        for name in ("old.ts", "notes.txt"):  # git has the one, the human the other from before
            self.assertIn(f"split.md deletes {name}, which is not in the plan's Files",
                          self.senior(task, folder, contracts=self.CONTRACTS + f"- delete: `{name}`\n", ok=False))
            self.assertTrue((self.root / name).is_file())
            self.family("resume", task)
        out = self.senior(task, folder, contracts=self.CONTRACTS + "- delete: `src/refusal.ts`\n")
        self.assertIn("accepted: coder split done (2 parts, 1 contract(s))", out)
        self.assertFalse((self.root / "src/refusal.ts").exists())
        self.assertIn("Refusal", (folder / "deleted/src/refusal.ts").read_text())

    def test_a_made_file_with_a_secret_is_the_humans_to_delete(self):
        (self.root / ".gitignore").write_text(".env.local\n")
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        (self.root / ".env.local").write_text(f"SMS_API_KEY={self.LAB_KEY}\n")
        (self.root / "service.md").write_text(f"key: {self.LAB_KEY}\n")
        self.assertIn("holds a secret: the human deletes it",
                      self.senior(task, folder, contracts=self.CONTRACTS + "- delete: `service.md`\n", ok=False))
        self.assertTrue((self.root / "service.md").is_file())
        self.assertFalse((folder / "deleted").exists())

    def test_a_files_name_is_enough_when_one_changed_file_has_it(self):
        task, folder = self.coder_task()
        (folder / "plan.md").write_text(PLAN)
        self.child(task, "coder")
        for name in ("lib/queue.test.ts", "hooks/index.ts", "lib/index.ts"):
            (self.root / "src" / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / "src" / name).write_text("// new\n")
        steps = CHANGES.replace("the login button", "the login button\n   - `src/lib/queue.test.ts`, `src/hooks/index.ts`, `src/lib/index.ts`: new")
        (folder / "changes.md").write_text(steps.replace("## Deviations\n- none", "## Deviations\n- `queue.test.ts` and `index.ts`: S-TEST-01"))
        out = self.family("report", task, "coder", self.token, ok=False)
        self.assertIn("src/hooks/index.ts, src/lib/index.ts changed outside the plan's Files", out)  # two have that name
        self.assertNotIn("queue.test.ts changed", out)

    def test_a_missing_place_of_a_row_is_refused_once_and_told(self):
        row = "| V1 | reason (card; order page) | space below | all | 24px | D1 |"
        self.current, folder, _ = self.zoned(files=("a.css",), guide=False, values=row)
        self.assertIn("V1a card; V1b order page", self.family("brief", self.current, "tester", self.token))
        line, why = "- V1 — pass — `src/a.css:1` — `margin-bottom: 24px` = 24px on the card", "not measured — no window"
        self.assertIn("V1 passes, but its line does not say V1b (order page)", self.one_tester(line, why))
        out = self.one_tester(line, why)
        self.assertIn("accepted: tester done", out)
        self.assertIn("V1 passes without a word on V1b (order page)", out)

    def test_only_the_tester_of_the_page_opens_it(self):
        task, folder = self.split()
        self.build_in_parallel(task, folder)
        self.integrate(task, folder)
        self.assertIn("Do not open the page or Chrome", self.family("brief", task, "tester", self.token, "--part", "1"))
        task, _, _ = self.zoned(files=("a.css", "b.css", "c.ts", "d.ts", "e.ts"))
        self.assertIn("`newTab: true`", self.family("brief", task, "tester", self.token, "--part", "ux"))

    def test_the_go_names_the_looks_taken_from_the_project(self):
        (self.root / "card.css").write_text(".card { gap: 24px }\n")
        self.commit()
        task = self.task("planner", "coder")
        self.family("brief", task, "planner", self.token)
        self.child(task, "planner")
        plan = self.root / ".family/tasks" / task / "plan.md"
        plan.write_text(PLAN.replace("none — the button looks as the header's Button does", "| # | Element | Property | At | Value | Source |\n"
                        "|---|---|---|---|---|---|\n| V1 | note | spacing | all | 24px | `card.css:1` \"gap: 24px\" (as the card) |"))
        self.family("report", task, "planner", self.token)
        self.assertIn("the look of note follows what the project already has", self.judge(task, "critic", "- none"))

    # a value is compared, not its spelling (module 39)
    def fix_round(self, *files):
        """The tester fails R1 and measured V1; the coder changes these files: what the next tester's brief says."""
        self.current, folder, _ = self.zoned(files=("a.css", "c.ts"), guide=False, values="| V1 | hero | space below | all | 24px | D1 |")
        self.page_says(V1="24px")
        self.assertIn("accepted: tester fail", self.one_tester("- V1 — pass — measured", status="fail"))
        self.family("brief", self.current, "coder", self.token)
        for f in files:
            (self.root / "src" / f).write_text(".hero { margin-bottom: 24px } /* fixed */\n")
        self.child(self.current, "coder", output=False)
        (folder / "changes.md").write_text(CHANGES.replace("`src/Header.tsx`", ", ".join(f"`src/{f}`" for f in files)))
        time.sleep(1.1)
        self.assertIn("accepted: coder done", self.family("report", self.current, "coder", self.token))
        return self.family("brief", self.current, "tester", self.token)

    def test_a_pass_stands_when_the_fix_touched_nothing_of_it(self):
        self.assertIn("The lines of V1 stay as they are", self.fix_round("c.ts"))
        self.assertIn("accepted: tester done", self.one_tester("- V1 — pass — measured"))

    def test_a_measurement_does_not_outlive_a_change_of_the_look(self):
        self.assertIn("to prove and measure anew: V1.", self.fix_round("a.css"))
        self.assertIn("did not answer since the coder's last change", self.one_tester("- V1 — pass — measured", "not measured — no Chrome"))

    def test_a_planned_file_the_senior_wrote_is_a_contract(self):
        task, folder = self.split_task()
        plan = folder / "plan.md"
        plan.write_text(plan.read_text().replace("| `src/a.ts` | new | 1 |\n", "| `src/a.ts` | new | 1 |\n| `src/types.test.ts` | new | 1 |\n"))
        self.family("brief", task, "coder", self.token)
        out = self.senior(task, folder, writes=("types.ts", "types.test.ts"))
        self.assertIn("accepted: coder split done (2 parts, 2 contract(s))", out)
        self.assertIn("the senior coder also wrote src/types.test.ts, planned files that split.md does not name", out)

    def test_a_file_of_a_part_the_senior_wrote_is_no_contract(self):
        task, folder = self.split_task()
        self.family("brief", task, "coder", self.token)
        self.assertIn("the senior changed src/a.ts, which split.md's Contracts does not name",
                      self.senior(task, folder, writes=("types.ts", "a.ts"), ok=False))

    def test_what_the_senior_left_reaches_the_testers(self):
        task, folder = self.split()
        self.build_in_parallel(task, folder)
        self.integrate(task, folder)
        path = folder / "integration.md"
        path.write_text(path.read_text().replace("- the whole header\n", "- Two bookings from one credit\n  after an undo (R1)\n- the header, `d.ts`\n"))
        part = self.family("brief", task, "tester", self.token, "--part", "1")
        self.assertIn("  - Two bookings from one credit after an undo (R1)\n", part)
        self.assertNotIn("the header, `d.ts`", part)
        self.junior_test(folder, 1)
        self.family("report", task, "tester", self.token, "--part", "1")
        senior = self.family("brief", task, "tester", self.token)
        self.assertIn("  - the header, `d.ts`\n  Settle every one", senior)
        self.assertIn("  - Two bookings from one credit", senior)

    def test_a_change_during_a_fix_names_the_test_before_it(self):
        self.current, _, _ = self.zoned(files=("a.css",), guide=False)
        self.one_tester("- V1 — fail — `src/a.css:1` 20px", "not measured — no Chrome", status="fail")
        self.family("brief", self.current, "coder", self.token)
        out = self.family("change", self.current, "homes, not stays")
        self.assertIn("The coder ends its step first, and the tester checks it; the change comes right after that report.", out)

    def test_a_page_that_answers_needs_no_restart(self):
        cli = self.load_family()
        codes = []

        class Page(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(codes[0])
                self.send_header("Location", "https://example.invalid/")  # never followed
                self.end_headers()

            def log_message(self, *args):
                pass

        with http.server.HTTPServer(("127.0.0.1", 0), Page) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            address = f"http://127.0.0.1:{server.server_port}/"
            for code, wrong in ((200, ""), (302, ""), (404, ""), (500, "answers with the error 500")):
                codes[:] = [code]
                self.assertEqual(cli.page_trouble(address), wrong)
            server.shutdown()
        self.assertEqual(cli.page_trouble(address), "does not answer")


if __name__ == "__main__":
    unittest.main(verbosity=1)
