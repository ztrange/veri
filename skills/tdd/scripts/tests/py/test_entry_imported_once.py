"""No module under veri/ binds `entry` with more than one `import entry` statement."""
import ast
from pathlib import Path

import pytest

VERI = Path(__file__).resolve().parents[2] / "veri"


def _entry_imports(tree):
    return sum(isinstance(n, ast.Import) and any(a.name == "entry" for a in n.names) for n in ast.walk(tree))


@pytest.mark.tree_audit("veri modules' entry imports")
def test_no_veri_module_imports_entry_twice():
    offenders = [p.name for p in sorted(VERI.glob("*.py")) if _entry_imports(ast.parse(p.read_text())) > 1]

    assert offenders == [], f"modules importing entry more than once: {' '.join(offenders)}"
