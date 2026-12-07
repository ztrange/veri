"""No module under veri/ reaches `entry` with more than one entry import statement."""
import ast

import pytest


def _entry_imports(tree):
    return sum((isinstance(n, ast.Import) and any(a.name == "entry" for a in n.names))
               or (isinstance(n, ast.ImportFrom) and n.module == "entry")
               for n in ast.walk(tree))


def _imports_entry_repeatedly(tree):
    return _entry_imports(tree) > 1


@pytest.mark.parametrize("source, flagged", [
    ("import entry\n", False),
    ("import entry\nfrom entry import x\n", True),
    ("import entry\nimport entry\n", True),
    ("import entryx\nfrom entryx import y\n", False),
    ("import entryx\n", False),
])
def test_a_module_is_flagged_only_from_its_second_entry_import_statement(source, flagged):
    assert _imports_entry_repeatedly(ast.parse(source)) is flagged


@pytest.mark.tree_audit("veri modules' entry imports")
def test_no_veri_module_imports_entry_twice(veri_modules_index):
    offenders = [f"{name}.py" for name in sorted(veri_modules_index.names)
                 if _imports_entry_repeatedly(veri_modules_index.tree(name))]

    assert offenders == [], f"modules with more than one entry import statements: {' '.join(offenders)}"
