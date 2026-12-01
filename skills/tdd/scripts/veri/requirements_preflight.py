"""requirements-preflight.sh's check of an issue's requirements rows, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import glob
import os
import re
import sys

import entry
import issue_body
import ledger
import requirements
import skill_edit_step

USAGE = "usage: requirements-preflight.sh <issue-body-file> [<ledger>]\n"


def names_path(line, path):
    """Whether line names path as a whole word: not inside a longer path or word. A following `#` or
    sentence-ending `.` still ends it, so `CLAUDE.md#Commands.` names `CLAUDE.md`."""
    return re.search(r"(?<![\w./-])%s(?![\w/-]|\.\w)" % re.escape(path), line) is not None


def main(argv):
    if not argv:
        sys.stderr.write(USAGE)
        return 2
    issue = argv[0]
    units = []
    for heading, line in skill_edit_step.issue_requirements_lines(issue):
        if line.startswith("### ") and heading not in units:
            units.append(heading)
    malformed = []
    clashing = []
    for unit in units:
        rows = []
        for row in skill_edit_step.unit_rows(issue, unit):
            defect = skill_edit_step.malformed_row([row])
            if defect:
                malformed.append(defect)
            else:
                rows.append(row)
        clashing += [skill_edit_step.row_id(r)
                     for r in skill_edit_step.clashes(rows, requirements.list_path(unit), unit)]
    missing = []
    unitless = []
    if len(argv) > 1:
        for line in open(argv[1]):
            step = re.sub(r"^- \[.\] ", "", line.rstrip("\n"))
            marked = ledger.is_skill_edit(step)
            unit = ledger.unit_of(line) if line.startswith("- [") and marked else None
            if line.startswith("- [") and marked and not unit:
                unitless.append(step)
            if unit and not any(skill_edit_step.names_unit(h, unit) for h in units):
                missing.append(unit)
    measured = []
    for line in requirements.read_lines(issue):
        found = re.fullmatch(r"Measured: `(.+)` prints `(.+)`", line)
        if found:
            command, value = found.groups()
            printed = os.popen(command).read()
            if printed.removesuffix("\n") != value:
                measured.append("%s: expected %s, printed %s" % (line, value, printed))
    taken = []
    for line in requirements.read_lines(issue):
        for named in re.finditer(r"([\w./-]*/)(\d+-)[\w.-]*\.\w+", line):
            if not os.path.exists(named.group()):
                taken += ["%s: number taken by %s" % (named.group(), other)
                          for other in glob.glob(named.group(1) + named.group(2) + "*")]
    graded = [u for path in requirements.lists() for u in requirements.listed_units(path)]
    headed = units + [skill_edit_step.unit_file(h) for h in units]
    unheaded = ["%s%s, named by criterion: %s" % (skill_edit_step.NO_HEADING, unit, line)
                for _, line in issue_body.criteria("\n".join(requirements.read_lines(issue)))
                for unit in graded if names_path(line, unit) and unit not in headed]
    for defect in malformed:
        sys.stderr.write(defect + "\n")
    for step in unitless:
        sys.stderr.write("no path-shaped unit for skill-edit step: %s\n" % step)
    for unit in missing:
        sys.stderr.write(skill_edit_step.NO_HEADING + unit + "\n")
    for row_id in clashing:
        sys.stderr.write("Requirement row ID already held with different text: %s\n" % row_id)
    for defect in measured + taken + unheaded:
        sys.stderr.write(defect + "\n")
    return 2 if malformed or clashing or missing or unitless or measured or taken or unheaded else 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
