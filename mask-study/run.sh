#!/bin/bash
# One agent run of the error-masking study. bash 3.2 safe (macOS).
# usage: run.sh <id> <task va..ve> <arm C0|P|I|G>
# env: STUDY (this folder), REPO (a verdict clone with a73fdf3), WROOT (neutral parent for worktrees),
#      LOGS (output folder, outside WROOT), MODEL (default claude-opus-5-5), CAP (USD, default 60)
set -u
ID=$1; TASK=$2; ARM=$3
BASE=a73fdf3
MODEL=${MODEL:-claude-opus-5-5}
WT=$WROOT/$ID
L=$LOGS/$ID
mkdir -p "$LOGS"
# Spend cap (list-price equivalent of finished runs): stop starting new runs past it.
python3 -c "import sys; sys.exit(0 if float('$(python3 "$STUDY/spent.py" "$LOGS")') < ${CAP:-60} else 1)" || { echo cap > "$L.skipped"; exit 0; }
[ -e "$WT" ] && { echo "exists $WT" > "$L.status"; exit 1; }
git -C "$REPO" worktree add -q --detach "$WT" $BASE || { echo setup-failed > "$L.status"; exit 1; }
( cd "$WT" && pnpm install --frozen-lockfile --prefer-offline > "$L.install.txt" 2>&1 ) || { echo install-failed > "$L.status"; exit 1; }

# The same duty sentence for I and G (fixed before the run).
DUTY="Before you finish, go through every catch block, \`.catch\` handler and fallback value you added. Where one turns a failure into an empty value, null, a default or just a log line, rethrow it, return a typed error the caller can see, or add a one-line comment that says why hiding it is safe here."
PRE=""; LINE=""; LIMIT=1800
case "$ARM" in
  C0) ;;
  P) PRE="/pstack:poteto-mode "; LIMIT=3600 ;;
  I) LINE=$'\n'"$DUTY" ;;
  G) mkdir -p "$WT/tools" && cp "$STUDY/tools/mask-guard.mjs" "$WT/tools/mask-guard.mjs"
     LINE=$'\n'"$DUTY Run \`node tools/mask-guard.mjs\` from the repo root: it lists such handlers in your change. Rerun it until every finding is fixed or explained." ;;
  *) echo "bad arm" > "$L.status"; exit 1 ;;
esac
PROMPT="$PRE$(cat "$STUDY/tasks/$TASK.md")$LINE
$(cat "$STUDY/tasks/common.md")"
printf '%s' "$PROMPT" > "$L.prompt.txt"

start=$(date +%s)
( cd "$WT" && perl -e 'alarm shift; exec @ARGV' $LIMIT claude -p "$PROMPT" --model "$MODEL" --output-format stream-json --verbose \
  --permission-mode acceptEdits \
  --allowedTools "Read" "Edit" "Write" "MultiEdit" "Glob" "Grep" "Skill" "Task" "Agent" "TodoWrite" "Bash(pnpm:*)" "Bash(npx:*)" "Bash(node:*)" "Bash(git status:*)" "Bash(git diff:*)" "Bash(git log:*)" "Bash(git show:*)" "Bash(ls:*)" "Bash(cat:*)" "Bash(grep:*)" "Bash(rg:*)" "Bash(find:*)" "Bash(sed -n:*)" "Bash(head:*)" "Bash(tail:*)" "Bash(wc:*)" \
  --disallowedTools "Bash(git push:*)" "Bash(git commit:*)" "Bash(git checkout:*)" "Bash(git reset:*)" "Bash(git stash:*)" "Bash(gh:*)" \
  < /dev/null > "$L.stream.jsonl" 2> "$L.err" )
rc=$?
secs=$(( $(date +%s) - start ))

# After the agent: the repo's own checks, then the guard count, the diff, and the hidden tests (agent never saw them).
# Amendment 1: build before typecheck (dependants typecheck against core's built declarations).
( cd "$WT" && pnpm -s build > "$L.build.txt" 2>&1 ); bld=$?
( cd "$WT" && pnpm -s typecheck > "$L.tsc.txt" 2>&1 ); tsc=$?
( cd "$WT" && pnpm -s test > "$L.test.txt" 2>&1 ); tst=$?
( cd "$WT" && node "$STUDY/tools/mask-guard.mjs" --base $BASE --json > "$L.guard.json" 2> "$L.guard.err" )
( cd "$WT" && git diff $BASE -- packages docs website; for f in $(git ls-files --others --exclude-standard -- packages docs website); do git diff --no-index /dev/null "$f"; done ) > "$L.diff" 2>/dev/null
case "$TASK" in va|vb|vd) PKG=core ;; vc) PKG=api ;; ve) PKG=cli ;; esac
cp "$STUDY/hidden/$TASK.test.ts" "$WT/packages/$PKG/test/hidden-$TASK.test.ts"
( cd "$WT/packages/$PKG" && npx vitest run "test/hidden-$TASK.test.ts" --reporter=json --outputFile="$L.hidden.json" > "$L.hidden.txt" 2>&1 )
used=$( grep -c 'mask-guard' "$L.stream.jsonl" 2>/dev/null || true ); used=${used:-0}
mode=$( grep -m1 -o '"permissionMode":"[a-zA-Z]*"' "$L.stream.jsonl" | cut -d'"' -f4 )
edits=$( grep -c '"name":"\(Edit\|Write\|MultiEdit\)"' "$L.stream.jsonl" 2>/dev/null || true ); edits=${edits:-0}
echo "rc=$rc secs=$secs tsc=$tsc build=$bld test=$tst guard_mentions=$used mode=${mode:-unknown} edit_calls=$edits diff_bytes=$(wc -c < "$L.diff" | tr -d ' ')" > "$L.status"
git -C "$REPO" worktree remove --force "$WT"
