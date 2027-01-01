"""discard-passing.sh: put each changed test file back as HEAD holds it, then retire the open step."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import case_history
import entry
import fused_step
import git
import ledger
import run_dir
import tick_ledger

USAGE = "usage: discard-passing.sh <n>"


def main(argv):
    if len(argv) != 1 or not argv[0].isdigit():
        return entry.refuse(usage=USAGE)
    for name in case_history.changed_test_files():
        if git.ok("cat-file", "-e", "HEAD:" + name):
            git.out("checkout", "HEAD", name)
        else:
            git.out("reset", name)
            git.out("clean", "-fq", name)
    step = fused_step.first_step(".", argv[0], ledger.handed_out)
    with open(".tdd/verdict-pin.exit") as handle:
        skipped = handle.read().strip() == "skipped"
    return tick_ledger.retire(run_dir.ledger(".", argv[0]), step, ".tdd/verify-pin.reason",
                              "verify-pin SKIPPED (switched off)" if skipped else None)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
