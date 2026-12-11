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

python3 "$SECURITY/gate.py" manifest > "$SECURITY/INTEGRITY"
rm -f "$SECURITY/INTEGRITY.sig"
ssh-keygen -q -Y sign -f "$KEY" -n family-integrity "$SECURITY/INTEGRITY" 2>/dev/null
echo "Signed $(wc -l < "$SECURITY/INTEGRITY" | tr -d ' ') plugin files into plugins/family/security/INTEGRITY."
