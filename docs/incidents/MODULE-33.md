# MODULE-33 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-23 — The memory of Figma links keeps one link per frame and drops the links to its layers

- **Status:** resolved
- **Opened:** 2026-12-23 17:32 · **Resolved:** 2026-12-23 17:32
- **Branch:** `fix/figma-layer-links`
- **Symptom:** .family/figma-links.md keeps only the last link of each node-id. The links to the layers of a component share its node-id and differ only in sublayer-id, so 20 layer links are lost and the frame's own link is overwritten by the last layer's.
- **Context:** Found while preparing the second lab-1 trial, by running remember_links() on the first trial's brief. No child has used the file yet.
- **Cause:** remember_links() told links apart by file and node-id only. The layers of a component share the node-id of the frame and differ in sublayer-id. The tests used a different node-id for every link.
- **Fix:** A link is told apart by file, node-id and sublayer-id. A line such as `Desktop:` above a list of links is kept with each of them, and what the designer calls a link wins over the brief's words. A test with several layers of one frame covers it.
- **Files:** `plugins/family/bin/family`, `scripts/test_family_cli.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
