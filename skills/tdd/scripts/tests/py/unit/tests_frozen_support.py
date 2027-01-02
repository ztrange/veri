"""The tests_frozen module fixture's body, shared by test_tests_frozen.py and the files split from it."""
import importlib


def make_tests_frozen(monkeypatch):
    """The module, on a branch that names no issue: check-earlier reads the branch (#4295), and these cases fake
    toplevel and the other git answers one by one rather than a whole repository."""
    module = importlib.import_module("veri.tests_frozen")
    monkeypatch.setattr(module.case_history, "current_branch", lambda: "main")
    return module
