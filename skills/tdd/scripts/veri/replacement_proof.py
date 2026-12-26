"""replacement-proof.sh's proof of a replacement group, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import case_history
import case_reader
import detect_test_command
import entry
import extract_result
import git
import ledger
import run_dir
import surround_mutants
import tunables

USAGE = "usage: replacement-proof.sh <n>"
EACH_FILE = 'one=$1; shift; for case; do sh -c "$one" sh "$case" || exit; done'
REPORT = ".tdd/develop-breaks.out"


def ready_group(n):
    """The open step and the ⟦replacement⟧ steps before it when it is at its migrate phase, else (None, [])."""
    steps = ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(".", n)))
    current = next((at for at, step in enumerate(steps) if step.state == ledger.STATE_OPEN), None)
    if current is None or ledger.next_phase(steps[current].text) != "migrate":
        return None, []
    group = [step.text for step in steps[:current] if ledger.has_kind(step.text, ledger.REPLACEMENT_MARK)]
    return steps[current], group


def record_proof(n, migrate):
    """End <migrate>'s ledger line with the proof mark and commit the ledger."""
    path = run_dir.ledger(".", n)
    lines = ledger.read_ledger(path).split("\n")
    lines[lines.index(ledger.open_step_line(migrate.text))] += ledger.mark("proof", "done")
    ledger.rewrite_ledger(path, "\n".join(lines))
    git.out("commit", "-m", "plan: replacement group proven (#%s)" % n, "--", path)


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
    migrate, group = ready_group(n)
    if not group:
        return entry.refuse("replacement-proof.sh: no group is ready to prove")
    with open(REPORT) as handle:
        table = surround_mutants.rows(extract_result.extract(handle.read()))
    one = os.fsdecode(detect_test_command.resolved("one test file", None, "."))
    results = surround_mutants.verdicts(table, ["sh", "-c", EACH_FILE, "sh", one, *cases_added(group, n)])
    if "no-answer" in results or all(result == surround_mutants.UNAPPLIED for result in results):
        return 2
    owed, _ = tunables.resolve("VERI_SURROUND_MUTANTS")
    if surround_mutants.SURVIVED in results or surround_mutants.short(results, owed):
        return 1
    record_proof(n, migrate)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
