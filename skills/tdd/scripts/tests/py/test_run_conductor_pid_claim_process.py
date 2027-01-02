"""Cases for run-conductor.sh claiming conductor.pid: the pid it records, the launch a live one refuses and its token file."""
import importlib
import os
import signal
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from run_conductor_process_support import (
    fake_claude_exiting,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


@pytest.mark.process("a real stub process standing in for claude -p, started by conductor_launch.conduct")
def test_conduct_records_the_pid_of_the_claude_process_it_starts_in_the_worktree_conductor_pid_before_that_process_runs_issue_2249(
        tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ncat "%s/.tdd/wt/2249/.tdd/conductor.pid" > "%s/seen" 2>/dev/null\necho $$ > "%s/mine"\n'
                    % (tmp_path, tmp_path, tmp_path))
    stub.chmod(0o755)
    (tmp_path / ".tdd" / "wt" / "2249").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    sys.path[:0] = [str(SCRIPTS)]
    from veri import conductor_launch

    conductor_launch.conduct("", "2249", dict(os.environ))

    assert (tmp_path / "seen").read_text().splitlines()[0] == (tmp_path / "mine").read_text().strip() != ""


@pytest.mark.process("a real stub process standing in for claude -p, started by conductor_launch.conduct")
def test_conduct_emits_conductor_start_with_the_pid_and_started_the_conductor_pid_lock_records_on_its_two_lines_issue_2749(
        tmp_path, monkeypatch):
    import json

    (tmp_path / ".git").mkdir()
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ncat "%s/.tdd/wt/2749/.tdd/conductor.pid" > "%s/seen"\nsleep 1\n' % (tmp_path, tmp_path))
    stub.chmod(0o755)
    (tmp_path / ".tdd" / "wt" / "2749").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    sys.path[:0] = [str(SCRIPTS)]
    from veri import conductor_launch

    conductor_launch.conduct("", "2749", dict(os.environ))

    lock = (tmp_path / "seen").read_text().splitlines()
    events = [json.loads(row) for row in (tmp_path / ".tdd" / "wt" / "2749" / ".tdd" / "events.jsonl").read_text().splitlines()]
    starts = [e for e in events if "conductor-start" in e.values()]
    assert [(e.get("pid"), e.get("started")) for e in starts] == [(lock[0], lock[1])]


def test_cli_a_launch_whose_run_worktree_does_not_exist_yet_records_the_conductors_pid_in_its_conductor_pid_file_issue_2390(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer, seen, asked = subprocess.run, [], []
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    pid_file = cwd / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid"

    in_child = []

    def running_the_child_setup(args, *rest, **kwargs):
        if list(args)[:1] == ["ps"] and "lstart=" in list(args):
            asked.append(list(args)[-1])
            start = "Tue Oct 27 13:40:15 2026" if in_child else "Tue Oct 27 13:40:12 2026"
            return subprocess.CompletedProcess(args, 0, stdout=start + "\n", stderr="")
        if list(args)[:1] == ["fake-claude"]:
            if kwargs.get("preexec_fn") is not None:
                in_child.append(True)
                try:
                    kwargs["preexec_fn"]()
                finally:
                    in_child.clear()
            seen.append(pid_file.read_text() if pid_file.is_file() else None)
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", running_the_child_setup)
    assert not (cwd / ".tdd" / "wt" / "4242").exists()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, seen, asked) == (
        0, ["%d\nTue Oct 27 13:40:15 2026\n" % os.getpid()], [str(os.getpid()), str(os.getpid())])


def test_cli_a_launch_whose_conductor_pid_file_names_a_live_process_exits_non_zero_naming_that_pid_launches_no_claude_and_leaves_the_file_unchanged_3633(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run

    def with_a_fixed_start_time(args, *rest, **kwargs):
        if list(args)[:1] == ["ps"] and "lstart=" in list(args):
            return subprocess.CompletedProcess(args, 0, stdout="Tue Oct 27 13:40:12 2026\n", stderr="")
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", with_a_fixed_start_time)
    cwd = tmp_path / "cwd"
    pid_file = cwd / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid"
    pid_file.parent.mkdir(parents=True)
    pid_file.write_text("%d\nTue Oct 27 13:40:12 2026\n" % os.getpid())
    before = pid_file.read_bytes()

    code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code != 0, str(os.getpid()) in err, launches, pid_file.read_bytes() if pid_file.exists() else None) == (True, True, [], before)


def _3633_live_pid_file(tmp_path, monkeypatch, recorded_start):
    """fake-claude launches recorded, ps answering one fixed start time, and run 4242's conductor.pid naming this
    live process with `recorded_start` on its second line; the launches and the pid file."""
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run

    def with_a_fixed_start_time(args, *rest, **kwargs):
        if list(args)[:1] == ["ps"] and "lstart=" in list(args):
            return subprocess.CompletedProcess(args, 0, stdout="Tue Oct 27 13:40:12 2026\n", stderr="")
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", with_a_fixed_start_time)
    pid_file = tmp_path / "cwd" / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid"
    pid_file.parent.mkdir(parents=True)
    pid_file.write_text("%d\n%s\n" % (os.getpid(), recorded_start))
    return launches, pid_file


def test_cli_a_launch_whose_conductor_pid_file_names_a_live_pid_started_at_another_time_launches_claude_3633(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches, _ = _3633_live_pid_file(tmp_path, monkeypatch, "Mon Oct 26 09:00:00 2026")

    code, _, err = run_cli(run_conductor, ["4242"], cwd=tmp_path / "cwd")

    assert (code, len(launches), "already live" in err) == (0, 1, False), err


def test_cli_a_launch_refused_for_a_live_conductor_leaves_the_runs_launch_records_unchanged_and_marks_no_skill_repin_3633(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_NEW_SKILL", "1")
    run_conductor = importlib.import_module("veri.run_conductor")
    launches, _ = _3633_live_pid_file(tmp_path, monkeypatch, "Tue Oct 27 13:40:12 2026")
    state = tmp_path / "cwd" / ".tdd"
    records = {name: "the live run's %s\n" % name for name in (
        "issue-4242-skill-commit", "issue-4242-conductor-model", "issue-4242-launch-env",
        "issue-4242-tmpdir-skill-commit", "issue-4242-skip-verify", "issue-4242-baseline-full-tier")}
    for name, text in records.items():
        (state / name).write_text(text)

    code, _, err = run_cli(run_conductor, ["4242"], cwd=tmp_path / "cwd")

    after = {name: (state / name).read_text() if (state / name).exists() else None for name in records}
    repins = [str(f) for f in (state / "wt" / "4242").rglob("*") if f.is_file() and "skill-repin" in f.read_text(errors="replace")]
    assert (code, "already live (pid %d)" % os.getpid() in err, launches, after, repins) == (2, True, [], records, []), err


def test_cli_a_launch_refused_for_a_live_conductor_runs_no_update_veri_and_no_git_3633(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    run_conductor = importlib.import_module("veri.run_conductor")
    _3633_live_pid_file(tmp_path, monkeypatch, "Tue Oct 27 13:40:12 2026")
    calls = []
    answer = subprocess.run

    def recorded(args, *rest, **kwargs):
        calls.append([str(word) for word in args])
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", recorded)

    code, _, err = run_cli(run_conductor, ["4242"], cwd=tmp_path / "cwd")

    ran = [call for call in calls if call and os.path.basename(call[0]) in ("update-veri.sh", "git")]
    assert (code, "already live" in err, ran) == (2, True, []), err


def test_cli_a_second_launch_while_the_first_is_still_in_preflight_exits_2_naming_the_first_launchs_pid_and_runs_no_preflight_3774(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run
    calls, second, started = [], [], []

    def first_launch_in_preflight(args, *rest, **kwargs):
        args = [str(word) for word in args]
        calls.append(args)
        if args[:1] == ["ps"] and "lstart=" in args:
            return subprocess.CompletedProcess(args, 0, stdout="Tue Oct 27 13:40:12 2026\n", stderr="")
        if os.path.basename(args[0]) == "update-veri.sh" and not started:
            started.append(True)
            before = len(calls)
            second.append(run_cli(run_conductor, ["4242"], cwd=tmp_path / "cwd"))
            second.append(calls[before:])
            second.append(len(launches))
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", first_launch_in_preflight)
    (tmp_path / "cwd").mkdir()

    run_cli(run_conductor, ["4242"], cwd=tmp_path / "cwd")

    (code, _, err), during, launched = second
    ran = [call for call in during if os.path.basename(call[0]) in ("update-veri.sh", "git", "fake-claude")]
    assert (code, "already live (pid %d)" % os.getpid() in err, ran, launched) == (2, True, [], 0), err


def test_cli_a_launch_whose_pid_file_names_a_dead_pid_is_not_refused_and_has_claimed_the_file_with_its_own_pid_and_start_time_before_preflight_3774(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run
    cwd = tmp_path / "cwd"
    pid_file = cwd / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid"
    pid_file.parent.mkdir(parents=True)
    pid_file.write_text("99999999\nTue Oct 27 13:40:12 2026\n")
    seen = []

    def observing_preflight(args, *rest, **kwargs):
        args = [str(word) for word in args]
        if args[:1] == ["ps"] and "lstart=" in args:
            return subprocess.CompletedProcess(args, 0, stdout="Fri Nov 13 22:10:53 2026\n", stderr="")
        if os.path.basename(args[0]) == "update-veri.sh" and not seen:
            seen.append(pid_file.read_bytes() if pid_file.exists() else None)
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", observing_preflight)

    code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, seen) == (0, [("%d\nFri Nov 13 22:10:53 2026\n" % os.getpid()).encode()]), err


def test_cli_the_pid_file_the_forked_child_records_names_the_childs_own_pid_and_its_own_start_time_not_the_launchers_at_claim_3774(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer, recorded, in_child = subprocess.run, [], []
    launcher_start, child_start = "Fri Nov 13 22:10:53 2026", "Fri Nov 13 22:10:56 2026"
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    pid_file = cwd / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid"

    def forking_a_child_that_started_later(args, *rest, **kwargs):
        args = list(args)
        if args[:1] == ["ps"] and "lstart=" in args:
            start = child_start if in_child else launcher_start
            return subprocess.CompletedProcess(args, 0, stdout=start + "\n", stderr="")
        if args[:1] == ["fake-claude"]:
            if kwargs.get("preexec_fn") is not None:
                in_child.append(True)
                try:
                    kwargs["preexec_fn"]()
                finally:
                    in_child.clear()
            recorded.append(pid_file.read_text() if pid_file.exists() else None)
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", forking_a_child_that_started_later)

    code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, recorded) == (0, ["%d\n%s\n" % (os.getpid(), child_start)]), err


@pytest.mark.process("run_conductor.main in a child python process, sent a real SIGTERM as install_handlers is entered")
def test_6132_main_sent_sigterm_after_conduct_restores_the_earlier_handler_and_before_install_handlers_leaves_no_token_file(
        tmp_path):
    (tmp_path / ".git").mkdir()
    skill = tmp_path / "skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text("procedure\n")
    home = tmp_path / "home"
    seen = tmp_path / "seen"
    stub = tmp_path / "stub-claude"
    stub.write_text("#!/bin/sh\ncat > /dev/null\n")
    stub.chmod(0o755)
    child = tmp_path / "child.py"
    child.write_text("""\
import os, pathlib, signal, sys
sys.path[:0] = [%r, %r]
import conductor_launch
from veri import run_conductor

real_install_handlers = conductor_launch.install_handlers


def install_handlers(*args):
    written = [found.read_text() for found in pathlib.Path(os.environ["VERI_HOME"]).rglob("oauth-token-*")]
    pathlib.Path(%r).write_text(" ".join(written))
    os.kill(os.getpid(), signal.SIGTERM)
    return real_install_handlers(*args)


conductor_launch.install_handlers = install_handlers
conductor_launch.run_mirror.state_labels = lambda *_: None
conductor_launch.github.gh_issue_view = lambda issue, field: "title\\n"
run_conductor.preflight_and_launch = lambda argv, claim=None: conductor_launch.launch(%r, argv[0], None, conductor_launch.Handover(claim))
sys.exit(run_conductor.main(["6132"]))
""" % (str(SCRIPTS), str(SCRIPTS / "veri"), str(seen), str(skill)))

    ran = subprocess.run([sys.executable, str(child)], cwd=tmp_path, capture_output=True, text=True, timeout=30,
                         env={"VERI_HOME": str(home), "VERI_OAUTH_TOKEN": "tok", "VERI_BASH_MAJOR": "5",
                              "CLAUDE_BIN": str(stub), "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    assert (ran.returncode in (-signal.SIGTERM, 128 + signal.SIGTERM), seen.read_text(),
            [found.name for found in home.rglob("oauth-token-*")]) == (True, "tok", [])


@pytest.mark.process("run_conductor.main in a child python process, sent a real SIGHUP from inside its start labelling")
def test_6132_main_sent_sighup_while_labelling_the_issue_before_install_handlers_leaves_no_token_file(tmp_path):
    (tmp_path / ".git").mkdir()
    skill = tmp_path / "skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text("procedure\n")
    home = tmp_path / "home"
    seen = tmp_path / "seen"
    stub = tmp_path / "stub-claude"
    stub.write_text("#!/bin/sh\ncat > /dev/null\n")
    stub.chmod(0o755)
    child = tmp_path / "child.py"
    child.write_text("""\
import os, pathlib, signal, sys
sys.path[:0] = [%r, %r]
import conductor_launch
from veri import run_conductor


def state_labels(*_):
    written = [found.read_text() for found in pathlib.Path(os.environ["VERI_HOME"]).rglob("oauth-token-*")]
    pathlib.Path(%r).write_text(" ".join(written))
    os.kill(os.getpid(), signal.SIGHUP)


signal.signal(signal.SIGHUP, signal.SIG_DFL)
conductor_launch.run_mirror.state_labels = state_labels
conductor_launch.github.gh_issue_view = lambda issue, field: "title\\n"
run_conductor.preflight_and_launch = lambda argv, claim=None: conductor_launch.launch(%r, argv[0], None, conductor_launch.Handover(claim))
sys.exit(run_conductor.main(["6132"]))
""" % (str(SCRIPTS), str(SCRIPTS / "veri"), str(seen), str(skill)))

    ran = subprocess.run([sys.executable, str(child)], cwd=tmp_path, capture_output=True, text=True, timeout=30,
                         env={"VERI_HOME": str(home), "VERI_OAUTH_TOKEN": "tok", "VERI_BASH_MAJOR": "5",
                              "CLAUDE_BIN": str(stub), "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    assert (ran.returncode in (0, -signal.SIGHUP, 128 + signal.SIGHUP), seen.read_text(),
            [found.name for found in home.rglob("oauth-token-*")]) == (True, "tok", [])
