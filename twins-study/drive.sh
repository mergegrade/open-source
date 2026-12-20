#!/bin/bash
# usage: drive.sh <plan.csv> <workers>   plan lines: id,task,arm. run.sh refuses to start once spend passes $CAP.
set -u
PLAN=$1; P=${2:-1}
export STUDY REPO WROOT LOGS HOOKLOG MODEL CAP
grep -v '^id,' "$PLAN" | while IFS=, read -r id task arm; do
  [ -f "$LOGS/$id.status" ] || echo "$id $task $arm"
done | xargs -P "$P" -L 1 bash -c 'bash "$STUDY/run.sh" "$0" "$1" "$2"'
