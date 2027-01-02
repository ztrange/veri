"""Shared constants, helpers and the verified-plan fixture of the add_ledger_step.py test files."""
import os
import types

import pytest

USAGE = (
    "usage: add-ledger-step.sh [--planned] [--criterion <k>] <ledger-file> after|before|instead-of <anchor-substring> <text> [<text> …]  (--planned goes with --criterion <k>)\n"
)


LEDGER = (
    "# Plan for #42\n"
    "\n"
    "- [x] a one ⟦criterion 1⟧\n"
    "- [ ] b two ⟦criterion 2⟧\n"
    "- [ ] c three ⟦criterion 3⟧\n"
).encode()


NOT_DURABLE = "not durable"


def settled(err):
    return NOT_DURABLE if err.count("\n") == 1 and NOT_DURABLE in err.lower() else err


# The commit `ledger-growth.sh plan-sha` prints, faked at the git boundary for every case below: its ledger holds
# PLAN.steps planned steps, or (None) the ledger as it stood when add-ledger-step.sh first read that file in the case.
PLAN = types.SimpleNamespace(steps=None, held={})


PLAN_LOG = "beef plan: scope #42 into 3 steps (#42)\n"


def show_plan(line, cwd=None, **_):
    if PLAN.steps is not None:
        return 0, "".join("- [ ] planned step %d\n" % i for i in range(PLAN.steps)), ""
    path = os.path.join(cwd, line.rsplit(":./", 1)[1])
    if path not in PLAN.held:
        with open(path, "rb") as f:
            PLAN.held[path] = f.read()
    return 0, PLAN.held[path], ""


PLAN_COMMIT = {"git log --format=%H %s": (0, PLAN_LOG, ""), "git show beef:./": show_plan}


@pytest.fixture(autouse=True)
def verified_plan(fake_processes, monkeypatch):
    monkeypatch.setattr(PLAN, "steps", None)
    monkeypatch.setattr(PLAN, "held", {})
    return fake_processes.answers(PLAN_COMMIT)
