"""skill-edit-step.sh's entry point, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import subprocess
import sys
import types

import event
import graded_file
import requirements
import skill_edit_attempts
import skill_edit_files
import skill_edit_guard
import skill_edit_rows
import skill_edit_tracing
import tunables

USAGE = ("usage: skill-edit-step.sh [--change \"<change>\"] [--added \"<step>\"] <issue-body-file> <unit-file>"
         " [<pin-file>...]")
BUDGET = "VERI_SKILL_EDIT_BUDGET"
ADDED_FLAG, CHANGE_FLAG, SCOPE_FLAG = "--added", "--change", "--scope"


apply = skill_edit_rows.apply
unit_rows = skill_edit_rows.unit_rows


def _guard(unit, base, issue, pins, own=()):
    try:
        stray = skill_edit_guard.offending(unit, base, pins)
    except skill_edit_guard.Refusal as refusal:
        print(refusal, file=sys.stderr)
        return 2, ""
    offending = [p for p in stray if p != issue and p not in own]
    return int(bool(offending)), "".join(p + "\n" for p in offending)


def _signature(graded, unit):
    for line in (graded or b"").decode("utf-8", "replace").splitlines():
        cells = line.split()
        if [graded_file.graded_fields(c)[0] for c in cells[:1]] == [unit]:
            return cells[1:2]
    return None


def _id_complaints(issue_rows):
    """The lines refusing the rows' IDs, none when they are sound."""
    for row in issue_rows:
        if not requirements.well_formed_row_id(skill_edit_rows.row_id(row)):
            return ["Requirement row ID is none of <prefix><digits>, <prefix><next>"
                    " or <prefix><digits><letters>" + skill_edit_rows.REWORD + ": " + skill_edit_rows.row_id(row)]
    explicit = [skill_edit_rows.row_id(r) for r in issue_rows if not skill_edit_rows.row_id(r).endswith("<next>")]
    for dup in explicit:
        if explicit.count(dup) > 1:
            return ["Requirement rows resolve to the same ID twice: " + dup]
    return []


def _complaints(argv):
    """The lines refusing the request, none when it is sound."""
    if len(argv) < 2:
        return [USAGE]
    issue, unit = argv[:2]
    budget = tunables.get(BUDGET)
    if not tunables.parses(BUDGET, budget):
        return [BUDGET + " must be a whole number >= 1: " + budget]
    refusal = skill_edit_rows.refusal(issue, unit)
    if refusal:
        return [refusal]
    issue_rows = skill_edit_rows.unit_rows(issue, unit)
    bad_ids = _id_complaints(issue_rows)
    if bad_ids:
        return bad_ids
    path = requirements.list_path(unit)
    stated = "Requirement row %s" + skill_edit_rows.REWORD + " states the full text the unit already holds under %s"
    incoming = skill_edit_rows.IncomingRows(issue_rows, path, unit)
    duplicated = [stated % pair for pair in skill_edit_rows.duplicated_rewords(incoming)]
    if duplicated:
        return duplicated
    foreign = skill_edit_rows.foreign_rows(incoming)
    if foreign:
        return foreign
    texts = skill_edit_rows.listed_texts(path, unit)
    return ["Requirement row ID already held with different text: %s (existing: %s) (incoming: %s)"
            % (skill_edit_rows.row_id(r), texts[skill_edit_rows.row_id(r)], skill_edit_rows.row_text(r))
            for r in skill_edit_rows.clashes(incoming)]


def _drop_graded_lines(graded_target, units):
    if os.path.exists(graded_target):
        with open(graded_target, encoding="utf-8") as f:
            kept = [ln for ln in f.read().splitlines() if graded_file.graded_fields(ln)[0] not in units]
        with open(graded_target, "w", encoding="utf-8") as f:
            f.write("".join(ln + "\n" for ln in kept))


def _commit_emptied(path, graded_target, unit):
    files = [path] + [graded_target] * os.path.exists(graded_target)
    subprocess.run(["git", "add", *files], check=True)
    subprocess.run(["git", "commit", "-q", "-m", "docs: requirements for %s, graded" % unit, *files], check=True)
    return 0


def _apply_rows(issue, unit):
    """Writes the issue's rows into the requirements list and says what that changed."""
    path, graded_target = requirements.list_path(unit), graded_file.graded_path(unit)
    signed = _signature(skill_edit_files.read_existing([graded_target]).get(graded_target), unit)
    listed, texts = skill_edit_rows.listed_ids(path, unit), skill_edit_rows.listed_texts(path, unit)
    fresh = any(skill_edit_rows.row_id(r) not in listed
                or skill_edit_rows.row_text(r) != texts.get(skill_edit_rows.row_id(r))
                for r in skill_edit_rows.unit_rows(issue, unit))
    held = skill_edit_rows.claimed(path, unit)
    filled = skill_edit_rows.filled_sections(path)
    moved = skill_edit_rows.apply(issue, unit)
    _drop_graded_lines(graded_target, filled - skill_edit_rows.filled_sections(path))
    rows = [(i, t) for i, t in skill_edit_rows.listed_texts(path, unit).items() if texts.get(i) != t]
    return types.SimpleNamespace(signed=signed, fresh=fresh, held=held, moved=moved,
                                 rows=skill_edit_tracing.IssueRows(rows, issue))


def _grade_before_author(step, changed):
    """(None, (graded, said)) for the unit as it stands, else (the exit code that ends the step, None)."""
    unit, added, change = step.unit, step.flags[ADDED_FLAG], step.flags[CHANGE_FLAG]
    path, graded_target = requirements.list_path(unit), graded_file.graded_path(unit)
    if os.path.getsize(skill_edit_rows.unit_file(unit)):
        request = skill_edit_tracing.TraceRequest(unit, changed.rows, [])
        stop = skill_edit_tracing.traced(request)[0] if added is not None and change is None else None
        if stop:
            step.undo()
            return stop, None
        graded, said = skill_edit_attempts.grade(path, unit)
    else:
        graded, said = 1, "FAIL: unit is empty\n"
    if (added is not None and graded == 0 and change is None and not changed.fresh
            and changed.signed == _signature(skill_edit_files.read_existing([graded_target]).get(graded_target), unit)):
        print("added step graded PASS before any author ran, so no prose would change: " + added, file=sys.stderr)
        step.undo()
        return 2, None
    return None, (graded, said)


def _graded_outcome(step, changed):
    stop, verdict = _grade_before_author(step, changed)
    if stop is not None:
        return stop, None
    return None, (changed.moved, changed.rows, *verdict)


def _unclaimed_stop(step):
    """The exit code ending a step on a unit no requirements list claims, the files put back after a refusal."""
    added = step.flags[ADDED_FLAG]
    if added is not None:
        print("added step names a unit no requirements list claims, so nothing would change: " + added,
              file=sys.stderr)
        step.undo()
        return 2
    return 3


def settle_rows(step):
    """(None, (moved, rows, graded, said)) once the rows are applied and graded, else (the exit code that ends the
    step, None)."""
    changed = _apply_rows(step.issue, step.unit)
    path = requirements.list_path(step.unit)
    if not skill_edit_rows.claimed(path, step.unit):
        if changed.held:
            return _commit_emptied(path, graded_file.graded_path(step.unit), step.unit), None
        return _unclaimed_stop(step), None
    stop, verdict = _grade_before_author(step, changed)
    if stop is not None:
        return stop, None
    return None, (changed.moved, changed.rows, *verdict)


def _before_author(step):
    """(None, (moved, rows, graded, said)) once the rows are applied and graded, else (the exit code that ends the
    step, None)."""
    unit = step.unit
    path, graded_target = requirements.list_path(unit), graded_file.graded_path(unit)
    changed = _apply_rows(step.issue, unit)
    if changed.held and not skill_edit_rows.claimed(path, unit):
        return _commit_emptied(path, graded_target, unit), None
    if not skill_edit_rows.claimed(path, unit):
        return _unclaimed_stop(step), None
    return _graded_outcome(step, changed)


def _author_due(graded, change):
    return graded == 1 or change is not None


def _author_phase(step, job, verdict, snapshot):
    """None when the unit ends graded PASS, else the exit code that ends the step."""
    if _author_due(verdict[0], job.change):
        stray, named = job.guard()
        if stray:
            sys.stderr.write("".join("skill-edit-step.sh: stray path: " + p for p in named.splitlines(True)))
            step.undo()
            return 2
    graded, said = skill_edit_attempts.author_attempts(job, verdict, snapshot)
    if graded:
        step.undo()
        if graded == 1:
            sys.stdout.write(said)
        return graded
    return None


def _commit_phase(job, applied):
    """Commits the graded unit: 0 when an author was due, else 3."""
    moved, _, graded, _ = applied
    authored = _author_due(graded, job.change)
    if not authored:
        event.append_at(event.RunPlace(".", event.context(os.environ)), "skill-edit-no-author", ["unit=" + job.unit])
    files = ([requirements.list_path(job.unit), graded_file.graded_path(job.unit)]
             + [skill_edit_rows.unit_file(job.unit)] * (authored or moved) + job.pins * authored)
    subprocess.run(["git", "add", *files], check=True)
    subprocess.run(["git", "commit", "-q", "-m", "docs: requirements for %s, graded" % job.unit, *files], check=True)
    return 0 if authored else 3


def _parse_flags(argv):
    """(flags, scope, the arguments left after them)."""
    flags = {ADDED_FLAG: None, CHANGE_FLAG: None}
    scope = []
    while len(argv) >= 4 and (argv[0] in flags or argv[0] == SCOPE_FLAG):
        if argv[0] == SCOPE_FLAG:
            scope.append(argv[1])
        else:
            flags[argv[0]] = argv[1]
        argv = argv[2:]
    return flags, scope, argv


def main(argv):
    flags, scope, argv = _parse_flags(argv)
    complaints = _complaints(argv)
    for complaint in complaints:
        print(complaint, file=sys.stderr)
    if complaints:
        return 2
    issue, unit, *pins = argv
    base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    path = requirements.list_path(unit)
    graded_target = graded_file.graded_path(unit)
    file = skill_edit_rows.unit_file(unit)
    snapshot = skill_edit_files.read_existing((path, file, graded_target))

    def undo():
        skill_edit_files.restore(snapshot, path, file, graded_target)

    step = types.SimpleNamespace(issue=issue, unit=unit, flags=flags, undo=undo)
    stop, applied = _before_author(step)
    if stop is not None:
        return stop
    _, rows, graded, said = applied

    def guard():
        return _guard(unit, base, issue, pins, [graded_target])

    job = types.SimpleNamespace(unit=unit, pins=pins, change=flags[CHANGE_FLAG], rows=rows, guard=guard,
                               scope=scope)
    stop = _author_phase(step, job, (graded, said), snapshot)
    if stop:
        return stop
    return _commit_phase(job, applied)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
