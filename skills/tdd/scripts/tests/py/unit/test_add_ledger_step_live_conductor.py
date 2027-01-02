"""add_ledger_step.py: committing under a live conductor, and refusing while a verify or verdict process is live."""
import importlib
import os

import pytest
from add_ledger_step_support import (
    LEDGER,
    NOT_DURABLE,
    PLAN_COMMIT,
    settled,
    verified_plan,  # noqa: F401
)


@pytest.fixture
def add_ledger_step():
    return importlib.import_module("veri.add_ledger_step")


def test_6185_main_under_a_live_conductor_that_is_not_an_ancestor_commits_the_added_step(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", "")))
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it ⟦quality-repair⟧"])

    paths = [str(ledger), str(tmp_path / "issue-42-added.md")]
    writes = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    assert (code, writes) == (0, [["git", "add", "--", *paths], ["git", "commit", "-q", "-m", "plan: step added while the conductor is live", "--", *paths]])
    assert "fix it ⟦quality-repair⟧" in ledger.read_text()


def test_6357_main_under_a_live_conductor_commits_the_added_step_when_the_verify_pid_files_process_has_ended(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())

    def kill(pid, sig):
        if pid == 111:
            raise ProcessLookupError(pid)

    monkeypatch.setattr(os, "kill", kill)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, "Fri Dec 25 01:02:50 2026\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    paths = [str(ledger), str(ledger.parent / "issue-42-added.md")]
    add = ["git", "add", "--", *paths]
    commit = ["git", "commit", "-q", "-m", "plan: step added while the conductor is live", "--", *paths]
    got = {}
    for name, pid in (("answers no signal", 111), ("another start time", 222)):
        ledger.write_bytes(LEDGER)
        (ledger.parent / "verify-red.pid").write_text(f"{pid}\nFri Dec 25 01:00:00 2026\n")
        before = len(git.argvs)
        code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])
        writes = [argv for argv in git.argvs[before:] if argv[:2] in (["git", "add"], ["git", "commit"])]
        got[name] = (code, writes, ledger.read_bytes().decode().split("\n")[4])

    kept = (0, [add, commit], "- [ ] fix it ⟦added⟧ ⟦criterion 2⟧")
    assert got == {"answers no signal": kept, "another start time": kept}


def test_6357_main_under_a_live_conductor_refuses_with_2_changing_nothing_while_a_verify_pid_files_process_is_live(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, "Fri Dec 25 01:00:00 2026\n", "")))
    got = {}
    for phase in ("red", "green"):
        tdd = tmp_path / phase / ".tdd"
        tdd.mkdir(parents=True)
        ledger = tdd / "issue-42.md"
        ledger.write_bytes(LEDGER)
        (tdd / f"verify-{phase}.pid").write_text("111\nFri Dec 25 01:00:00 2026\n")

        code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

        got[phase] = (code, ledger.read_bytes(), sorted(os.listdir(tdd)), f"verify-{phase}" in err, "again" in err)

    commits = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    kept = {phase: (2, LEDGER, sorted(["issue-42.md", f"verify-{phase}.pid"]), True, True) for phase in ("red", "green")}
    assert (got, commits) == (kept, [])


def test_6687_main_under_a_live_conductor_refuses_with_2_changing_nothing_while_a_live_verify_pid_has_a_recorded_exit_file(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes(LEDGER)
    (ledger.parent / "verify-red.pid").write_text(f"111\n{started}\n")
    (ledger.parent / "verify-red.exit").write_text("0\n")

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

    writes = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    assert (code, ledger.read_bytes(), sorted(os.listdir(ledger.parent)), "verify-red" in err, writes) == (
        2, LEDGER, ["issue-42.md", "verify-red.exit", "verify-red.pid"], True, [])


def test_6357_a_live_verify_pid_with_no_live_conductor_or_an_ancestor_one_inserts_the_step_uncommitted_and_exits_0(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: {1})
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    (ledger.parent / "verify-red.pid").write_text(f"111\n{started}\n")
    got = {}
    for name, conductor in (("no live conductor", None), ("conductor is an ancestor", "1")):
        monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree, found=conductor: found)
        ledger.write_bytes(LEDGER)
        before = len(git.argvs)
        code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])
        writes = [argv for argv in git.argvs[before:] if argv[:2] in (["git", "add"], ["git", "commit"])]
        got[name] = (code, writes, ledger.read_bytes().decode().split("\n")[4], settled(err))

    uncommitted = (0, [], "- [ ] fix it ⟦added⟧ ⟦criterion 2⟧", NOT_DURABLE)
    assert got == {"no live conductor": uncommitted, "conductor is an ancestor": uncommitted}


def test_6687_main_refuses_with_2_changing_nothing_while_a_verdict_pid_files_process_is_live_after_the_reviewer_has_exited(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"

    def kill(pid, sig):
        if pid == 111:
            raise ProcessLookupError(pid)

    monkeypatch.setattr(os, "kill", kill)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    got = {}
    for name, conductor, ancestors in (("outside conductor", "1", set()),
                                       ("ancestor conductor", "1", {1}),
                                       ("no conductor", None, set())):
        monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree, found=conductor: found)
        monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda found=ancestors: found)
        tdd = tmp_path / name / ".tdd"
        tdd.mkdir(parents=True)
        ledger = tdd / "issue-42.md"
        ledger.write_bytes(LEDGER)
        (tdd / "verify-red.pid").write_text(f"111\n{started}\n")
        (tdd / "verdict-red.pid").write_text(f"222\n{started}\n")

        code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

        got[name] = (code, ledger.read_bytes(), sorted(os.listdir(tdd)), "verdict-red" in err)

    writes = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    kept = (2, LEDGER, ["issue-42.md", "verdict-red.pid", "verify-red.pid"], True)
    assert (got, writes) == ({"outside conductor": kept, "ancestor conductor": kept, "no conductor": kept}, [])


def test_6687_main_under_a_live_conductor_commits_the_added_step_when_the_verdict_pid_files_process_has_ended(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())

    def kill(pid, sig):
        if pid == 111:
            raise ProcessLookupError(pid)

    monkeypatch.setattr(os, "kill", kill)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, "Fri Dec 25 01:02:50 2026\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    paths = [str(ledger), str(ledger.parent / "issue-42-added.md")]
    add = ["git", "add", "--", *paths]
    commit = ["git", "commit", "-q", "-m", "plan: step added while the conductor is live", "--", *paths]
    got = {}
    for name, pid in (("answers no signal", 111), ("another start time", 222)):
        ledger.write_bytes(LEDGER)
        (ledger.parent / "verdict-red.pid").write_text(f"{pid}\nFri Dec 25 01:00:00 2026\n")
        before = len(git.argvs)
        code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])
        writes = [argv for argv in git.argvs[before:] if argv[:2] in (["git", "add"], ["git", "commit"])]
        got[name] = (code, writes, ledger.read_bytes().decode().split("\n")[4])

    kept = (0, [add, commit], "- [ ] fix it ⟦added⟧ ⟦criterion 2⟧")
    assert got == {"answers no signal": kept, "another start time": kept}


def test_6687_main_inserts_with_exit_0_once_the_verdict_exit_file_records_the_review_though_its_pid_is_still_live(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes(LEDGER)
    (ledger.parent / "verdict-red.pid").write_text(f"222\n{started}\n")
    (ledger.parent / "verdict-red.exit").write_text("0\n")

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

    assert (code, ledger.read_bytes().decode().split("\n")[4]) == (0, "- [ ] fix it ⟦added⟧ ⟦criterion 2⟧")


def test_6687_main_refuses_with_2_changing_nothing_while_the_verdict_exit_file_of_a_live_verdict_pid_holds_no_exit_code(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    got = {}
    for name, recorded in (("empty", ""), ("not a number", "killed\n")):
        tdd = tmp_path / name / ".tdd"
        tdd.mkdir(parents=True)
        ledger = tdd / "issue-42.md"
        ledger.write_bytes(LEDGER)
        (tdd / "verdict-red.pid").write_text(f"222\n{started}\n")
        (tdd / "verdict-red.exit").write_text(recorded)

        code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

        got[name] = (code, ledger.read_bytes(), sorted(os.listdir(tdd)), "verdict-red" in err)

    writes = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    kept = (2, LEDGER, ["issue-42.md", "verdict-red.exit", "verdict-red.pid"], True)
    assert (got, writes) == ({"empty": kept, "not a number": kept}, [])


def test_6687_main_names_the_verdict_process_in_its_refusal_when_the_verify_process_is_live_too(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes(LEDGER)
    (ledger.parent / "verify-red.pid").write_text(f"111\n{started}\n")
    (ledger.parent / "verdict-red.pid").write_text(f"222\n{started}\n")

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

    assert (code, "verdict-red" in err, ledger.read_bytes()) == (2, True, LEDGER), err
