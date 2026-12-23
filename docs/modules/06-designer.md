# Module 6 — Designer

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built; the Figma run is checked on real data (v0)** · Branch: `module/06-designer`

## Goal

The designer reads a Figma frame in Dev Mode, in the human's own Chrome through Claude in Chrome, and writes `design/design.md` and `design/tokens.json` so exactly that the coder builds the screen 1:1, with no hardcoded value where a token exists. No Figma MCP server: it is paid and rate-limited.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | The designer's tools are Read, Grep, Glob, Write, Edit, `ToolSearch` (the Chrome tools are deferred) and the Claude in Chrome tools it needs: tabs (create, close, context), navigate, `get_page_text`, `read_page`, `find`, `computer` (for zoom) | the Inspect panel is text; screenshots only when text is not enough |
| D2 | **Read-only in Figma, enforced by the guard**: the hook now also sees `mcp__claude-in-chrome__*`. Only the designer may use them; `navigate` opens only figma.com; `computer` allows only screenshot, zoom, scroll, scroll_to and hover (no clicks, typing or keys); other Chrome tools are refused. Layers are selected through `node-id` links. A sign-in page or missing browser tools → `blocked` | the Figma session is the human's; `tools:` is the permission boundary, and `computer` alone could click |
| D3 | `tokens.json` is **W3C DTCG**: an object of groups; every token has `$value` and a `$type` (its own or its group's), and an alias (`{color.primary}`) takes its target's type. The CLI rejects a non-object, a file with no token, and a bare value (`"primary": "#0d6efd"`) as untyped | one format the coder and other tools read |
| D4 | `design.md` has **Source, Component tree, States, Values (module 31), Assets, Token mapping, For the tester**. Source must name a Figma link with `node-id`; **every token is mapped** (by its exact name, not a longer one) to a project token from `stack.md` or marked `new` | the mapping is what lets the coder avoid hardcoded values |
| D5 | **No PNG screenshots in v0**: a subagent cannot save the images it sees. "For the tester" gives the links to compare with instead | `design/screens/` comes when the tools allow saving them |
| D6 | The designer gets `stack.md` in its brief | it maps onto the project's tokens and components |

## Files this module adds or changes

```
plugins/family/
  agents/designer.md                    the real designer (Claude in Chrome tools)
  agents/improver.md                    its own colour (the designer keeps purple)
  lib/roles.py                          + design.md sections
  bin/family                            + design check, DTCG token check, the designer's brief notes, stack.md for the designer
  lib/roles.py, hooks/write_guard.py, hooks.json   + the browser guard: Claude in Chrome for the designer, read-only, figma.com only
  skills/mom/templates/design.md        the structure above
  skills/mom/templates/tokens.json      DTCG
scripts/test_family_cli.py              + design checks
docs/modules/06-designer.md             this file
```

## Done when

**Unit tests (run by `check.sh`):**
- [x] `report` rejects a design without a section, without a Figma `node-id` link, without `tokens.json`, with invalid JSON, a non-object, no token, an untyped or bare-value token, and an unmapped token (a longer name does not count); it accepts a complete design and an alias
- [x] the browser guard lets only the designer read Figma: figma.com only, no clicks, typing, keys, forms or scripts

**Live (v0: checked on real data):**
- [ ] whether a subagent can use the Claude in Chrome tools (if not, the designer reports `blocked` and the human pastes the Inspect panel into the brief)
- [ ] whether a `node-id` link opens Dev Mode on the right layer
- [ ] the coder builds a screen 1:1 with no hardcoded value where a token exists
