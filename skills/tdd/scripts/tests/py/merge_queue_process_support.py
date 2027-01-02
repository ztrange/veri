"""The fake gh and git and the planting helper that the queued-merge.sh process files share."""
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2]


FAKE_GH = """#!/bin/sh
case "$*" in "api -i "*/pulls*|"api -i "*check-runs*|"api -i "*/status) printf 'HTTP/2.0 200 OK\\r\\nContent-Type: application/json\\r\\n\\r\\n'; shift 2; set -- api "$@" ;; esac
marker="$(dirname "$0")/.merge-landed"
for a in "$@"; do
  case "$a" in merge|*/merge) : > "$marker" ;; esac
done
case "$*" in
  *"check-runs?page=1"*|*"check-runs?per_page=100&page=1"*) echo '{"check_runs": [{"name": "CI", "status": "completed", "conclusion": "failure"}]}' ;;
  *check-runs*) echo '{"check_runs": []}' ;;
  *"/status"*) echo '{"statuses": []}' ;;
  *"/pulls/"*) if [ -e "$marker" ]; then echo '{"merged": true, "merge_commit_sha": "fedcba9", "mergeable": true, "draft": false, "head": {"sha": "abc1234abc1234abc1234abc1234abc1234abcde"}}'; else echo '{"state": "open", "merged": false, "mergeable": true, "draft": false, "head": {"sha": "abc1234abc1234abc1234abc1234abc1234abcde"}}'; fi ;;
  *) echo '[]' ;;
esac
exit 0
"""


FAKE_GIT = """#!/bin/sh
case "$*" in
  *"rev-parse --verify refs/remotes/origin/"*) echo 1111111; exit 0 ;;
  *"rev-parse --verify HEAD"*) echo abc1234abc1234abc1234abc1234abc1234abcde; exit 0 ;;
  *"diff --name-only origin/main...HEAD"*) exit 0 ;;
  *"merge-base --is-ancestor"*"origin/main"*) exit 1 ;;
  *"merge-base --is-ancestor"*|*"cat-file -e"*) exit 0 ;;
esac
for word in "$@"; do
  case "$word" in
    rebase|push|fetch|pull) exit 0 ;;
  esac
done
exec "$REAL_GIT" "$@"
"""


def plant(directory, name, body):
    path = directory / name
    path.write_text(body)
    path.chmod(0o755)


FAKE_GH_GREEN = FAKE_GH.replace('"conclusion": "failure"', '"conclusion": "success"')


FAKE_GH_WITH_BODY = """#!/bin/sh
echo "gh $*" >> "$CALL_LOG"
case "$*" in "api -i "*/pulls*|"api -i "*check-runs*|"api -i "*/status) printf 'HTTP/2.0 200 OK\\r\\nContent-Type: application/json\\r\\n\\r\\n'; shift 2; set -- api "$@" ;; esac
marker="$(dirname "$0")/.merge-landed"
for a in "$@"; do
  case "$a" in merge|*/merge) : > "$marker" ;; esac
done
head=$("$REAL_GIT" -C "$WORKTREE" rev-parse HEAD)
case "$*" in
  *"pr view"*) echo "{\\"body\\": \\"$PR_BODY\\"}" ;;
  *"api repos/"*"/pulls/"[0-9]) if [ ! -e "$marker" ]; then echo "{\\"body\\": \\"$PR_BODY\\", \\"state\\": \\"open\\", \\"merged\\": false, \\"mergeable\\": true, \\"draft\\": false, \\"head\\": {\\"sha\\": \\"$head\\"}}"; else echo "{\\"body\\": \\"$PR_BODY\\", \\"merged\\": true, \\"merge_commit_sha\\": \\"fedcba9\\", \\"mergeable\\": true, \\"draft\\": false, \\"head\\": {\\"sha\\": \\"$head\\"}}"; fi ;;
  *"check-runs?page=1"*|*"check-runs?per_page=100&page=1"*) echo '{"check_runs": [{"name": "CI", "status": "completed", "conclusion": "success"}]}' ;;
  *check-runs*) echo '{"check_runs": []}' ;;
  *"/status"*) echo '{"statuses": []}' ;;
  *"/pulls/"*) if [ -e "$marker" ]; then echo "{\\"merged\\": true, \\"merge_commit_sha\\": \\"fedcba9\\", \\"mergeable\\": true, \\"draft\\": false, \\"head\\": {\\"sha\\": \\"$head\\"}}"; else echo "{\\"state\\": \\"open\\", \\"merged\\": false, \\"mergeable\\": true, \\"draft\\": false, \\"head\\": {\\"sha\\": \\"$head\\"}}"; fi ;;
  *) echo '[]' ;;
esac
exit 0
"""
