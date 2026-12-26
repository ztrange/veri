"""replacement-proof.sh's proof of a replacement group, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import case_history
import detect_test_command
import entry
import extract_result
import ledger
import run_dir
import surround_mutants
import tunables

USAGE = "usage: replacement-proof.sh <n>"
EACH_FILE = 'one=$1; shift; for file; do sh -c "$one" sh "$file" || exit; done'
REPORT = ".tdd/develop-breaks.out"


def ready_group(n):
    """The ⟦replacement⟧ steps before the open step when that step is at its migrate phase, else none."""
    steps = ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(".", n)))
    current = next((at for at, step in enumerate(steps) if step.state == ledger.STATE_OPEN), None)
    if current is None or ledger.next_phase(steps[current].text) != "migrate":
        return []
    return [step.text for step in steps[:current] if ledger.has_kind(step.text, ledger.REPLACEMENT_MARK)]


def files_given_cases(group, n):
    """The files the own commits of <group>'s steps added test cases to."""
    return sorted({path
                   for step in group for sha in case_history.step_commits(step, n)
                   for path in case_history.paths_holding(sha, "def test_")
                   if case_history.cases_at(sha, path).keys() - case_history.cases_at(sha + "~1", path).keys()})


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    n = argv[0]
    group = ready_group(n)
    if not group:
        return entry.refuse("replacement-proof.sh: no group is ready to prove")
    with open(REPORT) as handle:
        table = surround_mutants.rows(extract_result.extract(handle.read()))
    one = os.fsdecode(detect_test_command.resolved("one test file", None, "."))
    results = surround_mutants.verdicts(table, ["sh", "-c", EACH_FILE, "sh", one, *files_given_cases(group, n)])
    owed, _ = tunables.resolve("VERI_SURROUND_MUTANTS")
    return 1 if surround_mutants.SURVIVED in results or surround_mutants.short(results, owed) else 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
