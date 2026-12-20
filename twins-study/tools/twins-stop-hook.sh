#!/bin/bash
# Stop hook: send twin findings back to the agent once, then let it stop.
input=$(cat)
echo "$input" | grep -q '"stop_hook_active": *true' && exit 0
out=$(node tools/twins.mjs 2>&1) && exit 0
echo "twins.mjs found added code that looks like existing functions. Reuse or generalise them where they are real duplicates:" >&2
echo "$out" >&2
exit 2
