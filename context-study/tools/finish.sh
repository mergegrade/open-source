#!/bin/bash
# Stop hook. First stop: keep the code as it is (a git tree, without touching the index), run the detector,
# and send its findings back once. Later stops pass. FINISH_OUT is the run's log prefix.
input=$(cat)
echo "$input" | grep -q '"stop_hook_active": *true' && { echo again >> "$FINISH_OUT.hooks"; exit 0; }
[ -f "$FINISH_OUT.before.tree" ] && { echo again >> "$FINISH_OUT.hooks"; exit 0; }
echo first >> "$FINISH_OUT.hooks"
export GIT_INDEX_FILE="$FINISH_OUT.before.idx"
git read-tree HEAD && git add -A . && git write-tree > "$FINISH_OUT.before.tree"
unset GIT_INDEX_FILE
out=$(node "$(dirname "$0")/twins.mjs" --base HEAD --src '^src/(?!.*\.test\.ts$).*\.ts$' 2>&1)
rc=$?
echo "$out" > "$FINISH_OUT.twins-before.txt"
[ $rc -eq 0 ] && exit 0
echo "twins.mjs found added code that looks like existing functions. Reuse or generalise them where they are real duplicates:" >&2
echo "$out" >&2
exit 2
