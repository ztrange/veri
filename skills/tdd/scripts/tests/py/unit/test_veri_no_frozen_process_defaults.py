"""No veri function freezes a process starter into a parameter default."""
import ast

import pytest

STARTERS = {"run", "Popen", "call", "check_call", "check_output"}


def _is_starter(node):
    return (
        isinstance(node, ast.Attribute)
        and node.attr in STARTERS
        and isinstance(node.value, ast.Name)
        and node.value.id == "subprocess"
    )


@pytest.mark.tree_audit("reads every skills/tdd/scripts/veri/*.py")
def test_5861_no_function_defaults_a_parameter_to_a_subprocess_starter(veri_modules_index):
    offenders = []
    for name in veri_modules_index.names:
        path = veri_modules_index.path(name)
        for fn in ast.walk(veri_modules_index.tree(name)):
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                defaults = fn.args.defaults + fn.args.kw_defaults
                if any(d is not None and _is_starter(d) for d in defaults):
                    offenders.append(f"{path.name}:{fn.name}")
    assert offenders == []
