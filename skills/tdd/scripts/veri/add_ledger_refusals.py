"""The refusal checks `add_ledger_step` runs before it writes a ledger."""
import re

import issue_body
import requirements
from ledger import CRITERION_TAG, STEP_RE, is_skill_edit, ledger_steps, unit_of
from ledger import body as step_body

BYTES = "surrogateescape"
INSTEAD_OF = "instead-of"
PREFIX = "add-ledger-step.sh: "
USAGE = ("usage: add-ledger-step.sh [--planned] [--criterion <k>] <ledger-file> after|before|instead-of "
         "<anchor-substring> <text> [<text> …]  (--planned goes with --criterion <k>)")


def criterion_of(line):
    if CRITERION_TAG not in line:
        return ""
    return line.rsplit(CRITERION_TAG, 1)[1].split("⟧", 1)[0]


def sibling(path, suffix):
    return re.sub(r"\.md$", "", path) + suffix


def spec_path(path):
    return sibling(path, "-spec.md")


def spec_criteria(path):
    spec = spec_path(path)
    try:
        with open(spec, "rb") as f:
            text = f.read().decode(errors=BYTES)
    except OSError:
        return None, set()
    boxes = issue_body.criteria(text)
    return len(boxes), {str(n) for n, (_, line) in enumerate(boxes, 1) if STEP_RE.fullmatch(line).group(2) in "xX"}


class MissingUnit(Exception):
    pass


def restates_list(path, unit):
    try:
        lines = requirements.read_lines(spec_path(path))
    except FileNotFoundError:
        return False
    rows = [requirements.table_cells(line)[:2] for heading, line in requirements.requirements_lines(lines)
            if heading == unit and line.startswith("|")][2:]
    try:
        current = requirements.claims(requirements.list_path(unit), unit)
    except FileNotFoundError as error:
        raise MissingUnit(unit) from error
    return sorted(current.splitlines()) == sorted("\t".join(row) for row in rows)


def argument_refusal(request):
    if "" in (request.path, request.where, request.anchor):
        return USAGE
    if request.where not in ("after", "before", INSTEAD_OF):
        return f"{PREFIX}position must be after, before or instead-of: " + request.where
    for text in request.texts:
        if CRITERION_TAG in text:
            return f"{PREFIX}the text already holds a criterion tag: " + text
        if step_body(text) != text:
            return f"{PREFIX}the text holds the refactor-pending delimiter ' ⟂ ': " + text
    return None


def planned_refusal(path, lines, criterion):
    known, ticked = spec_criteria(path)
    if known is None:
        return f"{PREFIX}--planned: cannot read the spec file " + spec_path(path)
    if criterion in ticked:
        return f"{PREFIX}--planned: criterion {criterion} is already ticked in the issue body"
    if int(criterion) > known:
        return f"{PREFIX}--planned: criterion {criterion} is not in the issue body ({known} criteria)"
    if any(criterion_of(line) == criterion for line in lines if ledger_steps(line)):
        return f"{PREFIX}--planned: a step already serves criterion " + criterion
    return None


def skill_edit_refusal(path, texts):
    for text in texts:
        if not (is_skill_edit(text.strip())):
            continue
        unit = unit_of(text)
        if unit is None and "`" in text:
            return f"{PREFIX}no unit path was found in step: " + text.replace("\n", " ")
        if unit is None:
            return (f"{PREFIX}a skill-edit step must name its unit path in backticks: "
                    + text.replace("\n", " "))
        try:
            restated = restates_list(path, unit)
        except MissingUnit:
            return f"{PREFIX}{unit}: the unit file does not exist"
        if restated:
            return (f"{PREFIX}{unit}: the issue's Requirements restate no row that differs "
                    "from the unit's list; a requirements row is needed")
    return None
