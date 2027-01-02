"""Cases for what run-conductor.sh leaves of conductor.pid and its token file when the run ends."""
import importlib
import os
import signal
import subprocess
import sys

import pytest

import stub_script
from conftest import SCRIPTS
from run_conductor_process_support import (
    fake_claude_exiting,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)
from stub_script import write_stub


def test_cli_a_run_that_ends_leaves_no_conductor_pid_file_for_its_worktree_issue_2537(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer, seen = subprocess.run, []
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    pid_file = cwd / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid"

    def running_the_child_setup(args, *rest, **kwargs):
        if list(args)[:1] == ["ps"] and "lstart=" in list(args):
            return subprocess.CompletedProcess(args, 0, stdout="Tue Oct 27 13:40:12 2026\n", stderr="")
        if list(args)[:1] == ["fake-claude"]:
            if kwargs.get("preexec_fn") is not None:
                kwargs["preexec_fn"]()
            seen.append(pid_file.is_file())
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", running_the_child_setup)

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, seen, pid_file.exists()) == (0, [True], False)


def test_cli_a_conductor_pid_file_overwritten_with_another_live_conductor_is_left_byte_identical_and_still_live_on_exit_3772(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    pid_file_module = importlib.import_module("veri.pid_file")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run
    other, other_start = os.getppid(), "Fri Nov 13 22:10:56 2026"
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    worktree = cwd / ".tdd" / "wt" / "4242"
    pid_file = worktree / ".tdd" / "conductor.pid"
    overwritten = []

    def with_another_live_conductor(args, *rest, **kwargs):
        args = list(args)
        if args[:1] == ["ps"]:
            field = args[args.index("-o") + 1] if "-o" in args else ""
            who = args[args.index("-p") + 1] if "-p" in args else ""
            answers = {"lstart=": other_start if who == str(other) else "Tue Oct 27 13:40:12 2026",
                       "ppid=": "1", "command=": "claude run_conductor.py 4242"}
            if field in answers:
                return subprocess.CompletedProcess(args, 0, stdout=answers[field] + "\n", stderr="")
        if args[:1] == ["fake-claude"]:
            if kwargs.get("preexec_fn") is not None:
                kwargs["preexec_fn"]()
            pid_file.write_text("%d\n%s\n" % (other, other_start))
            overwritten.append(pid_file.read_bytes())
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", with_another_live_conductor)

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, pid_file.read_bytes() if pid_file.exists() else None,
            pid_file_module.live_conductor(str(worktree))) == (0, overwritten[0], str(other))


def test_cli_a_conductor_pid_file_naming_the_conductors_own_pid_and_start_time_is_removed_and_no_conductor_is_live_on_exit_3772(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    pid_file_module = importlib.import_module("veri.pid_file")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer, seen = subprocess.run, []
    own_start = "Fri Nov 13 22:10:53 2026"
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    worktree = cwd / ".tdd" / "wt" / "4242"
    pid_file = worktree / ".tdd" / "conductor.pid"

    def with_the_file_naming_this_conductor(args, *rest, **kwargs):
        args = list(args)
        if args[:1] == ["ps"] and "lstart=" in args:
            return subprocess.CompletedProcess(args, 0, stdout=own_start + "\n", stderr="")
        if args[:1] == ["fake-claude"]:
            if kwargs.get("preexec_fn") is not None:
                kwargs["preexec_fn"]()
            seen.append(pid_file.read_text())
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", with_the_file_naming_this_conductor)

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, seen, pid_file.exists(), pid_file_module.live_conductor(str(worktree))) == (
        0, ["%d\n%s\n" % (os.getpid(), own_start)], False, None)


def test_cli_a_conductor_pid_file_naming_the_conductors_own_pid_at_another_start_time_is_left_byte_identical_on_exit_3772(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer, written = subprocess.run, []
    own_start, other_start = "Fri Nov 13 22:10:53 2026", "Fri Nov 13 22:10:56 2026"
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    pid_file = cwd / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid"

    def with_the_pid_reused_at_another_start(args, *rest, **kwargs):
        args = list(args)
        if args[:1] == ["ps"] and "lstart=" in args:
            return subprocess.CompletedProcess(args, 0, stdout=own_start + "\n", stderr="")
        if args[:1] == ["fake-claude"]:
            if kwargs.get("preexec_fn") is not None:
                kwargs["preexec_fn"]()
            pid_file.write_text("%d\n%s\n" % (os.getpid(), other_start))
            written.append(pid_file.read_bytes())
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", with_the_pid_reused_at_another_start)

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, pid_file.read_bytes() if pid_file.exists() else None) == (0, written[0])


def test_cli_a_conductor_that_exits_before_recording_its_pid_leaves_another_live_conductors_pid_file_byte_identical_and_still_live_3772(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    pid_file_module = importlib.import_module("veri.pid_file")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run
    other, other_start = os.getppid(), "Fri Nov 13 22:10:56 2026"
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    worktree = cwd / ".tdd" / "wt" / "4242"
    pid_file = worktree / ".tdd" / "conductor.pid"
    written = []

    def exiting_without_running_the_pid_recorder(args, *rest, **kwargs):
        args = list(args)
        if args[:1] == ["ps"]:
            field = args[args.index("-o") + 1] if "-o" in args else ""
            who = args[args.index("-p") + 1] if "-p" in args else ""
            answers = {"lstart=": other_start if who == str(other) else "Tue Oct 27 13:40:12 2026",
                       "ppid=": "1", "command=": "claude run_conductor.py 4242"}
            if field in answers:
                return subprocess.CompletedProcess(args, 0, stdout=answers[field] + "\n", stderr="")
        if args[:1] == ["fake-claude"]:
            pid_file.write_text("%d\n%s\n" % (other, other_start))
            written.append(pid_file.read_bytes())
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", exiting_without_running_the_pid_recorder)

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, pid_file.read_bytes() if pid_file.exists() else None,
            pid_file_module.live_conductor(str(worktree))) == (0, written[0], str(other))


def test_cli_a_conductor_pid_file_the_launched_conductor_recorded_is_never_removed_as_the_launchers_claim_even_reading_back_the_launchers_own_bytes_4304(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer, in_child = subprocess.run, []
    launcher = "%d\nTue Oct 27 13:40:12 2026\n" % os.getpid()
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    pid_file = cwd / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid"

    def recording_then_rewriting_the_launchers_bytes(args, *rest, **kwargs):
        if list(args)[:1] == ["ps"] and "lstart=" in list(args):
            start = "Tue Oct 27 13:40:15 2026" if in_child else "Tue Oct 27 13:40:12 2026"
            return subprocess.CompletedProcess(args, 0, stdout=start + "\n", stderr="")
        if list(args)[:1] == ["fake-claude"]:
            if kwargs.get("preexec_fn") is not None:
                in_child.append(True)
                try:
                    kwargs["preexec_fn"]()
                finally:
                    in_child.clear()
            pid_file.write_text(launcher)
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", recording_then_rewriting_the_launchers_bytes)

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, pid_file.read_text() if pid_file.exists() else None) == (0, launcher)


@pytest.mark.parametrize("first_exit, outcome, started", [
    ("exit 0", 0, ["tok", "tok"]),
    ("exit 3", 3, ["tok", "tok"]),
    ("kill -TERM $PPID", 128 + signal.SIGTERM, ["tok", "tok"]),
    ("cannot start", 127, ["tok"]),
    ("raise", "raised", ["tok"]),
], ids=["claude-exits-0", "claude-exits-non-zero", "sigterm", "claude-cannot-start", "exception"])
@pytest.mark.process("two real run_conductor.main launches by one process over stub claude processes, the SIGTERM a real one")
def test_6132_main_has_removed_the_token_file_when_it_releases_conductor_pid_and_writes_it_again_on_a_second_launch(
        tmp_path, monkeypatch, first_exit, outcome, started):
    (tmp_path / ".git").mkdir()
    skill = tmp_path / "skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text("procedure\n")
    home = tmp_path / "home"
    seen = tmp_path / "seen"
    stub = tmp_path / "stub-claude"

    def write_stub(last_line):
        stub_script.write_stub(stub, 'cat > /dev/null\necho "$(cat "$VERI_OAUTH_TOKEN_FILE")" >> "%s"\n%s\n'
                               % (seen, last_line))

    write_stub(first_exit if first_exit.startswith(("exit", "kill")) else "exit 0")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_HOME", str(home))
    monkeypatch.setenv("VERI_OAUTH_TOKEN", "tok")
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("CLAUDE_BIN", str(tmp_path / "missing-claude" if first_exit == "cannot start" else stub))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    monkeypatch.setattr(sys, "path", [str(SCRIPTS)] + sys.path)
    from veri import conductor_launch, run_conductor

    failing = [first_exit == "raise"]

    def state_labels(*_):
        if failing.pop() if failing else False:
            raise RuntimeError("after the token file is written")

    monkeypatch.setattr(conductor_launch.run_mirror, "state_labels", state_labels)
    monkeypatch.setattr(conductor_launch.github, "gh_issue_view", lambda issue, field: "title\n")
    monkeypatch.setattr(run_conductor, "preflight_and_launch", lambda argv, claim=None: conductor_launch.launch(
        str(skill), argv[0], None, conductor_launch.Handover(claim)))
    token_files_at_release = []
    real_remove = os.remove

    def remove(path, *args, **kwargs):
        if os.path.basename(path) == "conductor.pid":
            token_files_at_release.append([found.name for found in home.rglob("oauth-token-*")])
        real_remove(path, *args, **kwargs)

    monkeypatch.setattr(os, "remove", remove)

    def launch():
        try:
            return run_conductor.main(["6132"])
        except RuntimeError:
            return "raised"

    first = launch()
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    second = launch()

    after_a_failure_to_start = first_exit in ("cannot start", "raise")
    assert (first, second, seen.read_text().split(), token_files_at_release) == (
        outcome, 0 if after_a_failure_to_start else outcome, started, [[], []])


@pytest.mark.process("run_conductor.main in a child python process, sent a real SIGTERM from inside its start labelling")
def test_6132_main_sent_sigterm_while_labelling_the_issue_before_claude_starts_leaves_no_token_file(tmp_path):
    (tmp_path / ".git").mkdir()
    skill = tmp_path / "skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text("procedure\n")
    home = tmp_path / "home"
    seen = tmp_path / "seen"
    stub = tmp_path / "stub-claude"
    write_stub(stub, "cat > /dev/null\n")
    child = tmp_path / "child.py"
    child.write_text("""\
import os, pathlib, signal, sys
sys.path[:0] = [%r, %r]
import conductor_launch
from veri import run_conductor


def state_labels(*_):
    written = [found.read_text() for found in pathlib.Path(os.environ["VERI_HOME"]).rglob("oauth-token-*")]
    pathlib.Path(%r).write_text(" ".join(written))
    os.kill(os.getpid(), signal.SIGTERM)


conductor_launch.run_mirror.state_labels = state_labels
conductor_launch.github.gh_issue_view = lambda issue, field: "title\\n"
run_conductor.preflight_and_launch = lambda argv, claim=None: conductor_launch.launch(%r, argv[0], None, conductor_launch.Handover(claim))
sys.exit(run_conductor.main(["6132"]))
""" % (str(SCRIPTS), str(SCRIPTS / "veri"), str(seen), str(skill)))

    ran = subprocess.run([sys.executable, str(child)], cwd=tmp_path, capture_output=True, text=True, timeout=30,
                         env={"VERI_HOME": str(home), "VERI_OAUTH_TOKEN": "tok", "VERI_BASH_MAJOR": "5",
                              "CLAUDE_BIN": str(stub), "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    assert (ran.returncode, seen.read_text(), [found.name for found in home.rglob("oauth-token-*")]) == (
        128 + signal.SIGTERM, "tok", [])
