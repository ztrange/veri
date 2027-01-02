"""In-process cases for a resumed veri/preflight.py skipping the baseline run (#4337, #5912)."""
import importlib
import json
import os

import pytest
from preflight_resume_support import (
    POST,
    PRE,
    Fake,
    default_branch_is_main,  # noqa: F401
    make_drive,
)

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture
def drive(monkeypatch, run_cli, tmp_path):
    return make_drive(monkeypatch, run_cli, tmp_path)


TREE_4337 = "e" * 40


class Recorded(Fake):
    """A Fake whose HEAD^{tree} is TREE_4337 and whose green record answers <green> for `--green`."""

    def __init__(self, wt, green):
        super().__init__(wt)
        self.green = green

    def __call__(self, name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "git" and args == ("rev-parse", "HEAD^{tree}"):
            self.calls.append((base, args, cwd, env))
            return 0, TREE_4337 + "\n", ""
        if base == "baseline-full-tier.sh":
            self.calls.append((base, args, cwd, env))
            return 0, self.green if args[:1] == ("--green",) else "reuse 55\n", ""
        return super().__call__(name, *args, cwd=cwd, env=env)


@pytest.mark.parametrize("green, runs", [("skip\n", False), ("run\n", True), ("", True)])
def test_4337_a_resume_whose_tree_commands_pin_and_lock_match_a_recorded_green_skips_the_baseline_run(
        drive, green, runs):
    fake = Recorded(drive.wt, green)

    code, out, _ = drive(ledger=True, fake=fake)

    asked = [c[1] for c in fake.calls if c[0] == "baseline-full-tier.sh" and c[1][:1] == ("--green",)]
    starts = [c[1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    assert asked == [("--green", "12", TREE_4337, "make unit", "make test")]
    assert bool(starts) is runs
    assert code == 0


class TreeFake(Fake):
    def __call__(self, name, *args, cwd=None, env=None):
        if os.path.basename(name) == "git" and args == ("rev-parse", "HEAD^{tree}"):
            self.calls.append(("git", args, cwd, env))
            return 0, "d" * 40 + "\n", ""
        return super().__call__(name, *args, cwd=cwd, env=env)


class DifferingTreeFake(TreeFake):
    def __call__(self, name, *args, cwd=None, env=None):
        if os.path.basename(name) == "git" and args[:1] == ("diff",):
            self.calls.append(("git", args, cwd, env))
            return 1, "", ""
        return super().__call__(name, *args, cwd=cwd, env=env)


def test_5912_a_relaunch_at_the_marked_sha_with_a_verify_green_pass_on_it_skips_the_baseline_but_checks_auth_and_push(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "verdict": "PASS", "phase": "green", "name": "verify-green",
                                   "tree": "d" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("%d\n" % os.getpid() + POST + "\n")

    code, out, fake = drive(ledger=True, fake=TreeFake(drive.wt))

    started = [c for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    checks = [(c[0], c[1]) for c in fake.calls if c[0] == "ready-check.sh" or c[:2] == ("gh", ("api", "user"))]
    assert (code, "baseline: skip (relaunch at %s)\n" % POST in out, started, checks) == (
        0, True, [], [("gh", ("api", "user")), ("ready-check.sh", ("--no-suites",))])


def test_5912_a_relaunch_whose_head_moved_off_the_marked_sha_runs_the_baseline_despite_a_verify_green_pass_on_it(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "verdict": "PASS", "phase": "green", "name": "verify-green",
                                   "tree": "d" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("%d\n" % os.getpid() + PRE + "\n")

    code, out, fake = drive(ledger=True, fake=DifferingTreeFake(drive.wt))

    started = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    assert (code, "baseline: skip" in out, started) == (0, False, ["preflight-fast-12", "preflight-full-12"])


def test_5912_a_relaunch_at_the_marked_sha_whose_journal_holds_only_verify_green_skipped_runs_the_baseline(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verify-green-skipped", "name": "verify-green",
                                   "tree": "d" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("%d\n" % os.getpid() + POST + "\n")

    code, out, fake = drive(ledger=True, fake=TreeFake(drive.wt))

    started = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    assert (code, "baseline: skip" in out, started) == (0, False, ["preflight-fast-12", "preflight-full-12"])


def test_5912_a_relaunch_at_the_marked_sha_whose_verify_green_pass_is_on_another_sha_runs_the_baseline(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "verdict": "PASS", "phase": "green", "name": "verify-green",
                                   "tree": "e" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("%d\n" % os.getpid() + POST + "\n")

    code, out, fake = drive(ledger=True, fake=DifferingTreeFake(drive.wt))

    started = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    assert (code, "baseline: skip" in out, started) == (0, False, ["preflight-fast-12", "preflight-full-12"])


def test_5912_a_relaunch_that_skips_the_baseline_records_the_skip_with_the_sha_in_the_journal(
        drive, monkeypatch, tmp_path):
    journal = tmp_path / "12.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "verdict": "PASS", "phase": "green", "name": "verify-green",
                                   "tree": "d" * 40}) + "\n")
    monkeypatch.setattr(importlib.import_module("veri.journal_files"), "journal_path", lambda clone, issue: str(journal))
    (drive.wt / ".tdd" / "restart-pending").write_text("%d\n" % os.getpid() + POST + "\n")

    code, out, fake = drive(ledger=True, fake=TreeFake(drive.wt))

    recorded = [c[1] for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("baseline-skipped",)]
    assert (code, recorded) == (0, [("baseline-skipped", "sha=" + POST)])
