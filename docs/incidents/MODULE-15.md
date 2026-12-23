# MODULE-15 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-23 — A right design-system map is rejected: a file named after its folder and a module name are taken for missing paths

- **Status:** resolved
- **Opened:** 2026-12-23 15:03 · **Resolved:** 2026-12-23 17:03
- **Branch:** `module/33-clear-rules`
- **Symptom:** .family/project/design-system.md names paths that do not exist: Section.tsx, Wrapper.tsx, Cta.tsx, next/font/local. The map says "`src/components/ui/`: `Section.tsx`, `Wrapper.tsx`, `Cta.tsx`", all three exist there, and `next/font/local` is an import from a package, not a path of the project.
- **Context:** Full route trial on lab-1, 2026-12-23: the planner's first report was rejected for this alone and the planner ran a second time on opus. The check is map_state() in plugins/family/bin/family.
- **Cause:** The map check looked for every backticked path literally: a file written after its folder on the same line and an import of an installed package (`next/font/local`) counted as missing files. Any `<…>` counted as a placeholder of the template, so a `<main>` tag did too. It also stopped at the first faulty map.
- **Fix:** A path may follow its folder on the line, an import of a package in package.json is no path, only the template's own words are placeholders, and all faults of the maps come in one rejection. Tests in scripts/test_family_cli.py.
- **Files:** `plugins/family/bin/family`, `scripts/test_family_cli.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
