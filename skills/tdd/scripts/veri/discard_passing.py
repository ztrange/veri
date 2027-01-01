"""discard-passing.sh: put each changed test file back as HEAD holds it, retire the open step, commit the ledger."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import add_ledger_step
import case_history
import early_code
import entry
import fused_step
import git
import ledger
import run_dir
import tick_ledger

USAGE = "usage: discard-passing.sh <n>"
DISCARDED = ".tdd/issue-%s-discarded"


def put_back(names):
    for name in names:
        if git.ok("cat-file", "-e", "HEAD:" + name):
            git.out("checkout", "HEAD", name)
        else:
            git.out("reset", name)
            git.out("clean", "-fq", name)


def main(argv):
    if len(argv) != 1 or not argv[0].isdigit():
        return entry.refuse(usage=USAGE)
    with open(".tdd/verdict-pin.exit") as handle:
        verdict = handle.read().strip()
    if verdict not in ("0", "skipped"):
        return 2
    step = fused_step.first_step(".", argv[0], ledger.handed_out)
    with open(".tdd/fails-at-base.record") as handle:
        record = handle.read()
    if record.partition("\n")[0] != step:
        return 2
    tests = case_history.changed_test_files()
    stray = [name for name in case_history.changed_files() if name not in tests and not name.startswith(".tdd/")]
    if stray:
        entry.refuse(*stray, prefix="discard-passing.sh: changed and no test file: ")
        return 1
    with open(DISCARDED % argv[0], "w") as handle:
        handle.write(record)
    put_back(tests)
    return insert_or_retire(argv[0], step, record, verdict)


def insert_early_code(issue, path, step):
    os.remove(DISCARDED % issue)
    code = add_ledger_step.add(add_ledger_step.Request(path, "before", step, (early_code.step(step),)))
    if code:
        return code
    for command in fused_step.plan_commit_commands(path, "plan: early-code step"):
        git.out(*command[1:])
    print("early-code step inserted")
    return 0


def insert_or_retire(issue, step, record, verdict):
    path = run_dir.ledger(".", issue)
    inserted = any(item.group(2).startswith(early_code.step(step))
                   for item in ledger.ledger_items(ledger.read_ledger(path)))
    if record.splitlines()[2] == "0" and not inserted:
        return insert_early_code(issue, path, step)
    skipped = verdict == "skipped"
    code = tick_ledger.retire(path, step, ".tdd/verify-pin.reason",
                              "verify-pin SKIPPED (switched off)" if skipped else None)
    if code:
        return code
    git.out("commit", "-m", "chore: retired already holds (#%s)" % issue, "--", path)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
