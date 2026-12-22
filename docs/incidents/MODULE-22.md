# MODULE-22 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-22 — Two improvements started in the same second share one key, so dropping the second reopens the first one's notes

- **Status:** resolved
- **Opened:** 2026-12-22 12:53 · **Resolved:** 2026-12-22 12:53
- **Branch:** `module/22-improver-forgets`
- **Symptom:** CI of PR 31 failed in test_a_merged_improvement_closes_its_notes_and_the_improver_forgets_it: a note whose improvement was merged was still open in the next improvement's inbox.md. The same test passes locally.
- **Context:** Module 22. The note's proposal key is `<task id>@<time to the second>`; the task id repeats after `family done`. GitHub's runner is fast enough to run both improvements within one second.
- **Cause:** The key that ties proposed notes to their improvement was `<task id>@<now()>`, and now() has a precision of one second. The task id is free again after `family done`, so two improvements started within one second got the same key. `family done` on the second then reopened the first one's notes. Only a fast machine shows it, which is why CI failed and local runs passed.
- **Fix:** The key now ends in 8 random bytes instead of the time. A regression test freezes now() and fails without the fix.
- **Files:** `plugins/family/bin/family`, `scripts/test_family_cli.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
