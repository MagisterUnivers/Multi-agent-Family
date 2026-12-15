# Contributing

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Multi-agent Family is proprietary. It is public so that people can read it and ask to use it, not as an open-source project: no one may copy, change or redistribute it without a written permission.

## What you can do

- **Ask for permission** to use or adapt it: [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml).
- **Report a bug** in the family itself (a child that misread a clear brief, a guard that refused a command it should allow, a report check that was wrong): [open a bug report](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=bug-report.yml). Leave out code, names and paths of your project.
- **Send an improvement proposal**: with a permission ID, `/family:mom improve` turns the family's failures on your machine into an issue draft for the owner. Paste it into a new issue.
- **Report a vulnerability** privately, as [SECURITY.md](SECURITY.md) says.

Pull requests from outside are not merged without a prior written agreement in an issue. The owner builds accepted proposals himself.

## How the owner works on it

- One module is one branch (`module/NN-name`) and one pull request into `main`. The module's spec in `docs/modules/` comes first.
- Commits by semantic blocks: `type(scope): summary`, with a body that says why.
- `scripts/check.sh` passes before every commit; it runs the unit tests.
- The plugin is signed (`scripts/sign-release.sh`) as the last commit of every branch, and CI refuses an unsigned change on `main`.

The full rules are in [CLAUDE.md](CLAUDE.md).
