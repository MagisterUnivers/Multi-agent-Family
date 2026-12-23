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
