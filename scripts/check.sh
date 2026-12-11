#!/usr/bin/env bash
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
