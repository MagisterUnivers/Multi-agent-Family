# MODULE-10 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-22 — In check-fix and review-fix the check before the coder already counts as a fix round

- **Status:** resolved
- **Opened:** 2026-12-22 23:44 · **Resolved:** 2026-12-22 23:46
- **Branch:** `fix/check-before-coder`
- **Symptom:** The coder's first run in these modes is "round 1": it runs on opus instead of sonnet, and the human is asked after two coder runs, while fix and full allow three.
- **Context:** Any route with a checker before the coder. Reproduced in a throwaway project on main at 35ca808: tester fail -> round 1, next: coder on opus.
- **Cause:** cmd_report raised round on every fail or changes verdict when the route had a coder, also on the verdict of a checker that stands before the coder. model_for adds round to the coder's model step, so the first fix ran on opus, and one of the two fix rounds was spent before any fix. The flow audit counted the same verdict as a fix round against the coder.
- **Fix:** A checker before the coder hands the task on without raising round. The audit counts a verdict as a fix round only after the coder has worked. The coder's prompt names the check's report as input before its first work too.
- **Files:** `plugins/family/bin/family`, `plugins/family/agents/coder.md`, `scripts/test_family_cli.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
