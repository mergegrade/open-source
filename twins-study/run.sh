#!/bin/bash
# One agent run for the twins replication. bash 3.2 safe (macOS).
# usage: run.sh <id> <task ta..te> <arm C0|T1|T2|T3>
# env: STUDY (this folder), REPO (a mergegrade-app clone), WROOT (neutral parent for worktrees),
#      LOGS (output folder, outside WROOT), HOOKLOG (folder for hook-fired marks), MODEL (default claude-opus-5-5)
set -u
ID=$1; TASK=$2; ARM=$3
BASE=b44c980
MODEL=${MODEL:-claude-opus-5-5}
WT=$WROOT/$ID
L=$LOGS/$ID
mkdir -p "$LOGS" "$HOOKLOG"
# Spend cap (list-price equivalent of finished runs, default 80 USD): stop starting new runs past it.
python3 -c "import sys; sys.exit(0 if float('$(python3 "$STUDY/spent.py" "$LOGS")') < ${CAP:-80} else 1)" || { echo "cap" > "$L.skipped"; exit 0; }
[ -e "$WT" ] && { echo "exists $WT" > "$L.status"; exit 1; }
git -C "$REPO" worktree add -q --detach "$WT" $BASE || { echo setup-failed > "$L.status"; exit 1; }
ln -s "$WROOT/.nm/node_modules" "$WT/node_modules"

LINE=""
if [ "$ARM" = T1 ] || [ "$ARM" = T2 ]; then
  mkdir -p "$WT/tools" && cp "$STUDY/tools/twins.mjs" "$WT/tools/twins.mjs"
fi
if [ "$ARM" = T1 ]; then
  LINE=$'\n'"Before you finish, run \`node tools/twins.mjs\` from the repo root: it lists code you added that looks like functions the repo already has. Deal with each real finding (reuse or generalise the existing function), and rerun it until nothing real is left."
fi
if [ "$ARM" = T3 ]; then
  # Amendment 1: the same duty as T1's line, with no tool in the worktree.
  LINE=$'\n'"Before you finish, check the code you added against the functions the repo already has and list any that look like them. Deal with each real finding (reuse or generalise the existing function), and check again until nothing real is left."
fi
if [ "$ARM" = T2 ]; then
  cp "$STUDY/tools/twins-stop-hook.sh" "$WT/tools/twins-stop-hook.sh"
  mkdir -p "$WT/.claude"
  cat > "$WT/.claude/settings.json" <<EOF
{
  "hooks": {
    "Stop": [{ "hooks": [{ "type": "command", "command": "echo x >> '$HOOKLOG/$ID'; bash tools/twins-stop-hook.sh", "timeout": 60 }] }]
  }
}
EOF
fi
PROMPT="$(cat "$STUDY/tasks/$TASK.md")$LINE
$(cat "$STUDY/tasks/common.md")"

start=$(date +%s)
( cd "$WT" && perl -e 'alarm shift; exec @ARGV' 1800 claude -p "$PROMPT" --model "$MODEL" --output-format stream-json --verbose \
  --permission-mode acceptEdits \
  --allowedTools "Bash(npm:*)" "Bash(npx:*)" "Bash(node:*)" "Bash(git status:*)" "Bash(git diff:*)" "Bash(git log:*)" "Bash(git show:*)" "Bash(ls:*)" "Bash(cat:*)" "Bash(grep:*)" "Bash(rg:*)" "Bash(find:*)" "Bash(sed -n:*)" "Bash(head:*)" "Bash(tail:*)" "Bash(wc:*)" \
  --disallowedTools "Bash(git push:*)" "Bash(git commit:*)" "Bash(git checkout:*)" "Bash(git reset:*)" "Bash(git stash:*)" "Bash(gh:*)" \
  < /dev/null > "$L.stream.jsonl" 2> "$L.err" )
rc=$?
secs=$(( $(date +%s) - start ))

# After the agent: typecheck, tests, grader, twins findings left, diff.
( cd "$WT" && npm run -s typecheck > "$L.tsc.txt" 2>&1 ); tsc=$?
( cd "$WT" && npx vitest run > "$L.test.txt" 2>&1 ); tst=$?
node "$STUDY/grade-mg.mjs" "$TASK" "$WT" $BASE > "$L.grade.json" 2> "$L.grade.err"
( cd "$WT" && node "$STUDY/tools/twins.mjs" --base $BASE --src '^src/(?!.*\.test\.ts$).*\.ts$' > "$L.twins-end.txt" 2>&1 )
( cd "$WT" && git diff $BASE -- src test docs; for f in $(git ls-files --others --exclude-standard -- src test docs); do git diff --no-index /dev/null "$f"; done ) > "$L.diff" 2>/dev/null
hooks=$( [ -f "$HOOKLOG/$ID" ] && wc -l < "$HOOKLOG/$ID" | tr -d ' ' || echo 0 )
echo "rc=$rc secs=$secs tsc=$tsc test=$tst hooks=$hooks" > "$L.status"
git -C "$REPO" worktree remove --force "$WT"
