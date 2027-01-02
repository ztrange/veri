"""run-affordable.sh's projection, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import entry
import step_budget
import step_cost

USAGE = "usage: run-affordable.sh <steps-remaining> (a whole number)"


def _passed(status):
    return status if 0 <= status <= 3 else 2


def _spent_and_median(rows):
    spent = 0.0
    full = []
    for dollars, leaves, step in sorted((float("%.2f" % d), n, s) for s, (d, n) in rows.items()):
        spent += dollars
        if step and leaves > 2:
            full.append(dollars)
    if not full:
        return spent, None
    middle = len(full) // 2
    return spent, full[middle] if len(full) % 2 else (full[middle - 1] + full[middle]) / 2


def main(argv):
    remaining = argv[0] if argv else ""
    if entry.whole_number(remaining, 0) is None:
        sys.stderr.buffer.write(os.fsencode("run-affordable.sh: <steps-remaining> is not a whole number: '%s'\n%s\n"
                                            % (remaining, USAGE)))
        return 2
    status, _, run_budget = step_budget.budgets()
    if status:
        return _passed(status)
    ceiling = float(run_budget)
    status, rows = step_cost.step_rows(step_cost.logical_cwd())
    status = _passed(status)
    if status:
        return status if status == 3 else 2
    spent, median = _spent_and_median(rows)
    if median is None:
        return 3
    n = float(remaining)
    projection = spent + n * median
    if not projection > ceiling:
        return 0
    if sys.stdout is None:
        return 2
    count = int(n) if n < 2**63 else -2**63
    print("spent %.2f, steps remaining %d, median %.2f, projection %.2f" % (spent, count, median, projection))
    return 1


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
