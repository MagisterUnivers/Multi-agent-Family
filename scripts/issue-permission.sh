#!/usr/bin/env bash
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
#
# Issues a signed permission ID. Owner only: needs the family signing key.
# Usage: scripts/issue-permission.sh --grantee "Jane Doe" --machine <id> [--machine <id>...] [--github janedoe] [--scope use|team|owner] [--expires YYYY-MM-DD|never] [--email jane@example.com] [--notes "why"]
# The machine ID comes from the request: the grantee gets it from "gate.py machine-id" or from the family's "blocked" message.
# Writes permission.txt and permission.txt.sig to ~/.family-owner/issued/<id>/ and records the ID in the private registry
# (~/.family-owner/registry.tsv). The registry is what ties a leaked ID to a person: docs/runbooks/leak-response.md.
# --email and --notes go only there, never into the permission.
# The grantee puts both files into ~/.claude/family/.
set -euo pipefail

OWNER_DIR="${FAMILY_OWNER_DIR:-$HOME/.family-owner}"
KEY="${FAMILY_SIGNING_KEY:-$OWNER_DIR/signing_key}"
REGISTRY="$OWNER_DIR/registry.tsv"

grantee="" github="" email="" notes="" machines="" scope="use" expires="$(date -v+1y +%F 2>/dev/null || date -d '+1 year' +%F)"
while [ $# -gt 0 ]; do
  case "$1" in
    --grantee) grantee="$2"; shift 2 ;;
    --github)  github="$2"; shift 2 ;;
    --email)   email="$2"; shift 2 ;;
    --notes)   notes="$2"; shift 2 ;;
    --machine) [[ "$2" =~ ^[0-9a-f]{32}$ ]] || { echo "--machine must be a 32-character machine ID" >&2; exit 2; }
               machines="${machines:+$machines,}$2"; shift 2 ;;
    --scope)   scope="$2"; shift 2 ;;
    --expires) expires="$2"; shift 2 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done
[ -n "$grantee" ] || { echo "--grantee is required" >&2; exit 2; }
for value in "$grantee" "$github" "$email" "$notes"; do  # one row, one line: a tab or a new line would break both files
  case "$value" in *$'\t'*|*$'\n'*) echo "--grantee, --github, --email and --notes are single lines without tabs" >&2; exit 2 ;; esac
done
[ -n "$machines" ] || { echo "at least one --machine is required: a permission works only on the machines it lists" >&2; exit 2; }
case "$scope" in use|team|owner) ;; *) echo "--scope must be use, team or owner" >&2; exit 2 ;; esac
[ "$expires" = never ] || [[ "$expires" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "--expires must be YYYY-MM-DD or never" >&2; exit 2; }
[ -f "$KEY" ] || { echo "Signing key not found: $KEY" >&2; exit 1; }

# Signs through ssh-agent when the family key is loaded there (the key has a passphrase);
# otherwise asks for the passphrase in an interactive terminal, and fails clearly elsewhere.
sign_file() { # namespace file
  if ssh-add -T "$KEY.pub" >/dev/null 2>&1; then
    ssh-keygen -q -Y sign -f "$KEY.pub" -n "$1" "$2" </dev/null
  elif [ -t 0 ]; then
    ssh-keygen -q -Y sign -f "$KEY" -n "$1" "$2"
  else
    echo "The family signing key is not in ssh-agent. Run: ssh-add --apple-use-keychain $KEY" >&2
    return 1
  fi
}

mkdir -p "$OWNER_DIR"; chmod 700 "$OWNER_DIR"
COLUMNS_ROW="$(printf 'id\tgrantee\tgithub\tscope\tissued\texpires\tmachines\temail\tnotes')"
if [ ! -f "$REGISTRY" ]; then
  printf '%s\n' "$COLUMNS_ROW" > "$REGISTRY"
elif [ "$(head -1 "$REGISTRY")" != "$COLUMNS_ROW" ]; then  # a registry from before email and notes: its rows stay as they are
  { printf '%s\n' "$COLUMNS_ROW"; tail -n +2 "$REGISTRY"; } > "$REGISTRY.new" && mv "$REGISTRY.new" "$REGISTRY"
fi
chmod 600 "$REGISTRY"
year="$(date +%Y)"
n="$(awk -F'\t' -v y="FAM-$year-" 'index($1, y) == 1 { c++ } END { print c + 0 }' "$REGISTRY")"
id="$(printf 'FAM-%s-%04d' "$year" $((n + 1)))"

out="$OWNER_DIR/issued/$id"
mkdir -p "$out"
cat > "$out/permission.txt" <<PERM
id=$id
grantee=$grantee
github=$github
scope=$scope
machines=$machines
issued=$(date +%F)
expires=$expires
PERM
sign_file family-permission "$out/permission.txt" || { rm -rf "$out"; exit 1; }
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$id" "$grantee" "$github" "$scope" "$(date +%F)" "$expires" "$machines" "$email" "$notes" >> "$REGISTRY"

echo "Issued $id for $grantee ($scope, expires $expires, machines $machines)."
echo "Send these two files; they go into ~/.claude/family/ on the grantee's machine:"
echo "  $out/permission.txt"
echo "  $out/permission.txt.sig"
echo "Tell them to turn auto-update on, it is off by default: https://github.com/MagisterUnivers/Multi-agent-Family#stay-up-to-date"
