"""The correction of an issue row the trace called untrue."""
import os
import re
import sys

import event
import fused
import issue_body
import prompt_template
import requirements
import tunables
from extract_result import extract
from github import gh_issue_view
from github_queue import replace_body
from paths import SCRIPTS


def _run_leaf(leaf, pairs):
    """Runs the leaf to its end on its template filled with `pairs`, and returns its answer."""
    stem = ".tdd/" + leaf
    template = prompt_template.read(os.path.join(SCRIPTS, "prompts", leaf + ".md"))
    with open(stem + ".prompt", "wb") as f:
        f.write(prompt_template.fill(template, [(name, value.encode()) for name, value in pairs]))
    fused.launch("row", ".", leaf, "run-leaf.sh", stem + ".prompt", env=None, out=stem + ".out", err=stem + ".err")
    fused.call(fused.script("wait-leaf.sh"), leaf)
    with open(stem + ".log") as f:
        return extract(f.read())


def _leaf_lines(leaf, pairs, answers):
    """Runs the leaf until `answers` takes its answer's lines, relaunching it up to VERI_NO_VERDICT_RETRIES times;
    those lines, or None when it takes none."""
    for attempt in range(1 + tunables.tokens(tunables.get("VERI_NO_VERDICT_RETRIES"))):
        if attempt:
            event.mark_at(event.RunPlace("", event.context(os.environ)), "relaunch", ["cause=no-verdict"])
        lines = _run_leaf(leaf, pairs).strip().split("\n")
        if answers(lines):
            return lines


def _no_verdict(leaf, wanted):
    print("skill-edit-step.sh: no-verdict: the %s leaf answered no %s line" % (leaf, wanted), file=sys.stderr)
    return 2


def _issue_sections(path):
    with open(path) as f:
        body = f.read()
    lines = body.split("\n")
    return "\n".join("\n".join([heading, *lines[start:end]])
                     for heading in ("## Problem", "## Goal", issue_body.CRITERIA)
                     for start, end in issue_body.spans(body, heading))


def _write_row(number, row_id, old, new):
    """Writes issue <number>'s body, read now, back with <new> as the Requirement cell of one table row holding <old>,
    the row of <row_id> before any other."""
    lines = gh_issue_view(number, "body")[:-1].split("\n")
    held = [i for i, line in enumerate(lines)
            if line.startswith("|") and requirements.split_cells(line)[2] == old]
    target = min(held, key=lambda i: requirements.split_cells(lines[i])[1] != row_id)
    parts = re.split(r"(?<!\\)(\|)", lines[target])
    parts[4] = " %s " % new
    lines[target] = "".join(parts)
    replace_body(number, "\n".join(lines))


def propose(request, line):
    """Launches the develop-row leaf on the row of the UNTRACED `line`, then the verify-row leaf on the text it
    answers with; prints the last line of each answer to stderr, the verify-row one first;
    2 when that line is no ROW line with text or CANNOT line for the row's ID,
    or the answer holds a line of each, or two differing ROW lines for that ID, else None;
    nothing when the request's rows come from no file named issue-<n>-body."""
    issue = getattr(request.rows, "issue", "")
    if not re.fullmatch(r"issue-\d+-body", os.path.basename(issue)):
        return
    _, row_id, reason = line.split(None, 2)
    old = dict(request.rows)[row_id]
    pairs = ((b"UNIT", request.unit), (b"ID", row_id), (b"ROW", old), (b"REASON", reason))

    def proposed(lines):
        last = lines[-1]
        kinds = {answered.split(" ")[0] for answered in lines}
        asked = last.split(" ")[:2] in (["ROW", row_id], ["CANNOT", row_id]) and last != "ROW " + row_id
        rows = {answered for answered in lines if answered.split(" ")[:2] == ["ROW", row_id]}
        return asked and not {"ROW", "CANNOT"} <= kinds and len(rows) < 2

    lines = _leaf_lines("develop-row", pairs, proposed)
    if not lines:
        return _no_verdict("develop-row", "single ROW or CANNOT")
    last = lines[-1]
    new = re.match(r"ROW \S+ (.+)", last)
    if new:
        lines = _leaf_lines("verify-row", ((b"OLD", old), (b"NEW", new[1]), (b"ISSUE", _issue_sections(issue))),
                            lambda lines: lines[-1].split(" ")[0] in ("PASS", "REJECT")
                            and not {"PASS", "REJECT"} <= {answered.split(" ")[0] for answered in lines})
        if not lines:
            return _no_verdict("verify-row", "PASS or REJECT")
        print(lines[-1], file=sys.stderr)
        if lines[-1].split(" ")[0] == "PASS":
            _write_row(re.search(r"\d+", os.path.basename(issue))[0], row_id, old, new[1])
    print(last, file=sys.stderr)
