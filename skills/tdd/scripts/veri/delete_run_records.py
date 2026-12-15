"""delete-run-records.sh's delete of a merged run's records, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry
import queued_merge_common
import run_dir

USAGE = "usage: delete-run-records.sh <worktree> <branch>"


def main(argv):
    if len(argv) != 2:
        return entry.refuse(usage=USAGE)
    worktree, branch = argv
    if not run_dir.branch_issue(branch):
        return 3
    failed = []
    for owed in queued_merge_common.delete_run_records(failed, worktree, branch, queued_merge_common.network_git):
        print("owed: " + owed)
    return 1 if failed else 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
