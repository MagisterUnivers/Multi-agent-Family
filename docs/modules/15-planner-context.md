# Module 15 — Planner context: every plan starts from the repository it is for

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/15-planner-context`

## Goal

The planner plans within the project's stack and reads the code near the change, but it does not know the project's own rules, its design system or how its pages are composed from the CMS. It decides by itself what to reuse and what to create. It asks the human only when the brief leaves something open, never when the code lacks something.

Example: on ER's public Hygraph site there is no red CTA, and a ticket asks for one. Today the planner most likely plans a new token or a hard-coded colour on its own. The reviewer catches it only after the coder wrote it, or no one catches it. A new token needs the designer's approval; a hard-coded colour breaks the styleguide. That choice belongs to the human, before the plan.

So the order is: the ticket, which repository it is, its rules, its design system and content, what already exists. Only then the plan.

## Decisions

The owner's review of the first draft is in the "Why" column.

| # | Decision | Why |
|---|---|---|
| D1 | **Context first.** Before planning, the planner reads in this order: the brief, the repository's rule files (`CLAUDE.md`, `AGENTS.md`, `.cursor/rules/`, `CONTRIBUTING.md`, nested ones near the change), the styleguide with the project's tag, the design system and the content layer (D3), and the code near the change. All read-only. The plan's first section, **Context**, names what it read and what shaped the plan | the owner: get the ticket, know which repository, read it and its rules, and only then plan; without that the plans are chaos |
| D2 | **The planner gets the styleguide**, like the coder, the tester and the reviewer: the untagged rules and those of the project's tag | rules such as "no token for one page" decide the plan, not only the code |
| D3 | **Project maps, one file each**, in `.family/project/`: `rules.md` (where the rule files are and what each covers), `design-system.md` (tokens, theme and global styles, shared components, icons and fonts), `content.md` (the CMS, where its schema types, queries and fragments live, how a page is composed from its blocks). A map says **where** to look, never the values: the planner opens the files it names for every task. A project without a CMS says `none`. `.family/stack.md` stays where it is: the command guard reads it | the owner: split them, one file is harder to read for both him and the model. Values change with every design update; where they live rarely does |
| D4 | **A map is current while every path it names exists.** The brief says, for each map, whether it is current, missing or stale (with the missing paths). The planner writes a missing or stale map, and may correct a current one that it finds incomplete | no fingerprint to keep: a moved folder is the change that makes a map wrong |
| D5 | **The CMS from the code only.** The planner reads the schema types, queries, fragments and the block renderer in the repository. It never fetches the CMS's live schema or content | the owner: no tokens spent on fetching the structure; the code shows how pages are composed |
| D6 | **A Reuse table in every plan.** One row per thing the task needs: what exists and where, the action (`reuse`, `extend`, `create`, `delete`), whether it is **shared** (design tokens, theme or global styles, a shared component's API, the CMS schema or a shared query or fragment, a dependency, an existing export others use), and who decided | the owner: decide reuse, extend or create with Mom or the human, so nothing is duplicated, deleted or broken that should not be |
| D7 | **The human decides every shared change.** A shared row that is not `reuse` needs a decision `D<n>` from `brief.md`'s **Decisions**. Before planning it, the planner reports `needs-human` and writes its questions to `planner/questions.md`: each question with its options, the one it recommends first, and `Other` last (for the red CTA: an existing colour, a new token after the designer agrees, a one-off hard-coded colour (not recommended), other). Mom asks the human, writes the answers into **Decisions**, and the planner runs again. Non-shared rows (a new component inside the feature's folder) are Mom's: she shows them with the plan's Decision and Out of scope, as before | critical choices go to the human; small ones do not stop the run |
| D8 | **The CLI enforces D7.** `family report` rejects a plan whose shared row has no decision, or names one that `brief.md` lacks, and a plan whose Files edit a token file the design map names or a dependency manifest (`package.json`, the lock files) without such a row. The rejection is never waived: the planner must ask | the owner wants the planner to stay inside its task; a prompt alone does not keep a model from deciding "a small colour" by itself |
| D9 | **No limit on questions.** The planner asks every question the task needs, in `planner/questions.md`, not three at most in its summary | the owner: a hard task may need many answers; asking is right |
| D10 | **Every step serves a requirement.** Each numbered step names the requirements it covers (`covers R1`); a step without one is outside the task and the plan is rejected | the planner must not go beyond its task |
| D11 | Map inputs for the other children: the designer gets `design-system.md` (it maps Figma tokens onto the project's), the coder gets `design-system.md` and `content.md` | the coder should not come back with "I do not know this token": one map read is cheaper than a lost round |

## Files this module adds or changes

- `plugins/family/agents/planner.md`: the Context step, the maps, the Reuse table, questions to the human.
- `plugins/family/skills/mom/templates/`: `plan.md` (Context, Reuse), `brief.md` (Decisions), `questions.md`, and `project-rules.md`, `project-design-system.md`, `project-content.md` for the maps.
- `plugins/family/lib/roles.py`: the planner may write `.family/project/*.md`; the maps' sections; the plan's new sections.
- `plugins/family/bin/family`: the maps' state in the planner's brief, the styleguide for the planner, the Reuse and steps checks, the questions check, the maps for the designer and the coder.
- `plugins/family/skills/mom/SKILL.md`: the planner's questions and the Decisions in the brief.
- `plugins/family/agents/designer.md`, `coder.md`: read the maps.
- `scripts/test_family_cli.py`, `scripts/test_write_guard.py`; `README.md`, `ROADMAP.md`, `CHANGELOG.md`.

## Done when

- [x] the planner's brief lists the styleguide and the state of each map (current, missing, stale with its missing paths)
- [x] the planner may write the maps and nothing else in `.family/project/`
- [x] a plan without Context or Reuse, a step without a requirement, or a shared change without the human's decision is rejected, and that rejection is never waived
- [x] a plan that edits a token file or `package.json` needs a shared row with a decision
- [x] a planner's `needs-human` carries its questions in `planner/questions.md`; after the answers are in **Decisions**, `family resume` runs the planner again
- [x] the designer and the coder get the maps they need
- [x] `scripts/check.sh` passes

## Out of scope

- Fetching the CMS's live schema or content (D5).
- Values in the maps: they say where to look (D3).
- Checking from the code that a component is shared: the planner marks it, the human sees it in the questions and the plan.
