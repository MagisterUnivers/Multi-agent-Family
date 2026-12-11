#!/usr/bin/env bash
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
#
# Issues a signed permission ID. Owner only: needs the family signing key.
# Usage: scripts/issue-permission.sh --grantee "Jane Doe" [--github janedoe] [--scope use|team|owner] [--expires YYYY-MM-DD|never]
# Writes permission.txt and permission.txt.sig to ~/.family-owner/issued/<id>/ and records the ID in the private registry.
# The grantee puts both files into ~/.claude/family/.
set -euo pipefail

OWNER_DIR="${FAMILY_OWNER_DIR:-$HOME/.family-owner}"
KEY="${FAMILY_SIGNING_KEY:-$OWNER_DIR/signing_key}"
REGISTRY="$OWNER_DIR/registry.tsv"

grantee="" github="" scope="use" expires="$(date -v+1y +%F 2>/dev/null || date -d '+1 year' +%F)"
while [ $# -gt 0 ]; do
  case "$1" in
    --grantee) grantee="$2"; shift 2 ;;
    --github)  github="$2"; shift 2 ;;
    --scope)   scope="$2"; shift 2 ;;
    --expires) expires="$2"; shift 2 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done
[ -n "$grantee" ] || { echo "--grantee is required" >&2; exit 2; }
case "$scope" in use|team|owner) ;; *) echo "--scope must be use, team or owner" >&2; exit 2 ;; esac
[ "$expires" = never ] || [[ "$expires" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "--expires must be YYYY-MM-DD or never" >&2; exit 2; }
[ -f "$KEY" ] || { echo "Signing key not found: $KEY" >&2; exit 1; }

mkdir -p "$OWNER_DIR"; chmod 700 "$OWNER_DIR"
[ -f "$REGISTRY" ] || printf 'id\tgrantee\tgithub\tscope\tissued\texpires\n' > "$REGISTRY"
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
issued=$(date +%F)
expires=$expires
PERM
ssh-keygen -q -Y sign -f "$KEY" -n family-permission "$out/permission.txt" 2>/dev/null
printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$id" "$grantee" "$github" "$scope" "$(date +%F)" "$expires" >> "$REGISTRY"

echo "Issued $id for $grantee ($scope, expires $expires)."
echo "Send these two files; they go into ~/.claude/family/ on the grantee's machine:"
echo "  $out/permission.txt"
echo "  $out/permission.txt.sig"
