# Test report: <task title>

## Commands
<!-- Every command from stack.md you ran (lint, type-check, test, build), exactly as run. For tests, Result says how many
     ran: `12 tests passed`. `0 tests` or no output is no pass. What the brief lists as failed before the task is named
     here, `28 passed, 1 failed before the task`, and not under Failures. -->
| Command | Exit | Result |
|---|---|---|

## Requirements
<!-- One line per requirement of the plan, using its Checks: the id, then pass | fail | not checked, then how. -->
- R1 — pass — <how it was proved>

## Values
<!-- Only when the brief names a Values table: every row but the `unchanged` ones. `measured` when the page gave the
     row's whole value at every width it names, otherwise the code that says so, copied word for word from that file. The page
     answered nothing at all, and the row failed there before: `not checked — not measured: <why>`. A row with
     several places measured as `V5a`, `V5b` is one line, `V5`, or one for each. Leave the section out without a table. -->
- V1 — pass — measured
- V2 — pass — `<path>:<line>` — `<the code there>` = <the value>

## In the browser
<!-- What you checked in the running app and what you pressed there, "not needed", `not measured — <why>`, or "for the human: <steps>". Against the links in design/design.md's "For the tester" when the task has a design. -->

## Conflicts
<!-- Only when the plan, or a decision in brief.md, itself asks for what a rule of the styleguide forbids. One line each, no
     failure: `- S-TS-01 — conflict — plan: "<the plan's words that ask for it>" — <why the rule forbids it>`.
     Leave the section out without one. -->

## Remarks
<!-- Only when there is one: what looks wrong and fails none of your checks, after you followed it to what the user gets.
     One line each, with file:line and what happens. One that breaks a requirement, a criterion or the brief is a failure,
     not a remark. Leave the section out without one. -->

## Failures
<!-- For the coder: what fails, where (file:line or command output), how to reproduce. "none" when it passes. A fault
     that breaks no requirement but is plainly wrong goes here too. -->
- none

## Verdict
pass
