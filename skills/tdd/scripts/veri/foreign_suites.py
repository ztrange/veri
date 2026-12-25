"""The selection of test suites outside veri's own tree, by file names and imports.

Interface:
  foreign(files)  print the test files covering <files>, one per line: 0, or 3 when none does.
"""
import os
import re
import sys

import case_reader
import stem_walk
import ts_imports


def is_test_file(path):
    """Whether the file at <path> is itself a Python, Go or JavaScript test file by its name, not a helper, fixture or
    snapshot that only sits among the tests."""
    root, name = os.path.split(path)
    return (case_reader.is_test_file(name) or case_reader.is_go_test_file(name)
            or bool(case_reader.is_js_test_file(name, root)))


DIRECTORY_UNIT = re.compile(rb"^veri: test unit: directory[ \t]*$", re.M)


def first_per_directory(paths):
    firsts = {}
    for p in sorted(paths):
        firsts.setdefault(os.path.dirname(p), p)
    return sorted(firsts.values())


def reaches(test, source):
    if not re.search(case_reader.JS_EXT, test):
        return True
    here, (target, extension) = os.path.dirname(test), os.path.splitext(source)
    imported = []

    def resolved(match):
        found = ts_imports.destinations(here, os.fsdecode(match[2]))
        imported.extend(found)
        return b"" if found else match[0]

    specified = re.compile(rb"""\b(?:from|import|require)\s*\(?\s*(['"])([^'"\n]*)\1""")
    outside = stem_walk.underscored(specified.sub(resolved, stem_walk.read(test)))
    if stem_walk.naming_in([stem_walk.stem(source)], [(test, outside)]):
        return True
    written = target + {".mts": ".mjs", ".cts": ".cjs"}.get(extension, ".js")
    return any(path in (target, written, source) for path in imported)


def foreign(files):
    """The selection outside veri's own tree (no `PY_TESTS` directory at the base commit, whatever
    the working tree holds): exit code, suites printed."""
    files = [f for f in files if not f.startswith(".tdd/")]
    placed = [f for f in files if case_reader.is_test_path(f) and os.path.isfile(f)]
    sources = [f for f in files if not case_reader.is_test_path(f)]
    if sources:
        listed = [p for p in stem_walk.tree_files() if case_reader.is_test_path(p)]
        tests = [p for p in listed if is_test_file(p)] or listed
        unnamed = []
        for f in sources:
            naming = [p for p in stem_walk.naming(stem_walk.stem(f), tests) if reaches(p, f)]
            placed += naming
            if not naming:
                unnamed.append(f)
        if unnamed:
            print("affected-suites: no test names %s; no test file covers them, so the full suite at the PR runs them"
                  % ",".join(unnamed), file=sys.stderr)
    if not placed:
        return 3
    placed = sorted(set(placed))
    if DIRECTORY_UNIT.search(stem_walk.read("CLAUDE.md") or b""):
        placed = first_per_directory(placed)
    sys.stdout.write("".join(s + "\n" for s in placed))
    return 0
