#!/bin/bash
# Runs the blind judge (codex, a non-Anthropic model) on each pair inside a read-only checkout of the base commit.
# usage: judge.sh <pairs dir> <out dir>    env: REPO, WROOT. Records the model codex reports in <out>/model.txt.
set -u
PAIRS=$1; OUT=$2; mkdir -p "$OUT"
BASEWT=$WROOT/base-ro
[ -d "$BASEWT" ] || git -C "$REPO" worktree add -q --detach "$BASEWT" a73fdf3
for p in "$PAIRS"/j*.md; do
  id=$(basename "$p" .md)
  [ -s "$OUT/$id.txt" ] && continue
  ( cd "$BASEWT" && codex exec --skip-git-repo-check --sandbox read-only "$(cat "$p")" < /dev/null > "$OUT/$id.txt" 2> "$OUT/$id.err" )
done
grep -h -m1 -i '^model:' "$OUT"/*.err 2>/dev/null | sort | uniq -c > "$OUT/model.txt"
