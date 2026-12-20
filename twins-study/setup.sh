#!/bin/bash
# One-time setup on the Mac. env as in run.sh.
set -eu
mkdir -p "$WROOT/.nm" "$LOGS" "$HOOKLOG"
git -C "$REPO" fetch -q origin main
git -C "$REPO" cat-file -e b44c980^{commit}
git -C "$REPO" show b44c980:package.json > "$WROOT/.nm/package.json"
git -C "$REPO" show b44c980:package-lock.json > "$WROOT/.nm/package-lock.json"
( cd "$WROOT/.nm" && npm ci --ignore-scripts --no-audit --no-fund >/dev/null )
EXCL="$(git -C "$REPO" rev-parse --path-format=absolute --git-common-dir)/info/exclude"
mkdir -p "$(dirname "$EXCL")"
for p in node_modules /tools/twins.mjs /tools/twins-stop-hook.sh /.claude/settings.json; do grep -qxF "$p" "$EXCL" 2>/dev/null || echo "$p" >> "$EXCL"; done
echo setup-ok
