"""Unit cases for `veri.run_records`: a records push that never answers, or that origin refuses."""
import importlib
import os

import pytest

from process_fakes import HANGS


@pytest.fixture
def run_records():
    return importlib.import_module("veri.run_records")


def _kill_reaches(monkeypatch, fake):
    """os.killpg forwards the bound's kill to the fake children by pid, never to a real group."""
    monkeypatch.setattr(os, "killpg", lambda group, sig: [c.send_signal(sig) for c in fake.popens if c.pid == group])


def test_a_records_push_and_fetch_that_never_answer_end_after_veri_git_network_timeout_as_no_answer_on_one_stderr_line(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GIT_NETWORK_TIMEOUT", "5")
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push": HANGS,
        "git fetch": HANGS,
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })
    _kill_reaches(monkeypatch, fake)

    run_records.after_push()
    pushed = capsys.readouterr().err.splitlines()
    read = run_records.read("7", "events.jsonl", str(tmp_path))
    fetched = capsys.readouterr().err.splitlines()

    assert (len(pushed), "VERI_GIT_NETWORK_TIMEOUT" in "".join(pushed), read, len(fetched),
            "VERI_GIT_NETWORK_TIMEOUT" in "".join(fetched)) == (1, True, None, 1, True)


def test_a_records_ref_push_ended_at_veri_git_network_timeout_is_not_followed_by_a_veri_runs_branch_push_6135(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.setenv("VERI_GIT_NETWORK_TIMEOUT", "5")
    fake = fake_processes.answers({
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": HANGS,
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })
    _kill_reaches(monkeypatch, fake)

    with pytest.raises(importlib.import_module("git").GitFailed) as failed:
        run_records.push(str(tmp_path), "7")

    pushes = [argv[-1] for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    assert ("VERI_GIT_NETWORK_TIMEOUT" in failed.value.stderr, pushes) == (True, ["d" * 40 + ":refs/veri/runs/7"])


def test_push_raises_git_failed_when_origin_refuses_both_the_veri_ref_and_the_veri_runs_branch_6135(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    fake = fake_processes.answers({
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (1, "", "remote: denied\n"),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    with pytest.raises(importlib.import_module("git").GitFailed):
        run_records.push(str(tmp_path), "7")

    pushes = [argv[-1] for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    assert pushes == ["d" * 40 + ":refs/veri/runs/7", "d" * 40 + ":refs/heads/veri-runs/7"]


def test_outside_a_cloud_session_a_push_refused_on_both_refs_is_one_stderr_line_naming_both_6135(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (1, "", "remote: denied\n"),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    err = capsys.readouterr().err.splitlines()
    said = "".join(err)
    assert (len(err), "refs/veri/runs/7" in said, "refs/heads/veri-runs/7" in said) == (1, True, True)
