# Module 29 — Accountability: a leak has a name, and no single edit switches the license off

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built** · Branch: `module/29-accountability`

## Goal

The repository is public, so nothing here hides the code. Two things can still be better:

1. **A leak has a name.** When a permission file or a screenshot of a run turns up somewhere, the owner finds the person it was issued to, revokes it and writes to them.
2. **No single edit switches the license off.** The spawn hook, the write guard and the CLI all ask one function, `gate.check()`. Changing that function used to change all three.

This is a deterrent and a source of evidence, as module 00b says. It does not stop someone who is ready to change every check.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The registry is the ledger.** `scripts/issue-permission.sh` already records every ID with its grantee, scope, dates and machines in `~/.family-owner/registry.tsv`. It gains `--email` and `--notes`; an older registry gets the two columns and keeps its rows | a second file with the same people in it would drift from the first, and is one more place with personal data |
| D2 | **Email and notes never go into the permission** | the permission file travels; the registry does not leave the owner's machine |
| D3 | **The mark is the signed permission itself**, and the line `licensed to <grantee> (<id>, <scope>)` at every start and in every task brief. Nothing is added to the grantee's code, traces or inbox | the identity cannot be removed without breaking the signature. A mark in the grantee's own files would put their name into their repositories |
| D4 | **`fingerprint()`**: 8 hex characters of the ID's hash, for the owner's local logs | short and stable. It is a label, not a secret: IDs are few, so anyone can hash them all |
| D5 | **A runbook for a leak**: [leak-response](../runbooks/leak-response.md) | in the moment, a list is better than memory |
| D6 | **The write guard and the CLI each check again, with their own code.** `independent_check()` repeats the whole permission check. `second_look()` repeats the signature check. Neither calls anything in `gate.py`, and both run after it, not instead of it | whoever changes `gate.check()` still meets two other checks. The repetition is the point: do not merge them |
| D7 | **The checks watch each other.** The guard compares `gate.py`, `bin/family` and `hooks.json` with the signed manifest; the CLI compares `gate.py`, `write_guard.py` and `hooks.json`. The gate compares every file, as before | a check that compares its own file proves nothing: whoever changed it can remove the comparison too |
| D8 | **The owner's key is pinned** in both second checks, as the hash of `security/allowed_signers` | every check reads that one file. With another key in it, someone could sign their own permission and manifest, and all three checks would agree |
| D9 | **The owner's scope skips the file comparison**, as in the gate | the owner works on a copy whose files change all the time |
| D10 | **The only answer is a refusal** with the reason and how to ask. A check that cannot run refuses too | the family never damages anything (module 00b) |

## What it costs

Every write or command of a child, and every `family` command, starts one or two more `ssh-keygen` processes: about 60 ms more per write or command (162 to 225 ms) and 40 ms per `family` command, measured on the owner's Mac.

When the owner's signing key changes, `security/allowed_signers` changes, and `OWNER_SIGNERS` in `hooks/write_guard.py` and `bin/family` must change with it. The unit tests stop at once when they do not match.

## Files this module adds or changes

- `plugins/family/hooks/write_guard.py`: `independent_check()`.
- `plugins/family/bin/family`: `second_look()`, asked by `require_gate()`.
- `plugins/family/security/gate.py`: `fingerprint()`.
- `scripts/issue-permission.sh`: `--email`, `--notes`, the two registry columns; values with a tab or a new line are refused.
- `docs/runbooks/leak-response.md` (new).
- `scripts/testkit.py`, `scripts/test_gate.py`, `scripts/test_write_guard.py`, `scripts/test_family_cli.py`.
- `README.md`, `ROADMAP.md`, `CHANGELOG.md`, `CLAUDE.md`, `docs/modules/00b-permission-gate.md`.

## Done when

- [x] with `gate.check()` switched off, the guard alone refuses a missing, foreign, edited, expired or revoked permission and one for another machine
- [x] with `gate.check()` switched off, the CLI alone refuses a missing or foreign permission
- [x] a changed `gate.py` is refused by the guard and by the CLI; a changed `bin/family` by the guard; a changed `write_guard.py` by the CLI
- [x] with someone else's key in `allowed_signers`, the gate alone passes and both second checks refuse
- [x] the owner's working copy still runs
- [x] a permission without its ID or grantee is refused; every start names the ID
- [x] an issued permission works, and its registry row holds the email and the notes; the permission does not
- [x] `scripts/check.sh` passes

## Out of scope

- Hiding or obfuscating the code: the repository shows how the family works.
- Marks in the grantee's own files (D3).
