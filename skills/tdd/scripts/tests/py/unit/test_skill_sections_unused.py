"""Guard: skill_sections.py keeps no public helper that no other suite uses."""
import ast
import pathlib
import shutil

PY_TESTS = pathlib.Path(__file__).resolve().parents[1]
MODULE = PY_TESTS / "skill_sections.py"
OWN_SUITE = "unit/test_skill_sections.py"


def _public_names(module):
    names = []
    for node in ast.parse(pathlib.Path(module).read_text()).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names.extend(t.id for t in targets if isinstance(t, ast.Name))
    return [n for n in names if not n.startswith("_")]


def _used_names(module, tree, indexed):
    stem = pathlib.Path(module).stem
    skip = {pathlib.Path(module).resolve(), (pathlib.Path(tree) / OWN_SUITE).resolve()}
    known = {entry.path.resolve(): entry for entry in indexed}
    used = set()
    for path in sorted(pathlib.Path(tree).rglob("*.py")):
        if path.resolve() in skip:
            continue
        entry = known.get(path.resolve())
        for node in entry.nodes if entry else ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom) and node.module == stem:
                used.update(alias.name for alias in node.names)
            elif isinstance(node, ast.Attribute):
                used.add(node.attr)
    return used


def unused_public_helpers(module, tree, indexed=()):
    used = _used_names(module, tree, indexed)
    return [name for name in _public_names(module) if name not in used]


def test_unused_helper_check_names_a_planted_helper_and_passes_without_it(tmp_path):
    tree = tmp_path / "tree"
    tree.mkdir()
    clean = tree / "skill_sections.py"
    clean.write_text(MODULE.read_text())
    uses = ", ".join(_public_names(clean))
    (tree / "test_consumer.py").write_text(f"from skill_sections import {uses}\n")
    assert unused_public_helpers(clean, tree) == []

    planted = tmp_path / "planted"
    shutil.copytree(tree, planted)
    with (planted / "skill_sections.py").open("a") as handle:
        handle.write("\n\ndef planted_unused_helper():\n    return None\n")
        handle.write("\n\nclass PlantedUnusedClass:\n    pass\n")
        handle.write("\n\nPLANTED_UNUSED_CONSTANT = 1\nPLANTED_UNUSED_ANNOTATED: int = 1\n")
    own_suite = planted / OWN_SUITE
    own_suite.parent.mkdir()
    own_suite.write_text(
        "from skill_sections import planted_unused_helper, PlantedUnusedClass\n"
        "from skill_sections import PLANTED_UNUSED_CONSTANT, PLANTED_UNUSED_ANNOTATED\n"
    )
    assert unused_public_helpers(planted / "skill_sections.py", planted) == [
        "planted_unused_helper", "PlantedUnusedClass", "PLANTED_UNUSED_CONSTANT", "PLANTED_UNUSED_ANNOTATED",
    ]
