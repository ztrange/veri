"""replacement-proof.sh's proof of a replacement group, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import case_history
import case_reader
import detect_test_command
import entry
import extract_result
import ledger
import run_dir
import surround_mutants
import tunables

USAGE = "usage: replacement-proof.sh <n>"
EACH_FILE = 'one=$1; shift; for case; do sh -c "$one" sh "$case" || exit; done'
REPORT = ".tdd/develop-breaks.out"


def ready_group(n):
    """The ⟦replacement⟧ steps before the open step when that step is at its migrate phase, else none."""
    steps = ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(".", n)))
    current = next((at for at, step in enumerate(steps) if step.state == ledger.STATE_OPEN), None)
    if current is None or ledger.next_phase(steps[current].text) != "migrate":
        return []
    return [step.text for step in steps[:current] if ledger.has_kind(step.text, ledger.REPLACEMENT_MARK)]


def python_cases(rev, path):
    """The pytest ids, without the file, of the cases the file at <rev> defines."""
    return set(case_reader.pytest_ids(case_history.text_at(rev, path, quiet=True)))


def cases_added(group, n):
    """The <file>::<case> ids of the test cases the own commits of <group>'s steps added."""
    return sorted({f"{path}::{case}"
                   for step in group for sha in case_history.step_commits(step, n)
                   for path in case_history.paths_holding(sha, "def test_")
                   for case in (python_cases(sha, path) - python_cases(sha + "~1", path)) & python_cases("HEAD", path)})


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
    results = surround_mutants.verdicts(table, ["sh", "-c", EACH_FILE, "sh", one, *cases_added(group, n)])
    owed, _ = tunables.resolve("VERI_SURROUND_MUTANTS")
    return 1 if surround_mutants.SURVIVED in results or surround_mutants.short(results, owed) else 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
