"""In-process cases for veri/github.py: VERI_GH_TIMEOUT ending a gh or git ls-remote process that never returns."""
import importlib
import importlib.util
import os
import subprocess

import pytest
from github_support import fake_clock
from veri import github_ready

from process_fakes import HANGS


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_every_gh_process_and_the_git_ls_remote_against_a_process_that_never_returns_end_after_veri_gh_timeout_naming_the_command_and_the_limit_3983(
        fake_processes, monkeypatch, capsys, tmp_path, github):
    monkeypatch.chdir(tmp_path)
    fake_clock(monkeypatch)
    monkeypatch.setenv("VERI_GH_TIMEOUT", "7")
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    head = "a" * 40
    pull = "gh api repos/{owner}/{repo}/pulls/12"
    fake = fake_processes.answers({
        "gh api x": HANGS,
        "gh pr view 1": HANGS,
        "gh api rate_limit --jq .resources.core.reset": HANGS,
        pull + " --jq .head.sha": [(0, "b" * 40 + "\n", ""), (0, head + "\n", "")],
        pull + " --jq .head.ref": (0, "br\n", ""),
        "git ls-remote origin refs/heads/br": HANGS,
        "gh api -X POST repos/{owner}/{repo}/pulls/12/ccr/ready_for_review": (0, "", ""),
    }, exact=True)
    monkeypatch.setattr(os, "killpg", lambda group, sig: [c.send_signal(sig) for c in fake.popens if c.pid == group])

    run = github.run_gh("api", "x", stderr=subprocess.PIPE)
    probe = github.gh_probe("pr", "view", "1")
    reset = github.rate_limit_reset(subprocess.run)
    reset_err = capsys.readouterr().err
    github_ready.gh_pr_ready("12", head)
    ready_err = capsys.readouterr().err

    assert (run.returncode != 0, run.stderr) == (True, "gh api x: no answer after 7s (VERI_GH_TIMEOUT)\n")
    assert (probe.returncode != 0, probe.stderr) == (True, "gh pr view 1: no answer after 7s (VERI_GH_TIMEOUT)\n")
    assert (reset, reset_err) == (None, "gh api rate_limit --jq .resources.core.reset: no answer after 7s (VERI_GH_TIMEOUT)\n")
    assert ready_err == "git ls-remote origin refs/heads/br: no answer after 7s (VERI_GH_TIMEOUT)\n"
    assert {kwargs.get("timeout") for argv, kwargs in fake.seen if argv[0] == "gh"} == {7}


def test_a_git_ls_remote_whose_group_kill_is_refused_with_eperm_as_on_macos_for_a_zombie_leader_still_answers_124_naming_the_limit_3983(
        fake_processes, monkeypatch, capsys, tmp_path, github):
    """macOS answers killpg with EPERM when the group holds only its zombie leader: git exited at the bound."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_TIMEOUT", "7")
    fake = fake_processes.answers({"git ls-remote origin refs/heads/br": HANGS}, exact=True)

    def killpg(group, sig):
        for child in fake.popens:
            child.send_signal(sig)
        raise PermissionError(1, "Operation not permitted")

    monkeypatch.setattr(os, "killpg", killpg)

    listed = github.bounded_group(["git", "ls-remote", "origin", "refs/heads/br"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

    assert (listed.returncode, listed.stdout, capsys.readouterr().err) == (
        124, "", "git ls-remote origin refs/heads/br: no answer after 7s (VERI_GH_TIMEOUT)\n")


def test_a_git_ls_remote_that_never_returns_is_started_in_its_own_session_and_its_whole_process_group_killed_at_veri_gh_timeout_3983(
        fake_processes, monkeypatch, capsys, tmp_path, github):
    """ssh under a git ls-remote outlives a kill of git alone; the group kill takes it too."""
    monkeypatch.chdir(tmp_path)
    fake_clock(monkeypatch)
    monkeypatch.setenv("VERI_GH_TIMEOUT", "7")
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    head = "a" * 40
    pull = "gh api repos/{owner}/{repo}/pulls/12"
    fake = fake_processes.answers({
        pull + " --jq .head.sha": [(0, "b" * 40 + "\n", ""), (0, head + "\n", "")],
        pull + " --jq .head.ref": (0, "br\n", ""),
        "git ls-remote origin refs/heads/br": HANGS,
        "gh api -X POST repos/{owner}/{repo}/pulls/12/ccr/ready_for_review": (0, "", ""),
    }, exact=True)
    killed = []

    def killpg(group, sig):
        killed.append((group, sig))
        for child in fake.popens:
            if child.pid == group:
                child.send_signal(sig)

    monkeypatch.setattr(os, "killpg", killpg)

    github_ready.gh_pr_ready("12", head)

    started = [kwargs for argv, kwargs in fake.seen if argv[0] == "git"]
    assert (killed, [kwargs.get("start_new_session") for kwargs in started], capsys.readouterr().err) == (
        [(4242, 9)], [True], "git ls-remote origin refs/heads/br: no answer after 7s (VERI_GH_TIMEOUT)\n")


def test_pr_ready_sh_with_a_veri_gh_timeout_that_is_not_a_whole_number_of_at_least_1_exits_2_with_one_line_naming_it_and_starts_no_gh_3983(
        fake_processes, run_cli, tmp_path):
    pr_ready = importlib.import_module("veri.pr_ready")
    fake = fake_processes.answers({})
    observed = {}
    for value in ("0", "abc", "1.5", "-3", ""):
        code, out, err = run_cli(pr_ready, ["12", "a" * 40], env={"VERI_GH_TIMEOUT": value, "VERI_GH_DRIVER": "rest"},
                                 cwd=tmp_path)
        observed[value] = (code, out, err)

    assert observed == {value: (2, "", "VERI_GH_TIMEOUT: invalid value %r\n" % value)
                        for value in ("0", "abc", "1.5", "-3", "")}
    assert fake.calls == []
