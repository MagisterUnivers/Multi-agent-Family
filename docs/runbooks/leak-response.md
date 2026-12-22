# Runbook: a permission or a copy of the family leaked

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

For the owner. Use it when a permission file, a screenshot of a run or a passed-on copy of the family turns up where it should not be.

## 1. Keep what you found

Save the file, the screenshot or the link, with the date and where it was. Do this first: it may disappear once you write to someone.

## 2. Read the ID

| What you have | Where the ID is | What it proves |
|---|---|---|
| `permission.txt` with its `.sig` | the `id=` line | that this permission was issued by you (step 3) |
| a screenshot or a pasted run | `licensed to <grantee> (<id>, <scope>)` | nothing alone: anyone can type that line. It is a lead |
| a task folder | the permission line in `brief.md`, `permission` in `status.json` | nothing alone, as above |
| a copy of the plugin | nowhere: the public code is the same for everyone | which version it is: the first line of `security/INTEGRITY` |

## 3. Check that the signature is yours

In a clone of this repository, with the two leaked files in `<folder>`:

```bash
ssh-keygen -Y verify -f plugins/family/security/allowed_signers -I owner@multi-agent-family -n family-permission -s <folder>/permission.txt.sig < <folder>/permission.txt
```

`Good "family-permission" signature` means you issued it. Anything else is a forgery or an edited file: it does not run, and it says nothing about the person it names.

## 4. Find the person

```bash
grep '^FAM-2026-0001' ~/.family-owner/registry.tsv
```

The columns are in the first line of that file: grantee, GitHub login, scope, dates, machines, email, notes. A leaked permission works only on the machines it lists, so on another machine it is useless, and the leak may be a mistake. Ask before you accuse.

## 5. Revoke it

1. Add the ID on its own line to `plugins/family/security/revoked.txt`. The file is public: the ID only, never a name or a reason that identifies someone.
2. Run `scripts/check.sh`, then `scripts/sign-release.sh`, and merge to `main` through a pull request.

It stops at the next start of Mom that reaches GitHub, or with the next update. Someone who blocks the network and never updates keeps it until it expires: this is why every permission has an expiry date.

If the person did nothing wrong, issue a new ID for them.

## 6. Write to them

Send it to the address in the registry, and note the date in your records.

> Subject: Your permission <ID> for Multi-agent Family
>
> Hello <name>,
>
> On <date> I found <what> at <where>. It carries the permission <ID>, which I issued to you on <date>.
>
> Section 4 of the license does not allow sharing a permission ID, running a modified copy, or removing the license checks. I have revoked <ID>, so the family will stop on your machine.
>
> Please tell me by <date> how this happened, and delete any copy you passed on. If it was a mistake, write to me and we will sort it out.
>
> Andrii Shaposhnikov

## Personal data

The registry holds names, email addresses and machine IDs of real people. Keep only what you need to reach them, never copy it into the repository, an issue or a chat, and when their permission has ended and nothing about it is open, clear the name, GitHub login, machines, email and notes in their row, and delete their folder in `~/.family-owner/issued/`. Keep the row itself with its ID: the next ID is counted from the rows, so a deleted row would give an old ID to a new person.
