"""The bounded author attempts of a skill-edit step."""
import collections
import os
import tempfile

import grade_prose
import grader_leaf
import leaf
import requirements
import skill_edit_files
import skill_edit_rows
import skill_edit_scope
import skill_edit_trace
import skill_edit_tracing
import tunables
from paths import SCRIPTS

BUDGET = "VERI_SKILL_EDIT_BUDGET"

_attempt = [1]
_pins = [()]
_change = [None]

_BeforeAuthor = collections.namedtuple("_BeforeAuthor", "snapshot before given listing")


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


def grade(path, unit):
    grading = grade_prose.grade_unit(path, unit)
    return grading.code, grading.out


def _restore_stray(tree, present, named):
    skip = {".git", skill_edit_files.TDD_DIR}
    skill_edit_files.restore(tree, *[n for n in named.splitlines()
                                     if n in tree or (os.path.normpath(n) not in present
                                                      and not skip & set(os.path.normpath(n).split(os.sep)))])


def _regrade(job, snapshot):
    """(None, the verdict on the authored unit) when the trace lets the step go on, else (the exit code that ends it,
    None)."""
    file = skill_edit_rows.unit_file(job.unit)
    authored = skill_edit_files.read_existing([file])
    sentences = skill_edit_trace.changed_sentences(skill_edit_files.unit_text_in(snapshot, job.unit),
                                                  skill_edit_files.unit_text_in(authored, job.unit))
    stop, untraced = skill_edit_tracing.traced(skill_edit_tracing.TraceRequest(job.unit, job.rows, sentences))
    if stop:
        return stop, None
    if untraced:
        return None, (1, "".join(line + "\n" for line in untraced))
    return None, grade(requirements.list_path(job.unit), job.unit)


def _judge(job, read):
    """(None, the verdict on one attempt), else (the exit code that ends the step, None); `read.listing` is the tree as
    the author found it and `read.given` the unit and list
    as that attempt got them."""
    file, path = skill_edit_rows.unit_file(job.unit), requirements.list_path(job.unit)
    graded, said = job.guard()
    if graded == 1:
        _restore_stray(*read.listing, said)
    if not graded:
        graded, said = skill_edit_scope.scope_verdict(job, file, read.before)
    unchanged = all(skill_edit_files.read_existing([f]).get(f) == read.given.get(f) for f in (file, path))
    if not graded:
        stop, regraded = _regrade(job, read.snapshot)
        if stop:
            return stop, None
        graded, said = regraded
    if job.change is not None and graded == 0 and unchanged:
        graded, said = 1, "FAIL: the author left the prose and the rows unchanged\n"
    return None, (graded, said)


def author_attempts(job, verdict, snapshot):
    """The (exit code, text) the author attempts leave, starting from `verdict`; the text is empty when an attempt
    ends the step early."""
    _change[0] = job.change
    graded, said = verdict
    file, path = skill_edit_rows.unit_file(job.unit), requirements.list_path(job.unit)
    before = skill_edit_files.read_existing([file, path, *job.pins])
    for attempt in range(1, int(tunables.get(BUDGET)) + 1):
        if graded != 1 and not (job.change is not None and attempt == 1):
            break
        _attempt[0] = attempt
        _pins[0] = job.pins
        tree, present = skill_edit_files.tree()
        given = skill_edit_files.read_existing([file, path])
        read = _BeforeAuthor(snapshot, before, given, (tree, present))
        if _author(job.unit, path, said):
            return 2, ""
        stop, judged = _judge(job, read)
        if stop:
            skill_edit_files.restore(before, *before)
            return stop, ""
        graded, said = judged
        if graded == 1:
            skill_edit_files.restore(before, *before)
            for row_id, text in job.rows:
                skill_edit_rows.reword(path, job.unit, row_id, text)
    return graded, said
