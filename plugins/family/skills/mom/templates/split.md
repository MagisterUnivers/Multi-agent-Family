# Split: <task title>

## Contracts
<!-- The shared code you wrote before any part starts: every file more than one part needs (types, interfaces, token
     names, hook and component signatures, shared helpers). One line per file: what it declares. Parts use the
     contracts as they are and never change them. "none" when the parts share nothing.
     A file one part builds, whose exports the others need now: `- stub: `<path>` — <what it exports>`. You write the
     exports with an empty body; the one part that names the file builds the body.
     A contract the plan's Files do not have: say in its line why more than one part needs it. A file you made and do not
     need: `- delete: `<path>``; the family takes it back. -->
- `<path>` — <what it declares>

## Shared
<!-- Files several parts add to: a stylesheet, a barrel, an index. No part edits them: each writes its additions to
     coder/shared-<n>.md, and you add them when you join the parts. "none" when there are none. -->
- none

## Parts
<!-- One line per part: the plan requirements it serves, what it builds, its files. Two or more parts; every file of the
     plan's Files is in exactly one part, the contracts or Shared; no part needs another part's code, only the contracts.
     When the plan does not cut (its pieces wait for each other), write "none — <why>" instead and no contract. -->
- Part 1 (R1): <what> — files: `<path>`, `<path>`, `<path>`
- Part 2 (R2): <what> — files: `<path>`, `<path>`, `<path>`

## Old failures
<!-- Only when your brief asks for it: what lint, type-check or tests already failed before your first change, one line each:
     - `<command>` — `<file or test>` — <what it says>. "none" when nothing did. Leave the section out otherwise. -->
