# MODULE-31 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-23 — A right Values table is rejected with 73 faults, all about how the rows are written

- **Status:** resolved
- **Opened:** 2026-12-23 15:26 · **Resolved:** 2026-12-23 17:03
- **Branch:** `module/33-clear-rules`
- **Symptom:** design.md rejected: "V21 has no source the family can check" for `D1: "On hover: border-accent"`; the same for two sources in one cell (`brief: "…"; figma 12:30 the same`, `D4: "…"; `src/app/globals.css:250``); "V41 cites V35, whose value is '16px', not '16px (V35, V36)'"; "V72 says 'outline, large', but its quote 'button (12:58; Variant Outline, Size Large)' does not"; "Values has no space above and no space below for section" although the row "padding top and bottom (space above and below the card)" is there.
- **Context:** Full route trial on lab-1, 2026-12-23: the designer's 77 rows hold the values that Figma's Dev Mode shows, and the designer had to run again on opus. The checks are source_fault() and coverage_faults() in plugins/family/lib/values.py. The rejected table is kept outside the repository.
- **Cause:** The check of the Values table knew one form of a source and compared text literally: several sources in one cell, a decision with its words, CSS told in words, an absence, and spacing said for both sides at once were all faults. A CSS declaration quoted for itself was refused as "only the value", and a helper table under Values was read as broken rows.
- **Fix:** lib/values.py reads those forms and stays strict about numbers, colours and false quotes; two sources with different numbers need `; conflict:`. Another table beside the values is a note. The designer's instructions and template say the rules. Replay of the saved tables: 73, 13, 12, 6 and 3 faults became 24, 1, 0, 4 and 0.
- **Files:** `plugins/family/lib/values.py`, `plugins/family/bin/family`, `plugins/family/agents/designer.md`, `plugins/family/skills/mom/templates/design.md`, `scripts/test_values.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
