#!/usr/bin/env bash
# game-dev skill: QA check for a game folder.
# Usage: bash scripts/check.sh <game-dir>
# Checks: index.html exists, JS syntax passes, no CDN links (offline rule),
# single-file build bundles cleanly when esbuild is available.
set -u
DIR="${1:-.}"
FAIL=0
say() { printf '%s\n' "$*"; }

say "🔎 game-dev QA check: $DIR"

# 1) entry point
if [ -f "$DIR/index.html" ]; then say "✅ index.html found"; else say "❌ index.html missing"; FAIL=1; fi

# 2) JS syntax (module-safe via .mjs copy)
for f in "$DIR"/*.js; do
  [ -e "$f" ] || continue
  cp "$f" /tmp/_gdev_check.mjs
  if node --check /tmp/_gdev_check.mjs 2>/tmp/_gdev_err; then
    say "✅ syntax OK: $f"
  else
    say "❌ syntax error in $f:"; cat /tmp/_gdev_err; FAIL=1
  fi
done

# 3) offline rule: no CDN / remote script src
if grep -nE 'src="https?://|from ["'\'']https?://' "$DIR"/*.html "$DIR"/*.js 2>/dev/null | grep -v vendor; then
  say "❌ remote CDN reference found (games must run offline — vendor the lib)"
  FAIL=1
else
  say "✅ no CDN references (offline-ready)"
fi

# 4) audio autoplay policy hint
grep -q 'AudioContext' "$DIR"/*.js "$DIR"/*.html 2>/dev/null && say "ℹ️ audio present — verify it starts on a user gesture"

# 5) optional single-file bundle (auto-detect vendored libs in vendor/)
if command -v esbuild >/dev/null 2>&1 && [ -f "$DIR/main.js" ]; then
  ALIAS=""
  if [ -f "$DIR/vendor/three.module.js" ]; then
    THREE_ABS="$(cd "$DIR" && pwd)/vendor/three.module.js"
    ALIAS="--alias:three=$THREE_ABS"
  fi
  if esbuild "$DIR/main.js" --bundle --format=iife $ALIAS --outfile=/dev/null >/dev/null 2>&1; then
    say "✅ single-file bundle compiles"
  else
    say "⚠️ bundle failed (check imports)"; FAIL=1
  fi
fi

if [ "$FAIL" -eq 0 ]; then say "🎮 QA passed — ship it!"; else say "🛑 QA failed — fix items above"; fi
exit "$FAIL"
