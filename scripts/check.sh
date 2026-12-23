#!/usr/bin/env bash
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
# Validates the family plugin and the repo's marketplace.
# Usage: scripts/check.sh   (from anywhere; runs every check, exits 1 if any failed)
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PLUGIN="$ROOT/plugins/family"
failures=0

fail() { echo "  ✗ $1"; failures=$((failures + 1)); file_ok=0; }
pass() { echo "  ✓ $1"; }

# The claude CLI: on PATH, or the one the Claude desktop app ships.
CLAUDE="$(command -v claude || true)"
if [ -z "$CLAUDE" ]; then
  CLAUDE="$(ls -t "$HOME/Library/Application Support/Claude/claude-code"/*/*/claude.app/Contents/MacOS/claude 2>/dev/null | head -1 || true)"
fi

echo "JSON files"
while IFS= read -r f; do
  if python3 -m json.tool "$f" >/dev/null 2>&1; then pass "${f#"$ROOT"/}"; else fail "${f#"$ROOT"/} does not parse"; fi
done < <(find "$ROOT" -name '*.json' -not -path '*/.git/*' -not -path '*/node_modules/*')

# Prints the value of a frontmatter key ("" when missing).
frontmatter() { awk -v key="$2" '
  NR == 1 && $0 != "---" { exit }
  NR > 1 && $0 == "---" { exit }
  NR > 1 && index($0, key ":") == 1 { sub("^" key ":[ ]*", ""); print; exit }
' "$1"; }

echo "Agents"
for f in "$PLUGIN"/agents/*.md; do
  rel="${f#"$ROOT"/}"
  base="$(basename "$f" .md)"
  file_ok=1
  [ "$(frontmatter "$f" name)" = "$base" ] || fail "$rel: name must equal the file name ($base)"
  [ -n "$(frontmatter "$f" description)" ] || fail "$rel: missing description"
  frontmatter "$f" disallowedTools | grep -qw Agent || fail "$rel: disallowedTools must include Agent (children never spawn agents)"
  for ignored in hooks mcpServers permissionMode; do
    [ -z "$(frontmatter "$f" "$ignored")" ] || fail "$rel: '$ignored' is ignored for plugin agents; move it to the plugin (hooks/hooks.json, .mcp.json)"
  done
  [ "$file_ok" -eq 1 ] && pass "$rel"
done

echo "Skills"
for f in "$PLUGIN"/skills/*/SKILL.md; do
  rel="${f#"$ROOT"/}"
  dir="$(basename "$(dirname "$f")")"
  file_ok=1
  [ "$(frontmatter "$f" name)" = "$dir" ] || fail "$rel: name must equal the folder name ($dir)"
  [ -n "$(frontmatter "$f" description)" ] || fail "$rel: missing description"
  [ "$file_ok" -eq 1 ] && pass "$rel"
done

failures_before_ownership=$failures
echo "Ownership"
OWNER="Copyright (c) 2026 Andrii Shaposhnikov"
head -3 "$ROOT/LICENSE" | grep -q "Proprietary License" || fail "LICENSE is not the proprietary license"
cmp -s "$ROOT/LICENSE" "$PLUGIN/LICENSE" || fail "plugins/family/LICENSE must be an exact copy of LICENSE"
python3 -c "import json,sys; sys.exit(json.load(open(sys.argv[1])).get('license') != 'SEE LICENSE IN LICENSE')" "$PLUGIN/.claude-plugin/plugin.json" \
  || fail "plugin.json: license must be 'SEE LICENSE IN LICENSE'"
# Code and config files carry the copyright header in their first lines.
while IFS= read -r f; do
  head -5 "$f" | grep -qF "$OWNER" || fail "${f#"$ROOT"/}: missing the copyright header"
done < <(find "$ROOT/scripts" "$PLUGIN/hooks" "$PLUGIN/security" "$PLUGIN/lib" "$ROOT/.github" -type f \( -name '*.sh' -o -name '*.py' -o -name '*.yml' -o -name '*.yaml' \) -not -path '*/__pycache__/*' 2>/dev/null; find "$PLUGIN/bin" -type f 2>/dev/null)
# Docs carry the ownership notice under their title.
for f in "$ROOT"/*.md "$ROOT"/docs/*.md "$ROOT"/docs/*/*.md; do
  [ -f "$f" ] || continue
  head -5 "$f" | grep -q "All rights reserved" || fail "${f#"$ROOT"/}: missing the ownership notice under the title"
done
[ "$failures" -eq "${failures_before_ownership:-$failures}" ] && pass "LICENSE, plugin manifest, headers and notices"

# Runs one unit-test file; prints how many tests ran.
unit_tests() { # label file
  local out
  if out="$(python3 "$ROOT/scripts/$2" 2>&1)"; then
    pass "$1 ($(echo "$out" | sed -n 's/^Ran \([0-9]*\) tests.*/\1/p') tests)"
  else
    fail "$1"; echo "$out" | tail -20 | sed 's/^/      /'
  fi
}

echo "Unit tests"
unit_tests "permission gate" test_gate.py
unit_tests "write guard" test_write_guard.py
unit_tests "secrets" test_leaks.py
unit_tests "values" test_values.py
unit_tests "measuring" test_measure.py
unit_tests "family CLI" test_family_cli.py
unit_tests "trace" test_trace.py

echo "Permission gate"
# Secrets of the gate never belong in git, even when force-added past .gitignore.
leaked="$(git -C "$ROOT" ls-files | grep -E '(^|/)(permission\.txt(\.sig)?|signing_key(\.pub)?|registry\.tsv)$|(^|/)\.family-owner/' || true)"
if [ -n "$leaked" ]; then fail "secret or personal gate files are tracked by git: $leaked"; else pass "no permission files, keys or registry tracked"; fi
if git -C "$ROOT" grep -qE 'BEGIN OPENSSH PRIVATE[ ]KEY' -- . 2>/dev/null; then fail "a private key is committed"; fi
# The signed manifest must match the plugin, and its signature must be the owner's, before anything reaches main.
# In CI the checkout is detached: GITHUB_REF_NAME / GITHUB_BASE_REF name the branch.
branch="${GITHUB_BASE_REF:-${GITHUB_REF_NAME:-$(git -C "$ROOT" rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)}}"
current_manifest="$(python3 "$PLUGIN/security/gate.py" manifest)"
integrity_signed() {
  [ -f "$PLUGIN/security/INTEGRITY.sig" ] && [ "# released" = "$(head -c 10 "$PLUGIN/security/INTEGRITY" 2>/dev/null)" ] &&
    [ "$current_manifest" = "$(tail -n +2 "$PLUGIN/security/INTEGRITY")" ] &&
    ssh-keygen -q -Y verify -f "$PLUGIN/security/allowed_signers" -I owner@multi-agent-family -n family-integrity \
      -s "$PLUGIN/security/INTEGRITY.sig" < "$PLUGIN/security/INTEGRITY" >/dev/null 2>&1
}
if integrity_signed; then
  pass "integrity manifest matches the plugin and carries the owner's signature"
elif [ "$branch" = main ] || [ "${FAMILY_REQUIRE_SIGNED:-0}" = 1 ]; then
  fail "integrity manifest is stale or not signed by the owner on ${branch} (signed plugin required): run scripts/sign-release.sh"
else
  echo "  ! integrity manifest is stale or unsigned (fine on a branch; run scripts/sign-release.sh before merging)"
fi

echo "claude plugin validate"
if [ -z "$CLAUDE" ]; then
  fail "claude CLI not found (not on PATH, no desktop app copy)"
else
  for target in plugins/family .; do
    if out="$("$CLAUDE" plugin validate "$ROOT/$target" 2>&1)"; then
      pass "$target"
    else
      fail "$target"; echo "$out" | sed 's/^/      /'
    fi
  done
fi

echo
if [ "$failures" -eq 0 ]; then echo "All checks passed."; else echo "$failures check(s) failed."; exit 1; fi
