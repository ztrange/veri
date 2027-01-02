"""What the cases split from test_preflight.py share."""
import importlib

import pytest

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture(autouse=True)
def default_branch_is_main(monkeypatch):
    git = importlib.import_module("veri.preflight").git
    monkeypatch.setattr(git, "default_branch", lambda cwd=None, remote=True: "main")
