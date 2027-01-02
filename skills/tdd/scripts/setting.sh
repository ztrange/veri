#!/bin/sh
# setting.sh — print the value veri.toml at a repo root gives one setting: a shim over veri/setting.py.
#
# usage: setting.sh <table>.<key> [repo-root]
#        (repo-root defaults to the current directory; in a run's worktree, veri.toml is read as the run's recorded
#        branch base holds it)
# Exit:  0 the value printed; 2 no argument, or no answer; 3 no veri.toml, or it does not hold the key
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/setting.py" "$@"
