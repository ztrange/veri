"""In-process cases for veri/gh_calls.py, the module gh-calls.sh is a shim over."""
import importlib

import pytest


@pytest.mark.parametrize("argv", [["--minutes"], ["--minutes", "0"], ["--minutes", "1.5"], ["--minutes", "soon"], ["--hours"]],
                         ids=["no_value", "zero", "fraction", "word", "unknown_argument"])
def test_6311_a_bad_argument_prints_the_usage_line_to_stderr_and_exits_2(tmp_path, run_cli, argv):
    code, out, err = run_cli(importlib.import_module("veri.gh_calls"), argv, cwd=tmp_path)

    assert (code, out) == (2, "")
    assert "usage: gh-calls.sh [--minutes <n>]" in err
