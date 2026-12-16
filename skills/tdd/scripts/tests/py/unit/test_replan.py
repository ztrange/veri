"""In-process cases for veri/replan.py, the module replan.sh is a shim over."""
import importlib

import conftest  # noqa: F401  (puts veri on sys.path)


def test_main_with_no_arguments_exits_2_and_prints_one_usage_line_on_stderr(run_cli):
    code, out, err = run_cli(importlib.import_module("veri.replan"), [])
    assert (code, out, err.count("\n"), err.startswith("usage: replan.sh")) == (2, "", 1, True)
