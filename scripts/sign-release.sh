#!/usr/bin/env bash
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
#
# Rebuilds and signs the plugin's integrity manifest. Owner only: needs the family signing key.
# Run it as the last step before merging into main: grantees' copies refuse to run on an unsigned change.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SECURITY="$ROOT/plugins/family/security"
KEY="${FAMILY_SIGNING_KEY:-${FAMILY_OWNER_DIR:-$HOME/.family-owner}/signing_key}"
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

# The first line orders the versions: a copy is old when the manifest on main was signed later than its own.
manifest="$(python3 "$SECURITY/gate.py" manifest)"
printf '# released %s\n%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$manifest" > "$SECURITY/INTEGRITY"
rm -f "$SECURITY/INTEGRITY.sig"
sign_file family-integrity "$SECURITY/INTEGRITY"
echo "Signed $(grep -vc '^#' "$SECURITY/INTEGRITY") plugin files into plugins/family/security/INTEGRITY."
