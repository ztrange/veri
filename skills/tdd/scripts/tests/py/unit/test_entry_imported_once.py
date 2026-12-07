"""No module under veri/ reaches `entry` with more than one entry import statement."""
import ast

import pytest


def _entry_imports(tree):
    return sum((isinstance(n, ast.Import) and any(a.name == "entry" for a in n.names))
               or (isinstance(n, ast.ImportFrom) and n.module == "entry")
               for n in ast.walk(tree))


@pytest.mark.tree_audit("veri modules' entry imports")
def test_no_veri_module_imports_entry_twice(veri_modules_index):
    offenders = [f"{name}.py" for name in sorted(veri_modules_index.names)
                 if _entry_imports(veri_modules_index.tree(name)) > 1]

    assert offenders == [], f"modules with more than one entry import statements: {' '.join(offenders)}"
