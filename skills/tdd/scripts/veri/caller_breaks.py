"""A ⟦retire-pins⟧ step's check: some test left notices each break of a moved caller's use of the component."""
import json
import os
import re

import case_history
import extract_result
import fused
import ledger
import run_dir
import run_line
import run_start
import surround_mutants

ROW = re.compile(r"^(CALLER_BREAK: (.+?) \| (.+?) \| (.+))$", re.MULTILINE)
BREAKS = os.path.join(".tdd", "caller-breaks.jsonl")
UNPINNED = ": unpinned"
LOOK = "caller-breaks"
DETACH = fused.script("detach-command.sh")


def start(step_run):
    """Starts break-check.sh detached over the CALLER_BREAK: rows of the step's develop-diff report; False, starting
    nothing, with no row."""
    n, wt, _, values = step_run
    with open(os.path.join(wt, ".tdd", values["leaf"] + ".out")) as f:
        found = ROW.findall(extract_result.extract(f.read()))
    if not found:
        return False
    with open(os.path.join(wt, BREAKS), "w") as f:
        for name, file, old, new in found:
            _, old, new = surround_mutants.as_in_file((os.path.join(wt, file), old, new))
            f.write(json.dumps({"name": name, "file": file, "old": old, "new": new}) + "\n")
    fast = fused.read_settled(run_start.preflight_file(n))["fast_cmd"]
    tests = fused.call(fused.script("affected-suites.sh"), migrate_range(n, wt), cwd=wt)[1].split()
    fused.checked("verify", DETACH, "start", LOOK, fused.script("break-check.sh"), BREAKS, *tests, "--",
                  *run_line.argv(fast), cwd=wt)
    return True


def reject_unnoticed(step_run, reject, record):
    """Waits on the started break-check.sh, fused.Waiting with the wait <record> kept while it still runs; then calls
    reject(step_run, "verify", reason) when it answered `unpinned` for a row."""
    wt = step_run.wt
    fused.wait_over(fused.call(DETACH, "wait", LOOK, cwd=wt)[0], LOOK, record)
    with open(os.path.join(wt, ".tdd", LOOK + ".out")) as f:
        answers = f.read()
    unnoticed = [line.removesuffix(UNPINNED) for line in answers.splitlines() if line.endswith(UNPINNED)]
    if unnoticed:
        reject(step_run, "verify", "REJECT: no test left notices these breaks, so keep one pin that notices each:\n"
               + "".join(row + "\n" for row in unnoticed))


def migrate_range(n, wt):
    """<base>..<tip> of the own commits of the last migrate step before the open step."""
    for step in ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(wt, n))):
        if step.state == ledger.STATE_OPEN:
            break
        if ledger.MIGRATE_PHASE in ledger.listed_phases(step.text):
            migrate = step.text
    commits = case_history.step_commits(migrate, n)
    ordered = fused.checked("verify", "git", "rev-list", "--no-walk=sorted", *commits, cwd=wt).split()
    return "%s~1..%s" % (ordered[-1], ordered[0])
