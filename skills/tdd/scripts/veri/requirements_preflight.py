"""requirements-preflight.sh's check of an issue's requirements rows, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import glob
import os
import re
import sys
import tempfile

import entry
import grade_prose
import grader_leaf
import issue_body
import leaf
import ledger
import requirements
import skill_edit_rows
import tunables
from extract_result import extract

USAGE = "usage: requirements-preflight.sh <issue-body-file> [<ledger>]\n"


def names_path(line, path):
    """Whether line names path as a whole word: not inside a longer path or word. A following `#` or
    sentence-ending `.` still ends it, so `CLAUDE.md#Commands.` names `CLAUDE.md`."""
    return re.search(r"(?<![\w./-])%s(?![\w/-]|\.\w)" % re.escape(path), line) is not None


MARKER = "CONTRADICTION:"


def contradiction_prompt(unit, held, added):
    """The grader's prompt: the unit's held rows, the issue's new rows, and the `MARKER` reply protocol."""
    return ("An issue adds requirement rows to the unit %s. Say whether any new row contradicts a held row: "
            "both cannot be true of the unit at once. You have no tools: judge from the held and new rows below alone."
            "\n\nHeld rows:\n%s\nNew rows:\n%s\n"
            "End your reply with one line per contradiction, `%s <new-row-id> <held-row-id>`, "
            "or the single line `%s none`.\n"
            % (unit, "".join(r + "\n" for r in held), "".join(r + "\n" for r in added), MARKER, MARKER))


def grader_reply(prompt_path):
    """(reply, None) from the first launch whose `MARKER` lines all read, else (None, the last miss) once
    `VERI_NO_VERDICT_RETRIES` is spent."""
    grader = "grade-contradiction"
    effort = grade_prose.grader_conf().get("effort")
    for _ in range(1 + tunables.tokens(tunables.get("VERI_NO_VERDICT_RETRIES"))):
        ran = leaf.launch(grader, prompt_path, *(() if effort is None else ("--effort", effort)),
                          env=grader_leaf.grader_env(grade_prose.grader_model()))
        if ran.returncode:
            miss = "its leaf exited %d" % ran.returncode
            continue
        with open(os.path.join(".tdd", grader + ".log"), encoding="utf-8") as log:
            reply = extract(log.read())
        answers = re.findall(r"^%s(.*)$" % MARKER, reply, re.M)
        unreadable = [a for a in answers if not re.fullmatch(r" (none|\S+ \S+)", a)]
        if not answers:
            miss = "its reply has no %s line" % MARKER
        elif unreadable:
            miss = MARKER + unreadable[0]
        else:
            return reply, None
    return None, miss


def contradictions(unit, rows):
    """`<new-row-id> contradicts held row <held-row-id>` for each contradiction the grader names between the unit's
    held rows the issue neither rewords nor drops and the issue's rows that are not <reword>-marked, dropped or
    held with the same text."""
    path = requirements.list_path(unit)
    held = skill_edit_rows.listed_texts(path, unit)
    reword = skill_edit_rows.REWORD
    dropped = skill_edit_rows.DROPPED
    replaced = {skill_edit_rows.row_id(r).removesuffix(reword) for r in rows
                if skill_edit_rows.row_id(r).endswith(reword) or skill_edit_rows.row_text(r) == dropped}
    added = [r for r in rows if not skill_edit_rows.row_id(r).endswith(reword)
             and skill_edit_rows.row_text(r) not in (dropped, held.get(skill_edit_rows.row_id(r)))]
    held = {k: v for k, v in held.items() if k not in replaced}
    if not held or not added:
        return []
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(contradiction_prompt(unit, ["%s: %s" % item for item in held.items()], added))
    try:
        reply, miss = grader_reply(f.name)
    finally:
        os.unlink(f.name)
    if miss is not None:
        return ["%s: the contradiction grader gave no answer: %s" % (unit, miss)]
    return ["%s: new row %s contradicts held row %s" % (unit, new, old)
            for new, old in re.findall(r"^%s (\S+) (\S+)$" % MARKER, reply, re.M)]


def issue_units(issue):
    """The unit headings under the issue's `## Requirements`, in first-seen order."""
    units = []
    for heading, line in skill_edit_rows.issue_requirements_lines(issue):
        if line.startswith("### ") and heading not in units:
            units.append(heading)
    return units


def row_checks(issue, units):
    """(malformed, clashing, foreign, contradicted): malformed rows, row IDs held with other text, row IDs another
    section holds, and contradictions."""
    malformed = []
    clashing = []
    foreign = []
    contradicted = []
    for unit in units:
        rows = []
        for row in skill_edit_rows.unit_rows(issue, unit):
            defect = skill_edit_rows.malformed_row([row])
            if defect:
                malformed.append(defect)
            else:
                rows.append(row)
        clashing += [skill_edit_rows.row_id(r)
                     for r in skill_edit_rows.clashes(rows, requirements.list_path(unit), unit)]
        foreign += skill_edit_rows.foreign_rows(rows, requirements.list_path(unit),
                                                unit.removesuffix(skill_edit_rows.NEW_SUFFIX))
        contradicted += contradictions(unit, rows)
    return malformed, clashing, foreign, contradicted


def missing_headings(ledger_path, units):
    """(missing, unitless): the ledger's skill-edit units no heading names, and its skill-edit steps with no unit."""
    missing = []
    unitless = []
    graded = [u for path in requirements.lists() for u in requirements.listed_units(path)]
    for line in open(ledger_path):
        step = re.sub(r"^- \[.\] ", "", line.rstrip("\n"))
        marked = ledger.is_skill_edit(step)
        unit = ledger.unit_of(line) if line.startswith("- [") and marked else None
        if line.startswith("- [") and marked and not unit:
            unitless.append(step)
        held = ledger.is_added(step) and unit in graded
        if unit and not held and not any(skill_edit_rows.names_unit(h, unit) for h in units):
            missing.append(unit)
    return missing, unitless


def measured_mismatches(issue):
    """Each `Measured:` line whose command prints other than its value."""
    measured = []
    for line in requirements.read_lines(issue):
        found = re.fullmatch(r"Measured: `(.+)` prints `(.+)`", line)
        if found:
            command, value = found.groups()
            printed = os.popen(command).read()
            if printed.removesuffix("\n") != value:
                measured.append("%s: expected %s, printed %s" % (line, value, printed))
    return measured


def taken_numbers(issue):
    """Each numbered path the issue names that does not exist while another file holds its number."""
    taken = []
    for line in requirements.read_lines(issue):
        for named in re.finditer(r"([\w./-]*/)(\d+-)[\w.-]*\.\w+", line):
            if not os.path.exists(named.group()):
                taken += ["%s: number taken by %s" % (named.group(), other)
                          for other in glob.glob(named.group(1) + named.group(2) + "*")]
    return taken


def unheaded_units(issue, units):
    """Each listed unit a criterion names that no `### ` heading under `## Requirements` names."""
    sectioned = any(line.strip() == "## Requirements" for line in requirements.read_lines(issue))
    graded = [u for path in requirements.lists() for u in requirements.listed_units(path)]
    headed = units + [skill_edit_rows.unit_file(h) for h in units]
    return ["%s%s, named by criterion: %s" % (skill_edit_rows.NO_HEADING, unit, line)
            for _, line in issue_body.criteria("\n".join(requirements.read_lines(issue)))
            for unit in graded if sectioned and names_path(line, unit)
            and not any(skill_edit_rows.names_unit(h, unit) for h in headed)]


def main(argv):
    if not argv:
        sys.stderr.write(USAGE)
        return 2
    issue = argv[0]
    units = issue_units(issue)
    malformed, clashing, foreign, contradicted = row_checks(issue, units)
    missing, unitless = missing_headings(argv[1], units) if len(argv) > 1 else ([], [])
    measured = measured_mismatches(issue)
    taken = taken_numbers(issue)
    unheaded = unheaded_units(issue, units)
    for defect in malformed:
        sys.stderr.write(defect + "\n")
    for step in unitless:
        sys.stderr.write("no path-shaped unit for skill-edit step: %s\n" % step)
    for unit in missing:
        sys.stderr.write(skill_edit_rows.NO_HEADING + unit + "\n")
    for row_id in clashing:
        sys.stderr.write("Requirement row ID already held with different text: %s\n" % row_id)
    for defect in foreign + contradicted + measured + taken + unheaded:
        sys.stderr.write(defect + "\n")
    refused = malformed or clashing or foreign or missing or unitless or contradicted or measured or taken or unheaded
    return 2 if refused else 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
