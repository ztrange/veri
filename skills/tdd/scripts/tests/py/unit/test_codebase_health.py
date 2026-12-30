"""In-process cases for veri/codebase_health.py, the module codebase-health.sh is a shim over (#6605, PRD 066.1)."""
import importlib

import pytest


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


def test_any_argument_prints_the_usage_line_on_stderr_and_nothing_on_stdout_and_exits_2(codebase_health, run_cli):
    code, out, err = run_cli(codebase_health, ["extra"])

    assert (code, out, "usage: codebase-health.sh" in err.splitlines()) == (2, "", True)
