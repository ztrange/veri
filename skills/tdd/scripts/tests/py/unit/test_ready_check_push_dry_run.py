"""In-process cases for veri/ready_check.py: the push dry run row."""
import importlib
import json
import os
import re

import pytest
from ready_check_support import (
    check,
    holding,
    outside_this_repository,  # noqa: F401
)


@pytest.fixture
def ready_check():
    return importlib.import_module("veri.ready_check")


PROBE_PUSH = "git push --dry-run --no-verify origin HEAD:refs/heads/veri-permission-probe-"


SSH_CONFIG = "git config --get core.sshCommand"
NO_SSH_CONFIG = {SSH_CONFIG: (1, "", "")}


def push_calls(fake):
    """(argv, kwargs) of each `git push` the fake saw."""
    return [(argv, kwargs) for argv, kwargs in fake.seen if "push" in argv]


def push_dry_run(ready_check, run_cli, fake_processes, tmp_path, runs=1, **overrides):
    """ready-check.sh run `runs` times under holding(**overrides): (the fake, the `push dry-run` row line of the last run)."""
    fake = fake_processes.answers(holding(**overrides))
    home = tmp_path / "scratch-home"
    home.mkdir(exist_ok=True)
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    for _ in range(runs):
        _, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
    return fake, next(line for line in out.splitlines() if "push dry-run" in line)


def test_issue_4090_the_push_dry_run_row_is_ok_when_a_dry_run_push_to_a_probe_branch_exits_0(ready_check, run_cli, fake_processes, tmp_path):
    fake, line = push_dry_run(ready_check, run_cli, fake_processes, tmp_path, **{PROBE_PUSH: (0, "", "To github.com:o/r.git\n * [new branch]      HEAD -> veri-permission-probe-1a2b\n")})

    assert line == "ok    push dry-run"
    pushes = [argv for argv, _ in push_calls(fake)]
    assert len(pushes) == 1 and re.fullmatch(r"HEAD:refs/heads/veri-permission-probe-\w+", pushes[0][-1]), fake.calls


REFUSED = (128, "", "remote: Permission to o/r.git denied to someone.\nfatal: unable to access 'https://github.com/o/r.git/': The requested URL returned error: 403\n\n")


def test_issue_4090_the_push_dry_run_row_fails_on_a_refused_dry_run_carrying_gits_last_non_empty_stderr_line(ready_check, run_cli, fake_processes, tmp_path):
    _, line = push_dry_run(ready_check, run_cli, fake_processes, tmp_path, **{PROBE_PUSH: REFUSED})

    assert line == "fail  push dry-run: fatal: unable to access 'https://github.com/o/r.git/': The requested URL returned error: 403"


def test_issue_4090_the_dry_run_push_runs_with_git_terminal_prompt_0_so_missing_credentials_fail_instead_of_prompting(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "1")
    fake, line = push_dry_run(ready_check, run_cli, fake_processes, tmp_path, **{PROBE_PUSH: (128, "", "fatal: could not read Username for 'https://github.com': terminal prompts disabled\n")})

    assert line == "fail  push dry-run: fatal: could not read Username for 'https://github.com': terminal prompts disabled"
    (argv, kwargs), = push_calls(fake)
    assert (kwargs.get("env") or {}).get("GIT_TERMINAL_PROMPT") == "0", kwargs


def test_issue_4090_the_push_dry_run_row_starts_only_git_and_every_push_is_a_dry_run_to_a_fresh_probe_name(ready_check, run_cli, fake_processes, tmp_path):
    fake, _ = push_dry_run(ready_check, run_cli, fake_processes, tmp_path, runs=2, **{PROBE_PUSH: [(0, "", ""), REFUSED]})

    pushes = [argv for argv in fake.argvs if "push" in argv]
    assert {argv[0] for argv in pushes} == {"git"}, fake.calls
    assert len(pushes) == 2 and all("--dry-run" in argv and "--delete" not in argv for argv in pushes), fake.calls
    assert all(re.fullmatch(r"HEAD:refs/heads/veri-permission-probe-\w+", argv[-1]) for argv in pushes), fake.calls
    assert pushes[0][-1] != pushes[1][-1], fake.calls
    assert all(argv[1] in ("push", "config") for argv in fake.argvs if argv[0] == "git" and ("push" in argv or "core.sshCommand" in argv)), fake.calls


def test_issue_4090_every_push_the_push_dry_run_row_makes_carries_dry_run_and_no_verify_so_no_pre_push_hook_runs(ready_check, run_cli, fake_processes, tmp_path):
    fake, _ = push_dry_run(ready_check, run_cli, fake_processes, tmp_path)

    pushes = [argv for argv in fake.argvs if "push" in argv]
    assert pushes and all("--dry-run" in argv and "--no-verify" in argv for argv in pushes), fake.calls


def test_issue_4090_the_dry_run_push_runs_ssh_in_batch_mode_unless_git_ssh_command_is_set(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    monkeypatch.delenv("GIT_SSH_COMMAND", raising=False)
    monkeypatch.delenv("GIT_SSH", raising=False)
    fake, _ = push_dry_run(ready_check, run_cli, fake_processes, tmp_path)
    monkeypatch.setenv("GIT_SSH_COMMAND", "ssh -i ~/.ssh/deploy")
    run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(tmp_path / "scratch-home")})

    commands = [(kwargs.get("env") or {}).get("GIT_SSH_COMMAND") for _, kwargs in push_calls(fake)]
    assert commands == ["ssh -o BatchMode=yes", "ssh -i ~/.ssh/deploy"], commands


def test_issue_4090_the_dry_run_push_adds_no_batch_mode_ssh_command_when_git_ssh_is_set(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    monkeypatch.delenv("GIT_SSH_COMMAND", raising=False)
    monkeypatch.setenv("GIT_SSH", "/usr/local/bin/my-ssh")

    fake, _ = push_dry_run(ready_check, run_cli, fake_processes, tmp_path)

    (_, kwargs), = push_calls(fake)
    assert "GIT_SSH_COMMAND" not in (kwargs.get("env") or {}), kwargs.get("env")


def test_issue_4090_the_dry_run_push_adds_no_batch_mode_ssh_command_when_core_ssh_command_is_configured(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    monkeypatch.delenv("GIT_SSH_COMMAND", raising=False)
    monkeypatch.delenv("GIT_SSH", raising=False)

    fake, _ = push_dry_run(ready_check, run_cli, fake_processes, tmp_path, **{SSH_CONFIG: (0, "ssh -i ~/.ssh/deploy\n", "")})

    (_, kwargs), = push_calls(fake)
    assert "GIT_SSH_COMMAND" not in (kwargs.get("env") or {}), kwargs.get("env")


def test_issue_4090_a_dry_run_push_that_never_answers_fails_the_row_naming_the_veri_gh_timeout_limit(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    from process_fakes import HANGS
    monkeypatch.setenv("VERI_GH_TIMEOUT", "7")
    answers = fake_processes.answers

    def answering(table, **kwargs):
        fake = answers(table, **kwargs)
        monkeypatch.setattr(os, "killpg", lambda group, sig: [c.send_signal(sig) for c in fake.popens if c.pid == group])
        return fake

    monkeypatch.setattr(fake_processes, "answers", answering)

    _, line = push_dry_run(ready_check, run_cli, fake_processes, tmp_path, **{PROBE_PUSH: HANGS})

    assert line.startswith("fail  push dry-run: ") and "no answer after 7s (VERI_GH_TIMEOUT)" in line, line


def test_issue_4090_ready_check_prints_a_failing_push_dry_run_row_and_exits_1_when_origin_refuses_the_dry_run(ready_check, run_cli, fake_processes, tmp_path):
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{PROBE_PUSH: REFUSED})

    assert [line for line in lines if line.startswith("fail")] == [
        "fail  push dry-run: fatal: unable to access 'https://github.com/o/r.git/': The requested URL returned error: 403"], lines
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")
