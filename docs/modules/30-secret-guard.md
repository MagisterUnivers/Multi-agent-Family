# Module 30 — Secret guard: a child may read a secret, never pass it on

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/30-secret-guard`

## Goal

"Never touch secrets" stood only in the children's prompts. The guards stop a child from sending anything (`curl`, commit, push), but nothing stopped it from writing a key into code, a plan or `changes.md`, putting it in a command's arguments, or returning it to Mom. The owner's rule: reading is fine; posting and using a secret is what the guard must refuse.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The guard knows the real values**: it reads the project's `.env*` files (`.envrc` and `prod.env` too; not `.env.example` and the like) and also knows the shapes of common keys (GitHub, AWS, Slack, Stripe, Anthropic, OpenAI, Google, npm, private keys) | a project's own password has no shape; a key pasted into a ticket is in no `.env` |
| D2 | **Refused**: a file whose new text holds a secret, a command or a browser address with one, a child's final answer with one | these are the ways out of a child |
| D3 | **No child writes, or deletes through its report, an `.env*` file**; `.env.example` and the like stay free | the values there are the human's |
| D4 | **A denial names the variable, never the value**; the inbox note names neither | the message itself must not leak |
| D5 | **Ordinary values do not count**: shorter than 8 characters, `true`, `localhost`, plain addresses, placeholders, common defaults such as `postgres`, plain words under a `*_KEY` name (`SORT_KEY=createdAt`) | a guard that stops ordinary code gets switched off |
| D6 | **A value that is already in a committed file does not count** | it is public in the repo already. It is also the way out of a false alarm: the human commits it in `.env.example` |
| D7 | An edit may keep a secret the replaced text already had | the child did not put it there, and must be able to work around it |
| D8 | A final answer with a secret is rejected (no waiver), and the saved `report.md` keeps `[secret]` in its place | the file outlives the run |
| D9 | **Traces and the debug transcript copies get `[secret]`** instead of the value | reading is allowed, so a transcript holds what was read; the copies stay for good |
| D10 | Only `family:*` children are guarded. Mom gets a rule in her prompt | she runs in the human's own session, and a guard there would stand in the way of all their other work |

## What it cannot do

It stops an accident, not intent: a value that was split, encoded or changed passes. A project command that reads `.env` itself works as before, whatever it does with it. Mom herself is not guarded, and what she reads is in her own session. Claude Code's own transcripts are not changed, only the family's copies.

## Files this module adds or changes

- `plugins/family/lib/leaks.py`: which values are secrets, finding them, cleaning a text of them.
- `plugins/family/lib/roles.py`: `.env*` is no one's to write; `leaks.py` is protected.
- `plugins/family/hooks/write_guard.py`: the check on writes, commands and browser calls.
- `plugins/family/lib/trace.py`: events, briefs, reports and transcript copies are cleaned.
- `plugins/family/bin/family`: the check on final answers and deletions.
- `plugins/family/agents/coder.md`, `skills/mom/SKILL.md`: the rule in words.
- `scripts/test_leaks.py`, `scripts/check.sh`, the guard's, tracer's and CLI's tests.

## Done when

- [x] a value from `.env` is refused in a file, an edit, a command and a Figma address; `process.env.NAME` passes
- [x] no denial, inbox note, trace or transcript copy holds the value
- [x] `.env` cannot be written or deleted by a child; `.env.example` can be written
- [x] ordinary and already committed values pass
- [x] a final answer with a secret is rejected and cleaned on disk
- [x] `scripts/check.sh` passes
- [ ] a real run in a project with an `.env`: no false alarm
