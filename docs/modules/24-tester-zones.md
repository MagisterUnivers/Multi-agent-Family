# Module 24 — Tester zones: the page is measured, and a big change is tested by zone

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/24-tester-zones`

## Goal

One tester runs the commands, proves the requirements, checks the styleguide and should also look at the page. On a big change it does the last two badly, and it had no browser at all: module 31 compares the Values table with the code, but another rule may win on the page.

The owner asked for a tester per zone (code, UX, styleguide) and for the check they saw in another session: every value measured on the page, and what was not checked said out loud. Their worry holds here too: a model that measures may also invent a measurement.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The tester gets the human's Chrome, for pages on this machine only** (the owner's yes, 2026-12-23): `http(s)://localhost`, `127.0.0.1`, `[::1]`, `*.localhost`. It may open tabs, read, zoom, scroll, hover and press Tab. No click, no typing, no other key | hover and focus are states to test; anything more could change data |
| D2 | **The page's address is in `brief.md` under Page**, and the human runs the page. The family starts no server. Without an address, or when the page does not answer, the browser rows stay `not checked`, as before | a dev server never ends, and only the human knows which copy it serves |
| D3 | **The tester measures with one fixed script.** It writes `measure({"V1": [".hero h1", "font-size"]}, 375)`; the write guard accepts only that form and puts the script of `lib/measure.py` in its place. The selectors and names travel as JSON, never as code. Any other JavaScript is refused. The script itself passes too, unchanged: auto mode reviews a call before the hook, refuses one a hook changed, and asks for the changed input once more ([MODULE-24](../incidents/MODULE-24.md)) | free JavaScript in the human's browser is a way to do anything |
| D4 | **A width is measured in a hidden frame** of that width, so the human's window keeps its size and widths below Chrome's smallest window work too. Hover and focus are measured in the window as it is | seen in a trial: at 375 the page gave its mobile values |
| D5 | **A hook records what the page answered**, in `measured.jsonl` in the task folder, where no child may write. The CLI compares it with the Values table: a row the page contradicts cannot pass, "measured" without a record is rejected, and a row the page confirms needs no code quote | the model names the element; it never reports the number on its word |
| D6 | **Measurements from before the coder's last change do not count** | a fix round changes the page |
| D7 | **Zones start above the size of a small plan** (more than 3 files or 5 steps), in the first test round of a route with a coder. **UX** (`--part ux`, sonnet) when the brief has a page and the plan touches styles or markup: it measures the table and tests states, keyboard, contrast and overflow. **Styleguide** (`--part style`, haiku) when the owner has one. **Code** stays with the senior tester and the junior testers of a split plan (module 18) | below that size one tester is cheaper; zones reuse the junior testers' machinery |
| D8 | **A zone's failure stands**: the senior reports `fail` and names each failed id under Failures | as D7 of module 18 |
| D9 | **A junior tester's rejected report goes back to that tester**, with the reason in its brief, up to three times; then the human. Its rejections raise only its own model. The briefs say "write your output file first" where they said "do not write a report file" | three real auto runs stopped because a junior on haiku took that sentence for its `test-report-1.md` ([MODULE-18](../incidents/MODULE-18.md)) |
| D10 | Fix rounds use one tester, as before. It has the browser too | a fix touches few files |

## What it cannot do

- Whether the selector is the element the table means is the tester's judgement. The record keeps the selector and how many elements match, so it can be checked.
- A page in a hidden frame loads anew: a state reached by clicking is not there. A page that refuses frames (`X-Frame-Options: DENY`) is measured only at the window's own width.
- Clicks are out: a menu that opens on click stays for the human.
- A running page of another copy of the project measures the wrong code. The tester first looks for something the change added.

## Files this module adds or changes

- `plugins/family/lib/measure.py` (new): the form of a call, the script, the record.
- `plugins/family/hooks/measure_hook.py` (new), `hooks.json`, `write_guard.py`; `plugins/family/lib/roles.py`: what the tester may do in the browser. Protected files, changed by the owner's decision.
- `plugins/family/lib/values.py`: the page's answer against the table.
- `plugins/family/bin/family`: the zones, the retry of a junior tester, the notes in the briefs.
- `plugins/family/agents/*.md`, `plugins/family/skills/mom/SKILL.md`, templates `brief.md` (Page), `child-brief.md`, `test-report.md`, `test-report-zone.md` (new).
- `scripts/test_measure.py` (new), `scripts/test_write_guard.py`, `scripts/test_family_cli.py`, `scripts/check.sh`.

## Done when

- [x] the guard lets the tester open only pages of this machine, press only Tab and run only the measuring script
- [x] a row the page contradicts cannot pass, a "measured" without a record is rejected, and a measurement from before the last fix does not count
- [x] a small plan has one tester; a bigger one has the zones that apply, and a zone's failure stands
- [x] a junior tester's rejected report comes back to it with the reason, and the third one in a row goes to the human
- [x] `scripts/check.sh` passes
- [x] three planted faults, one per zone, are each found by their own tester in one round
- [ ] on a real task the guard's replacement of `measure(…)` runs in Claude Code and the hook records the answer (the first live run, 2026-12-23, showed that auto mode refuses it; the fix is to be seen live)

The planted faults were tried on 2026-12-23 in a throwaway project: a heading's space overridden by a stronger rule and a link without a visible focus (UX), an `any` (styleguide), a number without its comma (the senior). Each tester found its own and only its own, and the CLI took the reports. The hooks of a branch do not run in a session, so there the page itself checked the call, ran the script of `lib/measure.py` and passed its answer to `measure_hook.py`.

## Out of scope

- Clicking through a flow, forms, logins.
- Comparing screenshots with Figma pixel by pixel.
- Reviewer zones and a judge for the coder's disputes: module 25.
