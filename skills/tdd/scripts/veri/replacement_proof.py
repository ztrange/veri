"""replacement-proof.sh's proof of a replacement group, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import add_ledger_step
import case_history
import case_reader
import detect_test_command
import entry
import extract_result
import fused
import git
import ledger
import run_dir
import surround_mutants
import tunables

USAGE = "usage: replacement-proof.sh <n> [--files]"
CHECKOUT = "."
MIGRATE = "migrate"
REMOVE = "remove the code behind the surviving break "


def ready_group(n, wt=CHECKOUT):
    """The open step, its own group's ⟦replacement⟧ steps and surround steps when it is at its migrate phase,
    else (None, [], [])."""
    steps = ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(wt, n)))
    current = next((at for at, step in enumerate(steps) if step.state == ledger.STATE_OPEN), None)
    if current is None or ledger.next_phase(steps[current].text) != MIGRATE:
        return None, [], []
    start = max((at for at in range(current) if {"seam", MIGRATE} & set(ledger.listed_phases(steps[at].text))),
                default=current)
    own = steps[start:current]
    group = [step.text for step in own if ledger.has_kind(step.text, ledger.REPLACEMENT_MARK)]
    pins = [step.text for step in own if "surround" in ledger.listed_phases(step.text)]
    return steps[current], group, pins


def record_proof(n, migrate):
    """End <migrate>'s ledger line with the proof mark and commit the ledger."""
    path = run_dir.ledger(CHECKOUT, n)
    lines = ledger.read_ledger(path).split("\n")
    lines[lines.index(ledger.open_step_line(migrate.text))] += ledger.mark("proof", "done")
    ledger.rewrite_ledger(path, "\n".join(lines))
    git.out("commit", "-m", "plan: replacement group proven (#%s)" % n, "--", path)


def rebuilt(n, migrate):
    """True when the steps of <migrate>'s own group already hold a rebuild pair."""
    steps = ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(CHECKOUT, n)))
    for step in reversed(steps[:steps.index(migrate)]):
        if MIGRATE in ledger.listed_phases(step.text):
            break
        if step.text.startswith(REMOVE):
            return True
    return False


def bail_unproven(n, survivors):
    """Bail replacement-unproven with a note naming each of <survivors>; bail.sh's exit code."""
    note_file = ".tdd/replacement-unproven.note"
    with open(note_file, "w", encoding="utf-8") as note:
        note.write("".join("survived: %s\n" % ledger.flat(" | ".join(row)) for row in survivors))
    return fused.call(fused.script("bail.sh"), n, "replacement-unproven", "replacement-proof",
                      "--note-file", note_file)[0]


def append_rebuilds(n, migrate, survivors):
    """Append a rebuild pair per surviving row before <migrate> and commit; non-zero when not appended."""
    path = run_dir.ledger(CHECKOUT, n)
    texts = [text % ledger.flat(" | ".join(row))
             for row in survivors
             for text in (REMOVE + "%s " + ledger.DIFF_CHECKED_MARK,
                          "build the behaviour of the surviving break %s " + ledger.REPLACEMENT_MARK)]
    request = add_ledger_step.Request(path, "before", ledger.open_step_line(migrate.text), tuple(texts))
    refused = add_ledger_step.add(request, add_ledger_step.Options(commit=False))
    if refused:
        return refused
    paths = [path, ledger.added_file(path)]
    git.out("add", "--", *paths)
    git.out("commit", "-m", "plan: rebuild the surviving rows (#%s)" % n, "--", *paths)


def case_names(rev, path):
    """The cases the file at <rev> defines; a pytest file's as their ids without the file."""
    text = case_history.text_at(rev, path, quiet=True)
    if path.endswith(".py"):
        return set(case_reader.pytest_ids(text))
    return {name for name, _ in case_reader.cut_cases(text)}


def cases_added(group, n, at="HEAD"):
    """What runs the test cases the own commits of <group>'s steps added that are still at <at>: a <file>::<case>
    id per pytest case, else the whole file."""
    case_needles = ("def test_", "func Test", "t(")
    return sorted({f"{path}::{case}" if path.endswith(".py") else path
                   for step in group for sha in case_history.step_commits(step, n)
                   for changed in [set(case_history.paths_changed(sha))]
                   for needle in case_needles for path in changed.intersection(case_history.paths_holding(sha, needle))
                   for case in (case_names(sha, path) - case_names(sha + "~1", path)) & case_names(at, path)})


def files_added(group, n):
    """The non-test files the own commits of <group>'s steps added that are still at HEAD."""
    listing = ("diff-tree", "-r", "-z", "--name-only", "--diff-filter=A")
    added = {path for step in group for sha in case_history.step_commits(step, n)
             for path in git.out(*listing, sha + "~1", sha).split("\0")}
    held = git.out("ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0")
    return sorted(path for path in added.intersection(held) if path and not case_reader.is_test_path(path))


def changed_by(group, n):
    """The paths the own commits of <group>'s steps changed."""
    return {path for step in group for sha in case_history.step_commits(step, n)
            for path in case_history.paths_changed(sha)}


def component_files(group, n):
    """files_added of every ⟦replacement⟧ step of the plan, cut to what <group>'s own commits changed."""
    steps = ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(CHECKOUT, n)))
    built = [step.text for step in steps if ledger.has_kind(step.text, ledger.REPLACEMENT_MARK)]
    changed, own = changed_by(group, n), files_added(group, n)
    return [path for path in files_added(built, n) if path in changed and (path in own or not path.startswith(".tdd/"))]


def with_earlier_groups(group, n):
    """<group> plus the ⟦replacement⟧ steps of each earlier group that changed one of its component files."""
    earlier = [[]]
    for step in ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(CHECKOUT, n))):
        if step.state == ledger.STATE_OPEN:
            break
        if "seam" in ledger.listed_phases(step.text):
            earlier.append([])
        elif ledger.has_kind(step.text, ledger.REPLACEMENT_MARK) and step.text not in group:
            earlier[-1].append(step.text)
    found = list(group)
    touched = [(steps, {path for path in changed_by(steps, n)
                        if not path.startswith(".tdd/") and not case_reader.is_test_path(path)})
               for steps in earlier]
    components = set(component_files(group, n)) if any(paths for _, paths in touched) else set()
    for steps, paths in touched:
        if paths & components:
            found += steps
    return found


def main(argv):
    case_history.kept_answers = {}
    try:
        return _main(argv)
    finally:
        case_history.kept_answers = None


def _main(argv):
    files = argv[1:] == ["--files"]
    if len(argv) != 1 + files:
        return entry.refuse(usage=USAGE)
    n = argv[0]
    migrate, group, pins = ready_group(n)
    if not group:
        return entry.refuse("replacement-proof.sh: no group is ready to prove")
    if files:
        for path in component_files(group, n):
            print(path)
        return 0
    with open(".tdd/develop-breaks.out") as handle:
        table = list(dict.fromkeys(surround_mutants.rows(extract_result.extract(handle.read()))))
    one = os.fsdecode(detect_test_command.resolved("one test file", None, CHECKOUT))
    own = cases_added(with_earlier_groups(group, n), n)
    mixed = sorted(set(cases_added(group, n)) & set(cases_added(pins, n)))
    if mixed:
        return entry.refuse("replacement-proof.sh: %s also holds a pin, so its own cases cannot run alone" % mixed[0])
    each_file = 'one=$1; shift; for case; do sh -c "$one" sh "$case" || exit; done'
    results = surround_mutants.verdicts(table, ["sh", "-c", each_file, "sh", one, *own])
    owed, _ = tunables.resolve("VERI_SURROUND_MUTANTS")
    code = surround_mutants.exit_code(results, owed) if results else 2
    if not code:
        record_proof(n, migrate)
    survivors = [row for row, result in zip(table, results, strict=True) if result == surround_mutants.SURVIVED]
    if survivors and code != 2:
        failed = bail_unproven(n, survivors) if rebuilt(n, migrate) else append_rebuilds(n, migrate, survivors)
        if failed:
            return 2
    return code


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
