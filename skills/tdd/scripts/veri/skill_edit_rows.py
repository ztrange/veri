"""The REQUIREMENTS.md row tables a skill-edit step edits: an issue's rows, their checks and applying them."""
import collections
import os
import re

import pinned_scripts
import requirements

TABLE_HEAD = ["| ID | Requirement | Why |", "|---|---|---|"]
REWORD = "<reword>"
NEXT = "<next>"
NEW_SUFFIX = " (new)"
SECTION_PREFIX = "## "
ROW_MARK = "|"
REQUIREMENTS_HEADING = SECTION_PREFIX + "Requirements"
NO_HEADING = "## Requirements has no ### heading for unit: "
DROPPED = "(dropped)"
IncomingRows = collections.namedtuple("IncomingRows", "rows path unit")


def row_id(row):
    return requirements.split_cells(row)[1]


def row_text(row):
    return requirements.split_cells(row)[2]


def issue_requirements_lines(issue):
    return requirements.requirements_lines(requirements.read_lines(issue))


def unit_file(unit):
    """The file a unit lives in: a `file#heading` unit's part before `#`, a whole-file unit itself."""
    return unit.partition("#")[0]


def names_unit(heading, unit):
    return heading in (unit, unit + NEW_SUFFIX)


def _unit_table_lines(issue, unit):
    rows = [line for heading, line in issue_requirements_lines(issue)
            if names_unit(heading, unit) and line.startswith(ROW_MARK)]
    return rows


def unit_rows(issue, unit):
    return _unit_table_lines(issue, unit)[2:]


def _headerless(issue, unit):
    rows = _unit_table_lines(issue, unit)
    return bool(rows) and [r.replace(" ", "") for r in rows[:2]] != [h.replace(" ", "") for h in TABLE_HEAD]


def unknown_heading(issue):
    for heading, line in issue_requirements_lines(issue):
        if line.startswith("### ") and not heading.endswith(NEW_SUFFIX) and not os.path.exists(unit_file(heading)):
            return heading
    return None


def _rows_outside_requirements(issue, unit):
    inside = False
    for line in requirements.read_lines(issue):
        if line.startswith(SECTION_PREFIX):
            inside = line[len(SECTION_PREFIX):].strip() == unit
        elif inside and line.startswith(ROW_MARK):
            return True
    return False


def refusal(issue, unit):
    unknown = unknown_heading(issue)
    if unknown:
        return "Requirements heading names no existing unit: " + unknown
    if _rows_outside_requirements(issue, unit):
        return "rows for %s are not under ## Requirements" % unit
    if any(heading is None and line.startswith(ROW_MARK) for heading, line in issue_requirements_lines(issue)):
        return "a ## Requirements row is under no ### unit heading"
    if (any(line.strip() == REQUIREMENTS_HEADING for line in requirements.read_lines(issue))
            and not any(names_unit(h, unit) for h, _ in issue_requirements_lines(issue))):
        return NO_HEADING + unit
    if _headerless(issue, unit):
        return "## Requirements table for %s lacks its header: %s" % (unit, " / ".join(TABLE_HEAD))
    return malformed_row(unit_rows(issue, unit))


def malformed_row(rows):
    for row in rows:
        cells = requirements.split_cells(row)
        if len(cells) != 5:
            advice = ": escape an unescaped | as \\|" if len(cells) > 5 else ""
            return "Requirement row %s splits into %d cells, not ID, Requirement and Why%s" % (
                row_id(row), len(cells) - 2, advice)
    return None


def _write(path, lines):
    with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write("\n".join(lines))


def with_requirement(line, new):
    """The table row <line> with <new> as its Requirement cell."""
    parts = re.split(r"(?<!\\)(\|)", line)
    parts[4] = " %s " % new.replace("|", r"\|")
    return "".join(parts)


def reword(path, unit, own, new):
    """Writes <new> as the Requirement cell of the row <own> in <unit>'s section of the list."""
    lines = requirements.read_lines(path)
    for number, line in _section_table_lines(lines, unit):
        if row_id(line) == own:
            lines[number] = with_requirement(line, new)
    _write(path, lines)


def _trimmed(lines):
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def claimed(path, unit):
    return os.path.exists(path) and requirements.claims(path, unit)


def listed_texts(path, unit):
    return dict(row.split("\t", 1) for row in (claimed(path, unit) or "").splitlines())


def clashes(incoming):
    """The rows whose ID the unit holds with other text, save a row whose Requirement and Why it holds under any ID."""
    rows, path, unit = incoming
    texts = listed_texts(path, unit)
    held = _unit_held_texts(path, unit)
    return [r for r in rows if row_id(r) in texts and row_text(r) not in (texts[row_id(r)], DROPPED)
            and _full_text(r) not in held]


def _unit_held_texts(path, unit):
    return _held_texts(requirements.read_lines(path), unit) if os.path.exists(path) else set()


def listed_ids(path, unit):
    return set(listed_texts(path, unit))


def _file_rows(path):
    """The table rows of every section of the list."""
    lines = requirements.read_lines(path) if os.path.exists(path) else []
    return [line for line in lines if line.startswith(ROW_MARK)]


def _file_ids(path):
    return {row_id(line) for line in _file_rows(path)}


def _id_sections(path):
    """The section holding each ID of the list's table rows."""
    holders, section = {}, None
    for line in requirements.read_lines(path) if os.path.exists(path) else []:
        if line.startswith(SECTION_PREFIX):
            section = line[len(SECTION_PREFIX):]
        elif line.startswith(ROW_MARK):
            holders[row_id(line)] = section
    return holders


def filled_sections(path):
    lines = requirements.read_lines(path) if os.path.exists(path) else []
    names = [line[len(SECTION_PREFIX):] for line in lines if line.startswith(SECTION_PREFIX)]
    return {n for n in names if len(list(_section_table_lines(lines, n))) > len(TABLE_HEAD)}


def _append_section(path, unit, table):
    existing = _trimmed(requirements.read_lines(path)) if os.path.exists(path) else []
    _write(path, existing + [""] * bool(existing) + [SECTION_PREFIX + unit, ""] + table + [""])
    pinned_scripts.hand_to_leaf_user(path)


def _write_list(incoming):
    rows, path, unit = incoming
    _append_section(path, unit, TABLE_HEAD + _numbered(rows, _file_ids(path) | {row_id(r) for r in rows}))


def _create(incoming):
    unit = incoming.unit
    created, level = [], os.path.dirname(unit)
    while level and not os.path.exists(level):
        created.append(level)
        level = os.path.dirname(level)
    os.makedirs(os.path.dirname(unit) or ".", exist_ok=True)
    for directory in created:
        pinned_scripts.hand_to_leaf_user(directory)
    open(unit, "w").close()
    _write_list(incoming)
    pinned_scripts.hand_to_leaf_user(unit)


def _move_table(unit, path):
    lines = requirements.read_lines(unit)
    start = next((n for n, line in enumerate(lines) if line.strip() == REQUIREMENTS_HEADING), None)
    if start is None:
        return False
    end = next((n for n in range(start + 1, len(lines)) if lines[n].startswith(SECTION_PREFIX)), len(lines))
    table = [line for line in lines[start:end] if line.startswith(ROW_MARK)]
    if not table:
        return False
    _append_section(path, unit, table)
    _write(unit, _trimmed(lines[:start] + lines[end:]) + [""])
    return True


def _numbered(rows, have):
    have = set(have)
    out = []
    for row in rows:
        cells = requirements.split_cells(row)
        if cells[1].endswith(NEXT):
            prefix = cells[1][:-len(NEXT)]
            top = max([int(i[len(prefix):]) for i in have if i.startswith(prefix) and i[len(prefix):].isdigit()],
                      default=0)
            cells[1] = "%s%d" % (prefix, top + 1)
            row = row.replace(NEXT, str(top + 1), 1)
            have.add(cells[1])
        out.append(row)
    return out


def _full_text(row):
    return tuple(requirements.split_cells(row)[2:])


def _section_table_lines(lines, unit):
    in_unit = False
    for number, line in enumerate(lines):
        if line.startswith(SECTION_PREFIX):
            in_unit = line[len(SECTION_PREFIX):] == unit
        elif in_unit and line.startswith(ROW_MARK):
            yield number, line


def _held_texts(lines, unit):
    return {_full_text(line) for _, line in _section_table_lines(lines, unit)}


def _holders(lines, unit):
    holders = {}
    for _, line in _section_table_lines(lines, unit):
        holders.setdefault(_full_text(line), requirements.split_cells(line)[1])
    return holders


def duplicated_rewords(incoming):
    issue_rows, path, unit = incoming
    if not os.path.exists(path):
        return []
    lines = requirements.read_lines(path)
    holders = _holders(lines, unit)
    held = {(row_id(line), _full_text(line)) for _, line in _section_table_lines(lines, unit)}
    rewords = [(row_id(r)[:-len(REWORD)], _full_text(r)) for r in issue_rows if row_id(r).endswith(REWORD)]
    return [(own, holders[text]) for own, text in rewords if text in holders and (own, text) not in held]


def _without_section(lines, unit):
    start = lines.index(SECTION_PREFIX + unit)
    end = next((n for n in range(start + 1, len(lines)) if lines[n].startswith(SECTION_PREFIX)), len(lines))
    return lines[:start] + lines[end:]


def _blanked(lines, rows):
    """The lines, with None for each table row that has one of the rows' ID, Requirement and Why."""
    arriving = {(row_id(r), _full_text(r)) for r in rows}
    return [None if line and line.startswith(ROW_MARK) and (row_id(line), _full_text(line)) in arriving else line
            for line in lines]


def _write_without_emptied(path, lines):
    lines = [line for line in lines if line is not None]
    for name in filled_sections(path):
        if len(list(_section_table_lines(lines, name))) == len(TABLE_HEAD):
            lines = _without_section(lines, name)
    _write(path, lines)


def apply(issue, unit):
    path = requirements.list_path(unit)
    moved = not claimed(path, unit) and os.path.exists(unit) and _move_table(unit, path)
    rows = [r.replace(REWORD, "", 1) if row_id(r).endswith(REWORD) else r
            for r in unit_rows(issue, unit)]
    incoming = IncomingRows(rows, path, unit)
    kept = [r for r in rows if row_text(r) != DROPPED]
    if not claimed(path, unit) and os.path.exists(path):
        _write_without_emptied(path, _blanked(requirements.read_lines(path), kept))
    if kept and not os.path.exists(unit_file(unit)):
        _create(incoming._replace(rows=kept))
        return True
    if not claimed(path, unit):
        if kept:
            _write_list(incoming._replace(rows=kept))
        return moved
    _edit_section(incoming)
    return moved


def _edit_section(incoming):
    rows, path, unit = incoming
    have = listed_ids(path, unit)
    rows = _numbered(rows, _file_ids(path) | {row_id(r) for r in rows})
    lines = requirements.read_lines(path)
    held = _held_texts(lines, unit)
    new = [r for r in rows if row_id(r) not in have and _full_text(r) not in held and row_text(r) != DROPPED]
    reworded = {row_id(r): r for r in rows if _full_text(r) not in held}
    last = None
    for number, line in _section_table_lines(lines, unit):
        last = number
        row = reworded.get(row_id(line), line)
        lines[number] = None if row_text(row) == DROPPED else row
    lines = _blanked(lines, new)
    lines[last + 1:last + 1] = new
    _write_without_emptied(path, lines)


def foreign_rows(incoming):
    """The lines refusing each row whose ID is new to the unit but held by another section of the list, save a row
    whose Requirement and Why the unit holds under any ID, or the list holds under that ID."""
    rows, path, unit = incoming
    listed, sections = listed_ids(path, unit), _id_sections(path)
    held = _unit_held_texts(path, unit)
    listed_rows = {(row_id(line), _full_text(line)) for line in _file_rows(path)}
    return ["Requirement row ID new to the unit but already held by another section: %s (section: %s)"
            % (own, sections[own]) for r in rows for own in [row_id(r).removesuffix(REWORD)]
            if own in sections and own not in listed and _full_text(r) not in held
            and (own, _full_text(r)) not in listed_rows]
