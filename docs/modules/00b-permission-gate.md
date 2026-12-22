# Module 0b — Permission requests and the permission gate

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

Status: **built, signed, checked in a live session** · Branch: `chore/license` (PR #3, review "Part 1")

## Goal

From the owner's review of PR #3:

1. Permission requests reach the owner **by email**; the GitHub issue form stays as an extra way to ask.
2. The family **does not start without a permission ID** that the owner sends to the person he allows.
3. A changed or copy-pasted family is **detected, reported, and does not start**.

## What this can and cannot do

The plugin is plain text that runs on someone else's machine. A determined person can delete the checks. So the gate is a **deterrent and a source of evidence**; the license is what protects the project legally.

- It stops the family from running for anyone without a valid permission, and on any installed copy whose files were changed.
- It names exactly which files changed, and ties every task the family runs to a permission ID.
- It cannot see prompts copied out of the plugin into someone's own `~/.claude`; the hooks travel with the plugin, not with copied text. The ownership marker in every prompt (D8) is what makes such a copy recognisable.
- No telemetry: nothing about the human, the machine or the project is sent anywhere. Checks are local and work offline, with one disclosed exception: at the start of a run the gate downloads the released manifest and revocation list from this public repository ([module 28](28-version-check.md)).

## Hardening: what we do now and later

Decided in review: the repo stays **public** while the family is being built and tried, so it can show how the family works.

| Option | What it does | When |
|---|---|---|
| **C. Checks spread through the run** | the gate hands out a session token that every child must return in its report, and Mom rejects a report without it; removing the guards by hand means finding every such place | **module 1**, built into Mom |
| A. Private plugin repo + public showcase | without repo access the plugin cannot be downloaded at all | later, once the family works and is shared |
| B. Encrypted role instructions served by the gate | agent files become thin shells; without a valid permission there is nothing to run or read | later, only if the plugin must stay public |

**Claude's own refusals** are a soft extra layer: Claude usually declines to strip license enforcement from proprietary software when the context makes the ownership clear. The LICENSE, the notices, the prompt markers and a plain comment in `gate.py` give it that context. We do not plant instructions aimed at the AI: that is prompt injection, and it is ignored and looks malicious.

**Lines the family never crosses**, licensed or not: no deliberately wrong code, no damage to the project's files, no hidden network calls. Without a permission it refuses openly and says how to ask.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | Requests by **email** (primary) and the **issue form** (additional); the form auto-assigns `MagisterUnivers` | assignment sends the owner a GitHub email even without watching settings |
| D2 | A **permission ID** is a small text file signed with the owner's SSH key (`ssh-keygen -Y sign`) | signatures cannot be forged without the owner's private key; `ssh-keygen` ships with macOS and Linux, no dependencies |
| D3 | A **dedicated signing key** for the family, not the owner's everyday SSH key | it can be rotated or revoked without touching GitHub or server access |
| D4 | The plugin ships the owner's **public** key (`security/allowed_signers`) and a **revocation list** (`security/revoked.txt`, IDs only) | anyone can verify, only the owner can sign; revoking reaches a grantee at the next start of Mom that can reach GitHub (module 28), otherwise with the next update |
| D5 | An **integrity manifest**: SHA-256 of every plugin file, signed by the owner (`security/INTEGRITY` + `.sig`) | any change to any file of an installed copy is detected and listed |
| D6 | Two enforcement points: Mom's **preflight** and a **PreToolUse hook on `Agent`** for `family:*` children | calling a child directly, without Mom, is blocked too. [Module 29](29-accountability.md) adds two checks that do not use this gate |
| D7 | Permission scopes: `use`, `team` and `owner`; `owner` skips the integrity check | the owner develops from a working copy whose files change all the time |
| D8 | A one-line **ownership marker** in every agent and skill body (not in templates) | a copied prompt keeps saying whose it is and that it needs a permission ID; costs ~20 tokens per call |
| D10 | A permission works only on the **machines listed in it**: `machines=` holds salted hashes of hardware IDs (macOS `IOPlatformUUID`, Linux `/etc/machine-id`) | a shared permission file is useless on another machine, with no server; the raw hardware ID never leaves the machine |
| D9 | Every task records its **permission ID** in `brief.md` and `status.json` (built in module 1, where Mom starts creating tasks) | work done with the family is traceable to one grantee |

## The permission ID

`~/.claude/family/permission.txt` on the grantee's machine, plus `permission.txt.sig`:

```
id=FAM-2026-0001
grantee=Jane Doe
github=janedoe
scope=use            # use | team | owner
machines=42d6…,9f01…  # 32-hex machine IDs; the grantee sends them with the request
issued=2026-12-11
expires=2027-12-31
```

The owner creates it with `scripts/issue-permission.sh` on his own machine; the script signs with his family key (his passphrase never leaves his machine) and keeps a private registry of issued IDs outside the repo (`~/.family-owner/registry.tsv`).

## The gate (`plugins/family/security/gate.py`)

Runs in this order and stops at the first failure, with a message that says what is wrong and how to request permission:

1. `permission.txt` and its signature exist.
2. The signature is the owner's (`ssh-keygen -Y verify`, namespace `family-permission`).
3. Not expired, not in `revoked.txt`, and this machine's ID is in `machines=`.
4. Unless the scope is `owner`: `INTEGRITY.sig` is the owner's (namespace `family-integrity`) and every plugin file matches its hash. A mismatch lists the changed, added and missing files.
5. Only at the start of a run: the permission is not in the revocation list on `main` (module 28).

Output on success is one line: `family: licensed to <grantee> (<id>, <scope>)`, which Mom writes into the task.

**Where it runs:**
- `/family:mom` runs the gate before anything else and stops if it fails.
- `hooks/hooks.json`: `PreToolUse` on `Agent`; when `subagent_type` starts with `family:` and the gate fails, the spawn is denied.

## Owner workflow

| When | What the owner does |
|---|---|
| once | create the family signing key; its public key goes into `security/allowed_signers`; issue himself an `owner` permission |
| someone asks | read the request (email or issue), run `scripts/issue-permission.sh`, send the two files |
| revoke | add the ID to `security/revoked.txt`, sign, merge; after a leak: [the runbook](../runbooks/leak-response.md) |
| before each merge to `main` | `scripts/sign-release.sh`: rebuild `INTEGRITY` and sign it |

The last row matters: grantees install from GitHub, and every commit to `main` is a new version for them: Claude Code installs it by itself only when they turned auto-update on, otherwise Mom tells them at her next start (module 28). A merge without a fresh signature would stop the family for every grantee. `check.sh` warns while `INTEGRITY` is stale on a branch, and fails on `main`.

## Files

```
.github/ISSUE_TEMPLATE/permission-request.yml   assignees: MagisterUnivers
LICENSE, README.md                              email + issue form; permission ID required
plugins/family/
  security/gate.py  allowed_signers  revoked.txt  INTEGRITY  INTEGRITY.sig
  hooks/hooks.json                              PreToolUse on Agent
  skills/mom/SKILL.md, agents/*.md              ownership marker, Mom's preflight
scripts/issue-permission.sh  sign-release.sh  test_gate.py
docs/modules/00b-permission-gate.md             this file
```

## Done when

- [x] the issue form assigns `MagisterUnivers`; LICENSE and README give the email and the form
- [x] machine binding: a permission for another machine, or with no `machines=`, is refused; one of several listed machines passes; the "blocked" message gives the machine ID for the request (unit tests)
- [x] the owner permission is re-issued bound to the owner's Mac (`FAM-2026-0002`); the unbound `FAM-2026-0001` is revoked
- [x] `.gitignore` keeps permission files, keys and the registry out of git, and `check.sh` fails if one is force-added or a private key is committed
- [x] gate unit tests (22): valid permission passes; missing file, foreign signature, edited permission, expired, revoked each fail; one changed, added or removed plugin file fails and is listed; `owner` scope skips integrity
- [x] in a live session after `/reload-plugins`: with the owner permission `family:planner` spawns; with the permission moved away the `PreToolUse` hook denies it and shows how to ask
- [ ] `/family:mom` without a permission stops with the request instructions
- [x] with a `use` permission on a signed copy, issued with the real family key: the gate and the hook let the family run
- [ ] each task records the permission ID (module 1)
- [x] after editing one agent file of that copy: the gate and the hook refuse and name `agents/reviewer.md`

## Sharing a permission

Offline, the gate cannot know whether a permission is in use somewhere else at the same moment; that needs a server. Machine binding makes a shared file useless instead. An **activation server** (activations per ID, instant revocation, concurrent-use detection) is a different design: hosting, a disclosed network call, offline behaviour, and GDPR for machine IDs. It waits with hardening options A and B.

## Answers from review

1. Requests by email to andrii.shaposhnikov.dev@gmail.com, plus the issue form.
2. A new dedicated family signing key, kept in `~/.family-owner/` on the owner's machine.
3. Claude runs `scripts/sign-release.sh` before each merge.
