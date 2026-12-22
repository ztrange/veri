"""requirements.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import glob
import os
import re
import subprocess
import sys

from markdown_sections import fenced_lines

COLUMNS = ["ID", "Requirement", "Why"]
USAGE = "usage: requirements.sh units <file> | claims <file> <unit>"


def read_lines(path):
    with open(path, encoding="utf-8", errors="surrogateescape") as f:
        return f.read().split("\n")


def requirements_lines(lines):
    heading = None
    in_requirements = False
    for line in lines:
        if line.startswith("## "):
            in_requirements, heading = line[3:].strip() == "Requirements", None
        elif in_requirements:
            if line.startswith("### "):
                heading = line[4:].strip()
            yield heading, line


def well_formed_row_id(row_id):
    return re.fullmatch(r".+(\d+(<reword>)?|<next>)|[A-Za-z]+\d+[A-Za-z]+<reword>", row_id) is not None


def malformed_row_id(lines):
    seen = {}
    for heading, line in requirements_lines(lines):
        if heading is None or not line.startswith("|"):
            continue
        seen[heading] = seen.get(heading, 0) + 1
        row_id = split_cells(line)[1]
        if seen[heading] > 2 and not well_formed_row_id(row_id):
            return row_id
    return None


def split_cells(line):
    cells, cell, start = [], [], 0
    for m in re.finditer(r"\\\||\|", line):
        if m.group() == "|":
            cells.append("".join(cell) + line[start:m.start()])
            cell, start = [], m.end()
        else:
            cell.append(line[start:m.start()] + m.group().replace("\\|", "|"))
            start = m.end()
    cells.append("".join(cell) + line[start:])
    return [c.strip() for c in cells]


def table_cells(line):
    line = line.strip()
    cells = split_cells(line)
    if line.startswith("|"):
        cells = cells[1:]
    if line.endswith("|"):
        cells = cells[:-1]
    return cells


def is_row(line):
    return re.search(r"(?<!\\)\|", line) is not None


def starts_table(line):
    return line.startswith("|") or table_cells(line) == COLUMNS


def fence_flags(lines):
    text = re.sub("[\x0b\x0c\x1c-\x1e\x85\u2028\u2029\r]", " ", "\n".join(lines))
    return fenced_lines(text)


_parsed = None


def parsed(path):
    """`path`'s lines and their fence flags, read and parsed once per path inside a `parsed_once` block."""
    if _parsed is not None and path in _parsed:
        return _parsed[path]
    lines = read_lines(path)
    found = lines, fence_flags(lines)
    if _parsed is not None:
        _parsed[path] = found
    return found


@contextlib.contextmanager
def parsed_once():
    """Within the block every list is read and parsed once, so a caller signing many units of one list pays for one
    parse; the memo ends with the block, so no later call sees a stale list."""
    global _parsed
    _parsed = {}
    try:
        yield
    finally:
        _parsed = None


def headings(path):
    lines, fenced = parsed(path)
    return [line[3:] for line, f in zip(lines, fenced, strict=False) if line.startswith("## ") and not f]


def declared_units(path, swallows):
    found = []
    for unit in headings(path):
        try:
            claims(path, unit)
        except ValueError as e:
            if not swallows(e):
                raise
            continue
        found.append(unit)
    return found


def units(path):
    return declared_units(path, lambda e: True)


def listed_units(path):
    return declared_units(path, lambda e: str(e).endswith("unit has no table"))


def tracked(name):
    pattern = "**/" + name
    here = os.path.abspath(".")
    while not os.path.exists(os.path.join(here, ".git")):
        parent = os.path.dirname(here)
        if parent == here:
            return sorted(glob.glob(pattern, recursive=True))
        here = parent
    listed = subprocess.run(["git", "ls-files", "-z", ":(glob)" + pattern], stdout=subprocess.PIPE, text=True)
    if listed.returncode:
        raise RuntimeError("git ls-files failed with exit %d" % listed.returncode)
    return sorted(p for p in listed.stdout.split("\0") if p)


def lists(path="REQUIREMENTS.md"):
    return [p for p in [path] + [f for f in tracked("REQUIREMENTS.md") if f != path] if os.path.exists(p)]


def list_path(unit):
    """The REQUIREMENTS.md beside `unit`'s file; a `file#heading` unit's heading is not part of its path."""
    return os.path.join(os.path.dirname(unit.partition("#")[0]), "REQUIREMENTS.md")


def fail(path, number, msg):
    raise ValueError("%s:%d: %s" % (path, number, msg))


def claims(path, unit):
    rows = []
    seen = set()
    inunit = intable = skip = done = tabled = False
    head = 0
    lines, fenced = parsed(path)
    fenced = fenced + [False]
    for number, line in enumerate(lines, 1):
        if fenced[number - 1]:
            if inunit and intable:
                intable, done = False, True
        elif line.startswith("## "):
            inunit, intable, done = line[3:] == unit, False, False
            if inunit:
                head, tabled = number, False
        elif not inunit:
            continue
        elif re.match(r" {4}|\t", line):
            continue
        elif done and starts_table(line):
            fail(path, number, "second table")
        elif not intable and starts_table(line):
            cells = table_cells(line)
            if cells != COLUMNS:
                fail(path, number, "header lacks a column")
            intable, skip, tabled = True, True, True
        elif intable and not is_row(line):
            intable, done = False, True
        elif intable and skip:
            skip = False
        elif intable and is_row(line):
            cells = table_cells(line)
            cells += [""] * (2 - len(cells))
            if cells[0] == "":
                fail(path, number, "empty ID")
            if cells[1] == "":
                fail(path, number, "empty Requirement for " + cells[0])
            if cells[0] in seen:
                fail(path, number, "duplicate ID " + cells[0])
            seen.add(cells[0])
            rows.append("%s\t%s\n" % (cells[0], cells[1]))
    if head and not tabled:
        number = head
        fail(path, number, "unit has no table")
    return "".join(rows)


class MissingUnit(Exception):
    pass


def restates_list(spec, unit):
    try:
        lines = read_lines(spec)
    except FileNotFoundError:
        return False
    rows = [table_cells(line)[:2] for heading, line in requirements_lines(lines)
            if heading == unit and line.startswith("|")][2:]
    try:
        current = claims(list_path(unit), unit)
    except FileNotFoundError as error:
        raise MissingUnit(unit) from error
    return sorted(current.splitlines()) == sorted("\t".join(row) for row in rows)


def main(argv):
    if len(argv) == 2 and argv[0] == "units":
        sys.stdout.write("".join(u + "\n" for u in units(argv[1])))
        return 0
    if len(argv) == 3 and argv[0] == "claims":
        path, unit = argv[1], argv[2]
        if not os.path.isfile(path):
            sys.stderr.write("requirements.sh: file is missing: %s\n" % path)
            return 2
        if unit not in headings(path):
            sys.stderr.write("requirements.sh: unit is not declared: %s\n" % unit)
            return 2
        try:
            out = claims(path, unit)
        except ValueError as e:
            sys.stderr.write(str(e) + "\n")
            return 2
        sys.stdout.write(out)
        return 0
    sys.stderr.write(USAGE + "\n")
    return 2


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
