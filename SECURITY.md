# Security policy

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## Supported versions

Only the latest release and `main` get fixes. Grantees install from `main`, so a fix reaches them on their next update.

## What counts as a vulnerability

The family runs agents that edit code and run commands on your machine, so its boundaries matter. Report anything that lets:

- a `family:*` child write outside the paths of its role, run a command that is not in `.family/stack.md` or read-only git, or use the browser outside its role: the designer only reads Figma, the tester opens only pages of this machine, clicks and types there as their user does (no drag, no right click, no key held with Cmd, Ctrl or Alt) and measures them with the family's own script;
- a `family:*` child pass on a value from the project's `.env*` files as it stands there (split or encoded values are a known limit);
- the family start without a valid permission ID, on a machine the ID does not list, or from a modified copy;
- a trace, an inbox note or an improvement proposal carry file contents, command arguments, secrets or, from a grantee, project names and paths;
- a child change the family's protected files in its own repo.

The command guard is a guard, not a sandbox: the commands it allows run the project's own code. That is by design and not a vulnerability on its own.

## How to report

Email andrii.shaposhnikov.dev@gmail.com with "Security" in the subject: what you did, what happened, and the version or commit. Please do not open a public issue for a vulnerability. You get an answer within a week; a fix is released on `main` and noted in the [changelog](CHANGELOG.md).
