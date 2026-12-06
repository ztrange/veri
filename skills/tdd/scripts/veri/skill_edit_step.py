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
import leaf
import requirements
import skill_edit_guard
import skill_edit_rows
import tunables
from extract_result import extract
from paths import SCRIPTS

USAGE = ("usage: skill-edit-step.sh [--change \"<change>\"] [--added \"<step>\"] <issue-body-file> <unit-file>"
         " [<pin-file>...]")
BUDGET = "VERI_SKILL_EDIT_BUDGET"
ADDED_FLAG, CHANGE_FLAG = "--added", "--change"
CLAIM_WORDS = TRACED, UNTRACED, NOT_CODE = ("TRACED", "UNTRACED", "NOT-CODE")
TraceRequest = collections.namedtuple("TraceRequest", "unit rows sentences")


_attempt = [1]
_pins = [()]
_change = [None]

apply = skill_edit_rows.apply
unit_rows = skill_edit_rows.unit_rows
malformed_row = skill_edit_rows.malformed_row
_unknown_heading = skill_edit_rows.unknown_heading
_duplicated_rewords = skill_edit_rows.duplicated_rewords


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
    env["PATH"] = grade_prose.modern_python_dir() + env.get("PATH", "")
    try:
        return leaf.launch("author-skill-edit-%d" % _attempt[0], f.name,
                           "--permission-mode", "bypassPermissions", env=env).returncode
    finally:
        os.unlink(f.name)


def _sentences(text):
    """The sentences of `text`: its whitespace runs collapsed, split after each `.`, `!` or `?` that whitespace
    follows."""
    return [s for s in re.split(r"(?<=[.!?])\s+", " ".join(text.split())) if s]


def _changed_sentences(before, after):
    """The sentences of `after` that `before` does not hold, in `after`'s order."""
    held = set(_sentences(before))
    return [s for s in _sentences(after) if s not in held]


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


CLAIM_ID = re.compile(r"[A-Za-z][A-Za-z0-9-]*\d[A-Za-z]*")


def _verb_first(line):
    """`line` with an id-first claim line (`<id> <VERB> ...`) turned verb-first; any other line as it is. Only a first
    word shaped like a claim id flips, so prose such as `All TRACED claims cite HEAD.` stays prose."""
    words = line.split()
    flips = words[1:2] in [[word] for word in CLAIM_WORDS] and CLAIM_ID.fullmatch(words[0])
    return " ".join([words[1], words[0]] + words[2:]) if flips else line


def _trace_answer():
    """(the line as written, the line verb-first) for each claim-word line of the last trace answer."""
    with open(".tdd/verify-trace-rows.log", encoding="utf-8", errors="replace") as f:
        pairs = [(line, _verb_first(line)) for line in map(str.strip, extract(f.read()).splitlines())]
    return [(line, verb) for line, verb in pairs if verb.split()[:1] in [[word] for word in CLAIM_WORDS]]


def _trace_lines():
    return [verb for _, verb in _trace_answer()]


def _wanted_claims(rows, sentences):
    return [claim_id for claim_id, _ in rows] + ["S%d" % k for k in range(1, len(sentences) + 1)]


def _well_formed(words):
    return ((words[0] == NOT_CODE and len(words) > 1)
            or (words[0] == TRACED and len(words) > 2 and re.fullmatch(r"\S+:\d+", words[2]))
            or (words[0] == UNTRACED and len(words) > 2))


def _trace_misses(rows, sentences):
    """(asked claim ids more than one claim-word line names, well-formed or not; asked claim ids no well-formed line
    answers; words a claim-word line names as its id, well-formed or not, that were never asked) in the last trace
    answer, each id named once."""
    wanted = _wanted_claims(rows, sentences)
    lines = list(map(str.split, _trace_lines()))
    named = [words[1] for words in lines if words[1:]]
    ids = [words[1] for words in lines if _well_formed(words)]
    return (list(dict.fromkeys(claim_id for k, claim_id in enumerate(named)
                               if claim_id in wanted and claim_id in named[:k])),
            [claim_id for claim_id in wanted if claim_id not in ids],
            list(dict.fromkeys(claim_id for claim_id in named if claim_id not in wanted)))


def _trace(unit, rows, sentences, misses=((), (), ())):
    name = "verify-trace-rows"
    stem = ".tdd/" + name
    prompt = stem + ".prompt"
    os.makedirs(".tdd", exist_ok=True)
    with open(prompt, "w") as f:
        f.write(_trace_prompt(TraceRequest(unit, rows, sentences)))
        repeated, missing, unknown = misses
        for claim_id in repeated:
            f.write("\n\nYour last answer gave claim %s more than one line: answer it in exactly one line." % claim_id)
        for claim_id in missing:
            f.write("\n\nYour last answer gave claim %s no line: answer it in exactly one line." % claim_id)
        asked_not = [[claim_id] for claim_id in unknown]
        for line in [line for line, verb in (_trace_answer() if unknown else []) if verb.split()[1:2] in asked_not]:
            f.write("\n\nYour last answer held the line `%s`, which answers no claim this prompt asked: answer only"
                    " the claims listed, exactly one line each, shaped `TRACED <id> <file>:<line>`,"
                    " `UNTRACED <id> <why>` or `NOT-CODE <id>`." % line)
    fused.launch("trace", ".", name, "run-leaf.sh", prompt, env=None, out=stem + ".out", err=stem + ".err")
    fused.call(fused.script("wait-leaf.sh"), name)
    lines = _trace_lines()
    wanted = _wanted_claims(rows, sentences)
    answered = [words[1] for words in map(str.split, lines) if _well_formed(words)]
    if len(answered) != len(lines) or sorted(answered) != sorted(wanted):
        return None
    return [line for line in lines if line.split()[0] == UNTRACED]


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
        if [grade_prose.graded_fields(c)[0] for c in cells[:1]] == [unit]:
            return cells[1:2]
    return None


def _tree():
    tree = {}
    present = set()
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in (".git", ".tdd")]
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
    answer = _trace(*request)
    for _ in range(tunables.tokens(tunables.get("VERI_NO_VERDICT_RETRIES", unless_empty=True))):
        if answer is not None:
            break
        event.mark("", event.context(os.environ), "relaunch", ["cause=no-verdict"])
        answer = _trace(*request, _trace_misses(request.rows, request.sentences))
    if answer is None:
        kinds = ("answered more than once", "no line", "never asked")
        named = "".join("; %s: %s" % (kind, " ".join(ids))
                        for kind, ids in zip(kinds, _trace_misses(request.rows, request.sentences), strict=True) if ids)
        print("skill-edit-step.sh: no-verdict: the verify-trace-rows leaf's answer is not one line per claim"
              + named, file=sys.stderr)
        return 2, []
    untraced_rows = [line for line in answer if not re.fullmatch(r"S\d+", line.split()[1])]
    if untraced_rows:
        print("skill-edit-step.sh: row-untraced: the verify-trace-rows leaf traced no code for a row\n"
              + "\n".join(untraced_rows), file=sys.stderr)
        return 1, []
    return None, answer


def _restore_stray(tree, present, named):
    _restore(tree, *[n for n in named.splitlines()
                     if n in tree or (os.path.normpath(n) not in present
                                      and not {".git", ".tdd"} & set(os.path.normpath(n).split(os.sep)))])


def _regrade(job, snapshot):
    """(None, the verdict on the authored unit) when the trace lets the step go on, else (the exit code that ends it,
    None)."""
    file = skill_edit_rows.unit_file(job.unit)
    sentences = _changed_sentences(_unit_text_in(snapshot, job.unit),
                                   _unit_text_in(_read_existing([file]), job.unit))
    stop, untraced = _traced(TraceRequest(job.unit, job.rows, sentences))
    if stop:
        return stop, None
    if untraced:
        return None, (1, "".join(line + "\n" for line in untraced))
    return None, _grade(requirements.list_path(job.unit), job.unit)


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
    duplicated = [stated % pair for pair in skill_edit_rows.duplicated_rewords(issue_rows, path, unit)]
    if duplicated:
        return duplicated
    foreign = skill_edit_rows.foreign_rows(issue_rows, path, unit)
    if foreign:
        return foreign
    texts = skill_edit_rows.listed_texts(path, unit)
    return ["Requirement row ID already held with different text: %s (existing: %s) (incoming: %s)"
            % (skill_edit_rows.row_id(r), texts[skill_edit_rows.row_id(r)], skill_edit_rows.row_text(r))
            for r in skill_edit_rows.clashes(issue_rows, path, unit)]


def _before_author(issue, unit, flags, undo):
    """(None, (moved, rows, graded, said)) once the rows are applied and graded, else (the exit code that ends the
    step, None)."""
    added, change = flags[ADDED_FLAG], flags[CHANGE_FLAG]
    path, graded_file = requirements.list_path(unit), grade_prose.graded_path(unit)
    signed = _signature(_read_existing([graded_file]).get(graded_file), unit)
    listed, texts = skill_edit_rows.listed_ids(path, unit), skill_edit_rows.listed_texts(path, unit)
    fresh = any(skill_edit_rows.row_id(r) not in listed
                or skill_edit_rows.row_text(r) != texts.get(skill_edit_rows.row_id(r))
                for r in skill_edit_rows.unit_rows(issue, unit))
    moved = skill_edit_rows.apply(issue, unit)
    rows = [(i, t) for i, t in skill_edit_rows.listed_texts(path, unit).items() if texts.get(i) != t]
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
            and signed == _signature(_read_existing([graded_file]).get(graded_file), unit)):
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
        event.append(".", event.context(os.environ), "skill-edit-no-author", ["unit=" + job.unit])
    files = ([requirements.list_path(job.unit), grade_prose.graded_path(job.unit)]
             + [skill_edit_rows.unit_file(job.unit)] * (authored or moved) + job.pins * authored)
    subprocess.run(["git", "add", *files], check=True)
    subprocess.run(["git", "commit", "-q", "-m", "docs: requirements for %s, graded" % job.unit, *files], check=True)
    return 0 if authored else 3


def main(argv):
    flags = {ADDED_FLAG: None, CHANGE_FLAG: None}
    while len(argv) >= 4 and argv[0] in flags:
        flags[argv[0]], argv = argv[1], argv[2:]
    complaints = _complaints(argv)
    for complaint in complaints:
        print(complaint, file=sys.stderr)
    if complaints:
        return 2
    issue, unit, *pins = argv
    base = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    path = requirements.list_path(unit)
    graded_file = grade_prose.graded_path(unit)
    file = skill_edit_rows.unit_file(unit)
    snapshot = _read_existing((path, file, graded_file))

    def undo():
        _restore(snapshot, path, file, graded_file)

    stop, applied = _before_author(issue, unit, flags, undo)
    if stop:
        return stop
    _, rows, graded, said = applied

    def guard():
        return _guard(unit, base, issue, pins, [graded_file])

    job = types.SimpleNamespace(unit=unit, pins=pins, change=flags[CHANGE_FLAG], rows=rows, guard=guard)
    stop = _author_phase(job, (graded, said), snapshot, undo)
    if stop:
        return stop
    return _commit_phase(job, applied)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
