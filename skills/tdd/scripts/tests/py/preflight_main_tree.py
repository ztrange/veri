"""The main working tree the preflight cases' run_script fakes answer, given through run_dir.main_tree too."""
import importlib

import pytest


@pytest.fixture(autouse=True)
def main_tree_from_the_listing(monkeypatch):
    run_dir = importlib.import_module("veri.preflight").run_dir
    support = importlib.import_module("veri.preflight_support")

    def main_tree(cwd=None, **kwargs):
        code, out, _ = support.run_script("git", "worktree", "list", "--porcelain")
        first = out.split("\n", 1)[0] if code == 0 else ""
        if first.startswith("worktree "):
            return first.removeprefix("worktree ")
        if "missing" in kwargs:
            return kwargs["missing"]
        raise run_dir.NoMainTree("the run_script fake names no main working tree")

    monkeypatch.setattr(run_dir, "main_tree", main_tree)
