# Module 9 — The styleguide

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/09-styleguide`

## Goal

One shared base of code rules: the coder writes by it, the reviewer checks it and names the rule it cites, the tester runs the checks it can, and every new rule a reviewer finds lands in a list of candidates, so the base keeps learning.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | The styleguide is a **personal file outside every repo**: `<permission folder>/styleguide/styleguide.md` (default `~/.claude/family/styleguide/`). The family repo ships none and no template of its rules | it is learned from the owner's work PRs and rule files: employers' code and rules never enter this public repo; a grantee keeps their own |
| D2 | **Precedence: the styleguide is the base.** Where it covers a topic it wins over the project's instruction files (`CLAUDE.md`, `AGENTS.md`, `.cursor/rules`); the children read those only for what it does not cover (commands, architecture, domain). The project's lint and format configs still run. The styleguide has no open conflicts: where projects really differ it carries rules tagged with the project | the owner collected the projects' rules, decided their conflicts and trained the guide on two rounds of review threads: it is the one source, and a rule file that lags behind must not pull the coder back |
| D3 | The coder, the tester and the reviewer get the styleguide in their brief when it exists, with the precedence line. The planner and the designer do not | the three that write or check code need it; the others would spend tokens on it |
| D4 | The coder writes by it. A rule broken on purpose is a deviation: `changes.md` names it with its ID and why | the reviewer then sees a decision, not a slip |
| D5 | A reviewer finding with severity `rule` **names its rule**: a styleguide ID (`S-TS-01`) or the project's rule file (`AGENTS.md`, `eslint.config.mjs`, …). The CLI rejects a `rule` finding that names neither | a rule finding the coder cannot look up is an opinion |
| D6 | The tester runs the styleguide's **Check** lines that are a `stack.md` command or read-only git, and `git grep` is now read-only git (without `-O` / `--open-files-in-pager`, which runs a program). A broken rule goes under Failures with its ID | most checks are a grep over the diff; pipes stay refused, so a check that needs one is the reviewer's |
| D7 | **Learning feed**: when a review is accepted, every `rule` finding that cites no styleguide ID becomes a sighting in `<styleguide folder>/candidates.md` (date, the finding, the rule file it cites). The CLI only appends; promoting a candidate to a rule follows `learning-plan.md` and is the owner's | the reviewer meets rules the styleguide does not have yet; this is where they are kept until they repeat |
| D8 | Without a styleguide nothing changes: no brief line, no candidates file | the family works for anyone without one |
| D9 | **Project tags.** The styleguide's `## Projects` table maps a tag to a repository folder (`| \`insp\` | \`inspirato-public-hygraph\` |`). The brief names this project's tag; the children apply untagged rules and the ones with that tag, and skip rules tagged for other projects. No tag: untagged rules only | two projects may need opposite rules (`return undefined;` vs `return;`): a tag says which one is this project's |

## Files this module adds or changes

```
plugins/family/
  bin/family                            + styleguide in the coder, tester and reviewer briefs; rule findings must name
                                          their rule; candidates.md sightings
  lib/roles.py                          + git grep as read-only git, without -O
  agents/coder.md, tester.md, reviewer.md   + how each uses the styleguide
  skills/mom/templates/review.md        + a rule finding names its rule
scripts/test_family_cli.py, test_write_guard.py   + the tests below
docs/modules/09-styleguide.md           this file
ROADMAP.md, README.md, CHANGELOG.md     module 9
```

## Done when

- [x] with a styleguide, the coder's, tester's and reviewer's briefs list it with the precedence line (the styleguide wins) and this project's tag, or say it has none; the planner's and designer's do not; without one, no brief mentions it
- [x] a `rule` finding without a styleguide ID or a rule file is rejected; with either it is accepted
- [x] an accepted review appends its uncited `rule` findings to `candidates.md`, and nothing without a styleguide
- [x] `git grep` runs for the checking roles; `git grep -O…` and `--open-files-in-pager` are refused
- [ ] live: a real task where the reviewer cites styleguide IDs and the coder fixes them

## Out of scope

- Writing or promoting rules automatically: the owner does it by `learning-plan.md`.
- Reading review threads from Bitbucket or GitHub: the next learning pass is run by hand on a chunk of PRs.
