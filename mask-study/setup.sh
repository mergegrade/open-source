#!/bin/bash
# One-time check on the Mac. env as in run.sh.
set -eu
mkdir -p "$WROOT" "$LOGS"
git -C "$REPO" cat-file -e a73fdf3^{commit}
command -v pnpm >/dev/null && command -v claude >/dev/null && command -v codex >/dev/null
EXCL="$(git -C "$REPO" rev-parse --path-format=absolute --git-common-dir)/info/exclude"
for p in /tools/mask-guard.mjs; do grep -qxF "$p" "$EXCL" 2>/dev/null || echo "$p" >> "$EXCL"; done
echo setup-ok
