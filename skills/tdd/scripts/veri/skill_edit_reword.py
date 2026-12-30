"""The correction of an issue row the trace called untrue."""
import collections
import os
import pathlib
import re
import sys

import comment_post
import event
import event_log
import event_table
import fused
import issue_body
import requirements
import run_dir
import skill_edit_rows
import tunables
from extract_result import extract
from github import NoAnswer, gh_issue_view
from github_queue import replace_body
from paths import SCRIPTS

_ROW = "ROW"
_CANNOT = "CANNOT"
_PASS = "PASS"
_REJECT = "REJECT"
_REWORDED = "row-reworded"
_PREFIX = "skill-edit-step.sh: "
_NO_VERDICT = _PREFIX + "no-verdict: "

_Correction = collections.namedtuple("_Correction", "row_id old new why")
_Rewording = collections.namedtuple("_Rewording", "unit read new")


def _run_leaf(leaf, pairs):
    """Runs the leaf to its end on its template filled with `pairs`, and returns its answer."""
    stem = ".tdd/" + leaf
    with open(os.path.join(SCRIPTS, "prompts", leaf + ".md")) as f:
        prompt = f.read()
    for name, value in pairs:
        prompt = prompt.replace("{{%s}}" % name, value)
    with open(stem + ".prompt", "w") as f:
        f.write(prompt)
    fused.launch("row", ".", leaf, "run-leaf.sh", stem + ".prompt", env=None, out=stem + ".out", err=stem + ".err")
    fused.call(fused.script("wait-leaf.sh"), leaf)
    with open(stem + ".log") as f:
        return extract(f.read())


def _leaf_lines(leaf, pairs, answers):
    """Runs the leaf until `answers` takes its answer's lines, relaunching it up to VERI_NO_VERDICT_RETRIES times;
    those lines, or None when it takes none."""
    for attempt in range(1 + tunables.tokens(tunables.get("VERI_NO_VERDICT_RETRIES", unless_empty=True))):
        if attempt:
            event.mark_at(event.RunPlace("", event.context(os.environ)), "relaunch", [event_table.NO_VERDICT_CAUSE])
        lines = _run_leaf(leaf, pairs).strip().split("\n")
        if answers(lines):
            return lines


def _no_verdict(leaf, wanted):
    print(_NO_VERDICT + "the %s leaf answered no %s line" % (leaf, wanted), file=sys.stderr)
    return 2


def _issue_sections(path):
    with open(path) as f:
        body = f.read()
    lines = body.split("\n")
    return "\n".join("\n".join([heading, *lines[start:end]])
                     for heading in ("## Problem", "## Goal", issue_body.CRITERIA)
                     for start, end in issue_body.spans(body, heading))


def _replaced(body, rewording):
    """<body> with the new text as the Requirement cell of the row under the unit's heading whose ID, Requirement and
    Why are those read; None when it holds no such row."""
    unit, read, new = rewording
    lines = body.split("\n")
    at = [0]

    def feed():
        for at[0], line in enumerate(lines):
            yield line

    targets = [at[0] for heading, line in requirements.requirements_lines(feed())
               if skill_edit_rows.names_unit(heading, unit) and requirements.split_cells(line)[1:4] == read]
    if not targets:
        return None
    lines[targets[0]] = skill_edit_rows.with_requirement(lines[targets[0]], new)
    return "\n".join(lines)


def _write_row(number, issue, body, rewording):
    """Writes <body>, which holds the new text in the row read, to the issue, then puts that text in the file
    <issue> and in the run's captured spec, when it holds the row as read."""
    replace_body(number, body)
    for path in (issue, run_dir.spec("", number)):
        if os.path.exists(path):
            with open(path, newline="") as f:
                copy = f.read()
            replaced = _replaced(copy, rewording)
            if replaced is not None:
                pathlib.Path(path).write_text(replaced)


def _developed(unit, row_id, old, reason):
    """Launches the develop-row leaf; the last line of its answer, or None when that line is no ROW line with text
    or CANNOT line for <row_id>, or the answer holds a line of each, or two differing ROW lines for that ID."""
    def proposed(lines):
        last = lines[-1]
        kinds = {answered.split(" ")[0] for answered in lines}
        asked = last.split(" ")[:2] in ([_ROW, row_id], [_CANNOT, row_id]) and last != _ROW + " " + row_id
        rows = {answered for answered in lines if answered.split(" ")[:2] == [_ROW, row_id]}
        return asked and not {_ROW, _CANNOT} <= kinds and len(rows) < 2

    lines = _leaf_lines("develop-row", (("UNIT", unit), ("ID", row_id), ("ROW", old), ("REASON", reason)),
                        proposed)
    return lines[-1] if lines else None


def propose_and_verify(request, line):
    """Launches the develop-row leaf on the row of the UNTRACED `line`, then the verify-row leaf on the text it
    answers with, writing nothing to the issue; prints the last line of each answer to stderr, the verify-row one
    first; a _Correction, its why the verify-row reason, for a passed text,
    2 when a leaf gives no answer that is taken, else None;
    None, and no leaf launched, when the request's rows come from no file named issue-<n>-body;
    1, and no leaf launched, when the run's journal has a row-reworded event for the unit and row ID."""
    issue = getattr(request.rows, "issue", "")
    if not re.fullmatch(r"issue-\d+-body", os.path.basename(issue)):
        return
    _, row_id, reason = line.split(None, 2)
    if any((e.get("unit"), e.get("id")) == (request.unit, row_id) for e in event_log.events(".", _REWORDED)):
        print(_PREFIX + "row-untraced: the row %s of %s was already corrected in this run"
              % (row_id, request.unit), file=sys.stderr)
        return 1
    old = dict(request.rows)[row_id]
    last = _developed(request.unit, row_id, old, reason)
    if last is None:
        return _no_verdict("develop-row", "single %s or %s" % (_ROW, _CANNOT))
    new = re.match(_ROW + r" \S+ (.+)", last)
    if new:
        lines = _leaf_lines("verify-row", (("OLD", old), ("NEW", new[1]), ("ISSUE", _issue_sections(issue))),
                            lambda lines: lines[-1].split(" ")[0] in (_PASS, _REJECT)
                            and not {_PASS, _REJECT} <= {answered.split(" ")[0] for answered in lines})
        if not lines:
            return _no_verdict("verify-row", "%s or %s" % (_PASS, _REJECT))
        print(lines[-1], file=sys.stderr)
        verdict, _, why = lines[-1].partition(" ")
        if verdict == _PASS:
            return _Correction(row_id, old, new[1], why)
    print(last, file=sys.stderr)


def _no_body():
    print(_NO_VERDICT + "GitHub gave no answer for the issue body", file=sys.stderr)
    return 2


def _writes(body, unit, rows, corrections):
    """For each correction in turn, <body> with it and those before it, and its rewording; None when <body> no
    longer holds one of the rows."""
    writes = []
    for correction in corrections:
        held = [cells[1:4] for cells in rows if cells[2] == correction.old]
        read = min(held, key=lambda cells: cells[0] != correction.row_id)
        rewording = _Rewording(unit, read, correction.new)
        body = _replaced(body, rewording)
        if body is None:
            return None
        writes.append((body, rewording))
    return writes


def _apply(request, number, correction, write):
    """Writes one correction's body to the issue, then records its event, comment and list row;
    2 when the write or the comment fails, else None."""
    row_id, old, new, why = correction
    body, rewording = write
    try:
        _write_row(number, request.rows.issue, body, rewording)
    except NoAnswer:
        return _no_body()
    event.append_at(event.RunPlace(".", event.context(os.environ)), _REWORDED,
                    ["unit=" + request.unit, "id=" + row_id, "old=" + old, "new=" + new])
    text = "### ✏️ Row reworded — %s\n\nOld: %s\n\nNew: %s\n\n%s\n" % (row_id, old, new, why)
    try:
        unrecorded = comment_post.post_and_record(comment_post.Comment(number, _REWORDED, text))
    except NoAnswer:
        unrecorded = 2
    if unrecorded:
        print(_NO_VERDICT + "the row-reworded comment was not confirmed on GitHub or queued; "
              "old: %s new: %s" % (old, new), file=sys.stderr)
        return 2
    skill_edit_rows.reword(requirements.list_path(request.unit), request.unit, row_id, new)
    request.rows[request.rows.index((row_id, old))] = (row_id, new)


def correct(request, corrections):
    """Puts each passed correction's text in the issue, the event log, the issue's comments and the unit's list;
    2 when GitHub gives no answer to the body's read or a write, or a comment is neither confirmed nor queued,
    1, and nothing changed, when GitHub's body, read first, no longer holds every row, else None."""
    if not corrections:
        return
    issue = request.rows.issue
    number = re.search(r"\d+", os.path.basename(issue))[0]
    rows = list(map(requirements.split_cells, skill_edit_rows.unit_rows(issue, request.unit)))
    try:
        body = gh_issue_view(number, "body")[:-1]
    except NoAnswer:
        return _no_body()
    writes = _writes(body, request.unit, rows, corrections)
    if writes is None:
        print(_PREFIX + "row-untraced: the row on GitHub is no longer the one the run read",
              file=sys.stderr)
        return 1
    for correction, write in zip(corrections, writes, strict=True):
        code = _apply(request, number, correction, write)
        if code is not None:
            return code
