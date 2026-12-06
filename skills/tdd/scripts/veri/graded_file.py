"""The GRADED file's line grammar and its reads and writes."""
import hashlib
import os
import re
import time

import grader_leaf
import requirements


def graded_path(unit):
    parts = unit.partition("#")[0].split("/")
    if len(parts) > 2 and parts[0] == "skills":
        return os.path.join(parts[0], parts[1], "GRADED")
    return os.path.join(os.path.dirname(unit.partition("#")[0]), "GRADED")


def graded_fields(line):
    """A GRADED line's fields, split on each single space: unit, signature, date, grading id, grader-template prefix.
    The unit field is decoded as graded_line encodes it: `%20` back to a space, `%25` back to `%`."""
    fields = line.split(" ")
    fields[0] = re.sub(r"%(20|25)", lambda m: " " if m.group(1) == "20" else "%", fields[0])
    return fields


def graded_line(fields):
    """The GRADED line holding `fields`, without its newline: the inverse of graded_fields. The unit field is written
    with each `%` as `%25` and each space as `%20`, so a `file#heading` unit whose heading holds spaces stays one field;
    a unit holding neither is written as it is."""
    return " ".join([fields[0].replace("%", "%25").replace(" ", "%20"), *fields[1:]])


def requirements_beside(unit):
    """The REQUIREMENTS.md beside the file `unit` names before its `#`, so a `/` in a heading never moves it."""
    return os.path.join(os.path.dirname(unit.partition("#")[0]), "REQUIREMENTS.md")


def signed_units(base, head):
    """The units a branch signed, as `(requirements file, unit)` pairs, from two `{GRADED path: text}` maps (the merge
    base's and HEAD's): each unit, decoded by graded_fields and listed once, whose line at head its file at base lacks,
    so a line a conflict resolution duplicated from the default branch is not the branch's,
    and a blank line is no unit."""
    listed = []
    for path in sorted(head):
        held = set(base.get(path, "").splitlines())
        for line in head[path].splitlines():
            unit = graded_fields(line)[0]
            if line and line not in held and (requirements_beside(unit), unit) not in listed:
                listed.append((requirements_beside(unit), unit))
    return listed


def graded_at(rev):
    """{GRADED path: text} for every GRADED file of the tree at `rev`, read with git (GitFailed when it cannot)."""
    import git
    paths = [p for p in git.out("ls-tree", "-r", "-z", "--name-only", rev).split("\0")
             if os.path.basename(p) == "GRADED"]
    return {p: git.out("show", "%s:%s" % (rev, p)) for p in paths}


def graded_lines(graded):
    if not os.path.exists(graded):
        return
    with open(graded, encoding="utf-8") as f:
        for line in f.read().splitlines():
            yield graded_fields(line)


def graded_signature(unit):
    graded = graded_path(unit)
    for fields in graded_lines(graded):
        if fields[0] == unit and len(fields) > 1:
            return fields[1]
    return None


def orphans(units):
    for graded in requirements.tracked("GRADED"):
        for fields in graded_lines(graded):
            if fields[0] not in units:
                yield fields[0]


def read_graded(graded):
    with open(graded, encoding="utf-8") as f:
        return f.read().splitlines()


def record_graded(unit, sig, grading_id):
    graded = graded_path(unit)
    kept = []
    if os.path.exists(graded):
        kept = [line for line in read_graded(graded) if graded_fields(line)[0] != unit]
    with open(graded, "w", encoding="utf-8") as f:
        f.write("".join(line + "\n" for line in kept))
        template = hashlib.sha256(grader_leaf.GRADER_INSTRUCTIONS.encode("utf-8")).hexdigest()[:12]
        f.write(graded_line([unit, sig, time.strftime("%Y-%m-%d"), grading_id, template]) + "\n")


def resign(unit, own, tree):
    graded = graded_path(unit)
    lines = read_graded(graded)
    for i, line in enumerate(lines):
        fields = graded_fields(line)
        if fields[:2] == [unit, own]:
            fields[1] = tree
            lines[i] = graded_line(fields)
    with open(graded, "w", encoding="utf-8") as f:
        f.write("".join(line + "\n" for line in lines))
