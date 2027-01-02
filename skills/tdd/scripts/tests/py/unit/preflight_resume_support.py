"""The fake, the drive and the helpers the test_preflight_resume*.py files share."""
import importlib
import os

import pytest
from veri import frozen_record, run_dir

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401

PRE = "a" * 40


POST = "b" * 40


LOCKED_FILE = "tests/test_one.py"


@pytest.fixture(autouse=True)
def default_branch_is_main(monkeypatch):
    git = importlib.import_module("veri.preflight").git
    monkeypatch.setattr(git, "default_branch", lambda cwd=None, remote=True: "main")


class Fake:
    """A run_script stand-in: records every call as (script basename, args, cwd, env) and answers from <answers>,
    keyed by (basename, first argument or None) -> (code, stdout)."""

    def __init__(self, wt, answers=None, dirty=""):
        self.wt, self.answers, self.calls, self.dirty = wt, dict(answers or {}), [], dirty

    def __call__(self, name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env))
        if base == "git" and args == ("status", "--porcelain") and cwd == str(self.wt):
            return 0, self.dirty, ""
        for (script, first), (code, out) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, ""
        if base == "issue-worktree.sh":
            return 0, str(self.wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        if base == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        if base == "rebase-onto-default.sh":
            return 0, PRE + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            return 0, POST + "\n", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))


def make_drive(monkeypatch, run_cli, tmp_path):
    """drive(ledger=False, handed_back=False, answers=None) runs preflight for issue 12 in a worktree a conductor's
    launch made; returns (code, stdout, fake)."""
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def go(ledger=False, handed_back=False, answers=None, fake=None, dirty=""):
        if ledger:
            (wt / ".tdd" / "issue-12.md").write_text("- [ ] a step\n")
            # The branch base a fresh launch recorded, where preflight reads it back (#4374).
            with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
                record.write("c" * 40 + "\n")
        if handed_back:
            (wt / ".tdd" / "handed-back").write_text("")
        fake = fake or Fake(wt, answers, dirty)
        monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", fake)
        code, out, go.err = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))
        return code, out, fake

    go.wt = wt
    return go


def _further_setup(fake):
    """The 1-based position of one repeat of the setup call between the rebase and the body read, else None."""
    setup = fake.call("worktree-setup.sh")[:3]
    rebase = fake.names().index("rebase-onto-default.sh")
    body = next(i for i, c in enumerate(fake.calls) if c[0] == "gh" and c[1][-1] == ".body")
    return next((i + 1 for i in range(rebase + 1, body) if fake.calls[i][:3] == setup), None)


def _finished_step(wt):
    step = "add one ⟦criterion 1⟧"
    (wt / frozen_record.record_path(step)).write_text(
        frozen_record.body_line(LOCKED_FILE, "test_same", step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n" % step)
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    return step


def _refusing(step):
    return {("tests-frozen.sh", "rerecord-rebased"): (1, "test_same (%s)\n" % step),
            ("stop-requested.sh", None): (3, "")}


def _routed(monkeypatch, fake):
    monkeypatch.setattr(importlib.import_module("veri.fused"), "run_script",
                        lambda name, *args, **kw: fake(name, *args, cwd=kw.get("cwd"), env=kw.get("env")))
    return fake


def _verdict_ends(wt, monkeypatch, step, code):
    return _routed(monkeypatch, Fake(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (code, "")}))


STRAY = {("resume-clean.sh", None): (0, " M src/a.py\n?? notes.txt\n")}


def _settled(drive):
    return (drive.wt / ".tdd" / "issue-12-preflight").read_text().splitlines()


def _pid_file(drive, text):
    (drive.wt / ".tdd" / "conductor.pid").write_text(text)
