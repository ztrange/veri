"""skill-edit-step.sh's entry point, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import os
import re
import subprocess
import sys
import tempfile
import types

import event
import fused
import grade_prose
import graded_file
import grader_leaf
import leaf
import requirements
import skill_edit_guard
import skill_edit_rows
import skill_edit_trace
import tunables
from paths import SCRIPTS

USAGE = ("usage: skill-edit-step.sh [--change \"<change>\"] [--added \"<step>\"] <issue-body-file> <unit-file>"
         " [<pin-file>...]")
BUDGET = "VERI_SKILL_EDIT_BUDGET"
TDD_DIR = ".tdd"
TRACE_LEAF = "verify-trace-rows"
ADDED_FLAG, CHANGE_FLAG, SCOPE_FLAG = "--added", "--change", "--scope"
TraceRequest = collections.namedtuple("TraceRequest", "unit rows sentences")


_attempt = [1]
_pins = [()]
_change = [None]

apply = skill_edit_rows.apply
unit_rows = skill_edit_rows.unit_rows
malformed_row = skill_edit_rows.malformed_row
_unknown_heading = skill_edit_rows.unknown_heading
_duplicated_rewords = skill_edit_rows.duplicated_rewords


def _answer_text():
    with open(TDD_DIR + "/" + TRACE_LEAF + ".log", encoding="utf-8", errors="replace") as f:
        return f.read()


def _trace_misses(rows, sentences, settled):
    misses = skill_edit_trace.trace_misses(rows, sentences, _answer_text())
    return [[i for i in ids if i not in settled] for ids in misses]


def _untrusted_text():
    with open(os.path.join(SCRIPTS, "prompts", "_leaf-safety.md")) as f:
        return f.read().split("\n\n")[2].strip()


def _author(unit, path, reasons):
    rows = "".join("%s: %s\n" % tuple(r.split("\t", 1)) for r in requirements.claims(path, unit).splitlines())
    text = ("You edit the prose of %s so that it satisfies every requirement below.\n\n%s\n\nUnit: %s\n\n%s\n\n"
            "Requirements:\n%s\nGrader FAIL reasons:\n%s\n"
            % (unit, _untrusted_text(), unit, grade_prose.unit_text(unit), rows, reasons))
    if _change[0]:
        text += "\nChange to make: %s\n" % _change[0]
    if _pins[0]:
        text += ("\nPin files: %s\nUpdate there the checksum or verbatim pin of any sentence of the unit "
                 "you change.\n" % ", ".join(_pins[0]))
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(text)
    env = dict(os.environ)
    env["PATH"] = grader_leaf.modern_python_dir() + env.get("PATH", "")
    try:
        return leaf.launch("author-skill-edit-%d" % _attempt[0], f.name,
                           "--permission-mode", "bypassPermissions", env=env).returncode
    finally:
        os.unlink(f.name)


def _unit_text_in(snapshot, unit):
    """`unit`'s text as `snapshot` holds its file; empty when the file or its heading is not there yet."""
    try:
        return grade_prose.unit_text(unit, lambda f: snapshot.get(f, b"").decode("utf-8", "surrogateescape"))
    except ValueError:
        return ""


def _trace_prompt(request):
    claims = list(request.rows) + [("S%d" % k, s) for k, s in enumerate(request.sentences, 1)]
    with open(os.path.join(SCRIPTS, "prompts", "trace-rows.md")) as f:
        template = f.read().replace("{{UNIT}}", request.unit)
    return template.replace("{{CLAIMS}}", "".join("CLAIM %s %s\n" % claim for claim in claims).rstrip("\n"))


def _trace(request, settled, misses=((), ())):
    stem = TDD_DIR + "/" + TRACE_LEAF
    prompt = stem + ".prompt"
    os.makedirs(TDD_DIR, exist_ok=True)
    with open(prompt, "w") as f:
        f.write(_trace_prompt(request))
        repeated, missing = misses
        for claim_id in repeated:
            f.write("\n\nYour last answer gave claim %s more than one line: answer it in exactly one line." % claim_id)
        for claim_id in missing:
            f.write("\n\nYour last answer gave claim %s no line: answer it in exactly one line." % claim_id)
    fused.launch("trace", ".", TRACE_LEAF, "run-leaf.sh", prompt, env=None, out=stem + ".out", err=stem + ".err")
    fused.call(fused.script("wait-leaf.sh"), TRACE_LEAF)
    lines = skill_edit_trace.trace_lines(_answer_text())
    wanted = skill_edit_trace.wanted_claims(request.rows, request.sentences)
    first = {}
    for line in lines:
        words = line.split()
        if words[1:2] and words[1] in wanted and skill_edit_trace.well_formed(words):
            first.setdefault((words[1], words[0]), line)
    verdicts = collections.Counter(claim_id for claim_id, _ in first)
    settled.update({claim_id: line for (claim_id, _), line in first.items()
                    if verdicts[claim_id] == 1 and claim_id not in settled})
    if not settled.keys() >= set(wanted):
        return None
    return [line for line in settled.values() if line.split()[0] == skill_edit_trace.UNTRACED]


def _grade(path, unit):
    grading = grade_prose.grade_unit(path, unit)
    return grading.code, grading.out


def _guard(unit, base, issue, pins, own=()):
    try:
        stray = skill_edit_guard.offending(unit, base, pins)
    except skill_edit_guard.Refusal as refusal:
        print(refusal, file=sys.stderr)
        return 2, ""
    offending = [p for p in stray if p != issue and p not in own]
    return int(bool(offending)), "".join(p + "\n" for p in offending)


def _restore(snapshot, *names):
    for name in names:
        if name in snapshot:
            with open(name, "wb") as f:
                f.write(snapshot[name])
        elif os.path.exists(name):
            os.unlink(name)


def _read_existing(names):
    snapshot = {}
    for name in names:
        if os.path.exists(name):
            with open(name, "rb") as f:
                snapshot[name] = f.read()
    return snapshot


def _signature(graded, unit):
    for line in (graded or b"").decode("utf-8", "replace").splitlines():
        cells = line.split()
        if [graded_file.graded_fields(c)[0] for c in cells[:1]] == [unit]:
            return cells[1:2]
    return None


def _tree():
    tree = {}
    present = set()
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in (".git", TDD_DIR)]
        present.update(os.path.relpath(os.path.join(root, d)) for d in dirs)
        for name in files:
            path = os.path.relpath(os.path.join(root, name))
            present.add(path)
            with open(path, "rb") as f:
                tree[path] = f.read()
    return tree, present


def _traced(request):
    """(None, the UNTRACED sentence lines) when the trace lets the step go on, else (the exit code that ends it,
    [])."""
    if not request.rows and not request.sentences:
        return None, []
    settled = {}
    answer = _trace(request, settled)
    for _ in range(tunables.tokens(tunables.get("VERI_NO_VERDICT_RETRIES", unless_empty=True))):
        if answer is not None:
            break
        event.mark_at(event.RunPlace("", event.context(os.environ)), "relaunch", ["cause=no-verdict"])
        answer = _trace(request, settled, _trace_misses(request.rows, request.sentences, settled))
    if answer is None:
        kinds = ("answered with two verdicts", "no line")
        named = "".join("; %s: %s" % (kind, " ".join(ids))
                        for kind, ids in zip(kinds, _trace_misses(request.rows, request.sentences, settled),
                                             strict=True) if ids)
        print("skill-edit-step.sh: no-verdict: the %s leaf's answer is not one line per claim" % TRACE_LEAF
              + named, file=sys.stderr)
        return 2, []
    untraced_rows = [line for line in answer if not re.fullmatch(r"S\d+", line.split()[1])]
    if untraced_rows:
        print("skill-edit-step.sh: row-untraced: the %s leaf traced no code for a row\n" % TRACE_LEAF
              + "\n".join(untraced_rows), file=sys.stderr)
        return 1, []
    return None, answer


def _restore_stray(tree, present, named):
    _restore(tree, *[n for n in named.splitlines()
                     if n in tree or (os.path.normpath(n) not in present
                                      and not {".git", TDD_DIR} & set(os.path.normpath(n).split(os.sep)))])


def _regrade(job, snapshot):
    """(None, the verdict on the authored unit) when the trace lets the step go on, else (the exit code that ends it,
    None)."""
    file = skill_edit_rows.unit_file(job.unit)
    sentences = skill_edit_trace.changed_sentences(_unit_text_in(snapshot, job.unit),
                                                  _unit_text_in(_read_existing([file]), job.unit))
    stop, untraced = _traced(TraceRequest(job.unit, job.rows, sentences))
    if stop:
        return stop, None
    if untraced:
        return None, (1, "".join(line + "\n" for line in untraced))
    return None, _grade(requirements.list_path(job.unit), job.unit)


def _blocks(text):
    blocks = []
    for line in text.splitlines(True):
        after_blank = blocks and blocks[-1].splitlines()[-1].strip() == ""
        if blocks and not line.startswith("#") and not re.match(r"(- |\* |\d+\. )", line) \
                and not (after_blank and line.strip() and not line[0].isspace()):
            blocks[-1] += line
        else:
            blocks.append(line)
    return blocks


def _outside_scope(job, old, new):
    """The first line of a block outside the scope that `new` changes or removes, else None."""
    blocks = _blocks(old)
    if not any(span in b for b in blocks for span in job.scope):
        return None
    outside = [b for i, b in enumerate(blocks) if i not in _scoped_indexes(blocks, job.scope)]
    kept = [_trimmed(b) for b in _blocks(new)]
    return next((b.splitlines()[0] for b in outside if _trimmed(b) not in kept), None)


def _level(block):
    match = re.match(r"(#+) ", block)
    return len(match.group(1)) if match else 0


def _scoped_indexes(blocks, scope):
    """Indexes of blocks in a section holding a scope span; the whole unit if no heading is above."""
    scoped = set()
    for i, block in enumerate(blocks):
        if not any(span in block for span in scope):
            continue
        scoped.add(i)
        above = next((j for j in range(i, -1, -1) if _level(blocks[j])), None)
        if above is None:
            scoped.update(range(len(blocks)))
            continue
        level = _level(blocks[above])
        end = next((k for k in range(i + 1, len(blocks)) if 0 < _level(blocks[k]) <= level), len(blocks))
        scoped.update(range(above, end))
    return scoped


def _trimmed(block):
    """`block` without its trailing blank lines."""
    lines = block.splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def _outside_heading(unit, file, old, new):
    """The first line of `file` outside the heading unit's own text that `new` changes, else None."""
    rest = []
    for text in (old, new):
        own = _unit_text_in({file: text.encode("utf-8", "surrogateescape")}, unit)
        rest.append(text.replace(own, "", 1).splitlines())
    return next((a for a, b in zip(rest[0] + [""], rest[1] + [""], strict=False) if a != b), None)


def _scope_verdict(job, file, before):
    """(1, the FAIL reason) when the attempt changed text outside the step's scope, else (0, "")."""
    snapshots = ({file: before.get(file, b"")}, _read_existing([file]))
    old, new = (s.get(file, b"").decode("utf-8", "surrogateescape") for s in snapshots)
    stray = _outside_scope(job, *(_unit_text_in(s, job.unit) for s in snapshots))
    if stray is None:
        stray = _outside_heading(job.unit, file, old, new)
    if stray is None:
        return 0, ""
    return 1, "FAIL: the edit changed text outside the step's scope: %s\n" % stray


def _author_attempts(job, verdict, snapshot):
    """The (exit code, text) the author attempts leave, starting from `verdict`; the text is empty when an attempt
    ends the step early."""
    graded, said = verdict
    file, path = skill_edit_rows.unit_file(job.unit), requirements.list_path(job.unit)
    before = _read_existing([file, path, *job.pins])
    for attempt in range(1, int(tunables.get(BUDGET)) + 1):
        if graded != 1 and not (job.change is not None and attempt == 1):
            break
        _attempt[0] = attempt
        _pins[0] = job.pins
        tree, present = _tree()
        if _author(job.unit, path, said):
            return 2, ""
        graded, said = job.guard()
        if graded == 1:
            _restore_stray(tree, present, said)
        if not graded:
            graded, said = _scope_verdict(job, file, before)
        if not graded:
            stop, regraded = _regrade(job, snapshot)
            if stop:
                _restore(before, *before)
                return stop, ""
            graded, said = regraded
        if (job.change is not None and graded == 0
                and all(_read_existing([f]).get(f) == before.get(f) for f in (file, path))):
            graded, said = 1, "FAIL: the author left the prose and the rows unchanged\n"
        if graded == 1:
            _restore(before, *before)
    return graded, said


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
    for row in issue_rows:
        if not requirements.well_formed_row_id(skill_edit_rows.row_id(row)):
            return ["Requirement row ID is none of <prefix><digits>, <prefix><next>"
                    " or <prefix><digits><letters>" + skill_edit_rows.REWORD + ": " + skill_edit_rows.row_id(row)]
    explicit = [skill_edit_rows.row_id(r) for r in issue_rows if not skill_edit_rows.row_id(r).endswith("<next>")]
    for dup in explicit:
        if explicit.count(dup) > 1:
            return ["Requirement rows resolve to the same ID twice: " + dup]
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


def _before_author(issue, unit, flags, undo):
    """(None, (moved, rows, graded, said)) once the rows are applied and graded, else (the exit code that ends the
    step, None)."""
    added, change = flags[ADDED_FLAG], flags[CHANGE_FLAG]
    path, graded_target = requirements.list_path(unit), graded_file.graded_path(unit)
    signed = _signature(_read_existing([graded_target]).get(graded_target), unit)
    listed, texts = skill_edit_rows.listed_ids(path, unit), skill_edit_rows.listed_texts(path, unit)
    fresh = any(skill_edit_rows.row_id(r) not in listed
                or skill_edit_rows.row_text(r) != texts.get(skill_edit_rows.row_id(r))
                for r in skill_edit_rows.unit_rows(issue, unit))
    held = skill_edit_rows.claimed(path, unit)
    filled = skill_edit_rows.filled_sections(path)
    moved = skill_edit_rows.apply(issue, unit)
    _drop_graded_lines(graded_target, filled - skill_edit_rows.filled_sections(path))
    rows = [(i, t) for i, t in skill_edit_rows.listed_texts(path, unit).items() if texts.get(i) != t]
    if held and not skill_edit_rows.claimed(path, unit):
        return _commit_emptied(path, graded_target, unit), None
    if not skill_edit_rows.claimed(path, unit):
        if added is not None:
            print("added step names a unit no requirements list claims, so nothing would change: " + added,
                  file=sys.stderr)
            undo()
            return 2, None
        return 3, None
    if os.path.getsize(skill_edit_rows.unit_file(unit)):
        stop = _traced(TraceRequest(unit, rows, []))[0] if added is not None and change is None else None
        if stop:
            undo()
            return stop, None
        graded, said = _grade(path, unit)
    else:
        graded, said = 1, "FAIL: unit is empty\n"
    if (added is not None and graded == 0 and change is None and not fresh
            and signed == _signature(_read_existing([graded_target]).get(graded_target), unit)):
        print("added step graded PASS before any author ran, so no prose would change: " + added, file=sys.stderr)
        undo()
        return 2, None
    return None, (moved, rows, graded, said)


def _author_due(graded, change):
    return graded == 1 or change is not None


def _author_phase(job, verdict, snapshot, undo):
    """None when the unit ends graded PASS, else the exit code that ends the step."""
    if _author_due(verdict[0], job.change):
        stray, named = job.guard()
        if stray:
            sys.stderr.write("".join("skill-edit-step.sh: stray path: " + p for p in named.splitlines(True)))
            undo()
            return 2
    _change[0] = job.change
    graded, said = _author_attempts(job, verdict, snapshot)
    if graded:
        undo()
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


def main(argv):
    flags = {ADDED_FLAG: None, CHANGE_FLAG: None}
    scope = []
    while len(argv) >= 4 and (argv[0] in flags or argv[0] == SCOPE_FLAG):
        if argv[0] == SCOPE_FLAG:
            scope.append(argv[1])
        else:
            flags[argv[0]] = argv[1]
        argv = argv[2:]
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
    snapshot = _read_existing((path, file, graded_target))

    def undo():
        _restore(snapshot, path, file, graded_target)

    stop, applied = _before_author(issue, unit, flags, undo)
    if stop is not None:
        return stop
    _, rows, graded, said = applied

    def guard():
        return _guard(unit, base, issue, pins, [graded_target])

    job = types.SimpleNamespace(unit=unit, pins=pins, change=flags[CHANGE_FLAG], rows=rows, guard=guard,
                               scope=scope)
    stop = _author_phase(job, (graded, said), snapshot, undo)
    if stop:
        return stop
    return _commit_phase(job, applied)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
