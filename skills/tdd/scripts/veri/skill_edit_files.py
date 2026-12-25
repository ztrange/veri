"""The file snapshots of a skill-edit step."""
import os

import grade_prose

TDD_DIR = ".tdd"


def unit_text_in(snapshot, unit):
    """`unit`'s text as `snapshot` holds its file; empty when the file or its heading is not there yet."""
    try:
        return grade_prose.unit_text(unit, lambda f: snapshot.get(f, b"").decode("utf-8", "surrogateescape"))
    except ValueError:
        return ""


def restore(snapshot, *names):
    for name in names:
        if name in snapshot:
            with open(name, "wb") as f:
                f.write(snapshot[name])
        elif os.path.exists(name):
            os.unlink(name)


def read_existing(names):
    snapshot = {}
    for name in names:
        if os.path.exists(name):
            with open(name, "rb") as f:
                snapshot[name] = f.read()
    return snapshot


def tree():
    tree = {}
    present = set()
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in (".git", TDD_DIR)]
        present.update(os.path.relpath(os.path.join(root, d)) for d in dirs)
        for name in files:
            path = os.path.relpath(os.path.join(root, name))
            present.add(path)
            with open(path, "rb") as f:
                tree[path] = f.read()
    return tree, present
