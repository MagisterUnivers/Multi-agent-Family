# MODULE-24 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-23 — The tester's measure(...) never runs in auto mode

- **Status:** resolved
- **Opened:** 2026-12-23 13:01 · **Resolved:** 2026-12-23 13:04
- **Branch:** `fix/measure-auto-mode`
- **Symptom:** In a real session in auto mode every measure(...) call of the page's tester is denied, so all rows of the Values table, contrast and sideways scroll come back "not measured". First denial: "The server-side auto mode classifier gave no verdict for mcp__claude-in-chrome__javascript_tool: a hook changed this call's input after auto mode reviewed it". It asks to send the changed input once more; the write guard then refuses it: "family browser guard: ... the only JavaScript is measure(...)".
- **Context:** First live run of the tester zones, 2026-12-23, a small local Next.js project, Claude Code desktop in auto mode. The four retries of the tester were byte for byte the family's own script.
- **Cause:** The write guard replaces measure(...) by the family's script through updatedInput. In auto mode Claude Code reviews a call before the PreToolUse hooks run; a call that a hook changed after the review gets no verdict and is refused, and Claude Code asks to send the changed input once more. The guard knew only the form measure(...), so it refused its own script. Earlier trials did not see it: the hooks of a branch do not run in a session, and no live run in auto mode had been made.
- **Fix:** measure.parse() also reads the script a call became: it takes the rows and the width out of it and checks them as before. The guard always builds the script anew from them, and when the text is already that script, byte for byte, it lets the call through unchanged, so auto mode reviews exactly what runs. Any other JavaScript is still refused. The brief tells the page's tester to send the quoted input once more, exactly.
- **Files:** `plugins/family/lib/measure.py`, `plugins/family/hooks/write_guard.py`, `plugins/family/bin/family`, `scripts/test_measure.py`, `scripts/test_write_guard.py`, `docs/modules/24-tester-zones.md`, `CHANGELOG.md`
- **Notes:** Verified by unit tests and by replaying the six real calls of the live run through the fixed code. Still to be seen in a live session in auto mode, after the merge.
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78

## 2026-12-23 — A page measurement of many rows is lost: the browser tool cuts a text answer at 1,000 characters

- **Status:** resolved
- **Opened:** 2026-12-23 14:23 · **Resolved:** 2026-12-23 14:23
- **Branch:** `fix/conflict-quotes`
- **Symptom:** test-report.md: V1 says measured, but no measurement of it at 1440 confirms 44px (nine rows). The tester had measured them; the tool's answer ended in "[TRUNCATED: a string stops at 1,000 characters]", so the hook could not read it and recorded nothing, without a word.
- **Context:** Second round of the tester trials, 2026-12-23: three answers lost in two trials, each with about nine rows and selectors of 35 characters. The first round had shorter answers (908 characters) and lost none.
- **Cause:** The measuring script returned its answer as one JSON text. The browser tool cuts any text at 1,000 characters, which is about nine rows with real selectors. The cut text is no JSON, so the hook skipped it.
- **Fix:** The script returns an object. The tool prints an object in full and cuts only the single texts inside it.
- **Files:** `plugins/family/lib/measure.py`, `scripts/test_measure.py`
- **Notes:** Checked in Chrome with the script itself: 60 rows, the most one call may have, came back whole (6,298 characters of JSON). The hook reading such an answer in a real session is still to be seen in a trial after the merge.
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78

## 2026-12-23 — A right test report is rejected with 78 faults: one cause counted twice per row, and one value in two forms taken for two

- **Status:** resolved
- **Opened:** 2026-12-23 17:02 · **Resolved:** 2026-12-23 17:03
- **Branch:** `module/33-clear-rules`
- **Symptom:** The senior tester's report was rejected with 78 faults for 42 rows. 36 rows were counted twice ("says measured" and "passes without its proof"). Rows measured in full were not recognised: `1px solid rgb(17, 136, 204)` for `1px solid #1188CC`, `stretch` for `align-self: stretch`, a transparent background for `none`. Six rows were called contradicted because a distance between two elements had a border, a padding or centring in it (49px for 48px, 56.2px for none).
- **Context:** Trial lab-1, full route, 2026-12-23, a table of 103 values measured at 375, 768 and 1440. Cost: one more tester run on Opus.
- **Cause:** page_agrees() compared only a single number or hex colour, so other forms of the same value were "not confirmed". Every unconfirmed row that said `measured` got one fault there and a second one for the missing code. A distance between two elements was compared like a property, although borders, padding and centring count in it.
- **Fix:** Values are compared by meaning (rgb and hex, a declaration and its value, nothing drawn and `none`). A distance slightly over the table, or over `none`, needs proof by the property or the code instead of being a contradiction. One cause is one fault that lists its rows. The tester's brief says when `measured` is enough. Replay of the saved report: 78 faults became 1.
- **Files:** `plugins/family/lib/values.py`, `plugins/family/bin/family`, `plugins/family/agents/tester.md`, `plugins/family/skills/mom/templates/test-report.md`, `scripts/test_values.py`, `scripts/test_family_cli.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
