# Plan: <title>

## Context
<!-- What you read before planning, and what of it shapes this plan. Read-only, in this order. -->
- Repository: <name, what it is>
- Rules: <rule files read (CLAUDE.md, AGENTS.md, .cursor/rules/…) and the rules that apply here>
- Styleguide: <the rule IDs that shape this plan, or none>
- Design system: <the tokens, styles and shared components this task touches, from the files design-system.md names>
- Content: <the CMS models, queries, fragments and blocks this task touches, from the files content.md names, or none>

## Requirements
<!-- One checkable requirement per line, citing the brief's acceptance criteria it covers: - R1 (AC1, AC2) <requirement>.
     Every AC is covered by at least one requirement. One the brief clearly implies but does not state: - R3 (implied) <requirement>. -->
- R1 (AC1) <requirement>

## Out of scope
<!-- What this task does not do. Declared before anything is planned. -->
- <not done here>

## Reuse
<!-- One row per thing the task needs. Action: reuse, extend, create or delete. Shared: yes for design tokens, theme or
     global styles, a shared component's API, the CMS schema or a shared query or fragment, a dependency, an export others
     use. A shared row that is not reuse needs the human's decision from brief.md (D1, D2, …); ask before you plan it.
     A row that changes a token or dependency file names that file in backticks in Found.
     Decided: D<n> for the human, planner for a row only this task uses. -->
| Need | Found | Action | Shared | Decided |
|---|---|---|---|---|
| <a CTA button> | `<path>`: <what exists> | reuse | yes | planner |

## Options
<!-- Two or three real ways to do it, two or three lines each. One option only for a trivial task, with one line on why there is no alternative. -->
### A. <name>
<how>
- Performance: <effect on load, render, bundle, runtime>
- Readability: <how easy the result is to read>
- Maintainability: <how easy it is to change later; new dependencies>
- Fit: <with stack.md and its style policy>

### B. <name>
<how>
- Performance:
- Readability:
- Maintainability:
- Fit:

## Decision
<The option, why it wins, why each other one loses.>

## Steps
1. <what> — files: `<path>` — covers R1 (every step covers at least one requirement)
   Done when: <what is true after this step>

## Files
| File | Change | Step |
|---|---|---|
| `<path>` | <new, edit, delete: what> | 1 |

## Risks
- <risk> → <how the plan limits it>

## Checks
| Requirement | Step | How the tester proves it |
|---|---|---|
| R1 | 1 | <command, test or what to look at in the browser> |

## Quality
<!-- The family's own criteria for this task, beyond the ticket's: what it must keep by the styleguide, the project's rules,
     the Reuse table and the maps. One per line. The coder keeps them, the reviewer judges them; never the tester. -->
- Q1 <e.g. the colour comes from a design token, nothing hard-coded>

## Parts
<!-- Only for a big plan whose pieces share no file and do not wait for each other; delete the section otherwise.
     Each part is built by its own coder at the same time. -->
- Part 1: <what> — steps 1, 2 — files: `<path>`, `<path>`, `<path>`
- Part 2: <what> — steps 3, 4 — files: `<path>`, `<path>`, `<path>`
