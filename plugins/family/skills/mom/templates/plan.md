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
     Every AC is covered by at least one requirement. One that comes from a decision of the human
     names it: - R2 (D1) <requirement>. One the brief clearly implies but does not state: - R3 (implied) <requirement>. -->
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

## Values
<!-- Every visual value this task adds or changes, one row each, or `none — <why no visual value changes>`. Leave
     the section out when a designer runs. No `|` inside a cell. At: the width, several with commas, or all.
     Every element says its `space above` and `space below` (`none` when there is none), or `spacing | all | unchanged`.
     Elements whose space the other rows already give (inside a row with its gap) take one row together:
     `everything else | spacing | all | none beyond the rows above | the plan` (the one row that needs no source).
     Source, the first that has the value: the brief (AC1: "<its words>", brief: "<its words>"), Figma (figma <node-id>:
     "<the Inspect text>"), the code today (`<path>:<line>`, a quote of it may follow), the human's decision (D1), a row with the same value (V1).
     A value of several parts may take a source for each, with `;` between: together they have to give the whole value.
     With a design or a style table the code today proves only what stays as it is: the space next to a new element, or to a
     new neighbour, is not there yet. Without one a new element takes the values of the nearest component the project has, or
     its global style: `<path>:<line>` "<the code>" (as <that component>). A remark in brackets may follow any source.
     An element that stands in several places names them: `refusal reason (card; order page; mechanic list)`.
     The quote names what the value belongs to ("Heading 40px", never "40px"), with the value as you write it: no
     conversion. The style table leaves something out: that is not "unchanged", read the next source. Two sources differ:
     the first wins, and the source cell ends with
     `; conflict: figma <node-id>: "<the other value>"`. No source has it: report needs-human and ask, never guess. -->
| # | Element | Property | At | Value | Source |
|---|---|---|---|---|---|
| V1 | <heading> | space below | <1440> | <16px> | figma <12:34>: "<gap: 16px>" |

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
| `<path>` | <new, edit, delete: what; a token stylesheet edited in class rules only: edit, no token change: what> | 1 |

## Risks
- <risk> → <how the plan limits it>

## Checks
<!-- On a page of this machine the tester reads, measures, clicks, types and presses keys, with made-up data. A press that
     pays, sends something out of this machine for real or deletes for good, and a drag, is `for the human: <steps, and what
     they should see>`. -->
| Requirement | Step | How the tester proves it |
|---|---|---|
| R1 | 1 | <command, test or what to look at in the browser> |

## Quality
<!-- The family's own criteria for this task, beyond the ticket's: what it must keep by the styleguide, the project's rules,
     the Reuse table and the maps. One per line. The coder keeps them, the reviewer judges them; never the tester. -->
- Q1 <e.g. the colour comes from a design token, nothing hard-coded>
