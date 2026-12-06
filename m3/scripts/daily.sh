#!/bin/zsh
# M3 daily job (launchd: com.mergegrade.m3-forks): open the next 20 fork PRs with forks.py,
# commit and push m3/fork-prs.tsv, and unload itself once every pair in pairs.tsv is open.
#   disable:  launchctl bootout gui/$(id -u)/com.mergegrade.m3-forks
#             rm ~/Library/LaunchAgents/com.mergegrade.m3-forks.plist
set -u
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
REPO=${M3_WORKTREE:-$HOME/projects/mergegrade-m3}
LOGS=$HOME/projects/mergegrade-open-source/m3/logs
LABEL=com.mergegrade.m3-forks
mkdir -p "$LOGS"
exec >>"$LOGS/forks-$(date +%Y%m%d).log" 2>&1
echo "=== $(date '+%F %T %Z') ==="
cd "$REPO" || exit 1
git pull -q --rebase origin claude/m3-candidates || echo "pull failed; continuing with local state"

python3 m3/scripts/forks.py
status=$?

if ! git diff --quiet -- m3/fork-prs.tsv || [ -n "$(git ls-files --others -- m3/fork-prs.tsv)" ]; then
  git add m3/fork-prs.tsv
  git commit -q -m "m3: fork PRs opened $(date +%F)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
  for i in 1 2 3 4; do git push -q origin claude/m3-candidates && break; sleep $((2 ** i)); done
fi

total=$(($(wc -l < m3/pairs.tsv) - 1))
opened=$(awk -F'\t' 'NR>1 && $10 != ""' m3/fork-prs.tsv 2>/dev/null | wc -l | tr -d ' ')
echo "forks.py exit $status; $opened of $total PRs open"
if [ "$status" -eq 0 ] && [ "$opened" -ge "$total" ]; then
  echo "all PRs open; removing $LABEL"
  rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
  launchctl bootout "gui/$(id -u)/$LABEL"
fi
exit $status
